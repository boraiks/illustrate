"""Begin a page: a small valid subject file of the right kind, and one guide with all that this kind needs to be read.

    py scripts/start.py                         the kinds, and which machines each is for
    py scripts/start.py KIND subject.json       write subject.json (the starter) and subject-guide.md (what to read)
    py scripts/start.py --table loft coil       print field tables that the guide leaves out

The starter builds as it is. Every text in it stands in [square brackets] and says what belongs there; the build makes a draft
of it while the title is still one of these, and refuses the page when the title is written and other brackets, the starter's
pictures or most of its shapes are left. Standard library only.
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
STARTERS = ROOT / "starters"
HOLD = re.compile(r"\[[^\[\]]{3,}\]")      # a text that still says what belongs there
SAME = 0.6          # so many of its shapes untouched, and the machine is still the starter's

# for each kind: the machines it is for; the sections of spec.md and authoring.md it needs beside the common ones; the field
# tables beside those of the keys that its starter uses
KINDS = {
    "round": ("a round case lying down, with air or water through it: a hair dryer, a water pump, a motor, a drill, a jet engine, a ducted fan", [], ["3.", "4.", "5."], ["shape:port", "shape:coil", "glow"]),
    "jar": ("a base with a motor and a jar, a tank or a bowl on it, standing: a blender, a kettle, a mixer, a coffee grinder, a juicer",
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
    same = sum(x in old for x in now)
    if now and same >= SAME * len(now):
        R.err("parts", "the machine is still the starter's: %d of its %d shapes are as they were" % (same, len(now)),
              "Give it the proportions, the pieces and the outline of the real object you chose. The starter only shows how the pieces hold together.")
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
            for k, n in (("feet", "housing-feet"), ("vents", "vents"), ("former", "former"), ("windows", "window"), ("flange", "port-flange"), ("pieces", "contents-pieces"), ("clamps", "clamps"), ("shapes", "small")):
                if k in s and not (t == "stand" and k == "feet"):
                    add(n)
            if t == "stand":
                add("stand-plate")
    if any("sweep" in s for s in d["steps"]):
        add("sweep")
    return out


LEAVE = {"sidePictures", "view"}, {"axes", "links", "cycle", "about", "rides"}        # keys that no guide needs, and those only of a machine with a crank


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
            for r in rows_of(k, bool(d.get("links")))[1]:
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

**In this order**

1. `%s` is a complete, valid file of this kind. Shape the machine first: sizes, parts and pieces of the real object you chose, from the notes on proportions below. Take away what it does not have, add what it has.
2. Build after each large change: `py scripts/build.py %s -o %s` (`python3` elsewhere). While the title stands in [square brackets] the build makes a draft, so that you can look at the shape before you write.
3. Then the words: every text in [square brackets] says what belongs there. The two boxes and the facts need pages you have read, and a sentence copied word for word.
4. The pictures of the boxes and the facts: the thing the words tell about, from the props at the end of this guide or `made` from solids.
5. The title last. From then on the build refuses what is left of the starter: brackets, its cardboard boxes, its shapes if most of them are untouched.
""" % (kind, about, ", ".join(k.replace("shape:", "") for k in rest), subject, subject, out)
    parts = [top] + [S[h] for h in s_] + [A[h] for h in a_] + ["## Field tables\n\nEach line: the key, its type or range, required or its default, what it does. Every shape begins with its `type`.\n\n**Keys that many shapes share** (each shape's line says which it takes)\n" + "\n".join(line(r) for r in shared) + "\n\n" + "\n\n".join(table(k, shared if k.startswith("shape:") else (), bool(d.get("links"))) for k in tabs),
                                                              "## Props for the pictures\n\nEach as `{\"prop\": \"name\", \"at\": [x, z], \"turn\": degrees, \"scale\": 1}` with its own keys; sizes are the real ones, in metres.\n\n" + props()]
    return "\n\n".join(parts) + "\n"


def main(argv):
    if len(argv) == 1:
        print("Pick the kind that is nearest to your machine:\n")
        for k, v in KINDS.items():
            print("  %-12s %s" % (k, v[0]))
        print("\nThen: py scripts/start.py KIND subject.json")
        return 0
    if argv[1] == "--table" and len(argv) > 2:
        import fields
        have = [s[0] for s in fields.SECTIONS]
        for k in argv[2:]:
            k = k if k in have else "shape:" + k
            print(table(k) + "\nExample: %s\n" % rows_of(k)[2] if k in have else "There is no table %s. There are: %s\n" % (k[6:], ", ".join(h.replace("shape:", "") for h in have)))
        return 0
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
    print("OK: wrote %s (the starter) and %s (%d KB: the one thing to read now, all of it)" % (to, g, round(len(text.encode("utf-8")) / 1000)))
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE))
    sys.exit(main(sys.argv))
