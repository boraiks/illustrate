# The subject file (format illustrate/1)

One JSON object describes one machine. The runtime draws it; the validator (`scripts/validate.py`, also run by `scripts/build.py`) rejects anything outside this page. Unknown keys are errors. This page is complete on its own: every key, type, range and default is in the tables at the end, each with a short valid snippet. The examples only illustrate. `examples/jet-engine.json` is the canonical worked example: the standard for look and explanation. `examples/water-pump.json` was written the way a new author would write it (no camera nudges, no hand detail, default framing); `examples/hair-dryer.json` shows parts off the axis, a glowing coil and a wire; `examples/blender.json` is upright, with a see-through jar and a swirling drink; `examples/ducted-fan.json` is the smallest.

## Frame and units

- The machine has one main axis. `orientation` says how it is drawn: `horizontal` (the default) lays the axis left to right, as for an engine, a dryer or a pump; `upright` stands it up on a base, as for a blender, a kettle or a mixer, with its own page arrangement (labels in two columns either side, a contact shadow under the base).
- Every point is `[r, s, phi]`: `r` the distance from the axis, `s` the position along it, `phi` the angle round it in degrees. `phi` 0 points at the reader. Horizontal: -90 is up, 90 down. Upright: -90 is left, 90 right; about -28 faces the reader squarely. Angles may be written in any turn; a tube path from 165 to -180 takes the short way round.
- `s` = 0 at one end: for an upright machine its base (s is the height); for a horizontal one the end where things come in, or the front if nothing flows through.
- Units are your choice; keep them consistent. Make the whole machine about 10 to 40 units long; the validator refuses a machine over 500 long or 60 times longer than it is wide (usually one number typed far too large).
- Cut wedges open toward the reader: horizontal about `[-130, 40]` (upper front), upright about `[-85, 30]` (front left).
- Radii: wherever a radius is asked for you may write a number, `{"wall": "name", "add": 0.1}` (the wall's radius at that `s`, plus `add`), or `{"between": ["inner", "outer"], "f": 0.5}`.

## What the build does for you

Leave these out; the build fills them in and prints what it chose:

- **Framing** (`view`): the largest drawing that keeps 16 px clear of every page block in every view (the opening page, the opening page turned to its limits, every step with its camera, cut, flows and red marks), trying centres along the axis and moving the drawing up, down, left or right. It reports how much of the stage the drawing fills and warns below 40%.
- **Label slots**: chosen with the framing so that no leader crosses another or runs through text, and every label keeps 16 px from every block and mark.
- **Automatic detail** (`detail`, on by default): seams and rivet rows on painted metal skins, seams on painted shells, ribs on large casings, bolt circles on flanges, vent slots (pressed into the wall itself) and screws on plastic housings, a rubber grip with screws on plastic plates (handles), clamps on pipes, a lip on a loft's mouth, stripes on turning shafts. Deterministic, never overriding what you wrote. `"detail": "off"` on the file or on one part removes it.
- **Thumbnails**: steps without `thumb` get one drawn from the machine's own silhouette, with the step's parts in yellow and its key mark (air in, a turn, heat, a squeeze, air out).
- **Lens cameras**: a lens asked for in words (`look`) is aimed by the build, and every step's close-up is checked: the step's parts must fill enough of the lens where nothing else covers them.
- **Shape names**: unnamed shapes are called `partid-1`, `partid-2`, ...

## Materials and roles

A material names a `role` and may add `seams`, `ribs`, `rivets`; a shape may also name a role directly. Roles:

- Plastic (moulded, soft highlights): `plastic-red`, `plastic-blue`, `plastic-white`, `plastic-grey`, `plastic-black`, `plastic-yellow`, `plastic-green`, `plastic-light`, `plastic-dark`.
- Paint on metal: `paint`, `paint-cowl`, `paint-inner`, `paint-red`, `paint-blue`, `paint-yellow`, `paint-white`, `paint-green`.
- Metal: `casing`, `housing`, `frame`, `metal-brushed`, `polished`, `drum-light`, `drum-dark`, `shaft-light`, `shaft-light-stripe`, `shaft-dark`, `shaft-dark-stripe`, `fitting-metal`, `bolt`, `bracket`, `pipe`, `pipe-dark`, `pipe-warm`, `copper`, `wire`, `brass`, `fitting-brass`, `clamp-red`, `acoustic-panel`, `marking`.
- Blades: `fan-blade`, `blade-light`, `blade-dark`, `blade-hot`, `blade-warm`, `vane`, `vane-hot`, `vane-light`.
- Hot metal in an engine: `liner`, `disc-warm`, `disc-hot`, `plug` (and the `-hot`, `-warm` blades) warm up inside the `motion.glow` region.
- See-through: `glass` and `plastic-clear` are truly transparent, tinted, brighter at the rim, with a tinted cut face; what is inside shows through them and they hide nothing in a close-up.
- Others: `rubber`, `ceramic`, `wood`, `mica`, `hot-wire`. `hot-wire` is a heating element: it glows red, then orange and yellow, with a haze, as `motion.glow.by` rises, wherever it is, in the drawing and in the lens.

## Shapes

- Bodies: `housing` (give its outside, a thickness and a layer: it comes with a floor, and takes shelves, feet and vents) for every case, base or tank of a machine; `port` (a pipe or boss that grows out of a wall with a rounded joint, opens into it and is cut in half with it) for every inlet, outlet and stub; `stand` (feet shaped to the body, on a plate) under a machine that lies down. Use these before tracing your own.
- Turned shapes: `revolve` (a closed profile turned round the axis, cut by its `layer`), `lathe` (an open profile turned whole), `blades` (rows), `loft` (a hollow shell whose section goes from round to a flat slot; whole unless it names a `layer`).
- Placed pieces: `box`, `cylinder`, `cone`, `sphere` (each may lean with `tilt`, `turn`, `offset`, and turn with a `spool`), `plate` (a flat outline with a thickness: a bracket, a fin), `array` (copies round the axis), `tube`, `ring`, `coil`, `flame`, `spray`.
- Kitchen and household pieces: `knife` (flat blades from a hub, each bent up or down: a blender's blades), `toothed` (a toothed or lobed ring across the axis: a drive coupling), `knob` (with grip notches and a pointer), `spout` (a pouring lip on a rim), `handle` (an oval grip that follows a path: a jug handle). A lid is a `revolve` with a `plate` or small `revolve` on top.
- Contents: `contents` fills a jar or tank up to a wall with a liquid (`water`, `milk`, `juice`, `smoothie`, `soup`, `oil`, `coffee`) and loose `pieces` (`ice`, `fruit`, `berries`, `beans`, `grains`, `nuts`). Its `motion` (`vortex`, `circulate`, `boil`, `drain`, `still`) follows a quantity; pieces get smaller as a `chop` quantity rises; the level can follow a quantity (filling, draining). It shows through glass and moves in the close-ups too.
- Whole or cut: a turned shape is cut by its layer. Every other piece stays whole unless it names `clip` (cut through, with a filled face) or `with` (taken away whole when the cut reaches the wall it sits on: feet, screws, small fittings). Never clip thin pieces that wind round the axis (coils, wires): cut, they fall into short arcs; the validator warns.
- Off the axis: a handle is a `plate` at the `phi` it points to (90 hangs down), its outline drawn in (s, r) as on paper beside the axis; lean the outline to angle it.
- One body: everything must touch the rest of the machine, closed and in every cut. See the next section.
- Out of scope: see "What this skill can and cannot draw today" below.

## Motion, glow and flows

- One control (`drive`), named quantities computed in order, spools that turn with a quantity, gauges in percent. Never invent real figures.
- `glow`: hot metal glows along `s` and `r`; `hot-wire` glows wherever it is. Both follow `glow.by`.
- Flows through a passage ride between two radius tables; flows along a line follow a path (`electric` for a circuit: yellow streaks that run while `rate` is up). A streak that passes through a `loft` takes its section, so a flattened nozzle gives a flat stream.

## The lens

Each step has a close-up in the magnifier. Write only its caption (or nothing): `"lens": {"caption": "The toothed coupling"}`. The build looks at the step's `zone` parts from about fifty directions (round the axis and tilted along it, from the part's own side when it sits off the axis, whole and cut in half), with what wraps round them hidden or cut, at a distance that makes them fill most of the circle, and keeps the view a reader can read best:

- the subject fills a good share of the circle, mostly unobstructed and not cut off;
- it is not seen edge-on (a toothed ring or a knob is looked at from its face, blades from above or from a quarter);
- there is depth and detail in it, and a little of what surrounds it so the reader can place it;
- a housing that is itself the subject (a motor's case, a pump's casing) is cut open to show what it holds;
- cut open, the view may aim at an end of the cut face, where rows of blades and walls show in profile; shapes standing in front of the subject are left out, as in a book's cutaway;
- one row of blades is shown whole with its duct or cowl left out; several rows (a compressor) are shown cut open;
- with a long part named after a compact one (`["turbine", "shaft"]`), the view frames the first;
- see-through parts never hide anything, a liquid is drawn clearer in the lens and its pieces larger;
- a row of blades may run out of the circle, as a detail;
- a turn arrow on a rotor, a swirl in a liquid, or dots along the step's flow are placed on the subject.

The gate also reads the caption and the step's moment, and refuses a close-up when:

- the caption's first word names something the circle does not show: another part, or a feature with no shape of its own ("The plug in the base" while the plug is an unnamed cylinder: name it `"name": "plug"` and `"look": ["plug"]`);
- the caption names stuff no shape draws (food in a jar that holds none);
- the part the caption names covers under 5% of the circle;
- the caption names a flow (air, water, steam) and no flow mark crosses the circle;
- the subject glows, or is a liquid that moves, but at the step's moment its quantity is low or takes more than about 8 s to come up: hold it (`"hold": {"heat": 1}`);
- the caption says a part clicks, snaps or flips and nothing in the circle moves (give the part a `move`);
- two steps in a row show the same picture at the same moment.

It was calibrated on 61 close-ups (every example, and pages written by other authors), each judged by eye; it agrees on 57 (tests/lens_calibration.py).

Every close-up, chosen or written by hand, is then measured by the same gate: share of the circle, unobstructed share, how much is cut off, edge-on, a lone shape with nothing round it, a flat area with no depth. A view that fails is an error stating the measured fact and one fix the build has tried and seen pass (hide a named shape, look at the subject with the part round it, or leave the hand-set camera out).

To steer it: `look` (other parts), `hide`, `recipe` (`section`, `rotor`, `inside`, `whole`), `from`, `zoom`. `{"same": 2}` borrows step 2's close-up. Raw `eye`, `at`, `fov`, `show` remain the escape hatch, measured like the rest. The top-level `lens` picks which step's close-up the opening page and the switched-off page show.

## Moments, events and parts that move

- A step's `hold` sets the scene for its moment: `{"drive": 1, "heat": 0.6}` shows the water warming in step 3 and `{"heat": 1}` boiling in step 4. Held quantities ease to their values in about a second; the reader moving the control releases them.
- `motion.events` change the machine when a quantity passes a value: `{"when": "steam", "above": 0.85, "set": {"drive": 0, "snapped": 1}}`. Setting the drive moves the control as if pressed (the shown step stays); other names must be quantities of type `state`. Entering a step looks at every event afresh, so a step that holds `steam` at 1 shows the kettle switching itself off.
- A part with `move` goes between two positions with a quantity: a switch lever tips (`turn`, about a `pivot`), a disc snaps out (`shift`). Moving parts are made of small pieces (boxes, cylinders, plates, knobs, whole revolves).
- `drive.kind: "switch"` draws an on/off switch instead of a lever (labels: two single words). A thermostat cycles with two events (above and below); a toaster pops with a state and a moving part; a valve opens at a pressure with an event and a `move`.

Labels: leave nchors out and the build finds a point of the part the reader sees in the opening view; see-through parts (glass, clear plastic) never hide an anchor, and a liquid carries its label inside it, next to the cut.

## What a liquid's motion looks like

| motion | the surface | inside |
|---|---|---|
| still | flat | nothing moves |
| vortex | dips in the middle, deeper as `by` rises | specks spiral round |
| circulate | flat | specks rise along the wall and sink in the middle (`reverse`: rise in the middle, as when heated from below) |
| boil | ripples, more as `bubbles` rises | bubbles form on the bottom, rise and grow; steam gathers above the surface |
| drain | falls with `level.by` | as its other motions |
| vortex + circulate | dips | specks circulate and swirl |
| circulate + boil | ripples | specks circulate, bubbles rise (a kettle) |
| vortex + boil | dips and ripples | specks swirl, bubbles rise |

`warm` tints the liquid warmer as its quantity rises. In the close-up, circulation is drawn as two loops in the section, and boiling as a rising track with the bubbles enlarged.

## Placed shapes and the opening state

- `at` is the centre of a box, cylinder, cone, sphere, knob or spout. With `"anchor": "base"` the shape starts at `at` and runs along its own axis (a foot whose top touches the base: `at` at the base's bottom, `axis` axial, a negative length is not needed).
- The page opens running, with the control at `drive.start`; the gauges show their quantities at that setting. Below `drive.off` the machine is off.

## One body

A machine that has been cut open is still one body. The build checks that every solid touches or overlaps the rest of the machine, with the cutaway closed and in every step's cut, and refuses the file when one hangs free; the message gives the gap and the fix.

- What stands still is held by what stands still: a motor's case needs a shelf, a bracket or a floor, not only its own shaft. What turns may keep a small running gap from what carries it.
- Plan the wedge first. Put what the story shows on the outside (a knob, a handle, an outlet) on the wall that stays, or on the edge of the cut. When a `port` lies inside the wedge, the build turns the wedge so that it runs along the pipe and says so in a NOTE: pipe and wall are then cut in one plane, as in a book.
- A pipe that leaves a casing is a `port`, never a `tube` that ends at the wall.
- Small things on a wall that is cut away take `"with": "that layer"`.
- A standing machine's housing has a bottom. `housing` has one by itself; an open tube is refused.
- Two walls never share one surface (the validator warns: they would flicker). Let one end inside the other's wall.
- `"loose": "the lid is shown lifted off"` is only for a thing that really is apart.

## What this skill can and cannot draw today

Kept current each round.

- Draws well: machines built round one axis that something flows through or turns round, lying down (jet and rocket engines, turbines, fans, pumps, motors, hair dryers, drills, heaters) or standing up (blenders, kettles, mixers, coffee grinders, juicers, water heaters); see-through jars and tanks with liquid and loose pieces inside.
- Draws roughly: parts off the axis (handles, feet, knobs, spouts, brackets) as plates, paths and small shapes; flattened nozzles; boxes and housings that are not round (only as plates and boxes).
- Cannot draw: cranks, pistons, gears meshing at an angle, linkages, cams, several parallel shafts, clocks, locks, bicycles, cars, printers, washing machines (a drum on a horizontal axis with water at the bottom), anything soft or living, and motion other than turning round the main axis, liquids moving and pieces carried by them.
- At the edge: say so to the user in one sentence, offer the closest subject it does well (a jet engine instead of a car engine, a ceiling fan instead of a clock), and never fake a shape. The validator warns when a title names something upright drawn lying down, or something out of scope.

## Pictures

The pictures of the two side boxes and the fact card are drawn like the small pictures of the reference books: pen and wash. A firm dark line, a thin colour that leaves the paper white where light falls, and **the thing itself, not the place**: it floats on the page with no room, sky or landscape behind it. Each box and each fact describes its own, `bookPicture`:

```json
{"height": 128, "turn": 40, "tilt": 10, "items": [
 {"prop": "reverserEngine", "at": [0, 0]},
 {"prop": "flowArrow", "color": "blue", "width": 0.56, "points": [[0.28, 2.52, 0.35], [0.42, 3, 0.4], [1.1, 3.22, 0.45], [2.35, 3.1, 0.5]]}],
 "notes": [{"text": "Fan air", "at": [174, 98], "to": [1.35, -0.28, 0.45]}]}
```

You write which props there are and where they stand, in metres; the page draws them in perspective from slightly above and frames them as large as the picture allows. `reference/library.md` lists every prop, and `reference/library-sheet.html` draws them all.

- Every box and every fact has one, and it shows the thing the words are about. One thing, or a tight group that touches or nearly touches, as large as the frame allows. No `set`, `place` or `sky`.
- `at` is `[x, z]` or `[x, height, z]`: x to the right, z toward the reader. Turn things a little (`turn`), so that two sides show.
- `flowArrow` is the books' fat shaded arrow. One colour, one meaning: `blue` for air and cold water, `orange` for hot gas, `red` for a push, a pull or a turn, `yellow` for the way a whole thing travels, `green` for a third stream (waste gas).
- `notes` are a few words in the white of the picture, each with a hairline that the page routes like its own lines. Name what the words under the picture talk about. Open the page with `#check`: it says when a caption lies over the drawing or its line has no clean way.
- A row to compare (kinds side by side, or one thing in two or three states) stands level: all seen from the same side, all at one distance. With `turn` t, a thing d metres along the row stands at `[d cos t, height, -d sin t]`; choose the heights so that their middles line up, and write `"ground": "none"`.
- Things stand on a soft shadow; `"ground": "none"` for things in the air or hung up as a diagram, `patch` for a patch of grass, earth or water under them.
- Leave people out where the picture works without them; hands doing the thing (`sleeveHands`, `handsDown`) say more. A person has joints: choose a `pose`, and send a hand to a point with `right` or `left` (metres from the person's own feet).
- A prop that hangs in the air is refused, and one that would be a few pixels large is warned about.
- What the library lacks is put together with `{"prop": "made", "solids": [...]}` from boxes, cylinders, turned shapes, rods and plates. If that does not give a recognisable thing, choose another fact.
- Flat pieces (`{"piece": ...}`) are only for a step's own `thumb`.

### Strips and rows

The commonest small picture in the reference books is not one picture but a few in a line. A **strip** is one thing drawn two to four times in changing states: cold, hot, snapped. A **row** is two to four kinds side by side. Either is the page's second box (`boxes[1]`), and only that one: it needs width, so it takes a wide place at the foot of the page, right of the steps, and the steps, their caption and the play controls move into the space on its left. The rest of the page keeps its places. A page still has two boxes.

A strip describes the thing once, as it is in the first frame, and then only what differs:

```json
{"title": "Why the disc clicks", "kind": "strip", "numbered": true,
 "bookPicture": {"height": 98, "turn": -10, "tilt": 11, "ground": "none", "items": [
  {"id": "disc", "prop": "snapDisc", "bend": -1}, {"id": "contacts", "prop": "contacts", "at": [0, 0.0133, 0]}]},
 "frames": [
  {"caption": "**Cold:** two metals joined in one dome."},
  {"caption": "**Hotter:** one metal grows more, straining it.", "change": {"disc": {"bend": -0.72, "hot": 0.75}}, "step": 5},
  {"caption": "**Snap!** It flips, like an umbrella in the wind.", "change": {"disc": {"bend": 1, "hot": 1}, "contacts": {"open": 1}},
   "add": [{"prop": "flowArrow", "color": "red", "width": 0.006, "points": [[-0.0075, 0.0105, 0.006], [-0.0075, 0.0185, 0.006]]}], "step": 6}],
 "sources": [{"name": "...", "url": "https://...", "quote": "..."}]}
```

- All frames share one view and one framing, worked out over all of them together, so that only what changes moves. `turn`, `tilt`, `height` and the rest of the view stand in `bookPicture`, never in a frame.
- `change` sets keys of a prop that has an `id` (a part bent, opened, filled, moved, turned, coloured); `add` and `remove` bring things in and take them away. Two neighbouring frames that draw the same picture are refused, and so is a prop that turns into another one: that is a row.
- Props made for changing are in `reference/library.md`, Things with states. `{"prop": "machine"}` is the page's own machine, cut open as on the opening page: white, with only the parts named in `paint` in colour. `fill` stands a liquid in it, `arrows` go where flows and labels go (points `[r, s, phi]`), `move` puts its moving parts either way, `hide` leaves parts out.
- A frame with `step` or `drive` can be clicked: the big drawing goes to that step, or the control to that setting (0 switches it off), and the frame stays marked for as long as the machine is in that state. The word in bold is underlined as a sign of it. Other frames are plain pictures. Nothing plays by itself.
- `numbered` puts 1, 2, 3 before the captions. Use it when the order is the point.

A row gives each kind its own frame, and the shared view alone in `bookPicture`:

```json
{"title": "Kinds of jet engine", "kind": "row", "bookPicture": {"height": 82, "turn": 24, "tilt": 12, "ground": "none"},
 "frames": [{"caption": "**Turbofan:** most air goes round the core.", "items": [{"prop": "turbofan"}]},
            {"caption": "**Turboprop:** its turbine turns a propeller.", "items": [{"prop": "turboprop", "at": [0, -0.3, 0]}]}], "sources": [{...}]}
```

- One scale and one ground line for all, so that sizes compare as they are. When one thing would be tiny beside another the build says so: choose things of like size, or write `"toScale": false`; each then fills its frame, and the page prints "not to scale".
- A frame's caption has up to 12 words on up to three lines, and must say something the frames before it have not said. Two lines leave room for a picture about 98 px high, three lines for 84.
- A box of kind `kinds` (one picture, up to three captions under it) still works in either box.

### The older scenes

Before the book style the side pictures were small lit scenes: props in a setting (`set`), with a sky, shadows and people. They are kept for old files and for comparison only; do not write new ones. A box or a fact may carry one as `picture` beside its `bookPicture`. `"sidePictures": "scene"` at the top of the file draws them (then every box and fact needs one), and `?side=scene` after the page's address shows them without building again. A file that has only a `picture` still builds: its things are drawn in pen and wash with the setting left out, and the build warns.

```json
{"set": "bar", "turn": -22, "tilt": 10, "items": [
 {"prop": "blender", "at": [-0.3, 0], "drink": "milk", "color": "teal"},
 {"prop": "person", "at": [0.02, 0, -0.62], "floor": true, "apron": "red", "right": [-0.3, 1.42, 0.52]}]}
```

## Field reference

<!-- fields:begin (written by scripts/spec_tables.py) -->

### The file

| key | type and range | default | meaning |
|---|---|---|---|
| `format` | "illustrate/1" | required | the format version |
| `orientation` | "horizontal" or "upright" | "horizontal" | upright: the axis stands up and s is the height from the base (a blender, a kettle); horizontal: the axis lies left to right |
| `detail` | "auto" or "off" | "auto" | automatic detailing (seams, bolts, vents, grips, clamps); off keeps only what you wrote |
| `sidePictures` | "book" or "scene" | "book" | how the pictures in the boxes and on the fact card are drawn: pen and wash on bare paper, or the older little lit settings. ?side=scene or ?side=book after the page's address overrides it |
| `meta` | object | required | title and text |
| `view` | object | solved by the build | leave out; the build frames the drawing |
| `walls` | object of tables | none | named radius tables {name: [[s, r], ...]}, s rising |
| `cut` | object | none | cut layers |
| `materials` | object | none | named materials (a role plus decorations) |
| `spools` | object | none | turning groups |
| `motion` | object | required | the control and the quantities it drives |
| `parts` | list of 1 to 16 | required | the machine's parts |
| `flows` | list | none | streaks of air, gas, liquid or current |
| `labels` | list of 1 to 7 | required | labels with leaders |
| `names` | list of up to 8 | none | small labels: bare names for further parts, most wanted first; placed in free room only, the last left out first |
| `steps` | list of 4 to 6 | required | the story, one step each |
| `lens` | object | step 1 for both | the magnifier on the opening page and while off |
| `boxes` | list of 0 or 2 | none | neighbouring-topic side boxes |
| `facts` | list of 1 to 3, or "offline" | required | the card under the first box: fun facts, or useful ones; "offline" only when there is truly no web access |

```json
{"format": "illustrate/1", "meta": {...}, "parts": [...], "motion": {...}, "labels": [...], "steps": [...]}
```

### meta

| key | type and range | default | meaning |
|---|---|---|---|
| `title` | text, up to 6 words | required | set large on one line; a long title takes label slots away |
| `intro` | text, up to 35 words | required | what the thing is, then the one idea of how it works; within four lines |
| `drawingLabel` | text, up to 40 words | required | one sentence describing the drawing for screen readers |
| `opening` | text, up to 14 words | "Press play to see how it works, one step at a time." | the caption before any step |
| `offCaption` | text, up to 16 words | a plain default | the caption while the machine is off |
| `language` | code like en or de | "en" | the page language |

```json
{"title": "Hair dryer", "intro": "A hair dryer is a small fan with a hot wire in front of it. ...", "drawingLabel": "Cutaway drawing of ..."}
```

### view (advanced)

| key | type and range | default | meaning |
|---|---|---|---|
| `center` | number | middle of the machine | s the view centres on |
| `distance` | number, 1 or more | solved | larger draws smaller |
| `offset` | [x, y], each -200..200 | [0, 0] | page px to move the drawing |

```json
{"distance": 130}
```

### cut

| key | type and range | default | meaning |
|---|---|---|---|
| `layers` | object {name: [from, to]} | required | wedges cut toward the reader, degrees, from <= to; inner layers narrower |

```json
{"layers": {"shell": [-130, 40], "core": [-100, 10]}}
```

### materials.NAME

| key | type and range | default | meaning |
|---|---|---|---|
| `role` | role name (see Roles) | required | the look |
| `seams` | list of up to 4 s | none | panel lines round the part |
| `ribs` | [from s, to s, spacing, strength 0..1] | none | a ribbed band |
| `rivets` | [s1, s2, count round, strength 0..1] | none | two rows of rivets |

```json
{"bodyPaint": {"role": "plastic-red", "seams": [8.4]}}
```

### spools.NAME

| key | type and range | default | meaning |
|---|---|---|---|
| `speed` | quantity name | required | how fast it turns (0..1 of max) |
| `max` | number 0.01..5 | required | turns per second at speed 1 |
| `dir` | 1 or -1 | 1 | turning direction |

```json
{"fan": {"speed": "spin", "max": 1.2, "dir": 1}}
```

### motion

| key | type and range | default | meaning |
|---|---|---|---|
| `drive` | object | required | the one control |
| `quantities` | object, in order | required | named quantities read from drive or earlier ones |
| `running` | quantity name | required | the machine runs while this is above 0 (red marks fade with it) |
| `glow` | object | none | what glows hot and where |
| `gauges` | list of up to 2 | none | dials showing a quantity as percent |
| `hand` | object | none | lets the reader turn one rotor by hand while off |
| `events` | list of up to 8 | none | when a quantity passes a value, set the drive or a state (a kettle switches itself off) |

```json
{"drive": {...}, "quantities": {...}, "running": "flow"}
```

### motion.events[]

| key | type and range | default | meaning |
|---|---|---|---|
| `when` | quantity name or drive | required | the quantity to watch |
| `above` | number | above or below | fires when it rises to this value |
| `below` | number | above or below | fires when it falls to this value |
| `set` | {"drive": 0..1, <state quantity>: number} | required | what changes: the control (it moves as if pressed, the step stays) or stored states |

```json
{"when": "steam", "above": 0.85, "set": {"drive": 0, "snapped": 1}}
```

### quantity: state

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "state" | required | a stored value; only events (and a step's hold) change it |
| `start` | number | 0 | its value when the page opens |

```json
{"type": "state", "start": 0}
```

### motion.drive

| key | type and range | default | meaning |
|---|---|---|---|
| `name` | text, up to 3 words | required | the control's name |
| `idle` | number 0.02..0.6 | required | the control's idle setting |
| `start` | number 0.05..1 | required | where the control starts |
| `off` | number | idle / 2 | below this the machine is off |
| `labels` | [off, idle, full], single words up to 8 letters (a switch: [off, on]) | Off, Idle, Full | marks beside the control |
| `kind` | "lever" or "switch" | "lever" | a switch has two positions: off (0) and on (start); a click flips it |

```json
{"name": "Switch", "idle": 0.5, "start": 0.6, "labels": ["Off", "Low", "High"]}
```

### quantity: table

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "table" | required |  |
| `of` | quantity name | required | the input |
| `points` | [[input, value], ...], input rising | required | a curve through the points |

```json
{"type": "table", "of": "drive", "points": [[0, 0], [0.25, 1], [1, 1]]}
```

### quantity: lag

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "lag" | required |  |
| `target` | quantity name | required | what it follows |
| `up` | seconds 0.01..30 | required | time to rise |
| `down` | seconds 0.01..30 | required | time to fall |
| `off` | seconds 0.01..30 | down | time to fall when switched off |
| `coast` | seconds 0.01..30 | off | time to run down while off |
| `snap` | number | 0.002 | below this it is 0 |

```json
{"type": "lag", "target": "target", "up": 0.5, "down": 0.6}
```

### quantity: sum

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "sum" | required |  |
| `terms` | [[quantity, weight], ...] | required | weighted sum |

```json
{"type": "sum", "terms": [["a", 0.4], ["b", 0.6]]}
```

### quantity: pow

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "pow" | required |  |
| `of` | quantity name | required |  |
| `exp` | number | required | power |
| `scale` | number | 1 | times |

```json
{"type": "pow", "of": "speed", "exp": 2}
```

### quantity: abs and pos

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "abs" or "pos" | required | abs: size without sign; pos: 0 when negative |
| `of` | quantity name | required |  |
| `scale` | number | 1 | times |

```json
{"type": "pos", "of": "spin"}
```

### quantity: mul

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "mul" | required |  |
| `of` | list of quantity names | required | their product |

```json
{"type": "mul", "of": ["a", "b"]}
```

### motion.glow

| key | type and range | default | meaning |
|---|---|---|---|
| `by` | quantity name | required | how hot (0..1) |
| `s` | [rise from, full at, full until, gone at], rising | required | where along the axis hot metal glows |
| `r` | [a, b] | required | radius where the glow is none (a) and full (b); either order |

```json
{"by": "heat", "s": [7, 8, 16, 17], "r": [1.0, 2.2]}
```

### motion.gauges[]

| key | type and range | default | meaning |
|---|---|---|---|
| `name` | text, up to 3 words | required |  |
| `of` | quantity name | required | shown as percent of 1 |

```json
{"name": "Fan speed", "of": "speed"}
```

### motion.hand

| key | type and range | default | meaning |
|---|---|---|---|
| `spool` | spool name | required | the rotor the reader may turn |
| `parts` | list of part ids | required | where the reader can grab it |
| `plane` | s | required | where along the axis the rotor is |
| `max` | number 0.01..1 | required | fastest hand speed |

```json
{"spool": "fan", "parts": ["fan"], "plane": 1.8, "max": 0.2}
```

### parts[]

| key | type and range | default | meaning |
|---|---|---|---|
| `id` | lower case, letters, digits, - | required | used everywhere to name the part |
| `name` | text, up to 3 words | required | shown on its label and the inspect tag |
| `shapes` | list of shapes | required | what it is made of |
| `air` | object | none | an invisible passage the reader can point at |
| `detail` | "auto" or "off" | the file's detail | automatic detailing for this part |
| `move` | object | none | the part moves between two positions with a quantity (a switch that flips, a disc that snaps) |

```json
{"id": "fan", "name": "Fan", "shapes": [...]}
```

### parts[].move

| key | type and range | default | meaning |
|---|---|---|---|
| `by` | quantity name or drive | required | 0 one position, 1 the other (a state set by an event, or the drive) |
| `turn` | degrees -180..180 | none | turns this far at 1 |
| `axis` | round, axial or radial | round | round tips along the axis; axial turns round the main axis; radial spins about its own outward line |
| `pivot` | [r, s, phi] | [0, 0, 0] | the point it turns about |
| `shift` | [out, along] | none | moves this far outward and along the axis at 1 |

```json
{"by": "drive", "turn": 28, "pivot": [7.2, 5.2, 90]}
```

### parts[].air

| key | type and range | default | meaning |
|---|---|---|---|
| `inner` | table [[s, r], ...] | required | inner radius |
| `outer` | table | required | outer radius |
| `from` | number | required | start s |
| `to` | number | required | end s |
| `step` | number | 0.5 | sampling |
| `inset` | number | 0 | kept off the walls |
| `through` | list of part ids | none | pointing through it at these names the passage |

```json
{"inner": "hub", "outer": "tip", "from": 2, "to": 20}
```

### shape: revolve (turned)

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "revolve" | required |  |
| `name` | text | partid-N | needed only to show it in a hand-written lens |
| `profile` | closed loop [[r, s, smooth 0 or 1], ...] | required | the section in the (r, s) half plane, traced once round |
| `holes` | list of loops | none | closed loops inside the profile |
| `material` | material or role | casing |  |
| `materials` | list of 1 to 4 | none | with faces |
| `faces` | [[loop, first segment, last segment, material index], ...] | none | which segments wear which material |
| `outer` | true | false | an outer skin that turns see-through with the slider |
| `layer` | cut layer | required unless whole | the wedge that opens it |
| `whole` | true | false | never cut |
| `segments` | 8..360 | 120 | steps round |
| `spool` | spool name | none | tags it as turning |
| `vents` | object | none | slots pressed into the wall |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "revolve", "profile": [[3.7, 0, 1], [4.2, 4, 1], [3.9, 16, 0], [3.5, 16, 0], [3.8, 4, 1], [3.4, 0.2, 1]], "material": "plastic-red", "outer": true, "layer": "shell"}
```

### shape: housing (a hollow body with a floor)

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "housing" | required |  |
| `name` | identifier | none | for ports, stands and close-ups |
| `outline` | list of [r, s] or [r, s, 1] | required | its outside, from the bottom (or front) end to the other, climbing; 1 rounds the corner |
| `thickness` | number | required | of the wall, floor, top; about 0.07 of the radius |
| `floor` | true or false | true | closes the first end |
| `top` | true or false | false | closes the last end |
| `hole` | number | 0 | radius of the opening in the top (for a shaft) |
| `floorHole` | number | 0 | radius of the opening in the floor |
| `shelves` | list of {s, inner, thick} | none | ledges from the wall inward that carry a motor, a coil, a bearing |
| `feet` | object | none | feet under the floor; they go with the cut |
| `vents` | object | none | slots pressed into the wall |
| `material` | role or material | required |  |
| `layer` | cut layer | required | the wedge that opens it |
| `outer` | true or false | true | turns see-through with the cutaway slider |
| `segments` | whole number 8..360 | 120 | smoothness |

```json
{"type": "housing", "name": "body", "outline": [[4.6, 0, 1], [5, 0.6, 1], [4.8, 8.3, 1], [3.7, 10.4]], "thickness": 0.4, "top": true, "hole": 1.2, "shelves": [{"s": 1.6, "inner": 0.6, "thick": 0.4}], "feet": {"count": 4, "r": 3.8, "radius": 0.5, "height": 0.45}, "material": "plastic-red", "layer": "shell"}
```

### housing.feet

| key | type and range | default | meaning |
|---|---|---|---|
| `count` | whole number | required |  |
| `r` | number | required | how far from the axis |
| `radius` | number | required |  |
| `height` | number | required |  |
| `from` | degrees | 45 | the first foot |
| `material` | role or material | "rubber" |  |

```json
{"count": 4, "r": 3.8, "radius": 0.5, "height": 0.45}
```

### vents (on a revolve or housing)

| key | type and range | default | meaning |
|---|---|---|---|
| `phi` | [from, to] degrees | required | where round the body; on the wall that stays |
| `s` | [from, to] | required | where along it |
| `count` | whole number 1..24 | 5 | slots |
| `open` | 0.2..0.85 | 0.5 | share of each pitch that is open |
| `run` | "round" or "axial" | "round" | which way the slots run |

```json
{"phi": [10, 42], "s": [1.2, 2.7], "count": 4}
```

### shape: port (a pipe or stub that grows out of a wall)

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "port" | required |  |
| `name` | identifier | none |  |
| `on` | part id or shape name | required | the revolve or housing it grows from |
| `s` | number | required | where along the axis |
| `phi` | degrees | required | which way it points: -90 up, 0 to the reader |
| `radius` | number | required | the pipe's outside |
| `thickness` | number | 0.2 of the radius | of its wall |
| `reach` | number | required | distance from the axis to its end |
| `fillet` | number | 0.35 of the radius | the rounded joint |
| `flange` | object | none | a bolted end |
| `bore` | true or false | true | false: a solid boss or stub |
| `material` | role or material | required |  |
| `loose` | a reason in words | none | as on every shape |

```json
{"type": "port", "on": "casing-wall", "s": 2.9, "phi": -90, "radius": 1.1, "reach": 9.1, "flange": {"radius": 1.85, "thick": 0.42, "bolts": 6}, "material": "casing"}
```

### port.flange

| key | type and range | default | meaning |
|---|---|---|---|
| `radius` | number | required |  |
| `thick` | number | required |  |
| `bolts` | whole number 0..24 | 6 |  |

```json
{"radius": 1.85, "thick": 0.42}
```

### shape: stand (feet and a plate under a lying machine)

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "stand" | required |  |
| `name` | identifier | none |  |
| `on` | part id or shape name | required | the body it carries; its feet follow that curve |
| `phi` | degrees | 90 | 90 is down |
| `to` | number | required | distance from the axis to the ground |
| `width` | number | 1.1 of the radius | across, where it meets the body |
| `feet` | list of [from s, to s] | required | one or more feet |
| `plate` | object | none | a plate under the feet |
| `material` | role or material | required |  |

```json
{"type": "stand", "on": "motor", "to": 6.5, "width": 4.4, "feet": [[9.8, 11.8], [16.6, 18.6]], "plate": {"s": [1, 19.2], "width": 6}, "material": "casing"}
```

### stand.plate

| key | type and range | default | meaning |
|---|---|---|---|
| `s` | [from, to] | required | its length along the axis |
| `width` | number | twice the body's radius |  |
| `thick` | number | 0.09 of the radius |  |

```json
{"s": [1, 19.2], "width": 6}
```

### shape: lathe (turned, open)

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "lathe" | required |  |
| `name` | text | partid-N |  |
| `profile` | [[r, s], ...] open line | required | turned whole: a nose cone, a shaft |
| `spline` | true | false | smooth the line |
| `segments` | [round, along] | [64, 1] |  |
| `material` | material or role | required |  |
| `paint` | object | stripes when it turns (auto) | a pattern in a second material |
| `spool` | spool name | none | makes it turn |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "lathe", "profile": [[0.15, 1], [0.15, 6.6]], "material": "shaft-light", "spool": "fan"}
```

### lathe.paint

| key | type and range | default | meaning |
|---|---|---|---|
| `count` | 1.. | required | stripes round |
| `turns` | number | 0 | above 0: a spiral |
| `span` | number | whole | share of the length |
| `until` | s | end | stop at |
| `share` | 0..1 | 0.5 | share of each stripe |
| `material` | material or role | marking |  |

```json
{"count": 3, "share": 0.25, "material": "marking"}
```

### shape: blades

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "blades" | required |  |
| `name` | text | partid-N |  |
| `at` | s or list of s | required | one row at each |
| `count` | 2..160 | required | blades per row |
| `chord` | number or [root, tip] | required | width along the axis |
| `chordStep` | number | 0 | added per row |
| `taper` | number | 1 | tip/root when chord is one number |
| `thickness` | number or [root, tip] | required |  |
| `thicknessRatio` | number | none |  |
| `stagger` | [root, tip] degrees | required | twist |
| `camber` | number | 0 | curve |
| `sweep` | number | 0 | lean along the axis |
| `mesh` | [along chord, root to tip] | [6, 6] |  |
| `foil` | true | false | aerofoil section |
| `hub` | radius: number, {wall, add} or {between, f, add} | required | root radius |
| `tip` | radius: number, {wall, add} or {between, f, add} | required | tip radius |
| `follow` | false | true | fix root and tip at the row's s |
| `phase` | degrees | 0 |  |
| `spool` | spool name | none | a turning row |
| `cutWith` | cut layer | none | a fixed row removed in that wedge |
| `material` | material or role | required |  |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "blades", "at": 1.8, "count": 5, "chord": [1.3, 1.5], "stagger": [30, 58], "thickness": [0.1, 0.05], "hub": {"wall": "hub"}, "tip": {"wall": "inner", "add": -0.1}, "material": "fan-blade", "spool": "fan"}
```

### shape: loft (round to slot)

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "loft" | required |  |
| `name` | text | partid-N |  |
| `sections` | 2 or more {s, w, h, round}, s rising | required | the section along the axis |
| `thickness` | number | required | wall thickness |
| `segments` | 8..360 | 72 | steps round |
| `material` | material or role | required |  |
| `layer` | cut layer | none (whole) | cut with that wedge |
| `clip` | cut layer | none | same as layer |
| `outer` | true | false | turns see-through with the slider |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "loft", "sections": [{"s": 16.5, "w": 4, "h": 4, "round": 1}, {"s": 22.4, "w": 3.3, "h": 1, "round": 0.25}], "thickness": 0.22, "material": "plastic-black"}
```

### loft.sections[]

| key | type and range | default | meaning |
|---|---|---|---|
| `s` | number | required | position along the axis |
| `w` | number above thickness | required | half width toward the reader |
| `h` | number above thickness | required | half height |
| `round` | 0..1 | 1 | 1 an ellipse, 0 a slot |

```json
{"s": 22.4, "w": 3.3, "h": 1.0, "round": 0.25}
```

### shape: coil

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "coil" | required |  |
| `name` | text | partid-N |  |
| `r` | radius: number, {wall, add} or {between, f, add} | required | helix radius |
| `from` | s | required |  |
| `to` | s, above from | required |  |
| `turns` | 0.5..200 | required |  |
| `wire` | number | required | wire radius |
| `phase` | degrees | 0 |  |
| `sides` | 3.. | 8 |  |
| `material` | material or role | required | hot-wire for a heating element |
| `former` | object | none | the frame it is wound on |
| `clip` | cut layer | none | do not: a cut coil falls into arcs |
| `spool` | spool name | none |  |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "coil", "r": 2.45, "from": 8, "to": 16, "turns": 24, "wire": 0.13, "material": "hot-wire", "former": {"kind": "cross"}}
```

### coil.former

| key | type and range | default | meaning |
|---|---|---|---|
| `kind` | "cross" or "tube" | required | two flat plates, or a thin tube |
| `material` | material or role | mica |  |
| `thickness` | number | wire * 0.8 |  |
| `margin` | number | wire * 4 | beyond the coil's ends |

```json
{"kind": "cross", "material": "mica", "thickness": 0.08}
```

### shape: plate

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "plate" | required |  |
| `name` | text | partid-N |  |
| `outline` | [[u, v], ...] traced once round, 3 or more | required | side plane: u is s, v is r |
| `thickness` | number | required |  |
| `plane` | "side" or "cross" | "side" | side: through the axis at phi; cross: across the axis at s |
| `phi` | degrees | 0 | which way it points (90 is down) |
| `s` | number | 0 | for plane cross |
| `bevel` | 0..thickness/2 | 0 | rounded edges |
| `material` | material or role | required |  |
| `clip` | cut layer | none |  |
| `spool` | spool name | none |  |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "plate", "phi": 90, "outline": [[8.3, 3.95], [6.9, 11.6], [4.2, 12.7], [4.0, 3.95]], "thickness": 2.4, "bevel": 0.4, "material": "plastic-red"}
```

### shape: array

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "array" | required |  |
| `name` | text | partid-N |  |
| `count` | 1..400 | required | copies round the axis |
| `from` | degrees | 0 |  |
| `to` | degrees | 360 |  |
| `phase` | number | 0 | in steps of one copy |
| `shapes` | list of 1 to 6 small shapes | required | {shape, at, ...} |
| `material` | material or role | required |  |
| `clip` | cut layer | none |  |
| `spool` | spool name | none |  |
| `merge` | true | false | one mesh (needed for lens subsets) |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "array", "count": 16, "material": "bolt", "shapes": [{"shape": "cylinder", "at": [3.2, 0.1, 0], "radius": 0.06, "length": 0.1}]}
```

### array.shapes[] (small shapes)

| key | type and range | default | meaning |
|---|---|---|---|
| `shape` | "box", "cylinder", "cone" or "sphere" | required |  |
| `at` | [r, s] or [r, s, phi] | required |  |
| `size` | [round, along, out] (box) | required for box |  |
| `radius` | number or [bottom, top] | required otherwise |  |
| `length` | number | required for cylinder, cone |  |
| `sides` | 3.. | 16 |  |
| `axis` | "axial", "radial" or "round" | "axial" |  |
| `tilt` | -180..180 | 0 | lean along the axis |
| `turn` | -180..180 | 0 | turn about its radial line |
| `anchor` | "centre" or "base" | "centre" | centre: `at` is the middle of the shape; base: the shape starts at `at` and runs along its axis (feet, posts) |
| `offset` | number | 0 | moved out along that line |

```json
{"shape": "box", "size": [0.14, 0.14, 3.3], "at": [1.95, 0.05]}
```

### shape: tube

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "tube" | required |  |
| `name` | text | partid-N |  |
| `path` | list of points, or {along, ...} | required | the pipe's line |
| `radius` | number | required |  |
| `segments` | 8..360 | about 6 per point |  |
| `sides` | 3.. | 8 |  |
| `material` | material or role | required |  |
| `clip` | cut layer | none |  |
| `clamps` | object | auto on pipes | clamps along it |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "tube", "path": [[12.4, 4.9, 90], [15, 3.5, 90]], "radius": 0.32, "material": "rubber"}
```

### tube.path as a run along a wall

| key | type and range | default | meaning |
|---|---|---|---|
| `along` | wall name | required |  |
| `lift` | number | 0 | above the wall |
| `from` | s | required |  |
| `to` | s | required |  |
| `step` | 0.01.. | required | point spacing |
| `phi` | degrees | required |  |
| `under` | radius: number, {wall, add} or {between, f, add} | none | never above this radius |

```json
{"along": "caseOut", "lift": 0.3, "from": 8, "to": 20, "step": 0.5, "phi": -50}
```

### tube.clamps

| key | type and range | default | meaning |
|---|---|---|---|
| `every` | 0.05.. | required | spacing |
| `material` | material or role | clamp-red |  |
| `fittings` | material, or false | fitting-brass | end fittings |

```json
{"every": 1.2}
```

### shape: ring

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "ring" | required |  |
| `name` | text | partid-N |  |
| `r` | radius: number, {wall, add} or {between, f, add} | required |  |
| `s` | number | required |  |
| `thickness` | number | required |  |
| `material` | material or role | required |  |
| `clip` | cut layer | none |  |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "ring", "r": 3.45, "s": 0.05, "thickness": 0.14, "material": "plastic-black"}
```

### shape: box

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "box" | required |  |
| `name` | text | partid-N |  |
| `at` | point [r, s, phi]; r may be a radius spec | required |  |
| `size` | [round, along, out] | required |  |
| `tilt` | -180..180 | 0 |  |
| `turn` | -180..180 | 0 |  |
| `offset` | number | 0 |  |
| `material` | material or role | required |  |
| `clip` | cut layer | none |  |
| `anchor` | "centre" or "base" | "centre" | centre: `at` is the middle of the shape; base: the shape starts at `at` and runs along its axis (feet, posts) |
| `spool` | spool name | none | turns with that spool |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "box", "at": [7.2, 6.3, 79], "size": [0.6, 1.4, 1.9], "tilt": -6, "material": "plastic-white"}
```

### shape: cylinder and cone

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "cylinder" or "cone" | required |  |
| `name` | text | partid-N |  |
| `at` | point [r, s, phi]; r may be a radius spec | required |  |
| `radius` | number or [bottom, top] | required |  |
| `length` | number | required |  |
| `sides` | 3.. | 16 |  |
| `axis` | "axial", "radial" or "round" | "axial" |  |
| `tilt` | -180..180 | 0 |  |
| `turn` | -180..180 | 0 |  |
| `offset` | number | 0 |  |
| `material` | material or role | required |  |
| `clip` | cut layer | none |  |
| `anchor` | "centre" or "base" | "centre" | centre: `at` is the middle of the shape; base: the shape starts at `at` and runs along its axis (feet, posts) |
| `spool` | spool name | none | turns with that spool |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "cylinder", "at": [9.6, 2.9, -90], "radius": 1.9, "length": 0.5, "axis": "radial", "material": "casing"}
```

### shape: sphere

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "sphere" | required |  |
| `name` | text | partid-N |  |
| `at` | point [r, s, phi]; r may be a radius spec | required |  |
| `radius` | number | required |  |
| `sides` | 3.. | 12 |  |
| `tilt` | -180..180 | 0 |  |
| `turn` | -180..180 | 0 |  |
| `offset` | number | 0 |  |
| `material` | material or role | required |  |
| `clip` | cut layer | none |  |
| `spool` | spool name | none | turns with that spool |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "sphere", "at": [0, 0.4, 0], "radius": 0.3, "material": "polished"}
```

### shape: flame

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "flame" | required |  |
| `name` | text | partid-N |  |
| `s` | number | required |  |
| `r` | number | required |  |
| `count` | 1..80 | required | tongues round |
| `outer` | [width, depth, length] | required |  |
| `inner` | [width, depth, length] | required |  |
| `phase` | number | 0.5 |  |
| `by` | quantity name | glow.by | size follows it |

```json
{"type": "flame", "s": 20, "r": 5, "count": 18, "outer": [0.6, 0.4, 3], "inner": [0.3, 0.2, 2], "by": "fuel"}
```

### shape: spray

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "spray" | required |  |
| `name` | text | partid-N |  |
| `s` | number | required |  |
| `r` | number | required |  |
| `count` | 1..80 | required |  |
| `radius` | number | required |  |
| `length` | number | required |  |
| `phase` | number | 0.5 |  |
| `by` | quantity name | glow.by |  |

```json
{"type": "spray", "s": 19.5, "r": 5, "count": 18, "radius": 0.2, "length": 1.2, "by": "fuel"}
```

### shape: contents (liquid and loose pieces)

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "contents" | required |  |
| `name` | text | partid-N |  |
| `wall` | wall name | required | the inside of the jar or tank; the liquid fills up to it |
| `from` | s | required | the bottom of the liquid |
| `level` | s, or {by, from, to} | required | the surface; with by it follows a quantity (0 at from .. 1 at to): filling or draining |
| `liquid` | water, milk, juice, smoothie, soup, oil, coffee, none | water | its colour and how clear it is; none: only pieces |
| `motion` | still, vortex, circulate, boil, drain, or a list of them | still | vortex: stirred round, only it dips the surface; circulate: streaks up the wall and down the middle, the surface flat; boil: bubbles form on the bottom, rise and grow, the surface roughens, steam above |
| `by` | quantity name | required unless still or drain | how hard it moves (0..1) |
| `reverse` | true | false | circulate the other way: up the middle (heated from below) |
| `bubbles` | quantity name | by | how hard it boils, when that differs from by (a kettle simmers before it boils) |
| `warm` | quantity name | none | how warm it is: the liquid takes a warm tint |
| `layer` | cut layer | none | the jar's layer, so the cut opens the liquid too |
| `gap` | number | 2% of the radius | kept off the wall |
| `pieces` | object | none | loose pieces carried by the motion |

```json
{"type": "contents", "wall": "jarIn", "from": 12.25, "level": 24.5, "liquid": "smoothie", "motion": "vortex", "by": "speed", "layer": "jar", "pieces": {"kind": "fruit", "count": 26, "chop": "chop"}}
```

### contents.level that moves

| key | type and range | default | meaning |
|---|---|---|---|
| `by` | quantity name | required | 0 empty .. 1 full |
| `from` | s | required | level at 0 |
| `to` | s | required | level at 1 |

```json
{"by": "fill", "from": 2, "to": 8}
```

### contents.pieces

| key | type and range | default | meaning |
|---|---|---|---|
| `kind` | ice, fruit, berries, beans, grains, nuts | required |  |
| `count` | 1..200 | 24 |  |
| `size` | number | about 8% of the jar radius | piece size |
| `chop` | quantity name | none | as it rises the pieces get smaller (0 whole .. 1 fine) |

```json
{"kind": "ice", "count": 12, "size": 0.6}
```

### shape: knife (flat blades bent up or down)

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "knife" | required |  |
| `name` | text | partid-N |  |
| `at` | s | required | height of the hub |
| `count` | 1..12 | required | blades |
| `length` | number | required | tip radius |
| `chord` | number | required | blade width |
| `thickness` | number | required |  |
| `hub` | number | 12% of length | where the blades start |
| `dihedral` | list of degrees -70..70 | [0] | each blade bent up (+) or down (-), in turn |
| `pitch` | degrees -70..70 | 0 | twist about the blade's own line |
| `phase` | degrees | 0 |  |
| `material` | material or role | required |  |
| `spool` | spool name | none |  |
| `clip` | cut layer | none |  |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "knife", "at": 12.65, "count": 4, "length": 2.9, "chord": 0.6, "thickness": 0.07, "dihedral": [24, -16], "pitch": 14, "material": "polished", "spool": "rotor"}
```

### shape: toothed (a coupling or gear-like ring across the axis)

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "toothed" | required |  |
| `name` | text | partid-N |  |
| `s` | number | required | middle of its thickness |
| `r` | number | required | radius to the tooth tips |
| `inner` | number | none | a hole in the middle |
| `teeth` | 3..120 | required |  |
| `depth` | less than r | required | tooth depth |
| `thickness` | number | required | along the axis |
| `lobed` | true | false | rounded lobes instead of square teeth |
| `material` | material or role | required |  |
| `spool` | spool name | none |  |
| `clip` | cut layer | none |  |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "toothed", "s": 10.7, "r": 1.15, "inner": 0.25, "teeth": 8, "depth": 0.35, "thickness": 0.55, "material": "plastic-black", "spool": "rotor"}
```

### shape: knob

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "knob" | required |  |
| `name` | text | partid-N |  |
| `at` | point [r, s, phi]; r may be a radius spec | required | where it sits |
| `radius` | number | required |  |
| `length` | number | required |  |
| `notches` | 0..60 | 0 | grip notches round its side |
| `axis` | "radial", "axial" or "round" | "radial" | radial: sticks straight out of the body |
| `pointer` | false | true | the ridge that shows its setting |
| `tilt` | -180..180 | 0 |  |
| `turn` | -180..180 | 0 |  |
| `offset` | number | 0 |  |
| `material` | material or role | required |  |
| `clip` | cut layer | none |  |
| `spool` | spool name | none |  |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "knob", "at": [5.15, 4.6, -28], "radius": 1.05, "length": 0.8, "notches": 12, "material": "plastic-white"}
```

### shape: spout (a pouring lip)

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "spout" | required |  |
| `name` | text | partid-N |  |
| `at` | point [r, s, phi]; r may be a radius spec | required | on the rim |
| `length` | number | required | how far it sticks out |
| `width` | number | required |  |
| `tilt` | -180..180 | 0 | lift it up |
| `turn` | -180..180 | 0 |  |
| `offset` | number | 0 |  |
| `material` | material or role | required |  |
| `clip` | cut layer | none |  |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "spout", "at": [5.5, 31, -110], "length": 1.3, "width": 1.6, "tilt": 25, "material": "glass"}
```

### shape: handle (follows a path)

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "handle" | required |  |
| `name` | text | partid-N |  |
| `path` | 2 or more points [r, s, phi] | required | from where it leaves the body to where it joins it |
| `width` | number | required | across |
| `depth` | number | width | the other way across (an oval grip) |
| `material` | material or role | required |  |
| `clip` | cut layer | none |  |
| `with` | layer | none | taken away whole when that layer's cut reaches it (it sits on that wall) |
| `loose` | a reason in words | none | only for a thing that really is apart (a lid shown lifted off); everything else must touch the machine |

```json
{"type": "handle", "path": [[5.1, 27.5, 90], [7.9, 24, 90], [7.8, 18, 90], [4.4, 14.4, 90]], "width": 1.0, "depth": 0.75, "material": "plastic-black"}
```

### radius as {wall, add}

| key | type and range | default | meaning |
|---|---|---|---|
| `wall` | wall name | required |  |
| `add` | number | 0 | added to the wall's radius at that s |

```json
{"wall": "hub", "add": -0.02}
```

### radius as {between, f, add}

| key | type and range | default | meaning |
|---|---|---|---|
| `between` | [wall, wall] | required |  |
| `f` | 0..1 | required | fraction of the way across |
| `add` | number | 0 |  |

```json
{"between": ["hub", "tip"], "f": 0.5}
```

### flows[] through a passage

| key | type and range | default | meaning |
|---|---|---|---|
| `id` | text | required |  |
| `kind` | cold, gas, hot, liquid, electric, oil | required |  |
| `rate` | quantity name | required | how many and how fast |
| `from` | s | required |  |
| `to` | s | required |  |
| `count` | 16..400 | 120 | streaks |
| `entry` | 0..1 | 1 | share that enters from outside |
| `speed` | table [[s, v], ...] or one number 0.05..10 | 1 | bunching where slow |
| `inner` | table | required | inner radius |
| `outer` | table | required | outer radius |
| `heat` | object | none | a gas warming along the way |
| `parts` | list | none | parts that own or strengthen it |

```json
{"id": "air", "kind": "gas", "rate": "flow", "from": -2.5, "to": 25.5, "inner": [[-4, 0.2], [28, 0.25]], "outer": [[-4, 4.3], [26, 1.6]]}
```

### flows[] along a line

| key | type and range | default | meaning |
|---|---|---|---|
| `id` | text | required |  |
| `kind` | cold, gas, hot, liquid, electric, oil | required | electric for a circuit |
| `rate` | quantity name | required |  |
| `path` | list of 2 or more points [r, s, phi] | required | the wire or pipe |
| `count` | 4..400 | 40 | streaks |
| `speed` | number 0.05..10 | 1 | how fast along the line |
| `parts` | list | none |  |

```json
{"id": "power", "kind": "electric", "rate": "power", "path": [[16, 2.5, 88], [8.6, 6.2, 80], [1.4, 4.2, 40]]}
```

### flows[].heat

| key | type and range | default | meaning |
|---|---|---|---|
| `by` | quantity name | required |  |
| `along` | table [[s, 0..1], ...] | required | how hot along the way |

```json
{"by": "heat", "along": [[-4, 0], [16, 1]]}
```

### flows[].parts[]

| key | type and range | default | meaning |
|---|---|---|---|
| `part` | part id | required |  |
| `from` | s | whole flow | strengthen only this stretch |
| `to` | s | whole flow |  |

```json
{"part": "fan"}
```

### labels[]

| key | type and range | default | meaning |
|---|---|---|---|
| `part` | part id | required |  |
| `text` | text; name and text up to 16 words | required | what the part does, never a repeat of its name |
| `anchors` | 1 to 6 points [r, s, phi] | found by the build | points on the part, best first; any inside the cut wedge are skipped, and with none left the build picks a visible point of the part |
| `slot` | top-1..top-4, right-1, bottom-1, bottom-2 | chosen by the build | leave out |

```json
{"part": "fan", "text": "Its blades suck air in and push it toward the front.", "anchors": [[2.6, 1.8, -40]]}
```

### names[]

| key | type and range | default | meaning |
|---|---|---|---|
| `part` | part id | required | a part without a label; or a labelled one, then with shape, anchors or fork, for a piece of it |
| `name` | 1 to 3 words | the part's name | the plain, correct name, capital first, no punctuation, no codes; needed for a piece |
| `shape` | name of a shape in the part | the whole part | the piece it points at |
| `anchors` | 1 to 6 points [r, s, phi] | found by the build | instead of shape: points of the piece, the first that shows is used |
| `fork` | 2 or 3 with a shape (a row of blades, an array); or a list of 2 or 3 points or shape names | one line | a line to each of so many like pieces, from one point at the text |

```json
{"part": "compressor", "shape": "compStators", "fork": 2, "name": "Stator vanes"}
```

### steps[]

| key | type and range | default | meaning |
|---|---|---|---|
| `name` | 1 to 2 words | required | under the thumbnail |
| `caption` | one sentence | required | follows from the step before |
| `zone` | list of part ids | required | what the step is about; the rest ghosts |
| `camera` | [turn -12..22, tilt -5..5] degrees | [0, 0] | a small nudge |
| `pan` | s, up to a fifth of the length | 0 | move the view along the axis |
| `cut` | {layer: [from, to]} | none | open a layer wider |
| `flows` | list | none | flows shown in this step |
| `marks` | list | none | red force and motion marks |
| `mark` | in, squeeze, heat, turn, out | inferred | the key mark of the automatic thumbnail |
| `lens` | object or "previous" | the build's own close-up of the zone | usually only a caption: the build chooses the view |
| `thumb` | flat picture (view about 102 by 52) | drawn by the build | your own thumbnail |
| `hold` | {quantity or drive: value} | none | the step's moment: these quantities are held while it shows (until the reader moves the control); events are looked at afresh |

```json
{"name": "Heat", "caption": "The air rushes over a coil of wire that electricity makes glowing hot.", "zone": ["heater"], "flows": [{"flow": "air", "from": 7, "to": 17}], "lens": {"look": ["heater"], "recipe": "whole", "caption": "Glowing coil warming the air"}}
```

### steps[].flows[]

| key | type and range | default | meaning |
|---|---|---|---|
| `flow` | flow id | required |  |
| `from` | s | whole flow |  |
| `to` | s | whole flow |  |

```json
{"flow": "air", "from": 1, "to": 7}
```

### steps[].marks[] turn

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "turn" | required |  |
| `r` | number | required |  |
| `s` | number | required |  |
| `from` | degrees | required |  |
| `to` | degrees | required |  |

```json
{"type": "turn", "r": 4, "s": 1.8, "from": -40, "to": -150}
```

### steps[].marks[] push

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "push" | required |  |
| `from` | point | required |  |
| `to` | point | required |  |

```json
{"type": "push", "from": [0, 30, 0], "to": [0, 24, 0]}
```

### steps[].lens in words (use this)

| key | type and range | default | meaning |
|---|---|---|---|
| `look` | list of part ids or shape names | the step's zone | what the close-up is about; name a small shape (a plug) to look at it alone |
| `caption` | up to 6 words | "The <part>, close up" | the first word names what the circle shows |
| `recipe` | section, rotor, inside, whole | section | rotor: a rotor from the front quarter; inside: the housing cut open, the element whole; whole: from outside |
| `from` | side, front, back, front-quarter, back-quarter, above, below | side | where the eye is |
| `section` | true or false | true | a half section through the parts |
| `zoom` | 0.3..4 | 1 | closer above 1 |
| `hide` | list of part ids or shape names | none | left out; shapes that wrap round the others are hidden in a whole view anyway |
| `marks` | list of lens marks | none |  |

```json
{"look": ["fan"], "recipe": "rotor", "caption": "Fan blades pulling air in"}
```

### steps[].lens with only a caption (the usual form)

| key | type and range | default | meaning |
|---|---|---|---|
| `caption` | up to 6 words | "The <part>, close up" | names the subject plainly |
| `hide` | list of names | none | left out of the close-up |
| `recipe` | section, rotor, inside, whole | chosen by the build | limit the build's search |
| `from` | side, front, back, front-quarter, back-quarter, above, below | chosen |  |
| `zoom` | 0.3..4 | 1 | closer above 1 |
| `marks` | list of lens marks | placed by the build | a turn arrow, a swirl or the flow |

```json
{"caption": "The toothed coupling"}
```

### quantity: latch

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "latch" | required |  |
| `of` | quantity name | required | follows it up, never down: chopped food stays chopped |

```json
{"type": "latch", "of": "chopNow"}
```

### steps[].lens borrowed

| key | type and range | default | meaning |
|---|---|---|---|
| `same` | step number from 1 | required | use that step's close-up |
| `caption` | up to 6 words | that step's |  |

```json
{"same": 2, "caption": "The same motor, faster"}
```

### steps[].lens by hand (advanced)

| key | type and range | default | meaning |
|---|---|---|---|
| `eye` | point | required | where the eye is |
| `at` | point | required | where it looks |
| `fov` | degrees 5..90 | required |  |
| `spot` | point | required | where the leader meets the drawing |
| `caption` | up to 6 words | required |  |
| `show` | list | required | what the lens draws |
| `marks` | list | none |  |

```json
{"eye": [10, -5, -30], "at": [2.4, 1.8, -48], "fov": 46, "spot": [2.6, 1.8, -45], "caption": "Fan blades", "show": [{"use": "fan"}]}
```

### lens.show[]

| key | type and range | default | meaning |
|---|---|---|---|
| `use` | part id or shape name | required |  |
| `section` | true | false | a half section of a turned shape |
| `clip` | true | false | blade rows cut by the section plane |
| `at` | list of s | all rows | only those rows |
| `only` | list of indices | all | only those copies |

```json
{"use": "motor", "section": true}
```

### lens marks: turn

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "turn" | required |  |
| `r` | number | required |  |
| `s` | number | required |  |
| `from` | degrees | required |  |
| `to` | degrees | required |  |
| `spool` | spool name | none | turns with it |

```json
{"type": "turn", "r": 3.9, "s": 1.8, "from": 0, "to": -360, "spool": "fan"}
```

### lens marks: flow

| key | type and range | default | meaning |
|---|---|---|---|
| `type` | "flow" | required |  |
| `kind` | cold, hot, liquid or move | required | move: a red track of a part changing position |
| `points` | list of points | required |  |
| `dots` | number | 3 |  |
| `pack` | number | 1 |  |
| `arrow` | true | false |  |
| `rate` | quantity name | running |  |
| `delay` | number | 0 |  |
| `grade` | number | 0 |  |

```json
{"type": "flow", "kind": "hot", "points": [[3, 9, -60], [3, 15, -60]], "dots": 4, "arrow": true, "rate": "flow"}
```

### lens (top level)

| key | type and range | default | meaning |
|---|---|---|---|
| `opening` | {step, caption} | step 1 | the close-up on the opening page |
| `off` | {step, caption} | step 1 | the close-up while switched off |
| `openCaption` | refused |  | old form; use opening |
| `offCaption` | refused |  | old form; use off |
| `offView` | refused |  | old form; use off |

```json
{"opening": {"step": 2, "caption": "The motor, close up"}, "off": {"step": 2, "caption": "The motor, switched off"}}
```

### lens.opening and lens.off

| key | type and range | default | meaning |
|---|---|---|---|
| `step` | step number from 1 | 1 |  |
| `caption` | up to 6 words | that step's |  |

```json
{"step": 2, "caption": "The motor, close up"}
```

### boxes[]

| key | type and range | default | meaning |
|---|---|---|---|
| `title` | up to 4 words, one line | required |  |
| `kind` | related object, another use, kinds, strip, row | required | strip and row have keys of their own, see below |
| `part` | part id | none | draws a leader to it |
| `anchors` | points | none | where the leader meets the part |
| `captions` | 1 or 2 texts of up to 14 words (kinds: up to 3, each may open with **Name:**) | required |  |
| `bookPicture` | book picture | required | the thing the box is about |
| `picture` | scene | none | older: the same subject as a scene; required with "sidePictures": "scene" |
| `sources` | 1 to 3 | required |  |

```json
{"title": "Hotter cousin", "kind": "related object", "captions": ["A heat gun works the same way, but it can soften old paint."], "bookPicture": {...}, "sources": [{...}]}
```

### boxes[1] as a strip or a row

| key | type and range | default | meaning |
|---|---|---|---|
| `title` | up to 6 words, one line | required |  |
| `kind` | strip or row | required | only the second box can be one |
| `bookPicture` | book picture | strip | strip: the one thing its frames share, as it is in the first frame; props that change have an "id". row: only the view (turn, tilt, fov, height, ground) |
| `frames` | 2 to 4 frames | required | left to right |
| `numbered` | true or false | false | strip: a number before each caption, when the order is the point |
| `toScale` | true or false | true | row: false fits each thing to its own frame, and the page says "not to scale" |
| `part` | part id | none | draws a leader to it |
| `anchors` | points | none | where the leader meets the part |
| `sources` | 1 to 3 | required |  |

```json
{"title": "Why the disc clicks", "kind": "strip", "bookPicture": {"items": [{"id": "disc", "prop": "snapDisc", "bend": -1}]}, "frames": [{"caption": "**Cold:** two metals in one shallow dome."}, {"caption": "**Snap!** Heat flips it over.", "change": {"disc": {"bend": 1, "hot": 1}}}], "sources": [{...}]}
```

### boxes[].frames[] of a strip

| key | type and range | default | meaning |
|---|---|---|---|
| `caption` | up to 12 words, 3 lines | required | may open with **Lead:** |
| `change` | {id: {key: value}} | none | what differs from the shared drawing: any key of that prop, or at, turn, tip, scale |
| `add` | list of props | none | things only this frame has, such as an arrow |
| `remove` | list of ids | none | things this frame has not |
| `notes` | 1 or 2 captions in the picture | none | as in a book picture |
| `step` | step number from 1 | none | clicking the frame shows that step in the drawing |
| `drive` | 0..1 | none | clicking the frame moves the control there |

```json
{"caption": "**Snap!** It flips the other way.", "change": {"disc": {"bend": 1, "hot": 1}}, "step": 6}
```

### boxes[].frames[] of a row

| key | type and range | default | meaning |
|---|---|---|---|
| `caption` | up to 12 words, 3 lines | required | may open with **Name:** |
| `items` | list of props | required | one of the kinds |
| `notes` | 1 or 2 captions in the picture | none |  |

```json
{"caption": "**Turboprop:** its turbine turns a propeller.", "items": [{"prop": "turboprop"}]}
```

### a source

| key | type and range | default | meaning |
|---|---|---|---|
| `name` | text | required | site and page |
| `url` | https address | required |  |
| `quote` | text, or a list of separate excerpts; up to 80 words in all | required | the words on that page that support yours, each one unbroken stretch (no ellipsis joins) |

```json
{"name": "Wikipedia, Heat gun", "url": "https://en.wikipedia.org/wiki/Heat_gun", "quote": "A heat gun is a device used to emit a stream of hot air"}
```

### a book picture (pen and wash, on bare paper)

| key | type and range | default | meaning |
|---|---|---|---|
| `items` | list of props | required | one thing, or a tight group; no setting: nothing stands behind it |
| `height` | 60..150 px | 108 in a box, 112 on the card | the width is the box's own: 214 or 242 px |
| `turn` | -90..90 degrees | -30 |  |
| `tilt` | 3..45 degrees | 15 |  |
| `fov` | 8..45 degrees | 18 |  |
| `fit` | 0.4..1 | 0.955 | how much of the picture the things fill |
| `zoom` | 0.5..3 | 1 |  |
| `shift` | [right, up] | [0, 0] | in half pictures; makes room for a caption |
| `ground` | shadow or none | shadow | a soft wash where things touch the ground; none for things in the air |
| `shade` | 0..1 | 0.42 | its strength |
| `patch` | {color, size: [across, deep], at: [x, z], water} | none | a patch of ground painted under the things, in metres |
| `notes` | 1 to 3 captions | none | a few words in the white of the picture, each with a hairline to its part |

```json
{"turn": -20, "tilt": 13, "items": [{"prop": "blender", "at": [-0.19, 0]}, {"prop": "carrot", "at": [0.1, 0.12]}]}
```

### book picture: notes[]

| key | type and range | default | meaning |
|---|---|---|---|
| `text` | up to 3 words a line, 2 lines (\n) | required |  |
| `at` | [x, y] in page px from the picture's top left | required | the text's own top left corner |
| `align` | left or right | left | right: at is the top right corner |
| `to` | [x, height, z] in metres | none | the point its hairline runs to |

```json
{"text": "Fan air", "at": [174, 98], "to": [1.35, -0.28, 0.45]}
```

### book picture: patch

| key | type and range | default | meaning |
|---|---|---|---|
| `color` | colour | required |  |
| `size` | [across, deep] in metres | required | half widths |
| `at` | [x, z] | under the middle |  |
| `water` | true | false | with streaks of light |

```json
{"color": "leaf", "size": [2, 1.2]}
```

### a scene (the older side picture)

| key | type and range | default | meaning |
|---|---|---|---|
| `set` | setting (see Settings) | "studio" | where it happens |
| `items` | list of props | required | what is there |
| `height` | 60..150 px | 108 in a box, 112 on the card | the book picture's height counts when there are both |
| `turn` | -90..90 degrees | -30 | the viewer walks round to the left (negative) or right |
| `tilt` | 3..45 degrees | 15 | from how high above |
| `fov` | 8..45 degrees | 24 | small: flat and calm; large: strong perspective |
| `place` | object | none | colours of the setting |
| `sky` | day, dusk, night, snow, hot | the setting's |  |
| `clouds` | 0..1 | 1 |  |
| `fit` | 0.4..1 | 0.9 | how much of the picture the props fill |
| `zoom` | 0.5..3 | 1 | closer, props may run out of the picture |
| `shift` | [right, up] | [0, 0] | in half pictures |

```json
{"set": "counter", "turn": -20, "items": [{"prop": "blender", "at": [-0.17, 0]}, {"prop": "mug", "at": [0.1, 0.1]}]}
```

### scene.place

| key | type and range | default | meaning |
|---|---|---|---|
| `color` | colour | the setting's | of the counter, table, rug or floor |
| `wall` | colour | the setting's |  |
| `rug` | true or false | true | room only |
| `window` | true or false | true | room only |
| `windowAt` | metres | -1.5 | along the wall |
| `tiles` | true or false | false | a tiled wall, room only |

```json
{"wall": "cream", "rug": false}
```

### scene.items[]

| key | type and range | default | meaning |
|---|---|---|---|
| `prop` | prop name (reference/library.md) | required |  |
| `at` | [x, z] or [x, height, z] in metres | [0, 0] | x to the right, z toward the reader, height from the table or ground |
| `turn` | degrees | 0 | 0 faces the reader |
| `tip` | [forward, sideways] degrees | none |  |
| `scale` | 0.05..20 | 1 | props have their true size |
| `floor` | true or false | false | stands on the floor below the table |
| `solids` | list | none | only for the prop "made" |

```json
{"prop": "person", "at": [0.3, -0.6], "floor": true, "pose": "hold", "hat": "chef", "apron": "white"}
```

### made.solids[]

| key | type and range | default | meaning |
|---|---|---|---|
| `shape` | box, cylinder, ball, ring, turned, limb, plate | required |  |
| `size` | box [w, h, d]; cylinder [radius, height, top radius]; ball [across, up, deep]; ring [radius, thickness] | by shape |  |
| `profile` | list of [radius, height] | turned | from the bottom up |
| `points` | list of [x, y, z] | limb | a rounded rod through them |
| `radii` | list | limb | one at each point |
| `outline` | list of [x, y] | plate |  |
| `thickness` | number | plate |  |
| `smooth` | true or false | false | turned, plate: a curve through the points |
| `at` | [x, height, z] | [0, 0, 0] | box, ball, ring, plate: the middle; cylinder, turned: the foot |
| `rot` | [x, y, z] degrees | none |  |
| `color` | colour | grey |  |
| `color2` | colour | none | for a pattern |
| `surface` | matte, cloth, satin, gloss, metal, chrome, glass, glow | satin |  |
| `pattern` | wood, boards, tiles, brick, grass, stripes, checks, plaster | none |  |
| `patternSize` | metres | 1 |  |
| `round` | metres | a little | box: how round its edges are |

```json
{"shape": "cylinder", "size": [0.05, 0.12], "at": [0, 0, 0], "color": "red", "surface": "gloss"}
```

### steps[].thumb (a flat picture of pieces)

| key | type and range | default | meaning |
|---|---|---|---|
| `view` | [x, y, width, height] | required | about [0, 0, 102, 52] |
| `items` | list of flat pieces | required | only here; boxes and facts take props |

```json
{"view": [0, 0, 102, 52], "items": [{"piece": "house", "x": 60, "y": 48, "size": 40}]}
```

### facts[]

| key | type and range | default | meaning |
|---|---|---|---|
| `part` | part id | none | the card shows it when that part is picked |
| `kind` | fun or info | fun | fun: a story with a surprise ('Did you know?'); info: useful to know ('Good to know') |
| `text` | one sentence, up to 18 words | required | true, sourced, and new to an adult |
| `bookPicture` | book picture | required | shows what the sentence tells |
| `picture` | scene | none | older: the same subject as a scene; required with "sidePictures": "scene" |
| `source` | source | required | its name fits on one line |

```json
{"part": "fan", "text": "Some owners of early vacuum cleaners dried their hair with the air blowing out of the back.", "bookPicture": {...}, "source": {...}}
```

<!-- fields:end -->

## Limits in one place

Labels 7, label words 16, intro four lines at the page's width (35 words at most), title 6 words on one line, steps 4 to 6, step caption one sentence, lens caption 6 words, boxes 0 or 2, box caption 14 words, facts 1 to 3, fact words 18, props in a picture 40, parts 16, gauges 2, quote words 80.

## What the build checks, and what needs a browser

The build is the gate. It checks every key and value, then projects every shape (all primitives, the automatic detail, flows within each step's range, red marks) in every view at the page's camera, and keeps the page's 16 px rule between the drawing, the marks, every label and every block, and between the blocks themselves (the measured title, intro, boxes, captions and labels). It checks every lens with a small depth buffer. It also routes every thin line (label leaders, the magnifier's hairline, a side box's line) in every plain view, with the page's own router: no line within 6 px of any text, through the magnifier, or touching another line. A line runs straight when it can; otherwise it leaves the text by a short 45 degree leg and runs level or upright to the part, as in the reference books. The routes go into the page, which draws them, and finds its own by the same rule once the reader turns the model or moves the cutaway. With `#check` after its address the page repeats the check on the rendered image, over every step, cut and control setting, and shows the result in a banner. Without it no check runs and a reader never sees one. Gaps are measured in the page's own 1280 by 800 pixels, whatever size the window is.

Only a browser can show: whether an anchor point is hidden behind another part (the runtime then uses the next anchor), how a close-up and a picture read, and the silhouette within a few pixels of the build's estimate.

## Common validator messages

| message | what to do |
|---|---|
| `view: even drawn small, the drawing does not fit the page: ...` | The named part sticks out too far (a long cord, a tall handle) or a step's camera turns it into a block. Shorten it or turn the step less. |
| `WARNING view: the drawing fills only 31% of the stage` | Same causes; the NOTE line says what was chosen. |
| `labels: no clean layout of the labels exists ...` | Shorten that label, drop one, or move its anchors toward the side of the part facing a free slot. |
| `layout: in step 3, the caption and the play controls are 9 px apart` | Shorten that caption (or title, intro, box caption: the message names it). |
| `steps/1/lens: the close-up of step 2 hardly shows motor: part 'body' is in front of it` | Use `look`, add `hide`, or move the eye. |
| `steps/0/lens: the lens of step 1 shows nothing of the parts the step is about` | Look at one of the step's `zone` parts. |
| `lens/offView: 'offView' is replaced by lens.opening and lens.off` | Write the top-level `lens` as in the table. |
| `parts/3/shapes/0/layer: a revolve is cut open by a layer` | Name a layer from `cut.layers`, or `whole: true`. |
| `parts/2/shapes/1/outline: the outline crosses itself` | Trace the edge once round, without lifting the pen. |
| `parts: the machine reaches from s = 0 to 100023 ...: too large to draw` | A number typed far too large. |
| `steps/3/lens: the close-up of step 4 cannot be made readable: the circle shows a flat area of 2 shapes` | Do what the message says; the build has tried that fix and seen it read. |
| `sources/0/quote: the quote stitches separate places of the page together` | Quote one unbroken stretch; for two places write a list: `"quote": ["first excerpt", "second excerpt"]`. |
| `(internal): the validator could not read this file` | A value of the wrong type the checks did not foresee: compare the last change with the tables above. |
| `WARNING labels/2/text: the label only names the part` | Say what it does, with a verb. |
| `WARNING steps/3/caption: '2000 W' is a raw figure` | Compare with something familiar instead. |
| `WARNING labels/1/text: 'thousands of' is a figure without a source` | Approximate magnitudes count as figures too: compare ("faster than you can see") or put the number in a sourced fun fact. |
| `meta/intro: the intro takes 5 lines; it must fit in four` | The rule is four lines at the page's width (35 words at most); the message says how many words to cut. |
| `steps/3/lens: the close-up of step 4 shows smoothie hidden behind shape 'body-1'` | Add `hide`, use `"recipe": "inside"`, or look from another side. See-through parts never hide anything. |
| `WARNING orientation: a blender stands up, but the file draws it lying on its side` | Add `"orientation": "upright"`. |
| `labels/2: on step 3, no line can lead from the label of 'motor' to its part without touching a text or another line` | Give the part an anchor on the side that faces its label, shorten the label in the way, or leave `slot` out. |
| `NOTE the magnifier's line is left out on step 1` | Another label's leader lies across every way there. Harmless; a different label order (leave `slot` out) or an anchor nearer the magnifier may free it. |
| `WARNING .../clip: a thin coil cut by the wedge shows as loose short arcs` | Remove `clip`. |
| `parts/2/shapes/0: The tube of part 'outlet' is left hanging in the air in the opening cut` | The cut takes away the wall it sits on. Make it a `port`, or move it to the wall that stays, or `"with"` that layer. |
| `parts/2/shapes/0: ... hangs in the air: the nearest solid, ..., is 1.82 away` | Close that gap: a shelf in the housing, a bracket, or move it. |
| `parts/0/shapes/0: the housing of part 'base' has no bottom` | Use `housing` (it has a floor), or close the profile across the axis. |
| `WARNING .../shapes/0: a surface of 'volute' lies exactly on one of 'inlet'` | Move one edge a little, so that it ends inside the other's wall. |
| `facts: the card under the first box would be empty` | Find a true, surprising story; if there is none, a sourced fact that is useful to know, with `"kind": "info"`. |
| `facts/0/bookPicture: there is no picture` | Draw the thing the sentence is about: one prop, or a tight group. |
| `facts/0/bookPicture/items/1/at: the mug hangs in the air` | Leave the height out, or put it on something or in a hand. |
| `boxes/1: the second box runs 7 px past the bottom of the page` | A smaller `height`, or shorter captions. |
| `WARNING boxes/1/captions: this only says that something exists or is used` | Say something an adult would learn: how it works differently, why, where the idea came from. |

## Limitations of this version

- Only machines built round one main axis are described well (turbines, fans, pumps, motors, jet and rocket engines, drills, dryers, heaters, blenders). See Shapes for what is out of scope.
- A loft's section is a superellipse between round and slot; other sections cannot be expressed.
- The camera's base angle and turning limits are fixed (a three-quarter view from the front left); the lens has one fixed place on the page.
- One look only (the technical one).
