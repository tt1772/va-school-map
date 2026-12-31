#!/usr/bin/env python3
"""Copy helmets that were added or replaced on the published hosted map into this GitHub copy.

Usage: python3 tools/pull_hosted_helmets.py <dir>
  <dir> holds the hosted artifact's published files: index.html plus assets/helmet-parts/*.json
  (index.json and every part file that it lists).

This is a three-way merge against assets/hosted-helmets-base.json, which records what the hosted map had
the last time this ran. Only what changed on the hosted map since then is copied, so edits already baked
into the GitHub copy are not undone. Anything that changed differently on both sides is left alone
and printed under NEEDS TRAVIS. Only helmet listings and helmet pictures are copied, no other page code.
Run it before bake_helmet_edits.py, so that saved edits can apply to newly copied helmets.
"""
import json, os, sys, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1]
P = os.path.join(ROOT, 'index.html')
BASE = os.path.join(ROOT, 'assets', 'hosted-helmets-base.json')
PARTS = 'assets/helmet-parts'
PRE = 'const HELMET_MANIFEST=Object.fromEntries(Object.entries('
UPRE = 'const HELMET_UNDATED='

def page(s):
    a = s.index(PRE) + len(PRE); b = s.index('}).map(', a) + 1
    ui = s.index(UPRE); uj = s.index('\n', ui)
    return json.loads(s[a:b]), json.loads(s[ui + len(UPRE):uj].rstrip(';'))
def h(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()[:16]
def read_parts(root):
    names = json.load(open(os.path.join(root, PARTS, 'index.json')))
    for n in names:
        if os.path.basename(n) != n or not n.endswith('.json'): sys.exit('error: unexpected part name ' + repr(n))
    return names, {n: json.load(open(os.path.join(root, PARTS, n))) for n in names}

s = open(P).read()
gm, gu = page(s)
cm, cu = page(open(os.path.join(SRC, 'index.html')).read())
if len(cm) < 100: sys.exit('error: the hosted page has suspiciously few helmet listings; not copying anything')
cnames, cparts = read_parts(SRC)
chash = {n: {k: h(v) for k, v in d.items()} for n, d in cparts.items()}

if not os.path.exists(BASE):
    if '--init' not in sys.argv: sys.exit('error: no baseline; run once with --init when both copies have the same helmets')
    json.dump({'manifest': cm, 'undated': cu, 'parts': chash, 'asked': []}, open(BASE, 'w'), separators=(',', ':'), sort_keys=True)
    print('baseline recorded'); sys.exit()
B = json.load(open(BASE))
asks, done = [], []

def merge_list(kind, sid, b, c, g):
    """Return (new GitHub list, ok)."""
    b, c, g = set(b), set(c), list(g)
    gone, add = b - c, c - b - set(g)
    if not (c - b) and not gone: return g, True
    if gone and not add and not (gone & set(g)): return g, True
    if gone <= set(g):
        out = [x for x in g if x not in gone]
        if kind == 'listing':
            slot = lambda x: tuple(x.split(',')[:2])
            clash = {slot(x) for x in add} & {slot(x) for x in out}
            if clash:
                asks.append(f'{sid}: the hosted map has {sorted(add)} but the GitHub map lists that helmet with different years or flags'); return g, False
        out += sorted(add)
        if kind == 'listing': out.sort(key=lambda x: int(x.split(',')[0]))
        done.append(f'{sid}: {kind}' + (f' added {sorted(add)}' if add else '') + (f' removed {sorted(gone)}' if gone else ''))
        return out, True
    asks.append(f'{sid}: {kind} changed on the hosted map (was {sorted(gone)}, now {sorted(add)}) but it was also changed on the GitHub map'); return g, False

split = lambda t: t.split(';') if t else []
newB = {'manifest': dict(B['manifest']), 'undated': dict(B['undated']), 'parts': {}, 'asked': []}
pm, pu = dict(gm), dict(gu)
for sid in sorted(set(B['manifest']) | set(cm)):
    bv, cv = B['manifest'].get(sid, ''), cm.get(sid, '')
    if bv == cv: continue
    out, ok = merge_list('listing', sid, split(bv), split(cv), split(gm.get(sid, '')))
    if ok:
        if out: pm[sid] = ';'.join(out)
        else: pm.pop(sid, None)
        if cv: newB['manifest'][sid] = cv
        else: newB['manifest'].pop(sid, None)
for sid in sorted(set(B['undated']) | set(cu)):
    bv, cv = B['undated'].get(sid, []), cu.get(sid, [])
    if bv == cv: continue
    out, ok = merge_list('undated', sid, bv, cv, gu.get(sid, []))
    if ok:
        if out: pu[sid] = out
        else: pu.pop(sid, None)
        if cv: newB['undated'][sid] = cv
        else: newB['undated'].pop(sid, None)

gnames, gparts = read_parts(ROOT)
where = {k: n for n, d in gparts.items() for k in d}
dirty = set()
for n in cnames:
    bn = B['parts'].get(n, {}); nb = newB['parts'][n] = dict(chash[n])
    for k, ch in chash[n].items():
        if bn.get(k) == ch: continue
        home = where.get(k)
        lh = h(gparts[home][k]) if home else None
        if lh == ch: continue
        if lh is None or lh == bn.get(k):
            t = home or n
            gparts.setdefault(t, {})[k] = cparts[n][k]; where[k] = t; dirty.add(t)
            done.append(f'picture {"replaced" if home else "added"}: {k}')
        else:
            asks.append(f'picture {k} was changed both on the hosted map and on the GitHub map')
            if k in bn: nb[k] = bn[k]
            else: nb.pop(k)

new_asks = [t for t in asks if t not in B.get('asked', [])]
newB['asked'] = sorted(asks)

for n in sorted(dirty):
    dst = os.path.join(ROOT, PARTS, n)
    if n in cparts and gparts[n] == cparts[n]:
        open(dst, 'wb').write(open(os.path.join(SRC, PARTS, n), 'rb').read())
    else:
        json.dump(gparts[n], open(dst, 'w'), separators=(',', ':'), ensure_ascii=False)
extra = [n for n in dirty if n not in gnames]
if extra:
    json.dump(gnames + sorted(extra), open(os.path.join(ROOT, PARTS, 'index.json'), 'w'))
if pm != gm or pu != gu:
    a = s.index(PRE) + len(PRE); b = s.index('}).map(', a) + 1
    s = s[:a] + json.dumps(pm, separators=(',', ':'), ensure_ascii=False) + s[b:]
    ui = s.index(UPRE); uj = s.index('\n', ui)
    s = s[:ui] + UPRE + json.dumps(pu, separators=(',', ':'), ensure_ascii=False) + ';' + s[uj:]
    open(P, 'w').write(s)
out = json.dumps(newB, separators=(',', ':'), sort_keys=True)
if out != open(BASE).read():
    open(BASE, 'w').write(out)
for t in done: print('copied:', t)
for t in asks: print('NEEDS TRAVIS (new):' if t in new_asks else 'still waiting (already asked):', t)
if not done and not asks: print('helmets: nothing new on the hosted map')
