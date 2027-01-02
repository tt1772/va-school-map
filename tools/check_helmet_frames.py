"""Read-only pre-publish check for the map's paired 3-D renders (requires Pillow)."""
import base64
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image


def read_parts(root):
    folder = root / 'assets' / 'helmet-parts'
    pics = {}
    for part in json.loads((folder / 'index.json').read_text(encoding='utf-8')):
        pics.update(json.loads((folder / part).read_text(encoding='utf-8')))
    return pics


def check_image(uri, expected):
    with Image.open(BytesIO(base64.b64decode(uri.split(',', 1)[1], validate=True))) as image:
        if image.size != expected:
            return f'got {image.size}, expected {expected}'
        alpha = image.convert('RGBA').getchannel('A').point([0] * 9 + [255] * 247)
        width, height = expected
        # Pair thumbnails contain two separate 4:3 views. Test both, not their union.
        step = 160 if width == 320 else width
        for offset in range(0, width, step):
            bounds = alpha.crop((offset, 0, offset + step, height)).getbbox()
            if not bounds:
                return 'empty view'
            x, y, r, b = bounds
            if x == 0 or y == 0 or r == step or b == height:
                return 'silhouette touches edge'
            if not .92 <= (b-y)/height <= .97:
                return f'visible height {(b-y)/height:.1%}, expected about 95%'


def main(root):
    pics = read_parts(root)
    ids = sorted({k[:-1] for k in pics if k.endswith(('R','L'))})
    errors = []
    for key in ids:
        for ext, size in [('R',(480,360)),('L',(480,360)),('s',(160,120)),('',(320,120))]:
            name = key + ext
            problem = check_image(pics[name], size) if name in pics else 'missing view'
            if problem:
                errors.append(f'{name}: {problem}')
    for message in errors:
        print(message, file=sys.stderr)
    print(f'{len(ids)} paired designs checked; {len(errors)} frame errors.')
    return int(bool(errors) or not ids)


if __name__ == '__main__':
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]))
