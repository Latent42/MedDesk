use super::*;
use base64::{Engine, engine::general_purpose::STANDARD};
use std::{
    collections::VecDeque,
    io::Write,
    os::windows::process::CommandExt,
    process::{Command, Stdio},
    sync::atomic::{AtomicU64, Ordering},
    time::{Duration, Instant},
};

pub(crate) fn trace(msg: &str) {
    if let Some(path) = std::env::var_os("DESKDIVE_MOTION_TRACE")
        && let Ok(mut file) = std::fs::OpenOptions::new()
            .append(true)
            .create(true)
            .open(path)
    {
        let _ = writeln!(file, "{msg}");
    }
}
const PERIOD: Duration = Duration::from_millis(250);
const MAX: usize = 8;
static EPOCH: AtomicU64 = AtomicU64::new(0);
static HISTORY: Mutex<VecDeque<Sample>> = Mutex::new(VecDeque::new());

#[derive(PartialEq)]
struct View {
    id: WindowIdentity,
    title: String,
    area: Rect,
    screen: Rect,
    revision: u64,
}
struct Sample {
    view: View,
    time: Instant,
    frame: Arc<RgbaImage>,
}

pub(crate) struct Sampler(Option<u64>);
impl Drop for Sampler {
    fn drop(&mut self) {
        if let Some(epoch) = self.0.take() {
            let mut history = HISTORY.lock().unwrap();
            if EPOCH
                .compare_exchange(epoch, epoch + 1, Ordering::SeqCst, Ordering::SeqCst)
                .is_ok()
            {
                history.clear();
            }
        }
    }
}
impl Sampler {
    pub(crate) fn start(apps: Vec<String>) -> Self {
        if std::env::var_os("DESKDIVE_MOTION_ENCODER").is_none() {
            return Self(None);
        }
        trace("start");
        let epoch = EPOCH.fetch_add(1, Ordering::SeqCst) + 1;
        HISTORY.lock().unwrap().clear();
        let worker = std::thread::Builder::new()
            .name("meddesk-history".into())
            .spawn(move || {
                while EPOCH.load(Ordering::Acquire) == epoch {
                    let start = Instant::now();
                    let sample = sample(&apps);
                    trace(if sample.is_some() { "frame" } else { "gap" });
                    {
                        let mut history = HISTORY.lock().unwrap();
                        if EPOCH.load(Ordering::Acquire) != epoch {
                            break;
                        }
                        if let Some(s) = sample {
                            if history.back().is_some_and(|p| {
                                p.view != s.view || s.time.duration_since(p.time) > PERIOD * 2
                            }) {
                                history.clear();
                            }
                            while history.len() >= MAX {
                                history.pop_front();
                            }
                            history.push_back(s);
                        } else {
                            history.clear();
                        }
                    }
                    std::thread::sleep(
                        PERIOD
                            .saturating_sub(start.elapsed())
                            .max(Duration::from_millis(20)),
                    );
                }
            });
        Self(worker.ok().map(|_| epoch))
    }
}

fn overlaps(a: Rect, b: Rect) -> bool {
    a.x < b.x.saturating_add_unsigned(b.width)
        && b.x < a.x.saturating_add_unsigned(a.width)
        && a.y < b.y.saturating_add_unsigned(b.height)
        && b.y < a.y.saturating_add_unsigned(a.height)
}

// Only the unobscured foreground client area on a single physical monitor.
// No other application, notification or title bar belongs in the history.
fn view(apps: &[String]) -> Option<View> {
    let (monitors, revision) = enumerate_topology().ok()?;
    if monitors.len() != 1 {
        return None;
    }
    let screen = monitors[0].bounds;
    let (hwnd, id) = foreground_identity()?;
    trace("foreground");
    if id.process_id? == std::process::id() || id.lifetime.is_none() {
        return None;
    }
    if focus::app_coverage(screen, apps) != AppCoverage::Covered {
        return None;
    }
    (Coverage {
        bounds: screen,
        revision,
        wgc_display: 0,
    })
    .check()
    .ok()?;
    let mut r = RECT::default();
    trace("eligible");
    let mut pt = windows_sys::Win32::Foundation::POINT::default();
    unsafe {
        if GetClientRect(hwnd, &mut r) == 0
            || windows_sys::Win32::Graphics::Gdi::ClientToScreen(hwnd, &mut pt) == 0
        {
            return None;
        }
    }
    let x = pt.x.max(screen.x);
    let y = pt.y.max(screen.y);
    let width =
        pt.x.checked_add(r.right)?
            .min(screen.x.checked_add_unsigned(screen.width)?)
            .checked_sub(x)?;
    let height =
        pt.y.checked_add(r.bottom)?
            .min(screen.y.checked_add_unsigned(screen.height)?)
            .checked_sub(y)?;
    if width < 240 || height < 160 {
        return None;
    }
    // Exclude the capture indicator and edge helper windows from both the
    // actual BitBlt and the overlap test. Never waive a window by class here.
    let area = Rect {
        x: x + 4,
        y: y + 4,
        width: width as u32 - 8,
        height: height as u32 - 8,
    };
    let mut top = unsafe { GetTopWindow(null_mut()) };
    for _ in 0..512 {
        if top == hwnd {
            return Some(View {
                id,
                title: focus::window_title(hwnd),
                area,
                screen,
                revision,
            });
        }
        if top.is_null() {
            return None;
        }
        if unsafe { IsWindowVisible(top) != 0 && IsIconic(top) == 0 }
            && window_class(top).as_deref() != Some("DeskDive.Layer")
            && overlaps(focus::outer_bounds(top)?, area)
        {
            trace("occluded");
            return None;
        }
        top = unsafe { GetWindow(top, GW_HWNDNEXT) };
    }
    None
}

fn sample(apps: &[String]) -> Option<Sample> {
    let _pixels = PhysicalPixels::enter().ok()?;
    let _guard = reserve_clean_capture().ok()?;
    let v = view(apps)?;
    let time = Instant::now();
    let frame = Dib::capture(v.area).ok()?;
    if view(apps)? != v {
        return None;
    }
    let scale = 480.0 / v.area.width.max(v.area.height) as f64;
    let dim = |n: u32| ((n as f64 * scale) as u32 & !1).max(2);
    let small = image::imageops::resize(
        &frame,
        dim(v.area.width),
        dim(v.area.height),
        image::imageops::FilterType::Nearest,
    );
    Some(Sample {
        view: v,
        time,
        frame: Arc::new(small),
    })
}

fn motion(a: &RgbaImage, b: &RgbaImage) -> bool {
    let threshold = (a.width() * a.height() / 200) as usize;
    a.pixels()
        .zip(b.pixels())
        .filter(|(p, q)| (0..3).any(|i| p[i].abs_diff(q[i]) > 28))
        .take(threshold + 1)
        .count()
        > threshold
}

pub(crate) fn for_location(text: &str) -> bool {
    let lower = text.to_lowercase();
    [
        "鼠标",
        "指出",
        "指向",
        "指到",
        "指一下",
        "指示",
        "指给",
        "标出",
        "点出",
        "定位",
        "圈出",
        "画圈",
        "标一下",
        "点一下",
        "标记",
        "标注",
        "点击",
        "移动到",
        "拖",
        "哪里",
        "位置",
        "坐标",
        "当前帧",
        "单帧",
        "截图",
        "不要视频",
        "point",
        "click",
        "move to",
        "locate",
        "highlight",
        "where",
        "cursor",
        "screenshot",
    ]
    .iter()
    .any(|s| lower.contains(s))
}

pub(crate) fn clip(o: &Observation) -> Option<Vec<Arc<RgbaImage>>> {
    trace("request");
    let win = o.active_window.as_ref()?;
    let t = o.captured_at.into_std();
    let history = HISTORY.lock().ok()?;
    trace(&format!("history {}", history.len()));
    let last = history.iter().rfind(|s| s.time <= t)?;
    if t.duration_since(last.time) > PERIOD * 2
        || last.view.screen != o.bounds
        || last.view.id.id != win.id
        || last.view.title != win.title
    {
        return None;
    }
    let frames: Vec<_> = history
        .iter()
        .filter(|s| s.time <= t && t.duration_since(s.time) <= PERIOD * 8)
        .map(|s| s.frame.clone())
        .collect();
    drop(history);
    trace(&format!("aligned {}", frames.len()));
    if frames.len() < 4 {
        return None;
    }
    let changes: Vec<_> = frames.windows(2).map(|p| motion(&p[0], &p[1])).collect();
    if changes.iter().filter(|v| **v).count() < 3 || !changes.iter().rev().take(2).any(|v| *v) {
        return None;
    }
    trace("changing");
    Some(frames)
}

pub(crate) fn encode(frames: Vec<Arc<RgbaImage>>) -> Option<String> {
    let path = std::env::var_os("DESKDIVE_MOTION_ENCODER")?;
    let (w, h) = frames.first()?.dimensions();
    let mut child = Command::new(path)
        .creation_flags(0x08000000)
        .args([
            "-nostdin",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgba",
            "-video_size",
            &format!("{w}x{h}"),
            "-framerate",
            "4",
            "-i",
            "pipe:0",
            "-an",
            "-threads",
            "2",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "frag_keyframe+empty_moov+default_base_moof",
            "-f",
            "mp4",
            "pipe:1",
        ])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .ok()?;
    let mut input = child.stdin.take()?;
    let mut output = child.stdout.take()?;
    let write =
        std::thread::spawn(move || frames.iter().try_for_each(|f| input.write_all(f.as_raw())));
    let read = std::thread::spawn(move || {
        let mut bytes = Vec::new();
        std::io::Read::read_to_end(&mut output, &mut bytes).map(|_| bytes)
    });
    let start = Instant::now();
    loop {
        match child.try_wait() {
            Ok(Some(status)) if status.success() => break,
            Ok(None) if start.elapsed() < Duration::from_secs(2) => {
                std::thread::sleep(Duration::from_millis(10))
            }
            _ => {
                let _ = child.kill();
                let _ = child.wait();
                return None;
            }
        }
    }
    write.join().ok()?.ok()?;
    let bytes = read.join().ok()?.ok()?;
    trace(&format!("mp4 {}", bytes.len()));
    (!bytes.is_empty()).then(|| STANDARD.encode(bytes))
}

pub(crate) fn still_current(before: &Observation, after: &Observation, point: NormPoint) -> bool {
    if before.bounds != after.bounds
        || before.frame.dimensions() != after.frame.dimensions()
        || before.monitors != after.monitors
        || before.active_window != after.active_window
    {
        return false;
    }
    let (w, h) = before.frame.dimensions();
    if w < 32 || h < 32 {
        return false;
    }
    let cx = (point.x * w as f64) as u32;
    let cy = (point.y * h as f64) as u32;
    let mut changed = 0;
    for y in (6..h - 6).step_by(3) {
        for x in (6..w - 6).step_by(3) {
            let a = before.frame.get_pixel(x, y);
            let b = after.frame.get_pixel(x, y);
            if (0..3).any(|i| a[i].abs_diff(b[i]) > 32) {
                if x.abs_diff(cx) < 48 && y.abs_diff(cy) < 48 {
                    return false;
                }
                changed += 1;
                if changed > w * h / 900 {
                    return false;
                }
            }
        }
    }
    true
}
