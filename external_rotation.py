"""Extra diagnostic, not a headline comparison. Run Drews's published AB operator unmodified.
Local checkout should contain the repository's code/{prc_construct,prc_ab_fusion}.py
and evaluation/recognition/generated/manifest.json. Pass the original graphics.txt path.
"""
from pathlib import Path
from functools import lru_cache
import argparse,hashlib,json,sys
from multiprocessing import get_context
import numpy as np
from PIL import Image
from multi import csvrows,csvout,OUT

PIN='3cc317f3ca8783fa40fcee86968506443bca4566'
BLOBS={'prc_construct.py':'f49ed448ad91f67e578b6a273e96f6ffcf4f34b6','prc_ab_fusion.py':'48efad8ae564cf6eb59619ae1931a316f3c86de8',
       'manifest.json':'d86b9857d66df8e07acfaccd6b465c2646f6e5b5'}
def boot(d,graphics,chars):
    global pc,ab,db,manifest
    code=d/'code' if (d/'code').is_dir() else d
    target=(d/'evaluation'/'recognition'/'generated') if (d/'evaluation').is_dir() else d
    for fn,h in BLOBS.items():
        raw=((target if fn.endswith('.json') else code)/fn).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==h
    manifest=json.loads((target/'manifest.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(graphics.read_bytes()).hexdigest()==manifest['source_sha256']
    sys.path.insert(0,str(code))
    import prc_construct as pc,prc_ab_fusion as ab
    db={}
    with graphics.open(encoding='utf-8') as f:
        for line in f:
            j=json.loads(line)
            if j['character'] in chars:db[j['character']]=j
def variant(x,y):
    a,b=[pc.load_glyph(k,db,(512.,384.),984.) for k in (x,y)]
    c=(54.5,54.5)
    result,vals=ab.construct(a,b,c)
    u=pc.raster(a+ab.rotate_strokes(b,c))
    v=pc.raster(result)
    return v,u,vals,pc.raster(a)
def prep(a,margin,flip):
    # MMH stores y up. Keep both the gallery's raw row order and a y-up to screen adapter.
    g=Image.fromarray(np.where(a[::-1] if flip else a,0,255).astype(np.uint8))
    if margin:g=Image.fromarray(np.pad(np.asarray(g),margin,constant_values=255))
    return np.array(g.resize((160,160),Image.Resampling.LANCZOS))
def job(r):
    p,q,meta,src=variant(r['x'],r['y'])
    return dict(id=r['id'],x=r['x'],y=r['y'],arm=r['arm'],T=r['T'],matched=meta['matched_strokes'],equals_union=int(np.array_equal(p,q)),
                pixels=int(p.sum()),digest=hashlib.sha256(p.tobytes()).hexdigest()),np.stack([prep(p,0,False),prep(p,0,True),prep(p,20,True),prep(q,20,True),prep(src,20,True)])
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('repo',type=Path);cli.add_argument('graphics',type=Path);cli.add_argument('result',type=Path)
    cli.add_argument('--workers',type=int,default=4)
    a=cli.parse_args()
    test=[r for r in csvrows(OUT/'challenge.csv') if r['T']=='rot180']
    chars=set(''.join(r['x']+r['y'] for r in test)+'甲由韦芈')
    args=(a.repo,a.graphics,chars)
    boot(*args)
    passed=[]
    for item in manifest['items']:
        if item['method']=='cn-ab-fusion':
            m,_,_,_=variant(item['a'],item['b'])
            assert item['raster_sha256']==hashlib.sha256(m.tobytes()).hexdigest()
            passed.append(item['id'])
    assert len(passed)==2
    print('matched published raster digests',passed,flush=True)
    with get_context('spawn').Pool(a.workers,initializer=boot,initargs=args) as pool:
        result=[]
        for z in pool.imap(job,test,chunksize=2):
            result.append(z)
            if len(result)%25==0:print(len(result),flush=True)
    rows=[x[0] for x in result];arr=np.stack([x[1] for x in result])
    csvout(OUT/'comparison_drews.csv',rows)
    np.savez_compressed(a.result,frames=arr)
    print('same as union',sum(i['equals_union'] for i in rows),len(rows))
if __name__=='__main__':main()
