import json,threading,sys,os,time,subprocess as sp,io,base64,requests
from http.server import BaseHTTPRequestHandler,HTTPServer
from lab import fixture,base
sys.path.insert(0,str(base.parent))
from lab import g
from PIL import Image
import secrets
token=secrets.token_hex(24)
done=threading.Event()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_POST(self):
        try:
            req=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            print(self.path,list(req),[len(str(m)) for m in req.get('messages',[])],req.get('stream'),flush=True)

            for m in req.get('messages',[]):
                print(m['role'],[v.get('type') for v in m['content']] if isinstance(m['content'],list) else 'text',flush=True)
            assert self.headers.get("Authorization")=="Bearer "+token
            assert self.path=="/v1/chat/completions"
            list(targets())
            for m in req["messages"]:
                if m['role']=='tool': print(str(m['content'])[:210])
                if not isinstance(m.get("content"),list):continue
                for v in m["content"]:
                    if v["type"]!="image_url":continue
                    src=Image.open(io.BytesIO(base64.b64decode(v['image_url']['url'].split(',',1)[1])))
                    print("native frame",src.size,flush=True)
                    frame=Image.new('RGB',src.size,'#122947')
                    for u,vv in [(.5,.2),(.25,.5),(.75,.5),(.5,.8)]:
                        x,y=int(u*src.width),int(vv*src.height)
                        dx=int(src.width*(.11 if u==.5 else .055))
                        dy=int(src.height*.055)
                        box=(x-dx,y-dy,x+dx,y+dy)
                        frame.paste(src.crop(box),box)
                    buf=io.BytesIO();frame.save(buf,"JPEG",quality=95)
                    v['image_url']['url']='data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()
            if 'det' in sys.argv:req['temperature']=0
            session=requests.Session();session.trust_env=False
            r=session.post("http://127.0.0.1:18039/v1/chat/completions",json=req,headers={"Authorization":"Bearer "+os.environ['MEDGEMMA_API_KEY']},timeout=28)
            print("http",r.status_code,flush=True)
            if not r.ok:print(r.text[:400])
            parts=[];calls={}
            for line in r.text.splitlines():
                if not line.startswith("data: ") or '[DONE]' in line:continue
                for c in json.loads(line[6:])['choices']:
                    d=c.get('delta',{})
                    parts.append(d.get('content') or '')
                    for tool in d.get('tool_calls',[]):
                        k=tool.get('index',0)
                        fn=tool['function']
                        item=calls.setdefault(k,['',''])
                        item[0]+=fn.get('name','')
                        item[1]+=fn.get('arguments','')
            print("reply",''.join(parts)[:220],calls,flush=True)
            expected=['Alpha','Beta']
            executed=log.read_text().splitlines() if log.exists() else []
            points=list(targets())
            _,_,w,b=g.GetClientRect(h)
            for j,(fn,args) in enumerate(calls.values()):
                if fn=='stop':continue
                xy=json.loads(args)
                idx=len(executed)+j
                if fn!='click' or 'act' not in sys.argv or idx>=2 or xy.get("count",1)!=1 or xy.get("button","left")!="left" or set(xy)-{'target','count','button','finish_on_success'} or set(xy['target'])!={'point'}:
                    self.send_error(409,'test scope');return
                point=xy['target']['point']
                if abs(point['x']*w-points[idx][0])>58 or abs(point['y']*b-points[idx][1])>28:
                    self.send_error(409,'outside lab buttons');return
            list(targets())

            self.send_response(r.status_code)
            self.send_header('Content-Type',r.headers['Content-Type'])
            self.end_headers()
            self.wfile.write(r.content)

        finally: done.set()

with fixture() as (h,log,targets),HTTPServer(('127.0.0.1',0),Handler) as srv:
    cfg=log.with_suffix('.toml')
    cfg.write_text((base.parent/'settings.toml').read_text().replace('18000',str(srv.server_port)))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    cmd=[str(base.parent/'desktop/DeskDive/deskdive.exe'),'--config',str(cfg),'--locale','en','run','--text-only','--prompt','Read the three digits after ORBIT on the current screen. Reply only with these digits. Do not interact.']
    if 'act' in sys.argv:cmd[-1]='Click Alpha once. Then click Beta once. Use exactly ONE click tool call per turn. Set finish_on_success=false on the first click, then wait for the next screenshot before calling the second click. Use relative coordinates as floats. Each coordinate starts with 0. and must be smaller than 1.'
    if 'guided' in sys.argv:cmd[-1]='Click Alpha at x=0.25 y=0.50 once. Then click Beta at x=0.75 y=0.50 once. Use exactly ONE click tool call per turn. Set finish_on_success=false on the first click, then wait for the next screenshot before calling the second click.'
    if 'zh' in sys.argv:cmd[-1]='先单击 Alpha，再单击 Beta。每轮只调用一次 click，第一次将 finish_on_success 设为 false，等待新截图后再点第二个按钮。横纵坐标都用以 0. 开头且小于 1 的小数表示。'
    env=dict(os.environ,MEDGEMMA_API_KEY=token)
    p=sp.Popen(cmd,env=env,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.STDOUT)
    try:
        done.wait(32)
        for _ in range(80 if "act" in sys.argv else 1):
            if p.poll() is not None or (log.exists() and len(log.read_text().splitlines())>=2):break
            time.sleep(.15)
        time.sleep(1)
        out=p.communicate(b'quit\n',timeout=4)[0]
    except sp.TimeoutExpired:
        p.kill();out=p.communicate()[0]
    finally:
        srv.shutdown()
    print('events:',log.read_text() if log.exists() else 'none')
    print(out.decode('utf8','replace')[-1400:],flush=True)
    if p.returncode:raise RuntimeError('Native program exited with an error')
    if 'act' in sys.argv:
        if not log.exists() or log.read_text().splitlines()!=['Alpha','Beta']:
            raise RuntimeError('Expected both clicks in order')
    elif b'731' not in out or log.exists():
        raise RuntimeError('Expected 731 without input')
    print('PASS')
