"""Reproduce the original self-OT result, then separate identity, open and specified reads."""
from pathlib import Path
import csv,random,os,json,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import ot
from scipy.stats import spearmanr
from multiprocessing import get_context
from functools import lru_cache

HERE=Path(__file__).resolve().parent
BASE=Path(os.environ.get('AMBI_REPO',HERE.parent))
V=BASE/'cn_ambigram_derisk_v5'
OUT=HERE/'results'
FONT=Path('/System/Library/Fonts/Hiragino Sans GB.ttc')
TT=('mirrorH','mirrorV','rot180')
def flip(a,t):
    return a[:,::-1] if t=='mirrorH' else a[::-1,:] if t=='mirrorV' else a[::-1,::-1]
@lru_cache(None)
def costs(g):
    u=np.indices((g,g)).reshape(2,-1).T/(g-1)
    return ((u[:,None,:]-u[None,:,:])**2).sum(axis=-1)
def w2(a,b):
    m=costs(len(a))
    x=a.ravel(); y=b.ravel()
    i=np.flatnonzero(x);j=np.flatnonzero(y)
    return float(np.sqrt(max(0.,ot.emd2(x[i],y[j],m[np.ix_(i,j)]))))
def measure(im,g=24):
    a=255.-np.asarray(im.resize((g,g),Image.Resampling.LANCZOS),float)
    assert a.sum()>0
    return a/a.sum()
@lru_cache(None)
def typeface(pt):
    return ImageFont.truetype(str(FONT),pt)
def render(ch,variant):
    n,pt=(120,92) if variant=='legacy' else (224,134)
    im=Image.new('L',(n,n),255);font=typeface(pt)
    d=ImageDraw.Draw(im)
    if variant=='legacy':
        d.text((60,60),ch,font=font,fill=0,anchor='mm')
    else:
        l,t,r,b=d.textbbox((0,0),ch,font=font)
        d.text(((n-r-l)/2,(n-b-t)/2),ch,font=font,fill=0)
    return im
def one(c):
    out={t:{} for t in TT}
    for name in ('legacy','matched'):
        im=render(c,name)
        a=measure(im)
        for t in TT:
            b=measure(im.transpose({'mirrorH':Image.Transpose.FLIP_LEFT_RIGHT,'mirrorV':Image.Transpose.FLIP_TOP_BOTTOM,'rot180':Image.Transpose.ROTATE_180}[t]))
            out[t]['W_'+name]=round(w2(a,b),9)
            out[t]['L2_'+name]=round(float(np.linalg.norm(a-b)),9)
    return c,out
def write_csv(path,rs):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n')
        w.writeheader();w.writerows(rs)
def label(r):
    up=int(r['up_readable']) and r['up_pred']==r['char']
    t=int(r['t_readable'])
    return dict(transformed=t,legacy_both=int(int(r['up_readable']) and t),exact_up=int(up),strict_any=int(up and t),
        self=int(up and t and r['t_pred']==r['char']),different=int(up and t and r['t_pred']!=r['char']))
def main():
    from sklearn.metrics import roc_auc_score
    src=V/'atlas_multitransform_v5.csv'
    data=list(csv.DictReader(src.open(encoding='utf-8')))
    rs=[r for r in data if r['script']=='simp']
    chars=sorted({r['char'] for r in rs})
    assert len(chars)==3000 and len(set((r['char'],r['transform']) for r in rs))==len(rs)==9000
    sample=set(random.Random(0).sample(chars,600))
    for r in data:r.update(label(r))
    atlas=[]
    for s in ('simp','trad','kana'):
        for t in TT:
            a=[r for r in data if r['script']==s and r['transform']==t]
            atlas.append(dict(script=s,T=t,n=len(a),**{k:sum(x[k] for x in a) for k in label(a[0])}))
    write_csv(OUT/'counts.csv',atlas)
    dest=OUT/'self.csv'
    if not dest.exists():
        with get_context('spawn').Pool(int(os.getenv('WORKERS',5))) as pool:
            dist=dict(pool.imap(one,chars,chunksize=12))
        for r in rs:r.update(**dist[r['char']][r['transform']],poster=int(r['char'] in sample))
        write_csv(dest,rs)
    rs=list(csv.DictReader(dest.open(encoding='utf-8')))
    assert len(rs)==9000
    stats=[]
    for split in ('poster600','remaining2400','all3000'):
        for t in TT:
            a=[r for r in rs if r['transform']==t and (split=='all3000' or (split=='poster600')==bool(int(r['poster'])))]
            for k in ('W_legacy','W_matched','L2_legacy','L2_matched','stroke_count'):
                x=np.array([float(r[k]) for r in a])
                for yname in ('legacy_both','self','different','strict_any'):
                    y=np.array([int(r[yname]) for r in a])
                    ix=np.argsort(x,kind='stable')
                    val=dict(split=split,T=t,metric=k,endpoint=yname,n=len(a),success=int(y.sum()),
                        spearman=round(float(spearmanr(x,y).statistic),6),auc=round(float(roc_auc_score(y,-x)),6))
                    val.update({f'Q{i+1}_hits':int(y[idx].sum()) for i,idx in enumerate(np.array_split(ix,5))})
                    stats.append(val)
                    if k=='W_legacy' and t=='mirrorH':print(val,flush=True)
    write_csv(OUT/'atlas_metrics.csv',stats)
    (OUT/'atlas_provenance.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (FONT,src)},indent=2)+'\n')
if __name__=='__main__':main()
