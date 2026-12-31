"""Exercise the panel callbacks against a disposable window."""
import panel as p
import os,subprocess,sys,time
r=p.tk.Tk()
panel=p.Panel(r)
title="PanelTest"+str(os.getpid())
proc=subprocess.Popen([sys.executable,"demo.py",title],env={k:v for k,v in os.environ.items() if k!="MEDGEMMA_API_KEY"})
pos=p.api.GetCursorPos()
def wait(n):
    end=time.monotonic()+n
    while time.monotonic()<end:
        r.update()
        time.sleep(.02)
def result():return panel.output.get("1.0","end").strip()
try:
    wait(1.5)
    panel.refresh()
    h=p.gui.FindWindow(None,title)
    panel.pick.current(panel.handles.index(h))
    panel.choose(None)
    wait(.7)
    assert panel.live is not None,result()
    if "MEDGEMMA_API_KEY" in os.environ:
        panel.auto.set(True)
        panel.toggle()
        wait(.6)
        for _ in range(350):
            if not panel.busy:break
            wait(.2)
        print("read:",result(),flush=True)
        assert panel.auto.get() and not panel.pending and not panel.busy and "731" in result()
        panel.cancel()
        panel.question.insert(0,"点击白色输入框的中心")
        panel.ask()
        for _ in range(350):
            if not panel.busy:break
            wait(.2)
        assert panel.pending,result()
        a=panel.pending[0]
        print("action:",a,flush=True)
        assert a["action"]=="click" and 80<a["x"]<920 and 360<a["y"]<640
    else:
        panel.canvas.event_generate("<Button-1>",x=panel.canvas.winfo_width()//2,y=panel.canvas.winfo_height()//2)
    assert panel.pending and p.gui.GetWindowText(h)==title
    panel.ok.invoke()
    wait(.7)
    print(result())
    assert p.gui.GetWindowText(h)==title+" clicked"
    for a in [dict(action="type",text="面板42"),dict(action="key",key="Enter")]:
        panel.stage(a)
        panel.ok.invoke()
        wait(.8)
        print(result())
    assert p.gui.GetWindowText(h)==title+" 面板42",p.gui.GetWindowText(h)
    print("Panel OK")
finally:
    proc.terminate()
    proc.wait()
    p.api.SetCursorPos(pos)
    r.destroy()
