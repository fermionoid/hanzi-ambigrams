"""Freeze the preregistered generation experiment as a replayable batch.
No test reader is copied. This directory also runs locally via run_local.py.
"""
import hashlib,csv,json,os,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def freeze(target,bank,models,tasks,workers=16,block=5):
    target.mkdir(exist_ok=False,parents=True)
    (target/'models').mkdir();(target/'bank').mkdir()
    for file in ['easy.onnx','cn.onnx']:
        shutil.copyfile(models/file,target/'models'/file)
    meta=json.loads((models/'readers.json').read_text(encoding='utf-8'))
    (target/'models'/'readers.json').write_text(json.dumps({k:meta[k] for k in ('easy','cn')},ensure_ascii=False),encoding='utf-8')
    for name in ('sans','serif','kai','bold','light','neo'):
        p=bank/(name+'.npz')
        shutil.copy2(p,target/'bank'/p.name)
    shutil.copy2(bank/'strokes.json',target/'strokes.json')
    for p in ['reader.py','search.py','stroke.py','experiment.py']:
        shutil.copyfile(ROOT/p,target/('worker.py' if p=='experiment.py' else p))
    items=[dict(tasks=tasks[j:j+block]) for j in range(0,len(tasks),block)]
    (target/'manifest.json').write_text(json.dumps(dict(workers=min(len(items),workers),items=items),ensure_ascii=False,indent=1),encoding='utf-8')
    digest={p.relative_to(target).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(target.rglob('*')) if p.is_file()}
    (target/'checksums.json').write_text(json.dumps(digest,indent=2),encoding='utf-8')
    print(len(tasks),'cases',len(items),'blocks',digest['manifest.json'])
def load(path):
    cases=[]
    for r in csv.DictReader(path.open(encoding='utf-8')):
        q={k:r[k] for k in ('x','y','T','arm')}
        q.update({k:int(r[k]) for k in ('id','i','j','rep')})
        cases.append(q)
    return cases
if __name__=='__main__':
    dest,bank,models,manifest=map(Path,sys.argv[1:5])
    tasks=load(manifest)
    freeze(dest,bank,models,tasks,block=int(sys.argv[5]) if len(sys.argv)>5 else 5)
