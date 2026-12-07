# Spec keys

A spec is one JSON object per photo, saved as `<name>.json`. Every key is optional; always add `"why"`.
This page is the docstring of `scripts/edit.py`, which is the source: if they differ, the script wins.

```
Edit one photo from a spec: fix only what the spec names, keep the rest of the photographer's look.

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
Writes <outdir>/NNN-edit.jpg (or NNN-NAME.jpg) and NNN-<version>.jpg.
A master file is written only when the spec fixes something: a spec with only "versions" writes just the versions
(no fix, no -edit file), and a spec with only "why" writes nothing.
```

## The "heal" entry (run by heal.py, not by edit.py)

```
"heal": {"source": "<master.jpg>", "shapes": ["e:0.78,0.23,0.035,0.022"], "options": ["--smooth", "20"], "why": "..."}
```

- `source`: the edited master that edit.py wrote (heal.py works on that frame, after rotate and crop).
- `shapes`: heal.py shape arguments, all in fractions of that frame: `e:cx,cy,rx,ry` ellipse, `p:x,y,x,y,...` polygon,
  `l:t,x,y,x,y,...` polyline `t` thick (fraction of the width, for cables), `m:mask.png` a mask image.
- `options`: the other heal.py flags as separate list items (`--edge`, `--smooth`, `--haze`, `--grow`, `--scale`...);
  `python3 -I scripts/heal.py` documents each.
- `why`: what the object is, what surrounds it, and why a heal and not a patch.

The run, after edit.py and before the review sheet (the interpreter must have OpenCV, see tools.md):

```
python3 -I scripts/heal.py <master.jpg> <healed.jpg> <options...> <shapes...>
python3 -I scripts/heal.py <master.jpg> mask-check.jpg --show-mask mask-check.jpg <shapes...>   # check the hole first
```

edit.py never runs it and ignores the key. Say in the handover which sizes the heal is clean at.

## Examples

```json
{"crop": [0.03, 0.01, 1.0, 0.98], "why": "Drop the half-cut bright lamp at the lower left edge; shape kept 2:3."}
{"rotate": -0.6, "why": "Door frame behind them leans 0.6 deg (tilt.py: TRUST, scatter 0.9px, halves agree)."}
{"local": [{"ellipse": [0.54, 0.31, 0.09, 0.08], "stops": 0.4}], "versions": {"bw": true}, "why": "Her face sits in the shadow of a raised arm, 0.6 stop under the faces around it; the emotional moment earns a black-and-white."}
{"local": [{"ellipse": [0.5, 0.97, 0.12, 0.08], "stops": -1.8}], "why": "Half a lamp globe at the bottom edge; darkened instead of cropped to keep the shape."}
{"burn": {"keep": [0.48, 0.67, 0.30, 0.47], "stops": -0.45}, "why": "A big pale sofa outshines the person on it; edges down so the face is the brightest thing."}
{"burn": {"band": "top", "depth": 0.2, "stops": -0.4}, "why": "Bright ceiling strip across the top; a band burn dims it without touching the wall below."}
{"patch": [{"from": [0.20, 0.12, 0.06, 0.09], "to": [0.31, 0.15]}], "why": "Socket on the clean wall; the from box is clean wall of the same tone, about 1.5x the socket."}
{"patch": [{"from": [0.10, 0.30, 0.06, 0.09], "to": [-0.02, 0.33]}], "why": "Cable cut by the left edge: 'to' reaches past the frame edge so the cable end is covered."}
{"crop": [0.0, 0.0, 1.0, 0.9], "versions": {"4x5": [0.0, 0.05, 0.8, 1.0]}, "why": "Compose mode: an Instagram 4x5 of the couple, guides from compose.md checked on the overlay."}
{"heal": {"source": "photo-edit.jpg", "shapes": ["e:0.78,0.233,0.035,0.022"], "options": [], "why": "Bare bulb with its halo on a smooth out-of-focus wall; one ellipse covers bulb and fringe."}, "why": "Bulb on a blurred wall, no clean source for a patch."}
{"heal": {"source": "photo-edit.jpg", "shapes": ["p:0.18,0.37,0.22,0.37,0.22,0.44,0.18,0.44", "l:0.012,0.2,0.37,0.19,0.36,0.0,0.65"], "options": ["--smooth", "20"], "why": "Socket and its cable on a smooth blurred wall."}, "why": "Socket and cable run down the wall."}
{"why": "Left as is: level, clean edges, face well lit."}
```

A trial render never overwrites the real edit:

```
python3 -I scripts/edit.py photo.jpg spec-b.json trials/ --preview --suffix b      # writes trials/NNN-b.jpg
```
