"""Run a frozen folder locally. No registration or network. Replays only incomplete blocks."""
from pathlib import Path
import subprocess,sys,os,tempfile,json,hashlib,argparse
from concurrent.futures import ThreadPoolExecutor
def run_one(event):
    root,i,case=event
    output=root/'local'/f'{i:06d}'
    if (output/'result.json').exists():
        if json.loads((output/'input.json').read_text(encoding='utf-8'))!=case:raise ValueError('Cached input differs')
        return i
    (root/'local').mkdir(exist_ok=True)
    tmp=Path(tempfile.mkdtemp(dir=root,prefix=f'attempt-{i}-'))
    inp=tmp/'input.json';inp.write_text(json.dumps(case,ensure_ascii=False),encoding='utf-8')
    env={**os.environ,'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
    subprocess.run([sys.executable,'-B','worker.py',str(inp),str(tmp)],cwd=root,env=env,check=True)
    assert json.loads((tmp/'result.json').read_text(encoding='utf-8'))
    tmp.rename(output)
    return i
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('folder',type=Path);cli.add_argument('--workers',type=int,default=1)
    cli.add_argument('--limit',type=int)
    opt=cli.parse_args()
    root=opt.folder.resolve()
    check=root/'checksums.json'
    if check.exists():
        for path,h in json.loads(check.read_text()).items():
            if hashlib.sha256((root/path).read_bytes()).hexdigest()!=h:raise ValueError('Frozen input changed '+path)
    tasks=json.loads((root/'manifest.json').read_text(encoding='utf-8'))['items'][:opt.limit]
    with ThreadPoolExecutor(opt.workers) as executor:
        for i in executor.map(run_one,[(root,i,t) for i,t in enumerate(tasks)]):
            print(i,'complete',flush=True)
