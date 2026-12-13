"""Make a character-disjoint challenge with a frozen bidirectional inventory.
Only the source EasyOCR predictions are consulted. No transfer outcomes enter selection.
"""
from pathlib import Path
import random,csv,json,sys,os,hashlib
from collections import Counter,defaultdict
from multiprocessing import get_context
import numpy as np
from PIL import Image,ImageFilter
from archive_atlas import w2,measure,flip
from multi import OUT,FACES,TT,RR,csvout,csvrows
RNG=20261214
def paircost(q):
    i,j,t=q
    a=_ink[i]; b=flip(_ink[j],t)
    return w2(a,b)
def set_ink(ink):
    global _ink
    _ink=ink
def lowpairs(ims,ix):
    coarse=[];ink=[]
    for a in ims:
        im=Image.fromarray(a)
        coarse.append(measure(im.filter(ImageFilter.GaussianBlur(2.7)),16))
        ink.append(measure(im))
    ink=np.stack(ink)
    coarse=np.stack(coarse)
    ids=np.array(ix)
    a=coarse[ix].reshape(len(ix),-1).astype('float32')
    v=(a**2).sum(axis=1)
    short=[];ranks=defaultdict(list)
    for t in TT:
        b=np.stack([flip(p,t) for p in coarse[ix]]).reshape(len(ix),-1).astype('float32')
        ds=v[:,None]+v[None,:]-2*a@b.T
        # Three directed nearest neighbours per source prevent a few dense
        # characters from occupying almost the entire global shortlist.
        np.fill_diagonal(ds,np.inf)
        jj=np.argpartition(ds,3,axis=1)[:,:3]
        edges=sorted({tuple(sorted((int(ids[i]),int(ids[j])))) for i in range(len(ix)) for j in jj[i]})
        short.extend((i,j,t) for i,j in edges)
    cache=os.getenv('AMBI_GRAPH_CACHE')
    if cache and Path(cache).exists():
        data=json.loads(Path(cache).read_text())
        assert data['sha']==hashlib.sha256(ink.tobytes()+str(short).encode()).hexdigest()
        return data['near'],ink
    with get_context('spawn').Pool(int(os.getenv('WORKERS',6)),initializer=set_ink,initargs=(ink,)) as pool:
        for (i,j,t),dist in zip(short,pool.imap(paircost,short,chunksize=12)):
            ranks[t].append((round(dist,9),i,j))
    near={t:sorted(ranks[t]) for t in TT}
    if cache:Path(cache).write_text(json.dumps(dict(sha=hashlib.sha256(ink.tobytes()+str(short).encode()).hexdigest(),near=near)))
    return near,ink
def main(bank):
    vocab=(bank/'chars.txt').read_text(encoding='utf-8')
    prior=Path(os.getenv('AMBI_REPO',OUT.parent.parent))/'cn_ambigram_derisk_v5'/'A4_eval.csv'
    old=set((OUT/'exclude.txt').read_text(encoding='utf-8'))
    if prior.is_file():
        assert old == set(vocab)&set(''.join(r['X']+r['Y'] for r in csvrows(prior)))
    keep=[i for i,c in enumerate(vocab) if c not in old]
    left={vocab[i]:i for i in keep}
    assert len(keep)==2499
    models=json.loads((bank.parent/'models'/'readers.json').read_text(encoding='utf-8'))
    assert all(set(vocab)<=set(m['vocab']) for m in models.values())
    imgs=np.load(bank/'sans.npz')['im']
    near,ink=lowpairs(imgs,keep)
    print('W2 ready',flush=True)
    # Only EasyOCR results on natural shapes. Any prediction matching the other target
    # is allowed; stricter confidence thresholds are reserved for separate diagnostics.
    cross={t:defaultdict(float) for t in TT}
    for r in csvrows(OUT/'grid.csv.gz'):
        a,b=r['char'],r['easy_t']
        if a not in left or b not in left or a==b or r['easy_up']!=a:continue
        k=tuple(sorted([left[a],left[b]]))
        l=cross[r['T']]
        l[k]=max(l[k],min(float(r['easy_uc']),float(r['easy_tc'])))
    banks={}
    for t,u in cross.items():
        banks['read',t]=iter(sorted([(-s,i,j) for (i,j),s in u.items()]))
        banks['near',t]=iter(near[t])
    out=[];used=set();rng=random.Random(RNG)
    for z in range(100):
        tasks=list(banks)
        rng.shuffle(tasks)
        for g,t in tasks:
            for score,i,j in banks[g,t]:
                if i not in used and j not in used:break
            else:raise RuntimeError((z,g,t))
            used.update([i,j])
            out.append((g,t,i,j))
    rest=sorted(set(keep)-used);rng.shuffle(rest)
    for z in range(50):
        for t in TT:
            i,j=sorted([rest.pop(),rest.pop()])
            used.update([i,j])
            out.append(('random',t,i,j))
    assert len(used)==2*len(out)==1500
    rows=[]
    for z,(g,t,i,j) in enumerate(out):
        a=ink[i];b=flip(ink[j],t)
        rows.append(dict(id=z,arm=g,T=t,i=i,j=j,x=vocab[i],y=vocab[j],rep=0,
              Wxy=round(w2(a,b),8),Wxx=round(w2(a,flip(a,t)),8),Wyy=round(w2(ink[j],b),8),
              L2=round(float(np.linalg.norm(a-b)),8),easy_cross=cross[t].get((i,j),0.)))
    csvout(OUT/'challenge.csv',rows)
    (OUT/'inventory.txt').write_text(vocab,encoding='utf-8')
    (OUT/'exclude.txt').write_text(''.join(sorted(set(vocab)&old)),encoding='utf-8')
    print('SHA256',hashlib.sha256((OUT/'challenge.csv').read_bytes()).hexdigest())
    print(Counter((r['arm'],r['T']) for r in rows))
    print('counts',len(used))
    for arm in ['near','read','random']:
        sub=[r for r in rows if r['arm']==arm]
        print(arm, 'Wxy',np.quantile([r['Wxy'] for r in sub],[0,.5,1]), 'score',np.quantile([r['easy_cross'] for r in sub],[0,.5,1]))
if __name__=='__main__':main(Path(sys.argv[1]))
