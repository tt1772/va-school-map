"""Moves the helmet changes for ONE school between copies of the site and leaves every other school alone.
Needs only Python. Run it from the site's main folder.

  Put an update file into your site:   python tools/school_update.py apply giles-update.json
  Same, when you have changed other
  seasons of that school yourself:     python tools/school_update.py merge giles-update.json
  See which schools and seasons differ
  from another copy of the site:       python tools/school_update.py check OTHER_SITE_FOLDER
  Make an update file from two copies: python tools/school_update.py make BEFORE_FOLDER AFTER_FOLDER SCHOOL_ID "Designer name" out.json

"apply" stops without changing anything if you have changed the same school yourself since the update was made.
"merge" then puts in only the seasons the update is about and keeps your other seasons. It still stops if the
update and your own work touch the same season, picture, Designer setting or logo.
It never reads or writes another school's helmets, Designer settings or logos.
"""
import sys,json,os,glob,base64
P='assets/helmet-parts/'
K='HELMET_MANIFEST=Object.fromEntries(Object.entries(';U='const HELMET_UNDATED='
def rd(f):
    with open(f,encoding='utf-8',newline='') as h:return h.read()
def wr(f,t):
    with open(f+'.tmp','w',encoding='utf-8',newline='') as h:h.write(t)
    os.replace(f+'.tmp',f)
def dump(d):return json.dumps(d,separators=(',',':'),ensure_ascii=False)
def block(t,mark):
    if t.count(mark)!=1:sys.exit('Stopped: index.html does not look the way this script expects. Nothing was changed.')
    i=t.index(mark)+len(mark);d,e=json.JSONDecoder().raw_decode(t[i:]);return d,i,i+e
class Site:
    def __init__(s,root):
        s.r=root;s.t=rd(os.path.join(root,'index.html'));s.man=block(s.t,K)[0];s.und=block(s.t,U)[0];s.pics={};s.where={}
        for f in sorted(glob.glob(os.path.join(root,P,'*.json'))):
            d=json.loads(rd(f))
            if isinstance(d,dict):
                for k,v in d.items():s.pics[k]=v;s.where[k]=os.path.basename(f)
        s.bases=json.loads(rd(os.path.join(root,'designer/bases.json')));s.logos=json.loads(rd(os.path.join(root,'designer/logos/index.json')))
    def of(s,sid,name):
        return dict(seasons=s.man.get(sid),undated=s.und.get(sid),pictures={k:v for k,v in s.pics.items() if k.startswith(sid+'_')},templates={b['id']:b for b in s.bases if b['school']==name})
def used(o):
    if isinstance(o,dict):
        for v in o.values():yield from used(v)
    elif isinstance(o,list):
        for v in o:yield from used(v)
    elif isinstance(o,str):yield o
def make(a,b,sid,name,out):
    A=Site(a);B=Site(b);x=A.of(sid,name);y=B.of(sid,name)
    if y['seasons'] is None and y['undated'] is None:sys.exit('No such school id: '+sid)
    old={l['id'] for l in A.logos};want=set(used(y['templates']));L=[]
    for l in B.logos:
        if l['id'] in old or l['id'] not in want:continue
        with open(os.path.join(b,'designer',l['file']),'rb') as h:L.append(dict(entry=l,data=base64.b64encode(h.read()).decode()))
    ch=lambda q:{k:dict(before=x[q].get(k),after=y[q].get(k)) for k in {**x[q],**y[q]} if x[q].get(k)!=y[q].get(k)}
    order=[t['id'] for t in B.bases]
    d=dict(kind='school-update',school=sid,name=name,seasons=dict(before=x['seasons'],after=y['seasons']),undated=dict(before=x['undated'],after=y['undated']),pictures=ch('pictures'),templates=ch('templates'),order=[i for i in order if i in y['templates']],logos=L)
    wr(out,dump(d));print(f"{out}: {len(d['pictures'])} pictures, {len(d['templates'])} Designer settings, {len(L)} logos, seasons {'changed' if x['seasons']!=y['seasons'] else 'same'}. Only {name}.")
def years(e):
    p=e.split(',');a=int(p[0]);return range(a,(int(p[3]) if len(p)>3 and p[3] else a)+1)
def mix(q,b,a,c):
    """Three-way merge of one school's list: b = before the update, a = after it, c = what is here now."""
    sp=(lambda v:(v or '').split(';') if v else []) if q=='seasons' else (lambda v:list(v or []))
    b,a,c=sp(b),sp(a),sp(c);gone=[x for x in b if x not in a];add=[x for x in a if x not in b]
    if not any(x in c for x in gone) and all(x in c for x in add):return c,True
    if not all(x in c for x in gone):return c,False
    out=[x for x in c if x not in gone]+[x for x in add if x not in c]
    if q=='seasons':
        keep={y for x in out if x not in add for y in years(x)}
        if any(y in keep for x in add for y in years(x)):return c,False
        out.sort(key=lambda x:int(x.split(',')[0]))
    return out,True
def apply(f,merge=False):
    d=json.loads(rd(f));sid,name=d['school'],d['name'];S=Site('.');now=S.of(sid,name);bad=[]
    if not all(k.startswith(sid+'_') for k in d['pictures']):sys.exit('Stopped: this file holds pictures for another school. Nothing was changed.')
    if any((v['after'] or v['before'])['school']!=name for v in d['templates'].values()):sys.exit('Stopped: this file holds settings for another school. Nothing was changed.')
    for q in('seasons','undated'):
        if now[q] in(d[q]['before'],d[q]['after']):continue
        v,ok=mix(q,d[q]['before'],d[q]['after'],now[q]) if merge else (None,False)
        if not ok:bad.append(q);continue
        d[q]['after']=(';'.join(v) if q=='seasons' else v) or None
    for q in('pictures','templates'):
        for k,v in d[q].items():
            if now[q].get(k) not in(v['before'],v['after']):bad.append(k)
    have={l['id']:l for l in S.logos}
    for l in d['logos']:
        i=l['entry']['id'];p=os.path.join('designer/logos',os.path.basename(l['entry']['file']))
        if i in have and have[i]!=l['entry']:bad.append('logo '+i)
        elif os.path.exists(p) and open(p,'rb').read()!=base64.b64decode(l['data']):bad.append('logo file '+p)
    if bad:sys.exit(f'Stopped. You have changed {name} yourself since this update was made, so nothing was changed. Different: '+', '.join(bad)+('' if merge or set(bad)-{'seasons','undated'} else '\nTo add only the seasons in this update and keep yours, run: python tools/school_update.py merge '+f))
    files={}
    def part(n):
        if n not in files:files[n]=json.loads(rd(P+n))
        return files[n]
    home=next((S.where[k] for k in S.pics if k.startswith(sid+'_') and '_3d' in k),None) or 'designer-10.json'
    for k,v in d['pictures'].items():
        if now['pictures'].get(k)==v['after']:continue
        n=S.where.get(k,home)
        if v['after'] is None:part(n).pop(k,None)
        else:part(n)[k]=v['after']
    t=S.t
    for mark,q in((K,'seasons'),(U,'undated')):
        m,i,e=block(t,mark);v=d[q]['after']
        if m.get(sid)==v:continue
        if v is None:m.pop(sid,None)
        else:m[sid]=v
        t=t[:i]+dump(m)+t[e:]
    B=list(S.bases);pos={b['id']:n for n,b in enumerate(B)}
    for i,v in d['templates'].items():
        if v['after'] is None:B=[b for b in B if b['id']!=i]
        elif i in pos:B=[v['after'] if b['id']==i else b for b in B]
    for n,i in enumerate(d['order']):
        v=d['templates'].get(i)
        if not v or any(b['id']==i for b in B):continue
        prev=[j for j,b in enumerate(B) if b['id'] in d['order'][:n]] or [j for j,b in enumerate(B) if b['school']==name];B.insert(max(prev)+1 if prev else len(B),v['after'])
    for l in d['logos']:
        with open(os.path.join('designer/logos',os.path.basename(l['entry']['file'])),'wb') as h:h.write(base64.b64decode(l['data']))
        if l['entry']['id'] not in have:S.logos.append(l['entry'])
    for n,x in files.items():wr(P+n,dump(x))
    if t!=S.t:wr('index.html',t)
    if B!=S.bases:wr('designer/bases.json',dump(B))
    if any(l['entry']['id'] not in have for l in d['logos']):wr('designer/logos/index.json',dump(S.logos))
    print(f'Done. Only {name} was updated.')
def shown(S,i):
    o={}
    for x in (S.man.get(i) or '').split(';'):
        if x:
            k=i+'_'+x.split(',')[1]
            for y in years(x):o[y]=(x.split(',')[2],*[S.pics.get(k+t) for t in('','s','L','R')])
    return o
def diff(a,b):
    A=Site(a);B=Site(b);out=set()
    for x,y in((A.man,B.man),(A.und,B.und)):out|={k for k in {**x,**y} if x.get(k)!=y.get(k)}
    ids=sorted({*A.man,*B.man,*A.und,*B.und},key=len,reverse=True)
    for k in {**A.pics,**B.pics}:
        if A.pics.get(k)!=B.pics.get(k):out.add(next((i for i in ids if k.startswith(i+'_')),k))
    def label(i):
        if i not in ids:return i
        p,q=shown(A,i),shown(B,i);c=sorted(y for y in {**p,**q} if p.get(y)!=q.get(y));return i+': '+(', '.join(map(str,c)) if c else 'no season looks different')
    out={label(i) for i in out};x={b['id']:b for b in A.bases};y={b['id']:b for b in B.bases}
    out|={'Designer settings: '+k for k in {**x,**y} if x.get(k)!=y.get(k)}
    x={l['id']:l for l in A.logos};y={l['id']:l for l in B.logos};out|={'Logo: '+k for k in {**x,**y} if x.get(k)!=y.get(k)}
    return sorted(out)
if __name__=='__main__':
    a=sys.argv[1:]
    if len(a)==2 and a[0] in('apply','merge'):apply(a[1],a[0]=='merge')
    elif len(a)==2 and a[0]=='check':print('\n'.join(diff('.',a[1])) or 'No helmet differences.')
    elif len(a)==6 and a[0]=='make':make(*a[1:])
    else:sys.exit(__doc__)
