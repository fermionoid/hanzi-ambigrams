"""Single-glyph, greedy CTC reading. Default confidence scores differ across engines.
All inputs are square L::uint8 on white. No boxes, lexicon, beam, or orientation correction.
"""
from pathlib import Path
import json,os
import numpy as np
from PIL import Image
import onnxruntime as ort
from itertools import groupby

def logctc(blank,goal):
    """Exact marginalized probability for one nonblank target, in log space.
    Three forward states are B* , B*Y+ , B*Y+B+. Rows index samples.
    """
    a=np.zeros(len(blank),dtype=np.float64)
    b=np.full(len(blank),-np.inf); c=b.copy()
    for v,u in zip(blank.T,goal.T):
        c=np.logaddexp(b,c)+v
        b=np.logaddexp(a,b)+u
        a=a+v
    return np.logaddexp(b,c)
def batch_resize(ims,n):
    return np.stack([np.asarray(im.resize((n,n),Image.Resampling.BILINEAR),np.float32)
                if isinstance(im,Image.Image) else np.asarray(Image.fromarray(im).resize((n,n),Image.Resampling.BILINEAR),np.float32)
                for im in ims])[:,None]
def collapse(ii,alphabet,blank):
    return ''.join(alphabet[x] for x,_ in groupby(ii) if x!=blank)
class Reader:
    def __init__(self,name,where=None):
        self.name=name
        root=Path(where or os.environ.get('AMBI_MODELS','models'))
        o=ort.SessionOptions()
        o.intra_op_num_threads=int(os.getenv('AMBI_THREADS','1'))
        o.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(root/(name+'.onnx')),sess_options=o,providers=['CPUExecutionProvider'])
        self.meta=json.loads((root/'readers.json').read_text(encoding='utf-8'))[name]
        self.v=self.meta['vocab']
        self.mapping={c:i for i,c in enumerate(self.v)}
        self.blank=self.meta['blank']
    def input(self,ims):
        if self.name=='easy':
            return {'x':batch_resize(ims,64)/127.5-1}
        if self.name=='cn':
            return {'x':batch_resize(ims,32)/255.,'input_lengths':np.full(len(ims),32,np.int64)}
        if self.name=='pp':
            px=batch_resize(ims,48)/127.5-1
            padded=np.zeros((len(ims),3,48,320),np.float32)
            padded[:,:,:,:48]=px
            return {'x':padded}
        raise ValueError(self.name)
    def scores(self,ims,targets=None):
        out=self.session.run(None,self.input(ims))
        z=out[0]
        assert len(self.v)==z.shape[-1] and np.isfinite(z).all()
        if self.name=='cn':
            assert (out[1]==out[1][0]).all()
            z=z[:,:out[1][0]]
        if self.name=='pp':
            assert np.allclose(z.sum(2),1,atol=1e-4)
            np.log(np.maximum(z,1e-35),out=z)
        if self.meta['ignore']:z[:,:,self.meta['ignore']]=-1e9
        ii=np.argmax(z,axis=2)
        pred=[collapse(row,self.v,self.blank) for row in ii]
        norm=np.amax(z,axis=2)
        z-=norm[:,:,None]
        if targets is not None:
            gc=np.array([self.mapping.get(ch,-1) for ch in targets])
            blank=z[:,:,self.blank].astype(float)
            goal=z[np.arange(len(ims)),:,gc].astype(float)
        np.exp(z,out=z)
        prob=1/z.sum(axis=2)
        if targets is not None:
            ltop=np.log(prob.astype(float))
            marginal=logctc(blank+ltop,goal+ltop)
            marginal[gc==-1]=-np.inf
        nz=ii!=self.blank
        if self.name=='cn':conf=prob.min(axis=1)
        elif self.name=='pp':conf=(prob*nz).sum(1)/np.maximum(nz.sum(1),1)
        else:
            conf=np.prod(np.where(nz,prob,1.),axis=1)**(2/np.sqrt(np.maximum(nz.sum(1),1)))
            conf[nz.sum(1)==0]=0
        return pred,conf,marginal if targets is not None else None
    def read(self,ims,targets=None,bs=16):
        out=[]
        for i in range(0,len(ims),bs):
            p,c,m=self.scores(ims[i:i+bs],None if targets is None else targets[i:i+bs])
            out.extend((a,float(b),float(d) if m is not None else None)
                       for a,b,d in zip(p,c,m if m is not None else [0]*len(p)))
        return out
if __name__=='__main__':
    from PIL import ImageFont,ImageDraw
    import sys,time
    font=ImageFont.truetype(sys.argv[1],110)
    chars='一二三四五古乡日月山田国问男女上下干士斗才甲由卦佳畏悲罪看字风雨'
    imgs=[]
    for c in chars:
        im=Image.new('L',(160,160),255)
        ImageDraw.Draw(im).text((80,80),c,font=font,anchor='mm',fill=0);imgs.append(im)
    for r in ('easy','pp','cn'):
        rd=Reader(r)
        t=time.time();samples=rd.read(imgs,chars)
        print(r,len(samples),''.join(p or '_' for p,_,_ in samples),sum(c==p for c,(p,_,_) in zip(chars,samples)),sum(z[1] for z in samples)/len(samples),round((time.time()-t)*1000/len(chars),2),'ms')
        print(samples[:4])
