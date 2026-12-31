from pathlib import Path
import hashlib,json,requests
root=Path(__file__).resolve().parent
(root/'data').mkdir(exist_ok=True)
base='https://huggingface.co/datasets/MaybeRichard/zju-eye-pretrain/resolve/ef6b1bd2dd67ba2c1b456fc6ff5c6106b60738cb/'
for m in json.loads((root/'sources.json').read_text()):
    name=next(n for n in ['drishti','rimone','refuge'] if n in m['rfilename'])
    dest=root/'data'/(name+'.parquet')
    if dest.exists():
        with dest.open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==m['lfs']['sha256']
        continue
    tmp=dest.with_suffix('.part')
    with requests.get(base+m['rfilename'],stream=True,timeout=120) as r:
        r.raise_for_status()
        with tmp.open('wb') as f:
            for c in r.iter_content(262144):f.write(c)
    with tmp.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==m['lfs']['sha256']
    tmp.rename(dest)
