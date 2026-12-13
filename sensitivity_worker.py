"""Replay two additional seeds, interventions, and source-only alternatives. No test readers used for selection."""
from pathlib import Path
import hashlib,json,sys,time
import numpy as np
from PIL import Image
from stroke import medians,Pair,transform
from search import Score,search,anchor_seed,info
from reader import Reader

def synthesis(ref,db,oracle):
    x,y,t=ref['x'],ref['y'],ref['T']
    g=Pair(db,x,y,t)
    m=ref['params']
    full=g.raster(np.array(m))
    assert hashlib.sha256(np.array(full).tobytes()).hexdigest()==ref['hash']
    outs={'joint':full};extras={}
    for rep in [1,2]:
        s=anchor_seed(x,y,t,rep)
        v,trace=search(g,oracle,s,kind='joint')
        outputs=info(v[0])
        outs['rep'+str(rep)]=g.raster(v[0][1])
        extras['rep'+str(rep)]=outputs
    if ref['both']:
        z=np.array(m)
        outs['hideX']=g.raster(z,mask=range(g.n,g.n+g.ln))
        outs['hideY']=g.raster(z,mask=range(g.n+g.ln,g.k))
        if ref['matched']:
            outs['oneX']=g.raster(z,mask=[ref['ix']])
            outs['oneY']=g.raster(z,mask=[ref['iy']])
    return outs,extras
def run(c,dest):
    st=time.time()
    oracle=Score('models')
    db=medians('strokes.json')
    cases=[];frames=[];newims=[]
    for r in c['tasks']:
        outs,z=synthesis(r,db,oracle)
        cases.append({**{k:r[k] for k in ('id','x','y','T','arm')},'keys':list(outs),'extra':z})
        for im in outs.values():
            frames.extend([im,transform(im,r['T'])])
        newims.append(np.stack([np.asarray(outs[k]) for k in ['rep1','rep2']]))
    # Read frozen renders only after all selection has ended for this block.
    p=Reader('pp','models').read(frames,bs=8)
    j=0
    for c in cases:
        c['scores']={}
        for k in c['keys']:
            (a,ca,_),(b,cb,_)=p[j:j+2];j+=2
            c['scores'][k]=[a,b,round(ca,6),round(cb,6)]
    assert j==len(p) and np.isfinite([w[1] for w in p]).all()
    arr=np.stack(newims)
    np.savez_compressed(dest/'ink.npz',frames=arr)
    ret=dict(ink_sha256=hashlib.sha256(arr.tobytes()).hexdigest(),cases=cases,seconds=round(time.time()-st,3))
    (dest/'result.json').write_text(json.dumps(ret,allow_nan=False,ensure_ascii=False),encoding='utf-8')
    print('complete',len(cases),j,ret['seconds'],flush=True)
if __name__=='__main__':run(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')),Path(sys.argv[2]))
