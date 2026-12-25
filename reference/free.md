# Solids placed in space

How to draw a thing that no kind names: a camera, a lock, a stapler, a loudspeaker, a piano's hammer. You say what solids it is made of, how large they are and where they sit; labels, steps, close-ups, the cutaway and the turning work on them by themselves.

### Where things are

Write `"space": "xyz"` in the file. **Every place in it is then `[x, y, z]`: x to the right, y up, z toward the reader**, as you look at the finished page.

- Units are your choice; make the whole thing 10 to 30 long. Take the sizes of the real one and keep its shares.
- **Put 0 where the thing is cut**: z = 0 is the middle of its depth, and y = 0 and x = 0 a line that much is built round (the middle of a lens, a hinge, a shaft).
- **Write it square to the axes**, seen from the side that a section drawing shows, its way from left to right or from top to bottom: a camera with the lens to the left, a lock with the key coming from the left. **Then turn it as a whole**: the reader stands a little to the left and above; `"seen": "right"` puts them on the other side, `"front"` nearly straight before it (best for a flat cut), `"above"` higher up, and `"seen": 50` walks them 50 degrees round to the right (-50 to the left; `[50, 25]` from higher up).
- **A long thin thing that a hand holds** (a pen, a key) keeps its real length, and slants: `"lean": 25` lifts its right end, -25 its left. **A tall thin one fills the height and not the breadth**: draw long plain stretches (a shaft, a handle, a cord) shorter than in life, leave out what lies beyond the telling parts, and say so.
- Leave `orientation` out.

### Solids

Each shape is `{"type": "solid", "form": ..., "name": ..., "material": ...}` with the sizes of its form:

| form | its sizes | good for |
|---|---|---|
| `box` | `at` (its middle), `size` [x, y, z]; `round` its edges; `wall` makes it hollow, and only then may it be `open` ("up") or have `holes` in its sides | cases, blocks, boards, chips, bars |
| `plan` | `at`, `outline` [[u, v], ...], `depth`; `holes` through it, `round`, `bevel`, `curved`; `wall` makes it hollow, and `open` takes away one of its two flat ends (never its rim) | levers, plates, keys, any case with an outline of its own |
| `turned` | `at`, `profile` [[r, way], ...]; `curved`; drilled `holes` | barrels, knobs, cones, bells, bottles, rollers |
| `rod` | `from`, `to`, `radius` or [at from, at to]; `bore` | pins, shafts, screws, straight pipes |
| `tube` | `path` of points, `radius`; `bore`, `bend` | wires, hoses, bent rods, cords, threads |
| `belt` | `around` [{at, radius, on}, ...], `width` | belts and chains round wheels |
| `lens` | `at`, `radius`, `edge`, `front`, `back` (how far each face bulges) | lenses; below 0 a face is hollow |
| `iris` | `at`, `radius`, `opening`, `blades` | the overlapping blades that narrow a lens |
| `spring` | `from`, `to`, `radius`, `turns`, `wire`; `ends` | coil springs, in any direction |
| `ball` | `at`, `radius` or [x, y, z] | balls, eggs, drops, rubber feet |
| `gear` | `at`, `teeth`, `radius`, `depth`; `bore` | toothed wheels |
| `crown` | the same; `both` | a wheel with teeth on its face, or on both faces |
| `worm` | `from`, `to`, `radius`, `turns` | the screw that drives a wheel |
| `spiral` | `at`, `inner`, `radius`, `turns`, `depth`; `ends` | a clock spring, wound tighter and looser |
| `pins` | `at`, `radius`, `tall`, `wire`, `rows`, `step`; `tune` | the pins of a music box's drum |
| `figures` | `at`, `text`, `size`; `radius` or `step`; `marks` | numbers and capital letters on a face, a scale |

- **`toward`** says which way a solid points: `right`, `left`, `up`, `down`, `front`, `back`, or a direction [x, y, z]. Without it a plan, a box, a wheel and a spiral face the reader, a turned shape stands up, a lens looks to the left.
- **An outline is drawn across `toward`**, in the two other directions: `[x, y]` for a plan toward the front or the back (a lever seen from the side), `[z, y]` toward right or left (the outline of a case seen from its end), `[x, z]` toward up or down (a base seen from above). It starts from `at`. A corner may be an arc: `["arc", u, v, radius, from, to]`, degrees, 0 up, 90 right.
- **`spin`** turns a solid about its `toward`, in degrees, anticlockwise when `toward` points at you. A bar that slants up to the right, seen from the side: `"form": "box", "spin": 30`.
- **`repeat`** draws a solid many times: `{"count": 5, "step": [2, 0, 0]}` is a row, `{"count": 8, "round": "right", "about": [0, 0, 0]}` a ring round a line through `about`, a list of two a grid. `{"scatter": 40, "in": [10, 0.4, 10], "round": "up"}` strews them about in a round pool of that size (without `round` a box; `"tumbled": true` turns each its own way): bubbles, beans, gravel. **`mirror`: "z"** draws it again on the other side of z = 0: write one side wall and get both.
- Like pieces of one part that no `repeat` makes (bubbles of three sizes) **may share one `name`**: a label or a close-up then means them all.
- A hollow case is a `box` or a `plan` with `wall`, never six plates. A hole for a lens, a slot, a mouth for a pipe is one of its `holes`, given by its place in space. `wall` is less than `round`.
- **A hole drilled through a solid** (a lock's pin chambers, a cross bore) goes from one point to another, through any `turned`, `rod`, `ball`, solid `box` or `plan`: `"holes": [{"from": [3, 0, 0], "to": [3, 8, 0], "radius": 0.75, "repeat": {"count": 5, "step": [2, 0, 0]}}]`. `size` [wide, high] in place of `radius` makes it square (a keyway). Begin it outside the solid where it is open; end it inside where it is blind. Each solid that the hole runs through names it.
- **A window or a glazed door**: a hole in the front, and behind it a pane, a `box` 0.1 thick, a little larger than the hole, in `glass`, `"with"` the same cut as the wall.
- Materials are the page's roles (listed after the text). On large flat faces choose `graphite`, `enamel` (white paint) or a plastic: `polished` and `chrome` are for small and round things; `steel` is a plain grey for keys, blades and levers.

### Cut it open

Name a box of space that is taken away, and let every solid that hides the inside name it:

```json
{"cut": {"boxes": {"case": {"front": 0}}},
 "parts": [{"id": "case", "name": "Case", "shapes": [
  {"type": "solid", "form": "box", "name": "shell", "at": [0, 0, 0], "size": [7, 9, 14], "wall": 0.4, "round": 0.8, "cut": "case", "material": "black"}]}]}
```

- **`{"front": 0}`** takes away all that lies before z = 0: the flat section of a textbook. The outline of the thing stays whole, and that is what it is known by. Begin with this one.
- `{"from": [x, y, z], "to": [x, y, z]}` takes a box: a corner, or a window that leaves the skin round it. Take the corner away on the side where the reader stands, the left, or write `"seen": "right"`.
- Cut the case, the barrel, the housing. Leave whole what works inside: levers, pins, springs, wheels. A second box a little further back or forward (`"front": 0.6`) gives an inner wall its own edge.
- A small piece on a wall that is cut away (a button on the near side) says `"with": "case"` and goes with it; of a `repeat` only the copies that the box reaches.
- **An open thing** (a beater, a pair of scales, a bicycle's hub) has no case to open. Cut what is solid in it and hides something: the vessel it works in, a gear's housing, a hollow handle, one wheel's rim. The cut has to show something new. Never invent a case.
- A cut stays where it is while the part turns.

### Held together

Every solid touches another, down to the one that carries all; the build measures it, closed and cut, and says how far apart two pieces are and which way. So give the thing what really holds it: a pin through both walls, a rail behind the slide, posts under the board. Let two pieces that belong together overlap a little (0.05); but a ring round a barrel that is cut only touches it, or it shows through the cut face. What really lies loose (paper in a stapler) says so: `"loose": "the paper lies in it"`; it does not count in `likeness.size`. `"shift": [2, 0, 0]` in a part moves all of it over, its hinge too.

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
- **A spring that is pressed, a link between two levers**: write the `spring` or `rod` as it is at rest, in a part that does not move (and does not ride), with `"ends": {"to": "lever"}`, or `from`, or both. That end goes with the lever, the other stays; a spring's turns close up and open.
- **Write all parts as they stand at one and the same moment**, the one where every place is 0: the crank up, the rod on its pin, the piston at the top.
- **To and fro**: `{"sways": 1, "swing": 6, "hinge": {...}}` is a pendulum: once a round, 6 degrees to each side of where you wrote it. `{"sways": 3, "slide": [0.4, 0, 0]}` shakes three times.
- **When the round begins again** a part may jump from 1 to 0. What must not be seen to jump ends where it began; or it fades: `"fade": [[0.8, 1], [0.95, 0], [1, 0]]` ([moment, how much shows]) is gone by 0.95 and there again at 0. What builds up (foam, frost) fades in: `[[0, 0.1], [0.7, 1]]`.
- `"on": true` beside a `swing` with a `when` lets a wheel go on from where it stands, round after round.
- **Pieces that go together are one part**, also when they look like two.
- A step shows its stretch of the clock with `"play": [0.25, 0.45]`, over and over, or rests at one moment with `"play": 0.6`. Without `play` the clock runs on.
- **What a hand sets** (a key, a handle, a lever) gets a slider with two to four named stops:

```json
{"motion": {"play": {"seconds": 6}, "position": {"name": "Handle", "stops": ["Up", "Half", "Down"], "opens": "Up"}, "gauges": [{"name": "Tilt", "of": "handle"}]}}
```

  Names alone lie evenly along the way of the part that moves; several motions in a row need moments: `[["Out", 0], ["In", 0.3], ["Turned", 0.5]]`. A step's `play` moves the knob too; a hand on it stops the playing. A gauge reads a swing in degrees, or has `words`, one for each stop. The first close-up needs a caption that is true at every stop.
- What runs faster and slower has a `drive`; parts follow it with `"by": "drive"`.
- `py scripts/look.py subject.html --play 0.34` (`--step 3`, `--position Half`) shows one instant, large. Does it go the right way?

### What drives what

**Move only the part that begins the motion. What it drives says so, and the build works out how far, which way and when.**

| it is driven by | write in its `move` | the build |
|---|---|---|
| **teeth** | `{"meshes": "great"}`, the part whose wheel touches one of its own | finds the pair, takes speed and direction from the teeth, sets them into the gaps; says where to put a wheel that does not meet |
| **a belt or a chain** | `{"belt": "drive-belt"}`, the solid | takes the speed from the radii |
| **another wheel, not shown how** | `{"follows": "minute", "ratio": 0.0833}` | turns it so many times as fast, below 0 the other way; about the same line, or its own `hinge` |
| **a rack; a drum with a cord** | `{"follows": "rack", "radius": 2, "hinge": {...}}`; `{"follows": "drum", "slide": [0, -4, 0]}` | rolls the wheel along; lets it down 4 for each turn |
| **a crank through a rod** | `{"pinned": "con-rod", "slide": [0, 1, 0]}`, or `"hinge"` for a rocker | keeps the rod as long as it is, and moves the piston or the rocker to where its end must be |
| **the outline it lies on** | `{"rests": "cam", "slide": [0, 2, 0]}`, or `"swing": 20` with a `hinge` | lifts it only as far as the other pushes it, 2 at most |
| **a part that goes to and fro** | `{"steps": "anchor", "teeth": 15, "hinge": {...}}` | lets it on half a tooth at each swing; with `"stroke": "out"` a whole tooth on the way out (a ratchet) |

- **A train of wheels**: each part is one shaft with its wheel and its pinion, and `meshes` with the one before. Radii go as the teeth: 48 teeth on 2.4, 8 on 0.4, and the shafts 2.8 apart.

```json
{"parts": [
 {"id": "anchor", "move": {"sways": 1, "swing": 6, "hinge": {"at": [0, 9, 0], "toward": "front"}}},
 {"id": "escape", "move": {"steps": "anchor", "teeth": 15, "hinge": {"at": [0, 7, 0], "toward": "back"}}},
 {"id": "third", "move": {"meshes": "escape"}},
 {"id": "hour-hand", "move": {"follows": "minute-hand", "ratio": 0.0833}}]}
```

- **Round a corner**: a `gear` runs on the face of a `crown` (its shaft points at the crown's middle), or stands beside a `worm`; either may drive. Write them about where they belong: the build says the exact place, and how many `turns` the worm needs.
- **A clock spring** stands in a part that does not move: `"form": "spiral", "ends": {"from": "key", "to": "barrel"}`. The key's shaft winds it tight, the barrel lets it out; the build finds which way it is wound. Both `swing` with a `when`: nothing winds a spring for ever.
- **A drum that plucks**: `pins` in the drum's part, with their `"tune": [0, 4, 2, null, [5, 7]]` (which row each stands in), and one solid for all the teeth of the comb, in a part that stands still:

```json
{"type": "solid", "form": "box", "name": "teeth", "at": [-3, 0, 1.4], "size": [0.5, 0.08, 2.7], "repeat": {"count": 9, "step": [0.7, 0, 0]}, "pluck": {"by": "pins", "swing": 5, "hinge": {"at": [0, 0, 2.7], "toward": "right"}}, "material": "steel"}
```

  Each tooth goes with the pins beside it, at its own moments. `"soft": true` lifts and lets down: hammers, keys, valves.
- **Crank and rod**: the rod stands in a part that does not move, `"form": "rod", "name": "con-rod", "from": [the crank's pin], "to": [the piston's pin], "ends": {"from": "crank", "to": "piston"}`; the crank `turns`, the piston is `pinned`. A rocker with a second rod drives the next one.
- **A follower** is written where it lies when nothing lifts it: a pin at the bottom of its chamber, a pawl in a gap. Pins that ride a key are a part each, `{"rests": "blade", "slide": [0, 3, 0]}`; each driver pin rests on its key pin, each spring has its end on a driver. A part turned out of the way carries nothing: the follower stays as it was.
- **A thread, a cord, a wire that follows**: a `tube` whose points may sit on moving parts: `"path": [[7, 17, 0], {"at": [-10, 12, 4], "on": "lever"}, {"at": [-9, 4, 0], "on": "needle"}, [-9, 0, 0]]`. It is laid anew through them all the time and may grow longer.
- **A belt**: `{"form": "belt", "name": "drive-belt", "toward": "right", "width": 0.5, "around": [{"at": [15, 2, -1], "radius": 0.6, "on": "motor-shaft"}, {"at": [15, 11, 0], "radius": 1.6, "on": "upper-shaft"}]}`, the driving wheel first; it is seen to run.
- A wheel that `turns` and drives a rod, a follower, a comb or a step makes whole turns in a round.

### What glows, browns or melts

A heating wire has the material `hot-wire`; a material that changes says what into: `"materials": {"crumb": {"role": "bread", "becomes": "toast", "by": "crust"}}`. Both follow a quantity from 0 to 1 along the clock, which a page may have without a control:

```json
{"motion": {"play": {"seconds": 10}, "glow": {"by": "hot"}, "quantities": {
 "hot": {"type": "table", "of": "play", "points": [[0.2, 0], [0.3, 1], [0.7, 1], [0.8, 0]]},
 "crust": {"type": "table", "of": "play", "points": [[0.3, 0], [0.7, 1], [0.97, 1], [1, 0]]}}}}
```

### What flows

A flow follows points: `{"id": "light", "kind": "light", "rate": "always", "path": [[-14, 0, 0], [0, 0, 0], [0, 6, 0]], "count": 30}`. Kinds: `light`, `cold` (air), `hot`, `liquid`, `steam`, `electric`, `smoke`, `powder`, `oil`. `rate` is `always`, or a quantity: `{"quantities": {"open": {"type": "table", "of": "play", "points": [[0.5, 0], [0.52, 1], [0.7, 1], [0.72, 0]]}}}` lets light through only while the shutter is open. End a path a little before what it hits.

A **liquid that stands** in a round vessel is a shape of another type, described round the line x = 0, z = 0: `{"type": "contents", "name": "fill", "wall": "in", "from": 0.2, "level": 7, "liquid": "water", "layer": "case"}`, with `"walls": {"in": [[0.2, 2.9], [9, 3]]}`, the vessel's inside as [height y, radius]. The vessel then stands on that line. In a vessel with flat sides it is a `box` in the material `water`.

### The story

One thread that the reader can follow with a finger:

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

`size` is the real thing's [x, y, z] in any unit, with all that you draw but what is `loose` (a spool on its pin counts); the build says what is too tall or too short. Take it from a section drawing or a data sheet, not from memory. `knownBy` names three to eight parts or shapes that must be seen on the opening page.

### Detail

A few large bare solids look like a toy: 40 to 100 pieces, most from a `repeat`, look real. Go over every large surface and ask what the real one has there:

- on the outside: a grip or a rubber band, a dial with notches (a `gear` with many low teeth), buttons, a seam (a thin band 0.05 proud of the wall), feet, a strap lug, screws (a `rod` with a thin slot across it);
- numbers and letters, one solid for a whole dial, `at` on its face (`--table figures`): `{"form": "figures", "at": [0, 0, 3.2], "text": [0, 10, 20, 30, 40, 50], "radius": 4, "size": 0.9, "marks": {"every": 10, "off": 1, "size": 0.6}}`;
- inside: a circuit board with chips and pins (small boxes in a `repeat`), wires (`tube`), screw posts, ribs, springs, bearings (a ring of balls);
- on what turns: teeth, spokes, a hub, a washer on each side.

### Labels and close-ups

- Up to seven labels, one for each part that does something, about seven words after its name. Leave out `slot` and `anchors`: the build finds a point the reader sees. Pieces that need only a name go under `names`, by part and shape. A name points by a `shape` or by `anchors`, not both. If the build finds no room for all labels, the last one becomes a name.
- Give each step a `zone` (its one or two parts) and a close-up with only a caption: `"lens": {"caption": "The mirror on its hinge"}`. The close-up is the drawing itself, seen larger. **The caption begins with the name of a part or shape it shows**; all that it names stays in the circle, other things that stand before it are left out.
- To look at one piece, name the shape: `"lens": {"look": ["hinge-pin"], "caption": "The pin it turns on"}`.

### In this order

1. The brief: thread, `size`, `knownBy`, what moves on what.
2. The large solids only: case, main parts, the cut. Build; look at the picture.
3. What holds and moves them. Build.
4. The story: steps, labels, flows. Build.
5. Detail, ten pieces at a time. Build.
6. The words, boxes, facts and pictures (the other guide), the title last.

**Look at your own page after every one of these**: `py scripts/look.py subject.html` puts the opening page, the shut one and every step into one picture and prints what the page's own check finds, and what to do (it needs Chrome or Edge). It takes one to three minutes: run it in the background if commands are stopped sooner. Then answer the questions it prints, and: which of the five things do I not find?
