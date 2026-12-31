import os,sys,base64,io,time,math,csv,random,hashlib,json
from pathlib import Path
import requests
import pyarrow.parquet as pq
from PIL import Image
root=Path(__file__).resolve().parent
s=requests.Session()
s.trust_env=False
s.headers["Authorization"]="Bearer "+os.environ["MEDGEMMA_API_KEY"]
url="http://127.0.0.1:18032/v1"
assert "medgemma-2" in [m["id"] for m in s.get(url+"/models",timeout=10).json()["data"]]
prompt="Classify this retinal fundus photograph for glaucoma based on optic nerve head appearance. Consider neuroretinal rim thinning, notching, cupping and retinal nerve fiber layer defects. Answer only G for glaucoma or N for non-glaucoma."
def score(raw):
    im=Image.open(io.BytesIO(raw)).convert("RGB")
    im.thumbnail((512,512),Image.Resampling.LANCZOS)
    buf=io.BytesIO()
    im.save(buf,"JPEG",quality=95)
    img="data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()
    content=[dict(type="image_url",image_url={"url":img}),dict(type="text",text=prompt)]
    data=dict(model="medgemma-2",messages=[dict(role="user",content=content)],temperature=1,top_k=0,top_p=1,min_p=0,seed=101,max_tokens=1,grammar='root ::= "G" | "N"',logprobs=True,top_logprobs=100,post_sampling_probs=True,chat_template_kwargs={"enable_thinking":False})
    r=s.post(url+"/chat/completions",json=data,timeout=60)
    if not r.ok:raise ValueError(r.status_code,r.text[:200])
    c=r.json()["choices"][0]

    toks=c["logprobs"]["content"][0]["top_probs"]
    lp={t["token"]:math.log(t["prob"]) for t in toks if t["token"] in "GN" and t["prob"]>0}
    if not all(k in lp and lp[k]>-100 for k in "GN"):raise ValueError(str(lp)[:300])
    return 1/(1+math.exp(lp["N"]-lp["G"]))
for name in sys.argv[1:]:
    path=root/(name+".csv")
    rows=[]
    if name not in ("rimone","drishti","refuge"): raise ValueError(name)
    for src in [root/"data"/(name+".parquet")]:
        meta=next(m for m in json.loads((root/"sources.json").read_text()) if name in m["rfilename"])
        with src.open("rb") as f:
            assert hashlib.file_digest(f,"sha256").hexdigest()==meta["lfs"]["sha256"]
        for batch in pq.ParquetFile(src).iter_batches(32,columns=["image","image_id","diagnosis_group","severity","diagnosis_source"]):
            for row in batch.to_pylist():
                if name=="refuge":
                    if row["diagnosis_source"]!="expert_label":continue
                    if row["diagnosis_group"]==[] and row["severity"]=="none":row["diagnosis_group"]=["normal"]
                if row['diagnosis_group'] in (['normal'],['glaucoma']):
                    rows.append((row["image_id"],int(row["diagnosis_group"]==["glaucoma"]),row["image"]))
    assert (len(rows),sum(y for _,y,_ in rows))=={"drishti":(101,70),"rimone":(485,172),"refuge":(400,40)}[name]
    random.Random(20261226).shuffle(rows)
    done={r['id'] for r in csv.DictReader(path.open())} if path.exists() else set()
    print(name,len(rows),len(done),flush=True)
    with path.open("a",newline="") as f:
        w=csv.writer(f)
        if not f.tell():w.writerow(["id","label","score","prediction","seconds","sha256"])
        for i,(uid,y,img) in enumerate(rows):
            if uid in done:continue
            start=time.monotonic()
            for retry in range(3):
                try:p=score(img);break
                except Exception as e:
                    print(uid,str(e)[:350],flush=True)
                    if retry==2:raise
                    time.sleep(1)
            w.writerow([uid,y,p,int(p>=.5),round(time.monotonic()-start,3),hashlib.sha256(img).hexdigest()])
            f.flush()
            if i%50==0:print(name,i+1,y,p,flush=True)


