"""Local folder search + native DeskDive MCP mouse double-click. No model proxy."""
import os, sys, subprocess, time, json, ctypes, argparse, re, itertools
from pathlib import Path
from collections import deque
import win32com.client, win32gui as gui, win32api
import requests

ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
HOME=Path(__file__).resolve().parents[1]
EXE=HOME/'desktop/DeskDive/deskdive.exe'
CONFIG=HOME/'native/direct.toml'
def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def interpret(text):
    if Path(text).is_absolute(): return text
    with requests.Session() as s:
        s.trust_env=False
        r=s.post('http://127.0.0.1:18001/v1/chat/completions',headers={'Authorization':'Bearer '+os.environ['MEDGEMMA_API_KEY']},json={
            'model':'medgemma-2','temperature':0,'max_tokens':120,'chat_template_kwargs':{'enable_thinking':False},
            'messages':[{'role':'system','content':'Extract the exact folder name or full path from a request to open a folder. Return JSON {"folder":"literal name"} only. Preserve spelling. For other actions return {"folder":""}.'},{'role':'user','content':text}],
            'response_format':{'type':'json_object'}},timeout=25)
        r.raise_for_status()
        name=json.loads(r.json()['choices'][0]['message']['content'])['folder'].strip()
    require(name and name.casefold() in text.casefold(),'模型没有给出原指令中的目录名，已停止。')
    return name

def local(p):
    return p.is_absolute() and len(p.drive)==2 and ctypes.windll.kernel32.GetDriveTypeW(str(p.anchor))==3

def search(name,scope):
    p=Path(name)
    if p.is_absolute():
        require(local(p) and p.is_dir() and p.name and '..' not in p.parts,'需要已存在的本地文件夹路径。')
        return [p]
    require(p.name==name and not re.search(r'[<>:"/\\|?*]',name) and name not in ('.','..'),'请使用文件夹名或完整本地路径。')
    roots=[Path(d) for d in win32api.GetLogicalDriveStrings().split(chr(0)) if d and local(Path(d))]
    starts=[scope] if scope else roots+[HOME,Path.home(),Path.home()/'Desktop',Path.home()/'Documents',Path.home()/'Downloads']
    q=deque((p,0) for p in starts)
    seen=set();hits=set();limit=5000
    while q and len(seen)<limit:
        d,depth=q.popleft()
        if d in seen:continue
        seen.add(d)
        try:
            if not local(d) or not d.is_dir() or d.is_symlink() or d.is_junction():continue
            if d.name.casefold()==name.casefold():hits.add(d)
            with os.scandir(d) as it:
                for entry in it:
                    if not entry.is_dir(follow_symlinks=False) or entry.is_junction():continue
                    child=Path(entry.path)
                    if entry.name.casefold()==name.casefold():hits.add(child)
                    if depth<(6 if scope else 2) and not entry.name.startswith(('.','$')) and entry.name.lower() not in ('windows','program files','program files (x86)','programdata','appdata','node_modules','system volume information'):
                        q.append((child,depth+1))
        except OSError:continue
    if q:print('已达到搜索上限，仅列出当前匹配项。')
    return sorted(hits)

def open_target(target):
    shell=win32com.client.Dispatch('Shell.Application')
    def windows(path):
        for w in shell.Windows():
            try:
                if Path(w.Document.Folder.Self.Path)==path:yield w
            except Exception:continue
    parent=target.parent
    w=next(windows(parent),None)
    if w is None:
        shell.Explore(str(parent))
        for _ in range(45):
            time.sleep(.15)
            w=next(windows(parent),None)
            if w is not None:break
    require(w is not None,'未找到父目录窗口。')
    h=w.HWND
    if gui.IsIconic(h):gui.ShowWindow(h,9)
    if gui.GetForegroundWindow()!=h:gui.SetForegroundWindow(h)
    time.sleep(.6)
    item=w.Document.Folder.ParseName(target.name)
    require(item and item.IsFolder and Path(item.Path)==target,'未确认目录项。')
    w.Document.SelectItem(item,8)
    time.sleep(.45)
    p=subprocess.Popen([str(EXE),'--config',str(CONFIG),'mcp'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8',env={k:v for k,v in os.environ.items() if k!='MEDGEMMA_API_KEY'})
    ids=itertools.count(1)
    def rpc(method,params,notify=False):
        req=dict(jsonrpc='2.0',method=method,params=params)
        if not notify:req['id']=next(ids)
        p.stdin.write(json.dumps(req)+'\n');p.stdin.flush()
        if notify:return
        for line in p.stdout:
            res=json.loads(line)
            if res.get('id')!=req['id']:continue
            require('result' in res,str(res.get('error')))
            return res['result']
        raise RuntimeError('DeskDive MCP closed')
    def call(name,**args):
        r=rpc('tools/call',dict(name=name,arguments=args))
        text=next((x['text'] for x in r['content'] if 'text' in x),'')
        require(not r.get('isError'),text[:200])
        return json.loads(text)
    try:
        rpc('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='folder-click',version='1')))
        rpc('notifications/initialized',{},True)
        def locate():
            require(gui.GetForegroundWindow()==h and Path(w.Document.Folder.Self.Path)==parent,'窗口已变化。')
            nodes=call('desktop_observe',include_image=False)['semantic']['nodes']
            matches=[n for n in nodes if n.get('role') in ('列表项目','列表项','list item','ListItem') and (n.get('name') or '').casefold()==target.name.casefold()]
            require(len(matches)==1,'没有唯一可见的同名列表项，已停止。')
            return matches[0]['bounds']
        rect=locate()
        obs=call('desktop_observe',include_image=True,max_size=[640,480])
        require(locate()==rect,'列表发生变化。')
        b=obs['bounds']
        x=rect['x']+min(52,rect['width']//2);y=rect['y']+rect['height']//2
        require(gui.GetAncestor(gui.WindowFromPoint((x,y)),2)==h and target.is_dir(),'目标被遮挡或已变化。')
        point=dict(x=(x-b['x'])/b['width'],y=(y-b['y'])/b['height'])
        result=call('desktop_act',action=dict(click=dict(button='left',count=2,target=dict(point=point))),envelope=obs['envelope'],request_id='1',return_observation=False)
        print('DeskDive MCP 左键双击',x,y,str(result)[:160],flush=True)
        for _ in range(40):
            time.sleep(.15)
            if any(v.HWND==h for v in windows(target)):
                print('资源管理器已核实',target);return
        raise RuntimeError('未验证到目标路径，停止重试。')
    finally:
        p.stdin.close()
        try:p.wait(4)
        except subprocess.TimeoutExpired:p.terminate()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('command',nargs='?')
    ap.add_argument('--root',type=Path)
    args=ap.parse_args()
    text=args.command or input('要用鼠标打开哪个目录？ ').strip()
    name=interpret(text)
    print('目标',name,flush=True)
    hits=search(name,args.root)
    require(hits,'搜索范围内未找到，请指定完整路径或 --root。')
    if len(hits)>1:
        for i,path in enumerate(hits,1):print(i,path)
        idx=int(input('发现同名目录，请选择编号：'))
        require(1<=idx<=len(hits),'无效编号')
        target=hits[idx-1]
    else:target=hits[0]
    print('匹配',target,flush=True)
    open_target(target)
if __name__=='__main__':
    try:main()
    except Exception as e:print('停止',e);sys.exit(1)
