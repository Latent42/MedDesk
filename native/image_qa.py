"""Single image, no desktop capture, no file name in the model request."""
import base64,io,os,sys,time
from pathlib import Path
from PIL import Image,ImageOps
import requests

def answer(src,question,history=()):
    im=ImageOps.exif_transpose(src).convert('RGB')
    im.thumbnail((2048,2048))
    data=io.BytesIO()
    im.save(data,'PNG')
    uri='data:image/png;base64,'+base64.b64encode(data.getvalue()).decode()
    msg=[{'type':'image_url','image_url':{'url':uri}},{'type':'text','text':question}]
    start=time.monotonic()
    with requests.Session() as s:
        s.trust_env=False
        r=s.post('http://127.0.0.1:18001/v1/chat/completions',
            headers={'Authorization':'Bearer '+os.environ['MEDGEMMA_API_KEY']},
            json=dict(model='medgemma-2',temperature=0,max_tokens=512,
            chat_template_kwargs={'enable_thinking':False},messages=[*history,dict(role='user',content=msg)]),timeout=(5,90))
        r.raise_for_status()
        result=r.json()['choices'][0]
    reply=(result['message'].get('content') or '').strip()
    if not reply:raise RuntimeError('没有收到文字回答。')
    if result['finish_reason']=='length':reply+='\n（回答已达长度限制）'
    return reply,time.monotonic()-start

def ask(path,question):
    with Image.open(path) as src:
        reply,elapsed=answer(src,question)
    print('MedGemma 2  ·  %.1f 秒'%elapsed)
    print(reply)

if __name__=='__main__':
    args=sys.argv[1:]+['','']
    path=args[0] or input('请将图片拖入此窗口并按回车：').strip().strip('"')
    question=args[1] or '当前的图像是什么？请用简体中文简短说明检查类型、部位、主要可见特征及局限，不要作出确定诊断。'
    ask(Path(path),question)
