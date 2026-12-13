from pathlib import Path
import json,hashlib,shutil,sys
from freeze import load,freeze,ROOT

def stage(dest,bank,models,smoke):
    tasks=load(ROOT/'results/challenge.csv')
    if smoke:tasks=[tasks[i] for i in [0,4,2]]
    else:tasks+=load(ROOT/'results/validation.csv')
    freeze(dest,bank,models,tasks,block=5)
    shutil.copyfile(ROOT/'medium_worker.py',dest/'worker.py')
    shutil.copyfile(models/'readers.json',dest/'models/readers.json')
    shutil.copyfile(models/'pp.onnx',dest/'models/pp.onnx')
    digest={p.relative_to(dest).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dest.rglob('*')) if p.is_file() and p.name!='checksums.json'}
    (dest/'checksums.json').write_text(json.dumps(digest,indent=2),encoding='utf-8')
    print('final',digest['manifest.json'],digest['worker.py'])
if __name__=='__main__':stage(*map(Path,sys.argv[1:4]),sys.argv[4]=='smoke')
