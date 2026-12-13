"""Export EasyOCR's pinned zh_sim_g2 recognizer to FP32 ONNX and stage two unused readers.
Run in an environment containing easyocr, torch, onnx, onnxruntime, rapidocr and cnocr.
This only uses existing, local model weights. Do not publish vendor data with this code.
"""
import hashlib,json,os,sys,shutil
from pathlib import Path
from importlib.util import find_spec
import torch
import numpy as np
import easyocr
import onnxruntime as rt
from PIL import Image

dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
torch.set_num_threads(1)
r=easyocr.Reader(['ch_sim','en'],detect_network='craft',detector=False,download_enabled=False,gpu=False,quantize=False,verbose=False)
class Rec(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.net=r.recognizer.eval()
    def forward(self,x):
        f=self.net.FeatureExtraction(x).mean(dim=2).transpose(1,2)
        return self.net.Prediction(self.net.SequenceModeling(f))
imgs=torch.from_numpy(np.random.default_rng(678).standard_normal((3,1,64,64)).astype('float32'))
rec=Rec().eval()
torch.onnx.export(rec,imgs[:1],dest/'easy.onnx',dynamo=False,input_names=['x'],output_names=['y'],
     dynamic_axes={'x':{0:'N'},'y':{0:'N'}},opset_version=17)
o=rt.SessionOptions();o.intra_op_num_threads=1;o.inter_op_num_threads=1
def sess(p):return rt.InferenceSession(str(p),sess_options=o,providers=['CPUExecutionProvider'])
s=sess(dest/'easy.onnx')
err=float(np.max(np.abs(s.run(None,{'x':imgs.numpy()})[0]-r.recognizer(imgs,None).detach().numpy())))
assert err<1e-3,err
print('export max abs logit error',err)
easy=list(r.converter.character)
ignore=[i for i,c in enumerate(easy) if i>0 and c not in r.lang_char]
print('classes',len(easy),'ignored',len(ignore))
rapid=Path(find_spec('rapidocr').origin).parent/'models'
pp=rapid/'ch_PP-OCRv4_rec_infer.onnx'
cn=Path(find_spec('cnocr').origin).parent
cnw=next((Path.home()/'.cnocr/2.3/densenet_lite_136-gru').glob('*.onnx'))
for name,p in [('pp',pp),('cn',cnw)]:shutil.copyfile(p,dest/(name+'.onnx'))
vpp=['']+sess(pp).get_modelmeta().custom_metadata_map['character'].splitlines()
if len(vpp)==6624:vpp.append(' ')
vcn=(cn/'label_cn.txt').read_text(encoding='utf-8').splitlines()+['']
assert len(vpp)==6625 and len(vcn)==6683
meta={'easy':dict(vocab=easy,blank=0,ignore=ignore),'pp':dict(vocab=vpp,blank=0,ignore=[]),'cn':dict(vocab=vcn,blank=len(vcn)-1,ignore=[])}
(dest/'readers.json').write_text(json.dumps(meta,ensure_ascii=False),encoding='utf-8')
sources={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path.home()/'.EasyOCR/model/zh_sim_g2.pth',dest/'easy.onnx',pp,cnw,dest/'readers.json']}
print(sources)
(dest/'ocr_provenance.json').write_text(json.dumps(sources,indent=2)+'\n',encoding='utf-8')
