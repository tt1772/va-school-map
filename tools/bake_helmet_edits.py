#!/usr/bin/env python3
"""Copy the helmet edits saved on claude.ai (database collection helmetEdits) into index.html.

The claude.ai copy applies saved edits on top of the page at view time. This GitHub copy
cannot read that database, so the edits are written into the page's HELMET_MANIFEST and
HELMET_UNDATED instead.

Usage: python3 tools/bake_helmet_edits.py docs.json
  docs.json = {"<school id>": {"updatedAt": "<iso time>", "edits": [ {key, year?, flag?, until?, removed?, note?}, ... ]}, ...}
Only schools whose updatedAt is newer than the one recorded in assets/baked-edits.json are applied.
Edit keys are '<suffix>@<first year>' (or '<suffix>@?' for undated helmets). A key that no longer
matches (because it was already baked) is skipped. 'note' edits cannot be stored in the manifest and stay on claude.ai only.
"""
import json,sys,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P=os.path.join(ROOT,'index.html'); STATE=os.path.join(ROOT,'assets','baked-edits.json')
docs=json.load(open(sys.argv[1]))
state=json.load(open(STATE)) if os.path.exists(STATE) else {}
s=open(P).read()
PRE='const HELMET_MANIFEST=Object.fromEntries(Object.entries('
a=s.index(PRE)+len(PRE); b=s.index('}).map(',a)+1
m=json.loads(s[a:b])
ui=s.index('const HELMET_UNDATED='); uj=s.index('\n',ui)
u=json.loads(s[ui+len('const HELMET_UNDATED='):uj].rstrip(';'))
parse=lambda t:[[int(p[0]),p[1],p[2],int(p[3]) if p[3] else 0] for p in (x.split(',') for x in t.split(';'))] if t else []
tostr=lambda L:';'.join(f"{y},{sf},{fl},{un or ''}" for y,sf,fl,un in L)
changed=[]
for sid,doc in sorted(docs.items()):
    if state.get(sid,'')>=doc.get('updatedAt',''): continue
    L=parse(m.get(sid,'')); und=list(u.get(sid,[])); before=(tostr(L),list(und))
    for e in doc.get('edits',[]):
        key=e['key']
        if key.endswith('@?'):
            sfx=key[:-2]
            if sfx not in und: continue
            if e.get('removed'): und.remove(sfx)
            elif e.get('year'):
                und.remove(sfx); L.append([int(e['year']),sfx,e.get('flag',''),int(e.get('until') or 0)])
            continue
        sfx,yr=key.rsplit('@',1)
        hit=[x for x in L if x[1]==sfx and x[0]==int(yr)]
        if not hit: continue
        x=hit[0]
        if e.get('removed'): L.remove(x); continue
        if 'year' in e: x[0]=int(e['year'])
        if 'flag' in e: x[2]=e['flag']
        if 'until' in e: x[3]=int(e['until'] or 0)
        if x[3] and x[3]<x[0]: x[3]=0
    L.sort(key=lambda x:x[0])
    if (tostr(L),und)!=before:
        changed.append(sid)
        if L: m[sid]=tostr(L)
        else: m.pop(sid,None)
        if und: u[sid]=und
        else: u.pop(sid,None)
    state[sid]=doc.get('updatedAt','')
s=s[:a]+json.dumps(m,separators=(',',':'),ensure_ascii=False)+s[b:]
ui=s.index('const HELMET_UNDATED='); uj=s.index('\n',ui)
s=s[:ui]+'const HELMET_UNDATED='+json.dumps(u,separators=(',',':'),ensure_ascii=False)+';'+s[uj:]
open(P,'w').write(s); json.dump(state,open(STATE,'w'),indent=1,sort_keys=True)
print('changed:',changed or 'nothing')
