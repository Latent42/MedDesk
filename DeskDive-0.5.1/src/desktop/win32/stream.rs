//! Keep COM objects on one owner thread. The two-slot GPU pool may run between
//! questions, but no idle sample can cross a new HUD-hide barrier.
use super::*;
use std::sync::mpsc::{self, Sender};
use std::time::{Duration, Instant};

type Reply = Result<RgbaImage, DesktopError>;
type Job = (Rect, Sender<Reply>);

#[derive(Default)]
pub(super) struct Stream(Mutex<Option<Sender<Job>>>);

fn trace(tag: &str) {
    if std::env::var_os("DESKDIVE_CAPTURE_TRACE").is_some() {
        eprintln!("capture {tag}");
    }
}

impl Stream {
    pub(super) fn stop(&self) {
        self.0.lock().unwrap().take();
    }

    pub(super) fn frame(
        &self,
        bounds: Rect,
        owner: &Arc<capture::Captures>,
        read: &capture::Read<'_>,
    ) -> Reply {
        let (tx, rx) = mpsc::channel();
        let mut slot = self.0.lock().unwrap();
        if read.retired() {
            return Err(DesktopError::Cancelled);
        }
        if !slot
            .as_ref()
            .is_some_and(|s| s.send((bounds, tx.clone())).is_ok())
        {
            let (send, jobs) = mpsc::channel::<Job>();
            let captures = owner.clone();
            std::thread::Builder::new()
                .name("desk-wgc".into())
                .spawn(move || {
                    let lifetime = captures.begin();
                    let mut stream: Option<Session> = None;
                    let mut last = Instant::now();
                    while !lifetime.retired() {
                        match jobs.recv_timeout(Duration::from_millis(67)) {
                            Ok((area, reply)) => {
                                let result = acquire(area, &lifetime, &mut stream);
                                if result.is_err() {
                                    trace("reset");
                                    stream = None;
                                }
                                last = Instant::now();
                                let _ = reply.send(result);
                            }
                            Err(mpsc::RecvTimeoutError::Timeout) => {
                                if last.elapsed() >= Duration::from_secs(20) {
                                    if stream.take().is_some() {
                                        trace("idle-close");
                                    }
                                } else if stream.as_ref().is_some_and(|s| s.wgc.drain().is_err()) {
                                    stream = None;
                                }
                            }
                            Err(_) => break,
                        }
                    }
                    trace("retired");
                })
                .map_err(backend)?;
            send.send((bounds, tx.clone()))
                .map_err(|_| DesktopError::Cancelled)?;
            *slot = Some(send);
        }
        drop(slot);
        drop(tx);
        // Keep HUD hidden until the worker releases its capture reservation.
        rx.recv().unwrap_or(Err(DesktopError::Cancelled))
    }
}

struct Session {
    bounds: Rect,
    revision: u64,
    wgc: wgc::Wgc,
    verified: Option<RgbaImage>,
}

fn unavailable(err: wgc::Error) -> DesktopError {
    match err {
        wgc::Error::Retired => DesktopError::Cancelled,
        wgc::Error::NoFrame => {
            trace("timeout");
            DesktopError::Unavailable(err.to_string())
        }
        _ => DesktopError::Unavailable(err.to_string()),
    }
}

fn acquire(bounds: Rect, read: &capture::Read<'_>, state: &mut Option<Session>) -> Reply {
    let _pixels = PhysicalPixels::enter().map_err(backend)?;
    let _guard = reserve_clean_capture().map_err(|e| DesktopError::Unavailable(e.to_string()))?;
    if read.retired() {
        return Err(DesktopError::Cancelled);
    }
    let (monitors, revision) = enumerate_topology()?;
    if state
        .as_ref()
        .is_some_and(|s| s.bounds != bounds || s.revision != revision)
    {
        *state = None;
    }
    let size = (bounds.width, bounds.height);
    let mut coverage = Coverage {
        bounds,
        revision,
        wgc_display: 0,
    };
    if state.is_none() {
        let Some(wgc) = wgc::prepare(bounds).map_err(unavailable)? else {
            coverage.check()?;
            let frame = Dib::capture(bounds).map_err(backend)?;
            coverage.check()?;
            return Ok(frame);
        };
        *state = Some(Session {
            bounds,
            revision,
            wgc,
            verified: None,
        });
    }
    coverage.wgc_display = monitors
        .iter()
        .position(|m| m.bounds == bounds)
        .and_then(|index| 1usize.checked_shl(index as u32))
        .ok_or_else(|| DesktopError::Unavailable("WGC display changed".into()))?;
    coverage.check()?;
    let session = state.as_mut().unwrap();
    let first = session.verified.is_none();
    let wait = Duration::from_millis(if first { 1000 } else { 45 });
    let result = session.wgc.observe_next(size, Some(read), first, wait);
    let frame = match result {
        Ok(frame) => {
            trace(if first { "opened" } else { "fresh" });
            frame
        }
        Err(wgc::Error::NoFrame) if !read.retired() => {
            // A static desktop may have no timestamped update. Confirm every
            // pixel against a new guarded read. Never trust the cache alone.
            coverage.check()?;
            let mut current = Dib::capture(bounds).map_err(backend)?;
            if session
                .verified
                .as_ref()
                .is_some_and(|old| verify_current(old, &mut current))
            {
                trace("verified-static");
                current
            } else {
                trace("reopen");
                let replacement = wgc::prepare(bounds)
                    .map_err(unavailable)?
                    .ok_or_else(|| DesktopError::Unavailable("WGC unavailable".into()))?;
                session.wgc = replacement;
                session
                    .wgc
                    .observe_next(size, Some(read), true, Duration::from_secs(1))
                    .map_err(unavailable)?
            }
        }
        Err(err) => return Err(unavailable(err)),
    };
    if read.retired() {
        return Err(DesktopError::Cancelled);
    }
    if enumerate_topology()?.1 != revision {
        return Err(DesktopError::Unavailable("Display topology changed".into()));
    }
    coverage.check()?;
    session.verified = Some(frame.clone());
    Ok(frame)
}

// GDI can include the OS capture indicator while WGC omits it. Compare all
// interior bytes, never infer an unchanged screen from a count of differences.
// A differing rim is masked, never returned from the previous observation.
fn verify_current(old: &RgbaImage, current: &mut RgbaImage) -> bool {
    if old == current {
        return true;
    }
    let (w, h) = current.dimensions();
    const EDGE: u32 = 3;
    if old.dimensions() != (w, h) || w <= 2 * EDGE || h <= 2 * EDGE {
        return false;
    }
    let stride = w as usize * 4;
    let inset = EDGE as usize * 4;
    for y in EDGE..h - EDGE {
        let row = y as usize * stride;
        let inside = row + inset..row + stride - inset;
        if old.as_raw()[inside.clone()] != current.as_raw()[inside] {
            return false;
        }
    }
    for (y, row) in current.as_mut().chunks_exact_mut(stride).enumerate() {
        let darken = |bytes: &mut [u8]| {
            for pixel in bytes.chunks_exact_mut(4) {
                pixel.copy_from_slice(&[0, 0, 0, 255]);
            }
        };
        if y < EDGE as usize || y >= (h - EDGE) as usize {
            darken(row);
        } else {
            darken(&mut row[..inset]);
            darken(&mut row[stride - inset..]);
        }
    }
    trace("masked-rim");
    true
}
