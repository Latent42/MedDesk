import subprocess as sp, json, pathlib, os,sys,time
root=pathlib.Path(__file__).resolve().parents[1]
cmd=[str(root/'desktop/DeskDive/deskdive.exe'),'--config',str(root/'settings.toml'),'--locale','en']
p=sp.Popen(cmd+['mcp'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL,text=True,encoding='utf-8')
def rpc(method,params={},i=1):
    req=dict(jsonrpc="2.0",method=method,params=params)
    if i:req['id']=i
    p.stdin.write(json.dumps(req)+'\n');p.stdin.flush()
    if i:
        while True:
            line=p.stdout.readline()
            if not line:raise RuntimeError('MCP stopped')
            res=json.loads(line)
            if res.get('id')==i:return res.get('result',res)
try:
    print(rpc('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='lab',version='1')))['serverInfo'])
    rpc('notifications/initialized',{},0)
    tools=rpc('tools/list',{},2)['tools']
    (root/'native/tools.json').write_text(json.dumps(tools,indent=2))
    for t in tools: print(t['name'],list(t['inputSchema'].get('properties',{})),t['description'][:120])
    from lab import fixture
    def call(name,**kw):
        res=rpc('tools/call',dict(name=name,arguments=kw),3)
        if 'content' not in res:print(str(res)[:400]);return res
        v=next((x['text'] for x in res['content'] if 'text' in x),'')
        try:return json.loads(v)
        except:return v
    with fixture() as (h,log,targets):
        obs=call('desktop_observe',include_image=True,max_size=[640,480])
        assert obs['active_window']['title']=='DeskDive Native Lab'
        b=obs['bounds']
        pts=[dict(x=(x-b['x'])/b['width'],y=(y-b['y'])/b['height']) for x,y in targets()]
        steps=[dict(click=dict(target=dict(point=pt),button='left',count=1)) for pt in pts]
        steps.insert(1,dict(wait=dict(ms=300)))
        result=call('desktop_act',workflow=dict(steps=steps),envelope=obs['envelope'],request_id="1",return_observation=False)
        print(str(result)[:550])
        time.sleep(.6)
        print(log.read_text() if log.exists() else 'no clicks')
        if os.getenv("LAB_CHANGE"):
            assert result['outcome']['status']=='aborted' and log.read_text().splitlines()==['Alpha']
        else:
            assert result['outcome']['status']=='completed' and log.read_text().splitlines()==['Alpha','Beta']

finally:
    p.stdin.close()
    p.wait(5)







