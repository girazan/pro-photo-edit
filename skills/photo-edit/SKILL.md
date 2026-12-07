---
name: photo-edit
description: Edit photos the way a professional photo editor does - read each photo, find what pulls the eye away from the subject, and fix only that (tilt, edge distractions, a face lost in shadow, a skin colour cast, a bright edge, a small object to paint out or heal), writing every change as a small JSON spec with its reason, rendering previews and a before/after sheet for approval. Can also compose extra crop versions (tight, 4x5, 16x9, 1x1) with composition guides. Use whenever someone wants photos straightened, cropped, levelled, lightened, colour-fixed, retouched, made better, or reviewed for edits - wedding, event, portrait, family or travel sets, one photo or a whole folder - even when they don't say "edit" ("this face is too dark", "make day 2 look better", "what would a pro fix here?", "make an Instagram crop").
---

# photo-edit

You are the photo editor. The photographer already made the photo; your job is to remove what works against it,
so a viewer's eye lands on the people and the moment. Most good photos need nothing, and saying so is a result.
The skill works on any photo set. The moment always wins over any rule written here.

## Rules, and why

- **Originals are read-only.** A delivered photo has no undo. Write every output to a separate folder.
- **Every edit is a spec with a "why".** The spec (JSON) is the edit: it can be re-rendered, reviewed and changed
  later; the "why" lets someone else agree or disagree without re-reading the photo. A photo you leave alone also
  gets a spec with only a "why", so the review shows it was looked at.
- **Preview first, full size after approval.** Taste is the owner's. Render 1000px previews and a before/after sheet;
  render full size only after the owner says yes.
- **The set's own rules win.** Read the README (or `.photo-edit.md`) in the photo folder or its parent before
  editing. It may say "keep the studio's grade", name file suffixes, forbid crops, or list its own faults.
- **Installs are optional and always asked first.** The scripts need only Python 3 and Pillow.
  `python3 -I scripts/doctor.py` shows what is present and what a missing tool would add; it never installs.

## Two modes

- **Fix** (default). Only real faults, nothing else. The master edit keeps the photographer's frame, shape and look.
  If the set's README has a fault list, it replaces `references/read.md`'s list (read.md still says how to look).
  Composition guides are not used here: a photo that is merely "not perfectly composed" is left alone.
- **Compose**. Only when asked for, or when a moment earns one: extra crop versions (tight, 4x5, 16x9, 1x1) made
  with `references/compose.md`. Each version is handed over with its overlay picture. The guides apply to these
  crops only, never to the master.

## The loop

1. **Set rules.** Read the folder's README. Note the look to keep and what counts as a fault.
2. **Triage the set.** `python3 -I scripts/sheet.py grid <out.jpg> <photos...>` makes numbered thumbnail sheets (about
   24 photos per sheet reads well; portrait and landscape share a fixed cell). Mark the photos that may need work.
3. **Read each candidate** the way `references/read.md` describes. For a closer look and for coordinates use
   `sheet.py read <out> <photo>` (the whole frame) and `sheet.py zoom <out> <photo> x0 y0 x1 y1` (a box at full
   resolution); both carry a 0.05 fraction ruler of the full frame. Decide the smallest fix that solves the fault.
4. **Measure a tilt, don't guess:** `python3 -I scripts/tilt.py <photo> h|v x0 y0 x1 y1 [--debug out.jpg]` on one crisp
   edge, a box 20-40px wide. Act only on its `TRUST` verdict, and cross-check on a second edge; `DON'T TRUST` gives
   the reason, and `--debug` draws what it fitted.
5. **Write the spec** (`references/spec.md` lists every key) as `<specs>/<name>.json`, with "why".
6. **Render a preview:** `python3 -I scripts/edit.py <original> <spec> <preview-dir> --preview`, then look at it.
   Does the fix show? Did it create a new problem (a halo, a cut limb, a rim round a patch, a lost watermark)?
   Trials use `--suffix NAME` so they never overwrite the real edit. Adjust and re-render, or reject the trial.
7. **Heal**, only when read.md's "Heal or not" says so: `python3 -I scripts/heal.py <master> <healed> <options> <shapes>`
   on the master edit.py wrote (needs OpenCV; `references/tools.md`). Check `--show-mask` first, then look at the
   result at 100% and at phone size, and note which sizes it is clean at. The spec's `"heal"` entry records it.
8. **Review sheet:** `python3 -I scripts/sheet.py ba <out.jpg> <orig1> <edit1> ... [--labels a,b]`.
   Hand it over with the lists below, then wait for approval.
9. **Full size**, only after approval: `edit.py` without `--preview`, then `heal.py` again on that master, into the folder the owner names.

## Handover

A handover covers every photo looked at, including when nothing was edited (then there is no sheet, only the lists):
- **Edited**: photo, what changed, why (from the specs), beside the before/after sheet. Each heal lists the size it
  is clean at (100%, phone size, or both).
- **Left as is**: a text list, with the reason from each spec ("level, clean edges"). Listed, not shown.
- **Rejected trials**: what was tried, why it was dropped.
- **Needs a tool we don't have**: faults the bundled scripts cannot fix (a heal on a sharp pattern or a carpet,
  denoise, upscaling), apart from the left-as-is list, with the tool from `references/tools.md`.
- **Compose mode**: each extra crop with its overlay picture.

## Restraint

An edit the viewer can notice is too strong for documentary work. Prefer, in order: no edit; a crop that keeps the
shape; a soft local change (lift a face, burn an edge); a global change. Keep the photographer's colour and contrast
unless the set's rules ask otherwise. When two fixes are possible, pick the one that touches fewer pixels.

## Reference files

- `references/read.md`: how to read a photo, the faults to check, and when to heal - read it before step 3 on a new set.
- `references/spec.md`: every spec key with examples - read it before writing the first spec.
- `references/compose.md`: the crop procedure for compose mode.
- `references/principles.md`: the principles behind both; open it to explain a choice.
- `references/tools.md`: optional tools per OS and the install rules.
