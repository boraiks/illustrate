"""Begin a page: a small valid subject file of the right kind, and one guide with all that this kind needs to be read.

    py scripts/start.py                         the kinds, and which machines each is for
    py scripts/start.py "vacuum cleaner"        the kind for one machine, or that it cannot be drawn
    py scripts/start.py KIND subject.json       write subject.json (the starter) and subject-guide.md (what to read)
    py scripts/start.py --table loft coil       print field tables that the guide leaves out (a shape by its type)

The starter builds as it is. Every text in it stands in [square brackets] and says what belongs there; the build makes a draft
of it while the title is still one of these, and refuses the page when the title is written and other brackets, the starter's
pictures or most of its shapes are left. Standard library only.
"""
import json
import math
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
STARTERS = ROOT / "starters"
HOLD = re.compile(r"\[[^\[\]]{3,}\]")      # a text that still says what belongs there
SAME = 0.6          # so many of its shapes untouched, and the machine is still the starter's
ALIKE = 0.55        # so many of the starter's pieces still about where they were, and the machine still has the starter's outline

# for each kind: the machines it is for; the sections of spec.md and authoring.md it needs beside the common ones; the field
# tables beside those of the keys that its starter uses
KINDS = {
    "round": ("a round case lying down, with air or water through it or a motor in it: a hair dryer, a leaf blower, a water pump, a motor, a jet engine, a ducted fan",
              ["Gears in a machine that lies down"], ["3.", "4.", "5.", "5f."], ["shape:port", "shape:coil", "shape:handle", "shape:plate", "shape:tube", "shape:cylinder", "shape:box", "glow", "axis", "link-gears", "cycle", "shape:gear"]),
    "hand-tool": ("a motor in a case that is held by a grip below it, with gears and a turning tool at its front: a drill, an electric screwdriver, an impact driver",
                  ["Gears in a machine that lies down"], ["3.", "5.", "5f."], ["shape:port", "shape:handle", "shape:blades", "shape:toothed", "wound"]),
    "canister": ("a case on wheels that draws air in through a hose: a vacuum cleaner, a dust extractor",
                 [], ["3.", "4.", "5.", "5f."], ["shape:port", "shape:box", "shape:stand", "shape:coil"]),
    "jar": ("a base and a jar, a tank or a bowl on it, standing, with food or liquid in it: a blender, a kettle, a mixer, a coffee grinder, a juicer. Not for every machine with a bin",
            ["What a liquid's motion looks like", "Moments, events and parts that move"], ["3.", "5.", "5b."], ["contents-pieces", "shape:toothed"]),
    "box": ("a case with flat sides: a toaster, a radio, a door chime, a clock radio",
            ["Machines that are not round", "Moments, events and parts that move"], ["5e."], ["shape:knob", "shape:array", "small"]),
    "crank": ("one upright cylinder with a piston, a rod and a crank: a petrol, diesel or gas engine, a steam engine, a piston pump",
              ["Machines with more than one axis", "Moments, events and parts that move"], ["5c."], ["link-follower", "link-gears", "shape:cam", "shape:gear", "shape:port"]),
    "rooms": ("a round hull or body with rooms in it, lying down: a submarine, an airship's cabin, a tank wagon",
              ["Windows: a skin opened in several places"], ["5d."], ["shape:array", "small"]),
    "open-blades": ("blades that turn in the open, lying down: a desk fan, a wind turbine, a propeller", ["Blades in the open"], ["3.", "4.", "5."], ["shape:toothed"]),
    "hanging": ("blades that hang from above: a ceiling fan", ["Blades in the open"], ["3.", "4.", "5."], ["shape:array", "small"]),
    "hand-pump": ("a piston pushed to and fro by hand: a bicycle pump, a soap pump, a syringe, a water pistol",
                  ["A piston moved by hand", "Moments, events and parts that move"], ["3.", "5."], ["shape:contents"]),
}
# the machines that belong to each kind, as a request or a title names them (the last of these words in it counts)
WORDS = {
    "round": "hair ?dryer|blow ?dryer|heat gun|(?:leaf |air )?blower|(?:water |garden |pool |centrifugal |fuel |electric |submersible |circulation )?pump|motor|generator|dynamo|alternator|(?:jet |rocket |turbofan |turbojet |turboprop )engine|turbofan|turbojet|turboprop|ducted fan|duct fan|exhaust fan|extractor fan|(?:gas |steam |water )turbine|turbine|turbocharger|compressor|torch|flashlight|electric toothbrush",
    "hand-tool": "(?:hand |cordless |electric |power |hammer |impact |pistol-grip )*drill(?:[- ]driver)?|(?:electric |cordless |power )+screwdriver|(?:cordless |electric )*impact (?:driver|wrench)",
    "canister": "(?:canister |cylinder |household |electric |hand-?held |hand |cordless )*vacuum(?: cleaner)?|hoover|shop ?vac|dust extractor",
    "jar": "blender|smoothie maker|kettle|mixer|(?:coffee |spice |pepper )?grinder|juicer|food processor|coffee (?:maker|machine)|humidifier|water heater|boiler|percolator",
    "box": "toaster|radio|door ?(?:chime|bell)|loudspeaker|speaker|space heater|fan heater",
    "crank": "(?:petrol|gasoline|diesel|gas|steam|stirling|four-stroke|combustion|piston) engine|(?:piston|reciprocating|steam) (?:water )?pump",
    "rooms": "submarine|submersible|airship|zeppelin|tank wagon|space ?station|bathyscaphe",
    "open-blades": "(?:desk |table |pedestal |standing |floor |electric |cooling )*fan|wind ?(?:turbine|mill)|propeller|ship's screw",
    "hanging": "ceiling fan",
    "hand-pump": "(?:bicycle|bike|floor|foot|hand|tyre|tire|soap|ball|air ?bed|stirrup)(?: air| water)? pump|soap dispenser|syringe|water (?:pistol|gun)|plunger pump|spray bottle",
}
# what to make of one that is less obvious
HINTS = {
    "vacuum(?! pump)": "The hose comes in at s = 0, then the bag or the bin, a filter, the fan, the motor, and the air leaves at the back. A hand-held one has no hose, no wand and no wheels: take them away, and its nozzle is the front of the case. `examples/vacuum-cleaner.json` is a finished page.",
    "hoover": "The hose comes in at s = 0, then the bag or the bin, a filter, the fan, the motor, and the air leaves at the back.",
    "drill": "With a cord it has one pair of plain gears, as the starter has. A cordless one mostly has planetary gears, which are not drawn: give it a closed gear case, and a battery under the grip (guide, Gears in a machine that lies down, and Handles). `examples/electric-drill.json` is a finished page.",
    "screwdriver": "As a drill with a short blade in place of the bit; with a battery it mostly has planetary gears: draw a closed gear case (guide, Gears in a machine that lies down).",
    "dryer": "Air goes straight through its case, so the kind is this one and not `hand-tool`; its handle is a plate that hangs at phi 90, with the switch on it.",
    "blower": "As a hair dryer without the heater: a fan at the inlet, a long outlet pipe, a handle on top.",
    "torch": "The bulb and its mirror at the right end (\"face\": \"end\"), the batteries behind it; no fan, no flow of air.",
    "flashlight": "The bulb and its mirror at the right end (\"face\": \"end\"), the batteries behind it; no fan, no flow of air.",
}
SPEC = ["Frame and units", "What the build does for you", "Materials and roles", "Shapes", "One body", "Pictures", "Strips and rows", "Limits in one place"]
AUTHORING = ["1.", "2.", "6.", "7.", "8.", "10.", "Pitfalls"]       # (section 9, on writing, is in SKILL.md)
TABLES = ["top", "meta", "cut", "material", "spool", "motion", "drive", "q-table", "q-lag", "q-sum", "q-mul", "q-abs", "gauge", "hand", "part", "radius-wall", "flow-band", "flow-path", "flow-part", "label", "name",
          "step", "step-flow", "mark-turn", "mark-push", "lens-look", "lens-top", "box", "box-wide", "frame-strip", "frame-row", "source", "book-scene", "book-note", "solid", "fact"]


def load(kind):
    return json.loads((STARTERS / (kind + ".json")).read_text(encoding="utf-8"))


# ---------------- what is still the starter's (asked by validate.py) ----------------
def held(v, path=""):
    """[(path, text)] of the texts that still say what belongs there"""
    if isinstance(v, str):
        return [(path, v)] if HOLD.search(v) else []
    if isinstance(v, dict):
        return [x for k, w in v.items() for x in held(w, "%s/%s" % (path, k) if path else str(k))]
    if isinstance(v, list):
        return [x for i, w in enumerate(v) for x in held(w, "%s/%d" % (path, i))]
    return []


def named(title, kind=None):
    """the kind whose list names this machine (or: is it on the list of this kind?); None when no list does. "The fan of a hair dryer" is a fan"""
    import mech
    t, best = mech.heads(title), None
    for k, w in WORDS.items():
        for m in re.finditer(r"\b(?:%s)(?=e?s?\b)" % w, t):
            if best is None or (m.end(), m.end() - m.start()) > best[:2]:
                best = (m.end(), m.end() - m.start(), k)
    return bool(best and best[2] == kind) if kind else best and best[2]


def places(d):
    """every drawn piece as (type, name, the box it fills, measured by the size of the whole machine)"""
    import copy
    import expand
    import mech
    import outline as OL

    class Quiet:
        errors, warnings, notes = [], [], []

        def err(self, *a):
            pass
        warn = err
    d = copy.deepcopy({k: d[k] for k in ("walls", "cut", "parts", "spools", "axes", "links", "cycle", "orientation") if k in d})
    expand.expand(Quiet(), d, lambda *a: True)
    if d.get("axes"):
        mech.attach(d)
    got = []
    for p in d["parts"]:
        for s in p["shapes"]:
            q = OL.sample_parts(dict(d, parts=[dict(p, shapes=[s])]), 0.5, 12)
            if q:
                got.append((s["type"], s.get("name") or p["id"], [f(a[i] for a in q) for i in range(3) for f in (min, max)]))
    lo, hi = [min(g[2][2 * i] for g in got) for i in range(3)], [max(g[2][2 * i + 1] for g in got) for i in range(3)]
    L = max(max(b - a for a, b in zip(lo, hi)), 1e-6)
    return [(t, n, [(b[j] - lo[j // 2]) / L for j in range(6)]) for t, n, b in got]


def kept(now, was):
    """the starter's pieces of which this machine still has one of the same type, about as large and about where it was"""
    def share(a, b):
        r = 1.0
        for i in (0, 2, 4):
            r *= max(0.0, min(a[i + 1], b[i + 1]) - max(a[i], b[i]) + 0.02) / (max(a[i + 1], b[i + 1]) - min(a[i], b[i]) + 0.02)
        return r ** (1 / 3)
    left, out = list(now), []
    for t, n, b in was:
        q = max((x for x in left if x[0] == t), key=lambda x: share(x[2], b), default=None)
        if q and share(q[2], b) >= 0.6:
            left.remove(q)
            out.append(q[1])
    return out


def another(R, d):
    """a starter bent into a machine of another kind: the title names one thing, the drawing still shows the other"""
    title, own = str(d["meta"]["title"]), d.get("starter")
    if HOLD.search(title) or own and named(title, own):
        return
    right = named(title)
    if not right and not own:
        return
    now = places(d)
    for k in [own] if own else [k for k in KINDS if k != right]:
        was = places(load(k))
        same = kept(now, was)
        if len(same) < ALIKE * len(was):
            continue
        what = "the title says %s, but the drawing still has the outline of the starter `%s` (%s): %d of its %d pieces stand about where they stood (%s)" % (title, k, KINDS[k][0].split(": ")[-1].split(". ")[0], len(same), len(was), ", ".join(same))
        if right:       # (a file that names no starter may be like one by chance: only a warning then)
            (R.err if own else R.warn)("parts", what, "Such a machine begins from `%s`: py scripts/start.py %s other.json, and draw its own outline. New names on another machine's pieces make a false picture." % (right, right))
        else:
            R.warn("parts", what, "Look at a cutaway drawing of the real thing. If its outline is another, draw that one, from the kind that is built like it (py scripts/start.py lists them); if nothing is near, tell the user so.")
        return


def shapes(d):
    return [json.dumps({k: v for k, v in s.items() if k not in ("name", "material", "materials")}, sort_keys=True)
            for p in d.get("parts") or [] if isinstance(p, dict) for s in p.get("shapes") or [] if isinstance(s, dict)]


def still(R, d):
    """is this file a draft (its title is not written yet)? A finished one may keep nothing of a starter"""
    left = held({k: d.get(k) for k in ("meta", "parts", "labels", "names", "steps", "lens", "boxes", "facts", "motion", "systems")})
    title = (d.get("meta") or {}).get("title") if isinstance(d.get("meta"), dict) else None
    if isinstance(title, str) and HOLD.search(title):
        R.warn("meta/title", "THIS IS A DRAFT, NOT A PAGE TO SHOW: %d texts still stand in [square brackets] and say what belongs there" % len(left),
               "Shape the machine first and build as often as you like; then write every text, the title last. Once the title is written, the build refuses what is left of the starter.")
        return True
    if left:
        R.err(left[0][0], "%d text%s still say%s what belongs there: %s" % (len(left), "" if len(left) == 1 else "s", "s" if len(left) == 1 else "", ", ".join(p for p, _ in left[:8]) + (" and more" if len(left) > 8 else "")),
              "Write them; nothing in [square brackets] may stay on a finished page.")
    kind = d.get("starter")
    if kind is None:
        return False
    if kind not in KINDS:
        R.err("starter", "there is no starter %r" % (kind,), "Leave the key as scripts/start.py wrote it: one of %s." % ", ".join(KINDS))
        return False
    s = load(kind)
    for i, (path, pic, own) in enumerate([("boxes/%d" % i, b.get("bookPicture"), s["boxes"][i]["bookPicture"]) for i, b in enumerate(d.get("boxes") or []) if i < 2 and isinstance(b, dict)]
                                         + [("facts/%d" % i, f.get("bookPicture"), s["facts"][0]["bookPicture"]) for i, f in enumerate(d.get("facts") or []) if isinstance(f, dict)]):
        if isinstance(pic, dict) and pic.get("items") == own["items"]:
            R.err(path + "/bookPicture", "the picture is still the starter's cardboard box", "Draw the very thing the words tell about, from the props of the guide or \"made\" from solids.")
    old, now = set(shapes(s)), shapes(d)
    who = [x.get("name") or "a %s of '%s'" % (x.get("type"), p.get("id")) for p in d.get("parts") or [] if isinstance(p, dict) for x in p.get("shapes") or [] if isinstance(x, dict)]
    same = [n for n, x in zip(who, now) if x in old]
    if now and len(same) >= SAME * len(now):
        R.err("parts", "the machine is still the starter's: %d of its %d shapes are as they were (%s)" % (len(same), len(now), ", ".join(same)),
              "Give at least %d more of them the sizes and the outline of the real object you chose, and add the pieces it has. The starter only shows how the pieces hold together." % (len(same) - math.ceil(SAME * len(now)) + 1))
    return False


# ---------------- the guide ----------------
def sections(name):
    """{heading: text} of a reference file: each heading with what stands under it up to the next one"""
    text = (ROOT / "reference" / name).read_text(encoding="utf-8")
    text = re.sub(r"<!-- fields:begin.*?fields:end -->", "", text, flags=re.S)
    out, at = {}, [(m.start(), m.group(1)) for m in re.finditer(r"^#{2,3} (.+)$", text, re.M)]
    for i, (p, h) in enumerate(at):
        out[h] = text[p:at[i + 1][0] if i + 1 < len(at) else len(text)].strip()
    return out


def pick(have, want):
    got = []
    for w in want:
        h = next((h for h in have if h == w or h.startswith(w)), None)
        if h is None:
            raise SystemExit("the guide names a section that is not there: " + w)
        if h not in got:
            got.append(h)
    return got


def used(d):
    """the field tables of the keys a subject uses"""
    out = []

    def add(k):
        if k not in out:
            out.append(k)
    for k, t in (("axes", "axis"), ("links", "link-slider"), ("cycle", "cycle"), ("systems", "system")):
        if d.get(k):
            add(t)
    q = (d.get("motion") or {}).get("quantities") or {}
    for v in q.values():
        add({"pos": "q-abs"}.get(v["type"], "q-" + v["type"]))
    if (d.get("motion") or {}).get("events"):
        add("event")
    for p in d["parts"]:
        if "move" in p:
            add("move")
        for s in p["shapes"]:
            t = {"cone": "cylinder"}.get(s["type"], s["type"])
            add("shape:" + t)
            for k, n in (("wound", "wound"), ("feet", "housing-feet"), ("vents", "vents"), ("former", "former"), ("windows", "window"), ("flange", "port-flange"), ("pieces", "contents-pieces"), ("clamps", "clamps"), ("shapes", "small")):
                if k in s and not (t == "stand" and k == "feet"):
                    add(n)
            if t == "stand":
                add("stand-plate")
    if any("sweep" in s for s in d["steps"]):
        add("sweep")
    return out


LEAVE = {"sidePictures", "view"}, {"axes", "links", "cycle", "about", "rides"}        # keys that no guide needs, and those only of a machine with a crank or gears


def linked(kind, d):
    return bool(d.get("links")) or "link-gears" in KINDS[kind][3]


def rows_of(key, crank=True):
    import fields
    _, title, rows, snip = next(s for s in fields.SECTIONS if s[0] == key)
    return title, [r for r in rows if r[0] != "type" and not (key == "top" and r[0] in LEAVE[0]) and (crank or r[0] not in LEAVE[1] or not (key == "top" or key.startswith("shape:") or key == "small"))], snip


def line(r):
    k, t, dflt, about = r
    return "- `%s`: %s%s%s" % (k, t, "" if dflt == "none" else "; required" if dflt == "required" else "; default " + dflt, ". " + about if about else "")


def table(key, shared=(), crank=True):
    """one field table, a line for each key; the keys that many shapes share only by their names"""
    title, rows, _ = rows_of(key, crank)
    also = [r[0] for r in rows if r in shared]
    return "**%s**%s\n" % (title, " and " + ", ".join("`%s`" % k for k in also) if also else "") + "\n".join(line(r) for r in rows if r not in shared)


def props():
    """the picture library in one line a prop"""
    P = json.loads((HERE / "props.json").read_text(encoding="utf-8"))
    groups = {}
    for n, p in P["props"].items():
        if p["group"] != "People":
            own = ", ".join(k + (" (%s)" % v[5:].replace("|", ", ") if v.startswith("enum:") else "") for k, v in p["params"].items() if isinstance(v, str) and k != "color")
            groups.setdefault(p["group"], []).append("`%s` %s%s" % (n, p["about"], " [%s]" % own if own else ""))
    return "Colours (most props take a `color`): %s. Surfaces of solids: %s.\n\n" % (", ".join(P["paints"]), ", ".join(P["surfaces"])) + "\n\n".join("**%s**: %s." % (g, "; ".join(L)) for g, L in groups.items())


def guide(kind, subject="subject.json"):
    about, spec, authoring, more = KINDS[kind]
    d, S, A = load(kind), sections("spec.md"), sections("authoring.md")
    s_, a_ = pick(S, SPEC[:-3] + spec + SPEC[-3:]), pick(A, AUTHORING[:2] + authoring + AUTHORING[2:])
    tabs = []
    for k in TABLES[:TABLES.index("part") + 1] + used(d) + more + TABLES[TABLES.index("part") + 1:]:
        if k not in tabs:
            tabs.append(k)
    count = {}
    for k in tabs:
        if k.startswith("shape:"):
            for r in rows_of(k, linked(kind, d))[1]:
                count[r] = count.get(r, 0) + 1
    shared = [r for r, n in count.items() if n >= 3]
    import fields
    rest = [s[0] for s in fields.SECTIONS if s[0] not in tabs and s[0] not in ("scene", "scene-place", "scene-item", "thumb", "view", "lens-raw", "show", "lens-turn", "lens-flow")]
    out = pathlib.PurePath(subject).with_suffix(".html").name
    top = """# Guide: %s

For %s.

**Read this file from here to its end, and nothing else before the first build.** It holds every section and every field table that this kind of page needs.

- Skip `reference/spec.md`, `reference/authoring.md` and `reference/library.md`: what you need of them is below. Open one only when a build message names a section.
- A field table that is not here: `py scripts/start.py --table loft coil` prints it. There are also: %s.
- Skip the examples and the code. `SKILL.md` you have read.
- This file is a help for writing, no part of the page: delete it when the page is done.

**Is this the right kind?** It is for what the line above names. If your machine only shares a part with it (a bin, a handle, a motor), stop and run `py scripts/start.py "name of the machine"`. The starter shows how pieces are written and held together. It is not an outline to rename: a page whose title names another machine while its pieces stand where the starter's stood is refused.

**In this order**

1. `%s` is a complete, valid file of this kind. Shape the machine first: sizes, parts and pieces of the real object you chose, from the notes on proportions below. Take away what it does not have, add what it has. How far: every piece gets the real object's own numbers; when 6 in 10 or more are still exactly the starter's, the finished page is refused.
2. Build after each large change: `py scripts/build.py %s -o %s` (`python3` elsewhere). While the title stands in [square brackets] the build makes a draft, so that you can look at the shape before you write.
3. Then the words: every text in [square brackets] says what belongs there. The two boxes and the facts need pages you have read, and a sentence copied word for word: `py scripts/quotes.py ADDRESS word word` prints a page's own sentences with those words, `py scripts/quotes.py %s` checks yours.
4. The pictures of the boxes and the facts: the thing the words tell about, from the props at the end of this guide or `made` from solids.
5. The title last. From then on the build refuses what is left of the starter: brackets, its cardboard boxes, its shapes if most of them are untouched.
""" % (kind, about, ", ".join(k.replace("shape:", "") for k in rest), subject, subject, out, subject)
    bare = lambda t: re.sub(r"^(#+ )\d+[a-z]?\. ", r"\1", t)        # (the numbers of authoring.md's sections: a guide has only some of them)
    parts = [top] + [S[h] for h in s_] + [bare(A[h]) for h in a_] + ["## Field tables\n\nEach line: the key, its type or range, required or its default, what it does. Every shape begins with its `type`.\n\n**Keys that many shapes share** (each shape's line says which it takes)\n" + "\n".join(line(r) for r in shared) + "\n\n" + "\n\n".join(table(k, shared if k.startswith("shape:") else (), linked(kind, d)) for k in tabs),
                                                              "## Props for the pictures\n\nEach as `{\"prop\": \"name\", \"at\": [x, z], \"turn\": degrees, \"scale\": 1}` with its own keys; sizes are the real ones, in metres.\n\n" + props()]
    return "\n\n".join(parts) + "\n"


def find(title):
    """what to begin one named machine from, in a few printed lines"""
    import mech
    class Said:
        errors = None

        def err(self, path, what, todo):
            self.errors = self.errors or "%s. %s" % (what, todo)
        warn = lambda self, *a: None
    R, t = Said(), mech.heads(title)
    mech.scope(R, {"meta": {"title": title}, "links": {"any": {"type": "slider"}}})
    if R.errors:
        print("NOT DRAWN: %s" % R.errors)
        return 1
    k = named(title)
    if k:
        print("%s: begin from `%s`.%s\nThen: py scripts/start.py %s subject.json" % (title, k, "".join(" " + h for w, h in list(HINTS.items()) if re.search(r"\b%s\b" % w, t))[:600], k))
        return 0
    print("No kind names %s. Look at a cutaway drawing of one and choose by how it is built, not by a part they share:\n%s" % (title, CHOOSE))
    return 0


CHOOSE = """
  Does a round body lie along one line, with a motor in it or something streaming through?   round
  Is it held by a grip below its motor, with a turning tool at its front?                    hand-tool
  Does its case roll on wheels and draw air in through a hose?                               canister
  Does it stand on a base, with food or liquid in a vessel?                                  jar
  Are its sides flat?                                                                        box
  Does a crank move one upright piston?                                                      crank
  Does a hand push a piston?                                                                 hand-pump
  Do its blades turn in free air?                                                            open-blades, or hanging
  Is it a long round hull with rooms or tanks in it?                                         rooms

None of these: read reference/spec.md, What this skill can and cannot draw today. Draw it without a starter if it is there; if not, tell
the user so in one sentence and offer the nearest subject that is. A starter gives the way pieces are written, never the outline: a
machine of another kind made from its pieces under new names is a false picture, and the build refuses it."""


def tables(k):
    """the field tables that a word may mean: "box" is the shape and the side box, "array.shapes" a list inside a shape"""
    import fields
    flat = lambda t: re.sub(r"[\[\]]|\.NAME", "", t.lower())
    return [key for key, title, _, _ in fields.SECTIONS if key in (k, "shape:" + k) or flat(title) == flat(k) or re.match(r"shape: (?:\w+ and )?%s\b" % re.escape(k.lower()), title) or flat(title).split(" ")[0] == flat(k)]


def main(argv):
    if len(argv) == 1:
        print("Can it be drawn at all, and from what? Ask by its name first: py scripts/start.py \"vacuum cleaner\"\n\nThe kinds:\n")
        for k, v in KINDS.items():
            print("  %-12s %s" % (k, v[0]))
        print("\nWhen yours is not named, choose by how it is built, not by a part they share:\n%s\n\nThen: py scripts/start.py KIND subject.json" % CHOOSE)
        return 0
    if argv[1] == "--table" and len(argv) > 2:
        import fields
        have = [s[0] for s in fields.SECTIONS]
        for k in argv[2:]:
            got = sorted(tables(k), key=lambda q: not q.startswith("shape:"))
            print("\n".join(table(q) + "\nExample: %s\n" % rows_of(q)[2] for q in got) if got else "There is no table %s. There are: %s\n" % (k, ", ".join(h.replace("shape:", "") for h in have)))
        return 0
    if len(argv) == 2 and argv[1] not in KINDS and not argv[1].startswith("-") and not argv[1].endswith(".json"):
        return find(argv[1])
    if len(argv) != 3 or argv[1] not in KINDS or not argv[2].endswith(".json"):
        print("ERROR: say which kind and where, for example: py scripts/start.py round subject.json (kinds: %s)" % ", ".join(KINDS))
        return 2
    to = pathlib.Path(argv[2])
    g = to.with_name(to.stem + "-guide.md")
    for p in (to, g):
        if p.exists():
            print("ERROR: %s is there already; nothing was written" % p)
            return 2
    to.parent.mkdir(parents=True, exist_ok=True)
    to.write_text((STARTERS / (argv[1] + ".json")).read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    text = guide(argv[1], to.name)
    g.write_text(text, encoding="utf-8", newline="\n")
    print("OK: wrote %s (the starter) and %s (%d KB: the one thing to read now, all of it; it is yours to delete when the page is done)" % (to, g, round(len(text.encode("utf-8")) / 1000)))
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE))
    sys.exit(main(sys.argv))
