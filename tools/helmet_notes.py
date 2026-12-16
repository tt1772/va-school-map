#!/usr/bin/env python3
"""Helpers for acting on the owner's "Note for Claude" requests. See tools/helmet_notes.md.

  show    IN SCHOOL SUFFIX out.png       one labelled contact sheet of every picture of that helmet
  extract IN SCHOOL SUFFIX DIR           save each picture as DIR/<view>.png (views: main, s, L, R)
  put     IN SCHOOL SUFFIX DIR OUT       write the PNGs in DIR that differ back into a copy of the part
                                         file(s), saved as OUT/assets/helmet-parts/<name>.json
  pair    DIR                            rebuild main.png (two-up) from R.png and L.png
  source  served.html out.html           turn the page as claude.ai serves it back into the file to publish
IN is a folder holding assets/helmet-parts/ (the claude.ai files, as downloaded).
"""
import base64, glob, io, json, os, sys
from PIL import Image, ImageChops, ImageDraw
VIEWS = {'main': '', 's': 's', 'L': 'L', 'R': 'R'}

def find(root, school, suffix):
    found = {}
    for f in sorted(glob.glob(os.path.join(root, 'assets/helmet-parts/*.json'))):
        if f.endswith('index.json'): continue
        d = json.load(open(f))
        for view, tail in VIEWS.items():
            k = f'{school}_{suffix}{tail}'
            if k in d: found[view] = (f, k, d[k])
    if not found: sys.exit(f'error: no pictures for {school}_{suffix}')
    return found
def decode(uri):
    return Image.open(io.BytesIO(base64.b64decode(uri.split(',', 1)[1]))).convert('RGBA')
def encode(im):
    b = io.BytesIO(); im.save(b, 'WEBP', quality=92, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()

cmd, a = sys.argv[1], sys.argv[2:]
if cmd == 'show':
    imgs = [(v, decode(u)) for v, (_, _, u) in find(a[0], a[1], a[2]).items()]
    sheet = Image.new('RGB', (max(i.width for _, i in imgs) + 60, sum(i.height + 8 for _, i in imgs)), (210, 230, 210))
    y = 0
    for v, im in imgs:
        sheet.paste(im, (60, y), im); ImageDraw.Draw(sheet).text((5, y + 10), v, fill=(0, 0, 0)); y += im.height + 8
    sheet.save(a[3]); print(a[3])
elif cmd == 'extract':
    os.makedirs(a[3], exist_ok=True)
    for v, (_, _, u) in find(a[0], a[1], a[2]).items():
        im = decode(u); im.save(f'{a[3]}/{v}.png'); print(v, im.size)
elif cmd == 'pair':
    d = a[0]; main = Image.open(f'{d}/main.png').convert('RGBA')
    w, h = main.width // 2, main.height
    for i, v in enumerate(('R', 'L')):
        main.paste(Image.open(f'{d}/{v}.png').convert('RGBA').resize((w, h), Image.LANCZOS), (i * w, 0))
    main.save(f'{d}/main.png'); print('rebuilt main.png')
elif cmd == 'put':
    files = {}
    for v, (f, k, u) in find(a[0], a[1], a[2]).items():
        p = f'{a[3]}/{v}.png'
        if not os.path.exists(p): continue
        new, old = Image.open(p).convert('RGBA'), decode(u)
        if new.size != old.size: sys.exit(f'error: {v}.png is {new.size}, must stay {old.size}')
        if new.tobytes() == old.tobytes(): continue
        txt = files.get(f) or open(f).read()
        if txt.count(u) != 1: sys.exit(f'error: {k} shares its picture data with another helmet; ask Travis')
        files[f] = txt.replace(u, encode(new)); print('changed', k)
    out = os.path.join(a[4], 'assets/helmet-parts'); os.makedirs(out, exist_ok=True)
    for f, txt in files.items():
        json.loads(txt); dst = os.path.join(out, os.path.basename(f)); open(dst, 'w').write(txt); print('wrote', dst)
    if not files: print('nothing changed')
elif cmd == 'source':
    s = open(a[0]).read(); open_, close = '<body>\n', '\n</body></html>'
    i = s.index(open_); head, body = s[:i], s[i + len(open_):]
    if not s.startswith('<!doctype html><html><head><meta charset=utf8>') or not body.endswith(close):
        sys.exit('error: the served page does not have the expected wrapper; do not publish')
    extra = head[head.index('</style>') + 8:head.index('</head>')]
    open(a[1], 'w').write(extra + body[:-len(close)]); print(a[1])
else:
    sys.exit(__doc__)
