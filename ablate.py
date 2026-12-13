"""Exploratory intervention after the pre-specified nores experiment.
Do X-only residuals preferentially help X and Y-only residuals preferentially help Y?
No recognizer input determines the removal masks.
"""
from pathlib import Path
import hashlib,json,sys
import numpy as np
from multi import OUT,csvout
from stroke import medians,Pair
from evaluate import build
def generate(data,strokes,dest):
    db=medians(strokes);cases,pixels,keys=build(data)
    dest.mkdir(exist_ok=True,parents=True)
    outs=[];info=[];cc=[]
    for r,mm in zip(cases,pixels):
        g=Pair(db,r['x'],r['y'],r['T'])
        if not g.ux or not g.uy:continue
        z=np.array(r['stats']['joint']['z'])
        a=list(range(g.n,g.n+g.ln));b=list(range(g.n+g.ln,g.k))
        full=mm[keys.index('joint')]
        assert np.array_equal(full,np.array(g.raster(z)))
        def remove(sub):
            return np.asarray(g.raster(z,mask=sub))
        xy=[remove(a),remove(b)]
        one={i:remove([i]) for i in a+b}
        base=255.-full
        def loss(im):return (np.maximum(0,im.astype(float)-full).sum()/255)
        area={i:loss(im) for i,im in one.items()}
        # Maximize the smaller visible ink area, subject to a factor 1.25 area match.
        valid=[(i,j) for i in a for j in b if min(area[i],area[j])>=10 and max(area[i],area[j])<=1.25*min(area[i],area[j])]
        ok=bool(valid)
        i,j=max(valid,key=lambda pair:min(area[pair[0]],area[pair[1]])) if ok else (a[0],b[0])
        outs.append(np.stack(xy+([one[i],one[j]] if ok else xy)))
        cc.append({k:r[k] for k in ('id','arm','x','y','T')})
        info.append(dict(**cc[-1],nx=len(a),ny=len(b),visibleX=round(loss(xy[0]),3),visibleY=round(loss(xy[1]),3),
                         matched=int(ok),i=i if ok else '',j=j if ok else '',areaX=round(area[i],3) if ok else '',areaY=round(area[j],3) if ok else ''))
    arr=np.stack(outs)
    np.save(dest/'main.npy',arr)
    (dest/'cases.json').write_text(json.dumps(cc,ensure_ascii=False),encoding='utf-8')
    (dest/'meta.json').write_text(json.dumps(dict(keys=['hideX','hideY','oneX','oneY'],digest=hashlib.sha256(arr.tobytes()).hexdigest())))
    csvout(OUT/'ablation_design.csv',info)
    print(len(outs),'both residuals',sum(r['matched'] for r in info),'area matched')
    print('One-stroke masks for unmatched pairs are padding only! Exclude matched=0 from all one-stroke analyses.')
if __name__=='__main__':generate(*map(Path,sys.argv[1:]))
