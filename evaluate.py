"""Blind readout for frozen frames. No frame is altered or rescored for selection.
Run with the same paths in independent Python environments containing onnxruntime or torch.
"""
from pathlib import Path
from itertools import islice
from multiprocessing import get_context
import argparse,os,json,time,hashlib
import numpy as np
from PIL import Image
from multi import OUT,csvout,csvrows
from stroke import transform

def cache_key(im):return hashlib.sha256(im.tobytes()).digest()
def build(folder):
    meta=json.loads((folder/'meta.json').read_text())
    cases=json.loads((folder/'cases.json').read_text(encoding='utf-8'))
    frames=np.load(folder/'main.npy',mmap_mode='r')
    assert meta['digest']==hashlib.sha256(frames.tobytes()).hexdigest()
    return cases,frames,meta['keys']
def setup(reader,models,bs):
    global R,BS
    BS=bs
    if reader=='tess':
        from independent import Tesseract
        R=Tesseract()
    else:
        from reader import Reader
        R=Reader(reader,models)
def evalblock(w):
    i,frames=w
    if hasattr(R,'read'):
        p=R.read(frames,bs=BS)
        return i,[(u,round(c,6)) for u,c,_ in p]
    return i,[(R(im),None) for im in frames]
def cnn(x,weights):
    import torch
    from control_cnn import model,tensor,shrink,norm
    torch.set_num_threads(int(os.getenv('AMBI_THREADS','4')))
    net=model()
    net.load_state_dict(torch.load(weights,map_location='cpu',weights_only=True))
    net.eval()
    label=(OUT/'inventory.txt').read_text(encoding='utf-8')
    out=[]
    with torch.no_grad():
        for j in range(0,len(x),256):
            z=tensor(np.stack([shrink(i) for i in x[j:j+256]]),'cpu')
            vals,idx=net(norm(z)).softmax(1).max(1)
            out.extend((label[k],round(p,6)) for k,p in zip(idx.tolist(),vals.tolist()))
    return out
def audit(cases,frames,keys,reader,where,dest,nworkers=4,bs=8):
    st=time.time();inx=[];ids={}
    packed=[];truth=[]
    assert len(frames)==len(cases)
    for row,imgs in zip(cases,frames):
        assert len(imgs)==len(keys)
        for key,im in zip(keys,imgs):
            mid=[]
            for view in [im,np.asarray(transform(Image.fromarray(im),row['T']))]:
                sig=cache_key(view)
                if sig not in ids:
                    ids[sig]=len(packed);packed.append(view)
                mid.append(ids[sig])
            inx.append(mid)
            truth.append(dict(id=row['id'],arm=row['arm'],T=row['T'],x=row['x'],y=row['y'],method=key))
    print('Evaluating',reader,len(packed),'unique images',len(inx),'pairs',flush=True)
    if reader=='cnn':out=cnn(packed,where)
    else:
        out=[None]*len(packed)
        with get_context('spawn').Pool(nworkers,initializer=setup,initargs=(reader,where,bs)) as pool:
            for k,(i,preds) in enumerate(pool.imap_unordered(evalblock,((i,packed[i:i+64]) for i in range(0,len(packed),64)))):
                out[i:i+len(preds)]=preds
                if (k+1)%40==0:print(k+1,round(time.time()-st,1),flush=True)
    assert len(out)==len(packed) and None not in out
    for row,(i,j) in zip(truth,inx):
        a,ca=out[i];b,cb=out[j]
        row.update(a=a,b=b,ca=ca,cb=cb,up=int(a==row['x']),alt=int(b==row['y']),dual=int(a==row['x'] and b==row['y']))
    csvout(dest,truth)
    print('DONE',reader,len(truth),round(time.time()-st,2),flush=True)
    for key in keys:print(key,sum(r['dual'] for r in truth if r['method']==key),len(cases))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('reader');p.add_argument('where',type=Path);p.add_argument('bank',type=Path);p.add_argument('dest',type=Path)
    p.add_argument('--drews',action='store_true');p.add_argument('--workers',type=int,default=4);p.add_argument('--bs',type=int,default=8)
    a=p.parse_args()
    if a.drews:
        data=(csvrows(OUT/'comparison_drews.csv'),np.load(a.bank)['frames'],['gallery','corrected','padded','union','native'])
    else:data=build(a.bank)
    audit(*data,a.reader,a.where,a.dest,a.workers,a.bs)
