"""Audit numerical claims without any network, OCR model, or private files."""
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.stats import binomtest,spearmanr
from sklearn.metrics import roc_auc_score,average_precision_score
import json,csv,sys,hashlib
from multi import OUT,csvout,csvrows,TT,RR,FACES,verify

SEED=20261214
N=20000
def interval(d,groups,seed=SEED):
    rng=np.random.default_rng(seed);b=np.zeros(N,dtype=float)
    groups=np.array(groups);d=np.asarray(d)
    for k in sorted(set(groups)):
        a=d[groups==k];z,n=np.unique(a,return_counts=True)
        # Resampling unique values with multiplicity is exactly the same experiment
        # as resampling paired observations, with substantially lower memory use.
        b+=rng.multinomial(len(a),n/n.sum(),size=N)@z
    return [float(v) for v in np.quantile(b/len(d),[.025,.975])]
def compare(a,b,groups):
    d=np.array(a,int)-np.array(b,int);w=int((d>0).sum());l=int((d<0).sum())
    lo,hi=interval(d,groups)
    return dict(n=len(d),a=int(sum(a)),b=int(sum(b)),delta=round(float(d.mean()),7),
                lo=round(lo,7),hi=round(hi,7),wins=w,losses=l,shared=int(np.sum(a*b)),
                exact_p=float(binomtest(w,w+l).pvalue) if w+l else 1.)
def keyed(path):
    rows=csvrows(OUT/path)
    index={(int(r['id']),r['method']):r for r in rows}
    assert len(rows)==len(index)
    for r in rows:
        assert r['x']!=r['y']
        assert int(r['up'])==int(r['x']==r['a']) and int(r['alt'])==int(r['y']==r['b'])
        assert int(r['dual'])==int(r['up'])*int(r['alt'])
    return index
def summary():
    ch=csvrows(OUT/'challenge.csv')
    assert hashlib.sha256((OUT/'challenge.csv').read_bytes()).hexdigest()=='54ca6b6e3d0efbf94e543e34c9d9f2b54c1a4d84595ff43bfd0420b8e7bc24ac'
    assert len(ch)==750 and len(set(''.join(r['x']+r['y'] for r in ch)))==1500
    assert all(int(r['id'])==i for i,r in enumerate(ch))
    assert not (set(''.join(r['x']+r['y'] for r in ch))&set((OUT/'exclude.txt').read_text(encoding='utf-8')))
    score={r:keyed('test_'+r+'.csv') for r in ('pp','cnn')}
    methods=sorted({m for _,m in score['pp']})
    assert len(methods)==17
    for ix in score.values():
        assert len(ix)==len(ch)*len(methods)
        for (i,k),r in ix.items():assert all(ch[i][x]==r[x] for x in ['T','arm','x','y'])
    rows=[]
    for i,c in enumerate(ch):
        r={k:c[k] for k in ('id','arm','T','x','y')}
        for m in methods:
            for reader in ('pp','cnn'):
                r[m+'_'+reader]=int(score[reader][i,m]['dual'])
            r[m+'_both']=r[m+'_pp']*r[m+'_cnn']
        rows.append(r)
    csvout(OUT/'dual.csv',rows)
    contrasts=[];groups=['all','read','near','random',*TT]
    for g in groups:
        z=[r for r in rows if g=='all' or g in (r['arm'],r['T'])]
        blocks=[r['arm']+'_'+r['T'] for r in z]
        for reader in ['pp','cnn','both']:
            a=np.array([r['joint_'+reader]for r in z])
            for name in methods:
                b=np.array([r[name+'_'+reader] for r in z])
                v=dict(split=g,reader=reader,method=name,**compare(a,b,blocks))
                contrasts.append(v)
    csvout(OUT/'contrasts.csv',contrasts)
    for row in contrasts:
        if row['method']=='sweep' and row['split']=='all':
            print(row)
    for m in methods:
        print(m, ' '.join(str(r['b']) for r in contrasts if r['method']==m and r['split']=='all'))
    if (OUT/'geometry_readouts.csv').is_file():
        diagnostic(ch,rows)
    if (OUT/'sensitivity_pp.csv').exists():
        sensitivity(ch,score)
def sensitivity(ch,score):
    more={'pp':keyed('sensitivity_pp.csv'),'cnn':keyed('ablation_cnn.csv')}
    rep={'pp':more['pp'],'cnn':keyed('seeds_cnn.csv')}
    design=csvrows(OUT/'ablation_design.csv')
    allids=range(len(ch))
    diffs=sum(more['pp'][i,'joint']['a']!=score['pp'][i,'joint']['a'] or more['pp'][i,'joint']['b']!=score['pp'][i,'joint']['b'] for i in allids)
    print('cross-platform recheck',len(ch)-diffs,len(ch))
    # Use the same CPU family to compare the intervened pairs and full outputs.
    agg=[]
    for arm in ['all','read','near','random']:
        for r in ['pp','cnn','both']:
            readers=[r] if r!='both' else ['pp','cnn']
            sel=[i for i in allids if arm=='all' or ch[i]['arm']==arm]
            seq=np.array([[int(all(int((score[q] if name=='joint' else rep[q])[i,name]['dual']) for q in readers))for i in sel] for name in ('joint','rep1','rep2')])
            agg.append(dict(split=arm,reader=r,n=len(sel),seed0=int(seq[0].sum()),seed1=int(seq[1].sum()),seed2=int(seq[2].sum()),
                            all3=int(seq.all(0).sum()),any3=int(seq.any(0).sum()),two_of_three=int((seq.sum(0)>=2).sum())))
    csvout(OUT/'seeds.csv',agg)
    print(agg[:3])
    ans=[]
    for k in ['hide','one']:
        ids=[int(r['id']) for r in design if k=='hide' or int(r['matched'])]
        for q in ['pp','cnn']:
            p=more[q]
            original=more[q] if q=='pp' else score[q]
            def arr(s):return np.array([[int((original if s=='joint' else p)[i,s][z]) for z in ('up','alt')] for i in ids])
            full,x,y=map(arr,['joint',k+'X',k+'Y'])
            for split in ['all','full_dual']:
                u=(np.ones(len(ids),bool) if split=='all' else full.all(1))
                f,a,b=full[u],x[u],y[u]
                z=np.array(ids)[u]
                dif=(b-a)@np.array([.5,-.5])
                lo,hi=interval(dif,[ch[i]['T']+'_'+ch[i]['arm'] for i in z])
                ans.append(dict(removed=k,reader=q,subset=split,n=len(z),fullX=int(f[:,0].sum()),fullY=int(f[:,1].sum()),
                            aX=int(a[:,0].sum()),aY=int(a[:,1].sum()),bX=int(b[:,0].sum()),bY=int(b[:,1].sum()),
                            selective=float(dif.mean()),ci_lo=lo,ci_hi=hi,positive=int((dif>0).sum()),negative=int((dif<0).sum()),
                            dissociation=int(((a[:,0]==0)&(a[:,1]==1)&(b[:,0]==1)&(b[:,1]==0)&f.all(1)).sum())))
    csvout(OUT/'localization.csv',ans)
    for r in ans:
        if r['subset']=='all':print(r)
def diagnostic(ch,rows):
    features=csvrows(OUT/'geometry_readouts.csv')
    results=[]
    for split in ('all','near','read','random',*TT):
        idx=[i for i,r in enumerate(ch)if split=='all'or split in (r['T'],r['arm'])]
        for rdr in ('pp','cnn','both'):
            target=np.array([rows[i]['joint_'+rdr] for i in idx])
            if target.min()==target.max():continue
            for k in list(features[0])[1:]:
                x=np.array([float(features[i][k]) for i in idx])
                if np.ptp(x)==0:continue
                results.append(dict(split=split,reader=rdr,n=len(idx),hits=int(target.sum()),predictor=k,
                     auc=round(float(roc_auc_score(target,x)),6),ap=round(float(average_precision_score(target,x)),6),rho=round(float(spearmanr(x,target).statistic),6)))
    csvout(OUT/'rank_metrics.csv',results)
if __name__=='__main__':summary()
