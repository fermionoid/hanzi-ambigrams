"""Rebuild the three-example introduction from stroke paths, without a GIF input.
Pass a suitable CJK TrueType file as the only argument. English labels use a common sans font.
"""
from pathlib import Path
import sys,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from ambigram import database,saved,Pair

def build(font):
    w,h=1056,374
    db=database()
    samples=[('水','火','mirrorV','TOP / BOTTOM'),('悲','罪','rot180','HALF-TURN'),('人','入','mirrorH','LEFT / RIGHT')]
    allpaths=[]
    for x,y,t,label in samples:
        g=Pair(db,x,y,t);z=np.array(saved(x,y,t)['z'])
        allpaths.append(g.polygons(z))
    F=ImageFont.truetype(font,31)
    E=ImageFont.truetype(font,14)
    pal=Image.new('P',(1,1))
    cs=[]
    for u in [np.array([28,28,24]),np.array([166,48,31])]:
        for a in np.linspace(0,1,128):
            cs+=np.round(u*(1-a)+np.array([249,247,239])*a).astype(int).tolist()
    pal.putpalette(cs)
    def frame(part):
        ang=math.pi*part;sn,co=math.sin(ang),math.cos(ang)
        im=Image.new('RGB',(w,h),(249,247,239));dr=ImageDraw.Draw(im)
        for j,(x,y,t,label) in enumerate(samples):
            center=176+j*352
            if j:dr.line((center-176,29,center-176,h-29),fill='#dedbd0')
            dr.text((center,22),label,font=E,anchor='mt',fill='#866960')
            layer=Image.new('L',(580,580),255);draw=ImageDraw.Draw(layer)
            for poly in allpaths[j]:
                if poly is None:continue
                px,py=(poly-.5).T
                if t=='rot180':X=px*co-py*sn;Y=py*co+px*sn;Z=0
                elif t=='mirrorV':X=px;Y=py*co;Z=py*sn
                else:X=px*co;Y=py;Z=-px*sn
                sc=580/(1-Z*.32)
                pts=np.stack([290+X*sc,290+Y*sc],axis=1)
                draw.polygon(pts.ravel().tolist(),fill=0)
            layer=layer.resize((290,290),Image.Resampling.LANCZOS)
            im.paste((26,25,21),(center-145,33,center+145,323),layer.point(lambda a:255-a))
            dx=42
            dr.text((center-dx,330),x,font=F,anchor='mm',fill='#a6301f' if part<.5 else '#8a887f')
            dr.text((center+dx,330),y,font=F,anchor='mm',fill='#a6301f' if part>=.5 else '#8a887f')
            dr.line((center-14,330,center+14,330),fill='#9a9682',width=1)
            for sign in [-1,1]:
                dr.line((center+14*sign,330,center+9*sign,330-4*sign),fill='#9a9682')
        return im.quantize(palette=pal,dither=Image.Dither.NONE)
    phases=[.5-.5*math.cos(math.pi*k/19) for k in range(20)]
    frames=[frame(t)for t in phases];order=frames+frames[-2:0:-1]
    times=[1600 if i in (0,19) else 40 for i in range(len(order))]
    order[0].save(here/'turn.gif',save_all=True,append_images=order[1:],duration=times,loop=0,optimize=False,
                  comment=b'2026-12-14. Adapted Arphic glyph medians via stroke interpolation. Arphic Public License, see licenses/ARPHICPL.TXT.')
if __name__=='__main__':build(sys.argv[1])
