"""Verify six-font grid, including identical glyph denominator and up/down checks."""
from pathlib import Path
import csv,json,gzip,hashlib,io,sys,os
import numpy as np

OUT=Path(__file__).resolve().parent/'results'
FACES=('sans','serif','kai','bold','light','neo')
TT=('mirrorH','mirrorV','rot180')
RR=('easy','cn','pp')
def csvout(dest,rows):
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    b=s.getvalue().encode()
    dest.write_bytes(gzip.compress(b,mtime=0) if dest.suffix=='.gz' else b)
def csvrows(path):
    with (gzip.open if path.suffix=='.gz' else open)(path,'rt',encoding='utf-8') as f:return list(csv.DictReader(f))
def markers(job):
    if (job/'local').is_dir() and not (job/'status.json').is_file():
        tasks=json.loads((job/'manifest.json').read_text(encoding='utf-8'))['items']
        for i,t in enumerate(tasks):
            d=job/'local'/f'{i:06d}'
            assert json.loads((d/'input.json').read_text(encoding='utf-8'))==t
            yield t,d,json.loads((d/'result.json').read_text(encoding='utf-8'))
        return
    obj=json.loads((job/'status.json').read_text())
    assert obj['state']=='completed' and obj['remaining']==0 and obj['failed']==0
    it=json.loads((job/'manifest.json').read_text(encoding='utf-8'))['items']
    assert len(it)==obj['done']==obj['total']==len(list((job/'done').glob('*.json')))
    for i,c in enumerate(it):
        m=json.loads((job/'done'/f'{i:06d}.json').read_text())
        assert m['exit_code']==0 and int(m['id'])==i
        d=job/m['attempt'];assert d.resolve().is_relative_to(job.resolve())
        assert json.loads((d/'input.json').read_text(encoding='utf-8'))==c
        r=json.loads((d/'result.json').read_text(encoding='utf-8'))
        yield c,d,r
def collect(job):
    rows=[]
    for c,d,r in markers(job):
        block=csvrows(d/'block.csv')
        assert all(r[k]==v for k,v in c.items()) and len(block)==r['nrows']==(c['last']-c['first'])*3
        rows+=block
    assert len(rows)==54000
    csvout(OUT/'grid.csv.gz',rows)
def verify(rows):
    uni=set()
    assert len(rows)==len(set((r['font'],r['char'],r['T']) for r in rows))==54000
    for r in rows:
        assert r['font'] in FACES and r['T'] in TT
        assert all(0<=float(r[q+s])<=1.0001 for q in RR for s in ('_tc','_uc'))
        assert 0<=float(r['W'])<1.42
        uni.add(r['char'])
    assert len(uni)==3000
    return uni
def results(rows):
    from scipy.stats import spearmanr
    from sklearn.metrics import roc_auc_score
    table=[]
    for f in FACES:
        for t in TT:
            rs=[r for r in rows if r['font']==f and r['T']==t]
            assert len(rs)==3000
            for reader in RR:
                for gate in (.0,.5,.8):
                    W=np.array([float(r['W']) for r in rs])
                    L=np.array([float(r['L2']) for r in rs])
                    upright=np.array([r[reader+'_up']==r['char'] and float(r[reader+'_uc'])>=gate for r in rs])
                    valid=np.array([len(r[reader+'_t'])==1 and '\u4e00'<=r[reader+'_t']<='\u9fff' and float(r[reader+'_tc'])>=gate for r in rs])
                    same=np.array([r[reader+'_t']==r['char'] for r in rs])
                    for k,mask in [('any',upright&valid),('self',upright&valid&same),('different',upright&valid&(~same))]:
                        dct=dict(font=f,T=t,reader=reader,threshold=gate,endpoint=k,n=len(rs),up=int(upright.sum()),hits=int(mask.sum()))
                        for name,feat in [('W',W),('L2',L)]:
                            dct[name+'_rho']=round(float(spearmanr(feat,mask).statistic),6) if mask.any() else None
                            dct[name+'_auc']=round(float(roc_auc_score(mask,-feat)),6) if mask.any() else None
                        table.append(dct)
    csvout(OUT/'grid_metrics.csv',table)
    for gate in (0.,.5,.8):
        for t in TT:
            for k in ('self','different'):
                z=[u for u in table if u['threshold']==gate and u['endpoint']==k and u['T']==t]
                r=np.array([u['W_auc'] for u in z if u['W_auc'] is not None])
                print(gate,t,k, 'hits',sum(u['hits'] for u in z),'W_auc',np.quantile(r,[0,.5,1]).round(3), 'rho',round(float(np.median([u['W_rho'] for u in z if u['W_rho'] is not None])),3))
if __name__=='__main__':
    if len(sys.argv)>1:collect(Path(sys.argv[1]))
    rs=csvrows(OUT/'grid.csv.gz')
    verify(rs);results(rs)
