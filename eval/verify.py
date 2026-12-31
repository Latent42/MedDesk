"""Check source integrity and every label-to-image join independently of inference."""
from pathlib import Path
import csv,json,hashlib
import pyarrow.parquet as pq
root=Path(__file__).resolve().parent
for name,n in [('drishti',101),('rimone',485),('refuge',400)]:
    src=root/'data'/(name+'.parquet')
    meta=next(x for x in json.loads((root/'sources.json').read_text()) if name in x['rfilename'])
    with src.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==meta['lfs']['sha256']
    data={}
    for batch in pq.ParquetFile(src).iter_batches(32,columns=['image_id','image','diagnosis_group','diagnosis_source','severity']):
        for r in batch.to_pylist():
            if r['diagnosis_source']=='none':continue
            y=int(r['severity']!='none')
            assert (r['diagnosis_group']==['glaucoma'])==bool(y)
            assert r['image_id'] not in data
            data[r['image_id']]=(y,hashlib.sha256(r['image']).hexdigest())
    assert len(data)==n
    results=list(csv.DictReader((root/(name+'.csv')).open()))
    for row in results:
        assert data.pop(row['id'])==(int(row['label']),row['sha256'])
    assert not data
    print(name,len(results),'verified')
