"""Contact sheets, zoom pictures and composition guides for looking at photos.

  python3 -I sheet.py grid <out.jpg> <photo>...            numbered thumbnails: triage a whole folder
  python3 -I sheet.py ba <out.jpg> <original> <edit> ... [--labels a,b,...]
                                                           one row per pair, original left, edit right: review edits
  python3 -I sheet.py zoom <out.jpg> <photo> x0 y0 x1 y1   a box of the photo at full resolution (up to 1000px long
                                                           side) with a fraction ruler of the FULL frame
  python3 -I sheet.py read <out.jpg> <photo>               zoom on the whole frame: the picture to read coordinates from
  python3 -I sheet.py overlay <out.jpg> <photo> [--crop x0 y0 x1 y1] [--guides thirds,phi,spiral,diagonals]
                                                           composition guides on the photo; with --crop, the crop as a box
                                                           on the full frame beside the cropped result with the guides

Grid: every tile fits one fixed 320px cell, so portrait and landscape photos share a sheet that is at most 6 cells wide.
Ba: 600px tall tiles; --labels names each pair (default: the edit's file name); an empty list prints a note.
Zoom and read: ticks every 0.05 of the full frame on all four edges, numbers every 0.1, faint lines every 0.1. Boxes for
tilt.py, crop, patch and local are read off these numbers, so they are always fractions of the full frame here.
Overlay: guides default to thirds,phi. The spiral is the golden-rectangle subdivision fitted to the frame.
"""
import sys, math, pathlib, argparse
from PIL import Image, ImageOps, ImageDraw, ImageFont

def font(n):
    try: return ImageFont.load_default(size=n)
    except TypeError: return ImageFont.load_default()

def opened(p):
    return ImageOps.exif_transpose(Image.open(p)).convert('RGB')

def tile(p, h, wmax=None):
    im = Image.open(p); im.draft('RGB', (h * 2, h * 2)); im = ImageOps.exif_transpose(im).convert('RGB')
    im.thumbnail((wmax or h * 3, h), Image.LANCZOS); return im

def label(d, x, y, t):
    d.rectangle([x, y, x + 8 * len(t) + 10, y + 18], fill=(0, 0, 0)); d.text((x + 5, y + 3), t, fill=(255, 255, 0))

def grid(out, paths, h=320, cols=6):
    if not paths: print('no photos given; nothing written'); return
    cols = min(cols, len(paths)); rows = (len(paths) + cols - 1) // cols; c = h + 8
    sheet = Image.new('RGB', (c * cols, c * rows), (40, 40, 40)); d = ImageDraw.Draw(sheet)
    for n, p in enumerate(paths):
        im = tile(p, h, h); cx, cy = (n % cols) * c, (n // cols) * c
        sheet.paste(im, (cx + 4 + (h - im.width) // 2, cy + 4 + (h - im.height) // 2)); label(d, cx + 4, cy + 4, pathlib.Path(p).stem)
    sheet.save(out, quality=85); print(out)

def ba(out, paths, labels=None, h=600):
    if len(paths) % 2: print(f'warning: odd number of files ({len(paths)}); ba needs before/after pairs, ignoring the last: {paths[-1]}', file=sys.stderr)
    pairs = [(tile(a, h), tile(b, h), pathlib.Path(b).stem) for a, b in zip(paths[::2], paths[1::2])]
    if not pairs: print('no pairs given (no edits to compare); nothing written'); return
    if labels: pairs = [(a, b, labels[i] if i < len(labels) else n) for i, (a, b, n) in enumerate(pairs)]
    w = max(a.width + b.width for a, b, _ in pairs) + 12; sheet = Image.new('RGB', (w, (h + 8) * len(pairs)), (40, 40, 40)); d = ImageDraw.Draw(sheet)
    for r, (a, b, name) in enumerate(pairs):
        y = r * (h + 8) + 4; sheet.paste(a, (4, y)); sheet.paste(b, (a.width + 8, y)); label(d, 4, y, 'before'); label(d, a.width + 8, y, name)
    sheet.save(out, quality=85); print(out)

def zoom(out, photo, box, cap=1000, m=30):
    im = opened(photo); W, H = im.size; x0, y0, x1, y1 = box
    c = im.crop((int(x0 * W), int(y0 * H), max(int(x1 * W), int(x0 * W) + 1), max(int(y1 * H), int(y0 * H) + 1)))
    if max(c.size) > cap: c.thumbnail((cap, cap), Image.LANCZOS)
    cw, ch = c.size; sheet = Image.new('RGB', (cw + 2 * m, ch + 2 * m), (30, 30, 30)); sheet.paste(c, (m, m))
    ov = Image.new('RGBA', sheet.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); f = font(11); tw = ImageDraw.Draw(sheet)
    def pos(v, a0, a1, n): return m + (v - a0) / (a1 - a0) * n
    for k in range(0, 21):
        v = k * .05; txt = f'{v:.2f}'.lstrip('0') if 0 < v < 1 else f'{v:.0f}'
        if x0 - 1e-9 <= v <= x1 + 1e-9:
            px = pos(v, x0, x1, cw)
            for yy, (a, b) in ((m, (m - 8, m)), (m + ch, (m + ch, m + ch + 8))):
                tw.line([(px, a), (px, b)], fill=(255, 255, 0), width=1)
            if k % 2 == 0: d.line([(px, m), (px, m + ch)], fill=(255, 255, 0, 70), width=1)
            tw.text((px - 8, 4 if k % 2 == 0 else 15), txt, fill=(255, 255, 0), font=f); tw.text((px - 8, m + ch + (10 if k % 2 == 0 else 20)), txt, fill=(255, 255, 0), font=f)
        if y0 - 1e-9 <= v <= y1 + 1e-9:
            py = pos(v, y0, y1, ch)
            for a, b in ((m - 8, m), (m + cw, m + cw + 8)): tw.line([(a, py), (b, py)], fill=(0, 255, 255), width=1)
            if k % 2 == 0: d.line([(m, py), (m + cw, py)], fill=(0, 255, 255, 70), width=1)
            tw.text((1, py - 6), txt, fill=(0, 255, 255), font=f); tw.text((m + cw + 2, py - 6), txt, fill=(0, 255, 255), font=f)
    sheet = Image.alpha_composite(sheet.convert('RGBA'), ov).convert('RGB'); sheet.save(out, quality=90)
    print(out, f'box {x0:.3f} {y0:.3f} {x1:.3f} {y1:.3f} = {int((x1 - x0) * W)}x{int((y1 - y0) * H)}px of {W}x{H}, shown {cw}x{ch}')

def spiral(x0, y0, x1, y1, turns=9):
    pts = []; xa, ya, xb, yb = x0, y0, x1, y1
    for i in range(turns):
        s = min(xb - xa, yb - ya); d = i % 4
        if d == 0: cx, cy, a0, a1, rest = xa + s, yb, 180, 270, (xa + s, ya, xb, yb)
        elif d == 1: cx, cy, a0, a1, rest = xa, ya + s, 270, 360, (xa, ya + s, xb, yb)
        elif d == 2: cx, cy, a0, a1, rest = xb - s, ya, 0, 90, (xa, ya, xb - s, yb)
        else: cx, cy, a0, a1, rest = xb, yb - s, 90, 180, (xa, ya, xb, yb - s)
        for k in range(21):
            a = math.radians(a0 + (a1 - a0) * k / 20); pts.append((cx + s * math.cos(a), cy + s * math.sin(a)))
        xa, ya, xb, yb = rest
    return pts

def guides(im, names, width=2):
    w, h = im.size; d = ImageDraw.Draw(im, 'RGBA')
    for n in names:
        if n == 'thirds':
            for t in (1 / 3, 2 / 3): d.line([(t * w, 0), (t * w, h)], fill=(255, 255, 255, 220), width=width); d.line([(0, t * h), (w, t * h)], fill=(255, 255, 255, 220), width=width)
        elif n == 'phi':
            for t in (.382, .618): d.line([(t * w, 0), (t * w, h)], fill=(255, 220, 0, 220), width=width); d.line([(0, t * h), (w, t * h)], fill=(255, 220, 0, 220), width=width)
        elif n == 'diagonals':
            d.line([(0, 0), (w, h)], fill=(0, 220, 255, 200), width=width); d.line([(0, h), (w, 0)], fill=(0, 220, 255, 200), width=width)
        elif n == 'spiral':
            d.line(spiral(0, 0, w, h), fill=(255, 80, 40, 240), width=width + 1)
        else: raise SystemExit(f'unknown guide {n}; use thirds, phi, spiral, diagonals')
    return im

def overlay(out, photo, names, crop=None, cap=800):
    im = opened(photo); im.thumbnail((cap, cap), Image.LANCZOS)
    if not crop: guides(im, names).save(out, quality=88); print(out); return
    W, H = im.size; x0, y0, x1, y1 = crop; full = im.copy(); d = ImageDraw.Draw(full, 'RGBA')
    d.rectangle([x0 * W, y0 * H, x1 * W, y1 * H], outline=(255, 60, 60, 255), width=3)
    for r in ((0, 0, W, y0 * H), (0, y1 * H, W, H), (0, y0 * H, x0 * W, y1 * H), (x1 * W, y0 * H, W, y1 * H)): d.rectangle(r, fill=(0, 0, 0, 110))
    c = guides(im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H))), names)
    s = Image.new('RGB', (W + c.width + 12, max(H, c.height) + 8), (40, 40, 40)); s.paste(full, (4, 4)); s.paste(c, (W + 8, 4))
    s.save(out, quality=88); print(out)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('mode', choices=['grid', 'ba', 'zoom', 'read', 'overlay']); ap.add_argument('out')
    ap.add_argument('rest', nargs='*'); ap.add_argument('--labels'); ap.add_argument('--crop', type=float, nargs=4); ap.add_argument('--guides', default='thirds,phi')
    a = ap.parse_args(); r = a.rest
    if a.mode == 'grid': grid(a.out, r)
    elif a.mode == 'ba': ba(a.out, r, a.labels.split(',') if a.labels else None)
    elif a.mode == 'zoom':
        if len(r) != 5: raise SystemExit('usage: sheet.py zoom <out> <photo> x0 y0 x1 y1')
        zoom(a.out, r[0], [float(v) for v in r[1:]])
    elif a.mode == 'read': zoom(a.out, r[0], [0, 0, 1, 1])
    else: overlay(a.out, r[0], a.guides.split(','), a.crop)

main()
