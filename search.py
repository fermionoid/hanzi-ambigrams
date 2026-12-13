"""Deterministic finite-budget search for a single pair, with frozen evaluation images.
CTC: Connectionist Temporal Classification (one nonblank token per target).
"""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image
from stroke import Pair,transform
from reader import Reader

def anchor_seed(x,y,t,rep):
    return int.from_bytes(hashlib.sha256(f'{x}{y}:{t}:{rep}'.encode('utf8')).digest()[:8],'big')
def utility(logp,kind):
    """C x N x 2 log probabilities, returning one score per candidate."""
    if kind=='easy':return logp[0].min(-1)
    if kind=='cn':return logp[1].min(-1)
    if kind=='joint':return logp.min((0,2))
    if kind=='avg':return logp.mean(0).min(-1)
    raise ValueError(kind)
class Score:
    def __init__(self,where=None,names=('easy','cn')):
        self.readers=[Reader(name,where) for name in names]
    def evaluate(self,images,x,y,t):
        frames=[im for img in images for im in (img,transform(img,t))]
        logs=[];top=[];confs=[]
        for rd in self.readers:
            out=rd.read(frames, [x,y]*len(images))
            ok=np.array([p==c for (p,u,s),c in zip(out,[x,y]*len(images))]).reshape(-1,2)
            top.append(ok.all(axis=1))
            confs.append(np.array([u for p,u,s in out]).reshape(-1,2))
            logs.append(np.array([s for p,u,s in out]).reshape(-1,2))
        assert np.isfinite(logs).all()
        return np.stack(logs),np.stack(top),np.stack(confs)
    def score(self,ims,x,y,t,kind):
        l,top,cf=self.evaluate(ims,x,y,t)
        if kind=='gate':
            # Pre-success tie from the older script. Within the passing set, rank by
            # minimum confidence. No nuisance passes, so that proposals remain equal-cost.
            f=cf[0].min(-1)
            return np.where(top[0] & (f>=.45),f,0.),l,top
        return utility(l,kind),l,top
def init(g,k,rng):
    ts=[(.5,.4),(.5,.13),(.26,.26),(.74,.26),(.08,.52),(.92,.52),(.38,.59),(.62,.59)]
    return [g.clip(g.initial(*ts[j])) if j<len(ts) else g.propose(g.initial(),rng,1.) for j in range(k)]
def search(g,oracle,seed,kind='joint',steps=12,width=8):
    """At each step retain best two proposals, then perturb the best six times
    and the runner-up twice. Exact ties prefer the earliest proposal.
    """
    rng=np.random.default_rng(seed)
    archive=[];trace=[]
    for step in range(steps):
        if step==0:
            batch=init(g,width,rng)
        else:
            parents=[archive[0][1]]*(width-width//4)+[archive[1][1]]*(width//4)
            batch=[g.propose(p,rng,1.-.85*step/steps) for p in parents]
        images=[g.raster(z) for z in batch]
        u,l,top=oracle.score(images,g.x,g.y,g.t,kind)
        for j,z in enumerate(batch):
            archive.append((float(u[j]),z,l[:,j,:],top[:,j],step*width+j))
        archive.sort(key=lambda a:-a[0])
        best=archive[0]
        trace.append([round(best[0],6),int(best[3][0]),int(best[3][-1]),best[4]])
    return archive,trace
def info(v):
    score,z,lp,ok,idx=v
    return dict(score=score,z=z.tolist(),logp=lp.tolist(),top=[int(w) for w in ok],index=idx)
def probe(g,oracle,seed,kind,steps=12):
    a,trace=search(g,oracle,seed,kind,steps)
    return dict(**info(a[0]),trace=trace,n=g.n,gap=g.gap)
def show(x,y,t,db,oracle,seed,kind='joint',steps=12):
    g=Pair(db,x,y,t)
    rec=probe(g,oracle,seed,kind,steps)
    return g,g.raster(np.array(rec['z'])),rec
