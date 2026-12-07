"""Edit one photo from a spec: fix only what the spec names, keep the rest of the photographer's look.

Usage: python3 -I edit.py <original.jpg> <spec.json> <outdir> [--preview] [--suffix NAME]
  --preview      write 1000px files instead of full size
  --suffix NAME  write NNN-NAME.jpg instead of NNN-edit.jpg, so a trial never overwrites the real edit

Coordinates, one rule: "crop" is in fractions of the levelled frame (the photo after "rotate").
Everything after the crop (local, burn, patch, versions) is in fractions of the edited master (the frame after
"rotate" and "crop"). x runs left to right and y top to bottom, both 0 to 1.

The spec is a JSON object (every key optional; always add "why"):
  why      one line: what was wrong and why this fix; a spec with only "why" means the photo was left as is
  rotate   degrees, + = counter-clockwise; the frame is then cropped to the largest same-shape rectangle
  crop     [x0, y0, x1, y1] fractions of the levelled frame (master keeps 2:3 unless you mean otherwise)
  exposure global stops (default 0: leave the photographer's exposure alone)
  wb       [r, g, b] channel multipliers, e.g. [0.98, 1.0, 1.02]
  skin     {"sat": 0.9, "hue": -2}  saturation factor / hue shift for orange-red skin tones only
  local    [{"ellipse": [cx, cy, rx, ry], "stops": 0.4}]  feathered lift (or darken, with negative stops) of a region
  burn     darken an area so a bright edge stops competing with the faces. Two forms:
           oval  {"keep": [cx, cy, rx, ry], "stops": -0.45}  darken everything outside a soft oval
           band  {"band": "top"|"bottom"|"left"|"right", "depth": 0.2, "stops": -0.4}  darken a strip along one edge;
                 full strength over the first half of "depth", fading to nothing at "depth" (a fraction of the height for
                 top/bottom, of the width for left/right). A list of such objects applies each in turn.
  patch    [{"from": [x, y, w, h], "to": [x, y]}]  paint out a small object: copy the box at "from" over the same-size box
           at "to" (top-left corners). The mask is a soft ellipse inside the box (its corners are not covered), inset and
           feathered a few percent of the box. A box about 1.5x
           the object covers it in one pass; pick "from" on a clean patch of the same surface. "from" is clamped inside
           the frame (never pastes black); "to" may sit at or past the frame edge (negative values are fine) to clean
           an object cut by the edge.
  versions {"bw": true, "tight": [x0,y0,x1,y1], "4x5": [...], "16x9": [...], "1x1": [...]}  extra files from the edited
           master; the boxes are fractions of the master. Guides from compose.md apply to these crops only.
A "heal" entry is run by heal.py on the edited master afterwards; edit.py ignores it (see references/spec.md).
Writes <outdir>/NNN-edit.jpg (or NNN-NAME.jpg) and NNN-<version>.jpg. A master file is written only when the spec fixes
something: a spec with only "versions" writes just the versions (no fix, no -edit file), and a spec with only "why"
writes nothing.
"""
import sys, json, math, pathlib, argparse
from PIL import Image, ImageOps, ImageDraw, ImageFilter, ImageChops

def level(im, deg):
    if not deg: return im
    w, h = im.size; a = math.radians(abs(deg))
    s = min(w / (w * math.cos(a) + h * math.sin(a)), h / (w * math.sin(a) + h * math.cos(a)))
    r = im.rotate(deg, resample=Image.BICUBIC, expand=False)
    cw, ch = int(w * s), int(h * s); x0, y0 = (w - cw) // 2, (h - ch) // 2
    return r.crop((x0, y0, x0 + cw, y0 + ch))

def frac(im, box):
    w, h = im.size; return im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))

def stops_lut(st):
    f = 2 ** st; return [min(255, int(255 * (min(1.0, ((v / 255) ** 2.2) * f)) ** (1 / 2.2))) for v in range(256)]

def band_mask(size, side, depth):
    w, h = size; n = 256; vert = side in ('top', 'bottom'); vals = []
    for i in range(n):
        t = i / (n - 1) / max(depth, 1e-6)
        k = 1.0 if t <= .5 else max(0.0, 1 - (t - .5) / .5)
        vals.append(int(255 * k * k * (3 - 2 * k) if 0 < k < 1 else 255 * k))
    if side in ('bottom', 'right'): vals.reverse()
    g = Image.new('L', (1, n) if vert else (n, 1)); g.putdata(vals)
    return g.resize((w, h), Image.BILINEAR)

def edit(im, sp):
    im = level(im, sp.get('rotate', 0))
    if sp.get('crop'): im = frac(im, sp['crop'])
    if sp.get('exposure'): im = im.point(stops_lut(sp['exposure']) * 3)
    if sp.get('wb'):
        ch = [c.point(lambda v, m=m: min(255, int(v * m))) for c, m in zip(im.split(), sp['wb'])]; im = Image.merge('RGB', ch)
    if sp.get('skin'):
        hh, s, v = im.convert('HSV').split(); f = sp['skin'].get('sat', 1); dh = sp['skin'].get('hue', 0)
        H, S = hh.tobytes(), s.tobytes(); band = lambda x: 4 <= x < 28
        s = Image.frombytes('L', s.size, bytes(min(255, int(b * f)) if band(a) else b for a, b in zip(H, S)))
        hh = Image.frombytes('L', hh.size, bytes((a + dh) % 256 if band(a) else a for a in H))
        im = Image.merge('HSV', (hh, s, v)).convert('RGB')
    for L in sp.get('local', []):
        cx, cy, rx, ry = L['ellipse']; w, h = im.size; sw, sh = 400, int(400 * h / w)
        m = Image.new('L', (sw, sh), 0); ImageDraw.Draw(m).ellipse([(cx - rx) * sw, (cy - ry) * sh, (cx + rx) * sw, (cy + ry) * sh], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(min(sw * rx, sh * ry) * .6)).resize(im.size, Image.BILINEAR)
        im = Image.composite(im.point(stops_lut(L['stops']) * 3), im, m)
    b = sp.get('burn') or []
    for B in (b if isinstance(b, list) else [b]):
        if B.get('band'): m = band_mask(im.size, B['band'], B.get('depth', .2))
        else:
            cx, cy, rx, ry = B['keep']; w, h = im.size; sw, sh = 400, int(400 * h / w)
            m = Image.new('L', (sw, sh), 255); ImageDraw.Draw(m).ellipse([(cx - rx) * sw, (cy - ry) * sh, (cx + rx) * sw, (cy + ry) * sh], fill=0)
            m = m.filter(ImageFilter.GaussianBlur(sw * .12)).resize(im.size, Image.BILINEAR)
        im = Image.composite(im.point(stops_lut(B.get('stops', -0.45)) * 3), im, m)
    for P in sp.get('patch', []):
        w, h = im.size; fx, fy, fw, fh = P['from']; tx, ty = P['to']
        bw, bh = max(1, int(fw * w)), max(1, int(fh * h))
        x0 = min(max(0, int(fx * w)), max(0, w - bw)); y0 = min(max(0, int(fy * h)), max(0, h - bh))
        src = im.crop((x0, y0, x0 + bw, y0 + bh))
        m = Image.new('L', src.size, 0); pad = .03
        ImageDraw.Draw(m).ellipse([bw * pad, bh * pad, bw * (1 - pad), bh * (1 - pad)], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(min(bw, bh) * .03))
        im.paste(src, (int(tx * w), int(ty * h)), m)
    return im

def mono(im):
    g = im.convert('L', (.45, .45, .10, 0))
    return g.point([int(255 * (.5 - .5 * math.cos(math.pi * v / 255)) * .35 + v * .65) for v in range(256)]).convert('RGB')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('spec'); ap.add_argument('out')
    ap.add_argument('--preview', action='store_true'); ap.add_argument('--suffix', default='edit')
    a = ap.parse_args(); src, spec, out, prev = pathlib.Path(a.src), json.load(open(a.spec)), pathlib.Path(a.out), a.preview
    out.mkdir(parents=True, exist_ok=True); k = src.stem
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    if prev: im.thumbnail((1500, 1500), Image.LANCZOS)
    m = edit(im, spec); fit = (lambda x: x.thumbnail((1000, 1000)) or x) if prev else (lambda x: x)
    exif = None if prev else Image.open(src).info.get('exif')
    save = lambda x, n: fit(x).save(out / f'{k}-{n}.jpg', quality=88 if prev else 95, **({'exif': exif} if exif else {}))
    if any(k in spec for k in ('rotate', 'crop', 'exposure', 'wb', 'skin', 'local', 'burn', 'patch')): save(m.copy(), a.suffix)
    for n, v in spec.get('versions', {}).items():
        if n == 'bw' and v: save(mono(m), 'bw')
        elif isinstance(v, list): save(frac(m, v), n)

if __name__ == '__main__': main()
