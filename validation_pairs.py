"""Independent endpoint extension using only the 999 remaining characters.
These were available to the original pre-filter, so this tests transfer to the remaining pool.
"""
from select_pairs import *
def main(bank):
    vocab=(bank/'chars.txt').read_text(encoding='utf-8')
    used=set((OUT/'exclude.txt').read_text(encoding='utf-8'))
    used.update(''.join(r['x']+r['y'] for r in csvrows(OUT/'challenge.csv')))
    keep=[i for i,c in enumerate(vocab) if c not in used]
    left={vocab[i]:i for i in keep}
    assert len(keep)==999
    imgs=np.load(bank/'sans.npz')['im']
    near,ink=lowpairs(imgs,keep)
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
    out=[];taken=set();rng=random.Random(RNG+1)
    for z in range(45):
        tasks=list(banks);rng.shuffle(tasks)
        for g,t in tasks:
            for score,i,j in banks[g,t]:
                if i not in taken and j not in taken:break
            else:raise RuntimeError((z,g,t))
            taken.update([i,j])
            out.append((g,t,i,j))
    rest=sorted(set(keep)-taken);rng.shuffle(rest)
    for z in range(20):
        for t in TT:
            i,j=sorted([rest.pop(),rest.pop()])
            taken.update([i,j]);out.append(('random',t,i,j))
    assert len(taken)==2*len(out)==660
    rows=[]
    for z,(g,t,i,j) in enumerate(out):
        a=ink[i];b=flip(ink[j],t)
        rows.append(dict(id=z+750,arm=g,T=t,i=i,j=j,x=vocab[i],y=vocab[j],rep=0,
              Wxy=round(w2(a,b),8),Wxx=round(w2(a,flip(a,t)),8),Wyy=round(w2(ink[j],b),8),
              L2=round(float(np.linalg.norm(a-b)),8),easy_cross=cross[t].get((i,j),0.)))
    csvout(OUT/'validation.csv',rows)
    print('SHA256',hashlib.sha256((OUT/'validation.csv').read_bytes()).hexdigest(),flush=True)
    print(Counter((r['arm'],r['T']) for r in rows))
if __name__=='__main__':main(Path(sys.argv[1]))
