"""Block packaging and exact replay checks for the secondary experiment."""
from pathlib import Path
import os,json,hashlib,shutil,sys,csv
import numpy as np
from multi import OUT,markers,csvrows,csvout
from evaluate import build,cache_key
from stroke import medians,Pair
def prepare(folder,models,strokes,dest,smoke):
    cases,frames,keys=build(folder)
    arm={int(t['id']):t for t in csvrows(OUT/'ablation_design.csv')}
    tasks=[]
    for r,ims in zip(cases,frames):
        z=r['stats']['joint']['z']
        k=r['id'];u=arm.get(k)
        b=bool(u and int(u['matched']))
        tasks.append({**{k:r[k] for k in ('id','x','y','T','arm')},'params':z,'hash':cache_key(ims[keys.index('joint')]).hex(),
            'both':u is not None,'matched':b,'ix':int(u['i']) if b else None,'iy':int(u['j']) if b else None})
    if smoke:tasks=[next(t for t in tasks if t['matched']==m and t['both']==q)for m,q in [(True,True),(False,True),(False,False)]]
    items=[{'tasks':tasks[i:i+6]}for i in range(0,len(tasks),6)]
    dest.mkdir(parents=True,exist_ok=False)
    for n in ('search.py','reader.py','stroke.py','sensitivity_worker.py'):
        shutil.copy2(OUT.parent/n,dest/('worker.py' if n=='sensitivity_worker.py' else n))
    shutil.copy2(strokes,dest/'strokes.json')
    (dest/'models').mkdir()
    for q in ('readers.json','easy.onnx','cn.onnx','pp.onnx'):
        shutil.copy2(models/q,dest/'models'/q)
    (dest/'manifest.json').write_text(json.dumps(dict(workers=min(16,len(items)),items=items),ensure_ascii=False,indent=1),encoding='utf-8')
    print(dest,len(items))
def collect(root,dest,strokes):
    db=medians(strokes)
    data=[];rows=[];ims=[];pp=[];allpars=[]
    for m,d,res in markers(root):
        a=np.load(d/'ink.npz')['frames']
        assert hashlib.sha256(a.tobytes()).hexdigest()==res['ink_sha256']
        for row,pair,src in zip(res['cases'],a,m['tasks']):
            mini={k:row[k] for k in ['id','x','y','T','arm']}
            assert all(src[k]==v for k,v in mini.items())
            g=Pair(db,row['x'],row['y'],row['T'])
            for i,name in enumerate(('rep1','rep2')):
                assert np.array_equal(pair[i],np.asarray(g.raster(np.array(row['extra'][name]['z']))))
            for name,(v,w,j,u) in row['scores'].items():
                pp.append(dict(**mini,method=name,a=v,b=w,ca=j,cb=u,up=int(v==row['x']),alt=int(w==row['y']),dual=int(v==row['x']and w==row['y'])))
            rows.append(mini);ims.append(pair)
            allpars.append({**mini,**row['extra']})
    assert len(set(r['id'] for r in rows))==750
    dest.mkdir(exist_ok=True,parents=True)
    arr=np.stack(ims)
    np.save(dest/'main.npy',arr)
    (dest/'meta.json').write_text(json.dumps(dict(keys=['rep1','rep2'],digest=hashlib.sha256(arr.tobytes()).hexdigest())))
    (dest/'cases.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf-8')
    (dest/'details.json').write_text(json.dumps(allpars,ensure_ascii=False),encoding='utf-8')
    csvout(OUT/'sensitivity_pp.csv',pp)
    for k in ('joint','rep1','rep2','oneX','oneY','hideX','hideY'):
        z=[r for r in pp if r['method']==k]
        print(k,len(z),sum(r['dual'] for r in z))
if __name__=='__main__':
    if sys.argv[1]=='collect':collect(*map(Path,sys.argv[2:5]))
    else:prepare(*map(Path,sys.argv[2:6]),sys.argv[1]=='smoke')
