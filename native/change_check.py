"""Display test images without labels; record actual native DeskDive actions. No API client."""
from pathlib import Path
import ctypes,json,subprocess as sp,threading,time,sys
import tkinter as tk
from PIL import Image,ImageTk
import win32api as a,win32gui as g,win32process
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
base=Path(__file__).resolve().parent
exe=str(base.parent/'desktop/DeskDive/deskdive.exe')
config=base/'point.toml'
if (base/'hud.enabled').exists() and (base.parent/'desktop/DeskDive-HUD/deskdive.exe').exists():
    exe=str(base.parent/'desktop/DeskDive-HUD/deskdive.exe')
    config=base/'hud.toml'
def pill(pid):
    sizes=[]
    def measure(h,_):
        if g.IsWindowVisible(h) and g.GetClassName(h)=='DeskDive.Layer' and win32process.GetWindowThreadProcessId(h)[1]==pid:
            x,y,r,b=g.GetWindowRect(h)
            if 100<r-x<1100 and 30<b-y<700:
                sizes.append([x,y,r-x,b-y])
    g.EnumWindows(measure,None)
    return sizes
def status():
    return json.loads(sp.check_output([exe,'--json','session','status']))['status']
def trial(path,offset,prompt,stimulus=None):
    root=tk.Tk()
    root.title('Image')
    root.attributes('-fullscreen',True)
    root.attributes('-topmost',True)
    root.configure(bg='black')
    if stimulus is None:
        with Image.open(path) as src:
            img=src.convert('RGB')
    else:
        img=stimulus
    img.thumbnail((760,800))
    scale=min(760/img.width,800/img.height)
    pic=ImageTk.PhotoImage(img.resize((round(img.width*scale),round(img.height*scale))))
    x=offset;y=(1080-pic.height())//2
    tk.Label(root,image=pic,bd=0).place(x=x,y=y)
    root.update()
    h=g.GetParent(root.winfo_id())
    results=[]
    def worker():
        p=None
        try:
            time.sleep(.6)
            assert len(a.EnumDisplayMonitors())==1 and g.GetWindowRect(h)==(0,0,1920,1080)
            assert all(g.GetAncestor(g.WindowFromPoint((xx,yy)),2)==h for xx in [x+20,x+pic.width()//2,x+pic.width()-20] for yy in (y+20,y+pic.height()-20))
            info=status()
            old=info['session']
            pid=info['instance']['pid']
            assert old['state']=='ready'
            pos=a.GetCursorPos()
            p=sp.Popen([exe,'--config',str(config),'run','--text-only','--prompt',prompt],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.STDOUT)
            end=time.monotonic()+45
            while time.monotonic()<end:
                time.sleep(.38)
                s=status()['session']
                if s['generation_id']!=old['generation_id'] and s['state'] in ('ready','paused','terminated'): break
            px,py=a.GetCursorPos()
            report=dict(image=path.name,rect=[x,y,pic.width(),pic.height()],before=pos,after=[px,py],relative=[round((px-x)/pic.width(),3),round((py-y)/pic.height(),3)],revision_delta=s['scene_revision']-old['scene_revision'],state=s['state'])
            if s['generation_id']==old['generation_id'] or s['state']!='ready':
                raise RuntimeError(f'Trial incomplete: {report}')
            time.sleep(.5)
            report['hud']=pill(pid)
            results.append(report)
        except Exception:
            import traceback
            traceback.print_exc()
        finally:
            if p and p.poll() is None:
                try:p.communicate(b'quit\n',timeout=4)
                except sp.TimeoutExpired:p.kill();p.wait()
            root.after(0,root.destroy)
    threading.Thread(target=worker,daemon=True).start()
    root.mainloop()
    if not results:
        raise RuntimeError('No completed observation')
    return results[0]

def oct_trials(folder,cysts=False,compound=False):
    import numpy as np
    # Predefined cases, filenames and right-hand masks stay outside the window.
    cases=['1/16.png','2/19.png','3/18.png','5/10.png','6/25.png']
    for i,case in enumerate(cases):
        with Image.open(folder/case) as src:
            assert src.size==(1024,512)
            img=src.crop((0,0,512,512)).convert('RGB')
            mask=np.asarray(src.convert('RGB'))[:,512:]
        color=[0,0,255] if cysts else [255,0,0]
        ys,xs=np.where((mask==color).all(axis=2))
        assert len(xs)>0
        target='视网膜内囊腔中心' if cysts else '黄斑裂孔中心'
        prompt='指出病灶位置并分析该疾病' if compound else f'请用鼠标指出这张 OCT 上的{target}，不要点击。'
        report=trial(Path(case),[96,1064,580,1064,96][i],prompt,img)
        left,top,w,h=report['rect']
        px,py=report['after']
        x,y=int((px-left+.5)*512//w),int((py-top+.5)*512//h)
        moved=tuple(report['before'])!=(px,py)
        if compound:
            # An unspecified lesion does not imply a particular mask class.
            report.update(case=case,position=[x,y],moved=moved,
                          mask_rgb=mask[y,x].tolist() if 0<=x<512 and 0<=y<512 else None)
            print(json.dumps(report),flush=True)
            continue
        report.update(case=case,position=[x,y],moved=moved,
                      hit=bool(moved and ((xs==x)&(ys==y)).any()),
                      distance_px=round(float(np.hypot(xs-x,ys-y).min()),1) if moved else None,
                      center_baseline=bool(((xs==256)&(ys==256)).any()))
        print(json.dumps(report),flush=True)

def sequence():
    """Switch images, then switch targets on the same image without a session reset."""
    from PIL import ImageDraw,ImageFont
    def run(img,digit,prompt,x,y,radius,circle):
        report=trial(Path(digit),580,prompt,img)
        tx,ty=580+x,160+y
        px,py=report['after']
        dx,dy=px-tx,py-ty
        inside=dx*dx+dy*dy<=radius*radius if circle else max(abs(dx),abs(dy))<=radius
        report.update(target=[tx,ty],moved=list(report['before'])!=[px,py],inside=inside)
        print(json.dumps(report),flush=True)
    for x,y,color,digit,prompt in [
        (180,200,'red','37','用鼠标指出红色圆形并分析里面的数字是什么'),
        (570,560,'blue','82','用鼠标指出蓝色方块并说明其中的数字'),
        (180,200,'red','56','指出红色圆形中心并描述里面的数字')]:
        img=Image.new('RGB',(760,760),'white')
        draw=ImageDraw.Draw(img)
        (draw.ellipse if color=='red' else draw.rectangle)((x-127,y-127,x+127,y+127),fill=color)
        draw.text((x,y),digit,font=ImageFont.truetype('arial.ttf',124),fill='white',anchor='mm')
        run(img,digit,prompt,x,y,127,color=='red')
    img=Image.new('RGB',(760,760),'white')
    draw=ImageDraw.Draw(img)
    draw.ellipse((36,72,316,352),fill='red')
    draw.rectangle((450,416,730,696),fill='blue')
    for xy,num in [((176,212),'43'),((590,556),'91')]:
        draw.text(xy,num,font=ImageFont.truetype('arial.ttf',128),fill='white',anchor='mm')
    run(img.copy(),'91','用鼠标指出蓝色方块并分析里面的数字是什么',590,556,140,False)
    run(img.copy(),'43','用鼠标指出红色圆形并分析里面的数字是什么',176,212,140,True)

def controls():
    import random
    from PIL import ImageDraw,ImageFont
    for number in random.sample(range(100,1000),2):
        img=Image.new('RGB',(760,760),'white')
        ImageDraw.Draw(img).text((380,380),str(number),font=ImageFont.truetype('arial.ttf',160),fill='black',anchor='mm')
        print(trial(Path('digits'),580,'画面中的三位数字是多少？',img),number,flush=True)
    for x,y in [(145,190),(610,565)]:
        img=Image.new('RGB',(760,760),'white')
        ImageDraw.Draw(img).ellipse((x-55,y-55,x+55,y+55),fill='red')
        report=trial(Path('circle'),580,'用鼠标指出红色圆点的中心，不要点击。',img)
        px,py=report['after']
        report['target']=[580+x,160+y]
        report['hit']=report['before']!=report['after'] and (px-580-x)**2+(py-160-y)**2<=55**2
        print(report,flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['--sequence']:
        sequence()
        sys.exit()
    if len(sys.argv)==3 and sys.argv[1] in ('--oct','--cysts','--compound'):
        oct_trials(Path(sys.argv[2]),sys.argv[1]=='--cysts',sys.argv[1]=='--compound')
        sys.exit()
    if sys.argv[1:]==['--controls']:
        controls()
        sys.exit()
    for i,path in enumerate(sys.argv[1:]):
        print(json.dumps(trial(Path(path),[96,1064][i%2],'用鼠标指出当前图像最明显的异常区域，不要点击。')),flush=True)
