# Reading a photo like an editor

Work from a picture you can measure on: `sheet.py read <out> <photo>` (the whole frame with a 0.05 ruler) and
`sheet.py zoom <out> <photo> x0 y0 x1 y1` (a box at full resolution, same ruler). Every box below is read off those.

## 1. Where does the eye go first?
Look at the photo small, or squint. The eye goes to, in order of pull: faces and eyes, the brightest area, the
sharpest area, the highest contrast, warm saturated colour, text, anything cut by the frame edge.
If the first stop is not the subject, that is the problem to solve. Everything else is secondary.
A light source that makes the mood (candles, a glowing lamp, a window behind the couple) is not a distraction, even
when it is the brightest thing. Foreground blur from shooting through leaves, a shoulder or a crowd is style too.

## 2. The faults, in the order to check them
(When the set's README lists its own faults, that list replaces this one; use this page only for how to look.)

1. **Level.** Horizons, door frames, pillars, table edges. A tilt under 0.3 deg is invisible; leave it.
   - Pick a box 20-40px wide (on the 1000px copy `tilt.py` uses, so 2-4% of the frame) around ONE crisp edge, away from
     the frame border, and run `tilt.py`. Act only on TRUST. A short edge gets a looser halves test; a long edge does not.
   - Cross-check on a second edge: two independent edges must agree within 0.3 deg.
   - Keystone is not tilt: if the left and right verticals lean in opposite directions, the camera was tilted up or
     down. Rotating fixes one side and breaks the other; leave it, or average the two only when the owner wants it.
   - A real roll plus lens keystone (left and right verticals lean opposite ways and no two edges agree): trust a
     clean edge nearest the centre, or average one left and one right vertical (the lean cancels, the roll stays).
     A horizontal near the centre beats both.
   - Lens bend and wide-angle lean grow towards the corners. Measure near the centre, and prefer a horizontal near
     the centre of a square-on shot.
   - Paint lines, fabric hems, soft shadows and window frames seen at an angle are not true horizontals. A low
     scatter does not make a soft edge true; disagreeing halves in the verdict is the warning.
2. **Edges.** A half face, a bright lamp, a stray hand, a cut object at the frame edge pulls the eye out.
   - Fix with a small crop that keeps the frame's shape (2:3 stays 2:3). Never crop through joints (wrists, knees,
     ankles).
   - Watermark (default; the set's README may override): the master edit keeps the studio's watermark whole, in
     every crop and in the crop a rotation makes; check the corner after rendering. Extra versions (tight, 4x5,
     16x9, 1x1) may drop it. When a fault sits under the watermark, leave it and say so.
   - A bright object cut by the edge, where a crop costs too much: `local` with negative stops on it
     (for example -1.5 on half a lamp globe).
   - Decor in symmetric pairs (two lamps, two flower stands): removing or cropping one breaks the balance. Leave both.
3. **The face.** Is the main face at least as bright as what's around it? A face in shadow next to a lit
   background loses. Fix: a soft local lift of the face (`local`, +0.2 to +0.7 stop; up to +1.0 when the face is
   clearly lost). Judge it at the size it will be seen: a face that reads at full size can go flat on a phone.
4. **Skin.** A reflection from a coloured wall or cloth can tint skin green, magenta or orange. Fix: `skin`
   (saturation or hue for skin tones only), or `wb` if the whole photo has the cast.
5. **Bright edges.** A large bright area away from the subject (a white sofa, a window, a lit wall) competes with
   the face. Fix: `burn` it, -0.3 to -0.5 stop: an oval `keep` around the people, or a `band` along the edge
   when the bright area is a strip (a ceiling, a floor) so the rest of the wall stays untouched.
   - Check clipping first (zoom on the area): a clipped, pure-white area has no detail to darken and goes flat
     grey. Crop it out, or leave it.
6. **Distractions.** A small object (cable, cup, socket, bare bulb) on a clean surface. Fix: `patch` from a clean
   area of the same surface; a box about 1.5x the object covers it in one pass. The mask is a soft ellipse in
   the box, so the corners are not covered.
   - Pick the source along the same light gradient (same distance from the light) and matching the tone of the ring
     around the object, glow included, not the tone of the object's own surface.
   - Look at the render: a soft disc of a different tone means a tone mismatch (choose another source); a hard rim
     means the box is too small (grow it, or add a second patch).
   - A bright object with no clean source of the same tone nearby, or one that is part of the scene's light (a lit
     lamp, a candle glow): darken it with `local` and negative stops instead of patching.
   - A small object with no clean source on a smooth or out-of-focus surround: see "Heal or not" below.
   - Leave anything that would need inventing detail (a person, a pattern, a sharp carpet).
     Put it on the "needs a tool we don't have" list, apart from the photos left as is.

## Heal or not
For an object that needs more than a patch can hide, choose in this order and stop at the first that fits:
1. **Patch**: a clean source of the same tone and light nearby (`patch`).
2. **Local darken**: the object is part of the scene's light (a lit lamp, a candle glow), or no clean source exists
   and a darker version is acceptable (`local`, negative stops).
3. **Heal** (`heal.py`): the surround is smooth or out of focus (a wall, bokeh, sky, a plain floor) and the object is
   small. Mask the object plus its halo or shadow; check the mask with `--show-mask` first.
4. **Skip and flag**: a sharp pattern, a carpet, text, people, or anything wider than about 10% of the frame. Rebuilding
   detail is invention. List it under "needs a tool we don't have".

Options, as the surround asks for them:
- `--edge x0,y0,x1,y1`: a straight edge (a sofa top, a skirting board) runs through the hole. Measure two points on it
  at zoom; each side is then filled only from its own side. `--edge-band PX` copies the edge's own profile across.
- `--smooth PX`: a big hole in bokeh; no streaks, no texture.
- `--haze SIGMA`: a translucent cast (an out-of-focus thing in front of the lens): the cast is subtracted and the detail
  stays. It can darken the area; look for that. Add `--haze-l` only if lightness is off too.
- `--grow PX` widens the mask for halos; `--scale 1` for thin objects on fine texture.

What to expect: a bulb or a socket and cable on a blurred or plain wall heal cleanly. A head behind a sofa top heals
with `--edge` and `--smooth` but can leave a soft flat patch at 100% while being invisible at phone size. A cable on a
tiled floor leaves smears: skip it, or say it is clean at phone size only.

Always look at the result at 100% (`sheet.py zoom`) AND at phone size (about 400px wide), and say which sizes the heal
is clean at ("clean at both", "clean at phone size, soft patch at 100%"). A heal clean at neither is rejected.

## 3. Decide
- One or two fixes per photo is normal; four means you are fighting the photo, so stop.
- A fix that needs a heavy crop, cuts hands or loses the shape is worse than the fault: leave it and say why.
- A strong moment may earn an extra version: black and white (`versions.bw`) when the emotion carries more than
  the colour, a tight crop when a detail (hands, rings, a tear) is the story. Extra crops are compose mode.
- Look at every candidate twice: at full size for faults, and at phone size (about 400px wide) for what a guest
  will actually see.
- After rendering, look again from step 1. The eye should now go to the subject first.
- A photo left as is still gets a spec with a "why": "level, edges clean, face lit" is an answer.
