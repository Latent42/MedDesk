"""Run on the inference host via stdin. Only synthetic frames are used."""
import base64, ctypes as c, io, json, os, pathlib, subprocess, threading, time
import requests
import tempfile
from PIL import Image, ImageDraw

def frame(position):
    image = Image.new("RGB", (480, 288), "white")
    d = ImageDraw.Draw(image)
    for x in (160, 320):
        d.line((x, 0, x, 287), fill="#bbbbbb", width=3)
    x = position if isinstance(position, int) else 80 + 160 * "LCR".index(position)
    d.ellipse((x-48,96,x+48,192), fill="#1250ed")
    return image

def part(position):
    buf = io.BytesIO()
    img = position if isinstance(position, Image.Image) else frame(position)
    if os.getenv("HD_TEST") and not isinstance(position, Image.Image):
        img = img.resize((1280,720))
    img.save(buf, "JPEG", quality=95)
    return {"type":"image_url","image_url":{"url":"data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()}}

def encode_pair(seq, size):
    tools = pathlib.Path.home()/'.local/bin'
    w,h = size
    raw = b''.join(frame(x).resize(size).tobytes() for x in seq)
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp)/'clip.mp4'
        ff = [str(tools/'ffmpeg'),'-loglevel','error','-nostdin']
        subprocess.run(ff+['-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','4','-i','pipe:0',
                           '-c:v','libx264','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(path)],
                       input=raw, check=True)
        meta = json.loads(subprocess.check_output([str(tools/'ffprobe'),'-v','error','-show_streams','-of','json',str(path)]))['streams'][0]
        assert int(meta['nb_frames'])==len(seq) and meta['avg_frame_rate']=='4/1'
        pixels = subprocess.check_output(ff+['-i',str(path),'-vf','fps=4','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
        step = w*h*3
        assert len(pixels)==step*len(seq)
        frames = [Image.frombytes('RGB',size,pixels[i:i+step]) for i in range(0,len(pixels),step)]
        return base64.b64encode(path.read_bytes()).decode(), frames

class Process(c.Structure):
    _fields_ = [('pid',c.c_uint),('used',c.c_ulonglong),('gi',c.c_uint),('ci',c.c_uint)]

def monitor():
    lib = c.CDLL("libnvidia-ml.so.1")
    gpu = c.c_void_p()
    pid = int(subprocess.check_output(["pgrep","-x","llama-server"]))
    if lib.nvmlInit_v2() or lib.nvmlDeviceGetHandleByIndex_v2(0,c.byref(gpu)):
        raise RuntimeError("NVML unavailable")
    def sample():
        entries = (Process*64)()
        size = c.c_uint(64)
        if lib.nvmlDeviceGetComputeRunningProcesses_v3(gpu,c.byref(size),entries):
            raise RuntimeError("NVML query failed")
        return round(next(p.used for p in entries[:size.value] if p.pid==pid)/1048576,1)
    return sample

def run():
    sample = monitor()
    session = requests.Session()
    session.trust_env = False
    key = (pathlib.Path.home()/'medgemma-skydive/.api-key').read_text().strip()
    session.headers.update(Authorization='Bearer '+key)
    def test(seq, video=None, motion=False, images=None, case=None):
        prompt = ("Observe the blue disk in each successive frame. L=left third, C=center third, R=right third. "
                  "Return one letter per frame in chronological order, no spaces, no explanation.")
        parts = [part(x) for x in (images or seq)] if not video else [{"type":"input_video","input_video":{"data":video,"format":"mp4"}}]
        indexed = not video and not os.getenv("PLAIN")
        if indexed:
            parts = [p for i,img in enumerate(parts,1) for p in (dict(type="text",text=f"Frame {i}: "), img)]
        if indexed or case:
            prompt = (f"There are exactly {len(seq)} frames. In each image, which column contains the blue circle? "
                      "Use 1 for left, 2 for middle, 3 for right. Read frames in order. "
                      f"Output exactly {len(seq)} digits separated by commas. No other text.")
        if motion:
            prompt = ("Which way does the blue circle move from the first to last frame? "
                      "Answer RIGHT, LEFT or STILL. One word only.")
        body = dict(model="medgemma-2",messages=[dict(role="user",content=parts+[dict(type="text",text=prompt)])],
                    stream=True,stream_options={"include_usage":True},temperature=0,max_tokens=64,cache_prompt=False,
                    chat_template_kwargs={"enable_thinking":False})
        samples = [sample()]
        stop = threading.Event()
        def watch():
            while not stop.wait(.05):
                samples.append(sample())
        worker = threading.Thread(target=watch, daemon=True)
        worker.start()
        row = dict(kind="mp4" if video else "images",expected=seq,frames=len(seq))
        if case:
            row.update(case=case, width=images[0].width, payload=len(json.dumps(body).encode()))
        start = time.monotonic()
        answer = ""
        try:
            with session.post("http://127.0.0.1:8000/v1/chat/completions",json=body,stream=True,timeout=(5,75)) as r:
                row['status'] = r.status_code
                if r.status_code != 200:
                    row['error'] = r.text[:210]
                else:
                    for line in r.iter_lines(chunk_size=1):
                        if not line.startswith(b'data: ') or line.endswith(b'[DONE]'):
                            continue
                        event = json.loads(line[6:])
                        if event.get('error'):
                            row['error'] = str(event['error'])[:200]
                        if event.get('usage'):
                            row.update(event['usage'])
                        for choice in event.get('choices',[]):
                            chunk = choice.get('delta',{}).get('content') or ''
                            if chunk and not answer:
                                row['ttft'] = round(time.monotonic()-start,3)
                            answer += chunk
        finally:
            stop.set()
            worker.join()
        decoded = answer.strip()
        if (indexed or case) and not motion:
            decoded = decoded.replace(",","").replace(" ","").translate(str.maketrans("123","LCR"))
        if motion:
            seq = 'RIGHT' if seq[-1]>seq[0] else 'LEFT' if seq[-1]<seq[0] else 'STILL'
            row.update(positions=row['expected'], expected=seq)
            if not case:
                row.update(kind='motion')
        row.update(seconds=round(time.monotonic()-start,3),base=samples[0],peak=max(samples),samples=len(samples),
                   indexed=indexed,answer=answer,decoded=decoded,correct=decoded==seq)
        print(json.dumps(row),flush=True)
        return row
    if os.getenv('PAIRED'):
        cases = []
        for n in (4,8,16):
            xs = [round(80+320*i/(n-1)) for i in range(n)]
            seq = 'LCRLCRCLRLCRCLRC'[:n]
            for path in (seq,seq[::-1],xs,xs[::-1],[240]*n):
                cases.append((path,(480,288)))
        for path in ('LCCR','RCCL','LCRCCLCR','RCLCCRCL'):
            cases.append((path,(1280,720)))
        for i,(path,size) in enumerate(cases):
            video,images = encode_pair(path,size)
            for clip in ((video,None) if i%2==0 else (None,video)):
                if test(path,clip,not isinstance(path,str),images,i+1)['status']!=200:
                    return
                time.sleep(.25)
        return
    if os.getenv("PROBE_MP4"):
        test("LCRL",os.environ["PROBE_MP4"])
        return
    if os.getenv("MOTION_TEST"):
        for n in (4,8):
            xs = [round(80+320*i/(n-1)) for i in range(n)]
            for path in (xs,xs[::-1],[240]*n):
                test(path,motion=True)
                time.sleep(.3)
        return
    if os.getenv("HD_TEST"):
        for seq in ("LR","RL","LCCR","RCCL","LLCCCCRR","RRCCCCLL","LCRCCLCR","RCLCCRCL"):
            if test(seq)['status'] != 200:
                break
            time.sleep(.3)
        return
    for n in (1,2,4,8,12,16):
        for seq in (["L","C","R"] if n==1 else ["LR","RL","CL"] if n==2 else
                    [s[:n] for s in ("LCRLCRCLRLCRCLRC","LRCLCRLCLCRCRLCL","RCLCRLRCLCRLCRLC")]):
            if test(seq)['status']!=200:
                return
            time.sleep(.3)

if __name__ == "__main__":
    run()
