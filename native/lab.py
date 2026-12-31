import tempfile,subprocess as sp,time,os,sys,win32gui as g,win32api as a,win32process as wp,ctypes
from pathlib import Path
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
base=Path(__file__).resolve().parent
from contextlib import contextmanager
@contextmanager
def fixture():
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        log=Path(tmp)/"events"
        cursor=a.GetCursorPos()
        proc=sp.Popen([sys.executable,str(base/"fixture.py"),str(log)],env={k:v for k,v in os.environ.items() if k!="MEDGEMMA_API_KEY"})
        try:
            for _ in range(60):
                h=g.FindWindow(None,"DeskDive Native Lab")
                if h and wp.GetWindowThreadProcessId(h)[1]==proc.pid and g.IsWindowVisible(h):break
                time.sleep(.1)
            else: raise RuntimeError("No test window")
            if g.GetForegroundWindow()!=h:g.SetForegroundWindow(h)
            time.sleep(1.2)
            def targets():
                assert g.GetForegroundWindow()==h and wp.GetWindowThreadProcessId(h)[1]==proc.pid
                _,_,w,b=g.GetClientRect(h)
                for u in (.25,.75):
                    xy=g.ClientToScreen(h,(round(u*w),round(.5*b)))
                    assert g.GetAncestor(g.WindowFromPoint(xy),2)==h
                    yield xy
            yield h,log,targets
        finally:
            proc.terminate();proc.wait()
            a.SetCursorPos(cursor)

