"""Read completed blocks, validate all cases, make reader-blind frame bank.
A directory of result.json and ink.npz pairs is also accepted for replay.
"""
import sys,hashlib,json,os
from pathlib import Path
import numpy as np
from multi import markers,OUT,csvrows,csvout
from freeze import load
from stroke import medians,Pair
def read(job):
    if (job/'status.json').exists() or (job/'local').is_dir():yield from markers(job)
    else:
        for p in sorted(job.glob('*/result.json')):
            r=json.loads(p.read_text(encoding='utf-8'))
            yield None,p.parent,r
def collect(job,manifest,folder,strokes,kind):
    jobs=load(manifest)
    ref={i['id']:i for i in jobs};assert len(jobs)==len(ref)
    out={};keys=[];ts=0.
    for c,d,r in read(job):
        bank=np.load(d/'ink.npz')['frames']
        assert hashlib.sha256(bank.tobytes()).hexdigest()==r['ink_sha256']
        assert bank.shape==(len(r['cases']),len(r['keys']),160,160)
        if not keys:keys=r['keys']
        assert keys==r['keys']
        for row,im in zip(r['cases'],bank):
            idx=row['id'];assert idx not in out
            assert all(row[k]==v for k,v in ref[idx].items() if k!='rep')
            out[idx]=row,im
        ts+=r['seconds']
    assert set(out)==set(ref)
    records,ims=zip(*(out[i] for i in ref));frames=np.stack(ims)
    assert frames.dtype==np.uint8 and frames.shape[1]==17
    neg=np.array([c['T']=='mirrorH' for c in records])
    eq=np.all(frames[:,keys.index('shift')]==frames[:,keys.index('center')],axis=(1,2))
    assert np.all(eq[neg])
    db=medians(strokes)
    digest=[]
    for c,bank in zip(records,frames):
        g=Pair(db,c['x'],c['y'],c['T'])
        z=c['stats']['joint']['z']
        rebuilt=np.asarray(g.raster(np.array(z)))
        saved=bank[keys.index('joint')]
        diff=np.abs(saved.astype(int)-rebuilt)
        digest.append(dict(id=c['id'],x=c['x'],y=c['y'],T=c['T'],sha256=hashlib.sha256(saved.tobytes()).hexdigest(),pixels_changed=int((diff!=0).sum()),max_diff=int(diff.max())))
    folder.mkdir(parents=True,exist_ok=True)
    meta=dict(keys=keys,n=len(out),shift_control=int(eq[neg].sum()),seconds=round(ts,3),
              same_rebuild=sum(v['pixels_changed']==0 for v in digest),max_diff=max(v['max_diff'] for v in digest),
              digest=hashlib.sha256(frames.tobytes()).hexdigest())
    np.save(folder/'main.npy',frames)
    csvout(OUT/(kind+'_pixel_hashes.csv'),digest)
    (folder/'cases.json').write_text(json.dumps(records,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    (folder/'meta.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
    print(meta)
if __name__=='__main__':collect(*map(Path,sys.argv[1:5]),sys.argv[5])
