import ctypes as c, uuid, time, subprocess as sp, tkinter as tk, threading, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from change_check import status,exe,base,g,a,pill
cfg=base/'voice-playback.toml'
def guid(value):return c.create_string_buffer(uuid.UUID(value).bytes_le)
ptr=c.c_void_p
def call(p,i,*args):
    method=c.cast(p,c.POINTER(c.POINTER(ptr))).contents[i]
    proto=c.WINFUNCTYPE(c.HRESULT,ptr,*[type(x) for x in args])
    proto(method)(p,*args)
def meter():
    c.windll.ole32.CoInitialize(None)
    enum,device,m=ptr(),ptr(),ptr()
    c.oledll.ole32.CoCreateInstance(guid("BCDE0395-E52F-467C-8E3D-C4579291692E"),None,1,guid("A95664D2-9614-4F35-A746-DE8DB63617E6"),c.byref(enum))
    call(enum,4,c.c_int(0),c.c_int(1),c.pointer(device))
    call(device,3,c.cast(guid("C02216F6-8C67-4B5B-9D00-D008E73E0064"),ptr),c.c_int(23),ptr(),c.pointer(m))
    def peak():
        x=c.c_float()
        call(m,3,c.pointer(x))
        return x.value
    return peak
if __name__=='__main__' and '--meter' in sys.argv:
    print(meter()());sys.exit()

success=False
def worker():
    global success
    try:
        peak=meter()
        def wait_sound(seconds, watch=False):
            check=time.monotonic()
            until=time.monotonic()+seconds
            while time.monotonic()<until:
                if peak()>.003:return True
                if watch and time.monotonic()>check:
                    check=time.monotonic()+.5
                    if status()['session']['state'] in ('paused','terminated'):
                        raise RuntimeError("Session interrupted")
                time.sleep(.02)
            return False
        def ctl(cmd):sp.check_call([exe,'--config',str(cfg),'session',cmd])
        assert not wait_sound(.6),'Need quiet output'
        for i,prompt in enumerate(['用三句话详细描述画面中三个图形的形状、位置和颜色，约六十字。','只回答画面中的三位数字。']):
            s=status()
            assert s['session']['state']=='ready'
            assert s['instance']['pid']==int(sys.argv[1])
            assert len(a.EnumDisplayMonitors())==1 and g.GetWindowRect(h)==(0,0,1920,1080)
            assert all(g.GetAncestor(g.WindowFromPoint(pt),2)==h for pt in [(50,200),(965,555),(1700,900)])
            started=time.monotonic()
            proc=sp.Popen([exe,'--config',str(cfg),'run','--text-only','--prompt',prompt],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.STDOUT)
            try:
                assert wait_sound(22, True),'No output'
                print('first audible',round(time.monotonic()-started,3),pill(s['instance']['pid']),flush=True)
                if not i:
                    time.sleep(.35)
                    assert status()['session']['state'] in ('ready','running')
                    mark=time.monotonic()
                    ctl('pause')
                    print('pause returned',round(time.monotonic()-mark,3),flush=True)
                    time.sleep(.25)
                    assert not wait_sound(2.5),'Unexpected playback after pause'
                    assert status()['session']['state']=='paused'
                    print('quiet after pause',flush=True)
                    ctl('resume')
                else:
                    time.sleep(4)
                    print('final state',status()['session']['state'],flush=True)
            finally:
                try:proc.communicate(b'quit\n',timeout=4)
                except sp.TimeoutExpired:proc.kill()
        success=True
    finally:root.after(0,root.destroy)
if __name__=='__main__':
    root=tk.Tk()
    root.attributes('-fullscreen',True)
    root.attributes('-topmost',True)
    canvas=tk.Canvas(root,bg='white')
    canvas.pack(fill='both',expand=True)
    canvas.create_oval(250,400,550,700,fill='red')
    canvas.create_rectangle(810,400,1110,700,fill='blue')
    canvas.create_polygon(1350,700,1650,700,1500,400,fill='green')
    canvas.create_text(960,250,text='417',font=('Arial',95))
    root.update()
    h=g.GetParent(root.winfo_id())
    threading.Thread(target=worker).start()
    root.mainloop()
    sys.exit(0 if success else 1)
