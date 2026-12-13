"""Render a selected or new Hanzi pair. Offline by default, no web requests."""
from pathlib import Path
import argparse,gzip,hashlib,json
from html import escape
import numpy as np
from stroke import Pair,transform,svg
BASE=Path(__file__).resolve().parent
def database():
    return json.loads((BASE/'data/medians.json').read_text(encoding='utf-8'))['medians']
def parameters():
    return json.loads(gzip.decompress((BASE/'results/joint.json.gz').read_bytes()))+json.loads((BASE/'results/examples.json').read_text(encoding='utf-8'))
def saved(x,y,t):
    return next((r for r in parameters() if (r['x'],r['y'],r['T'])==(x,y,t)),None)
def write_svg(g,z,mask):
    raw=svg(g.polygons(z,mask),title=f'{g.x} / {g.y} ({g.t})',ink='#000000')
    metadata=('Adapted from Make Me a Hanzi on 2026-12-14. Stroke medians were matched, interpolated and outlined. '
              'The glyph data are distributed under the Arphic Public License. No warranty.\n'+
              (BASE/'licenses/ARPHICPL.TXT').read_text(encoding='utf-8'))
    return raw.replace('<g fill=', '<metadata>'+escape(metadata)+'</metadata><g fill=',1)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('x',help='upright character')
    p.add_argument('y',help='target after transformation')
    p.add_argument('--transform','-t',required=True,choices=['mirrorH','mirrorV','rot180'],help='mirrorH = left/right, mirrorV = top/bottom')
    p.add_argument('--out',type=Path,default=Path('drawing'),help='output directory')
    p.add_argument('--mode',choices=['auto','geometry','search'],default='auto',help='auto uses a saved solution if available')
    p.add_argument('--models',type=Path,default=Path('models'))
    p.add_argument('--seed',type=int,default=0)
    p.add_argument('--hide',choices=['none','X','Y','residual'],default='none')
    p.add_argument('--size',type=int,default=160,help='160 reproduces the study raster')
    p.add_argument('--force',action='store_true')
    a=p.parse_args()
    db=database();x,y,t=a.x,a.y,a.transform
    if x not in db or y not in db:p.error('Each argument must be a single character present in data/medians.json')
    if not 32<=a.size<=4096:p.error('Size must be between 32 and 4096')
    g=Pair(db,x,y,t)
    if a.mode=='search':
        from search import Score,search,anchor_seed
        q=Score(a.models)
        if not all(x in r.mapping and y in r.mapping for r in q.readers):p.error('Target outside the source OCR vocabularies')
        best,_=search(g,q,anchor_seed(x,y,t,a.seed))
        z=best[0][1];kind='source-guided search'
    else:
        r=saved(x,y,t) if a.mode=='auto' else None
        z=np.array(r['z']) if r else g.initial()
        kind='saved experiment' if r and r['id']>=0 else 'selected illustration' if r else 'untested geometry'
    masks={'none':[],'X':range(g.n,g.n+g.ln),'Y':range(g.n+g.ln,g.k),'residual':range(g.n,g.k)}
    hidden=masks[a.hide]
    im=g.raster(z,size=a.size,mask=hidden)
    other=transform(im,t)
    targets=[a.out/(x+y+'_'+t+f)for f in ('.svg','_upright.png','_turned.png','.json')]
    if not a.force and any(f.exists() for f in targets):p.error('Output exists. Use a fresh directory or pass --force')
    a.out.mkdir(exist_ok=True,parents=True)
    targets[0].write_text(write_svg(g,z,hidden),encoding='utf-8')
    im.save(targets[1]);other.save(targets[2])
    meta=dict(x=x,y=y,T=t,origin=kind,parameters=z.tolist(),masked=a.hide,pixel_size=a.size,
              matched=g.n,extra_X=g.ln,extra_Y=g.gap-g.ln,sha256=hashlib.sha256(im.tobytes()).hexdigest(),
              notice='2026-12-14. Derived stroke geometry from Make Me a Hanzi. See licenses/ARPHICPL.TXT.')
    targets[3].write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{x} / {y}, {t}. {kind}. Wrote an SVG, two rasters and a parameter record to {a.out}')
if __name__=='__main__':main()
