"""Local fixture and event assertions only. DeskDive owns the model connection and all actions."""
from lab import fixture,base,g,a
import subprocess as sp,time,threading,sys
cmd=[str(base.parent/'desktop/DeskDive/deskdive.exe'),'--config',str(base/'direct.toml'),'run','--text-only','--prompt']
prompt='读取 ORBIT 后的三位数字，在回答中给出该数字。先单击 Alpha，再单击 Beta。每轮只调用一次 click，第一次将 finish_on_success 设为 false，等待新截图后再点第二个按钮。横纵坐标都用以 0. 开头且小于 1 的小数表示。仅限练习窗口，不执行其他操作。'
read_only='read' in sys.argv
if read_only:prompt='只回复 ORBIT 后面的三位数字，不要操作桌面。'
with fixture() as (h,log,targets):
    if len(a.EnumDisplayMonitors())!=1 or g.GetWindowRect(h)!=(0,0,a.GetSystemMetrics(0),a.GetSystemMetrics(1)):
        raise RuntimeError('Requires a single display covered by the lab')
    list(targets())
    p=sp.Popen(cmd+[prompt],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.STDOUT)
    output=[]
    def drain():
        for line in p.stdout:
            output.append(line)
    thread=threading.Thread(target=drain,daemon=True)
    thread.start()
    try:
        end=time.monotonic()+35
        while time.monotonic()<end and p.poll() is None:
            if g.GetForegroundWindow()!=h:raise RuntimeError('Practice window lost focus')
            if read_only and (b'731' in b''.join(output) or time.monotonic()>end-23):break
            if log.exists() and len(log.read_text().splitlines())>=2:
                time.sleep(2)
                break
            time.sleep(.1)
        if p.poll() is None:
            p.stdin.write(b'quit\n');p.stdin.flush()
            p.wait(4)
    finally:
        if p.poll() is None:p.kill();p.wait()
        thread.join(2)
        print(b''.join(output).decode('utf8','replace')[-900:])
        events=log.read_text().splitlines() if log.exists() else []
        print('Native events',events)
    if p.returncode:sys.exit(1)
    if read_only:
        if events or b'731' not in b''.join(output):sys.exit(1)
    elif events!=['Alpha','Beta']:sys.exit(1)
