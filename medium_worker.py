"""Budget-neutral hybrid and binary-output follow-up. PP only sees frozen outputs."""
from pathlib import Path
import numpy as np
from PIL import Image
import hashlib,sys,json,time
from stroke import Pair,medians,transform
from search import anchor_seed,search,Score
from reader import Reader

def black(im):
    return im.point([0]*128+[255]*128)
class MonoScore:
    def __init__(self,src):self.src=src
    def score(self,images,x,y,t,kind):
        return self.src.score([black(a) for a in images],x,y,t,kind)
def run_one(r,db,oracle,banks):
    i,j,x,y,t=[r[k] for k in ('i','j','x','y','T')]
    seed=anchor_seed(x,y,t,0)
    g=Pair(db,x,y,t)
    images=[]
    for bank in banks:
        a=Image.fromarray(bank[i]);b=transform(Image.fromarray(bank[j]),t)
        images.extend(Image.blend(a,b,float(f)) for f in np.linspace(0.,1.,16))
    out={};details={}
    for mode,opt in [('gray',oracle),('binary',MonoScore(oracle))]:
        u,_,_=opt.score(images,x,y,t,'joint')
        traj,trace=search(g,opt,seed)
        best=traj[0];b48=next(z for z in traj if z[4]<48)
        k=int(np.argmax(u))
        sub=[q for q in range(96) if q%16 in (0,3,5,7,8,10,12,15)]
        k48=int(sub[int(np.argmax(u[sub]))])
        pen=g.raster(best[1]);font=images[k]
        usepen=b48[0]>=float(u[k48])
        mix=g.raster(b48[1]) if usepen else images[k48]
        opts={'joint':pen,'sweep':font,'mixed':mix,'joint48':g.raster(b48[1]),'sweep48':images[k48]}
        for name,im in opts.items():
            out[name+'_'+mode]=black(im) if mode=='binary' else im
        details[mode]=dict(pen_z=best[1].tolist(),pen_score=best[0],pen48_score=b48[0],pen48_z=b48[1].tolist(),
                           sweep_score=float(u[k]),sweep48_score=float(u[k48]),sweep=k,sweep48=k48,choice='pen' if usepen else 'sweep')
    for k in ('joint','sweep','mixed'):
        out[k+'_post']=black(out[k+'_gray'])
    for k,im in out.items():
        if k.endswith(('binary','post')):
            assert set(np.unique(np.asarray(im)))=={0,255}
    return out,details
def run(src,dest):
    st=time.time()
    tasks=json.loads(src.read_text(encoding='utf-8'))['tasks']
    db=medians('strokes.json');oracle=Score('models')
    banks=[np.load(Path('bank')/(n+'.npz'))['im'] for n in ('sans','serif','kai','bold','light','neo')]
    bank=[];rr=[]
    for r in tasks:
        out,de=run_one(r,db,oracle,banks)
        if not bank:keys=list(out)
        assert list(out)==keys
        bank.append(np.stack([np.array(a) for a in out.values()]))
        rr.append({**r,'geometry':de})
    frames=np.stack(bank);inks=[];lookup={};index=[]
    for r,ims in zip(rr,bank):
        for a in ims:
            ids=[]
            for im in (a,np.asarray(transform(Image.fromarray(a),r['T']))):
                sig=hashlib.sha256(im.tobytes()).digest()
                if sig not in lookup:
                    lookup[sig]=len(inks);inks.append(im)
                ids.append(lookup[sig])
            index.append(ids)
    pp=Reader('pp','models')
    vals=pp.read(inks,bs=8)
    ids=iter(index)
    for r in rr:
        r['pp']={}
        for k in keys:
            i,j=next(ids);x,xc,_=vals[i];y,yc,_=vals[j]
            r['pp'][k]=[x,y,round(xc,6),round(yc,6)]
    assert len(index)==len(keys)*len(rr)
    np.savez_compressed(dest/'ink.npz',frames=frames)
    result=dict(keys=keys,ink_sha256=hashlib.sha256(frames.tobytes()).hexdigest(),seconds=round(time.time()-st,3),cases=rr)
    (dest/'result.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    print('ok',len(rr),len(inks),result['seconds'],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
