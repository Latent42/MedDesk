"""Local native MCP capture regression. No remote inference or saved pixels."""
import base64
import io
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk

from PIL import Image

root = Path(__file__).resolve().parents[1]
exe = Path(sys.argv[1]) if len(sys.argv)>1 else root/'desktop/DeskDive-HUD/deskdive.exe'
env = dict(os.environ, DESKDIVE_CAPTURE_STREAM='1', DESKDIVE_CAPTURE_TRACE='1')
window = tk.Tk()
window.attributes('-fullscreen', True)
window.attributes('-topmost', True)
window.title('MedDesk capture check')
colors = ['#f02020','#20f020','#2020f0']
window.configure(bg=colors[0])
window.update()
passed = False

def run():
    global passed
    with tempfile.TemporaryFile() as log:
        p = subprocess.Popen([str(exe),'--config',str(root/'settings.toml'),'mcp'],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
                             text=True, encoding='utf-8',env=env)
        def rpc(i,method,**params):
            req = dict(jsonrpc='2.0',method=method,params=params)
            if i:
                req['id'] = i
            p.stdin.write(json.dumps(req)+'\n')
            p.stdin.flush()
            while i:
                line = p.stdout.readline()
                if not line:
                    raise RuntimeError('MCP closed')
                res = json.loads(line)
                if res.get('id')==i:
                    return res.get('result',res)
        timer = threading.Timer(80,p.kill)
        timer.start()
        try:
            rpc(1,'initialize',protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='capture-check',version='1'))
            rpc(0,'notifications/initialized')
            samples=[]
            for i,color in enumerate([0]*6+[1]*4+[2,0,1,2,0,1,2,0]+[0]):
                if i==18:
                    time.sleep(21)
                if i in (6,10,11,12,13,14,15,16,17):
                    window.configure(bg=colors[color])
                    time.sleep(.15)
                started=time.monotonic()
                res=rpc(i+2,'tools/call',name='desktop_observe',arguments=dict(include_image=True,max_size=[640,480]))
                samples.append(round(1000*(time.monotonic()-started)))
                blob=next((item['data'] for item in res.get('content',[]) if item['type']=='image'),None)
                if not blob:
                    raise RuntimeError(str(res.get('error',res.get('content',[])))[:150])
                image=Image.open(io.BytesIO(base64.b64decode(blob))).convert('RGB')
                pixel=image.getpixel((image.width//2,image.height//2))
                print(i,color,pixel,samples[-1],flush=True)
                assert pixel[color]>190 and sum(pixel)-pixel[color]<140
                time.sleep(.2)
            print('median ms',statistics.median(samples))
            passed=True
        finally:
            p.stdin.close()
            try:
                p.wait(6)
            except subprocess.TimeoutExpired:
                p.kill()
                passed=False
            timer.cancel()
            log.seek(0)
            for line in log.read().decode(errors='replace').splitlines():
                if line.startswith('capture ') or 'error' in line.lower():
                    print(line[:170])

def worker():
    try:
        run()
    finally:
        window.after(0,window.destroy)

window.after(450,lambda: threading.Thread(target=worker).start())
window.mainloop()
sys.exit(0 if passed else 1)
