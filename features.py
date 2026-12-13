"""Before-generation and after-generation classifiers are reported in separate groups."""
from pathlib import Path
import sys,json,gzip
from multi import csvout,OUT,csvrows
from stroke import Pair,medians
import numpy as np
def export(bank,d):
    cases=json.loads((bank/'cases.json').read_text(encoding='utf-8'))
    db=medians(d)
    ch=csvrows(OUT/'challenge.csv')
    features=[];trace=[];params=[];support=[]
    for r,item in zip(cases,ch):
        s=r['stats'];f=s['font'];v=s['joint']
        ix=r['id']
        g=Pair(db,r['x'],r['y'],r['T'])
        assert int(item['id'])==ix
        ends=np.array(f['sansends'])
        direct=ends[:,0,1];reverse=ends[:,1,0]
        wf=[float(item[k]) for k in ('Wxx','Wyy')]
        # Normalization: larger always ranks as more promising.
        features.append(dict(id=ix,neg_mean_self=-float(np.mean(wf)),neg_pair=-float(item['Wxy']),neg_L2=-float(item['L2']),
            neg_total_strokes=-len(g.a)-len(g.b),neg_delta_strokes=-abs(len(g.a)-len(g.b)),
            matched_fraction=2*g.n/(len(g.a)+len(g.b)),easy_cross=float(item['easy_cross']),
            E_better=float(max(direct[0],reverse[0])),E_reciprocal=float((direct[0]+reverse[0])/2.),
            EC_better=float(max(direct.min(),reverse.min())),EC_reciprocal=float(.5*(direct.min()+reverse.min())),
            EC_opacity50=float(np.min(f['sansmid'])),EC_print=f['printscore'],EC_sweep=f['blendscore'],
            joint8=v['trace'][0][0],joint96=v['score']))
        params.append({**{k:r[k] for k in ('id','arm','x','y','T')},'z':v['z']})
        for method in ('gate','shift','center','easy','cn','joint'):
            a=s[method]
            support.append(dict(id=ix,method=method,n=a['n'],gap=a['gap'],selected=a['index'],score=a['score'],
                      easy=a['top'][0],cn=a['top'][1],both=int(all(a['top']))))
            for k,(obj,e,c,j)in enumerate(a['trace']):
                trace.append(dict(id=ix,method=method,budget=(k+1)*8,score=obj,selected=j,easy=e,cn=c,both=int(e and c)))
    csvout(OUT/'geometry_readouts.csv',features)
    csvout(OUT/'search_sources.csv',support)
    csvout(OUT/'trace.csv.gz',trace)
    (OUT/'joint.json.gz').write_bytes(gzip.compress(json.dumps(params,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
    print('checked',len(features),len(support),len(trace))
if __name__=='__main__':export(*map(Path,sys.argv[1:]))
