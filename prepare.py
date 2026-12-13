"""Recreate the six raster banks from locally supplied font files. No download or network."""
from pathlib import Path
import argparse,json,hashlib,shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from ambigram import database,BASE

def main(fonts,out,strict):
    out.mkdir(parents=True,exist_ok=True)
    inventory=(BASE/'results/inventory.txt').read_text(encoding='utf-8')
    db=database()
    assert len(inventory)==len(set(inventory))==3000
    (out/'chars.txt').write_text(inventory,encoding='utf-8')
    chars=set(inventory)
    subset={k:db[k] for k in db if k in chars}
    (out/'strokes.json').write_text(json.dumps(subset,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    cfg=json.loads((BASE/'results/fonts.json').read_text(encoding='utf-8'))
    for k,s in cfg.items():
        p=fonts/s['file']
        match=hashlib.sha256(p.read_bytes()).hexdigest()==s['sha256']
        if not match and strict:raise ValueError(f'{p.name} does not match the published font hash')
        f=ImageFont.truetype(str(p),112)
        ims=[]
        for ch in inventory:
            im=Image.new('L',(160,160),255);d=ImageDraw.Draw(im)
            l,t,r,b=d.textbbox((0,0),ch,font=f)
            d.text(((160-r-l)/2,(160-b-t)/2),ch,font=f,fill=0)
            ims.append(np.asarray(im))
        x=np.stack(ims)
        same=hashlib.sha256(x.tobytes()).hexdigest()==s['bitmap_sha256']
        if not same and strict:raise ValueError(f'Raster hash mismatch for {p.name}. Check Pillow and FreeType versions.')
        print(p.name,'font hash match',match,'pixel hash match',same,flush=True)
        np.savez_compressed(out/(k+'.npz'),im=x)
    shutil.copyfile(BASE/'results/fonts.json',out/'fonts.json')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('fonts',type=Path)
    cli.add_argument('--out',type=Path,default=Path('bank'))
    cli.add_argument('--strict',action='store_true')
    a=cli.parse_args();main(a.fonts,a.out,a.strict)
