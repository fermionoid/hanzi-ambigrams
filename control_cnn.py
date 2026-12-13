"""A closed 3,000-way secondary reader. Fixed 25 epochs. No ambigram images or transformed labels in training."""
from pathlib import Path
import argparse,hashlib,random,json,time
import numpy as np
import torch
import torch.nn as nn
from torch.nn import functional as F
from PIL import Image

def block(a,b,s=1):
    return nn.Sequential(nn.Conv2d(a,b,3,s,1,bias=False),nn.BatchNorm2d(b),nn.GELU())
class Skip(nn.Module):
    def __init__(self,d):
        super().__init__()
        self.main=nn.Sequential(block(d,d),nn.Conv2d(d,d,3,1,1,bias=False),nn.BatchNorm2d(d))
    def forward(self,x):return F.gelu(self.main(x)+x)
def model():
    return nn.Sequential(block(1,32),block(32,48,2),Skip(48),block(48,80,2),Skip(80),
                         block(80,128,2),Skip(128),block(128,128),nn.Flatten(),
                         nn.Linear(128*25,384,bias=False),nn.BatchNorm1d(384),nn.Dropout(.12),
                         nn.Linear(384,3000))
def aug(x):
    # No reflections. Scale and translate modestly, shear, vary width and contrast.
    b=x.shape[0];d=x.device
    a=torch.rand((b,2,3),device=d)*2-1
    a[:,:,2]*=.115
    a[:,:,:2]*=.125
    a[:,0,0]+=1;a[:,1,1]+=1
    g=F.affine_grid(a,x.shape,align_corners=False)
    x=F.grid_sample(x,g,mode='bilinear',padding_mode='zeros',align_corners=False)
    r=torch.rand((b,1,1,1),device=d)
    x=x+(r-.4).clamp(0,.6)*(F.max_pool2d(x,3,1,1)-x)
    x=x-(.3-r).clamp(0,.3)*(F.max_pool2d(-x,3,1,1)+x)
    x=x*(.82+.28*torch.rand((b,1,1,1),device=d))
    return x
def norm(a):return (a-.15)/.32
def tensor(a,device):return (1-torch.from_numpy(np.ascontiguousarray(a)).to(device).float()/255).view(-1,1,40,40)
def shrink(im):return np.asarray(Image.fromarray(im).resize((40,40),Image.Resampling.LANCZOS))
@torch.no_grad()
def pred(net,z,batch=256):
    net.eval()
    return torch.cat([net(norm(y)).argmax(1) for y in z.split(batch)]).cpu().numpy()
def main(folder,bank,device,epochs,bs):
    s=261214
    random.seed(s);np.random.seed(s);torch.manual_seed(s)
    arr=np.load(folder/'train.npy')
    x=tensor(arr,device)
    labels=torch.arange(3000,device=device).repeat(arr.shape[0])
    st=time.time()
    net=model().to(device)
    opt=torch.optim.AdamW(net.parameters(),weight_decay=.025,lr=.003)
    nb=len(x)//bs
    schedule=torch.optim.lr_scheduler.OneCycleLR(opt,max_lr=.003,epochs=epochs,steps_per_epoch=nb,pct_start=.1,div_factor=10,final_div_factor=50)
    print('train',x.shape,device,bs,epochs,nb,torch.__version__,flush=True)
    hist=[]
    for e in range(epochs):
        net.train();perm=torch.randperm(len(labels),device='cpu').to(device)
        ok=torch.zeros((),device=device);losses=torch.zeros((),device=device)
        for ix in perm[:nb*bs].view(-1,bs):
            y=labels[ix];z=aug(x[ix])
            logits=net(norm(z))
            loss=F.cross_entropy(logits,y,label_smoothing=.03)
            opt.zero_grad(set_to_none=True);loss.backward();opt.step();schedule.step()
            ok+=(logits.detach().argmax(1)==y).sum()
            losses+=loss.detach()
        obj=dict(epoch=e+1,acc=round(ok.item()/(bs*nb),6),loss=round(losses.item()/nb,6),elapsed=round(time.time()-st,2))
        assert np.isfinite(obj['loss'])
        print(obj,flush=True);hist.append(obj)
        if (e+1)%5==0 or e==epochs-1:torch.save(net.state_dict(),folder/'reader.pt')
    # Only inspect held-out ordinary fonts once training is over.
    ctrl=[]
    for name in ['sans','serif','kai','bold','light','neo']:
        a=np.load(bank/(name+'.npz'))['im']
        hits=pred(net,tensor(np.stack([shrink(im) for im in a]),device))==np.arange(len(a))
        ctrl.append(dict(font=name,n=len(hits),hits=int(hits.sum())))
    meta=dict(seed=s,epochs=epochs,device=str(device),batch=bs,torch=torch.__version__,train_sha256=hashlib.sha256(arr.tobytes()).hexdigest(),
              weights_sha256=hashlib.sha256((folder/'reader.pt').read_bytes()).hexdigest(),history=hist,controls=ctrl)
    (folder/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(ctrl,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path);p.add_argument('bank',type=Path);p.add_argument('--device',default='cpu')
    p.add_argument('--epochs',type=int,default=25);p.add_argument('--bs',type=int,default=256)
    a=p.parse_args();main(a.folder,a.bank,torch.device(a.device),a.epochs,a.bs)
