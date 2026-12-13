"""Build or read back the third, post hoc comparison using actual saved binary projections."""
from pathlib import Path
import hashlib,json,sys,shutil
import numpy as np
from multi import csvrows,csvout,markers,OUT
from evaluate import build,cache_key
from statistics_v7 import compare,keyed
from freeze import load,ROOT

def prepare(dest,bank,models,prev,smoke):
    cases,arr,keys=build(prev)
    mix=csvrows(OUT/'medium_source.csv')
    ix={int(r['id']):int(r['sweep']) for r in mix if r['mode']=='gray'}
    allcases=load(OUT/'challenge.csv')+load(OUT/'validation.csv')
    sel=[0,4,751]if smoke else range(1080)
    tasks=[]
    for i in sel:
        assert i==int(cases[i]['id'])
        tasks.append(dict(**allcases[i],blend=ix[i],**{k+'_hash':cache_key(arr[i,keys.index(k+'_gray')]).hex() for k in ('joint','sweep')}))
    dest.mkdir(exist_ok=False,parents=True)
    for f in ('reader.py','search.py','stroke.py','archive_atlas.py','shape_worker.py'):
        shutil.copyfile(ROOT/f,dest/('worker.py' if f=='shape_worker.py' else f))
    (dest/'bank').mkdir();(dest/'models').mkdir()
    for f in ('sans','serif','kai','bold','light','neo'):shutil.copyfile(bank/(f+'.npz'),dest/'bank'/(f+'.npz'))
    for k in ('easy.onnx','cn.onnx','pp.onnx','readers.json'):shutil.copyfile(models/k,dest/'models'/k)
    prev_frames=np.zeros_like(arr[:,0])
    prev_frames[list(sel)]=arr[list(sel),keys.index('joint_gray')]
    np.savez_compressed(dest/'past.npz',frames=prev_frames)
    parts=[dict(tasks=tasks[i:i+5])for i in range(0,len(tasks),5)]
    (dest/'manifest.json').write_text(json.dumps(dict(workers=min(16,len(parts)),items=parts),ensure_ascii=False),encoding='utf-8')
    print(len(parts),'blocks')
def collect(job,dest,medium):
    pairs=load(OUT/'challenge.csv')+load(OUT/'validation.csv')
    rows,prev,pk=build(medium)
    cases=[];ims=[];pp=[];par=[]
    for m,f,data in markers(job):
        arr=np.load(f/'ink.npz')['frames']
        assert hashlib.sha256(arr.tobytes()).hexdigest()==data['ink_sha256']
        keys=data['keys']
        for r,a in zip(data['cases'],arr):
            i=int(r['id']);assert i==len(cases) and all(r[k]==v for k,v in pairs[i].items())
            cases.append(pairs[i]);ims.append(a)
            for name in ('joint','sweep'):
                assert np.array_equal(a[keys.index(name+'128')],prev[i,pk.index(name+'_post')])
            for k in keys:
                x,y,s,t=r['pp'][k]
                pp.append(dict(**pairs[i],method=k,a=x,b=y,ca=s,cb=t,up=int(x==r['x']),alt=int(y==r['y']),dual=int(x==r['x'] and y==r['y'])))
            par.append(dict(id=i,**{name:j[0]for name,j in r['chosen'].items()}))
    assert len(cases)==1080
    a=np.stack(ims)
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'meta.json').write_text(json.dumps(dict(keys=keys,digest=cache_key(a).hex())))
    (dest/'cases.json').write_text(json.dumps(cases,ensure_ascii=False),encoding='utf-8')
    np.save(dest/'main.npy',a)
    csvout(OUT/'shapes_pp.csv',pp)
    csvout(OUT/'shapes_selected.csv',par)
def summary():
    readers=('pp','cnn')
    shape={r:keyed('shapes_'+r+'.csv') for r in readers}
    other={r:keyed('medium_'+r+'.csv')for r in readers}
    all_rows=csvrows(OUT/'challenge.csv')+csvrows(OUT/'validation.csv')
    res=[];cc=[]
    for split,l,h in [('main',0,750),('extra',750,1080)]:
        for q in ('pp','cnn','both'):
            rd=readers if q=='both' else [q]
            def mask(d,k):return np.array([int(all(int(d[r][i,k]['dual'])for r in rd))for i in range(l,h)])
            scores={k:mask(shape,k)for k in ('sdf','area','transport','joint90','joint128','joint166','sweep90','sweep128','sweep166')}
            scores['joint']=mask(other,'joint_binary');scores['sweep']=mask(other,'sweep_binary')
            for k in ('sweep','joint'):assert np.array_equal(mask(other,k+'_post'),scores[k+'128'])
            rec=dict(split=split,reader=q,n=h-l,**{k:int(s.sum())for k,s in scores.items()})
            res.append(rec);print(rec)
            for k in ('sdf','area','transport','sweep'):
                cc.append(dict(split=split,reader=q,method=k,**compare(scores['joint'],scores[k],[r['arm']+'_'+r['T'] for r in all_rows[l:h]])))
    csvout(OUT/'shapes_table.csv',res);csvout(OUT/'shapes_contrasts.csv',cc)
if __name__=='__main__':
    if sys.argv[1]=='summary':summary()
    elif sys.argv[1]=='collect':collect(*map(Path,sys.argv[2:5]))
    else:prepare(*map(Path,sys.argv[2:6]),sys.argv[1]=='smoke')
