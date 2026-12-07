"""Edit one photo from a spec: fix only what the spec names, keep the rest of the photographer's look.

Usage: python3 -I edit.py <original.jpg> <spec.json> <outdir> [--preview]
The spec is a JSON object (every key optional):
  rotate   degrees, + = counter-clockwise; the frame is then cropped to the largest same-shape rectangle
  crop     [x0, y0, x1, y1] fractions of the levelled frame (master keeps 2:3 unless you mean otherwise)
  exposure global stops (default 0: leave the photographer's exposure alone)
  wb       [r, g, b] channel multipliers, e.g. [0.98, 1.0, 1.02]
  skin     {"sat": 0.9, "hue": -2}  saturation factor / hue shift for orange-red skin tones only
  local    [{"ellipse": [cx, cy, rx, ry], "stops": 0.4}]  feathered lift (or darken) of a region, fractions of the output
  burn     {"keep": [cx, cy, rx, ry], "stops": -0.45}  darken everything outside a soft oval (fractions of the output) so a
           bright edge (sofa, lamp, wall) stops competing with the faces inside the oval
  patch    [{"from": [x, y, w, h], "to": [x, y]}]  paint out a small object: copy the box at "from" over the same-size box at
           "to" (fractions of the output, top-left corners), with soft oval edges; use a clean patch of the same surface
  versions {"bw": true, "tight": [x0,y0,x1,y1], "4x5": [...], "16x9": [...], "1x1": [...]}  extra files from the edited master
Writes <outdir>/NNN-edit.jpg and NNN-<version>.jpg. --preview writes 1000px files instead of full size.
"""
import sys, json, math, pathlib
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
    if sp.get('burn'):
        cx, cy, rx, ry = sp['burn']['keep']; w, h = im.size; sw, sh = 400, int(400 * h / w)
        m = Image.new('L', (sw, sh), 255); ImageDraw.Draw(m).ellipse([(cx - rx) * sw, (cy - ry) * sh, (cx + rx) * sw, (cy + ry) * sh], fill=0)
        m = m.filter(ImageFilter.GaussianBlur(sw * .12)).resize(im.size, Image.BILINEAR)
        im = Image.composite(im.point(stops_lut(sp['burn'].get('stops', -0.45)) * 3), im, m)
    for P in sp.get('patch', []):
        w, h = im.size; fx, fy, fw, fh = P['from']; tx, ty = P['to']
        box = (int(fx * w), int(fy * h), int((fx + fw) * w), int((fy + fh) * h)); src = im.crop(box)
        m = Image.new('L', src.size, 0); pad = .18
        ImageDraw.Draw(m).ellipse([src.width * pad, src.height * pad, src.width * (1 - pad), src.height * (1 - pad)], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(min(src.size) * .12))
        im.paste(src, (int(tx * w), int(ty * h)), m)
    return im

def mono(im):
    g = im.convert('L', (.45, .45, .10, 0))
    return g.point([int(255 * (.5 - .5 * math.cos(math.pi * v / 255)) * .35 + v * .65) for v in range(256)]).convert('RGB')

def main():
    src, spec, out = pathlib.Path(sys.argv[1]), json.load(open(sys.argv[2])), pathlib.Path(sys.argv[3])
    prev = '--preview' in sys.argv; out.mkdir(parents=True, exist_ok=True); k = src.stem
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    if prev: im.thumbnail((1500, 1500), Image.LANCZOS)
    m = edit(im, spec); fit = (lambda x: x.thumbnail((1000, 1000)) or x) if prev else (lambda x: x)
    exif = None if prev else Image.open(src).info.get('exif')
    save = lambda x, n: fit(x).save(out / f'{k}-{n}.jpg', quality=88 if prev else 95, **({'exif': exif} if exif else {}))
    if any(k in spec for k in ('rotate', 'crop', 'exposure', 'wb', 'skin', 'local', 'burn', 'patch')): save(m.copy(), 'edit')
    for n, v in spec.get('versions', {}).items():
        if n == 'bw' and v: save(mono(m), 'bw')
        elif isinstance(v, list): save(frac(m, v), n)
main()
