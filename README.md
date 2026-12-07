# pro-photo-edit

A Claude Code skill (it also works in other agents that read `SKILL.md` skills) that edits photos the way a
professional photo editor does.

The photographer already made the photo. The skill's job is to find what pulls the eye away from the people
and the moment, and fix only that. Most good photos need nothing, and the skill says so.

```
you: "make day 2 look better"
 1. reads the folder's own rules (README or .photo-edit.md)
 2. triages the set on thumbnail sheets
 3. reads each candidate: where does the eye go first? then level, edges, face, skin, bright edges, distractions
 4. measures a tilt instead of guessing (TRUST / DON'T TRUST verdict)
 5. writes each fix as a small JSON recipe with its reason
 6. renders 1000px previews and looks again
 7. heals what a patch cannot hide (a bulb, a socket and cable on a smooth wall) with OpenCV, checked at 100% and phone size
 8. hands you a before/after sheet, the photos left as is (with reasons), and anything that needs a tool you lack
 9. renders full size, EXIF kept, only after you approve
```

Originals are never touched. Every edit is a recipe, so it can be redone, changed or undone.

## Two modes

- **Fix** (default): only real faults: tilt of 0.3 deg or more, a half face or a lamp at the frame edge, a face
  lost in shadow, a skin colour cast, a bright edge competing with the subject, a small object to paint out.
- **Compose**: extra crop versions (tight, 4x5 for Instagram, 16x9, 1x1) placed with the rule of thirds, the
  golden ratio, headroom and lead room, and a cut-line check (never at a wrist, elbow, knee, ankle or chin). Each
  version comes with an overlay picture of its guides.

The principles behind both, from moment and composition to light, colour and output, are in
`skills/photo-edit/references/principles.md`.

## Install

Any agent that supports skills:

```
npx skills add girazan/pro-photo-edit
```

Claude Code, as a plugin:

```
/plugin marketplace add girazan/pro-photo-edit
/plugin install pro-photo-edit@pro-photo-edit
```

## Needs

Python 3 and Pillow (`pip install pillow`). That covers every step of both modes.

`heal.py` additionally needs OpenCV and numpy (install steps for a venv and for NixOS: `skills/photo-edit/references/tools.md`).

Optional tools add more: G'MIC (film looks, LUTs, denoise), darktable-cli (one grade across a set, RAW files),
OpenCV (inpainting), Real-ESRGAN (upscaling), exiftool (metadata). Run
`python3 skills/photo-edit/scripts/doctor.py` to see what you have and the install command for your system.
The skill asks before installing anything and hands you any command that needs admin rights.

## Scripts

| Script | Does |
|---|---|
| `edit.py <photo> <spec.json> <outdir> [--preview] [--suffix NAME]` | renders a recipe: rotate, crop, exposure, white balance, skin, local lift or darken, edge burn (oval or band), patch, versions |
| `heal.py <in> <out> [options] SHAPE...` | inpaints small objects on smooth or out-of-focus surrounds (ellipse, polygon, cable polyline, mask image; `--edge`, `--smooth`, `--haze`); keeps EXIF and ICC; runs after `edit.py`, needs OpenCV |
| `sheet.py grid / ba / zoom / read / overlay` | thumbnail sheets, before/after sheets, zooms with a coordinate ruler, composition guide overlays |
| `tilt.py <photo> h\|v x0 y0 x1 y1 [--debug out.jpg]` | measures one straight edge, both halves, and gives a TRUST verdict |
| `doctor.py` | reports installed and missing tools, never installs |

Tests: `python3 -m unittest discover -s tests` (standard library and Pillow only).

## Licence

MIT
