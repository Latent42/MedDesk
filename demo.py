import subprocess,sys,os,time
import tkinter as tk
from desktop_core import gui,api,identity,grab,infer,execute,point,validate

def demo(title):
    root=tk.Tk()
    root.title(title)
    root.geometry("600x300+130+120")
    root.configure(bg="#122947")
    tk.Label(root,text="ORBIT  731",font=("Segoe UI",26,"bold"),bg="#122947",fg="white").place(relx=.5,rely=.21,anchor="center")
    field=tk.Entry(root,font=("Segoe UI",19),justify="center")
    field.place(relx=.5,rely=.50,anchor="center",relwidth=.84,relheight=.29)
    note=tk.Label(root,text="Press Enter",font=("Segoe UI",14),fg="#76f1d4",bg="#122947")
    note.place(relx=.5,rely=.82,anchor="center")
    field.bind("<Button-1>",lambda e:root.title(title+" clicked"))
    def submit(e):
        note.config(text=field.get())
        root.title(title+" "+field.get())
    field.bind("<Return>",submit)
    root.after(120000,root.destroy)
    root.mainloop()

def check():
    token="MedGemmaCheck"+str(os.getpid())
    pos=api.GetCursorPos()
    proc=subprocess.Popen([sys.executable,__file__,token],env={k:v for k,v in os.environ.items() if k!="MEDGEMMA_API_KEY"})
    try:
        for _ in range(80):
            h=gui.FindWindow(None,token)
            if h and gui.IsWindowVisible(h): break
            time.sleep(.1)
        time.sleep(.6)
        t=identity(h)
        im=grab(t)
        print("capture",im.size,flush=True)
        start=time.monotonic()
        a=infer(im,"Read the three digits at the top and include them in message. Click the center of the white input box.")
        print("vision",a,"seconds",round(time.monotonic()-start,2),flush=True)
        assert "731" in a["message"] and validate(a)=="click"
        assert 80<a["x"]<920 and 360<a["y"]<640
        execute(t,im,a)
        time.sleep(.2)
        assert gui.GetWindowText(h)==token+" clicked"
        execute(t,grab(t),dict(action="type",text="测试Med42"))
        time.sleep(.3)
        execute(t,grab(t),dict(action="key",key="Enter"))
        time.sleep(.3)
        assert gui.GetWindowText(h)==token+" 测试Med42",repr(gui.GetWindowText(h))
        print("click + Unicode + Enter OK",flush=True)
        try: execute(t,im,a)
        except ValueError: print("stale frame blocked")
        else: raise AssertionError("stale frame accepted")
    finally:
        proc.terminate()
        proc.wait()
        api.SetCursorPos(pos)

if __name__=="__main__": demo(sys.argv[1])
