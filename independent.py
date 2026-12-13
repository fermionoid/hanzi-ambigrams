"""Two independent transfer readers. Neither is queried by search.py."""
from pathlib import Path
from ctypes import CDLL,c_int,c_char_p,c_void_p,string_at
from ctypes.util import find_library
import os,sys,time
import numpy as np
class Tesseract:
    def __init__(self,lang='chi_sim',psm=10):
        lib=os.getenv('AMBI_TESSLIB') or find_library('tesseract')
        if not lib and Path('/opt/homebrew/opt/tesseract/lib/libtesseract.dylib').exists():
            lib='/opt/homebrew/opt/tesseract/lib/libtesseract.dylib'
        if not lib:raise EnvironmentError('install libtesseract and chi_sim.traineddata')
        self.t=CDLL(lib)
        P=c_void_p;C=c_char_p;I=c_int
        for fn,ret,args in [('TessBaseAPICreate',P,[]),('TessBaseAPIInit3',I,[P,C,C]),('TessBaseAPISetPageSegMode',None,[P,I]),
          ('TessBaseAPISetImage',None,[P,P,I,I,I,I]),('TessBaseAPIGetUTF8Text',P,[P]),('TessDeleteText',None,[P]),
          ('TessBaseAPIClearAdaptiveClassifier',None,[P]),('TessBaseAPIDelete',None,[P]),('TessBaseAPISetVariable',I,[P,C,C])]:
            f=getattr(self.t,fn);f.argtypes=args;f.restype=ret
        self.h=self.t.TessBaseAPICreate()
        assert self.t.TessBaseAPIInit3(self.h,os.fsencode(os.environ['TESSDATA_PREFIX']) if 'TESSDATA_PREFIX' in os.environ else None,lang.encode())==0
        self.t.TessBaseAPISetPageSegMode(self.h,psm)
        self.t.TessBaseAPISetVariable(self.h,b'debug_file',os.fsencode(os.devnull))
    def __call__(self,img):
        a=np.ascontiguousarray(img,dtype=np.uint8)
        h,w=a.shape
        self.t.TessBaseAPIClearAdaptiveClassifier(self.h)
        self.t.TessBaseAPISetImage(self.h,a.ctypes.data,w,h,1,w)
        ptr=self.t.TessBaseAPIGetUTF8Text(self.h)
        if not ptr:return ''
        s=string_at(ptr).decode('utf-8').strip()
        self.t.TessDeleteText(ptr)
        return s
    def close(self):
        if self.h:self.t.TessBaseAPIDelete(self.h);self.h=None
if __name__=='__main__':
    bank=Path(sys.argv[1])
    c=(bank/'chars.txt').read_text(encoding='utf-8')
    tt=Tesseract()
    for face in ['sans','kai']:
        st=time.time()
        a=np.load(bank/(face+'.npz'))['im']
        idx=range(0,len(a),20)
        reads=[tt(a[i]) for i in idx]
        print(face,sum(s==c[i] for i,s in zip(idx,reads)),len(idx),'elapsed',time.time()-st,reads[:16])
    tt.close()
