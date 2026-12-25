# Organs and joints placed in space

How to draw an organ with an outline of its own (a kidney, a lung, a brain, a tooth) or a joint. You say where its limbs, hollows and inner tissues lie; the build blends them, cuts them open, works out every fine vessel and small unit, and moves what is tied to the bones.

### Where things are

Write `"space": "xyz"`. **Every place in the file is then `[x, y, z]`: x to the right, y up, z toward the reader**, as a section drawing shows it. No angles.

- **z = 0 is the plane of the cut.** Trace what a section drawing shows with x and y, and leave z at 0 for all that should be seen cut through.
- Units are your choice: make the whole 10 to 20 long. Take the shares of the real one.
- Leave `orientation` out: what is taller than wide stands, the other lies across the page. `"seen": "front"` looks nearly straight at the cut; without it the reader stands a little to the left.

### A body

A **`body`** is blended from `limbs`: soft lines with a thickness. One limb with three to five points draws a bean or a lobe; a limb more for each bump that shows.

```json
{"shapes": [
 {"type": "body", "name": "rind-body", "cut": "front", "material": "tissue-dark", "skin": {"thickness": 0.14, "material": "tissue-white"},
  "limbs": [{"path": [[-3, 1.6, 0], [0, 2.4, 0], [3.4, 1.2, 0]], "radius": [[2.6, 2], [3.2, 2.4], [2.4, 1.9]]}],
  "hollows": [{"name": "basin", "part": "way-out", "material": "membrane", "limbs": [{"path": [[0.2, -1.4, 0], [0.2, 1, 0]], "radius": [0.55, 0.95]}]}],
  "inlays": [{"name": "cones", "part": "core", "material": "muscle", "pattern": "lines", "limbs": [{"path": [[-4, 2, 0], [-1.9, 1.45, 0]], "radius": [1.05, 0.25]}]}]}]}
```

- **`radius`**: one number for each point of the path. A pair `[across, deep]` is flat there: across lies in the plane of the drawing, deep runs toward the reader. Give one radius less where it narrows; the line between is soft.
- **`ends`**: `"round"`, or `"cut"` for a flat end (a bone or a vessel that goes on beyond the drawing). Let a hollow run a little past a cut end to leave it open.
- **`hollows`** are rooms and ways: each with limbs of its own, written alike. One that reaches the outside is an opening, one that only bites into it a socket. Its `part` gives it a label and a step.
- **`cut`** names the box of space that opens it: `"cut": {"boxes": {"front": {"front": 0}}}` at the top of the file takes away all before z = 0. Without `cut` a body stays whole.
- **`skin`** and `lining` are thin coats outside and inside, seen on the cut face. **`over`** the name of another body: lies on it and ends where that begins (cartilage on a bone, fat round a gland). It need only be a little fatter than the other there, and swells and moves with it. Several coats all name the innermost body, which lies over none; the thinnest shows on top.
- A pipe with a wall (a duct, a gut, a windpipe) is a body whose hollow follows the same path with a smaller radius.
- A thing that stands *behind* the cut is seen only through a hollow: in solid tissue give it room, a hollow round it.

### A second tissue inside

**`inlays`** are other tissues in the wall, with a clean border where the cut meets them: pyramids in a kidney, white matter in grey, marrow and sponge in a bone, the `pulp` of a tooth, a lens in its bag. They need no hollow, and never stick out of the body.

- By `limbs`, one for each piece: eight pyramids are one inlay of eight limbs, each from its broad end to its tip: `"radius": [1, 0.2]`. Or by **`inset`**: the body's own outline, so much further in (`{"name": "white-matter", "inset": 0.6, "material": "tissue-white"}`). Both together: the limbs, but nowhere nearer the outside than that.
- A close-up of an inlay of many pieces goes to one of them.
- `pattern` is the look of its face: `lines` (fine tubes that run along each limb and meet at its tip), `fibres`, `cords`, `lobes`, `sponge`, `dots`, `plain`. Without it the tissue has its own. A `pattern` on the body itself does the same for the rest.
- Later inlays lie over earlier ones. `part` gives one a label and a step of its own; that part may have an empty `shapes`.

### Small things in number

What an organ does, it does in its smallest pieces. **`units`** strews them over the cut face of a tissue, from a few numbers:

```json
{"shapes": [
 {"type": "units", "name": "knots", "in": "rind-body", "kind": "knots", "count": 26, "size": 0.15, "material": "artery"},
 {"type": "units", "name": "fine-tubes", "in": "rind-body", "kind": "tubes", "from": "knots", "into": "cones", "size": 0.24, "width": 0.06, "material": "fat"}]}
```

| kind | what it draws | good for |
|---|---|---|
| `knots` | little tangles of a fine vessel | the filters of a kidney, islets |
| `tubes` | a tube that winds, runs down `into` an inlay and turns back; `from` the places of other units | tubules, glands of the stomach or the skin |
| `sacs` | bunches of bubbles on a stalk | air sacs of a lung, milk glands |
| `cells` | small fields side by side, a dot in each | lobules of a liver, follicles, bone units |
| `dots` | little balls | grains, cell nests |
| `rods` | fine lines side by side, through a layer from its outer side in; `slant`, `long` | enamel rods, tubules of dentin, fibres that tie a root to its bone |

- `in` names the body (its wall without hollows and inlays) or one inlay. `size` is how far one reaches from its middle: a fiftieth to a twentieth of the organ, larger than in life. Say so in a label.
- **One drawn large explains the rest**: a second `units` with `"at": [[2, 1, 0]]` and four times the size, or a close-up that looks at them: `"look": ["knots", "fine-tubes"]` goes to one of them with its neighbours.

### Vessels, muscles, nerves

- **`vessels`** `on` a body branch over its outside from one trunk; `on` a hollow, over that room's wall; with **`"side": "cut"`** over the cut face, as arteries run inside the wall. `from` is where the trunk enters, `to` lists the ends, or the points that each branch passes. Draw two trees, `artery` and `vein`, side by side.
- A single vessel, a muscle, a nerve, a ligament is a **`tube`** with a list of radii: `{"type": "tube", "path": [...], "radius": [0.4, 0.4, 0.3], "material": "artery"}`. The build draws a `muscle` in bundles with a white tendon where it runs out thin, a `nerve` as cords (`sheath` puts a coat round its beginning). It may have a `cut` too.
- `folds` `on` a hollow line it with ridges (a stomach): `count`, `height`, `material`. A `valve` stands in a way through (`py scripts/start.py --table valve`).
- **What beats or breathes**: limbs take `swells`, a second radius list reached as a quantity goes to 1; hollows too: `"swells": {"by": "breath", "radius": [2.9, 3.6, 2.7]}`. The one clock is `motion.play`, and tables `of` it give each its moment; steps follow it with their own `play`: `"motion": {"play": {"seconds": 6}, "quantities": {"breath": {"type": "table", "of": "play", "points": [[0, 0], [0.45, 1], [1, 0]]}}}`. Units, vessels, inlays and bodies `over` it go along.

<!-- guide: joint -->
### Bones that turn on one another

A joint has one bone that stands still and one that `move`s, and everything between them follows:

```json
{"motion": {"play": {"seconds": 6}},
 "parts": [
  {"id": "lower", "name": "Lower bone", "move": {"when": [[0.08, 0], [0.45, 1, "soft"], [0.6, 1], [0.95, 0, "soft"]], "swing": 130, "hinge": {"at": [0, 0, 0], "toward": "front"}}, "shapes": ["..."]},
  {"id": "straps", "name": "Ligaments", "shapes": [
   {"type": "tube", "name": "side-strap", "path": [[0.1, 0.5, -1.7], [0.1, -3.6, -1.5]], "radius": [0.3, 0.3], "material": "tendon", "tied": {"to": "lower"}}]}]}
```

- **`swing`**: the real range of the joint, in degrees (a knee 130, an elbow 145, a finger's middle joint 100, a hip 120). A little less is no fault where the bones would run into one another. With `"toward": "front"` it turns anticlockwise as you look at it; below 0 the other way: a foot that hangs down swings to the right.
- **Put the hinge at x = 0, y = 0**: the middle of the round end that the other bone glides about. Then the two ends keep touching. The build says when they run into one another, and how far.
- **`play`** is a clock from 0 to 1; `when` lists [moment, place]: 0 as you wrote it, 1 turned all the way. A step shows a stretch of it with `"play": [0.08, 0.5]`, or one moment. 
- **The reader bends the joint by hand** with a slider of two to four named stops, spread evenly along the way of the first bone that moves:

```json
{"motion": {"play": {"seconds": 6}, "position": {"name": "Knee", "stops": ["Straight", "Half", "Bent"], "opens": "Straight"}, "gauges": [{"name": "Bend", "of": "lower"}, {"name": "Thigh muscle", "words": ["short", "longer", "stretched"]}]}}
```

  All that is tied, rides or lies over goes along. The knob moves with what a step plays; a hand on it stops the playing; a step without `play` leaves the joint as it stands. A gauge `of` a part reads its swing in degrees; for a muscle write a word for each stop, never a number. Let the first step's close-up have a caption that is true at every stop. `py scripts/look.py subject.html --position Half` takes its picture.
- **A third bone** (a kneecap) has its own `move` about the same hinge with a smaller `swing`, 0.8 to 0.9 of the other. A bone carried by another (a finger's second joint) says `"rides": "lower"` and adds its own.
- **`tied`**: `{"from": part}` holds the first point of a tube's path, `{"to": part}` its last; an end that is not named stays. Two points: a **straight** ligament between its two ends. Three or more: it **passes the hinge**, as a tendon, a muscle, an artery, the skin. On the outside of the bend it is drawn taut round the joint's round end; on the inside a muscle or a tendon goes straight to where it is fixed, and a muscle grows short and thick; vessels fold softly. Give a muscle its whole length, from its beginning on the one bone to the point on the other that it pulls. `"bend": [0.6, 1]` takes this over by hand: that stretch of its length bends, the rest lies still.
- **A ligament keeps its length**: fix it near the hinge line on one bone. The build measures how long it gets on the way.
- **A band on the near side** (a side ligament) lies before the cut and would go with it. Lay it on the cut face, with a cut of its own a little further forward: `"boxes": {"front": {"front": 0}, "band": {"front": 0.2}}` and `{"type": "tube", "name": "near-strap", "path": [[0.1, 0.4, 0.22], [0.2, -3.9, 0.22]], "radius": [[0.45, 0.2], [0.35, 0.2]], "cut": "band", "loose": "it lies on the cut face", "material": "tendon", "tied": {"to": "lower"}}`. Its z is its depth and a little more; its pale face then crosses the joint. Uncut it looks like a grey bar.
- Tied tubes belong to a part that does not move. Hollows, inlays, vessels and cartilage `over` a moving bone go along with it; put them into its part, or into one that `rides` on it.
- **Room**: draw either bone about three times as long as the joint is wide: a bent limb needs as much room as a straight one, a shorter one is a stump.

### The arm, leg or finger round it

**One `tube` with `"flesh": true` is its whole outside**, from flat end to flat end: skin, fat, and room for all the rest. It bends as one closed skin and bulges over **whatever lies in it**: a kneecap, the elbow's point, a thick muscle.

```json
{"shapes": [{"type": "tube", "name": "leg", "path": [[-0.8, 8.3, 0], [-0.6, 4, 0], [-0.3, 0, 0], [0.7, -3.8, 0], [0.6, -7.9, 0]], "radius": [[3.6, 3.7], [3.3, 3.4], [3, 3.2], [2.9, 3], [2.2, 2.4]], "flesh": true, "cut": "front", "material": "skin", "tied": {"to": "lower"}}]}
```

- Trace a picture of the limb **from the side you draw**: front line and back line give the middle of `path` and the radius across. Points: both ends, the joint, the thickest place on either side; the first two and the last two in line with the bone.
- **Muscles fill it**: draw those that give the limb its form, before and behind both bones.
- What goes on beyond the drawing runs 0.3 past the flat end, with `"ends": ["cut", ...]`.

| limb | from the side |
|---|---|
| knee | thick thigh, kneecap in front; the calf bulges behind, the shin is almost straight |
| elbow | biceps before, triceps and the elbow's point behind; forearm thickest just below the joint |
| finger | even, thicker at the joint; pads on the palm side |
| ankle | leg thinnest just above; heel behind; the path turns forward into the foot |
| shoulder, hip | a round cap of muscle |

What a joint has: two bone ends (a firm shell, `pattern` "sponge" inside, marrow of `fat` in the shaft), `cartilage` `over` each end, a film of `jelly` (never `oil`, which is thick and brown) or the socket's own hollow between them, ligaments at the side and in the middle, the muscle that bends it and the one that stretches it, with their tendons, an artery, a capsule.
<!-- /guide -->
<!-- guide: solid-organ -->
### Which organ, which means

| organ | outside | inside |
|---|---|---|
| kidney | one bent limb, `skin` | cone inlays, a branched hollow, `knots` and `tubes` |
| lung | a limb for each lobe, little `blend` | a branching hollow or `vessels` in `cartilage`, `sacs` |
| liver, spleen, gland | a broad flat limb | `cells`, two or three trees of vessels |
| brain | several limbs, `folds` or grooves by small `blend` | an `inset` inlay for white matter, inner ones by limbs, a hollow |
| tooth, bone | a limb with cut ends or two roots | an `inset` inlay, one of `pulp` or marrow, a nerve and vessels |
| skin, wall of the gut | a flat limb seen from its side | layers as inlays by limbs across it, `tubes`, hairs |
| ear, nose, larynx | the head's tissue as one body | the ways as hollows, small bones as bodies in them |

When something in it turns on something else (small bones, a jaw), give that part a `move` with a `hinge`: `py scripts/start.py --section "Bones that turn"`.
<!-- /guide -->

### Held together

Every piece touches another, closed and cut; the build measures it and says how far apart two are and which way. Let pieces that belong together overlap a little (0.1). What really lies loose says why: `"loose": "..."`.

### What flows

`{"id": "in", "kind": "blood-red", "rate": "always", "path": [[-4, -5, 0.5], [0, 0, 0]], "count": 30, "spread": 0.2}`. Kinds: `blood-red` (fresh), `blood-blue` (used), `cold` (air), `liquid`, `oil` (yellow: urine, bile), `electric` (a nerve). `rate` is `always`, or a quantity. It is seen where nothing solid stands before it: lead it through hollows, or along the front of a vessel.

### Likeness

A reader must know the organ before reading a word. Take a section drawing and write down, before you draw:

```json
{"likeness": {"size": [6, 11, 4], "of": "rind-body", "knownBy": ["rind-body", "cones", "duct", "way-in"]}}
```

`size` is the real one's width, height and depth in any unit, as you draw it: the build compares the shares with those of the piece named in `of`, or of the whole drawing. `knownBy`: three to eight parts or shapes that must be seen on the opening page. Then hold your picture beside the drawing: outline, order of the layers, which way things lead, what is missing.

### True to life

- **Take the section that anatomy books take**, and say in `drawingLabel` which side is seen: a left kidney from the front. Then left and right are fixed for every vessel.
- Red is blood that brings, blue is blood that has been used; keep to it. A thin coat may be drawn thicker than it is, and small pieces larger; an order or a side is never changed.
- Say what is left out, on the page itself: `meta.opening`, the line under the drawing, has room for it ("Left out: skin and nerves."). Never a word about illness unless it is the topic: no advice, no cures.

### Labels and close-ups

- Up to seven labels, one for each part that does something, about seven words after its name. Leave out `slot` and `anchors`. Pieces that need only a name go under `names`, by part and shape.
- A step has a `zone` (its one or two parts) and a close-up with a caption that **begins with the name of what it shows**. `"look": ["knots"]` aims it at shapes by name. The close-up is the drawing itself, seen larger: all that its caption names stays in it, what else stands before them is left out.
- A page has a slider or a control only where a hand could move something.

### In this order

1. The outline: the large bodies, the cut, `size`. Build, look.
2. Hollows, inlays; bones and what ties them. Build, look.
3. Vessels, units, muscles: at least three kinds of fine structure. Build, look.
4. The story: 4 to 6 steps, labels, flows. Build.
5. The words, boxes, facts and pictures (the other guide), the title last.

**`py scripts/look.py subject.html`** after every build puts the shut organ, the opening page and every step into one picture; `--play 0.5` shows one moment of what moves. Ask: what would a stranger call it? Is a large surface bare? Does each circle show what its caption names?
