"""MedGemma window preview and single-step desktop control."""
from desktop_core import (tk,ttk,gui,api,win32process,ImageTk,identity,grab,delta,
    infer,validate,execute,point,POINTER,KEYS,os,sys,threading,queue,time)
import subprocess

BG="#f1f5f9"
INK="#112941"
TEAL="#08776c"
MUTED="#50667a"
NAMES={"click":"单击","double":"双击","right":"右击","type":"输入","key":"按键","scroll_up":"上滚","scroll_down":"下滚"}

class Panel:
    def __init__(self,r):
        self.r=r
        r.title("MedGemma · 桌面助手")
        r.configure(bg=BG)
        r.attributes("-topmost",True)
        r.geometry(f"450x710+{max(0,r.winfo_screenwidth()-490)}+36")
        r.minsize(390,610)
        r.option_add("*Font",("Microsoft YaHei UI",10))
        self.target=self.live=self.pending=self.last=self.photo=None
        self.epoch=0
        self.results=queue.Queue()
        self.busy=False
        self.next=0
        self.auto=tk.BooleanVar()
        self.pin=tk.BooleanVar(value=True)
        def row(bg=BG,pad=14,gap=4):
            f=tk.Frame(r,bg=bg)
            f.pack(fill="x",padx=pad,pady=gap)
            return f
        def btn(f,label,fn,color="white",fg=INK,side="left"):
            b=tk.Button(f,text=label,command=fn,bg=color,fg=fg,relief="flat",bd=0,padx=9,pady=5,cursor="hand2",activebackground="#bce8e2")
            b.pack(side=side,padx=2)
            return b
        head=row(INK,0,0)
        tk.Label(head,text="  MedGemma",font=("Segoe UI",16,"bold"),bg=INK,fg="white",pady=11).pack(side="left")
        tk.Label(head,text="  /  桌面助手",fg="#98dfda",bg=INK).pack(side="left")
        tk.Checkbutton(head,text="置顶",variable=self.pin,command=lambda:r.attributes("-topmost",self.pin.get()),bg=INK,fg="white",selectcolor=INK,activebackground=INK,activeforeground="white").pack(side="right",padx=10)
        f=row(gap=9)
        btn(f,"刷新",self.refresh,side="right")
        btn(f,"练习窗",self.practice,side="right")
        self.pick=ttk.Combobox(f,state="readonly",width=15)
        self.pick.pack(fill="x",expand=True,side="left",ipady=4)
        self.pick.bind("<<ComboboxSelected>>",self.choose)
        self.canvas=tk.Canvas(r,bg="#142d46",height=185,highlightthickness=0,cursor="crosshair")
        self.canvas.pack(fill="both",expand=True,padx=16)
        self.canvas.bind("<Button-1>",self.mark)
        f=row()
        self.status=tk.Label(f,text="未选择窗口",fg=TEAL,bg=BG)
        self.status.pack(side="left")
        tk.Checkbutton(f,text="连续解读",variable=self.auto,bg=BG,fg=INK,command=self.toggle).pack(side="right")
        tk.Label(r,text="提问或连续解读会将选定窗口画面发送到 SSH 服务器",fg=MUTED,bg=BG,font=("Microsoft YaHei UI",9)).pack(anchor="w",padx=16)
        self.output=tk.Text(r,height=4,wrap="char",bg="white",fg=INK,bd=0,padx=10,pady=8,relief="flat",spacing2=2)
        self.output.pack(fill="x",padx=16,pady=6)
        self.say("请选择目标窗口，或打开练习窗。可直接点预览标记位置，再确认执行。按 Esc 取消并停止连续解读。")
        f=row()
        self.askbtn=btn(f,"发送",self.ask,TEAL,"white","right")
        self.question=ttk.Entry(f)
        self.question.pack(side="left",fill="x",expand=True,ipady=5)
        self.question.bind("<Return>",lambda e:self.ask())
        f=row()
        btn(f,"解读画面",lambda:self.ask("用中文简要说明当前窗口的内容和状态。",True))
        btn(f,"输入上方文字",lambda:self.stage(dict(action="type",text=self.question.get())))
        self.key=ttk.Combobox(f,values=list(KEYS),state="readonly",width=8)
        self.key.current(0)
        self.key.pack(side="left",padx=3,ipady=4)
        btn(f,"按键",lambda:self.stage(dict(action="key",key=self.key.get())))
        f=row()
        self.mode=tk.StringVar(value="click")
        for k in POINTER:
            tk.Radiobutton(f,text=NAMES[k],variable=self.mode,value=k,bg=BG,fg=INK,command=self.revise).pack(side="left")
        self.review=tk.Label(r,text="尚无待执行动作",bg="#e1ebf3",fg=INK,anchor="w",padx=10,pady=7,wraplength=370)
        self.review.pack(fill="x",padx=16,pady=4)
        f=row(gap=8)
        btn(f,"停止 / 取消",self.cancel)
        self.ok=btn(f,"确认执行",self.apply,TEAL,"white","right")
        self.ok.config(state="disabled")
        r.bind("<Escape>",lambda e:self.cancel())
        self.refresh()
        self.tick()
    def say(self,msg):
        self.output.config(state="normal")
        self.output.delete("1.0","end")
        self.output.insert("end",msg)
        self.output.config(state="disabled")
    def refresh(self):
        self.cancel()
        self.live=self.target=None
        self.handles=[]
        labels=[]
        def visit(h,_):
            if gui.IsWindowVisible(h) and not gui.IsIconic(h) and win32process.GetWindowThreadProcessId(h)[1]!=os.getpid():
                name=gui.GetWindowText(h)
                if name and name!="Program Manager":
                    self.handles.append(h)
                    labels.append(name[:90])
        gui.EnumWindows(visit,None)
        self.pick.config(values=labels)
        self.pick.set("选择要观察的窗口")
        self.canvas.delete("all")
        self.canvas.create_text(28,50,text="等待选择窗口",anchor="w",fill="#b7d6e5",font=("Microsoft YaHei UI",14))
        self.canvas.create_text(28,88,text="默认仅在本机预览 · 未开启连续解读",anchor="w",fill="#91b5cb")
        self.status.config(text="未选择窗口")
    def practice(self):
        proc=subprocess.Popen([sys.executable,os.path.join(os.path.dirname(__file__),"demo.py"),"MedGemma Practice"],env={k:v for k,v in os.environ.items() if k!="MEDGEMMA_API_KEY"})
        self.refresh()
        def select_demo():
            if self.target:return
            self.refresh()
            for i,h in enumerate(self.handles):
                if win32process.GetWindowThreadProcessId(h)[1]==proc.pid:
                    self.pick.current(i)
                    self.choose(None)
                    break
        self.r.after(1200,select_demo)
    def choose(self,e):
        self.cancel()
        self.live=None
        self.canvas.delete("all")
        self.target=identity(self.handles[self.pick.current()])
        self.say("本地预览中。输入问题或指令，例如「点击白色输入框」。请核对红色标记后再执行。")
    def clear(self):
        self.pending=None
        self.ok.config(state="disabled")
        self.review.config(text="尚无待执行动作")
    def cancel(self):
        self.epoch+=1
        self.auto.set(False)
        self.clear()
        self.last=None
    def toggle(self):
        if self.auto.get() and self.target:
            self.clear()
            self.epoch+=1
            self.last=None
            self.next=0
        else:self.cancel()
    def ask(self,q=None,read=False):
        if self.busy or self.live is None or self.pending:
            self.say("请先选择有效窗口，等待推理结束或取消待执行动作。")
            return
        if not q:q=self.question.get().strip() or "请简要描述当前画面。"
        if not read:self.auto.set(False)
        epoch,im=self.epoch,self.live
        self.busy=True
        self.last=im
        self.askbtn.config(state="disabled")
        self.started=time.monotonic()
        def work():
            try: result=infer(im,q,read)
            except Exception as err: result=err
            self.results.put((epoch,im,result))
        threading.Thread(target=work,daemon=True).start()
    def receive(self):
        epoch,im,a=self.results.get_nowait()
        self.busy=False
        self.askbtn.config(state="normal")
        self.next=time.monotonic()+3
        if epoch!=self.epoch:return
        if isinstance(a,Exception):
            self.auto.set(False)
            self.say("推理失败，请重试。"+str(a)[:140])
            return
        if a.get("action")=="answer":
            self.say(a["message"]+f"  ·  {time.monotonic()-self.started:.1f} 秒")
        else:
            self.say("模型已提出下一步，尚未执行。请核对目标和操作，可点预览修正坐标。")
            self.stage(a,im)
    def draw(self,im):
        c=self.canvas
        p=im.copy()
        p.thumbnail((max(1,c.winfo_width()),max(1,c.winfo_height())))
        self.photo=ImageTk.PhotoImage(p)
        x=(c.winfo_width()-p.width)//2
        y=(c.winfo_height()-p.height)//2
        self.rect=(x,y,p.width,p.height)
        c.delete("all")
        c.create_image(x,y,image=self.photo,anchor="nw")
        if self.pending and self.pending[0]["action"] in POINTER:
            a=self.pending[0]
            u=x+p.width*a["x"]/1000
            v=y+p.height*a["y"]/1000
            c.create_oval(u-10,v-10,u+10,v+10,outline="#ff4343",width=3)
            c.create_oval(u-2,v-2,u+2,v+2,fill="red",outline="white")
    def mark(self,e):
        if self.live is None or not self.photo:return
        x,y,w,h=self.rect
        if x<=e.x<x+w and y<=e.y<y+h:
            self.stage(dict(action=self.mode.get(),x=round((e.x-x)*1000/w),y=round((e.y-y)*1000/h)),self.pending[1] if self.pending else self.live)
    def revise(self):
        if self.pending and self.pending[0]["action"] in POINTER:
            self.stage(dict(self.pending[0],action=self.mode.get()),self.pending[1])
    def stage(self,a,im=None):
        if self.live is None:return
        self.cancel()
        try:k=validate(a)
        except ValueError as e:self.say(str(e));return
        im=im or self.live
        self.pending=(a,im)
        if k in POINTER:self.mode.set(k)
        detail=str(point(im,a)) if k in POINTER else repr(a["text"]) if k=="type" else a["key"]
        self.review.config(text=f"待确认  ·  {NAMES[k]}  {detail}")
        self.ok.config(state="normal")
        self.draw(im)
    def apply(self):
        if not self.pending:return
        a,im=self.pending
        self.cancel()
        try:
            self.r.attributes("-topmost",False)
            self.r.withdraw()
            self.r.update_idletasks()
            execute(self.target,im,a)
            self.say("已发送"+NAMES[a["action"]]+"。请在预览中核对结果。")
        except Exception as e:self.say("操作未完成："+str(e))
        finally:
            self.r.deiconify()
            self.r.attributes("-topmost",self.pin.get())
    def tick(self):
        self.r.after(450,self.tick)
        if api.GetAsyncKeyState(27)&32768:self.cancel()
        if not self.results.empty():self.receive()
        if not self.target:return
        try:
            if self.pending:
                self.status.config(text="已冻结 · 请核对动作")
                self.draw(self.pending[1])
                return
            self.live=grab(self.target)
            self.draw(self.live)
            if self.auto.get() and not self.busy and time.monotonic()>=self.next and (self.last is None or delta(self.last,self.live)>.65):
                self.ask("用一两句话描述当前画面及重要状态。",True)
            self.status.config(text=f"模型解读中 · {int(time.monotonic()-self.started)} 秒" if self.busy else "实时预览  ·  %d × %d"%self.live.size)
        except Exception as e:
            self.cancel()
            self.live=self.target=None
            self.canvas.delete("all")
            self.status.config(text="捕获暂停")
            self.say(str(e)+"。请刷新窗口列表。")

if __name__=="__main__":
    if "--test" in sys.argv:
        from demo import check
        check()
    else:
        root=tk.Tk()
        Panel(root)
        root.mainloop()
