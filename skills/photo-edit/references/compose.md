# Composing an extra crop version

Compose mode makes extra crops of a photo (tight, 4x5, 16x9, 1x1). The master edit never gets these guides: the
master keeps the photographer's frame and its shape, and is only fixed. A crop is a new picture, so it is composed.
The moment still wins: a centred, "wrong" frame with a real tear beats a perfect grid with a blank face.

## Procedure, per version
1. **Pick the aspect** from the use: 4x5 for Instagram, 16x9 for screens, 1x1 for grids, tight for a detail
   (hands, rings, a tear); tight defaults to the master's aspect (2:3) unless asked otherwise. A crop box in fractions of the master must have that shape in pixels:
   width_fraction x master_width / (height_fraction x master_height) = the aspect.
2. **Place the subject.** Find the eyes (or the face, or the one point the story is about) with `sheet.py zoom`.
   - Put the eyes on a third line (about 1/3 from the top for a portrait), or on a phi line (0.382 / 0.618), which
     sits a little closer to the centre. Pick the one the shape of the frame suits.
   - A formal, symmetric subject (a stage, a doorway, a couple dead centre on a sofa) goes in the centre, and the
     crop is symmetric around it.
   - Two faces: the line between the eyes, or the space between the faces, takes the place.
3. **Space around.** Headroom: a little above the head, not a gap and not a trimmed crown. Lead room: more space on the
   side the person looks or moves towards than behind them.
4. **Cut-line check.** No cut at a wrist, elbow, knee, ankle or chin. Cut mid-limb, or include the whole.
   Holding hands or a touch must stay inside the frame.
5. **Clean edges.** Nothing half in at the border: a half face, a lamp, a hand, a bright strip. Move the box a
   few percent, or shrink it, until the borders are quiet. Watermark: default, the set's README may override: the master keeps it whole, and these extra versions may drop it.
6. **Render the overlay and look:** `sheet.py overlay <out> <photo> --crop x0 y0 x1 y1 --guides thirds,phi,spiral`
   (the crop is fractions of the full photo; the picture shows the box on the frame beside the cropped result).
   Do the eyes sit on a line or at the spiral's end? Is the cut-line check clean? Then write the box into the spec
   `versions` (fractions of the master) and hand the overlay over with the crop.

## Guides
- **Thirds**: eyes or the face on a line or crossing. The default.
- **Phi grid** (0.382 / 0.618): the same idea, lines nearer the centre. The spiral leads the eye to one point, the
  tight end of the spiral: put the face or the eyes there.
- **Diagonals**: for a subject that runs corner to corner (an aisle, a gown's train, a line of people).
- **Centre**: symmetric subjects, as above.

## When the guides give way
- The moment: a glance, a laugh or a hand that is off the line but is the point. Keep it, whatever the grid says.
- A cut line or a clean edge forces the box off the grid: the cut line wins, because a cut wrist hurts more than a
  face a few percent off a third.
- Most photos earn no extra version. Across a set, about 1 in 6 earns one (a black and white, a tight crop, a
  1x1 or 16x9); more than that dilutes the strong ones.
- If the set's README says where a version belongs (for example 4x5 cuts made in a separate social-media folder),
  make it there, not next to the originals.
- The shape of the subject (a group, a long gown) does not fit the aspect: pick another aspect, or make no version.
- A version would throw away more than about a quarter of the frame to reach its aspect: skip it and say so;
  context and resolution are worth more than one more version.
