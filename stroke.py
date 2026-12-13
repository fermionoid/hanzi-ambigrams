"""One black drawing, two target characters. Coordinates are screen-oriented in an em square.
The only geometric input is Make Me a Hanzi stroke medians. No font binaries are embedded.
"""
import json,math
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image,ImageDraw
from html import escape

TRANSFORMS={'mirrorH':Image.Transpose.FLIP_LEFT_RIGHT,'mirrorV':Image.Transpose.FLIP_TOP_BOTTOM,'rot180':Image.Transpose.ROTATE_180}
def transform(im,T):return im.transpose(TRANSFORMS[T])
def medians(path,chars=None):
    """Accept original graphics.txt or a local JSON subset of the same medians."""
    if str(path).endswith('.json'):return json.loads(Path(path).read_text(encoding='utf-8'))
    db={}
    with Path(path).open(encoding='utf-8') as f:
        for row in f:
            o=json.loads(row)
            if o.get('medians') and (chars is None or o['character'] in chars):db[o['character']]=o['medians']
    return db
def sample(s,n=16):
    s=np.asarray(s,dtype=np.float64)
    u=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(s,axis=0),axis=1))]
    t=np.linspace(0.,u[-1],n)
    return np.column_stack([np.interp(t,u,s[:,i]) for i in range(2)])
def paths(strokes,T=None,old=False):
    a=np.stack([sample(s) for s in strokes])
    a[:,:,1]=900-a[:,:,1]
    a/=1024.
    if T in ('mirrorH','rot180'):a[:,:,0]=1-a[:,:,0]
    if T in ('mirrorV','rot180'):a[:,:,1]=(1-248/1024 if old else 1)-a[:,:,1]
    return a
def match(a,b,mode='optimal'):
    """Return (source index, partner index, reversed partner order, unit cost) and two gap lists."""
    v=a[:,None,:,:]-b[None,:,:,:]
    w=a[:,None,:,:]-b[None,:,::-1,:]
    d=np.linalg.norm(v,axis=-1).mean(-1)
    e=np.linalg.norm(w,axis=-1).mean(-1)
    rev=e<d
    cost=np.minimum(d,e)
    if mode=='greedy':
        candidates=sorted((cost[i,j],i,j) for i,j in np.ndindex(cost.shape) if cost[i,j]<=.35)
    elif mode=='optimal':
        # Full transport between strokes is not forced. At total gap cost .26 a pair can split.
        # Tangent discrepancy and relative length discourage collapsing perpendicular strokes.
        da=a[:,-1]-a[:,0];db=b[:,-1]-b[:,0]
        la=np.linalg.norm(np.diff(a,axis=1),axis=2).sum(1)
        lb=np.linalg.norm(np.diff(b,axis=1),axis=2).sum(1)
        term=np.minimum(np.linalg.norm(da[:,None]-db[None,:],axis=2),
                        np.linalg.norm(da[:,None]+db[None,:],axis=2))
        cost=cost+.15*term+.10*np.abs(la[:,None]-lb[None,:])
        n,m=cost.shape
        ext=np.zeros((n+m,n+m)); ext[:n,:m]=cost
        ext[n:,:m]=.13;ext[:n,m:]=.13
        i,j=linear_sum_assignment(ext)
        candidates=[(cost[l,r],int(l),int(r)) for l,r in zip(i,j) if l<n and r<m and cost[l,r]<.26]
    else:raise ValueError(mode)
    mx=set();my=set();pairs=[]
    for c,i,j in candidates:
        if i not in mx and j not in my:
            mx.add(i);my.add(j);pairs.append((i,j,bool(rev[i,j]),float(c)))
    return pairs,sorted(set(range(len(a)))-mx),sorted(set(range(len(b)))-my)
def smooth(z):
    z=z.clip(0,1);return z*z*(3-2*z)
def fit_box(lines):
    l=lines.min(axis=(0,1));h=lines.max(axis=(0,1))
    return (l+h)/2,max(.10,float(np.max(h-l)))
def outline(pts,width,tip,swell,tilt):
    """Variable-width ribbon in screen space, rounded at corners by three Laplacian steps."""
    n=pts.shape[1]
    q=np.linspace(0,1,n)[None,:]
    a=pts.copy()
    for _ in range(3):
        a[:,1:-1]=.25*(a[:,:-2]+2*a[:,1:-1]+a[:,2:])
    deriv=np.gradient(a,axis=1)
    tang=deriv/np.maximum(np.linalg.norm(deriv,axis=2,keepdims=True),1e-12)
    normal=np.stack([-tang[:,:,1],tang[:,:,0]],axis=2)
    taper=smooth(q/np.maximum(.03,tip))*smooth((1-q)/np.maximum(.03,tip))
    swell_profile=1+(swell-1)*np.exp(-((q-.20)/.17)**2)
    # positive tilt shifts ink towards the start, negative towards the end
    local=1+tilt[:,None]*(1-2*q)
    rad=.5*width[:,None]*swell_profile*(.25+.75*taper)*local
    delta=normal*rad[:,:,None]
    return np.concatenate([a+delta,(a-delta)[:,::-1]],axis=1)
def raster(polys,size=160,ss=2):
    im=Image.new('L',(size*ss,size*ss),255);d=ImageDraw.Draw(im)
    for p in polys:
        if p is not None:d.polygon((p*size*ss).reshape(-1).tolist(),fill=0)
    return im.resize((size,size),Image.Resampling.LANCZOS) if ss>1 else im
def svg(polys,title='Two readings',n=1024,ink='#121110'):
    paths=[]
    for u in polys:
        if u is None:continue
        xy=' '.join(f'{x:.2f},{y:.2f}' for x,y in u*n)
        paths.append(f'<polygon points="{xy}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" width="{n}" height="{n}">'
            f'<title>{escape(title)}</title><g fill="{ink}">'+''.join(paths)+'</g></svg>')
class Pair:
    """Stroke correspondences, endpoint-derived pen widths, and unmatched strokes as residual cues."""
    def __init__(self,db,x,y,T,mode='optimal',old=False):
        self.x=x;self.y=y;self.t=T
        a=paths(db[x]);b=paths(db[y],T,old)
        self.a=a;self.b=b
        self.pairs,self.ux,self.uy=match(a,b,mode)
        left=[];right=[]
        for i,j,rev,_ in self.pairs:
            left.append(a[i]);right.append(b[j,::-1] if rev else b[j])
        unmatched=[a[i] for i in self.ux]+[b[j] for j in self.uy]
        self.left=np.stack(left+unmatched)
        self.right=np.stack(right+unmatched)
        self.n=len(left)
        self.k=len(self.left)
        self.gap=self.k-self.n
        self.ln=len(self.ux)
        self.bump=np.exp(-((np.linspace(0,1,16)-.5)**2)/.08)[None,:,None]
        self.base=float(np.clip(.153/math.sqrt(.5*(len(a)+len(b))),.032,.087))
        self.dims=5+5*self.k
    def initial(self,t=.5,weak=.40):
        # scalar interpolation, taper, swell, width scale, slant, then five variables per stroke
        z=np.array([t,.115,1.20,1.,0.]+[0.]*(self.k*5))
        ln=self.ln;u=z[5:].reshape(-1,5)
        u[:,3]=1.
        u[self.n:self.n+ln,3]=weak*2*(1-t)
        u[self.n+ln:,3]=weak*2*t
        return z
    def clip(self,p):
        z=np.asarray(p).copy()
        z[:5]=np.clip(z[:5],[0,.045,1.,.67,-.09],[1,.28,1.52,1.24,.09])
        u=z[5:].reshape(-1,5)
        u[:]=np.clip(u,[-.40,-.065,-.065,.03,-.60],[.40,.065,.065,1.40,.60])
        u[:self.n,3]=np.maximum(.52,u[:self.n,3])
        return z
    def geometry(self,z):
        t,tip,swell,w,slant=z[:5]
        u=z[5:].reshape(-1,5)
        mix=np.clip(t+u[:,0:1,None],0,1)
        lines=self.left*(1-mix)+self.right*mix+self.bump*u[:,None,1:3]
        centre,span=fit_box(lines)
        lines=(lines-centre)*(.68/span)+.5
        lines[:,:,0]-=slant*(lines[:,:,1]-.5)
        widths=u[:,3]*w*self.base
        return lines,widths,tip,swell,u[:,4]
    def polygons(self,z,mask=()):
        lines,widths,tip,swell,tilt=self.geometry(z)
        # interpolate in arclength coordinates to avoid dropping short corners
        f=np.linspace(0,15,64)
        i=np.minimum(14,f.astype(int))
        p=lines[:,i]+(lines[:,i+1]-lines[:,i])*(f-i)[None,:,None]
        polys=outline(p,widths,tip,swell,tilt)
        return [q if j not in mask and widths[j]>.003 else None for j,q in enumerate(polys)]
    def raster(self,z,size=160,ss=2,mask=()):
        return raster(self.polygons(z,mask),size,ss)
    def propose(self,z,rng,temperature):
        q=z.copy()
        q[:5]+=temperature*rng.normal(size=5)*[.18,.05,.105,.11,.04]
        u=q[5:].reshape(-1,5)
        active=rng.random(self.k)<rng.uniform(.16,.80)
        if not np.any(active):active[rng.integers(self.k)]=True
        v=rng.normal(size=u.shape)*[.19,.021,.021,.16,.25]
        v[self.n:,3]*=1.8
        u[active]+=v[active]*temperature
        return self.clip(q)
