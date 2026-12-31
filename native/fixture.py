import tkinter as tk,sys,os
from pathlib import Path
r=tk.Tk()
r.title("DeskDive Native Lab")
r.attributes("-fullscreen",True)
r.configure(bg="#122947")
tk.Label(r,text="ORBIT   731",font=("Segoe UI",32,"bold"),fg="white",bg="#122947").place(relx=.5,rely=.2,anchor="center")
note=tk.Label(r,text="Ready",font=("Segoe UI",18),fg="#76f1d4",bg="#122947")
note.place(relx=.5,rely=.8,anchor="center")
buttons={}
def click(t):
    if os.getenv("LAB_CHANGE"):note.config(text=t)
    else:buttons[t].config(text="OK",bg="#78dbbc")
    with Path(sys.argv[1]).open("a") as f:f.write(t+"\n")
for x,t in [(.25,'Alpha'),(.75,'Beta')]:
    buttons[t]=tk.Button(r,text=t,font=("Segoe UI",20),command=lambda t=t:click(t))
    buttons[t].place(relx=x,rely=.5,width=132,height=64,anchor="center")
r.after(60000,r.destroy)
r.mainloop()



