"""Fixed, out-of-family training set. No generated glyphs, mirrors or pair labels are used."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import hashlib,json,sys,os
from PIL import Image,ImageFont,ImageDraw
import numpy as np

FILES=['HarmonyOS_Sans_SC_Regular.ttf','HarmonyOS_Sans_SC_Black.ttf','SmileySans-Oblique.ttf',
        'wqy-microhei.ttc','wqy-zenhei.ttc']+[q+'-Regular.ttf' for q in
        ('LiuJianMaoCao','LongCang','MaShanZheng','Xiaolai','ZCOOLKuaiLe','ZCOOLQingKeHuangYou','ZCOOLXiaoWei','ZhiMangXing')]
def face(p):
    path,chars=p
    font=ImageFont.truetype(str(path),76,index=0)
    ims=[]
    for c in chars:
        im=Image.new('L',(112,112),255)
        d=ImageDraw.Draw(im)
        l,t,r,b=d.textbbox((0,0),c,font=font)
        d.text(((112-r-l)/2,(112-t-b)/2),c,font=font,fill=0)
        a=np.array(im.resize((40,40),Image.Resampling.LANCZOS))
        assert np.ptp(a)>10
        ims.append(a)
    return np.stack(ims)
def main(src,bank,dest):
    dest.mkdir(exist_ok=True,parents=True)
    chars=(bank/'chars.txt').read_text(encoding='utf-8')
    paths=[src/name for name in FILES]
    with ProcessPoolExecutor(5) as pool:xs=np.stack(list(pool.map(face,[(p,chars) for p in paths])))
    assert xs.shape==(13,3000,40,40)
    np.save(dest/'train.npy',xs)
    (dest/'font_metadata.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},indent=2)+'\n')
    print(xs.shape,hashlib.sha256(xs.tobytes()).hexdigest())
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
