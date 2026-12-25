# Solids placed in space

How to draw a thing that no kind names: a camera, a lock, a stapler, a loudspeaker, a piano's hammer. You say what solids it is made of, how large they are and where they sit; labels, steps, close-ups, the cutaway and the turning work on them by themselves.

### Where things are

Write `"space": "xyz"` in the file. **Every place in it is then `[x, y, z]`: x to the right, y up, z toward the reader**, as you look at the finished page. There are no angles to work out and nothing to turn into anything else.

- Units are your choice; make the whole thing 10 to 30 long. Take the sizes of the real one and keep its shares.
- **Put 0 where the thing is cut**: z = 0 is the middle of its depth, and y = 0 and x = 0 a line that much is built round (the middle of a lens, a hinge, a shaft). Then left and right, front and back mirror each other in the numbers.
- **Choose the side that shows how it works**, the one a section drawing shows, and let the way things go run from left to right or from top to bottom: a camera from its side with the lens to the left, a stapler from its side, a lock with the key coming from the left. The reader stands a little to the left and above, and can turn the thing. `"seen": "right"` puts them on the other side, `"front"` nearly straight before it (a flat cut then shows best), `"above"` higher up.
- **A long thin thing** (a pen, a key, a flute) keeps its real length, and fills the page by slanting: `"lean": 25` lifts its right end, -25 its left. You go on writing it level. A thing that stands on the ground does not lean.
- Leave `orientation` out: a thing wider than it is tall lies across the page, a taller one stands with its labels on both sides.

### Solids

Each shape is `{"type": "solid", "form": ..., "name": ..., "material": ...}` with the sizes of its form:

| form | its sizes | good for |
|---|---|---|
| `box` | `at` (its middle), `size` [x, y, z]; `round` its edges; `wall` makes it hollow; `open`: "up"; `holes` in a side | cases, blocks, boards, chips, bars |
| `plan` | `at`, `outline` [[u, v], ...], `depth`; `holes`, `round`, `bevel`, `curved`; `wall` and `open` as a box | levers, plates, frames, keys, any case with an outline of its own |
| `turned` | `at`, `profile` [[r, way], ...]; `curved` | barrels, knobs, cones, bells, bottles, rollers |
| `rod` | `from`, `to`, `radius` or [at from, at to]; `bore` | pins, shafts, screws, straight pipes |
| `tube` | `path` of points, `radius`; `bore`, `bend` | wires, hoses, bent rods, cords |
| `lens` | `at`, `radius`, `edge`, `front`, `back` (how far each face bulges) | lenses: real ones in a row differ in width and bulge, some are hollow (below 0) |
| `iris` | `at`, `radius`, `opening`, `blades` | the overlapping blades that narrow a lens |
| `spring` | `from`, `to`, `radius`, `turns`, `wire`; `ends` | coil springs, in any direction |
| `ball` | `at`, `radius` or [x, y, z] | balls, eggs, drops, rubber feet |
| `gear` | `at`, `teeth`, `radius`, `depth`; `bore` | toothed wheels |

- **`toward`** says which way a solid points: `right`, `left`, `up`, `down`, `front`, `back`, or a direction [x, y, z]. It is the way the depth of a `plan`, the axis of a `turned`, the face of a `lens` runs. Without it a plan, a box and a gear face the reader, a turned shape stands up, a lens looks to the left.
- **An outline is drawn across `toward`**, in the two other directions: `[x, y]` for a plan toward the front or the back (a lever seen from the side), `[z, y]` toward right or left (the outline of a case seen from its end), `[x, z]` toward up or down (a base seen from above). It starts from `at`. A corner may be an arc: `["arc", u, v, radius, from, to]`, degrees, 0 up, 90 right.
- **`spin`** turns a solid about its `toward`, in degrees, anticlockwise as you see it when `toward` points at you. A bar that slants up to the right, seen from the side: `"form": "box", "spin": 30`.
- **`repeat`** draws a solid many times: `{"count": 5, "step": [2, 0, 0]}` is a row, `{"count": 8, "round": "right", "about": [0, 0, 0]}` a ring round a line through `about`, a list of two a grid. **`mirror`: "z"** draws it again on the other side of z = 0: write one side wall and get both.
- A hollow case is a `box` or a `plan` with `wall`, never six plates. A hole for a lens, a slot for a card, a mouth for a pipe is one of its `holes`, given by its place in space.
- Materials are the page's roles: `black`, `graphite`, `leather`, `chrome`, `circuit-board`, `metal-brushed`, `polished`, `brass`, `copper`, `shaft-light`, `casing`, `rubber`, `glass`, `plastic-red`, `plastic-white`, `wood`, `ceramic`, `enamel` (a white painted cabinet) and the others in the guide's list. On large flat faces choose `graphite`, `enamel` or a plastic: `polished` and `chrome` are for small and round things.

### Cut it open

Name a box of space that is taken away, and let every solid that hides the inside name it:

```json
{"cut": {"boxes": {"case": {"front": 0}}},
 "parts": [{"id": "case", "name": "Case", "shapes": [
  {"type": "solid", "form": "box", "name": "shell", "at": [0, 0, 0], "size": [7, 9, 14], "wall": 0.4, "round": 0.8, "cut": "case", "material": "black"}]}]}
```

- **`{"front": 0}`** takes away all that lies before z = 0: the flat section of a textbook. The outline of the thing stays whole, and that is what it is known by. Begin with this one.
- `{"from": [x, y, z], "to": [x, y, z]}` takes a box: a corner, or a window that leaves the skin round it. Take the corner away on the side where the reader stands, the left, or write `"seen": "right"`.
- Cut the case, the barrel, the housing. Leave whole what works inside: levers, pins, springs, wheels, lenses where the whole glass is worth seeing. A lens may be cut as well: its bulge then shows.
- A second box a little further back or forward (`"front": 0.6`) gives an inner wall its own edge, so that the drawing opens in steps.
- A small piece on a wall that is cut away (a button on the near side) says `"with": "case"` and goes with it.

### Held together

Every solid touches another, down to the one that carries all; the build measures it, closed and cut, and says how far apart two pieces are and which way. So give the thing what really holds it: a pin through both walls, a rail behind the slide, posts under the board. Let two pieces that belong together overlap a little (0.05), not just meet. A thing that really lies loose (paper in a stapler) says so: `"loose": "the paper lies in it"`.

What stands before z = 0 needs something behind z = 0 to hold it, for its wall is gone: run pins and rails from the far wall forward.

### What moves

A part `move`s as one piece. Say how far, about what, and when:

```json
{"motion": {"play": {"seconds": 6}},
 "parts": [
  {"id": "mirror", "name": "Mirror", "move": {"when": [[0.3, 0], [0.4, 1], [0.7, 1], [0.8, 0]], "swing": 45, "hinge": {"at": [2, 3, 0], "toward": "back"}}, "shapes": ["..."]},
  {"id": "curtain", "name": "Shutter", "move": {"when": [[0.45, 0], [0.5, 1], [0.65, 1], [0.7, 0]], "slide": [0, 4, 0]}, "shapes": ["..."]}]}
```

- **`play`** is a clock that goes round from 0 to 1 again and again. **`when`** lists [moment, place]: 0 is the part as you wrote it, 1 is moved, and no place lies beyond them; between two moments it goes evenly. A third word says otherwise: `[0.34, 1, "faster"]` speeds up on the way there (a hammer, a trap), `"slower"` comes to a gentle stop, `"soft"` does both. What happens first gets the earlier moments: write the order down before the numbers.
- **`swing`** turns it about a `hinge` (a point of the line, and the way the line points). With `"toward": "front"` it turns anticlockwise as the reader sees it; with `"back"`, or a number below 0, clockwise. **`slide`** shifts it by [x, y, z]. Both may be given.
- **Round and round** (a drum, a wheel, a fan): `{"turns": 0.5, "hinge": {...}}`, half a turn a second, below 0 the other way. With a `when` its places are shares of that speed, from -1 to 1: a drum that tumbles one way, then the other, then spins fast.
- **Two motions of one part** are a list, each with its own `when`: a cam that is pushed to and fro and turns one way, a key that goes in and then turns. All slides add up; a hinge goes along with its part. A wheel with 6 like teeth may end its round a sixth of a turn (60) further: it looks as it began.
- **A part carried by another** says `"rides": "lever"`: it goes wherever that part goes, and its own `move` comes on top, written as if the lever stood still. A jack on a lever, clothes in a drum, a ball in a pen's tip.
- **A spring that is pressed, a link between two levers**: write the `spring` or `rod` as it is at rest, in a part that does not move, with `"ends": {"to": "lever"}`, or `from`, or both. That end goes with the lever, the other stays; a spring's turns close up and open. The build says when a stiff rod would have to stretch: then the two parts do not go together.
- To and fro all the time (a cone, a blade): `"when": [[0, 0], [0.25, 1], [0.5, 0], [0.75, 1], [1, 0]]`.
- **Pieces that go together are one part**, also when they look like two; two parts that swing about one hinge name the same `hinge` and their own `when`.
- A step shows its stretch of the clock with `"play": [0.25, 0.45]`, over and over, or rests at one moment with `"play": 0.6`. Without `play` the clock runs on.
- **A control only where a hand has one** (a button, a key, a lever). Then `motion` has a `drive`, and a part follows it with `"by": "drive"`, or with `"by": "drive"` and a `when` along its way from 0 to 1. A page without one needs no `drive`, no gauges and no quantities.
- Look at the moments that matter: `py scripts/look.py subject.html --play 0.34` (and `--step 3`) shows one instant, large. Does it go the right way?

### What flows

A flow follows points: `{"id": "light", "kind": "light", "rate": "always", "path": [[-14, 0, 0], [0, 0, 0], [0, 6, 0]], "count": 30}`. Kinds: `light`, `cold` (air), `hot`, `liquid`, `steam`, `electric`, `smoke`, `powder`, `oil`. Two or three thin flows of light from different heights of the lens that meet in one point show more than one broad one. `rate` is `always`, or a quantity: `{"quantities": {"open": {"type": "table", "of": "play", "points": [[0.5, 0], [0.52, 1], [0.7, 1], [0.72, 0]]}}}` lets light through only while the shutter is open. End a path a little before what it hits.

A **liquid that stands** in a round vessel is a shape of another type, described round the line x = 0, z = 0: `{"type": "contents", "name": "fill", "wall": "in", "from": 0.2, "level": 7, "liquid": "water", "layer": "case"}`, with `"walls": {"in": [[0.2, 2.9], [9, 3]]}`, the vessel's inside as [height y, radius]. The vessel then stands on that line. In a vessel with flat sides it is a `box` in the material `water`.

### The story

One thread that the reader can follow with a finger. Choose one of four:

| thread | things | the steps |
|---|---|---|
| **a way through** | camera, microscope, loudspeaker, filter | what comes in; each thing that changes it; what comes out |
| **one action** | stapler, lock, pen, switch | at rest; the push; the turning point; done; back again |
| **layers** | flask, battery, wall | what is innermost; what holds it; what keeps it in; what closes it |
| **a round** | sewing machine, washing machine | the phases in their order, once round |

Each step shows something the one before did not: a new part, a new moment, or both.

### Likeness

A reader must know the thing before reading a word. Before you write, answer: what are its real width, height and depth? By which five things would a child know it from outside? Write them down in the file:

```json
{"likeness": {"size": [13, 10, 14], "knownBy": ["barrel", "hump", "button", "front-lens"]}}
```

`size` is the real thing's [x, y, z] in any unit, seen as you draw it; the build compares the shares and says what is too tall or too short. `knownBy` names three to eight parts or shapes that must be seen on the opening page. Sizes from memory are often wrong: take them from a section drawing or a data sheet.

### Detail

A few large bare solids look like a toy. The finished examples have 40 to 100 pieces; most of them come from a `repeat`. Go over every large surface and ask what the real one has there:

- on the outside: a grip or a rubber band, a dial with notches (a `gear` with many low teeth), buttons, a seam (a thin band 0.05 proud of the wall), feet, a strap lug, screws (a `rod` with a thin slot across it);
- inside: a circuit board with chips and pins (small boxes in a `repeat`), wires (`tube`), screw posts, ribs, springs, bearings (a ring of balls);
- on what turns: teeth, spokes, a hub, a washer on each side.

Real things repeat small pieces and hold every part with others. Draw what holds it, and half the detail is there.

### Labels and close-ups

- Up to seven labels, one for each part that does something, about seven words after its name. Leave out `slot` and `anchors`: the build finds a point the reader sees. Pieces that need only a name go under `names`, by part and shape. A name points by a `shape` or by `anchors`, not both. If the build finds no room for all labels, the last one becomes a name.
- Give each step a `zone` (its one or two parts) and a close-up with only a caption: `"lens": {"caption": "The mirror on its hinge"}`. The close-up is the drawing itself, seen larger from where the reader stands. **The caption begins with the name of a part or shape it shows.** What stands in front of it is left out, and a note names it.
- To look at one piece of a part, name the shape: `"lens": {"look": ["hinge-pin"], "caption": "The pin it turns on"}`. Other pieces of that part may be left out then: name those you want to keep.

### In this order

1. The brief: thread, `size`, `knownBy`, what moves on what.
2. The large solids only: case, main parts, the cut. Build; look at the picture.
3. What holds and moves them. Build.
4. The story: steps, labels, flows. Build.
5. Detail, ten pieces at a time. Build.
6. The words, boxes, facts and pictures (the other guide), the title last.

**Look at your own page after every one of these**: `py scripts/look.py subject.html` puts the opening page, the shut one and every step into one picture and prints what the page's own check finds (it needs Chrome or Edge; without one, go by the build's words). Ask: what would a stranger call it? Which of the five things do I not find? Which large surface is bare? Does each circle show what its caption names, and does its line lead there?
