"""Topmost, read-only medical image Q&A. Never sends keyboard or pointer input."""
import os,sys,threading,queue
from pathlib import Path
import hashlib
from image_qa import answer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop_core import tk,gui,identity,grab,win32process
NAVY='#132b40'
MINT='#a8ede2'
TEXT='#17334a'
TEAL='#006c62'
FONT='Microsoft YaHei UI'

class Bar:
    def __init__(self,r):
        self.r=r
        r.title('MedGemma | 影像问答')
        r.overrideredirect(True)
        r.attributes('-topmost',True)
        r.configure(bg=NAVY)
        self.width=min(r.winfo_screenwidth()-24,740)
        self.x=(r.winfo_screenwidth()-self.width)//2
        self.y=12
        self.q=queue.Queue()
        self.version=0
        self.history=[]
        self.target=None
        self.last_frame=None
        self.busy=False
        self.header=tk.Frame(r,bg=NAVY)
        self.header.pack(fill='x',padx=9,pady=5)
        title=tk.Label(self.header,text='MedGemma  影像问答',fg=MINT,bg=NAVY,font=(FONT,10,'bold'))
        title.pack(side='left',padx=5)
        self.name=tk.Label(self.header,text='当前页面',bg=NAVY,fg='#c3d5e3',font=(FONT,9),anchor='w')
        self.name.pack(side='left',padx=6)
        for obj in (self.header,title,self.name):
            obj.bind('<Button-1>',lambda e:setattr(self,'origin',(e.x_root-self.x,e.y_root-self.y)))
            obj.bind('<B1-Motion>',self.move)
            obj.configure(cursor='fleur')
        def button(f,text,action,side='right',bg=NAVY,fg='white'):
            b=tk.Button(f,text=text,command=action,fg=fg,bg=bg,relief='flat',bd=0,padx=7,pady=4,font=(FONT,9),cursor='hand2',activebackground='#28526b',activeforeground='white')
            b.pack(side=side,padx=1)
            return b
        button(self.header,'✕',r.destroy)
        self.fold=button(self.header,'收起',self.toggle)
        self.body=tk.Frame(r,bg='white')
        self.body.pack(fill='both',expand=True,padx=2,pady=(0,2))
        self.foot=tk.Frame(self.body,bg='#edf4f7')
        self.foot.pack(side='bottom',fill='x')
        self.go=button(self.foot,'发送  ↵',self.send,bg=TEAL)
        button(self.foot,'清空',self.clear,bg='#edf4f7',fg=TEAL)
        self.note=tk.Label(self.foot,bg='#edf4f7',fg='#466177',font=(FONT,9),anchor='w',padx=12)
        self.note.pack(side='left',expand=True,fill='x')
        self.box=tk.Text(self.body,wrap='char',fg=TEXT,bg='white',height=2,width=1,bd=0,highlightthickness=0,padx=14,pady=10,font=(FONT,12),spacing2=4,insertbackground=TEAL)
        self.box.pack(fill='both',expand=True)
        self.box.tag_config('prompt',foreground=TEAL,font=(FONT,10,'bold'),spacing3=6)
        self.box.tag_config('answer',foreground=TEXT,spacing3=4)
        self.box.bind('<Return>',self.enter)
        self.box.bind('<KP_Enter>',self.enter)
        self.box.bind('<FocusIn>',self.focus)
        self.box.bind('<Control-Return>',self.enter)
        self.box.bind('<KeyPress>',self.edit,add='+')
        r.bind('<Escape>',lambda e:self.toggle())
        self.expanded=True
        self.clear()
        self.track()
        self.r.after(120,self.poll)
    def layout(self,h):
        self.h=h
        self.y=max(0,min(self.y,self.r.winfo_screenheight()-h-42))
        self.r.geometry(f'{self.width}x{h}+{self.x}+{self.y}')
    def move(self,e):
        self.x=max(0,min(self.r.winfo_screenwidth()-self.width,e.x_root-self.origin[0]))
        self.y=e.y_root-self.origin[1]
        self.layout(self.h)
    def toggle(self):
        if self.expanded:
            self.saved=self.h
            self.body.pack_forget()
            self.fold.config(text='展开')
            self.layout(self.header.winfo_height()+10)
        else:
            self.body.pack(fill='both',expand=True,padx=2,pady=(0,2))
            self.fold.config(text='收起')
            self.layout(self.saved)
        self.expanded=not self.expanded
    def track(self):
        self.r.after(120,self.track)
        try:
            h=gui.GetForegroundWindow()
            if h and win32process.GetWindowThreadProcessId(h)[1]!=os.getpid():
                if gui.GetClassName(h) in ('Progman','WorkerW','Shell_TrayWnd','Shell_SecondaryTrayWnd'):
                    self.target=None
                else:
                    self.target=identity(h)
            if self.target:
                h=self.target[0]
                if not gui.IsWindow(h) or not gui.IsWindowVisible(h) or gui.IsIconic(h) or identity(h)!=self.target:
                    self.target=None
            title=gui.GetWindowText(self.target[0]) if self.target else ''
            if not self.busy:
                self.name.config(text=('·  '+title[:34]+('…' if len(title)>34 else '')) if title else '请先点一下要看的页面')
        except Exception:
            self.target=None
    def clear(self):
        if not self.expanded:self.toggle()
        self.version+=1
        self.busy=False
        self.history=[]
        self.box.config(state='normal')
        self.box.delete('1.0','end')
        self.box.mark_set('startq','1.0')
        self.box.mark_gravity('startq','left')
        self.go.config(text='发送  ↵')
        self.note.config(text='回车提问  ·  仅发送当前窗口画面至远程模型')
        self.layout(118)
    def focus(self,e):
        if not self.busy and self.history:
            self.box.mark_set('insert','end-1c')
    def edit(self,e):
        if self.busy or not self.history or e.state&4:return
        if e.keysym=='BackSpace' and self.box.compare('insert','<=','startq'):return 'break'
        if e.char and e.char.isprintable() and self.box.compare('insert','<','startq'):
            self.box.tag_remove('sel','1.0','end')
            self.box.mark_set('insert','end-1c')
    def enter(self,e):
        if e.state&1:return
        if not self.busy:self.send()
        return 'break'
    def send(self):
        if self.busy:
            self.clear();return
        if not self.target:
            self.note.config(text='请先点击要看的页面，再回到这里提问。')
            return
        q=self.box.get('startq','end-1c').strip()
        if not q:
            self.note.config(text='请输入问题，例如「当前的图像是什么？」')
            self.box.focus_set();return
        self.busy=True
        self.go.config(text='取消')
        self.note.config(text='MedGemma 2 正在解读图像…')
        self.box.config(state='disabled')
        token,src,hist=self.version,self.target,self.history[-4:]
        prev=self.last_frame
        def work():
            try:
                im=grab(src)
                if not any(lo!=hi for lo,hi in im.getextrema()):
                    raise ValueError('当前窗口画面为空')
                sig=(src,im.size,hashlib.sha256(im.tobytes()).digest())
                reply,elapsed=answer(im,q,hist if sig==prev else [])
                result=reply,elapsed,sig
            except Exception as e:result=e
            self.q.put((token,q,result))
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        self.r.after(100,self.poll)
        if self.q.empty():return
        token,q,result=self.q.get()
        if token!=self.version:return
        self.box.config(state='normal')
        self.busy=False
        self.go.config(text='发送  ↵')
        if isinstance(result,Exception):
            self.note.config(text='请确认页面可见后重试  ·  '+str(result)[:35])
            return
        reply,elapsed,sig=result
        if self.last_frame!=sig:self.history=[]
        self.last_frame=sig
        self.history.extend([dict(role='user',content=q),dict(role='assistant',content=reply)])
        self.box.delete('1.0','end')
        self.box.insert('end',q+'\n','prompt')
        self.box.insert('end',reply.replace('**','')+'\n\n','answer')
        self.box.mark_set('startq','end-1c')
        self.box.mark_gravity('startq','left')
        self.box.mark_set('insert','end-1c')
        self.box.yview_moveto(0)
        self.note.config(text=f'{elapsed:.1f} 秒  ·  下方空行可继续追问，回车发送  ·  仅供研究')
        height=min(int(self.r.winfo_screenheight()*.48),170+28*sum(1+len(line)//38 for line in reply.splitlines()))
        if self.expanded:self.layout(height)
        else:self.saved=height

if __name__=='__main__':
    r=tk.Tk()
    bar=Bar(r)
    r.mainloop()
