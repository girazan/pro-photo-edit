"""Measure the tilt of one straight edge in a photo, and say whether to trust the reading.

Usage: python3 -I tilt.py <photo.jpg> <h|v> <x0> <y0> <x1> <y1> [--debug OUT.jpg]
The box (fractions of the FULL frame; read them off a `sheet.py zoom` picture) must hold ONE crisp straight edge,
horizontal (h) or vertical (v). A box 20-40px wide (on the 1000px copy this script uses) around the edge works best; a box full of texture does not.
Works on a copy decoded to about 1000px, so a call takes a fraction of a second.

It fits the whole edge and each half of the box separately, then prints one verdict line:
  TRUST        scatter under 2px, at least 12 points, and the two halves agree within 0.3 deg
               plus a slack that grows as the edge gets shorter (0.3 + 15/half-length-in-px; a 100px edge allows 0.6)
  DON'T TRUST  with the reason (scatter, few points, or halves disagree: a curved or soft edge, keystone, texture)
Angle sign is the edge's slope in image coordinates (y down). To level: pass the angle as "rotate" for h edges and
minus the angle for v edges, then measure the preview again; aim for |angle| < 0.15. Cross-check on a second edge.
--debug draws the box, the fitted points (red) and the fitted line (green) on the 1000px copy.
"""
import sys, math, argparse
from PIL import Image, ImageDraw

def fit(pts):
    n = len(pts)
    if n < 3: return None
    ma = sum(a for a, b in pts) / n; mb = sum(b for a, b in pts) / n
    den = sum((a - ma) ** 2 for a, b in pts)
    if den == 0: return None
    sl = sum((a - ma) * (b - mb) for a, b in pts) / den
    sc = sorted(abs(b - (mb + sl * (a - ma))) for a, b in pts)[min(n - 1, int(n * .8))]
    return math.degrees(math.atan(sl)), sc, ma, mb, sl

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('photo'); ap.add_argument('axis', choices=['h', 'v'])
    ap.add_argument('box', type=float, nargs=4); ap.add_argument('--debug')
    a = ap.parse_args()
    col = Image.open(a.photo); col.draft('RGB', (1000, 1000)); col = col.convert('RGB'); col.thumbnail((1000, 1000))
    im = col.convert('L'); w, h = im.size; px = im.load(); ax = a.axis
    X0, Y0, X1, Y1 = int(a.box[0] * w), int(a.box[1] * h), int(a.box[2] * w), int(a.box[3] * h)
    pts = []
    def g(x, y): return abs(px[x + 2, y] - px[x - 2, y]) if ax == 'v' else abs(px[x, y + 2] - px[x, y - 2])
    if ax == 'h':
        for x in range(max(X0, 0), min(X1, w), 4):
            ys = range(max(Y0, 2), min(Y1, h - 2))
            if len(ys) < 3: continue
            b = max(ys, key=lambda y: g(x, y)); pts.append((x, b + sub(g, x, b, ys, True)))
    else:
        for y in range(max(Y0, 0), min(Y1, h), 4):
            xs = range(max(X0, 2), min(X1, w - 2))
            if len(xs) < 3: continue
            b = max(xs, key=lambda x: g(x, y)); pts.append((y, b + sub(g, y, b, xs, False)))
    full = fit(pts); half = len(pts) // 2
    h1, h2 = fit(pts[:half]), fit(pts[half:])
    if not full or not h1 or not h2:
        print("angle n/a  DON'T TRUST: too few points (box too small or off the edge)"); return
    d = abs(h1[0] - h2[0]); why = []
    if len(pts) < 12: why.append(f'only {len(pts)} points, need 12')
    if full[1] >= 2: why.append(f'scatter {full[1]:.1f}px, need under 2')
    tol = .3 + 15 / (half * 4)
    if d > tol: why.append(f'halves disagree by {d:.2f} deg, over {tol:.2f} allowed for this edge length (curved or soft edge, keystone, or texture)')
    pos = full[3] / (h if ax == 'h' else w)
    print(f'angle {full[0]:+.2f} deg  scatter {full[1]:.1f}px  halves {h1[0]:+.2f}/{h2[0]:+.2f}  points {len(pts)}  (edge at {pos:.3f})')
    print('TRUST' if not why else "DON'T TRUST: " + '; '.join(why))
    if a.debug:
        d_ = ImageDraw.Draw(col); d_.rectangle([X0, Y0, X1, Y1], outline=(255, 255, 0), width=2)
        for p, q in pts:
            x, y = (p, q) if ax == 'h' else (q, p); d_.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 0, 0))
        _, _, ma, mb, sl = full
        if ax == 'h': d_.line([(X0, mb + sl * (X0 - ma)), (X1, mb + sl * (X1 - ma))], fill=(0, 255, 0), width=1)
        else: d_.line([(mb + sl * (Y0 - ma), Y0), (mb + sl * (Y1 - ma), Y1)], fill=(0, 255, 0), width=1)
        col.save(a.debug, quality=88); print(a.debug)

def sub(g, t, b, rng, horiz):
    if b - 1 not in rng or b + 1 not in rng: return 0.0
    f = (lambda k: g(t, k)) if horiz else (lambda k: g(k, t))
    y0, y1, y2 = f(b - 1), f(b), f(b + 1); den = y0 - 2 * y1 + y2
    return 0.0 if den == 0 else max(-.5, min(.5, .5 * (y0 - y2) / den))

main()
