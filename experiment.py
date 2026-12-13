"""Single immutable experiment task. This module has no access to the test readers."""
from pathlib import Path
import json,sys,os,time,hashlib
import numpy as np
from PIL import Image
from stroke import Pair,medians,raster,transform
from search import Score,search,info,anchor_seed,utility

SETTINGS=[('gate','optimal',False,'gate'),('shift','greedy',True,'joint'),
          ('center','greedy',False,'joint'),('easy','optimal',False,'easy'),
          ('cn','optimal',False,'cn'),('joint','optimal',False,'joint')]
def render_font(arrays,i,j,t,oracle,x,y):
    images=[]
    for bank in arrays:
        a,b=Image.fromarray(bank[i]),transform(Image.fromarray(bank[j]),t)
        images.extend(Image.blend(a,b,float(q)) for q in np.linspace(0.,1.,16))
    u,l,h=oracle.score(images,x,y,t,'joint')
    natural=np.array([k for k in range(len(images)) if k%16 in (0,15)])
    ix=int(natural[np.argmax(u[natural])])
    blend=int(np.argmax(u))
    ai,bj=np.array(images[0]),np.array(images[15])
    union=Image.fromarray(np.minimum(ai,bj))
    mid=Image.blend(images[0],images[15],.5)
    out={'upright':images[0],'overlay':union,'blend50':mid,'print':images[ix],'sweep':images[blend]}
    v,lc,hc=oracle.score([union,mid],x,y,t,'joint')
    feat=dict(printidx=ix,blendidx=blend,printscore=float(u[ix]),blendscore=float(u[blend]),
              minscore=float(v[0]),midscore=float(v[1]),sansends=l[:,[0,15],:].tolist(),
              sansmid=lc[:,1,:].tolist(),sanseasy=float(max(np.min(l[0,0,:]),np.min(l[0,15,:]))))
    return out,feat
def attempt(item,db,oracle,arrays=None):
    x,y,t=item['x'],item['y'],item['T']
    seed=anchor_seed(x,y,t,item['rep'])
    out={};stats={}
    if arrays is not None:
        out,feat=render_font(arrays,item['i'],item['j'],t,oracle,x,y)
        stats['font']=feat
    for key,mode,old,kind in SETTINGS:
        g=Pair(db,x,y,t,mode,old)
        a,trace=search(g,oracle,seed,kind=kind,steps=item.get('rounds',12),width=8)
        rec=dict(**info(a[0]),trace=trace,n=g.n,gap=g.gap)
        stats[key]=rec
        z=a[0][1]
        out[key]=g.raster(z)
        if key=='joint':
            out['init']=g.raster(g.initial())
            out['nores']=g.raster(z,mask=range(g.n,g.k))
            # Counterfactual residual strokes with the same framing and no re-optimization.
            for k in [1,4,8]:
                if k<len(trace):
                    rule=next(v for v in a if v[4]==trace[k-1][3])
                    out[f'step{k}']=g.raster(rule[1])
            # A pre-specified alternative reranker using the same searches as two independent readers.
            # This only selects from the joint trajectory. There are no test-model queries.
            alt=max(a,key=lambda v:(float(np.mean(v[2],axis=0).min()),-v[4]))
            out['average']=g.raster(alt[1])
            stats['average']=info(alt)
    assert all(i.size==(160,160) and i.getextrema()[0]<125 and i.getextrema()[1]==255 for k,i in out.items() if k!='nores')
    return out,stats
def worker(src,dest):
    item=json.loads(Path(src).read_text(encoding='utf-8'))
    dest=Path(dest)
    st=time.time()
    oracle=Score('models')
    db=medians('strokes.json')
    arrays=[np.load(Path('bank')/(n+'.npz'))['im'] for n in ('sans','serif','kai','bold','light','neo')]
    results=[];ims=[]
    for task in item['tasks']:
        out,stats=attempt(task,db,oracle,arrays)
        rec={**task,'stats':stats}
        results.append(rec)
        if not ims:keys=list(out)
        assert keys==list(out)
        ims.append(np.stack([np.asarray(im) for im in out.values()]))
        print(task['id'],task['T'],stats['joint']['score'],round(time.time()-st,3),flush=True)
    a=np.stack(ims)
    assert a.shape==(len(results),len(keys),160,160)
    np.savez_compressed(dest/'ink.npz',frames=a)
    data=dict(keys=keys,ink_sha256=hashlib.sha256(a.tobytes()).hexdigest(),cases=results,seconds=round(time.time()-st,3))
    (dest/'result.json').write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf-8')
if __name__=='__main__':worker(sys.argv[1],sys.argv[2])
