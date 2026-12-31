"""End-to-end tests on an already started MedDesk HUD. Sends only synthetic desktop prompts."""
import subprocess as sp, sys, time, tkinter as tk, threading
from change_check import a,g,config,exe,status,pill

root=tk.Tk()
root.title("MedDesk Test")
root.attributes('-fullscreen',True)
root.attributes('-topmost',True)
w,h=a.GetSystemMetrics(0),a.GetSystemMetrics(1)
c=tk.Canvas(root,width=w,height=h,highlightthickness=0,bg='#212532')
c.pack()
dot=c.create_oval(0,0,0,0,fill='#26aaff',outline='')
state=['still']
def animate():
    x=int(w*(.2+.6*((time.monotonic()*.43)%1))) if state[0]=='moving' else w//2
    y=h//2
    c.coords(dot,x-140,y-140,x+140,y+140)
    root.after(45,animate)
animate()
root.update()
hwnd=g.GetParent(root.winfo_id())
success=False

def worker():
    global success
    try:
        assert len(a.EnumDisplayMonitors())==1 and g.GetWindowRect(hwnd)==(0,0,w,h)
        cases=[('still','只回答画面中的圆形是什么颜色。'),('moving','蓝色圆形在做什么？只用一句话回答。'),('moving','只说蓝色圆形的位置，不要操作鼠标。'),('switch','画面主要是什么颜色？只回答颜色。'),('still','蓝色圆形在做什么？只用一句话回答。')]
        if '--point' in sys.argv:
            cases=[('still','请用鼠标指出蓝色圆的中心，不要点击。'),
                   ('moving','请用鼠标指出蓝色圆的中心，不要点击。'),
                   ('still','只回答圆形颜色。')]
        for i,(mode,prompt) in enumerate(cases):
            state[0]='moving' if mode=='switch' else mode
            time.sleep(2.6)
            if mode=='switch':
                root.title('Changed window title')
                state[0]='still'
                time.sleep(.28)
            assert g.GetForegroundWindow()==hwnd
            assert all(g.GetAncestor(g.WindowFromPoint((x,y)),2)==hwnd for x in (100,w//2,w-100) for y in (h//3,h//2,h-90))
            s=status()
            assert s['session']['state']=='ready'
            before=a.GetCursorPos()
            t=time.monotonic()
            p=sp.Popen([exe,'--config',str(config),'run','--text-only','--prompt',prompt],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.STDOUT)
            try:
                while time.monotonic()-t<45:
                    time.sleep(.25)
                    current=status()['session']
                    if current['generation_id']!=s['session']['generation_id'] and current['state'] in ('ready','paused','terminated'):
                        break
                print(i,mode,current['state'],round(time.monotonic()-t,2),pill(s['instance']['pid']),flush=True)
                if '--point' in sys.argv:
                    print('cursor',before,a.GetCursorPos(),flush=True)
                assert current['state']=='ready' and current['generation_id']!=s['session']['generation_id']
            finally:
                p.communicate(b'quit\n',timeout=8)
        success=True
    finally:
        root.after(0,root.destroy)

root.after(400,lambda:threading.Thread(target=worker,daemon=True).start())
root.mainloop()
sys.exit(0 if success else 1)
