"""Produce the self-contained studio. The page has no analytics and works without a server."""
from pathlib import Path
import json,sys,os,gzip,hashlib,base64
from multi import OUT,csvrows
from stroke import medians,Pair
ROOT=OUT.parent
STUDIO=ROOT/'studio'
def read_csv(path):
    return {(int(r['id']),r['method']):r for r in csvrows(path)}
def hits(rr):
    return [r['a'][:8],r['b'][:8]] if (r:=rr) else []
def read_medians(file):
    if file.suffix=='.json':
        return json.loads(file.read_text(encoding='utf-8'))['medians']
    assert hashlib.sha256(file.read_bytes()).hexdigest()=='a28c478b5178e98f67f510b2d52fde08a69dc664654ef43498253b9b764d46ee'
    return medians(file)
def app_data(db):
    rows=json.loads(gzip.decompress((OUT/'joint.json.gz').read_bytes()))
    pp=read_csv(OUT/'test_pp.csv')
    cnn=read_csv(OUT/'test_cnn.csv')
    ps=read_csv(OUT/'sensitivity_pp.csv')
    cs=read_csv(OUT/'seeds_cnn.csv');cm=read_csv(OUT/'ablation_cnn.csv')
    def pairmeta(row):
        g=Pair(db,row['x'],row['y'],row['T'])
        row['map']=[[i,j,int(rev)] for i,j,rev,_ in g.pairs]
        row['z']=[round(q,10) for q in row['z']]
        return row
    cues=[]
    for r in rows:
        pairmeta(r)
        i=r['id']
        r['read']={'both':[hits(pp[i,'joint']),hits(cnn[i,'joint'])],
                   'nores':[hits(pp[i,'nores']),hits(cnn[i,'nores'])]}
        r['passes']=[int(q[i,'joint']['dual']) for q in (pp,cnn)]
        r['stable']=sum(bool(int(u[i,j]['dual']) and int(v[i,j]['dual'])) for u,v,j in
                      ((pp,cnn,'joint'),(ps,cs,'rep1'),(ps,cs,'rep2')))
        if (i,'hideX') in ps:
            for k in ['hideX','hideY']:r['read'][k]=[hits(ps[i,k]),hits(cm[i,k])]
            if sum(r['passes'])==2 and all(v[0]!=r['x'] and v[1]==r['y'] for v in r['read']['hideX']) and all(v[0]==r['x'] and v[1]!=r['y'] for v in r['read']['hideY']):cues.append(i)
    assert len(cues)==9 and sum(r['stable']==3 for r in rows)==55 and sum(all(r['passes']) for r in rows)==127
    picked=[517,5,275,262,435,9,20,26,353,90,410,171,192,109,228,78]
    p=[rows[k] for k in picked]
    arts=OUT/'examples.json'
    if arts.is_file():
        novel=[pairmeta(z) for z in json.loads(arts.read_text(encoding='utf-8'))]
        mix={q['x']+q['y']:q for q in p+novel}
        order=['水火','悲罪','食贪','上下','干士','淡炎','由甲','事拿','男畏','人入','斗才','悄削','姐阻','自白','外代','申甲','飞汇','智晶','总忘','京哀','距矩','您愁','见贝','件扑','番墨','平玉','女丈']
        for i in [297,272,177,356,572]:mix[rows[i]['x']+rows[i]['y']]=rows[i]
        p=[mix[q] for q in order if q in mix]
        p+= [r for r in novel if r not in p]
    return dict(bank=rows,cues=[rows[k] for k in [262,435,167,74,298,501,544,386,533] if k in cues],picked=p,
           fontdata=dict(notice='Extracted stroke medians from Make Me a Hanzi graphics.txt on 2026-12-14. Arphic Public License. Original fonts © 1999 Arphic Technology Co., Ltd. No warranty.',medians=db),
           license=(ROOT/'licenses/ARPHICPL.TXT').read_text(encoding='utf-8'))
def main(src,dest,english=False):
    db=read_medians(src)
    assert len(db)==9574
    d=app_data(db);d['locale']='en' if english else 'zh'
    template=(STUDIO/'index.tpl').read_text(encoding='utf-8')
    for key,file in [('STYLE','style.css'),('GEOMETRY','geometry.js'),('APP','app.js')]:
        template=template.replace('@@'+key+'@@',(STUDIO/file).read_text(encoding='utf-8'))
    template=template.replace('@@DATA@@',json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003C'))
    if english:template=template.replace('lang="zh-CN"','lang="en"',1)
    assert '@@' not in template and '/Users/' not in template
    dest.parent.mkdir(exist_ok=True,parents=True)
    dest.write_text(template,encoding='utf-8')
    print(dest.name,len(template),len(d['bank']),len(d['cues']),len(d['picked']),list(i['x']+i['y'] for i in d['picked']))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),'--en' in sys.argv[3:])
