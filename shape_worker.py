"""Strong outline and transport controls, selected only on source readers.
All output arrays are thresholded before the source model sees the image.
"""
from pathlib import Path
import hashlib,json,sys,time
import numpy as np
from scipy.ndimage import distance_transform_edt,gaussian_filter
from PIL import Image
from stroke import transform
from search import Score
from reader import Reader
from archive_atlas import costs,measure
import ot

def signed(a):
    return distance_transform_edt(a)-distance_transform_edt(~a)
def topk(z,n):
    a=z.ravel()
    # Exact area. Sort only any ties on the cut in deterministic row-major order.
    cut=np.partition(a,len(a)-n)[len(a)-n]
    mask=a>cut
    if mask.sum()<n:
        eq=np.flatnonzero(a==cut)
        mask[eq[:n-int(mask.sum())]]=True
    return mask.reshape(z.shape)
def img(a):return Image.fromarray(np.where(a,0,255).astype(np.uint8))
def plan(a,b):
    K=32;A=measure(a,K).ravel();B=measure(b,K).ravel()
    x=np.flatnonzero(A);y=np.flatnonzero(B)
    p=ot.emd(A[x],B[y],costs(K)[np.ix_(x,y)])
    assert np.max(np.abs(p.sum(1)-A[x]))<1e-7 and np.max(np.abs(p.sum(0)-B[y]))<1e-7
    i,j=np.nonzero(p)
    coords=(np.indices((K,K)).reshape(2,-1).T+.5)*160/K-.5
    return coords[x[i]],coords[y[j]],p[i,j]
def intermediate(a,b,w,t):
    q=a*(1-t)+b*t
    z=np.zeros((160,160),np.float64)
    u=np.floor(q).astype(int);d=q-u
    for i in range(2):
        for j in range(2):
            y=u[:,0]+i;x=u[:,1]+j
            np.add.at(z,(y,x),w*(d[:,0] if i else 1-d[:,0])*(d[:,1] if j else 1-d[:,1]))
    return gaussian_filter(z,sigma=2.3,mode='constant')
def candidate(a,b):
    aa=np.array(a)<128;bb=np.array(b)<128
    fa=signed(aa);fb=signed(bb)
    pa,pb,p=plan(a,b)
    count_a=aa.sum();count_b=bb.sum()
    for k in range(16):
        t=k/15;z=fa*(1-t)+fb*t
        n=int(round(count_a*(1-t)+count_b*t))
        fill=aa if k==0 else bb if k==15 else topk(intermediate(pa,pb,p,t),n)
        yield img(z>0),img(topk(z,n)),img(fill)
def solve(r,banks,oracle,past):
    i,j,x,y,t=[r[k] for k in ('i','j','x','y','T')]
    samples=[];blends=[]
    for bank in banks:
        a=Image.fromarray(bank[i]);b=transform(Image.fromarray(bank[j]),t)
        samples.extend(candidate(a,b));blends.extend(Image.blend(a,b,float(q)) for q in np.linspace(0,1,16))
    out={};info={}
    for name,items in zip(['sdf','area','transport'],zip(*samples)):
        assert len(items)==96
        u,_,_=oracle.score(items,x,y,t,'joint')
        k=int(np.argmax(u));out[name]=items[k];info[name]=[k,float(u[k])]
    for tag,arr in [('sweep',np.array(blends[r['blend']])),('joint',past[r['id']])]:
        assert hashlib.sha256(arr.tobytes()).hexdigest()==r[tag+'_hash']
        for cut in [90,128,166]:
            out[tag+str(cut)]=img(arr<cut)
    return out,info
def run(src,dest):
    st=time.time()
    tasks=json.loads(src.read_text(encoding='utf-8'))['tasks']
    oracle=Score('models')
    banks=[np.load(Path('bank')/(n+'.npz'))['im'] for n in ('sans','serif','kai','bold','light','neo')]
    past=np.load('past.npz')['frames']
    frames=[];results=[]
    for r in tasks:
        out,opts=solve(r,banks,oracle,past)
        if not frames:keys=list(out)
        assert keys==list(out)
        results.append({**r,'chosen':opts})
        frames.append(np.stack([np.asarray(q) for q in out.values()]))
    a=np.stack(frames)
    assert np.all((a==0)|(a==255))
    imgs=[];idx=[];hashes={}
    for r,case in zip(tasks,a):
        for im in case:
            for p in (im,np.array(transform(Image.fromarray(im),r['T']))):
                code=hashlib.sha256(p.tobytes()).digest()
                if code not in hashes:hashes[code]=len(imgs);imgs.append(p)
                idx.append(hashes[code])
    pp=Reader('pp','models').read(imgs,bs=8);refs=iter(idx)
    for row in results:
        row['pp']={}
        for k in keys:
            x,xc,_=pp[next(refs)];y,yc,_=pp[next(refs)]
            row['pp'][k]=[x,y,round(xc,6),round(yc,6)]
    np.savez_compressed(dest/'ink.npz',frames=a)
    result=dict(ink_sha256=hashlib.sha256(a.tobytes()).hexdigest(),keys=keys,cases=results,seconds=round(time.time()-st,3))
    (dest/'result.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    print('complete',len(tasks),len(imgs),round(time.time()-st,2),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
