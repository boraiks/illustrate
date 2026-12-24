---
name: illustrate
description: Make one self-contained, offline HTML page that explains how a physical thing works by cutting it open, a machine, a machine part or an organ of the body, in the manner of a children's reference book cutaway, a turnable 3D drawing with labels, 4 to 6 steps with a spotlight and a magnifier, a cutaway slider, a control where something works, and sourced side boxes and facts with small pen and wash drawings. Use it when someone asks to illustrate, explain visually or make an interactive cutaway of a machine that works round a main axis (jet engine, wind turbine, fan, pump, motor, hair dryer, vacuum cleaner, blender, drill) or by one piston (petrol or steam engine, bicycle pump), of a boxy device (toaster, radio), of a submarine with its rooms and tanks, of an organ or a joint (eye, heart, stomach, knee, tooth), or of a still thing with an inside (thermos, light bulb, volcano). Not for abstract ideas, whole people or animals. The agent writes only a JSON file; a fixed runtime draws it.
---

# illustrate

**What it draws: cutaways of physical things** - machines, machine parts, and organs of the body; other still things with an inside (a thermos, a volcano) come along. Whole people, animals and figures are not drawn. **An idea is not a thing** (pressure, inflation, a derivative): say in one honest sentence that this skill draws things, not ideas, and offer to draw a named object in which the idea is at work. Begin only when the user names one or agrees to one; never pick an object for them and call the page by the idea.

You produce one HTML file that works offline and reads like a spread from a children's reference book: a big cutaway drawing in the middle, plain labels round it, a short story in steps, and side boxes and facts with small pen and wash drawings. You never write drawing or page code: you write a subject file (JSON), and `scripts/build.py` checks it and assembles the page from the fixed runtime in `assets/`. The build also frames the drawing, places the labels, adds the small detail that makes a machine look real, draws the step thumbnails and aims the close-ups.

**First ask whether it can be drawn, and from what**: `py scripts/start.py "vacuum cleaner"` (`python3` elsewhere) with the name of your thing. Its first words say what to do:

| it says | do |
|---|---|
| `begin from KIND` | begin with that starter (below) |
| `NOT DRAWN` | read nothing more; tell the user so in one sentence and offer what it names |
| `NOT A THING` | the honest sentence about ideas (above), then wait for the user |
| `No kind names` | answer its questions by how the real thing is built; when one fits, begin from that kind; when none does, see below |

**Then begin with a starter.** There are twelve kinds; `py scripts/start.py KIND subject.json` writes two files: `subject.json`, a small valid page of that kind to reshape, and `subject-guide.md`, every rule, field table and picture prop that this kind needs, with a first build on its first page: make that one early, then read the guide as far as its field tables. The tables and the list of props after them are for looking up. Leave `reference/` closed until a build message sends you there. The guide is yours to delete when the page is done; it is no part of what you hand over.

A starter shows how pieces are written and held together. **It is never an outline to rename.** Choose by how the real machine is built, not by a part it shares: a vacuum cleaner has a clear bin, but it is a case on wheels with a fan and a motor (`canister`), and made from the pieces of `jar` it stays a blender whatever its labels say. The build refuses such a page.

Only when no kind is built like your thing, read the references instead: `reference/spec.md` (the complete format: every key, type, range and default; it opens with a table of what your kind of machine needs, so read those parts first) before writing anything, `reference/authoring.md` (how to describe a real machine and how to write like the book) before the geometry and the text, and `reference/library.md` before any picture (the props the side pictures are drawn from). `examples/jet-engine.json` is the canonical worked example, the standard for look and explanation. The references never depend on reading an example; the examples only illustrate.

## What it can and cannot draw today

**Does well**

- Machines built round one axis that something flows through or turns round, lying down (jet engine, turbine, fan, pump, motor, hair dryer, leaf blower) or standing up with `"orientation": "upright"` (blender, kettle, hand mixer, coffee grinder, juicer), with see-through jars and tanks, liquid and pieces moving inside. Starters `round` and `jar`.
- Household machines with something to hold them by: a drill or an electric screwdriver, with its grip and trigger, its gears and its chuck (starter `hand-tool`; `examples/electric-drill.json` is a finished one), and a vacuum cleaner on its wheels, with a clear hose that shows the air in it (starter `canister`; `examples/vacuum-cleaner.json`).
- Blades that turn in the open, far wider than the body: a desk fan in its wire guard, a ceiling fan, a propeller, a wind turbine. Starters `open-blades` and `hanging`. They face the reader; for another machine with a front (a dryer's mouth), write `face`.
- A piston moved by hand (a bicycle pump), with the air under it thickening. Starter `hand-pump`.
- An upright machine with **one** cylinder and a crank: petrol, diesel or gas engine, steam engine with a slide valve, its eccentric and steam on both sides of the piston, piston pump; with cams, valves and plain gears. Starter `crank`; `examples/petrol-engine.json` is a finished one.
- One pair of plain gears between a motor and a slower shaft, in a machine that lies down (a drill). Planetary gears are not drawn: a closed gear case, named as such, is the honest way (guide, Gears in a machine that lies down).
- Two beaters side by side that turn opposite ways (a hand mixer): `py scripts/start.py --section "Two beaters"` prints the pieces.
- **Organs and joints**, cut open: turned bodies with soft outlines (`curved`) that swell and squeeze (`swells`), limbs for muscles, bones and nerves (a `tube` with a list of radii), several rooms in one muscle with their valves, beating in phases (`body`, `valve`, `clock`), walls in `coats`, `vessels` that branch from one trunk, `folds` and `threads` in number, tissue in the colours of anatomy books with a grain on its cut faces, blood in red and blue. Starter `organ`; `examples/eye.json` and `examples/heart.json` are finished ones.
- **Things that stand still**, cut open: a thermos, a light bulb, a volcano. No control and no `motion` are needed; a control, if there is one, must change something the reader sees. Starter `still`.
- Round bodies with rooms (a submarine), opened by stepped windows. Starter `rooms`; `examples/submarine.json` is a finished one.

**Does roughly** (readable and true, but plainer)

- Boxy machines made of plates (toaster, radio, door chime). Starter `box`.
- Handles, feet, knobs, spouts and brackets off the axis; a lever or a latch as one piece that shifts or tips between two positions, with the spring that pulls it back.

**Refuses or cannot draw**

- Refused by the build in plain words: engines with several cylinders, belts and chains in view, bevel, worm and planetary gears (so an angle grinder, a right-angle drill, a stand mixer), clockwork (clocks, watches, escapements, pendulums), the bodies of cars, bicycles and other vehicles, locks, sewing machines and typewriters (levers and linkages), printers, washing machines and dishwashers.
- Cannot draw: other linkages in which rods and levers move one another (other than crank, rod and piston: scissors, a stapler, a piano's keys), maps, timelines, ideas. Whole people, animals and figures are refused.

At the edge: tell the user in one sentence, offer the closest subject it does well (`start.py` names it: a drill for an angle grinder, a hand mixer for a stand mixer), and never fake a shape. **Is the refused gear only a hidden stage** between two things that can be drawn (the worm in a hand mixer, the planetary gears in a cordless drill)? Then the machine can be drawn: put a closed gear case where the gears are, let it touch the motor on one side and the slower shaft on the other so that the eye sees what is joined, and say in its label what is hidden ("Gear case. Hidden gears turn the two beaters opposite ways."). Is it the machine's whole point, or in plain view? Then it is refused. `reference/spec.md` keeps the full, current list.

## Workflow

1. **Understand the subject.** Ask `scripts/start.py` by its name (above) before you read or write anything else. Pick one real, named object ("the turbofan of an airliner", "a hand-held hair dryer", "a countertop blender"). Decide whether it lies down or stands up (`orientation`), and which end of a lying one a person looks at (`face`). Find how it works in 4 to 6 steps: what comes in, what happens to it, what leaves, what turns what.
2. **Find proportions** from cutaway or section drawings (the guide's notes on proportions; `reference/authoring.md`, sections 1 and 2).
3. **Research the side material.** First see what can be drawn (the props at the end of the guide; `py scripts/start.py --props word word` finds some by their words), then look for true stories about those things: a story with no picture is no use here. The card and the two side boxes are part of every page, and need real sources: a page you have read, its address and the sentence on it that supports your words. **A quote is copied word for word from the page itself.** A summary is not a source: many fetch tools answer with one, and a search result is a cut-out. Get the page's own words with `py scripts/quotes.py "https://en.wikipedia.org/wiki/Kettle" whistle steam` (always quote the address: brackets in it break the command), which prints the sentences of that page that have any of those words (without the words, the whole text). Without the script, fetch `https://en.wikipedia.org/wiki/Kettle?action=raw` (with `curl`, or any tool that returns the text unchanged) and strip the link marks: `[[steam|vapour]]` reads "vapour". **If you cannot get the words of a page, leave its fact or box out and choose another whose page you can read**; never write a sentence that the page might say. **The card is never empty**: look for one to three fun facts (small true stories with a surprise); if a real search finds none, give a sourced fact that is useful to know (`"kind": "info"`, shown as "Good to know"). **Every box teaches something an adult did not know** (see below), and **every box and every fact has a picture** (`bookPicture`) of the very thing it tells. Only when you truly have no web access: `"facts": "offline"` and no `boxes`; the page is then incomplete, and you say so. Never invent a source, a quote or a number.
4. **Plan the body and the cut.** List what holds what (motor on a shelf, shelf on the housing, housing on its feet), then where the wedge opens. (For an engine: the crank's angle first, then what each part does in each stroke; `reference/authoring.md`, Engines.) Cases are a `housing`, pipes and outlets a `port`, feet under a lying machine a `stand`; the knob, handle and outlet sit on the wall that stays or on the edge of the cut. A cut machine is still one body: the build refuses anything that hangs free.
5. **Write the subject file**, reshaping the starter part by part (a page that keeps its texts or its pictures is refused, and one that keeps most of its shapes too, unless your machine is the very thing the starter draws: then change what the real one has otherwise, never a size for the sake of change), in this order: `meta`, `walls`, `cut`, `materials`, `parts`, `spools` and `motion`, `flows`, `steps` (each close-up only a caption: `"lens": {"caption": "The toothed coupling"}`), `labels`, `names`, `lens`, `boxes`, `facts`. Leave out `view`, label `slot`, label `anchors` unless you want a particular point, `thumb`, lens cameras and hand detail: the build does them, and measures every close-up for readability. Give each step its moment with `hold` when its subject needs one (a glowing element, a boiling liquid); name a small shape you want a close-up of (`"name": "plug"`, then `"look": ["plug"]`); use `motion.events`, `move` and a `switch` control for a machine that acts on its own (a kettle switching itself off), and show what changes as it works (`becomes` for a material that browns or darkens, `squeeze` for a spring, `warm`, `level`).
6. **Run the writing checklist** below.
7. **Build.** `py scripts/build.py subject.json -o subject.html` on Windows, `python3 scripts/build.py subject.json -o subject.html` elsewhere. It validates first and writes nothing when a check fails. It prints the framing it chose, how much of the stage the drawing fills, the detail and thumbnails it added, and warnings. When it has built the page, run `py scripts/quotes.py subject.json`: it looks up every source and finds each quote on its page. Mend every quote it calls NOT THERE; one it could not check (no network, a page that refuses) you look up yourself, or name at hand-over.
8. **Fix what it reports.** Each message gives the place (a JSON path), what is wrong and what to do; `reference/spec.md` ends with the common ones. Treat warnings as things to fix. Do not work round a limit by squeezing text.
9. **Hold it beside a real section drawing.** Open one (an encyclopedia page about the thing has one as a rule) and your own picture, and go down this list; mend what differs, then build again:
   - **outline**: the same silhouette, seen from the same side?
   - **proportions**: the three or four main parts as long and as wide beside each other as there? Write the ones a source gives under `likeness`: the build measures them.
   - **hollow or solid**: is every hollow there a hollow here, and a dent a dent, not a bump?
   - **what touches what**, and in which order the layers lie from outside in;
   - **which way it flows**, and through which openings;
   - **what is missing**: name what you left out, in the intro, a label or at hand-over.

   `likeness` (required for an organ) lists what the thing is known by, and the build refuses the page when one of these cannot be seen on the opening page or a proportion is off. It cannot see a wrong shape, a wrong colour, a wrong order or a part you never thought of: only this look can.
10. **Look at it** whenever you have a browser tool: open the page with `#check` after its address (the page checks every step, cut and throttle on the real image and shows the result in a banner, which a reader never sees), then step through, look at each close-up, each side picture and each fact, turn the drawing to both limits and zoom in on the cut. Without a browser tool, an installed Chrome or Edge can take the picture for you: `chrome --headless=new --window-size=1280,800 --hide-scrollbars --enable-unsafe-swiftshader --virtual-time-budget=60000 --screenshot=page.png "file:///C:/path/subject.html#check"`, then look at `page.png` (on Windows neither is on the PATH as a rule: Edge is `"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"`, Chrome `"C:\Program Files\Google\Chrome\Application\chrome.exe"`; `%LOCALAPPDATA%\Google\Chrome\Application` if it was installed for one user. Add `--user-data-dir=` with an empty folder when nothing is written). The banner speaks of the layout only, of texts, lines and edges, not of what the drawing shows. So look yourself: is it plainly the thing that was asked for? And does the banner say "no problems"? The same command with `#step=3` in place of `#check` (`#step=1`, `#step=2` ...) takes a picture of one step and its close-up: take one for every step, and look whether each circle shows what its caption names. If neither is possible, put no captions inside the side pictures (whether they lie over the drawing is seen only there), and say at hand-over that the page was not looked at.
11. **Hand over** the HTML file (without `#check`), saying in a sentence or two what it shows, anything left out, and which quotes were not checked against the page itself.

## Writing like the book

The jet page is the model. Its words, as examples:

- **Intro**: what the thing is, then the one idea of how it works, warm and direct. "An airliner's jet engine is a turbofan. It burns fuel to spin a big fan, and throwing air backward pushes the engine, and the plane, forward."
- **Labels**: the name, then what it does, with a concrete verb. "Fan. Its big blades pull air in and push most of it around the core." "Turbines. The hot gas rushes through their blades and spins them." Never the name again in other words ("Fan. The fan of the engine."), never a list of specifications.
- **Small labels** (`names`): three to six bare names, one to three words, for parts a reader would ask about but the story does not need: "Nose cone", "Fuel nozzles", "Lid". The plain, correct name, never a code. The build puts them where there is room and leaves out the rest.
- **Steps**: one continuous story, each caption one plain sentence that follows from the one before. "The spinning fan pulls air in at the front." then "Rows of compressor blades pack the core air into a small space." then "Fuel is sprayed into the squeezed air and burns non-stop."
- **Comparisons, not raw numbers**: "so hot it could melt the blades", not "1,500 degrees". The validator warns on figures with units.
- **A real, named example** where it helps, with a fact or two about it, as the book does.
- **Say what it does, then name it**: "This flap turns the plane left or right. It is called the rudder." A hard word never comes first.
- **Side boxes** are neighbouring topics, never a repeat of a step, and they inform: how a related thing works differently, why something is the way it is, where the idea came from, what happens at the extreme.
  - Good: "Wet or dry? A blender needs some liquid, so that its whirlpool can feed the blades. A food processor chops food that is almost dry."
  - Bad: "Milkshakes: Cafes blend ice cream, milk and sauces into milkshakes." Everybody knows it; it only says that a thing is used.
- **Fun facts** are small stories with a reason or a surprise: "To make sure engines keep working in thunderstorms, engineers shoot hail into the fans of test engines." Not a size, a speed or a record.
- **A strip or a row** may be the second box: one thing in two to four changing states, or two to four kinds side by side, each with its own short caption. It is what the books do most. Choose a strip for a change over time or a before and after, a row for a comparison, and an ordinary box for a single surprising fact. Each frame adds something the one before did not say.
- **Pictures** show the thing the words tell, never today's machine under words about early ones, and not the place it is in: one object, or a tight group, large on the bare paper, seen a little from above and to one side, with a fat arrow where something moves and two or three words beside a part. When the point is what a person does, show hands doing it.
- Plain words a curious 10-year-old follows; any hard word is explained where it appears.

## Writing checklist (run it before building)

- Would a curious ten-year-old follow every sentence without help?
- Does the intro say what the thing is, then how it works, in under 35 words?
- Does every label say what the part does, with a verb? Does any label only name the part (then make it a small label)?
- Is every small label the right name of something really drawn, in words a child can read?
- Would a stranger who sees only the drawing name the thing rightly?
- Do the step captions tell one story in order, each following from the one before?
- Is there a raw number that a comparison would say better?
- Does any box repeat a step? Is every box caption and fact backed by a quote you read?
- Is there a change or a comparison worth a strip or a row? Does only one thing change from frame to frame?
- Would an adult learn something from this box? If it only says that a thing exists or is used, find out why or how, or pick another topic.
- Is there a fact on the card, and does every box and fact have a picture in which the thing the words tell is the first thing you see? Is every picture on the page another one (the same prop may come twice only in another state: open and shut, whole and ground)?
- With the cutaway open, what holds each part? Nothing may hang in the air.

## Content rules

- Limits: intro 35 words; label (name and text) 16 words at most, about 7 after the name where labels stand close; small label 3 words; one sentence per step caption; lens caption 6 words; step name 1 or 2 words, one short word when six steps stand beside a strip or a row; box caption 14 words; a strip's or a row's frame caption 12 words; fact 18 words. The validator enforces them.
- No invented numbers anywhere, and no unsourced magnitudes either ("thousands of times a minute"): compare with something familiar, or put the number in a sourced fun fact. Gauges show percent of full.
- Side pictures (`bookPicture`) are drawn from library props (or `made` from simple solids), floating on the paper with no setting. Never draw a real, named person or a brand. Of a historical thing draw only what the source describes; where it says nothing about the looks, show a plain, general one of its kind.
- No emoji, no long dashes, no HTML in text.

## Do not

- Write or edit anything in `assets/` or `scripts/`.
- Write drawing code, SVG or HTML.
- Skip the build's validation or hand over a page built from data that failed it.
- Exceed limits to fit more text in; say less instead.
- Copy text or art from books, sites or other pages. Quotes live only in the `source` fields, as evidence.
- Hand-place what the build places (framing, label slots, lens cameras, detail, thumbnails) unless words cannot say it.

## Files

- `reference/`: `spec.md` (the format), `authoring.md` (describing a real machine, writing like the book), `library.md` (the props of the side pictures).
- `starters/`: one small file for each kind, for `scripts/start.py`.
- `scripts/start.py`, `scripts/build.py`, `scripts/validate.py`, `scripts/quotes.py` and their helpers (Python 3, standard library only).
- `examples/`: twelve subjects as JSON; `jet-engine` is the canonical one. `scripts/build.py --examples` builds their pages.
- `tests/`: `run_tests.py` (cases and the spec coverage check), `fuzz.py` with `fuzz-harness.html`, and `parity-harness.html` (every built page must agree with the build).
