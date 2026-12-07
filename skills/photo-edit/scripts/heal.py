"""Heal small distracting objects with OpenCV inpainting; keeps the source's EXIF and ICC.

Usage: python3 -I heal.py <in.jpg> <out.jpg> [options] SHAPE...
Run it on the edited master that edit.py wrote; all of its coordinates are fractions of that frame.

  SHAPE  e:cx,cy,rx,ry            filled ellipse
         p:x,y,x,y,x,y...         filled polygon
         l:t,x,y,x,y...           polyline t thick (t = fraction of the width), for cables
         m:mask.png               a mask image (white = hole), for objects traced by colour
  --show-mask OUT                write the photo with the hole tinted red to OUT and stop (to check the mask)
  --edge x0,y0,x1,y1             (one) a straight edge (a sofa top) runs through the hole: each side of the line is filled
                                 only from its own side, then the two fills meet at the line with a soft step
  --edge-soft PX                 width of that step in pixels (default 3)
  --edge-band PX                 within PX of the line (default 0 = off) the edge's own profile is copied from just left
                                 and right of the hole and blended across it, so the edge keeps its height and blur
  --scale S                      inpaint at this scale (default 0.5; 1 for thin objects on fine texture)
  --radius R                     TELEA radius at the working scale (default 9)
  --feather F                    blend sigma, fraction of the width (default 0.004)
  --smooth PX                    big holes over out-of-focus background: TELEA only on a rim 2*PX wide, a membrane
                                 (Laplace) fill deeper in, so no streaks (each --edge side solved apart)
  --haze SIGMA                   the object is a translucent colour cast (an out-of-focus thing in front of the lens):
                                 no inpaint; in Lab, subtract the cast's excess colour (low-pass at SIGMA px minus a
                                 membrane fill of the low-pass from around the mask); detail under it stays. Bright
                                 neutral pixels (a watermark) are left alone. --haze-l corrects lightness too
  --grow PX                      dilate the mask by PX pixels before inpainting (default 0)

Grain: mono noise whose strength is measured from the high-pass of a ring around the hole, so the fill matches the
photo's own grain. Read and write through Pillow (quality 95, 4:4:4) so EXIF and the ICC profile survive.
"""
import sys, argparse
try:
    import cv2, numpy as np
except ImportError:
    sys.exit('heal.py needs OpenCV and numpy (cv2, numpy). Install steps for every OS: references/tools.md; '
             'python3 -I doctor.py shows what this interpreter has. Run heal.py with the interpreter that has them.')
from PIL import Image

ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('shapes', nargs='+')
ap.add_argument('--edge'); ap.add_argument('--edge-soft', type=float, default=3); ap.add_argument('--edge-band', type=float, default=0)
ap.add_argument('--scale', type=float, default=0.5); ap.add_argument('--radius', type=float, default=9)
ap.add_argument('--feather', type=float, default=0.004); ap.add_argument('--grow', type=int, default=0)
ap.add_argument('--smooth', type=float, default=0)
ap.add_argument('--show-mask'); ap.add_argument('--haze', type=float, default=0); ap.add_argument('--haze-l', action='store_true')
a = ap.parse_args()

pil = Image.open(a.src); info = {k: pil.info[k] for k in ('exif', 'icc_profile') if pil.info.get(k)}
im = cv2.cvtColor(np.asarray(pil.convert('RGB')), cv2.COLOR_RGB2BGR); h, w = im.shape[:2]

def pts(v): return np.array([[int(round(x * w)), int(round(y * h))] for x, y in zip(v[0::2], v[1::2])], np.int32)
mask = np.zeros((h, w), np.uint8)
for s in a.shapes:
    kind, _, nums = s.partition(':'); v = [float(x) for x in nums.split(',')] if kind != 'm' else []
    if kind == 'e': cv2.ellipse(mask, (int(v[0] * w), int(v[1] * h)), (int(v[2] * w), int(v[3] * h)), 0, 0, 360, 255, -1)
    elif kind == 'p': cv2.fillPoly(mask, [pts(v)], 255)
    elif kind == 'l': cv2.polylines(mask, [pts(v[1:])], False, 255, max(1, int(v[0] * w)), cv2.LINE_AA)
    elif kind == 'm': mask |= cv2.resize(cv2.imread(nums, cv2.IMREAD_GRAYSCALE), (w, h), interpolation=cv2.INTER_NEAREST); continue
    else: raise SystemExit(f'unknown shape {s}')
mask = (mask > 0).astype(np.uint8) * 255
if a.grow:
    grown = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * a.grow + 1,) * 2))
    if a.edge:
        ex0, ey0, ex1, ey1 = [float(t) for t in a.edge.split(",")]
        gy, gx = np.mgrid[0:h, 0:w].astype(np.float32); gx /= w; gy /= h
        side = ((gx - ex0) * (ey1 - ey0) * w - (gy - ey0) * (ex1 - ex0) * h) > 0
        obj = side[mask > 0].mean() > 0.5; grown[(side != obj) & (mask == 0)] = 0
    mask = grown

if a.show_mask:
    v = im.copy(); v[mask > 0] = (v[mask > 0] * 0.4 + np.array([0, 0, 255]) * 0.6).astype(np.uint8)
    cv2.imwrite(a.show_mask, v, [cv2.IMWRITE_JPEG_QUALITY, 90]); print(a.show_mask); sys.exit()

def inpaint(hole, ignore=None):
    """TELEA at a.scale, back to full size; with --smooth, a membrane fill deeper in the hole. `ignore`: pixels the
    fill may not borrow from (the far side of an --edge)."""
    m = hole if ignore is None else np.maximum(hole, ignore); s = a.scale
    if s == 1: r = cv2.inpaint(im, m, a.radius, cv2.INPAINT_TELEA)
    else:
        small = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        ms = ((cv2.resize(m, small.shape[1::-1], interpolation=cv2.INTER_AREA) > 0) * 255).astype(np.uint8)
        r = cv2.resize(cv2.inpaint(small, ms, a.radius, cv2.INPAINT_TELEA), (w, h), interpolation=cv2.INTER_CUBIC)
    if not a.smooth: return r
    return r.astype(np.float32) * (1 - depth) + membrane(hole, ignore) * depth

def membrane(m, ignore=None, iters=300, src=None):
    """Smoothest fill that meets the hole's border (Laplace, solved coarse to fine up to 1/8 size): no streaks, no
    texture. Right for out-of-focus background only."""
    fill = None
    for s in (1 / 64, 1 / 32, 1 / 16, 1 / 8):
        img = cv2.resize(im if src is None else src, None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype(np.float32)
        hole = cv2.resize(m, img.shape[1::-1], interpolation=cv2.INTER_AREA) > 0
        use = np.ones(img.shape[:2], np.float32)
        if ignore is not None: use[(cv2.resize(ignore, img.shape[1::-1], interpolation=cv2.INTER_AREA) > 0) & ~hole] = 0
        if fill is not None: img[hole] = cv2.resize(fill, img.shape[1::-1], interpolation=cv2.INTER_LINEAR)[hole]
        else: img[hole] = img[~hole & (use > 0)].mean(0)
        nw = np.maximum(cv2.blur(use, (3, 3)), 1e-6)[..., None]
        for _ in range(iters): img[hole] = (cv2.blur(img * use[..., None], (3, 3)) / nw)[hole]
        fill = img
    return cv2.resize(fill, (w, h), interpolation=cv2.INTER_CUBIC)

depth = (cv2.distanceTransform(mask, cv2.DIST_L2, 5) / max(2 * a.smooth, 1)).clip(0, 1)[..., None]

if a.haze:
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); low = cv2.GaussianBlur(lab, (0, 0), a.haze)
    excess = low - membrane(mask, src=low)
    wgt = (cv2.GaussianBlur(mask, (0, 0), max(2, w * a.feather)).astype(np.float32) / 255 * 2).clip(0, 1)
    white = (lab[..., 0] > 200) & (np.abs(lab[..., 1] - 128) < 14) & (np.abs(lab[..., 2] - 128) < 14)
    wgt[cv2.dilate(white.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
    ch = np.array([1.0 if a.haze_l else 0.0, 1, 1], np.float32)
    lab = (lab - excess * ch * wgt[..., None]).clip(0, 255)
    out = cv2.cvtColor(cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2BGR), cv2.COLOR_BGR2RGB)
    Image.fromarray(out).save(a.out, quality=95, subsampling=0, **info); print(a.out, f'haze mask {int((mask > 0).sum())}px'); sys.exit()

yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
base = im.astype(np.float32) if a.scale == 1 else cv2.resize(cv2.resize(im, None, fx=a.scale, fy=a.scale, interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32)
if not a.edge: fill = inpaint(mask)
else:
    near = cv2.dilate(mask, np.ones((401, 401), np.uint8)) > 0
    x0, y0, x1, y1 = [float(t) for t in a.edge.split(',')]; x0, x1, y0, y1 = x0 * w, x1 * w, y0 * h, y1 * h
    sd = ((xx - x0) * (y1 - y0) - (yy - y0) * (x1 - x0)) / np.hypot(x1 - x0, y1 - y0)
    fills = []
    for keep in (sd > 0, sd <= 0):
        fills.append(inpaint(mask, ((near & ~keep) * 255).astype(np.uint8)).astype(np.float32))
    t = (1 / (1 + np.exp(np.clip(-sd / max(a.edge_soft, 0.5), -50, 50))))[..., None]
    fill = fills[0] * t + fills[1] * (1 - t)
    if a.edge_band > 0:
        B = a.edge_band
        cols = np.where(mask.any(0))[0]; xl, xr = cols[0] - a.grow - 4, cols[-1] + a.grow + 4
        def yline(x): return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        ds = np.arange(-B, B + 0.01, 0.25, dtype=np.float32)
        def profile(xc):
            if xc - 2 < 0 or xc + 3 > w: return None
            mx = np.repeat(np.arange(xc - 2, xc + 3, dtype=np.float32)[None], len(ds), 0)
            my = yline(mx) + ds[:, None]
            return cv2.remap(im.astype(np.float32), mx, my, cv2.INTER_LINEAR).mean(1)
        L, R = profile(xl), profile(xr); L = R if L is None else L; R = L if R is None else R
        dy = yy - yline(xx); sel = (mask > 0) & (np.abs(dy) <= B)
        u = ((xx[sel] - xl) / (xr - xl)).clip(0, 1)[:, None]; d = dy[sel]
        col = np.stack([np.interp(d, ds, L[:, c]) for c in range(3)], 1) * (1 - u) + np.stack([np.interp(d, ds, R[:, c]) for c in range(3)], 1) * u
        wb = np.clip((B - np.abs(d)) / (0.4 * B), 0, 1)[:, None]
        fill[sel] = fill[sel] * (1 - wb) + col * wb
fill = np.where(mask[..., None] > 0, fill, base)


soft = cv2.GaussianBlur(mask, (0, 0), max(2, w * a.feather)).astype(np.float32) / 255
soft = (soft * 2).clip(0, 1); soft = np.maximum(soft, mask.astype(np.float32) / 255)[..., None]

ring = (cv2.dilate(mask, np.ones((61, 61), np.uint8)) > 0) & (mask == 0)
gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32); hp = gray - cv2.GaussianBlur(gray, (0, 0), 2)
fg = cv2.cvtColor(np.clip(fill, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
have = float(np.std((fg - cv2.GaussianBlur(fg, (0, 0), 2))[mask > 0])) if mask.any() else 0
grain = max(0.0, 1.4826 * float(np.median(np.abs(hp[ring]))) - have) if ring.any() else 2.5
noise = cv2.GaussianBlur(np.random.default_rng(0).normal(0, 1, (h, w)).astype(np.float32), (0, 0), 0.7)
noise *= grain / max(float(noise.std()), 1e-6)
if ring.any(): noise *= np.clip(fg / max(float(gray[ring].mean()), 1), 0.2, 1.5)
out = im.astype(np.float32) * (1 - soft) + (np.asarray(fill, np.float32) + noise[..., None]) * soft
out = cv2.cvtColor(np.clip(out + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)
Image.fromarray(out).save(a.out, quality=95, subsampling=0, **info)
print(a.out, f'mask {int((mask > 0).sum())}px, grain {grain:.2f}')
