"""Test only. DeskDive owns capture, inference and input. No API client here."""
import subprocess as sp,sys,time,math
from lab import fixture,base,g,a
target=sys.argv[1] if len(sys.argv)>1 else 'Alpha'
assert target in ['Alpha','Beta','circle']
exe=str(base.parent/'desktop/DeskDive/deskdive.exe')
prompt='请用鼠标指出 '+target+' 按钮的位置，不要点击。' if target!='circle' else '用圆圈标注 Beta 按钮，不要点击。'
with fixture() as (h,log,targets):
    assert len(a.EnumDisplayMonitors())==1 and g.GetWindowRect(h)==(0,0,a.GetSystemMetrics(0),a.GetSystemMetrics(1))
    dest=list(targets())[0 if target=='Alpha' else 1]
    before=a.GetCursorPos()
    cmd=[exe,'--config',str(base/'point.toml'),'run','--text-only','--prompt',prompt]
    p=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.STDOUT)
    try:
        end=time.monotonic()+13
        while time.monotonic()<end and p.poll() is None:
            if g.GetForegroundWindow()!=h:raise RuntimeError('Test lost focus')
            if a.GetCursorPos()!=before:
                time.sleep(1.5);break
            time.sleep(.15)
        actual=a.GetCursorPos()
        out=p.communicate(b'quit\n',timeout=6)[0]
        print(out.decode('utf8','replace')[-500:])
        print('target',target,dest,'start',before,'end',actual,'clicks',log.exists())
        assert not log.exists()
        if target!='circle':assert before!=actual and abs(actual[0]-dest[0])<66 and abs(actual[1]-dest[1])<32
    finally:
        if p.poll() is None:p.kill();p.wait()
