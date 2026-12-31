#!/usr/bin/env python3
"""Copy the helmet edits saved on the hosted map (database collection helmetEdits) into index.html.

The hosted copy applies saved edits on top of the page at view time. This GitHub copy
cannot read that database, so the edits are written into the page's HELMET_MANIFEST and
HELMET_UNDATED instead.

Usage: python3 tools/bake_helmet_edits.py <dir>
  <dir> holds one <school id>.json per database document, each {"edits": [...]}, which is
  what ArtifactData action=list, collection=helmetEdits, out_dir=X saves in X/helmetEdits.
  An edit is {key, year?, flag?, until?, removed?, note?}. key is '<picture suffix>@<first year>',
  or '<suffix>@?' for an undated helmet.

How an edit finds its helmet:
  1. by its key, or by where an earlier version of the same edit put the helmet;
  2. if the picture was replaced since the edit was saved (2023_3d -> 2023_v2), by the only
     helmet that season whose suffix starts the same way;
  3. otherwise it is NOT applied and NOT marked done, and is printed under NEEDS TRAVIS.
A removal is never redirected to a replacement picture; that is asked about.

assets/baked-edits.json records, per edit, what is done and what has already been asked about,
so an unchanged edit is never re-applied and the same question is printed as new only once.
'note' edits cannot be stored in the manifest and stay on the hosted map only.
"""
import json, os, sys, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'index.html')
STATE = os.path.join(ROOT, 'assets', 'baked-edits.json')
PRE = 'const HELMET_MANIFEST=Object.fromEntries(Object.entries('
UPRE = 'const HELMET_UNDATED='

files = sorted(glob.glob(os.path.join(sys.argv[1], '*.json')))
if not files:
    sys.exit('error: no edit documents in ' + sys.argv[1])
docs = {os.path.basename(f)[:-5]: json.load(open(f)) for f in files}
state = json.load(open(STATE))
s = open(P).read()
a = s.index(PRE) + len(PRE); b = s.index('}).map(', a) + 1
m = json.loads(s[a:b])
ui = s.index(UPRE); uj = s.index('\n', ui)
u = json.loads(s[ui + len(UPRE):uj].rstrip(';'))

def parse(t):
    return [[int(p[0]), p[1], p[2], int(p[3]) if p[3] else 0] for p in (x.split(',') for x in t.split(';'))] if t else []
def tostr(L):
    return ';'.join(f"{y},{sf},{fl},{un or ''}" for y, sf, fl, un in L)
def base(sfx):
    return sfx.split('_')[0]
def describe(e):
    sfx, yr = e['key'].rsplit('@', 1)
    what = 'the undated helmet' if yr == '?' else f'the {yr} helmet'
    if e.get('removed'): return f'remove {what} (picture {sfx})'
    parts = []
    if e.get('year'): parts.append(f"start in {e['year']}")
    if e.get('until'): parts.append(f"run through {e['until']}")
    if 'flag' in e: parts.append(f"flag '{e['flag']}'")
    return f"make {what} (picture {sfx}) " + (', '.join(parts) or 'change')

changed, applied, new_asks, old_asks = [], [], [], []
for sid, doc in docs.items():
    st = state.setdefault(sid, {'done': {}, 'asked': {}})
    L = parse(m.get(sid, '')); und = list(u.get(sid, [])); before = (tostr(L), list(und))
    orig = list(L)   # targets are all resolved against the list as it was before this run
    for e in doc.get('edits', []):
        key = e['key']; prev = st['done'].get(key)
        if e == prev: continue
        why = None; done = False
        if set(e) <= {'key', 'note'}:
            done = True
        elif key.endswith('@?'):
            sfx = key[:-2]
            if sfx in und:
                if e.get('removed'): und.remove(sfx); done = True
                elif e.get('year'):
                    und.remove(sfx); L.append([int(e['year']), sfx, e.get('flag', ''), int(e.get('until') or 0)]); done = True
                else: why = 'it has no season to file it under'
            elif e.get('removed'): done = True
            elif any(x[1] == sfx and x[0] == int(e.get('year') or 0) for x in L): done = True
            else: why = 'that undated picture is no longer on the GitHub map'
        else:
            sfx, yr = key.rsplit('@', 1)
            years = [int(yr)] + [int(d['year']) for d in (prev, e) if d and d.get('year')]
            x = None
            for y in years:
                hit = [h for h in orig if h[1] == sfx and h[0] == y]
                if hit: x = hit[0]; break
            near = [h for h in orig if h[0] in years and base(h[1]) == base(sfx)]
            if x is None and e.get('removed'):
                if near: why = 'its picture was replaced since you saved this (now ' + ', '.join(h[1] for h in near) + '), so remove the new one?'
                else: done = True
            elif x is None:
                if len(near) == 1: x = near[0]
                elif near: why = 'the picture was replaced and more than one helmet matches: ' + ', '.join(h[1] for h in near)
                else: why = 'no helmet with that picture or season is on the GitHub map now (it may have been combined or replaced)'
            if x is not None:
                i = next((k for k, h in enumerate(L) if h is x), None)
                if i is None: why = 'another edit for this school already changed that helmet'
                elif e.get('removed'): L.pop(i); done = True
                else:
                    n = list(x)
                    if 'year' in e: n[0] = int(e['year'])
                    if 'flag' in e: n[2] = e['flag']
                    if 'until' in e: n[3] = int(e['until'] or 0)
                    if n[3] and n[3] < n[0]: n[3] = 0
                    L[i] = n; done = True
        if done:
            st['done'][key] = e; st['asked'].pop(key, None)
            if not set(e) <= {'key', 'note'}: applied.append(f'{sid}: {describe(e)}')
        else:
            line = f'{sid}: you asked to {describe(e)}, but {why}'
            (old_asks if st['asked'].get(key) == e else new_asks).append(line)
            st['asked'][key] = e
    L.sort(key=lambda x: x[0])
    if (tostr(L), und) != before:
        changed.append(sid)
        if L: m[sid] = tostr(L)
        else: m.pop(sid, None)
        if und: u[sid] = und
        else: u.pop(sid, None)

if changed:
    s = s[:a] + json.dumps(m, separators=(',', ':'), ensure_ascii=False) + s[b:]
    ui = s.index(UPRE); uj = s.index('\n', ui)
    s = s[:ui] + UPRE + json.dumps(u, separators=(',', ':'), ensure_ascii=False) + ';' + s[uj:]
    open(P, 'w').write(s)
out = json.dumps(state, indent=1, sort_keys=True)
if out != open(STATE).read():
    open(STATE, 'w').write(out)
for t in applied: print('done:', t)
for t in new_asks: print('NEEDS TRAVIS (new):', t)
for t in old_asks: print('still waiting (already asked):', t)
print('changed:', changed or 'nothing')
