"""Check the archived June 24 demo and the original June 14 source extracts.
Only --online contacts GitHub. No authentication, writes, or third-party requests.
"""
from pathlib import Path
import argparse,base64,hashlib,json,re,urllib.request
BASE=Path(__file__).resolve().parent
VERSION='ffe20b4bff33ba46e0b424b20330cd9625422df5'
URL='https://api.github.com/gists/baccf7b9b05e2f348c54609a814935cf/'+VERSION
def sha(data):return hashlib.sha256(data).hexdigest()
def verify(data=None):
    spec=json.loads((BASE/'record.json').read_text(encoding='utf-8'))
    for f in spec['extracts']:
        b=(BASE/'june14'/f['name']).read_bytes()
        assert sha(b)==f['sha256']
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==f['git_blob']
    print('June 14 extracts match their recorded source digests.')
    if data is None:return
    assert data['created_at']=='2026-06-24T10:18:54Z'
    assert data['owner']['login']=='fermionoid'
    assert any(r['version']==VERSION and r['committed_at']=='2026-06-24T10:18:54Z' for r in data['history'])
    raw=data['files']['index.html']
    assert not raw['truncated']
    b=raw['content'].encode('utf-8')
    gif=base64.b64decode(re.search(rb'data:image/gif;base64,([A-Za-z0-9/+=]+)',b)[1],validate=True)
    assert sha(b)==spec['demo_html_sha256']
    assert len(gif)==524011 and sha(gif)==spec['animation_sha256']
    print('Verified the dated GitHub revision, original HTML, and 524011-byte animation.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--online',action='store_true')
    a=p.parse_args()
    if not __debug__:raise SystemExit('Please run without -O so integrity checks remain active.')
    if a.online:
        with urllib.request.urlopen(urllib.request.Request(URL,headers={'User-Agent':'Hanzi-provenance-check'}),timeout=25) as f:data=json.load(f)
    else:data=None
    verify(data)
