"""Check the 1-bit and budget-split results and compute paired summaries."""
from pathlib import Path
import hashlib,json,sys
from collections import Counter
import numpy as np
from multi import markers,OUT,csvout,csvrows
from evaluate import build
from statistics_v7 import compare,interval,keyed
from freeze import load
def collect(folder,old,dest):
    prior,priorpix,names=build(old)
    pairs=load(OUT/'challenge.csv')+load(OUT/'validation.csv')
    assert len(pairs)==1080 and len(set(''.join(p['x']+p['y'] for p in pairs)))==2160
    rows=[];frames=[];geometry=[];pp=[];keys=[];control=[0,0]
    for m,d,r in markers(folder):
        a=np.load(d/'ink.npz')['frames']
        assert hashlib.sha256(a.tobytes()).hexdigest()==r['ink_sha256']
        if not keys:keys=r['keys']
        assert keys==r['keys']
        for data,row in zip(a,r['cases']):
            i=row['id']
            assert i==len(rows) and all(row[k]==v for k,v in pairs[i].items())
            if i<750:
                for k,name in enumerate(('joint','sweep')):
                    control[k]+=int(np.array_equal(data[keys.index(name+'_gray')],priorpix[i,names.index(name)]))
            v={k:row[k] for k in ('id','x','y','arm','T')};rows.append(v);frames.append(data)
            for t in ['gray','binary']:
                g=row['geometry'][t]
                assert g['choice']==('pen' if g['pen48_score']>=g['sweep48_score'] else 'sweep')
                key='joint48' if g['choice']=='pen' else 'sweep48'
                assert np.array_equal(data[keys.index(key+'_'+t)],data[keys.index('mixed_'+t)])
                geometry.append(dict(id=i,mode=t,**{k:q for k,q in g.items() if not k.endswith('_z')}))
            for j,k in enumerate(keys):
                if not k.endswith('_gray'):
                    assert np.all((data[j]==0)|(data[j]==255))
                if k.endswith('_post'):
                    assert np.array_equal(data[j],255*(data[keys.index(k.replace('_post','_gray'))]>=128))
                x,y,s,t=row['pp'][k]
                pp.append(dict(**v,method=k,a=x,b=y,ca=s,cb=t,up=int(x==v['x']),alt=int(y==v['y']),dual=int(x==v['x'] and y==v['y'])))
    assert len(rows)==1080 and len(keys)==13
    dest.mkdir(exist_ok=True,parents=True)
    arr=np.stack(frames)
    print('gray reconstruction exact',control,len(rows))
    np.save(dest/'main.npy',arr)
    (dest/'cases.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf-8')
    (dest/'meta.json').write_text(json.dumps(dict(keys=keys,digest=hashlib.sha256(arr.tobytes()).hexdigest(),control=control)))
    csvout(OUT/'medium_source.csv',geometry)
    csvout(OUT/'medium_pp.csv',pp)
def summary():
    ix={'pp':keyed('medium_pp.csv'),'cnn':keyed('medium_cnn.csv')}
    cases=csvrows(OUT/'challenge.csv')+csvrows(OUT/'validation.csv')
    checks=[]
    for k in ix:
        for z in ('joint','sweep'):
            t=keyed('test_'+k+'.csv')
            same=sum((ix[k][i,z+'_gray']['a'],ix[k][i,z+'_gray']['b'])==(t[i,z]['a'],t[i,z]['b']) for i in range(750))
            checks.append(dict(reader=k,method=z,exact=same))
    print(checks)
    rows=[];diffs=[];interactions=[]
    for block,l,h in [('main',0,750),('extra',750,1080)]:
        ids=list(range(l,h))
        groups=[cases[i]['T']+'_'+cases[i]['arm'] for i in ids]
        def y(name,rd):
            return np.array([int(all(int(ix[r][i,name]['dual']) for r in (['pp','cnn'] if rd=='both' else [rd]))) for i in ids])
        for r in ('pp','cnn','both'):
            for t in ('gray','post','binary'):
                methods={m:y(m+'_'+t,r) for m in ['joint','sweep','mixed']+(['joint48','sweep48'] if t!='post' else [])}
                a={k:int(v.sum()) for k,v in methods.items()}
                rows.append(dict(split=block,reader=r,mode=t,n=h-l,**a))
                for m,n in [('joint','sweep'),('mixed','joint'),('mixed','sweep')]:
                    diffs.append(dict(split=block,reader=r,mode=t,A=m,B=n,**compare(methods[m],methods[n],groups)))
            d=(y('sweep_gray',r)-y('sweep_post',r))-(y('joint_gray',r)-y('joint_post',r))
            lo,hi=interval(d,groups)
            interactions.append(dict(split=block,contrast='excess_loss_'+r,mean=float(d.mean()),lo=lo,hi=hi))
        for t in ('gray','post','binary'):
            delta=lambda rdr:y('joint_'+t,rdr)-y('sweep_'+t,rdr)
            d=delta('cnn')-delta('pp')
            lo,hi=interval(d,groups)
            interactions.append(dict(split=block,contrast='reversal_'+t,mean=float(d.mean()),lo=lo,hi=hi))
    csvout(OUT/'medium_counts.csv',rows);csvout(OUT/'medium_contrasts.csv',diffs);csvout(OUT/'interactions.csv',interactions)
    for r in rows:print(*r.values())
    for r in interactions:print(r['split'],r['contrast'],*[round(r[k],4) for k in ['mean','lo','hi']])
if __name__=='__main__':
    if sys.argv[1]=='collect':collect(*map(Path,sys.argv[2:5]))
    elif sys.argv[1]=='summary':summary()
