"""Run the validator against broken variants of the jet engine example and against good ones.

    py tests/run_tests.py        (python elsewhere)

Each file in tests/cases/ is a variant: a patch applied to examples/jet-engine.json, and either the words the
validator must report ("expect") or "pass" when the variant must be accepted. Exit code 1 if any case fails.
"""
import copy
import json
import math
import os
import pathlib
import sys
import re
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))
import validate  # noqa: E402


def walk(d, path):
    keys = [int(k) if k.lstrip("-").isdigit() else k for k in path.split("/")]
    for k in keys[:-1]:
        d = d[k]
    return d, keys[-1]


def apply(d, ops):
    for op in ops:
        if "set" in op:
            p, k = walk(d, op["set"]); p[k] = op["value"]
        elif "delete" in op:
            p, k = walk(d, op["delete"]); del p[k]
        elif "append" in op:
            p, k = walk(d, op["append"]); p[k].append(op["value"])
        elif "copy" in op:
            p, k = walk(d, op["copy"]); p[k].append(copy.deepcopy(p[k][op.get("index", 0)]))
    return d


BUILT = {}
NAMED = ("jet-engine", "ducted-fan", "hair-dryer", "water-pump", "blender", "kettle", "electric-drill", "vacuum-cleaner")      # built without small labels too


def built(name, **change):
    """an example as the build resolves it, optionally with some keys changed (None: left out): worked out once and kept,
    because several tests look at the same pages. Do not change what you get"""
    k = name + json.dumps(change, sort_keys=True)
    if k not in BUILT:
        d = json.loads((ROOT / "examples" / (name + ".json")).read_text(encoding="utf-8"))
        d.update(change)
        kept = validate.LIMITS["named"]
        if "names" in change:       # looked at without its small labels, to compare: how much is named is not the point then
            validate.LIMITS["named"] = (0, 0)
        BUILT[k] = validate.validate({q: v for q, v in d.items() if q not in change or v is not None})[1]
        validate.LIMITS["named"] = kept
    return BUILT[k]


def aside(job):
    """one of the longer tests, in a process of its own: (what it printed, how many failed)"""
    import contextlib
    import io
    name, pages = job
    BUILT.update(pages)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        failed = globals()[name]()
    return out.getvalue(), failed


def build_one(job):
    name, change = job
    return name + json.dumps(change, sort_keys=True), built(name, **change)


def one(name):
    """run one case (or one example, "=name"); returns (line, failed, the key sets the validator asked about,
    an example's resolved page)"""
    seen = {}
    orig = validate.check_keys

    def spy(R, path, obj, allowed, required):
        seen.setdefault(frozenset(allowed), path)
        return orig(R, path, obj, allowed, required)
    validate.check_keys = spy
    try:
        load = lambda n: json.loads((ROOT / "examples" / (n + ".json")).read_text(encoding="utf-8"))
        if name.startswith("="):
            R, page = validate.validate(load(name[1:]))
            bad = R.errors or R.warnings       # the examples are the model: they build without a single warning
            return ("FAIL" if bad else "PASS") + "  example %s is valid, without warnings" % name[1:] + (": " + bad[0] if bad else ""), bool(bad), seen, page
        case = json.loads((HERE / "cases" / (name + ".json")).read_text(encoding="utf-8"))
        R, _ = validate.validate(apply(load(case.get("base", "jet-engine")), case["patch"]))
    finally:
        validate.check_keys = orig
    if "warn" in case:
        ok = not R.errors and any(case["warn"] in w for w in R.warnings)
        why = "" if ok else " (expected a warning '%s', got: %s)" % (case["warn"], (R.errors or R.warnings or ["nothing"])[0])
    elif case["expect"] == "pass":
        ok = not R.errors
        why = "" if ok else " (got: %s)" % R.errors[0]
    else:
        ok = any(case["expect"] in e for e in R.errors)
        why = "" if ok else " (expected '%s', got: %s)" % (case["expect"], R.errors[0] if R.errors else "no error")
    return ("PASS" if ok else "FAIL") + "  " + name + ": " + case["about"] + why, not ok, seen, None


def field_tests():
    """the still lines of a magnetic field: what the author may write, what the build works out, and where they show"""
    import free as FR
    import outline as OL
    bad = 0

    def say(ok, what, got=""):
        print(("PASS" if ok else "FAIL") + "  field lines: " + what + ("" if ok else ": %s" % (got,)))
        return not ok
    start_ = json.loads((ROOT / "starters" / "free.json").read_text(encoding="utf-8"))
    F = {"id": "pull", "kind": "magnetic", "of": "return-spring", "north": "up"}

    def tried(field, step=None, base=start_, **more):
        """the starter with a field round its spring, named by its first step"""
        d = copy.deepcopy(base)
        d["fields"] = field if isinstance(field, list) else [dict(F, **field)]
        d["steps"][0]["fields"] = ["pull"] if step is None else step
        d.update(more)
        return validate.validate(d)
    # what is refused, each with a word that says why
    turning = copy.deepcopy(start_)
    turning["parts"].append({"id": "rotor", "name": "Rotor", "move": {"turns": 1, "hinge": {"at": [-3, 2.5, 0], "toward": "front"}}, "shapes": [{"type": "solid", "form": "rod", "name": "bar", "from": [-5, 2.5, 0], "to": [-1, 2.5, 0], "radius": 0.4, "material": "steel"}]})
    for what, field, step, base, word in (
            ("twelve lines", {"lines": 12}, None, start_, "lines is 4, 6, 8 or 10"), ("an odd number of lines", {"lines": 7}, None, start_, "lines is 4, 6, 8 or 10"),
            ("a kind that is not drawn", {"kind": "gravity"}, None, start_, "unknown kind of field"), ("a coil that is not there", {"of": "nothing"}, None, start_, "is called 'nothing'"),
            ("iron that is not there", {"iron": ["nothing"]}, None, start_, "fields/0/iron/0"), ("a field toward the reader", {"north": "front"}, None, start_, "north says which way"),
            ("a quantity that is not there", {"by": "nothing"}, None, start_, "fields/0/by: unknown quantity"), ("points written by hand", {"path": [[0, 0, 0], [0, 1, 0]]}, None, start_, "path"),
            ("a step with a field that is not there", {}, ["push"], start_, "unknown field 'push'"), ("a part that turns on and on", {"iron": ["rotor"]}, None, turning, "turns on and on"),
            ("three fields", [dict(F, id=k) for k in "abc"], ["a"], start_, "one or two fields"), ("sixteen lines in one step", [dict(F, id=k) for k in "ab"], ["a", "b"], start_, "more than 10 lines")):
        R, _ = tried(field, step, base)
        bad += say(any(word in e for e in R.errors), what + " is refused", R.errors[:2] or "no error")
    R, _ = validate.validate(dict(json.loads((ROOT / "examples" / "kettle.json").read_text(encoding="utf-8")), fields=[F]))
    bad += say(any("xyz" in e and e.startswith("fields") for e in R.errors), "a file described round an axis is told where they belong", R.errors[:2])
    # a page with a field, and one without
    R, out = tried({"iron": ["case"]})
    f = out["fields"][0] if out else {}
    bad += say(out and not R.errors and len(f["paths"]) == 8 and all(len(p) == 2 * FR.FIELD_POINTS for L in f["paths"] for p in L) and not {"of", "iron", "north"} & set(f), "a coil in the starter builds with eight closed lines", R.errors[:2])
    if out:
        drawn = lambda step: {q[3] for q in OL.sample_flows(out, step, 12, 1.0)}
        bad += say("flow pull" in drawn(out["steps"][0]) and not any("flow pull" in drawn(s) for s in out["steps"][1:]) and "flow pull" in drawn(OL.OPENING), "they are counted in the step that names them and on the opening page, in no other step")
    R, _ = tried({}, [])
    bad += say(any("no step shows the field 'pull'" in w for w in R.warnings), "a field that no step shows is mentioned", R.warnings[:2])
    R, plain = validate.validate(start_)
    bad += say(plain and "fields" not in plain and not any("fields" in s for s in plain["steps"]), "a page that asks for none has none in its data")

    # a round pot magnet over a plate that comes nearer: the lines worked out for it
    def pot(north="down", iron=("case", "plate"), of="coil", turn=lambda p: p):
        ring = lambda name, prof: {"type": "solid", "form": "turned", "name": name, "at": [0, 0, 0], "profile": prof, "cut": "all", "material": "steel"}
        d = {"space": "xyz", "orientation": "upright", "cut": {"boxes": {"all": {"front": 0}}}, "motion": {"drive": {}, "quantities": {}}, "labels": [], "steps": [], "parts": [
            {"id": "case", "name": "Case", "shapes": [ring("shell", [[0, 4.2], [9, 4.2], [9, 0], [8, 0], [8, 3], [4, 3], [4, 0], [0, 0]])]},
            {"id": "coil", "name": "Coil", "shapes": [ring("winding", [[4.2, 0.5], [7.8, 0.5], [7.8, 2.8], [4.2, 2.8]])]},
            {"id": "bar", "name": "Magnet", "shapes": [{"type": "solid", "form": "box", "name": "bar", "at": [0, 12, 0], "size": [2, 6, 2], "cut": "all", "material": "steel"}]},
            {"id": "plate", "name": "Plate", "move": {"by": "lift", "slide": [0, 1.4, 0]}, "shapes": [{"type": "solid", "form": "box", "name": "sheet", "at": [0, -1.9, 0], "size": [20, 1, 16], "cut": "all", "material": "steel"}]}],
            "fields": [{"id": "pull", "kind": "magnetic", "of": of, "north": north, "iron": list(iron)}]}
        R = validate.Report()
        FR.expand(R, d, validate.check_keys)
        return R, d["fields"][0]
    R, f = pot()
    pts = lambda line, k: list(zip(line[k][::2], line[k][1::2]))
    L, n = f["paths"], FR.FIELD_POINTS
    bad += say(not R.errors and f["at"][0] == 0 and f["at"][-1] == 1 and f["goes"] == "plate" and len(L[0]) == len(set(f["state"])) > 2, "a plate that moves gives a set of lines for each of several places", R.errors[:2])
    down = all(P[1][1] < P[-1][1] and P[n // 2 + 1][1] > P[n // 2 - 1][1] for line in L for k in range(len(line)) for P in [pts(line, k)])
    inside = all(abs(P[0][0]) < 4.2 and abs(P[n // 2][0]) > 7.5 for line in L for k in range(len(line)) for P in [pts(line, k)])
    bad += say(down and inside, "all go down through the core and up on the outer side, in every place of the plate")
    # (the plate reaches from -2.4 to -1.4 where it lies, and touches the poles where it has come up)
    through = lambda k, top: sum(min(y for _, y in pts(line, k)) < top for line in L)
    bad += say(through(-1, 0) == 8 and through(0, -1.4) < 8, "with the gap closed every line runs through the plate, with the gap open some stay above it", (through(-1, 0), through(0, -1.4)))
    wide = lambda k: max(abs(x) for line in L for x, _ in pts(line, k))
    bad += say(wide(-1) < 9.2 < wide(0), "and they no longer bulge out beside the magnet", (wide(-1), wide(0)))
    bad += say(all(abs(a[0] + b[0]) < 0.35 and abs(a[1] - b[1]) < 0.35 for i in range(0, 8, 2) for a, b in zip(pts(L[i], 0), pts(L[i + 1], 0))), "left and right are alike")
    over = [abs(P[0][0]) for i in range(0, 8, 2) for P in [pts(L[i], -1)]]
    bad += say(over == sorted(over, reverse=True) and min(a - b for a, b in zip(over, over[1:])) > 0.2, "no line crosses another, and those nearest the coil come first", over)
    up = pot("up")[1]["paths"]
    bad += say(all(P[1][1] > P[-1][1] for line in up for P in [pts(line, 0)]), "with the current the other way round every arrow turns")
    R, f = pot("up", (), "bar")
    P = [pts(line, 0) for line in f.get("paths", [])]
    bad += say(not R.errors and len(P) == 8 and all(abs(q[0][0]) < 1.2 and q[1][1] > q[-1][1] and abs(q[n // 2][0]) > 1 for q in P), "a bar magnet by itself: up inside it, and back through the air", R.errors[:2])
    js = (ROOT / "assets" / "runtime" / "player-2.js").read_text(encoding="utf-8")
    own = js[js.index("const FIELDS = "):js.index("// a thin red arrow: a line with")]
    bad += say(not re.search(r"advance|\bdt\b|tSec|clock\(|performance", own) and "cutFrac" in own, "in the page nothing runs along them, and they go with the cutaway")
    return bad


def through_tests():
    """which way a turning row drives what goes through it: only where the file says which way that goes"""
    import through as TF
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  through the blades: " + what)
        return not ok

    def said(stagger, way, flow, **more):
        d = {"spools": {"fan": {"speed": "spin", "max": 1, "dir": way}}, "motion": {"quantities": {"spin": {"type": "lag", "target": "drive", "up": 1, "down": 1}}}, "flows": [flow] if flow else []}
        for k, v in more.items():
            d[k] = v
        R = validate.Report()
        TF.check(R, d, [("row", [5], lambda s: 1, lambda s: 4, {"stagger": stagger, "spool": "fan"})])
        return (len(R.errors), len(R.warnings))
    air = {"id": "air", "kind": "cold", "rate": "spin", "from": 0, "to": 10, "inner": [[0, 1]], "outer": [[0, 4]]}
    back, none, no, may = dict(air, back=True), (0, 0), (1, 0), (0, 1)
    bad += say([said([30, 60], w, f) for w in (-1, 1) for f in (air, back)] == [none, no, no, none], "stagger above 0 drives toward higher s with dir -1, toward lower s with dir 1")
    bad += say([said([-30, -60], w, air) for w in (-1, 1)] == [no, none], "and stagger below 0 the other way")
    bad += say(said([30, 60], 1, None) == none and said([30, 60], 1, dict(air, to=4)) == none and said([30, 60], 1, dict(air, inner=[[0, 4]], outer=[[0, 9]])) == none, "nothing is said without a flow, or of one that ends before the row or passes outside it")
    bad += say(said([4, 14], 1, air) == none and said([-30, 40], 1, air) == none, "nor of plates along the axis, which throw outward, or blades that lean both ways")
    bad += say(said([30, 60], 1, air, flows=[air, dict(back, id="other")]) == none, "nor where two flows go through it in opposite ways")
    bad += say(said([30, 60], 1, air, motion={"quantities": {"spin": {"type": "table", "of": "drive", "points": [[0, -1], [1, 1]]}}}) == none, "nor of a fan that can run both ways")
    along = {"id": "air", "kind": "cold", "rate": "spin", "path": [[2, 0, 0], [2, 10, 0]]}
    bad += say(said([30, 60], 1, along) == may and said([30, 60], -1, along) == none and said([30, 60], 1, dict(along, kind="electric")) == none, "a line of air through the row is only warned about, a wire is no flow through it")
    bad += say(said([30, 60], 1, dict(along, path=[[2, 0, 0], [2, 4.9, 0], [2, 5.1, 180]])) == none, "nor a line that crosses it from side to side")
    return bad


def word_tests():
    """checks that read a sentence look for what it says, not for one word in it"""
    import lens
    failed = 0
    moves = {"The switch clicks": True, "The flap closing": True, "Snap! The disc flips": True, "The valve opens": True, "Coils close to the magnets": False, "The gearbox, cut open": False, "The open valve": False,
             "Valve open, spring squeezed": False, "The blade tips": False, "The springs under the lever": False, "The opening in the case": False}
    bad = [c for c, want in moves.items() if bool(lens.said_to_act(c)) != want]
    dull = {"Farmers use pumps to carry water to their fields.": True, "So farmers use pumps on their fields too.": True, "Fans are often used in offices.": True, "Blenders come in many colours.": True, "Cafes blend ice cream, milk and sauces into milkshakes.": True,
            "Many cars have four cylinders, each with its own piston.": False,
            "Moving air sweeps away the warm layer round your skin.": False, "High up, the air is thin, and water boils sooner.": False, "Pumps fill it at night; by day the water's own weight feeds the taps.": False,
            "A blender is used with some liquid, because its whirlpool feeds the blades.": False}
    for t, want in dull.items():
        R = validate.Report()
        validate.dull(R, "boxes/0/captions", t)
        if bool(R.warnings) != want:
            bad.append(t)
    import gearing
    turns = {"Turns ripples in fluid into signals.": False, "Turns light into current.": False, "Moves sound along.": False, "Turns the wheel.": False, "Turns slowly.": True, "Turns round and round.": True,
             "Turns with the wheel, and air flows into it.": True, "Turns fast and pushes air into the bag.": True, "Swings to and fro.": True}
    for t, want in turns.items():
        R = validate.Report()
        gearing.said(R, {"parts": [{"id": "snail", "name": "Snail", "shapes": []}], "labels": [{"part": "snail", "text": t}]})
        if bool(R.warnings) != want:
            bad.append(t)
    for t, first, want in (("How We Hear", "Your ear catches sound.", None), ("How a Toaster Browns Bread", "A toaster has glowing wires.", None), ("How a Toaster Browns Bread", "Glowing wires give off heat.", "speaks of nothing"),
                           ("How a kettle works", "Water boils.", "what a kettle is"), ("The Kettle", "Water boils.", "what a kettle is"), ("The Kettle", "A kettle boils water.", None)):
        R = validate.Report()
        validate.check_words(R, {"meta": {"title": t, "intro": first}})
        W = [w for w in R.warnings if w.startswith("meta/intro")]
        if bool(W) != bool(want) or want and want not in W[0]:
            bad.append("%s / %s: %s" % (t, first, W))
    print(("FAIL" if bad else "PASS") + "  words: what a caption says that moves, and what only says that a thing is used" + (": misread " + "; ".join(bad) if bad else ""))
    failed += bool(bad)
    import scenes
    one = lambda *s: [{"prop": "made", "solids": list(s)}]
    box, arrow = {"shape": "box", "size": [1, 1, 1]}, {"prop": "flowArrow", "points": [[0, 0, 0], [1, 0, 0]]}
    ok = scenes.blank(one(box)) and scenes.blank(one(box) + [arrow]) and not scenes.blank(one(box, box)) and not scenes.blank([{"prop": "blender"}]) \
        and not scenes.blank(one({"shape": "turned", "profile": [[0, 0], [1, 0], [1, 1], [0.4, 2], [0, 2]]}))
    print(("PASS" if ok else "FAIL") + "  pictures: one bare solid is no picture, two solids, a traced outline or a prop is")
    return failed + (not ok)


def rod_tests():
    """small labels and the legend keep off a long rod, all along it and not only at its two ends"""
    import outline as OL
    d = json.loads((HERE / "fixtures" / "ceiling-fan.json").read_text(encoding="utf-8"))
    d["names"] = [{"part": "coils", "shape": "core", "name": "Core"}] + d["names"] + [{"part": "case"}, {"part": "coils"}]
    d["systems"] = [{"name": "Turns", "parts": ["blades"]}, {"name": "Pulls", "parts": ["coils"]}]
    d["labels"] = d["labels"][:1] + d["labels"][3:]
    R, out = validate.validate(d)
    if R.errors:
        print("FAIL  rods: " + R.errors[0])
        return 1
    cam = OL.Camera(out["view"]["center"], out["view"]["distance"], off=tuple(out["view"].get("offset") or (0, 0)))
    rod = [cam.project([(x, 8.6 + 7.3 * i / 40, 0)])[0] for i in range(41) for x in (-0.42, 0.42)]
    boxes = [(n["name"], n["box"]) for n in out.get("names", [])] + ([("the legend", out["legend"]["box"])] if out.get("legend") else [])
    bad = [k for k, r in boxes if any(r[0] - 4 < p[0] < r[2] + 4 and r[1] - 4 < p[1] < r[3] + 4 for p in rod)]
    print(("FAIL" if bad or len(boxes) < 3 else "PASS") + "  rods: %d small labels and legends keep off a long rod%s" % (len(boxes), ": not " + ", ".join(bad) if bad else ""))
    return int(bool(bad or len(boxes) < 3))


def face_tests():
    """a machine shows its face, stands in the middle of the free room with labels on both sides, and a close-up's line goes
    to what the close-up shows"""
    import lens as LN
    import outline as OL
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  face: " + text + ("" if ok else ": " + str(why)))
    load = lambda n: json.loads((HERE / ("fixtures/%s.json" % n if "/" not in n else "../%s.json" % n)).read_text(encoding="utf-8"))
    kept, fill = {}, validate.fill_of
    validate.fill_of = lambda sc: kept.update(sc=sc) or fill(sc)
    try:
        for name, front in (("desk-fan", (0, 1, 0)), ("ceiling-fan", (0, -1, 0)), ("hand-pump", None)):
            R, out = validate.validate(load(name))
            if R.errors:
                say(False, name, R.errors[0])
                continue
            if front:
                eye = LN.reader_dir()
                say(sum(a * b for a, b in zip(eye, front)) > (0.6 if name == "desk-fan" else 0.2), "the %s looks at the reader" % name.replace("-", " "), eye)
            xs = [q[0] for cell in kept["sc"].views[0]["occ"].values() for q in cell]
            texts = [validate.label_rect(out, l, l["slot"])[0] for l in out["labels"]] + [n["box"] for n in out.get("names", [])]
            mid = (min(xs) + max(xs)) / 2
            sides = [sum(r[2] < 640 for r in texts), sum(r[0] > 640 for r in texts)]
            say(abs(mid - validate.MIDDLE) <= 62 and min([min(xs)] + [r[0] for r in texts]) < validate.ROOM[0] + 100 and min(sides) >= 2,
                "the %s stands in the middle of the free room, with words on both sides" % name.replace("-", " "), (round(mid), sides))
        air = next(f for f in validate.validate(load("ceiling-fan"))[1]["flows"] if f["id"] == "air")
        say(air["from"] < air["to"] and air.get("back") is True, "air that is pushed down runs from the higher end to the lower one", air)
        out = validate.validate(load("hand-pump"))[1]
        L = out["steps"][0]["lens"]
        say({q[-1] for q in L["points"]} == {"move piston"}, "the line of a close-up of the piston never goes to the handle", {q[-1] for q in L["points"]})
        out = validate.validate(load("examples/kettle"))[1]
        say(out["steps"][0]["lens"].get("zone") == ["base"], "the close-up of the kettle's plug leads to the base, not to the switch", out["steps"][0]["lens"].get("zone"))
        # a thin wall that is not turned hides what is behind it
        d = dict(load("examples/hair-dryer"), face="end")
        d["steps"][4]["camera"] = [-10, 0]
        R, out = validate.validate(d)
        v, p = out["view"], next(n for n in out["names"] if n["name"] == "Mica supports")["to"][0]
        cam = OL.Camera(v["center"], v["distance"], off=tuple(v.get("offset") or (0, 0)))
        S, F_ = validate.Sight(out, OL.extent(out)), OL.Frame(out)
        hid = [q for q in p if not S.sees(OL.loc(*F_.point(q)), "heater", cam, out["cut"]["layers"])]
        say(p and not hid and not S.sees(OL.loc(2.43, 15.35, -159), "heater", cam, out["cut"]["layers"]), "a dryer's nozzle hides the heater's end inside it, and no name points through it", hid)
    finally:
        validate.fill_of = fill
    return failed


def height_tests():
    """the machine stands in the middle of the free stage, across and up and down, as near as it fits, and is drawn hardly
    smaller for it; a cord or a mast does not count as its middle; a framing that is given is kept"""
    failed, kept, settle = 0, [], validate.settle

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  height: " + text + ("" if ok else ": " + str(why)))

    def spy(C, d, ext, got):
        new = settle(C, d, ext, got)
        kept.append((got, new))
        return new
    validate.settle = spy
    try:
        R, out = validate.validate(json.loads((HERE / "fixtures" / "leaf-blower.json").read_text(encoding="utf-8")))
        if R.errors:
            say(False, "the leaf blower builds", R.errors[0])
            return failed
        old, new = kept[-1]
        ys = [q[1] for cell in new[3].views[0]["occ"].values() for q in cell if not q[2].startswith("flow ")]
        top = max(validate.label_rect(out, l, l["slot"])[0][3] for l in out["labels"] if l["slot"].startswith("top"))
        above, below = min(ys) - top, validate.STAGE[3] - max(ys)
        say(abs(above - below) <= 40, "a wide machine has as much room under it as above it", (round(above), round(below)))
        say(new[1] <= old[1], "and is drawn no smaller for it", (old[1], new[1]))
        say(not new[3].problems(), "and keeps clear of every block in every view", new[3].problems()[:1])
        say(old[4] == new[4], "and its labels stay in their places", (old[4], new[4]))
        out = built("vacuum-cleaner")
        say(out["view"]["distance"] == 155.221 and out["view"]["offset"][1] > 0, "the vacuum cleaner comes down too, as large as it was", out["view"])
        for n, across, down in (("ducted-fan", 24, 10), ("blender", 10, 16), ("kettle", 10, 10), ("submarine", 10, 10), ("electric-drill", 10, 10)):
            out = BUILT[n + "{}"] = validate.validate(json.loads((ROOT / "examples" / (n + ".json")).read_text(encoding="utf-8")))[1]
            old, new = kept[-1]
            dx, dy = validate.off_middle(out, new[3], new[4])
            say(abs(dx) <= across and abs(dy) <= down and new[1] <= old[1] * 1.0501, "%s stands in the middle of the free stage" % n, (round(dx), round(dy), old[1], new[1]))
            say(math.hypot(dx, dy) <= math.hypot(*validate.off_middle(out, old[3], old[4])) + 0.01, "%s is no further from the middle than the first search left it" % n)
        # a body of 40 x 20 cells, and what hangs on it
        page = lambda cells: {q: [(q[0] * 8 + 4, q[1] * 8 + 4, "case")] for q in cells}
        body = {(x, y) for x in range(40, 80) for y in range(30, 50)}
        at = lambda more: validate.heart(page(body | more))
        bare, cord = at(set()), at({(60, y) for y in range(50, 80)})
        say(math.dist(bare, (480, 320)) < 1e-6, "the middle of a plain body is its middle", bare)
        say(abs(cord[0] - bare[0]) < 4 and cord[1] - bare[1] < 12, "a long cord hardly moves it", cord)
        grip = at({(x, y) for x in range(46, 56) for y in range(50, 74)})
        say(20 < grip[1] - bare[1] < 72, "a grip moves it a part of the way to the middle of the outline (96 px)", grip)
        say(len(validate.silhouette(page({(x, y) for x, y in body if x in (40, 79) or y in (30, 49)}))) == len(body), "what an outline encloses counts as the machine")
        far = page(body)
        far[(5, 5)] = [(44, 44, "flow air")]
        say(validate.heart(far) == bare, "and what flows past it does not count", validate.heart(far))
        out = built("jet-engine")
        say(out["view"] == {"center": 19.4, "distance": 156.7}, "a framing that is given is kept", out["view"])
    finally:
        validate.settle = settle
    return failed


def starter_tests():
    """every starter builds untouched, with one warning (that it is a draft), and its guide holds what its kind needs"""
    import fields
    import start
    failed = 0
    if sorted(start.KINDS) != sorted(p.stem for p in start.STARTERS.glob("*.json")):
        print("FAIL  starters: the kinds and the files differ")
        failed += 1
    for k in start.KINDS:
        d = start.load(k)
        R, out = validate.validate(d)
        why = R.errors[:1] or [w for w in R.warnings if "THIS IS A DRAFT" not in w] or ([] if len(R.warnings) == 1 else ["no word that it is a draft"]) or ([] if d.get("starter") == k else ["it does not name itself"]) \
            or ([] if "starter" not in out else ["the page's data still names the starter"])
        text = start.guide(k, "fan.json")
        have = {t for t in start.used(d) if "**%s**" % start.rows_of(t)[0] in text}
        lost = [t for t in start.used(d) if t not in have] + [h for h in start.KINDS[k][1] if "## " + h not in text] + ([] if "Leave `reference/`, `examples/` and the code closed" in text[:2500] and "`fan.json`" in text[:500] and "first build" in text[:500] else ["the reading list at its top"])
        n = len(text.encode("utf-8"))
        if n > (40000 if k in start.XYZ else 66000):       # one reading: an agent's tools show about this much of a file at once
            lost.append("it is %d bytes long" % n)
        if k in start.SPLIT and len(start.words_guide("fan.json", k).encode("utf-8")) > 25000:
            lost.append("its second file is too long")
        failed += bool(why or lost)
        print(("FAIL" if why or lost else "PASS") + "  starters: %s builds as it is, and its guide holds its tables" % k + (": %s" % (why or lost) if why or lost else ""))
    # the command: two files, and never over something that is there
    import contextlib
    import io
    import tempfile
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()) as said:
        to = pathlib.Path(t) / "new" / "my-fan.json"
        a, b, c = start.main(["", "hanging", str(to)]), start.main(["", "hanging", str(to)]), start.main(["", "kettle", str(to)])
        ok = (a, b, c) == (0, 2, 2) and sorted(p.name for p in to.parent.iterdir()) == ["my-fan-guide.md", "my-fan.json"] and "my-fan.html" in (to.parent / "my-fan-guide.md").read_text(encoding="utf-8")
        ok = ok and start.main(["", "--table", "loft"]) == 0 and "`sections`" in said.getvalue()
    print(("PASS" if ok else "FAIL") + "  starters: the command writes two files, and refuses to write over one")
    failed += not ok

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  starters: " + text + ("" if ok else ": %s" % (why,)))

    def told(*a):
        with contextlib.redirect_stdout(io.StringIO()) as t:
            start.main([""] + list(a))
        return t.getvalue()
    # a machine asked for by its name
    want = {"canister vacuum cleaner": "canister", "hand-held vacuum": "canister", "vacuum pump": "round", "cordless drill": "hand-tool", "electric screwdriver": "hand-tool", "An electric motor": "round", "hand mixer": "jar", "ceiling fan": "hanging", "desk fan": "open-blades", "the fan of a hair dryer": "open-blades", "hair dryer": "round", "bicycle pump": "hand-pump",
            "water pump": "round", "piston pump": "crank", "diesel engine": "crank", "submarine": "rooms", "two-slot toaster": "box", "popcorn maker": None, "stapler": None}
    bad = {t: start.named(t) for t, k in want.items() if start.named(t) != k}
    lists = {k: re.split(r",? or |, ", v[0].split(": ")[-1].split(". ")[0]) for k, v in start.KINDS.items()}
    bad.update({w: k for k, L in lists.items() if k != "free" for w in L if w.startswith(("a ", "an ")) and w != "a petrol" and not start.named(w, k)})
    say(not bad, "each request leads to its kind, and every machine a kind lists is known to it", bad)
    bad = [t for t in ("sewing machine", "washing machine", "bicycle", "wall clock", "V8 engine", "padlock", "laser printer", "angle grinder", "cordless angle grinder", "right-angle drill", "stand mixer") if "begin from `free`" not in told(t)] + [t for t in ("vacuum cleaner", "stapler", "electric motor", "coffee grinder", "hand mixer", "drill") if "NOT DRAWN" in told(t)]
    say(not bad and "`canister`" in told("vacuum cleaner") and "`hand-tool`" in told("drill") and "hose" not in told("vacuum pump") and "begin from `free`" in told("popcorn maker") and "NOT DRAWN" in told("dog"), "what no kind describes is put together from solids, and only people and animals are refused", bad)
    say("**shape: box**" in told("--table", "box") and "**boxes[]**" in told("--table", "box") and "array.shapes[]" in told("--table", "array.shapes") and "**shape: cylinder and cone**" in told("--table", "cone") and "**quantity: clock**" in told("--table", "clock") and "**solid: lens (an optical lens)**" in told("--table", "solid") and "There is no table" in told("--table", "nonsense"), "a table is found by the word an author uses")
    # another machine made from a starter's pieces under new names
    d = start.load("jar")
    for p in d["parts"]:
        for i, sh in enumerate(p["shapes"]):
            sh["name"] = "%s-%d" % (p["id"], i)
            sh.update({"outline": [[1.07 * q[0]] + q[1:] for q in sh["outline"]]} if "outline" in sh else {"radius": 1.07 * sh["radius"]} if isinstance(sh.get("radius"), (int, float)) else {})
    got = {}
    for t in ("Vacuum cleaner", "Popcorn maker", "Hand blender", "[Name of the machine]"):
        R = validate.Report()
        d["meta"]["title"] = t
        start.another(R, d)
        got[t] = (len(R.errors), len(R.warnings))
    d["meta"]["title"] = "Vacuum cleaner"
    kind, R = d.pop("starter"), validate.Report()
    start.another(R, d)
    got["no starter named"] = (len(R.errors), len(R.warnings))
    R = validate.Report()
    start.another(R, dict(start.load("round"), starter="jar", meta={"title": "Vacuum cleaner"}))
    got["reshaped"] = (len(R.errors), len(R.warnings))
    want = {"Vacuum cleaner": (1, 0), "Popcorn maker": (0, 1), "Hand blender": (0, 0), "[Name of the machine]": (0, 0), "no starter named": (0, 1), "reshaped": (0, 0)}
    say(got == want, "a vacuum cleaner made from a blender's pieces is refused (warned about when no starter is named), an unlisted machine warned about, a reshaped one accepted", got)
    # the finished drill and vacuum cleaner are machines of their own, not their kinds' starters
    got = {}
    for n, k in (("electric-drill", "hand-tool"), ("vacuum-cleaner", "canister")):
        d, R = dict(json.loads((ROOT / "examples" / (n + ".json")).read_text(encoding="utf-8")), starter=k), validate.Report()
        start.still(R, d)
        start.another(R, d)
        got[n] = R.errors + R.warnings
    say(not any(got.values()), "the finished drill and vacuum cleaner stand as reshaped from their starters", got)
    # a grip that is cut open: the page draws a bevelled plate wider than its outline, and the framing knows it
    import names
    d = start.load("hand-tool")
    grip = next(sh for p in d["parts"] for sh in p["shapes"] if sh.get("name") == "grip")
    low, edge = max(q[0] for q in names.bevels({"walls": d["walls"], "parts": [{"id": "handle", "shapes": [grip]}]}, 0.5)), max(q[1] for q in grip["outline"])
    say(abs(low - edge - grip["bevel"]) < 0.02, "a bevelled grip is framed as large as it is drawn", (low, edge))
    # the wire in the wall of a hose: on the hose's own line all the way, and as wide as the hose
    import expand
    d = start.load("canister")
    line = next(sh for p in d["parts"] for sh in p["shapes"] if "wound" in sh)["path"]
    expand.expand(validate.Report(), d, lambda *a: True)
    hose, wire = [next(sh for p in d["parts"] for sh in p["shapes"] if sh.get("name") == n) for n in ("bend", "bend-wire")]
    xyz = lambda q: (q[0] * math.sin(math.radians(q[2])), q[1], q[0] * math.cos(math.radians(q[2])))
    mid = expand.smooth([xyz(q) for q in line], 40)
    off = [min(math.dist(xyz(q), m) for m in mid) for q in wire["path"]]
    say("wound" not in hose and 0.9 * hose["radius"] < min(off) and max(off) < 1.02 * hose["radius"], "the wire of a hose lies in the hose's wall from end to end", (min(off), max(off)))
    # what is unchanged is named, and how many more to change
    d = json.loads(re.sub(r"\[([^\[\]\"]*[A-Za-z][^\[\]\"]*)\]", r"\1", json.dumps(start.load("jar"))))
    d["meta"]["title"], R = "Kettle", validate.Report()
    start.still(R, d)
    e = next((e for e in R.errors if "still the starter's" in e and "shapes" in e), "")
    say("cutter" in e and "at least" in e, "the refusal of an unchanged machine names its shapes", e or R.errors[:1])
    # the very machine that the starter draws may keep its shapes; one that is changed in nothing at all is only warned about
    got = {}
    for t in ("Blender", "How a blender works", "Kettle"):
        for paint in ("plastic-red", "plastic-green"):
            k, R = json.loads(json.dumps(d).replace("plastic-red", paint)), validate.Report()
            k["meta"]["title"] = t
            start.still(R, k)
            got[t, paint] = (sum("still the starter's: " in e for e in R.errors), len(R.warnings))
    want = {(t, p): (1, 0) if t == "Kettle" else (0, int(p == "plastic-red")) for t, p in got}
    say(got == want, "the machine that the starter draws may keep its shapes, another of its kind may not", got)
    k, R = json.loads(re.sub(r"\[([^\[\]\"]*[A-Za-z][^\[\]\"]*)\]", r"\1", json.dumps(start.load("hand-tool")))), validate.Report()
    k["meta"]["title"] = "Cordless drill"
    start.still(R, k)
    say(any("power cord" in e for e in R.errors), "a cordless drill with the starter's cord is refused", R.errors)
    # the guide's own gears, set into the lying starter as they stand there
    d = start.load("round")
    snip = json.loads(re.search(r"```json\n(.*?)```", start.sections("spec.md")["Gears in a machine that lies down"], re.S).group(1))
    d["parts"] = [p for p in d["parts"] if p["id"] != "wheel"] + [{"id": "gears", "name": "Gears", "shapes": snip.pop("shapes")}]
    case, shaft = (next(p for p in d["parts"] if p["id"] == k) for k in ("case", "shaft"))
    case["shapes"].append({"type": "revolve", "name": "front", "profile": [[0, -0.3], [3.4, -0.3], [3.4, 0.1], [0, 0.1]], "whole": True, "material": "casing"})
    shaft["shapes"][0]["profile"][0][1] = 1
    d.update(snip, flows=[])
    d["names"] = [n for n in d["names"] if n["part"] != "wheel"] + [{"part": "gears", "shape": "spindle", "name": "Spindle"}]
    d["labels"] = [dict(q, part="gears" if q["part"] == "wheel" else q["part"]) for q in d["labels"]]
    for q in d["steps"]:
        q.pop("flows", None)
        if q["zone"] == ["wheel"]:
            q.update(zone=["gears"], lens={"caption": "The gears [what to see]", "look": ["big-gear", "pinion"]})
    R, out = validate.validate(d)
    say(not R.errors and out, "a motor with one pair of gears may lie down, written as the guide has it", R.errors[:1])
    k = json.loads(json.dumps(d))
    k["axes"]["tool"]["toward"] = 180
    say(any("stands upright" in e for e in validate.validate(k)[0].errors), "a lying machine with a shaft across it is still refused")
    k = json.loads(json.dumps(d))
    next(p for p in k["parts"] if p["id"] == "gears")["shapes"][2]["about"] = "tool"
    say(any("not about and spool" in e for e in validate.validate(k)[0].errors), "a shape with an axis and a turning spool is refused")
    # the guide's cordless drill, set into the starter as the guide says it
    E = json.loads(re.search(r"A cordless one.*?```json\n(.*?)```", start.guide("hand-tool"), re.S).group(1))
    d = start.load("hand-tool")
    for q in ("axes", "links", "cycle"):
        d.pop(q)
    P = {p["id"]: p for p in d["parts"]}
    d["spools"], P["gears"]["shapes"] = E["spools"], E["gears"]
    for p in P.values():
        p["shapes"] = [dict(sh, **E.get(sh["name"], {})) if sh["name"] == "case-wall" else sh for sh in p["shapes"] if sh["name"] not in ("front-bearing", "cord")]
    d["parts"].append(E["battery"])
    d["flows"][0].update(path=E["path"], parts=[{"part": "battery"}, {"part": "motor"}])
    d["names"] = [E["name"] if q.get("name") == "Power cord" else q for q in d["names"]]
    d["steps"][2]["lens"] = E["lens"]
    R, out = validate.validate(json.loads(json.dumps(d)))
    say(out and not R.errors and len(R.warnings) == 1, "the cordless drill of the guide builds from the starter without a warning", (R.errors + R.warnings[1:])[:2])
    say(sum(sh["type"] == "cylinder" for sh in E["battery"]["shapes"]) == 4, "its battery has a full row of cells as it stands in the guide")
    # the two beaters of a hand mixer, set into the starter `jar` as the section says it
    B = json.loads(re.search(r"```json\n(.*?)```", told("--section", "two beaters"), re.S).group(1))
    k = start.load("jar")
    k.update({q: B[q] for q in ("walls", "cut", "axes", "spools", "links", "cycle")})
    k["parts"] = [{"id": q, "name": "Gear case" if q == "gears" else q.capitalize(), "shapes": B[q]} for q in ("body", "motor", "gears", "beaters", "bowl", "cream")]
    k["labels"] = [{"part": q, "text": "[What it does, with a verb.]"} for q in ("motor", "gears", "beaters", "bowl", "cream")]
    k["names"] = [{"part": "body", "shape": q, "name": n} for q, n in (("grip", "Handle"), ("cord", "Power cord"))]
    for q, z in zip(k["steps"], (["motor", "gears"], ["gears", "beaters"], ["beaters"], ["cream", "beaters"])):
        q.update(zone=z, lens=dict({"caption": "The %s [what to see]" % z[0]}, **({"look": z} if z[0] == "motor" else {})))
    R, out = validate.validate(k)
    say(out and not R.errors and len(R.warnings) == 1, "the two beaters of the reference build from the starter without a warning", (R.errors + R.warnings[1:])[:2])
    say("Two beaters" in told("hand mixer") and "drill" in told("angle grinder") and "No heading" in told("--section", "nonsense"), "a hand mixer is led to its pieces, an angle grinder to the nearest thing", told("hand mixer"))
    # a grip cut open, hung below the case of the starter `round` as the section says it
    B = json.loads(re.search(r"```json\n(.*?)```", told("--section", "a handle cut open"), re.S).group(1))
    k = start.load("round")
    k["cut"]["layers"].update(B["cut"]["layers"])
    k["parts"][0]["shapes"] = [s for s in k["parts"][0]["shapes"] if s["type"] != "stand"]
    k["names"] = [n for n in k["names"] if n.get("shape") != "foot"] + [{"part": "button"}, {"part": "handle", "shape": "cord", "name": "Power cord"}]
    k["parts"] += [{"id": "handle", "name": "Handle", "detail": "off", "shapes": B["handle"]}, {"id": "button", "name": "Switch", "detail": "off", "move": {"by": "drive", "shift": [-0.5, 0]}, "shapes": B["button"]}]
    k["steps"][0].update(zone=["button", "handle"], lens=B["lens"])
    R, out = validate.validate(k)
    say(out and not R.errors and len(R.warnings) == 1, "the handle cut open hangs below the starter's case without a warning", (R.errors + R.warnings[1:])[:2])
    # a part that a step sweeps is seen whole, all along its way
    import lens
    import moves
    k = start.load("hand-pump")
    k["steps"][0]["lens"] = {"caption": "The piston rising in the barrel"}
    R, out = validate.validate(k)
    crop = []
    if out and not R.errors:
        moves.attach(out, lens.OL.Frame(out))
        for at in moves.stands(out, out["steps"][0]):
            moves.use(out, at)
            crop.append(lens.measure_view(out, out["steps"][0]["lens"], {"piston"})["crop"])
        moves.detach(out)
    say(crop and max(crop) < 0.5 and crop[-1] <= 0.35, "the close-up of a piston that rises shows it at both ends of its way", crop or R.errors[:1])
    # a close-up of bare blocks, seen flat
    R = validate.Report()
    bare = {"steps": [{"zone": ["motor"]}], "_lens_metrics": {0: {"depth": 0.01, "detail": 0.1}}, "parts": [{"id": "motor", "shapes": [{"type": "cylinder", "name": "can"}, {"type": "box", "name": "case"}]}]}
    validate.plain_closeups(R, bare)
    bare["parts"][0]["shapes"].append({"type": "coil", "name": "wire"})
    validate.plain_closeups(R, bare)
    say(len(R.warnings) == 1 and "plain blocks (can, case)" in R.warnings[0], "a close-up of boxes and cylinders alone is said to be plain", R.warnings)
    say("`coffeeMill`" in told("coffee grinder") and "`tyreValve`" in told("bicycle pump"), "a request by name is answered with the props near it", told("coffee grinder"))
    # what hangs in the air is told which way to go, and which wedge took its wall
    def handled(up, wedge):
        k = start.load("round")
        k["cut"]["layers"]["case"] = wedge
        k["parts"].append({"id": "handle", "name": "Handle", "shapes": [{"type": "handle", "name": "grip", "path": [[3.2 + up, 3.6, -90], [5 + up, 3.9, -90], [5 + up, 6.9, -90], [3.2 + up, 7.2, -90]], "width": 0.7, "material": "plastic-black"}]})
        return (validate.validate(k)[0].errors or [""])[0]
    far, cut = handled(1, [-75, 35]), handled(0, [-125, 35])
    say("inward (a smaller r)" in far and "cut.layers.case: -125 to 35" in cut and "[-75, 35]" in cut and "handle" not in handled(0, [-75, 35]).lower(), "a handle in the air is told which way to go, or which wedge took its wall, and the wedge named works", (far, cut))
    # and what spoils it: a gear case like a disc, a grip that is a closed block
    d["meta"] = {"title": "Cordless drill", "intro": "", "drawingLabel": ""}
    R = validate.Report()
    validate.held_tool(R, d)
    k = json.loads(json.dumps(d))
    for q in k["parts"]:
        for sh in q["shapes"]:
            if sh["name"] == "gear-case":
                sh["profile"] = [[1.3 * z[0]] + z[1:] for z in sh["profile"]]
            if sh["name"] == "grip":
                sh.pop("clip")
    Q = validate.Report()
    validate.held_tool(Q, k)
    say(not R.warnings and len(Q.warnings) == 2 and "wider" in Q.warnings[0] and "closed block" in Q.warnings[1], "a gear case wider than the motor's and a closed grip are warned about", R.warnings + Q.warnings)
    # a machine that stands, slender, with a part that rocks: both recipes of the round guide together
    A, B = (json.loads(re.search(r"```json\n(.*?)```", start.sections("spec.md")[h], re.S).group(1)) for h in ("A slender machine that stands", "A part that rocks or vibrates"))
    d = start.load("round")
    d.update(orientation="upright", cut=A["cut"], flows=[], motion=dict(B, drive=d["motion"]["drive"], gauges=[{"name": "Sweep", "of": "size"}]))
    for q in ("walls", "spools"):
        d.pop(q)
    named = lambda *n: [sh for sh in A["shapes"] if sh["name"] in n]
    d["parts"] = [{"id": "case", "name": "Case", "shapes": named("case-wall", "low-shelf", "mid-shelf", "button")}, {"id": "battery", "name": "Battery", "shapes": named("cell")},
                  {"id": "motor", "name": "Motor", "shapes": [{"type": "cylinder", "name": "can", "at": [0, 6.9, 0], "anchor": "base", "radius": 1, "length": 3, "material": "metal-brushed"}, {"type": "ring", "name": "band", "r": 1, "s": 8.4, "thickness": 0.12, "material": "copper"}]},
                  {"id": "brush", "name": "Brush", "move": {"by": "rock", "turn": 13, "axis": "axial"}, "shapes": [{"type": "cylinder", "name": "rod", "at": [0, 9.8, 0], "anchor": "base", "radius": 0.2, "length": 8.7, "material": "polished"},
                   {"type": "plate", "name": "bristles", "phi": -90, "outline": [[18, -0.3], [18, 1.4], [20.9, 1.4], [20.9, -0.3]], "thickness": 0.8, "material": "plastic-blue"}]}]
    d["labels"] = [{"part": q["id"], "text": "[What it does, with a verb.]"} for q in d["parts"]]
    d["names"] = [{"part": "case", "shape": "button", "name": "Button"}, {"part": "brush", "shape": "bristles", "name": "Bristles"}]
    for q, z in zip(d["steps"], ("battery", "motor", "brush", "brush")):
        q.pop("flows", None)
        q.update(zone=[z], lens={"caption": "The %s [what to see]" % z})
    d["steps"][3].update(zone=["brush", "motor"], lens={"caption": "The motor [what to see]", "look": ["motor"]})
    R, out = validate.validate(d)
    say(out and not R.errors and len(R.warnings) == 1 and any("slender machine" in n for n in R.notes), "a slender machine that stands builds with a part that rocks, and its empty sides are no fault", (R.errors + R.warnings[1:])[:2])
    say("upright" in told("electric toothbrush") and "rocks" in told("electric toothbrush") and "upright" not in told("coffee grinder") and "`jar`" not in told("angle grinder") and "examples/" not in told("cordless drill") + start.guide("hand-tool").replace("`examples/`", ""), "what a request is told agrees with what the build and the guide say")
    say("planetGears" in told("--props", "planet", "gears") and "crate" in told("--props", "soap", "box") and "nothing for these words" in told("--props", "noise", "nuisance"), "props are found by the words of a story")
    # a close-up must not look at the plain side of a plate or a wall that stands before its subject
    import lens
    import outline
    d = {"walls": {}, "parts": [{"id": "key", "name": "Key", "shapes": [{"type": "box", "name": "button", "at": [0, 5, 0], "size": [1, 1, 1], "material": "plastic-red"}]}, {"id": "side", "name": "Side", "shapes": []}]}
    outline.set_orientation(d)
    view = {"eye": [12, 5, 0], "at": [0, 5, 0], "fov": 30, "caption": "The key", "show": [{"use": "button"}, {"use": "screen"}]}
    got = {}
    for n, sh in (("plate", {"type": "plate", "outline": [[0, -5], [10, -5], [10, 5], [0, 5]], "phi": 90, "thickness": 6}), ("wall", {"type": "revolve", "profile": [[4, 0], [4.4, 0], [4.4, 10], [4, 10]]}), ("low plate", {"type": "plate", "outline": [[0, -5], [2, -5], [2, 5], [0, 5]], "phi": 90, "thickness": 6})):
        d["parts"][1]["shapes"] = [dict(sh, name="screen", material="casing")]
        got[n] = bool(lens.walled(d, {"zone": ["key"]}, view, {"key"}))
    view["show"][1]["section"] = True
    d["parts"][1]["shapes"] = [{"type": "revolve", "name": "screen", "profile": [[4, 0], [4.4, 0], [4.4, 10], [4, 10]], "material": "casing"}]
    got["wall cut open"] = bool(lens.walled(d, {"zone": ["key"]}, view, {"key"}))
    say(got == {"plate": True, "wall": True, "low plate": False, "wall cut open": False}, "a plate or a wall that fills a close-up is seen for what it is", got)
    # a shelf that is too narrow under what stands on it; vents where the motor is; pictures without a height
    d = start.load("jar")
    next(s for p in d["parts"] for s in p["shapes"] if s["type"] == "housing")["shelves"][0]["inner"] = 2.2
    e = (validate.validate(d)[0].errors or [""])[0]
    say("`inner` is the radius" in e, "a piece above a shelf that does not reach it is told about the shelf", e)
    import detail
    at = {}
    for s in (4, 26):
        d = {"parts": [{"id": "shell", "name": "Shell", "shapes": [{"type": "revolve", "outer": True, "layer": "a", "material": "plastic-red", "profile": [[4, 0], [4, 30], [3.7, 30], [3.7, 0]]}]},
                       {"id": "motor", "name": "Motor", "shapes": [{"type": "cylinder", "at": [0, s, 0], "radius": 1, "length": 3, "material": "casing"}]}]}
        detail.apply(d, 4)
        at[s] = d["parts"][0]["shapes"][0]["vents"]["s"]
    say(at[4][1] < 10 and at[26][0] > 20 and at[26][1] < 30, "the vents of a lying machine are at the motor's end", at)
    d = start.load("round")
    d["boxes"][0]["captions"] = ["Caption of about fourteen words, which are rather long ones, filling many short lines"] * 2
    R, out = validate.validate(d)
    say(not R.errors and out["boxes"][0]["bookPicture"]["height"] < 108, "a side picture without a height takes what its place has room for", R.errors[:1])
    # a box that is too long: the height or the shorter caption that the message names is one that works
    d["boxes"][1] = dict(d["boxes"][0], bookPicture={"height": 120, "items": [{"prop": "box"}]}, captions=["Caption of about ten words, which are rather long ones"] * 2)
    e = next((e for e in validate.validate(d)[0].errors if "past the bottom" in e), "")
    m = re.search(r'"height": (\d+) or less.*it is 120 now', e)
    if m:
        d["boxes"][1]["bookPicture"]["height"] = int(m.group(1))
    say(m and not any("boxes/1" in x or "side box 2" in x for x in validate.validate(d)[0].errors), "the height that the message names brings a box back onto the page", e)
    return failed


def link_tests():
    """parts that drive one another: what the build works out from teeth, belts, rods, outlines and swings, and drilled holes"""
    import free as FR
    import gearing as GE
    import moves as MV
    import look as LOOK
    import quotes as Q
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  links: " + text + ("" if ok else ": %s" % (why,)))

    def page(parts, seconds=4, **more):
        d = dict({"format": "illustrate/1", "space": "xyz", "orientation": "upright", "motion": {"play": {"seconds": seconds}}, "parts": [
            dict({k: v for k, v in p.items() if k != "s"}, name=p["id"], shapes=[dict({"type": "solid", "material": "casing"}, **s) for s in p.get("s", [{"form": "ball", "at": [0, 0, 0], "radius": 1}])]) for p in parts]}, **more)
        d, R = copy.deepcopy(d), validate.Report()
        FR.expand(R, d, validate.check_keys)
        return R, {p["id"]: p for p in d["parts"]}
    gear = lambda n, x, z, r, **k: dict({"form": "gear", "name": n, "at": [x, 0, 0], "teeth": z, "radius": r, "depth": 1}, **k)
    hinge = lambda x, y=0, w="front": {"at": [x, y, 0], "toward": w}
    turn = {"when": [[0, 0], [1, 1]], "swing": 360, "hinge": hinge(0)}
    # wheels: direction and speed from the teeth, chains, teeth in gaps
    R, P = page([{"id": "c", "move": {"meshes": "b"}, "s": [gear("c1", 9, 60, 3)]}, {"id": "b", "move": {"meshes": "a"}, "s": [gear("b1", 4.5, 30, 1.5)]}, {"id": "a", "move": turn, "s": [gear("a1", 0, 60, 3)]}])
    t = [P[k]["move"]["each"][0]["turn"] for k in "bc"] if not R.errors else None
    say(t == [-720, 360], "a train of wheels: each turns the other way, as its teeth say, in whatever order the parts stand", R.errors[:1] or t)

    def tooth(sh, way):        # where the nearest tooth stands to a direction, in shares of a tooth
        M, z = sh["places"][0], len(sh["pieces"][0]["outline"]) // 6
        a = math.atan2(FR.dot(way, (M[0], M[3], M[6])), FR.dot(way, (M[1], M[4], M[7]))) * z / (2 * math.pi)
        return a % 1.0
    if not R.errors:
        off = [(tooth(P[i]["shapes"][0], (1.0, 0.0, 0.0)) + 0, tooth(P[j]["shapes"][0], (-1.0, 0.0, 0.0))) for i, j in ("ab", "bc")]
        say(all(abs((x + y) % 1.0 - 0.5) < 0.02 for x, y in off), "a tooth of one stands in a gap of the other", off)
    R, _ = page([{"id": "a", "move": turn, "s": [gear("a1", 0, 60, 3)]}, {"id": "b", "move": {"meshes": "a"}, "s": [gear("b1", 5.5, 30, 1.5)]}])
    say(len(R.errors) == 1 and "do not meet" in R.errors[0] and "[4.5, 0.0, 0.0]" in R.errors[0], "wheels too far apart are refused, with the place where the second belongs", R.errors[:1])
    R, _ = page([{"id": "a", "move": {"follows": "b"}}, {"id": "b", "move": {"follows": "a"}}])
    say(R.errors and "in a ring" in R.errors[0], "two parts that take their motion from each other are refused", R.errors[:1])
    # a belt, a ratio, a rack
    belt = {"form": "belt", "name": "band", "around": [{"at": [0, 0, 0], "radius": 1, "on": "a"}, {"at": [9, 0, 0], "radius": 3, "on": "b"}], "width": 0.5}
    R, P = page([{"id": "a", "move": turn}, {"id": "b", "move": {"belt": "band"}}, {"id": "h", "move": {"follows": "b", "ratio": 0.5}}, {"id": "s", "s": [belt]}])
    say(not R.errors and [round(P[k]["move"]["each"][0]["turn"], 3) for k in "bh"] == [120, 60] and P["s"]["shapes"][0]["runs"]["on"] == "a", "a belt turns the second wheel the same way, by the radii, and runs with the first", R.errors[:1])
    R, P = page([{"id": "a", "move": {"when": [[0, 0], [1, 1]], "slide": [math.pi, 0, 0]}}, {"id": "b", "move": {"follows": "a", "radius": 1, "hinge": hinge(0)}}, {"id": "c", "move": {"follows": "b", "slide": [0, -4, 0]}}])
    say(not R.errors and abs(P["b"]["move"]["each"][0]["turn"] - 180) < 0.01 and abs(P["c"]["move"]["each"][0]["way"][1] + 2) < 0.01, "a rack rolls a wheel, and a turning drum lets something down", R.errors[:1])
    # to and fro, and a wheel let on by it
    sway = {"sways": 1, "swing": 6, "hinge": hinge(0)}
    R, P = page([{"id": "a", "move": sway}, {"id": "w", "move": {"steps": "a", "teeth": 15, "hinge": hinge(0)}}, {"id": "r", "move": {"steps": "a", "teeth": 10, "stroke": "out", "hinge": hinge(0)}}])
    if R.errors:
        say(False, "a pendulum and its wheels", R.errors[:1])
    else:
        a, w, r = [P[k]["move"]["each"][0] for k in "awr"]
        at = lambda e, v: e["turn"] * MV.place_of(e, v)
        say(abs(at(a, 0.25) - 6) < 1e-6 and abs(at(a, 0.75) + 6) < 1e-6 and abs(at(a, 0.5)) < 1e-6, "a pendulum swings as far to one side as to the other")
        say(abs(w["turn"] - 24) < 1e-6 and w["on"] and abs(at(w, 0.3) - 12) < 1e-6 and abs(at(w, 0.45) - 12) < 1e-6 and abs(at(w, 0.7) - 24) < 1e-6, "an escape wheel goes on half a tooth at each swing and stands between them", [at(w, v / 10) for v in range(11)])
        say(abs(r["turn"] - 36) < 0.5 and abs(at(r, 0.3) - at(r, 0.7)) < 0.3, "a ratchet goes on a tooth on the way out and rests on the way back", [round(at(r, v / 10), 1) for v in range(11)])
    # a crank and its rod: the rod keeps its length; a rocker too
    rod = lambda to, on: {"form": "rod", "name": "con", "from": [0, 1, 0], "to": to, "radius": 0.1, "ends": {"from": "crank", "to": on}}
    crank = {"id": "crank", "move": {"turns": 0.25, "hinge": hinge(0)}}
    for name, mv, to in (("a piston", {"pinned": "con", "slide": [0, 1, 0]}, [0, -4, 0]), ("a rocker", {"pinned": "con", "hinge": hinge(4, 1)}, [4, -2.5, 0])):
        R, P = page([crank, {"id": "x", "move": mv}, {"id": "links", "s": [rod(to, "x")]}])
        sh = P["links"]["shapes"][0]
        L = [FR.length_of(FR.stretched(sh, lambda k: GE.true_pose(P[k]["move"]["each"], v / 40))) for v in range(41)] if not R.errors else [0, 9]
        say(not R.errors and not R.warnings and max(L) - min(L) < 0.02 * L[0], "%s pinned to a rod goes where the crank pushes it, and the rod keeps its length" % name, (R.errors[:1], R.warnings[:1], min(L), max(L)))
    R, _ = page([crank, {"id": "x", "move": {"pinned": "con", "hinge": hinge(20, 1)}}, {"id": "links", "s": [rod([18.5, 1, 0], "x")]}])
    say(not any("internal" in e for e in R.errors), "a rocker with a long rod is worked out or refused, not guessed", R.errors[:1])
    # a follower: on a wedge that slides under it, on a cam, and what rests on it
    wedge = {"id": "k", "move": {"when": [[0, 1], [1, 0]], "slide": [-10, 0, 0]}, "s": [{"form": "plan", "name": "blade", "at": [0, 0, 0], "depth": 1, "outline": [[-4, -1], [4, -1], [4, 0], [0, 2], [-4, 2]]}]}
    pin = lambda n, y, on: {"id": n, "move": {"rests": on, "slide": [0, 4, 0]}, "s": [{"form": "rod", "name": n + "-rod", "from": [0, y, 0], "to": [0, y + 2, 0], "radius": 0.001}]}
    R, P = page([wedge, pin("low", 0, "blade"), pin("top", 2, "low")])
    if R.errors:
        say(False, "a follower on a sliding wedge", R.errors[:1])
    else:
        up = lambda k, v: (lambda e: e["way"][1] * MV.place_of(e, v))(P[k]["move"]["each"][0])
        say(abs(up("low", 1.0) - 2) < 0.03 and abs(up("low", 0.8) - 1) < 0.05 and up("low", 0.3) < 0.01 and abs(up("top", 0.8) - up("low", 0.8)) < 0.05, "a pin rides the outline of a key, and a second pin rides on the first", [round(up("low", v / 10), 2) for v in range(11)])
    cam = {"id": "cam", "move": dict(turn), "s": [{"form": "plan", "name": "disc", "at": [0, 0, 0], "depth": 1, "outline": [["arc", 1, 0, 2, 0, 360]]}]}
    arm = {"id": "arm", "move": {"rests": "cam", "swing": 40, "hinge": hinge(-6, 2.2)}, "s": [{"form": "plan", "name": "lever", "at": [-6, 2.2, 0], "depth": 1, "outline": [[-0.5, -0.2], [7, -0.2], [7, 0.2], [-0.5, 0.2]]}]}
    R, P = page([cam, arm])
    say(not R.errors and 2 < max(q[1] for q in P["arm"]["move"]["each"][0]["when"]) * 40 < 20, "a lever is swung by a cam, about its own hinge", R.errors[:1])
    R, _ = page([wedge, dict(pin("low", 0, "blade"), move={"rests": "blade", "slide": [0, 1, 0]})])
    say(R.errors and "is pushed 2.00" in R.errors[0], "a follower pushed further than it may go is told how far", R.errors[:1])
    # holes drilled through a solid; a part shifted; a thread; a fading part
    R, P = page([{"id": "p", "s": [{"form": "turned", "name": "barrel", "toward": "right", "at": [0, 0, 0], "profile": [[0, 0], [3, 0], [3, 10], [0, 10]], "holes": [{"from": [2, 0, 0], "to": [2, 5, 0], "radius": 0.7, "repeat": {"count": 3, "step": [2, 0, 0]}}, {"from": [-1, 0, 0], "to": [8, 0, 0], "size": [1, 2]}]}]}])
    if R.errors:
        say(False, "holes drilled through a turned solid", R.errors[:1])
    else:
        sh = P["p"]["shapes"][0]
        import solids as SO
        n = next(iter(FR.nodes(SO.Node, "p", sh, 0.4)))
        o = [n.dist((x - 5, y, 0.0)) for x, y in ((4, 2), (3, 2), (1, 0.5), (9, 0.5))]
        ends = [r for r, _ in ((run[-1][1] + h["deep"], 0) for h in sh["voids"][:1] for run in h["lining"]["runs"] if run)]
        say(o[0] > 0.6 and o[1] == 0 and o[2] > 0.3 and o[3] == 0 and len(sh["voids"]) == 4 and 2.8 < min(ends) <= max(ends) < 3.01, "chambers and a keyway through a turned solid are empty, their walls end at its skin", (o, min(ends), max(ends)))
    R, P = page([{"id": "a", "shift": [1, 2, 0], "move": sway, "s": [{"form": "box", "at": [0, 0, 0], "size": [1, 1, 1]}]}, {"id": "t", "s": [{"form": "tube", "name": "thread", "radius": 0.1, "path": [[0, 9, 0], {"at": [1, 2, 0], "on": "a"}, [0, -5, 0]]}, {"form": "box", "at": [0, 0, 0], "size": [1, 1, 1]}]}])
    say(not R.errors and P["a"]["move"]["each"][0]["line"][0][1] == 2 and P["t"]["shapes"][0]["riders"] == {"1": "a"}, "a part is moved over with its hinge, and a thread goes with it", R.errors[:1])
    R, _ = page([{"id": "a", "move": sway, "fade": [[0, 1], [0.8, 0.2]]}, {"id": "b", "fade": [[0, 2], [1, 1]]}])
    say(len(R.errors) == 1 and "fade lists" in R.errors[0], "a fade is moments and shares from 0 to 1", R.errors)
    R, _ = page([{"id": "b", "s": [{"form": "box", "at": [0, 0, 0], "size": [10, 20, 5], "wall": 0.5, "holes": [{"side": "front", "at": [0, 4, 0], "radius": 4}, {"side": "front", "at": [0, -4, 0], "size": [6, 9]}]}]}])
    say(R.errors and "run into each other" in R.errors[0], "two holes that overlap in one wall are refused", R.errors[:1])
    R, _ = page([{"id": "b", "s": [{"form": "box", "at": [0, 0, 0], "size": [14, 28, 6], "wall": 0.5, "round": 0.3, "open": "front"}]}])
    say(len(R.errors) == 1 and "/round" in R.errors[0], "a wall thicker than the corners are round blames the corners", R.errors[:1])
    # said to move, and still
    d = {"parts": [{"id": "great", "name": "Great wheel", "shapes": []}, {"id": "hands", "name": "Hands", "shapes": []}, {"id": "motor", "name": "Motor", "shapes": []}],
         "labels": [{"part": "great", "text": "Turns as the cord unwinds."}, {"part": "motor", "text": "Turns the drum."}], "steps": [{"caption": "The even ticks turn the two hands."}]}
    R = validate.Report()
    GE.said(R, d)
    say(len(R.warnings) == 2 and "'great'" in R.warnings[0] and "'hands'" in R.warnings[1], "a label or a step that says a still part turns is noticed, one that turns something else is not", R.warnings)
    text, _ = LOOK.sheet("x.html", [("shut", "#shut,at"), ("step 1", "#step=1,at")])
    say("'drawn'" in text and text.count("<iframe") == 2 and "tellDrawn" in (ROOT / "assets" / "runtime" / "player-3.js").read_text(encoding="utf-8"), "a picture waits for each view to say that it has drawn")
    S = "\n".join("This is the plain sentence number %d of the page." % i for i in range(60)) + "\nIt was invented in 1890 because the first ones broke."
    say(len(Q.digest(S)) <= 20 and "1890" in Q.digest(S)[-1], "a page without search words comes as a short digest", len(Q.digest(S)))
    return failed


def rolling_tests():
    """wheels inside a ring, wheels carried round on a turning part, and bevel wheels: how fast, which way, teeth in gaps, and what is refused"""
    import free as FR
    import moves as MV
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  rolling: " + text + ("" if ok else ": %s" % (why,)))

    def page(*parts):
        d = {"format": "illustrate/1", "space": "xyz", "orientation": "upright", "motion": {"play": {"seconds": 4}}, "parts": [
            dict({k: v for k, v in p.items() if k != "s"}, name=p["id"], shapes=[dict({"type": "solid", "material": "casing"}, **s) for s in p.get("s", [{"form": "ball", "at": [0, 0, 0], "radius": 1}])]) for p in parts]}
        d, R = copy.deepcopy(d), validate.Report()
        FR.expand(R, d, validate.check_keys)
        return R, {p["id"]: p for p in d["parts"]}
    once = lambda deg, at=(0, 0, 0), w="front": {"when": [[0, 0], [1, 1]], "swing": deg, "hinge": {"at": list(at), "toward": w}}
    own = lambda P, k: round(P[k]["move"]["each"][-1]["turn"], 3)
    wheel = lambda n, at, z, r, form="gear", **k: dict({"form": form, "name": n, "at": at, "teeth": z, "radius": r, "depth": 0.5}, **k)

    def clash(P, a, b, wrong=None):
        """how many points of two wheels lie in each other at four moments; wrong: with that part turning the other way"""
        if wrong:
            P = copy.deepcopy(P)
            P[wrong]["move"]["each"][-1]["turn"] *= -1
        n = 0
        for t in (0.007, 0.014, 0.021, 0.028):
            for x, y in ((a, b), (b, a)):
                X, Y = [MV.free_pose(P[q]["move"], t) if P[q].get("move") else MV.STILL for q in (x, y)]
                far, M = FR.distance(P[y]["shapes"][0]["pieces"][0]), P[y]["shapes"][0]["places"][0]
                C = FR.cloud(P[x]["shapes"][0], 0.12, 99)
                n += sum(far(FR.local(M, MV.back(Y, MV.at(X, p)))) <= 0 for p in C[::max(1, len(C) // 900)])
        return n
    has = lambda L, *words: any(all(w in t for w in words) for t in L)
    fits = lambda P, a, b, wrong: clash(P, a, b) == 0 < clash(P, a, b, wrong)
    ring = wheel("r1", [0, 0, 0], 40, 4, "ring")
    small = lambda n, deg, on="r", **k: dict({"id": n, "rides": "c", "move": {"meshes": on}, "s": [wheel(n + "1", [round(3 * f(math.radians(deg)), 4) for f in (math.cos, math.sin)] + [0], 10, 1)]}, **k)
    three = [small("p", 0), small("q", 120), small("u", 240)]
    sun = lambda **m: {"id": "s", "move": m, "s": [wheel("s1", [0, 0, 0], 20, 2)]}
    # a wheel in a ring, either one driving
    R, P = page({"id": "r", "move": once(90), "s": [ring]}, {"id": "g", "move": {"meshes": "r"}, "s": [wheel("g1", [2.4, 1.8, 0], 10, 1)]})
    say(not R.errors + R.warnings and own(P, "g") == 360 and fits(P, "g", "r", "g"), "a ring turns the wheel in it the same way round, tooth in gap", (R.errors + R.warnings)[:1])
    R, P = page({"id": "r", "move": {"meshes": "g"}, "s": [ring]}, {"id": "g", "move": once(360, (3, 0, 0)), "s": [wheel("g1", [3, 0, 0], 10, 1)]})
    say(not R.errors + R.warnings and own(P, "r") == 90 and fits(P, "g", "r", "r"), "and a wheel turns the ring round it", (R.errors + R.warnings)[:1])
    # carried round: as seen from the carrier
    R, P = page({"id": "r", "s": [ring]}, {"id": "c", "move": once(100)}, *three)
    say(not R.errors + R.warnings and own(P, "p") == -400 and fits(P, "p", "r", "p") and fits(P, "q", "r", "q"), "a wheel carried round inside a still ring rolls backward on it", (R.errors + R.warnings)[:1])
    R, P = page({"id": "r", "s": [ring]}, sun(**once(300)), {"id": "c", "move": {"meshes": ["s", "r"]}}, *three)
    say(not R.errors + R.warnings and own(P, "c") == 100 and own(P, "p") == -400 and all(clash(P, k, x) == 0 for k in "pqu" for x in "rs"), "a sun gear and a still ring take the carrier round at the speed of the teeth", (R.errors + R.warnings)[:1])
    R, P = page({"id": "r", "s": [ring]}, sun(meshes="p"), {"id": "c", "move": once(100)}, *three)
    say(not R.errors + R.warnings and own(P, "s") == 300 and fits(P, "p", "s", "s"), "and a carrier drives the sun gear through its wheels", (R.errors + R.warnings)[:1])
    R, P = page({"id": "r", "move": once(60), "s": [ring]}, sun(**once(300)), {"id": "c", "move": {"meshes": ["r", "s"]}}, *three)
    say(not R.errors + R.warnings and own(P, "c") == 140 and own(P, "p") == -320, "with both of them turning it goes by both", (R.errors + R.warnings)[:1])
    # two bevel wheels, at a right angle and at another
    c, s = round(math.cos(math.radians(60)), 6), round(math.sin(math.radians(60)), 6)
    big = {"id": "a", "move": once(90, w="right"), "s": [wheel("a1", [-1.5, 0, 0], 24, 3, "bevel", toward="right")]}
    for name, at, w, cone in (("a right angle", [0, 3, 0], "down", 63.435), ("60 degrees", [-0.201, 3.75, 0], [c, -s, 0], 40.893)):
        R, P = page(big, {"id": "b", "move": {"meshes": "a"}, "s": [wheel("b1", at, 12, 1.5, "bevel", toward=w)]})
        q = P["a"]["shapes"][0]["pieces"][0]["teeth"]["rise"][0] if not R.errors else (1, 0)
        say(not R.errors + R.warnings and own(P, "b") == -180 and abs(math.degrees(math.atan2(q[1], q[0])) - cone) < 0.01 and fits(P, "a", "b", "b"), "two bevel wheels whose shafts cross at %s get their cones from their teeth, and run in each other's gaps" % name, (R.errors + R.warnings)[:1] or q)
    if not R.errors:
        g = P["a"]["shapes"][0]["pieces"][0]
        say(math.hypot(*g["teeth"]["rise"][1]) < 0.75 * math.hypot(*g["teeth"]["rise"][0]), "their teeth grow smaller toward where the shafts cross", g["teeth"]["rise"])
    side = lambda n, x, w, deg: {"id": n, "move": once(deg, w="right"), "s": [wheel(n + "1", [x, 0, 0], 20, 2, "bevel", toward=w)]}
    R, P = page(side("l", -1, "right", 100), side("m", 1, "left", 40), {"id": "c", "move": {"meshes": ["l", "m"]}}, {"id": "p", "rides": "c", "move": {"meshes": "l"}, "s": [wheel("p1", [0, 2, 0], 10, 1, "bevel", toward="down")]})
    say(not R.errors + R.warnings and own(P, "c") == 70 and own(P, "p") == -60 and fits(P, "p", "l", "p") and clash(P, "p", "m") == 0, "a differential goes round at the middle of its two sides", (R.errors + R.warnings)[:1])
    # what is refused or warned about, and what to do
    turn = {"id": "r", "move": once(90), "s": [ring]}
    inner = lambda *a, **k: page(turn, {"id": "g", "move": {"meshes": "r"}, "s": [wheel("g1", *a, **k)]})
    b = lambda at, w, **k: page(dict(big, s=[dict(big["s"][0], **k)]), {"id": "b", "move": {"meshes": "a"}, "s": [wheel("b1", at, 12, 1.5, "bevel", toward=w)]})
    alone = {"id": "c", "move": {"meshes": ["s", "r"]}}
    for name, R, words in (
            ("a wheel as large as its ring", inner([0, 0, 0], 40, 4)[0], ("does not fit inside 'r1'", "fewer teeth")),
            ("one with a tooth fewer", inner([0.1, 0, 0], 39, 3.9)[0], ("only one fewer", "two teeth fewer")),
            ("a wheel too near the middle of its ring", inner([2, 0, 0], 10, 1)[0], ("do not meet", "[3.0, 0.0, 0.0]")),
            ("one beside its ring", inner([3, 0, 1], 10, 1)[0], ("not lie in one plane", "[0.0, 0.0, -1.0]")),
            ("a ring in a ring", page(turn, {"id": "g", "move": {"meshes": "r"}, "s": [dict(ring, name="g1")]})[0], ("a ring has its teeth inside",)),
            ("a carrier that turns about another line", page({"id": "r", "s": [ring]}, {"id": "c", "move": once(100, (1, 0, 0))}, small("p", 0))[0], ("does not run through the middle", "[0.0, 0.0, 0.0]")),
            ("a carrier without wheels", page({"id": "r", "s": [ring]}, sun(**once(300)), alone)[0], ("no wheel rides on 'c'",)),
            ("a sun gear and a ring that both stand still", page({"id": "r", "s": [ring]}, {"id": "s", "s": [wheel("s1", [0, 0, 0], 20, 2)]}, alone, small("p", 0))[0], ("neither 's' nor 'r' turns",)),
            ("a bevel wheel in the wrong place", b([0, 4, 0], "down")[0], ("do not meet", "[0.0, 3.0, 0.0]")),
            ("one that points away", b([0, 3, 0], "up")[0], ("points away", "[0.0, -1.0, 0.0]")),
            ("one with another cone", b([0, 3, 0], "down", cone=45)[0], ("needs 63.4", "Leave `cone` out")),
            ("one that meets none and has no cone", page({"id": "a", "s": big["s"]})[0], ("nothing says how steep", '"cone": 45'))):
        say(has(R.errors, *words), "%s is refused, with what to do" % name, R.errors[:2])
    for name, R, words in (
            ("teeth of two sizes in a ring", inner([3, 0, 0], 14, 1)[0], ("not the same size", "10 teeth")),
            ("a carrier turned by hand at a wrong speed", page({"id": "r", "s": [ring]}, sun(**once(300)), {"id": "c", "move": once(50)}, *three)[0], ("do not go together",)),
            ("wheels at uneven places round", page({"id": "r", "s": [ring]}, sun(**once(300)), alone, small("p", 0), small("q", 100))[0], ("of a tooth off", "divides"))):
        say(not R.errors and has(R.warnings, *words), "%s: a warning" % name, (R.errors + R.warnings)[:2])
    return failed


def free_tests():
    """solids placed by x, y and z: their places, their cut, their moves, and that every starter-like page of them builds"""
    import fields
    import free as FR
    import moves as MV
    import outline as OL
    import solids as SO
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  free: " + text + ("" if ok else ": %s" % (why,)))
    plain = start.load("free")

    def page(shapes, **more):
        """what the solids of one part become: (the report, the file after free.expand)"""
        d = copy.deepcopy(dict({"format": "illustrate/1", "space": "xyz", "orientation": "upright", "cut": {"boxes": {"c": {"front": 0}}}, "parts": [{"id": "p", "name": "P", "shapes": [dict({"type": "solid", "material": "casing"}, **s) for s in shapes]}]}, **more))
        R = validate.Report()
        FR.expand(R, d, validate.check_keys)
        return R, d
    # every form in the field tables is known to the build, builds from its own example, and takes just the keys of its table
    bad = []
    for f, (may, must) in FR.FORMS.items():
        rows, snip = next((r, s) for k, _, r, s in fields.SECTIONS if k == "solid:" + f)
        wheels = [{"form": "gear", "name": n, "at": [x, 0, 0], "teeth": z, "radius": z / 8, "depth": 0.3} for n, x, z in (("chainring", 9, 32), ("sprocket", 0, 16))] if f == "chain" else []
        R, d = page([{k: v for k, v in json.loads(snip).items() if k != "cut"}] + wheels)
        if R.errors or {k for k, *_ in rows} != may | FR.SHARED or {k for k, _, x, _ in rows if x == "required"} != must | {"type", "form", "material"}:
            bad.append((f, R.errors[:1]))
    say(not bad and {k[6:] for k, *_ in fields.SECTIONS if k.startswith("solid:")} == set(FR.FORMS), "the tables name every form with its keys, and their examples build", bad)
    # places: the same solid in a thing that stands and in one that lies, seen from the page
    box = {"form": "box", "at": [5, 2, 1], "size": [4, 2, 6]}
    ends = lambda d: [tuple(round(f(q[k] for q in FR.cloud(d["parts"][0]["shapes"][0], 1.0)), 3) for f in (min, max)) for k in range(3)]
    up, across = ends(page([box])[1]), ends(page([box], orientation="horizontal")[1])
    say(up == [(-2, 2), (1, 3), (-3, 3)] and across == [(-1, 1), (3, 7), (-3, 3)], "a box lies where it was put, its middle on the main axis", (up, across))
    R, d = page([{"form": "rod", "from": [0, 0, 0], "to": [3, 0, 4], "radius": 0.5}, {"form": "rod", "from": [0, 0, 0], "to": [0, 9, 0], "radius": 0.1}])
    sh = d["parts"][0]["shapes"][0]
    tip = FR.placed(sh["places"][0], (0, 0, 5))
    n = next(iter(FR.nodes(SO.Node, "p", sh, 0.3)))
    mid = tuple((a + b) / 2 for a, b in zip(tip, FR.placed(sh["places"][0], (0, 0, 0))))
    say(abs(tip[0] - n.pts[0][0]) < 6 and n.dist(mid) == 0 and abs(n.dist(tuple(m + q for m, q in zip(mid, (0, 2, 0)))) - 1.5) < 1e-6, "a rod runs from point to point, and its distance is measured from its skin")
    R, d = page([{"form": "box", "at": [0, 0, 0], "size": [1, 1, 1], "repeat": [{"count": 3, "step": [2, 0, 0]}, {"count": 4, "round": "up", "about": [0, 0, 0]}], "mirror": "z"}])
    S = d["parts"][0]["shapes"]
    det = lambda M: FR.dot(FR.cross((M[0], M[3], M[6]), (M[1], M[4], M[7])), (M[2], M[5], M[8]))
    say([len(s["places"]) for s in S] == [12, 12] and all(det(M) > 0.999 for s in S for M in s["places"]), "rows, rings and mirrored twins, none of them inside out", [len(s["places"]) for s in S])
    # hollow bodies: the wall is solid, the hollow is empty, a hole goes through on any side
    case = {"form": "box", "at": [0, 0, 0], "size": [10, 8, 6], "wall": 0.5, "round": 1, "holes": [{"side": "left", "at": [0, 0, 0], "radius": 1.5}, {"side": "up", "at": [1, 0, 0], "size": [3, 2]}]}
    R, d = page([case])
    far = next(iter(FR.nodes(SO.Node, "p", d["parts"][0]["shapes"][0], 0.5))).dist
    got = [far(q) > 0 for q in ((0, 0, 0), (-4.75, 0, 0), (1, 3.75, 0))] + [far(q) == 0 for q in ((4.75, 0, 0), (-4.75, 2, 0), (-3, 3.75, 0), (0, 0, 2.75))]
    say(not R.errors and all(got), "a hollow box has walls, a hollow, and holes in any side", (R.errors[:1], got))
    say(any("hollow" in e for e in page([dict(case, wall=3.5)])[0].errors) and any("over the edge" in e or "into the walls" in e for e in page([dict(case, holes=[{"side": "left", "at": [0, 3, 0], "radius": 2}])])[0].errors), "a wall without a hollow and a hole over an edge are refused with their measures")
    # the cut and the moves
    w = page([box], cut={"boxes": {"c": {"front": 2}, "e": {"from": [0, 0, 0], "to": [5, 4, 9]}}}, orientation="horizontal")[1]["cut"]["boxes"]
    say(SO.taken((0, 0, 1.5), w["c"]) and not SO.taken((0, 0, 0.5), w["c"]) and SO.taken((-1, 4, 0), w["e"]) and not SO.taken((-1, 6, 0), w["e"]), "a box of space takes away what lies in it, in a thing that lies too", w)
    R, d = page([], orientation="horizontal", motion={"play": {"seconds": 5}}, steps=[{"play": [0.2, 0.6]}], parts=[{"id": "p", "name": "P", "shapes": [dict({"type": "solid", "material": "casing"}, **box)],
                "move": {"when": [[0.2, 0], [0.4, 1]], "swing": 90, "hinge": {"at": [5, 2, 1], "toward": "front"}, "slide": [0, 1, 0]}}])
    M = MV.free_pose(d["parts"][0]["move"], 1.0)
    q = MV.at(M, (0.0, 7.0, 0.0))       # 2 to the right of the hinge, seen from in front: a quarter turn against the clock lifts it by 2, the shift by 1
    say(not R.errors and max(abs(a - b) for a, b in zip(q, (-3, 5, 0))) < 1e-6 and d["steps"][0]["sweep"] == {"of": "play", "from": 0.2, "to": 0.6} and d["motion"]["quantities"]["p-moves"]["of"] == "play", "a part swings about its hinge against the clock, slides, and follows the clock", (R.errors[:1], q))
    # several motions of one part, parts that carry others, springs and rods held by them
    hinge = lambda at, toward="front": {"at": at, "toward": toward}

    def moving(parts, **more):
        return page([], motion={"play": {"seconds": 5}}, parts=[dict({"id": k, "name": "P", "shapes": [dict({"type": "solid", "material": "casing"}, **s) for s in v.pop("shapes", [box])]}, **v) for k, v in copy.deepcopy(parts).items()], **more)
    two = {"cam": {"move": [{"when": [[0, 0], [0.5, 1], [1, 0]], "slide": [0, 4, 0]}, {"when": [[0.5, 0], [1, 1]], "swing": 90, "hinge": hinge([5, 2, 1])}]}}
    R, d = moving(two)
    mv = d["parts"][0]["move"]
    at = lambda mv, v, p: tuple(round(x, 6) for x in MV.at(MV.free_pose(mv, v), p))
    say(not R.errors and mv["by"] == "play" and at(mv, 0.5, (2.0, 2.0, 0.0)) == (2, 6, 0) and at(mv, 0.75, (0.0, 2.0, 0.0)) == (0, 4, 0) and at(mv, 1.0, (2.0, 2.0, 0.0)) == (0, 4, 0), "a part does two motions, each at its own moments, and its hinge goes along", (R.errors[:1], mv))
    R, d = moving({"lever": {"move": {"when": [[0, 0], [1, 1]], "swing": 90, "hinge": hinge([5, 2, 1])}}, "jack": {"rides": "lever", "move": {"when": [[0.5, 0], [1, 1]], "slide": [1, 0, 0]}}, "pin": {"rides": "jack"}})
    lever, jack, pin = [p["move"] for p in d["parts"]]
    say(not R.errors and "each" not in lever and at(jack, 1.0, (0.0, 2.0, 0.0)) == (0, 3, 0) and pin["each"] == jack["each"] and not any("rides" in p for p in d["parts"]), "a part rides on another, and moves on it as if that one stood still", (R.errors[:1], jack))
    bad = [moving(q)[0].errors for q in ({"a": {"rides": "b"}, "b": {}}, {"a": {"rides": "b"}, "b": {"rides": "a"}}, {"a": {"rides": "b", "move": {"by": "drive", "slide": [1, 0, 0]}}, "b": {"move": {"when": [[0, 0], [1, 1]], "slide": [1, 0, 0]}}})]
    say(all(any(w in e for e in E) for E, w in zip(bad, ("which does not move", "ride in a ring", "follows drive"))), "what cannot carry a part is refused by its name", bad)
    drum = {"drum": {"move": {"turns": 1.5, "hinge": hinge([5, 2, 1]), "when": [[0, 0], [0.2, -0.5], [0.4, 1]]}}, "shirt": {"rides": "drum"}}
    R, d = moving(drum)
    mv = d["parts"][0]["move"]
    say(not R.errors and MV.free_pose(mv, 0.3) == MV.STILL and len(MV.swept(mv)) >= 11 and d["parts"][1]["move"]["each"] == mv["each"], "a drum turns on and on, with what lies in it, and takes the room of its whole turn", (R.errors[:1], mv))
    when = lambda **q: moving({"a": {"move": dict({"hinge": hinge([0, 0, 0])}, **q)}})[0].errors
    got = when(swing=30, when=[[0, 0], [0.5, 1.4]]) + when(swing=30, when=[[0, 0], [1.2, 1]]) + when(swing=5000) + when(swing=30, turns=1) + when(swing=30, when=[[0, 0], [1, 1, "bouncy"]])
    say(len(got) == 5 and "when/1: the place 1.4 is outside 0 to 1" in got[0] and "the moment 1.2 is outside the round" in got[1] and "swings 3600" in got[2] and "two motions" in got[3] and "faster" in got[4] and not any("`turn`" in e or "/turn:" in e for e in got), "each wrong number of a move is named by its own key and place", got)
    P = moving({"a": {"move": {"when": [[0, 0], [0.6, 1, "faster"]], "slide": [1, 0, 0]}}})[1]["motion"]["quantities"]["a-moves"]["points"]
    say(len(P) == 7 and P[-1] == [0.6, 1] and P[3][1] < 0.2 and all(a[1] <= b[1] for a, b in zip(P, P[1:])), "a hammer speeds up on its way", P)
    coil = {"form": "spring", "from": [5, 3, 1], "to": [5, 8, 1], "radius": 1, "turns": 8, "wire": 0.1, "ends": {"to": "press"}}
    press = lambda far: {"press": {"move": {"when": [[0, 0], [0.5, 1], [1, 0]], "slide": [far, -3, 0]}}, "hold": {"shapes": [coil]}}
    R, d = moving(press(0))
    sh, up = d["parts"][1]["shapes"][0], d["parts"][0]["move"]
    pose = lambda v: lambda k: MV.free_pose({"each": [dict(up, when=None)]}, v)
    short = FR.stretched(sh, pose(1.0))
    top = max(q[1] for q in FR.cloud(short, 0.5))
    say(not R.errors and abs(top - 5) < 0.02 and abs(short["pieces"][0]["wire"] - 0.1) < 1e-9 and FR.stretched(sh, pose(0.0))["pieces"][0]["w"] == sh["pieces"][0]["w"], "a spring grows shorter as the part that holds it comes nearer", (R.errors[:1], top))
    aside_ = FR.stretched(sh, lambda k: (MV.STILL[0], (3.0, 0.0, 0.0)))
    tip = FR.placed(aside_["places"][0], (0, 0, FR.length_of(aside_)))
    say(max(abs(a - b) for a, b in zip(tip, (3, 8, 0))) < 1e-6, "and leans after it when it goes aside", tip)
    tight = moving({**press(0), "hold": {"shapes": [dict(coil, turns=14)]}})[0].errors
    loose = moving({**press(0), "hold": {"shapes": [dict(coil, ends={"to": "nobody"})]}})[0].errors
    R = moving({**press(0), "hold": {"shapes": [{"form": "rod", "from": [5, 3, 1], "to": [5, 8, 1], "radius": 0.2, "ends": {"to": "press"}}]}})[0]
    say(any("only 2.00 long at the moment 0.5" in e for e in tight) and any("which moving part holds an end" in e for e in loose) and any("a stiff rod keeps its length" in w for w in R.warnings), "a spring without room for its turns and a rod that would have to stretch are found", (tight, loose, R.warnings))
    # where the reader stands, and a thing that leans
    R, d = page([{"form": "rod", "from": [-10, 0, 0], "to": [10, 0, 0], "radius": 0.5}], orientation="horizontal", lean=30)
    q = sorted(((p[1], -p[0]) for p in FR.cloud(d["parts"][0]["shapes"][0], 1.0)))
    say(not R.errors and "lean" not in d and abs(q[-1][0] - 8.9) < 0.2 and abs(q[-1][1] - 5) < 0.6, "a long thing leans, its right end up", (R.errors[:1], q[-1]))
    say(any("lean" in e for e in page([box], lean=20, cut={"boxes": {"c": {"from": [0, 0, 0], "to": [1, 1, 1]}}})[0].errors), "but not through a box that stands straight")
    kept = dict(OL.ORIENT)
    OL.set_orientation({"seen": "right", "orientation": "upright"})
    a, view = OL.P("AZ0"), list(OL.base_now())
    OL.set_orientation({"orientation": "upright", "view": {"base": view}})
    say(a == 28 and OL.P("AZ0") == 28, "the reader may stand on the right, and a built page says so too", (a, view))
    OL.ORIENT.update(kept)
    # an iris: one blade on top of the other round an opening
    R, d = page([{"form": "iris", "at": [0, 0, 0], "radius": 3, "opening": 1, "blades": 7}])
    far = next(iter(FR.nodes(SO.Node, "p", d["parts"][0]["shapes"][0], 0.3))).dist
    say(not R.errors and far((0.0, 0.0, 0.0)) > 0.8 and any(far((x / 20, 1.6, 0.9)) == 0 for x in range(-8, 9)), "an iris leaves its opening free", (R.errors[:1], far((0.0, 0.0, 0.0))))
    # whole pages
    R, out = validate.validate(plain)
    solids = [s for p in out["parts"] for s in p["shapes"]]
    say(all(s["type"] == "solid" and "pieces" in s for s in solids) and "space" not in out and out["extent"][2] > 4 and not any(k.startswith("_") for k in out), "the page gets pieces and places, and nothing of the build's own notes", [k for k in out if k.startswith("_")])
    say(out["steps"][0]["lens"]["show"] and len(out["steps"][0]["lens"]["show"]) >= 6, "a close-up shows the subject among all that stands round it")

    R, out = validate.validate(json.loads((HERE / "fixtures" / "soap-pump.json").read_text(encoding="utf-8")))
    say(not R.errors and len(R.warnings) == 1 and out["orientation"] == "upright" and "liquid" in json.dumps(out["parts"][1]), "a tall thing stands up by itself, with a liquid cut by the same box", (R.errors + R.warnings[1:])[:2])

    def errors(change):
        d = copy.deepcopy(plain)
        change(d)
        R = validate.validate(d)[0]
        return R.errors + ["WARN " + w for w in R.warnings]
    lift = errors(lambda d: d["parts"][4]["shapes"][1].update(at=[-6, -1, -1.6]))
    say(any("hangs in the air" in e and "The way to it is about" in e for e in lift), "a solid that hangs in the air is told which way to go", lift[:1])
    several = errors(lambda d: (d["steps"][0].update(marks=[{"type": "turn"}]), d["steps"][1].update(caption="word " * 30), d["parts"][0].update(rides="nobody")))
    say(sum(any(w in e for e in several) for w in ("a mark is a push", "caption has 30 words", "rides names another part")) == 3, "what is wrong in different places is said in one run", several)
    import lens as LN
    cam_ = {"parts": [{"id": "curtain", "name": "Curtain", "shapes": [{"type": "solid", "name": "blind"}]}, {"id": "release", "name": "Shutter button", "shapes": [{"type": "solid", "name": "cap"}]}], "labels": []}
    got = [LN.caption_check(cam_, {}, ["blind"], c) for c in ("Shutter open before the film", "Shutter button pressed down")]
    say(got[0] is None and got[1] is not None and "'release'" in got[1][0], "a caption names a part by its whole name only", got)
    say("## What moves" in start.section("What moves") or "### What moves" in start.section("What moves"), "a heading of the guide for solids is found by its words")
    tall = errors(lambda d: d.update(likeness={"size": [10, 12, 8], "knownBy": ["shell", "arm", "tip"]}))
    say(any("likeness/size" in e and "too" in e for e in tall), "a drawing with other shares than the real thing is told so", tall[:2])
    say(any("space" in e for e in errors(lambda d: d.pop("space"))), "solids need the file's word that places are x, y and z")
    said = lambda title: (lambda R: (validate.MX.scope(R, {"space": "xyz", "meta": {"title": title}}), R.errors)[1])(validate.Report())
    say(said("Dog") and not any(said(x) for x in ("Sewing machine", "Alarm clock", "V8 engine", "Bicycle", "Padlock")), "a title is refused for a person or an animal only")
    js = (ROOT / "assets" / "runtime" / "solid.js").read_text(encoding="utf-8")
    say(all("'%s'" % k in js for k in ("box", "plan", "shell", "turned", "ball", "coil")), "the page draws every kind of piece")
    return failed


def still_tests():
    """things that stand still and organs: a page without a control, soft shapes, likeness, a close-up into a thick body, and what
    start.py says of organs, ideas and animals"""
    import contextlib
    import io
    import detail
    import quotes
    import soft
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  still: " + text + ("" if ok else ": %s" % (why,)))

    def refused(kind, change, words, text):
        d = start.load(kind)
        change(d)
        R = validate.validate(d)[0]
        say(any(words in e for e in R.errors), text, R.errors[:2])
    out = validate.validate(start.load("still"))[1]
    say(out["motion"]["still"] is True and not any(k.startswith("off") for k in out["routes"]), "a page without `motion` has no control and no switched-off page", list(out["routes"]))
    say("the control and gauges" not in validate.page_blocks(out), "and keeps no room for one")
    drive = {"drive": {"name": "Light", "idle": 0.2, "start": 0.6}, "quantities": {"on": {"type": "table", "of": "drive", "points": [[0, 0], [1, 1]]}}, "running": "on"}
    refused("still", lambda d: d.update(motion=drive), "changes nothing a reader can see", "a control that changes nothing in the drawing is refused")
    refused("still", lambda d: d["steps"][0].update(hold={"drive": 1}), "no control to hold", "a step cannot hold a control that is not there")
    refused("organ", lambda d: d["parts"][2]["shapes"][0].update(radius=[1, 1]), "one radius for each point", "a limb has as many radii as its path has points")
    refused("organ", lambda d: d["parts"][2]["shapes"][0].update(bore=[0.7, 0.75, 1.2, 0.9]), "leaves no wall", "a limb's hollow leaves a wall at every point")
    ring = {"type": "revolve", "name": "ring", "profile": [[2.8, 6, 1], [3.6, 7, 1], [2.8, 8, 1]], "layer": "lining", "material": "tissue", "swells": {"by": "beat", "to": [[2, 6, 1], [3.6, 7, 1], [2.8, 8, 1], [2.4, 8, 1]]}}
    refused("organ", lambda d: d["parts"][1]["shapes"].append(ring), "the profile has", "both outlines of a shape that swells have the same number of points")
    refused("organ", lambda d: d["likeness"]["proportions"][0].update({"is": [0.2, 0.3]}), "in the drawing it is", "a proportion that is off is refused with its measure")
    refused("organ", lambda d: d["likeness"]["knownBy"].append("aorta"), "no part or shape is called", "what the thing is known by has to be drawn")

    def hide(d):
        d["parts"][1]["shapes"].append({"type": "sphere", "name": "cover", "at": [0, 5, 0], "radius": 1.3, "material": "membrane", "loose": "it only hides the stone for this test"})
        d["parts"].append({"id": "core", "name": "Core", "shapes": [{"type": "sphere", "name": "stone", "at": [0, 5, 0], "radius": 0.6, "material": "bone", "loose": "it only lies there for this test"}]})
        d["likeness"]["knownBy"].append("core")
    refused("organ", hide, "'core' cannot be seen", "and has to be seen on the opening page")
    P = [(0, 0, 0), (1, 3, 0), (4, 4, 1), (6, 3, 2)]
    ok = all(math.dist(soft.spline(P, i), p) < 1e-9 for i, p in enumerate(P)) and all(1 <= soft.limb_at([1, 3, 3, 1.5], i / 50 * 3) <= 3 + 1e-9 for i in range(51))
    say(ok, "a limb goes through its points and is nowhere thicker than its thickest one")
    q = soft.curve([[0, 0, 1], [2, 1, 1], [2, 4], [0, 4]])
    say([2, 4] in q and [0, 4] in q and len(q) > 8 and min(p[0] for p in q) >= 0, "a curved outline keeps its corners and stays on its side of the axis", q)
    wall = {"type": "plate", "plane": "cross", "outline": [[-4, -3], [4, -3], [4, 3], [-4, 3]], "thickness": 8}
    grip = {"type": "plate", "outline": [[8.3, 3.95], [6.9, 11.6], [4.2, 12.7], [4.0, 3.95]], "thickness": 2.4}
    say(detail.is_wall({}, wall, 4) and detail.is_wall({}, dict(grip, holes=[[[5, 5], [6, 5], [6, 6]]]), 4) and not detail.is_wall({}, grip, 4), "a wall of a box gets no rubber grip, a handle does")
    R, out = validate.validate(json.loads((HERE / "fixtures" / "volcano.json").read_text(encoding="utf-8")))
    say(not R.errors, "a close-up looks into the hollow of a thick mountain", R.errors[:1])
    say(any(p.startswith("likeness") for p, _ in quotes.sources(start.load("organ"))), "the quotes of the proportions are looked up too")

    def told(t):
        with contextlib.redirect_stdout(io.StringIO()) as o:
            start.main(["", t])
        return o.getvalue()
    want = {"human heart": "begin from `organ`", "knee joint": "begin from `joint`", "the eye": "begin from `organ`", "How the stomach works": "begin from `solid-organ`", "thermos": "begin from `still`", "volcano": "begin from `still`", "steam iron": "begin from `free`",
            "door lock": "begin from `free`", "loudspeaker": "begin from `free`", "camera": "begin from `free`", "dog": "NOT DRAWN", "human body": "NOT DRAWN", "derivative": "NOT A THING", "inflation": "NOT A THING", "pressure": "a bicycle pump", "capitalism": "NOT A THING", "pressure cooker": "begin from `free`", "ear thermometer": "begin from `free`"}
    bad = {t: told(t)[:80] for t, w in want.items() if w not in told(t)}
    say(not bad, "an organ and a still thing lead to their kinds, an idea gets an honest answer, an animal is refused", bad)
    return failed


def tissue_tests():
    """the fine structure of tissue: coats, vessels, folds, threads, flat limbs in bundles, and what the build adds by itself"""
    import copy
    import detail
    import soft
    import start
    import tissue
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  tissue: " + text + ("" if ok else ": %s" % (why,)))
    R, out = validate.validate(start.load("organ"))
    S = {sh["name"]: (p["id"], sh) for p in out["parts"] for sh in p["shapes"]}
    say(not R.errors and S["wall-muscle"][0] == "wall" and S["lining-skin"][0] == "lining" and S["lining-skin"][1]["type"] == "revolve", "a wall of coats becomes one turned shape for each coat, in the part that asks for it", R.errors[:1])
    a, b = S["wall-muscle"][1]["swells"]["from"], S["wall-muscle"][1]["swells"]["to"]
    say(len(a) == len(b) and min(q[1] for q in a) == 0 and abs(max(q[0] for q in a) - 5.2) < 0.05, "both outlines of a swelling coat have the same points, and the first is the outline that was written", (len(a), len(b)))
    say(not any(k.startswith("_") for p in out["parts"] for sh in p["shapes"] for k in sh), "no mark of the build is left in the page")
    v = S["wall-arteries"][1]
    wall = tissue.Turned({"profile": a}, "outer")
    pts = [(tissue.loc(r, s, f), w) for L in v["lines"] for r, s, f, w in L]
    far = max(math.dist(p, wall.at(p)[0]) - w for p, w in pts)
    say(len(v["lines"]) > 25 and far < 0.12, "a tree of vessels has its twigs and stays on its wall", (len(v["lines"]), far))
    say(all(len(p) == len(q) for p, q in zip(v["lines"], v["swells"]["lines"])) and v["clip"] == "wall", "it swells and is cut with that wall")
    again = {sh["name"]: sh for p in validate.validate(start.load("organ"))[1]["parts"] for sh in p["shapes"]}
    say(again["wall-arteries"] == v, "the same file grows the same tree")
    wide = max(w for _, w in pts)
    say(abs(wide - 0.2) < 1e-6 and min(w for _, w in pts) < 0.2 * wide, "its trunk is as wide as written, its twigs are thin", wide)
    shown = [{q["use"] for q in st["lens"]["show"]} for st in out["steps"]]
    say(all("wall-muscle" in w for w in shown if "wall-arteries" in w), "no close-up shows vessels without their wall")

    def errors(change):
        d = start.load("organ")
        change({sh.get("name", sh["type"]): sh for p in d["parts"] for sh in p["shapes"]}, d)
        return validate.validate(d)[0].errors
    strap = {"type": "tube", "name": "strap", "path": [[4.2, 11, 90], [4.9, 7, 90], [3.7, 3, 90]], "radius": [[1, 0.1], [1.2, 0.4], [1, 0.4]], "hugs": True, "material": "muscle"}
    for change, words, text in [
            (lambda s, d: s["wall-arteries"].update(on="nowhere"), "no limb is called", "vessels need a wall"),
            (lambda s, d: s["wall-arteries"].update(width=4), "a vessel 4 wide", "and are narrower than the body"),
            (lambda s, d: s["lining-folds"].update(count=90), "do not fit round a ring", "folds have to fit round their ring"),
            (lambda s, d: s["lining-folds"].update(outline=[[1, 1], [2, 2], [1, 3]]), "either an outline", "folds run along a wall or have an outline"),
            (lambda s, d: s["coats"]["coats"][1].update(part="nobody"), "unknown part", "a coat goes to a part that is there"),
            (lambda s, d: s["coats"]["swells"].update(thicker=9), "swells to a second outline", "a squeezing wall grows at most three times as thick"),
            (lambda s, d: d["parts"][0]["shapes"].append(dict(strap, bore=0.1)), "leaves no wall", "the hollow of a flat limb is less deep than the limb"),
            (lambda s, d: d["parts"][0]["shapes"].append(dict(strap, radius=0.4)), "is for a limb", "what belongs to limbs is refused on a plain tube"),
            (lambda s, d: d["parts"][0]["shapes"].append(dict(strap, sheath={"thickness": 0.1, "material": "tendon"})), "a sheath lies round a round limb", "a sheath goes round a round limb"),
            (lambda s, d: d["parts"][0]["shapes"].append({"type": "threads", "count": 900, "from": [[1, 5]], "to": [[2, 5]], "width": 0.02, "material": "tendon"}), "3 to 700", "threads are many, not endless"),
            (lambda s, d: s["wall-arteries"].update(lines=[]), "lines", "nobody writes the twigs by hand")]:
        e = errors(change)
        say(any(words in x for x in e), text, e[:2])
    d = start.load("organ")
    d["parts"][0]["shapes"].append(copy.deepcopy(strap))
    R, o = validate.validate(d)
    m = next(sh for p in o["parts"] for sh in p["shapes"] if sh["name"] == "strap") if o else {}
    say(m.get("bundles", 0) >= 8 and m.get("tendon", [0])[0] > 0 and m.get("ends") == ["round", "cut"], "a muscle gets its bundles, a tendon at its thin end and a cut face at its thick one", R.errors[:1] or m)
    d["parts"][0]["shapes"].append({"type": "vessels", "name": "limb-vessels", "on": "strap", "from": [4.6, 10, 90], "to": [[4.4, 4, 90]], "width": 0.1, "material": "artery"})
    R, o = validate.validate(d)
    say(o and len(next(sh for p in o["parts"] for sh in p["shapes"] if sh["name"] == "limb-vessels")["lines"]) > 5, "vessels run over a limb too", R.errors[:1])
    own = {"parts": [{"id": "a", "shapes": [{"type": "tube", "material": "muscle", "radii": [0.2, 1], "bundles": 5, "ends": ["cut", "cut"]}, {"type": "tube", "material": "nerve", "radii": [1, 1]}]},
                     {"id": "b", "detail": "off", "shapes": [{"type": "tube", "material": "nerve", "radii": [1, 1]}]}]}
    detail.apply(own, 10)
    x, y, z = own["parts"][0]["shapes"][0], own["parts"][0]["shapes"][1], own["parts"][1]["shapes"][0]
    say(x["bundles"] == 5 and x["ends"] == ["cut", "cut"] and y["bundles"] >= 7 and "bundles" not in z, "never over what is written, and not where detail is off", own)
    d = start.load("organ")
    for p in d["parts"]:
        p["shapes"] = [sh for sh in p["shapes"] if sh["type"] not in ("vessels", "folds")]
    d["parts"][1]["shapes"] = []
    R = validate.validate(d)[0]
    say(any("little fine structure" in w for w in R.warnings), "a plain body is told so", R.errors[:1] or R.warnings)
    say(not any("little fine structure" in w for w in validate.validate(start.load("still"))[0].warnings), "a machine or a thing is not")
    F = outline_frame({})
    C = soft.along(F, {"path": [[5, 0, 0], [5, 4, 0], [5, 8, 0]], "radii": [2, 2, 2], "deeps": [0.5, 0.5, 0.5]}, 0.5)
    near = soft.distance(C)[0]
    say(near((1.8, 4, 5)) == 0 and near((0, 4, 5.4)) == 0 and near((0, 4, 6)) > 0.4 and near((2.5, 4, 5)) > 0.4, "a flat limb is wide across and thin outward", [near(p) for p in ((1.8, 4, 5), (0, 4, 5.4), (0, 4, 6), (2.5, 4, 5))])
    return failed


def body_tests():
    """organs that are no turned shape: rooms in one muscle, valves, limbs that swell, and a beat in phases"""
    import body
    import lens
    import soft
    import start
    import tissue
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  bodies: " + text + ("" if ok else ": %s" % (why,)))
    heart = json.loads((ROOT / "examples" / "heart.json").read_text(encoding="utf-8"))

    def made(d):
        R = validate.Report()
        body.expand(R, d, validate.check_keys)
        return R
    d = copy.deepcopy(heart)
    R = made(d)
    S = {sh["name"]: (p["id"], sh) for p in d["parts"] for sh in p["shapes"]}
    rooms = ["right-atrium", "right-ventricle", "left-atrium", "left-ventricle"]
    say(not R.errors and all(S[k][1]["type"] == "hollow" for k in rooms) and S["left-ventricle"][0] == "pump-l", "each hollow becomes a shape of the part it names", R.errors[:1])
    F = body.solid(d, body.KNOWN["heart-wall"])
    H = {h[0]: h for h in F.hollows}
    at = lambda k, q: F.hollow(H[k], q)
    right, left = body.points(d, S["right-ventricle"][1], 0), body.points(d, S["left-ventricle"][1], 0)
    say(len(right) > 60 and max(abs(at("right-ventricle", q)) for q in right) < 0.2 and max(abs(at("left-ventricle", q)) for q in left) < 0.2, "the points it is measured by lie on its wall", len(right))
    near = min(((math.dist(p, q), p, q) for p in right for q in left), key=lambda x: x[0])
    mid = tuple((a + b) / 2 for a, b in zip(near[1], near[2]))
    say(near[0] > 0.8 and F.at(mid) < 0, "two rooms side by side share one wall, solid all through", near[0])
    say(min(F.byname["left-wall"].at(q) for q in right) > -0.35, "a hollow beside a limb keeps clear of it")
    a, b = body.walls(d, body.KNOWN["heart-wall"], "left-ventricle"), body.walls(d, body.KNOWN["heart-wall"], "right-ventricle")
    say(a > 2.9 * b > 0, "the wall round a hollow is measured: the left one three times the right one", (a, b))
    v = S["two-leaf"][1]
    say(len(v["cords"]["points"]) == 2 and v["cords"]["points"][0] == next(l for h in body.KNOWN["heart-wall"]["hollows"] for l in h.get("pillars") or [] if l["name"] == "side-pillar")["path"][-1], "cords run to the tips of the pillars they name")
    ridges = next(h for h in body.KNOWN["heart-wall"]["hollows"] if h["name"] == "left-ventricle")["ridges"][0]
    said = next(sh for p in heart["parts"] for sh in p["shapes"] if sh.get("on") == "left-ventricle")
    say(ridges["count"] == said["count"] and ridges["height"] == said["height"] and not any(sh["type"] == "folds" for _, sh in S.values()), "folds along a hollow are its own ridges", ridges)

    # the beat: nothing goes through a shut valve, and no blood goes back
    tab = {k: q["points"] for k, q in heart["motion"]["quantities"].items() if q.get("of") == "beat"}
    val = lambda k, x: validate.interp(tab[k], x)
    T = [i / 200 for i in range(201)]
    say(all(min(val("let-in", x), val("let-out", x)) == 0 for x in T) and all(val("fill", x) < 0.02 or val("let-in", x) > 0.3 for x in T) and all(val("out", x) < 0.02 or val("let-out", x) > 0.3 for x in T), "in the heart the two pairs of valves are never open together, and blood flows only through open ones")
    sweeps = [st["sweep"] for st in heart["steps"] if "sweep" in st]
    say(len(sweeps) == 5 and all(a["from"] < a["to"] <= b["from"] + 0.02 for a, b in zip(sweeps, sweeps[1:])), "its steps go through one beat in order", sweeps)
    q = {"motion": {"drive": {"start": 0.5}, "quantities": {"beat": {"type": "clock", "seconds": 2, "start": 0.25}, "x": {"type": "table", "of": "beat", "points": [[0, 0], [1, 4]]}}}}
    say(lens.step_state(q, None)["x"] == 1 and lens.step_state(q, {"sweep": {"of": "beat", "from": 0.4, "to": 0.6}})["x"] == 2, "a clock stands at its start, and in a step that sweeps it at the middle")

    # refusals
    def errors(change):
        d = copy.deepcopy(heart)
        s = {sh["name"]: sh for p in d["parts"] for sh in p["shapes"]}
        change(s, s["heart-wall"], d)
        return made(d).errors
    for change, words, text in [
            (lambda s, b, d: b["hollows"][1].update(beside="nobody"), "no limb of this body is called", "a hollow wraps round a limb that is there"),
            (lambda s, b, d: b["hollows"][0].update(part="nobody"), "unknown part", "and goes to a part that is there"),
            (lambda s, b, d: b["hollows"].append({"name": "far", "limbs": [{"path": [[30, 40, 0], [30, 44, 0]], "radius": 1}]}), "lies outside its body", "a hollow lies in its body"),
            (lambda s, b, d: b["limbs"][0].update(radius=[1, 2]), "one radius above 0", "a limb has a radius for each point"),
            (lambda s, b, d: b["limbs"][0]["swells"].update(radius=[1, 2]), "the second radius list", "and as many when it swells"),
            (lambda s, b, d: [l.update(swells={"by": "q%d" % i, "radius": l["radius"]}) for i, l in enumerate(b["limbs"][:4])], "quantities", "one body follows at most three quantities"),
            (lambda s, b, d: s["groove-fat"].update(over="nobody"), "no other body is called that", "what lies over a body names it"),
            (lambda s, b, d: s["two-leaf"].update(kind="flaps"), "a valve has", "a valve has leaves or pockets"),
            (lambda s, b, d: s["two-leaf"].update(leaves=[{"arc": 90, "length": 2}, {"arc": 90, "length": 2}]), "go once round", "leaves of unlike breadth share the whole ring"),
            (lambda s, b, d: s["two-leaf"].update(leaves=2), "one `length`", "leaves that are alike have one length"),
            (lambda s, b, d: s["two-leaf"].update(ring=0.3), "the ring of a valve is", "a ring has a width and a material"),
            (lambda s, b, d: s["two-leaf"].update(moves={"by": "squeeze"}), "a valve moves with its wall", "a valve that moves says where to"),
            (lambda s, b, d: s["left-ridges"].update(way="across"), "folds in a hollow run", "folds in a hollow run along it or round it"),
            (lambda s, b, d: s["two-leaf"]["cords"].update(to=["nobody"]), "cords run to one to four pillars", "cords are tied to something"),
            (lambda s, b, d: s["left-ridges"].update(count=200), "count of 3 to 60", "a hollow has so many ridges and no more"),
            (lambda s, b, d: b.update(lining=0.2), "lining is {", "a lining has a thickness and a material")]:
        e = errors(change)
        say(any(words in x for x in e), text, e[:2])
    import outline
    said = []
    for q in (heart, start.load("organ"), start.load("jar")):
        outline.set_orientation(q)
        said.append((outline.ORIENT["narrow"], validate.slots_of(q)["left-1"]["w"]))
    say([w for w, _ in said] == [True, False, False] and said[0][1] < said[1][1], "a standing body has its labels in narrower columns, so that it can be drawn larger; other pages keep theirs", said)
    moved = S["two-leaf"][1]["moves"]["to"]
    ends = [l["swells"]["path"][k] for h in S["heart-wall"][1]["hollows"] for l in h["limbs"] if l.get("swells") for k in (0, -1)]
    say(moved in ends, "the ring of a leaf valve goes to where the limbs of its rooms go", moved)
    organ = start.load("organ")
    organ["motion"]["quantities"]["round"]["seconds"] = [2, 1]
    say(any("a clock goes round" in e for e in validate.validate(organ)[0].errors), "a clock with two speeds says by what")

    # limbs that swell
    tube = {"type": "tube", "name": "bag", "path": [[4, 2, 90], [5, 6, 90], [4, 10, 90]], "radius": [1, 3, 1.2], "bore": [0.7, 2.6, 0.9], "swells": {"by": "beat", "radius": [1, 2, 1.2], "bore": [0.7, 1.2, 0.9]}, "material": "tissue"}
    d = {"parts": [{"id": "bag", "shapes": [copy.deepcopy(tube), {"type": "folds", "on": "bag", "count": 9, "height": 0.3, "thickness": 0.3, "material": "membrane"}]}]}
    R = made(d)
    B = body.KNOWN.get("bag") or {}
    say(not R.errors and B.get("by") == ["beat"] and B["hollows"][0]["limbs"][0]["swells"]["radius"][1] == 1.2 and B["hollows"][0]["ridges"][0]["count"] == 9, "a hollow limb that swells is a body, and its folds go along", R.errors[:1])
    strap = {"type": "tube", "name": "strap", "path": [[4, 2, 90], [4, 6, 90], [4, 10, 90]], "radius": [[0.6, 0.3], [1, 0.6], [0.6, 0.3]], "swells": {"by": "beat", "radius": [[0.6, 0.3], [1.5, 1.2], [0.6, 0.3]]}, "material": "muscle"}
    d = {"parts": [{"id": "arm", "shapes": [strap, {"type": "vessels", "name": "twigs", "on": "strap", "from": [4.6, 2.5, 90], "to": [[4.6, 9, 90]], "width": 0.1, "material": "artery"}]}]}
    R = made(d)
    tissue.expand(R, d, outline_frame(d), validate.check_keys)
    v = d["parts"][0]["shapes"][1]
    out = lambda L: max(r for line in L for r, *_ in line)
    say(not R.errors and v["swells"]["by"] == "beat" and out(v["swells"]["lines"]) > out(v["lines"]) + 0.3, "vessels on a muscle that swells go out with it", R.errors[:1])
    R = validate.Report()
    soft.check_limb(R, "x", dict(copy.deepcopy(strap), swells={"by": "beat", "radius": [1]}))
    say(R.errors and "second radius list" in R.errors[0], "with a second radius for each point", R.errors)
    return failed


def position_tests():
    """a position that the reader sets by hand: its stops, the way of its knob, the gauges beside it, and a close-up that goes along"""
    import look
    import position as PO
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  position: " + text + ("" if ok else ": %s" % (why,)))
    R, out = validate.validate(start.load("joint"))
    pos, Q = out["motion"]["position"], out["motion"]["quantities"]
    say([n for n, _ in pos["stops"]] == ["Straight", "Half", "Bent"] and Q["play"]["start"] == 0.08 and "still" in out["motion"], "a joint opens at the stop it names, and needs no drive", pos)
    g = out["motion"]["gauges"][0]
    read = lambda k: PO.line(Q[g["of"]]["points"], PO.line(pos["way"], k)) * g["most"]
    say(g["unit"] == "\u00b0" and abs(read(0)) < 0.1 and abs(read(0.5) - 45) < 0.5 and abs(read(1) - 90) < 0.1, "names alone lie evenly along the swing, whatever way it goes in time, and the gauge reads it in degrees", [read(k) for k in (0, 0.5, 1)])
    say(max(abs(read(k / 20) - 90 * k / 20) for k in range(21)) < 9, "the thing goes evenly with the knob", [round(read(k / 10)) for k in range(11)])
    knob = lambda t: PO.line([q[:2] for q in pos["shows"]], t)
    say(knob(0.55) == 1 and knob(0.99) == 0 and all(q[2] for q in pos["shows"]) and abs(read(knob(0.75)) - PO.line(Q[g["of"]]["points"], 0.75) * 90) < 1.5, "on the way back the knob stands where the joint does", (knob(0.55), knob(0.99)))
    say("the control and gauges" in validate.page_blocks(out), "the page keeps room for the slider")
    say(look.moment_of(pos, "bent") == 0.45 and look.moment_of(pos, "0") == 0.08 and isinstance(look.moment_of(pos, "Folded"), str) and isinstance(look.moment_of(None, "0.5"), str), "look.py finds the moment of a stop")

    def motion(change, kind="free"):
        d = start.load(kind)
        change(d)
        R, out = validate.validate(d)
        return R.errors, out and out["motion"]
    two = [{"when": [[0.1, 0], [0.3, 1]], "slide": [0.2, 0, 0]}, {"when": [[0.4, 0], [0.6, 1]], "swing": 10, "hinge": {"at": [4.6, 0.4, 0], "toward": "front"}}]
    d = start.load("free")
    d["parts"][1]["move"] = two
    d["motion"]["position"] = {"name": "Lever", "stops": [["Out", 0.1], ["In", 0.35], ["Up", 0.6]], "opens": 0.5}
    R = validate.Report()
    import free as FR
    FR.expand(R, d, validate.check_keys)
    pos = d["motion"].get("position", {})
    say(not R.errors and [k for _, k in pos["stops"]] == [0, 0.5, 1] and abs(d["motion"]["quantities"]["play"]["start"] - 0.35) < 1e-3 and pos["way"] == sorted(pos["way"]), "two motions in a row take their stops by moments, and the page may open between or at any of them", (R.errors[:1], pos))
    at = lambda **more: (lambda d: d["motion"]["position"].update(more))
    for change, want, text in ((at(stops=["Up"]), "two to four names", "one stop"), (at(stops=[["Up", 0.4], ["Down", 0.2]]), "does not come after", "stops that go backwards"),
                               (at(stops=[["Up", 0.45], ["Down", 0.6]]), "nothing moves between", "two stops at one place"), (at(opens="Middle"), "opens is the name", "an unknown stop to open at"),
                               (at(of="board"), "has no `when` of its own", "a part that does not move"), (at(stops=["Up", "Pressed right down as far as it goes"]), "px wide", "a name too wide for its place"),
                               (lambda d: d["motion"].pop("play"), "there is none", "no clock"),
                               (lambda d: d["motion"].update(drive={"name": "Speed", "idle": 0.2, "start": 0.6}), "one control", "a drive as well"),
                               (lambda d: d["motion"].update(gauges=[{"name": "Tilt", "words": ["a", "b"]}]), "one word for each of its stops", "too few words"),
                               (lambda d: d["motion"].update(gauges=[{"name": "Tilt", "of": "board"}]), "or a part with a `when`", "a gauge of a part that stands still")):
        e = motion(change)[0]
        say(any(want in x for x in e), text + " is refused, and told why", e[:2])
    turned = json.loads((ROOT / "examples" / "kettle.json").read_text(encoding="utf-8"))
    turned["motion"]["position"] = {"name": "Lid", "stops": ["Shut", "Open"]}
    say(any("motion/position" in x and "x, y and z" in x for x in validate.validate(turned)[0].errors), "a file described round an axis keeps its drive")
    # a close-up that goes along: only as far as it takes, and not at all where the subject stays in sight
    import lens as LN
    tracks = [s["lens"].get("track") for s in out["steps"]]
    far = [t for t in tracks if t]
    say(far and all(t[0][0] == 0 and t[-1][0] == 1 and len(t) == 33 for t in far), "a close-up of a bone that swings away goes along with it", [bool(t) for t in tracks])
    jet = validate.validate(json.loads((ROOT / "examples" / "jet-engine.json").read_text(encoding="utf-8")))[1]
    say(not any("track" in s["lens"] or "_who" in s["lens"] for s in jet["steps"]) and "position" not in jet["motion"], "a machine without a clock has none of this")
    js = {f: (ROOT / "assets" / "runtime" / f).read_text(encoding="utf-8") for f in ("player-1.js", "player-2.js", "player-3.js")}
    say("if (playing) stopPlay();" in js["player-1.js"][js["player-1.js"].index("function setPosition"):][:200] and "if (POS) letGo();" in js["player-2.js"], "page: a hand on the slider ends the playing, and Pause leaves the thing where it stands")
    return failed


def level_tests():
    """the gauges as levels: which of them the reader can set, where the control goes for a wanted value, and room for the number"""
    import shutil
    import start
    import subprocess
    import tempfile
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  levels: " + text + ("" if ok else ": %s" % (why,)))

    def room(position=False, **g):
        R, mo = validate.Report(), {"gauges": [dict({"name": "Key", "of": "key"}, **g)]}
        validate.gauge_room(R, dict(mo, position={}) if position else mo)
        return mo["gauges"][0].get("line", validate.GAUGE["line"]), R.errors
    for g in ({}, {"most": 125, "unit": "\u00b0"}, {"most": 125, "unit": " mm"}, {"most": 12, "unit": " cm"}):
        for position in (False, True):
            line, errors = room(position, **g)
            said = "%d%s" % (g.get("most", 100), g.get("unit", "%"))
            say(not errors and line >= validate.GAUGE["least"] and line + validate.GAUGE["gap"] + validate.text_width(said, 15) <= (112 if position else 118), "'%s' has room beside its line%s" % (said, " and a slider" if position else ""), (line, errors))
    say(any("the widest reading" in e and "A shorter unit" in e for e in room(True, most=180, unit=" minutes")[1]), "a unit too long for its place is refused, and told why")
    R, joint = validate.validate(start.load("joint"))
    say(joint is not None and "line" not in joint["motion"]["gauges"][1], "a gauge of words needs no room beside its line", R.errors[:1])
    js = (ROOT / "assets" / "runtime" / "player-2.js").read_text(encoding="utf-8")
    say("setPosition(S.to(k))" in js and "setControl(S.to(k))" in js and js.count("controlKey(") == 4, "page: a gauge is set through the hand control, by the same ways and keys as the slider")
    if not shutil.which("node"):
        print("PASS  levels: the page's own rule was not run (no node here)")
        return failed

    def rule(motion):
        with tempfile.TemporaryDirectory() as t:
            f = pathlib.Path(t) / "page.json"
            f.write_text(json.dumps({"motion": motion}), encoding="utf-8")
            got = subprocess.run(["node", str(HERE / "levels.mjs"), str(f)], capture_output=True, text=True, encoding="utf-8")
        return json.loads(got.stdout) if got.returncode == 0 else [got.stderr[-400:]] * 2
    want = {"jet-engine": (1, 1), "ducted-fan": (1, 1), "hair-dryer": (1, 1), "water-pump": (1, 1), "electric-drill": (1,), "vacuum-cleaner": (1,), "eye": (1,),
            "blender": (1, 0), "heart": (1, 0), "petrol-engine": (1, 0), "submarine": (1, 0), "kettle": (0, 0)}
    for name, handles in want.items():
        mo = built(name)["motion"]
        got = rule(mo)
        say(tuple(int(isinstance(g, dict)) for g in got) == handles, "%s: %s" % (name, ", ".join("'%s' %s" % (g["name"], "can be set" if h else "only shows") for g, h in zip(mo["gauges"], handles))), got)
        rests = lambda c: c == 0 or mo["drive"]["idle"] - 1e-6 <= c <= 1
        for g, q in zip(mo["gauges"], got):
            if isinstance(q, dict):      # where the value can be had it is had; else the control stands at the nearest place it can rest at
                L = q["places"]
                here = [p for p in L if abs(p[2] - p[0]) < 0.002]
                at_work = [p[2] for p in L if p[1] > 0]
                say(all(rests(p[1]) for p in L) and len(here) >= sum(min(at_work) <= p[0] <= max(at_work) for p in L), "%s: the control goes where '%s' reads what was asked" % (name, g["name"]), [p for p in L if p not in here])
    bend, words = rule(joint["motion"])
    say(words == {"words": True} and isinstance(bend, dict) and all(abs(p[2] - p[0]) < 0.002 for p in bend["places"]) and abs(bend["places"][10][1] - 0.5) < 0.05, "a joint's swing and its muscle's words are both set by hand, and half the swing is half the slider", bend)
    drive, line = {"name": "Speed", "idle": 0.2, "start": 0.6}, {"type": "table", "of": "drive", "points": [[0, 0], [1, 1]]}
    one = lambda q, more={}, **d: rule(dict({"drive": dict(drive, **d), "quantities": q, "gauges": [{"name": "A", "of": "a"}]}, **more))[0]
    falls = one({"a": {"type": "table", "of": "drive", "points": [[0, 1], [1, 0.2]]}})
    say(isinstance(falls, dict) and abs(falls["places"][12][1] - 0.5) < 1e-3 and falls["places"][0][1] > 0.999, "a value that falls as the control rises is set the other way round, and stops where it ends", falls)
    chain = {"b": line, "c": {"type": "lag", "target": "b", "up": 1, "down": 1}, "d": {"type": "pow", "of": "c", "exp": 2}, "a": {"type": "sum", "terms": [["d", 0.5], ["c", 0.5]]}}
    say(isinstance(one(chain), dict), "through a lag, a power and a sum the control still says the value")
    for q, more, d, text in ((dict(chain, a={"type": "latch", "of": "c"}), {}, {}, "a value that only rises"), ({"b": line, "t": {"type": "clock", "seconds": 2}, "a": {"type": "mul", "of": ["b", "t"]}}, {}, {}, "one with a clock in it"),
                             ({"b": line, "t": {"type": "cycle", "points": [[0, 0], [360, 1]]}, "a": {"type": "mul", "of": ["b", "t"]}}, {}, {}, "one with a crank in it"), ({"a": {"type": "state"}}, {}, {}, "a stored one"),
                             ({"a": {"type": "table", "of": "drive", "points": [[0, 0], [0.5, 1], [1, 0]]}}, {}, {}, "one that rises and falls again"), ({"a": {"type": "table", "of": "drive", "points": [[0, 0], [0.6, 0], [1, 1]]}}, {}, {}, "one that stands still over half the way"),
                             ({"a": line}, {}, {"kind": "switch"}, "one behind a switch"), ({"a": line}, {"events": [{"when": "a", "above": 0.9, "set": {"drive": 0}}]}, {}, "one whose control goes back by itself"), ({"a": line}, {"still": True}, {}, "one on a page without a control")):
        say(one(q, more, **d) is None, text + " gets no handle")
    return failed


def cut_tests():
    """the cut faces of machine parts, each tinted by its own material, and the lines round a cut face and round what a step is about"""
    import shutil
    import subprocess
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  cuts: " + text + ("" if ok else ": %s" % (why,)))
    js = {f: (ROOT / "assets" / "runtime" / f).read_text(encoding="utf-8") for f in ("player-1.js", "player-2.js", "player-3.js")}
    say(all(re.search(r"\b%s:[\d.]+" % k, js["player-1.js"]) for k in ("share", "step", "cutEdge", "lit", "rest")), "page: how much a cut face is tinted and how heavy the lines are is set in one place")
    say(js["player-1.js"].count("userData.cutFace = true") == 3 and "CUT_FACE" in js["player-3.js"] and "nC.b > 0.496" in js["player-3.js"], "page: the pen knows every cut face, and gives it a line against the paper")
    say("normals(cam, true); comp.uniforms.stepOn.value = 0" in js["player-3.js"], "page: a close-up draws its things alike, whatever the step is about")
    if not shutil.which("node"):
        print("PASS  cuts: the colours were not worked out (no node here)")
        return failed
    got = subprocess.run(["node", str(HERE / "cuts.mjs")], capture_output=True, text=True, encoding="utf-8")
    if got.returncode:
        say(False, "the colours of the cut faces", got.stderr[-400:])
        return failed
    d = json.loads(got.stdout)
    rgb = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    far = lambda a, b: math.dist(rgb(a), rgb(b))
    T = d["tones"]
    say(all(far(T[a], T[b]) > 18 for a, b in (("brass", "steel"), ("copper", "casing"), ("rubber", "steel"), ("plastic-green", "casing"), ("paint-blue", "paint-red"), ("wood", "casing"), ("glass", "brass"))), "two machine materials side by side are cut in two colours", T)
    solid = {k: c for k, c in T.items() if k not in ("glass", "plastic-clear")}
    say(all(rgb(c)[0] > rgb(c)[2] and far(c, d["pale"]) < 105 for c in solid.values()), "and all of them stay in the family of the pale cut colour", {k: c for k, c in solid.items() if far(c, d["pale"]) >= 105})
    say({"bone", "muscle", "cartilage", "rock", "water"} <= set(d["own"]), "tissue, rock and water keep the colours of their own", d["own"])
    return failed


def forms_tests():
    """the forms that a rule draws (crown, worm, clock spring, pins and what they pluck, pieces strewn about), several pieces under one
    name, limbs drawn taut round a joint, rods through a layer, where the reader stands, and what is said about each"""
    import body as BD
    import forms as FM
    import free as FR
    import inner as IN
    import joint as JT
    import lens as LN
    import look as LOOK
    import moves as MV
    import outline as OL
    import scenes
    import solids as SO
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  forms: " + text + ("" if ok else ": %s" % (why,)))

    def page(parts, seconds=4, **more):
        d = dict({"format": "illustrate/1", "space": "xyz", "orientation": "upright", "motion": {"play": {"seconds": seconds}}, "parts": [
            dict({k: v for k, v in p.items() if k != "s"}, name=p["id"], shapes=[dict({"type": "solid", "material": "casing"}, **s) for s in p.get("s", [{"form": "ball", "at": [0, 0, 0], "radius": 1}])]) for p in parts]}, **more)
        d, R = copy.deepcopy(d), validate.Report()
        FR.expand(R, d, validate.check_keys)
        return R, {p["id"]: p for p in d["parts"]}, d
    once = lambda deg, at=(0, 0, 0), w="front": {"when": [[0, 0], [1, 1]], "swing": deg, "hinge": {"at": list(at), "toward": w}}
    motion = lambda p: (p["move"].get("each") or [p["move"]])[0]

    def inside(P, a, b, t, k=0):
        """how many surface points of one part lie in a piece of another at this moment"""
        A, B = [MV.free_pose(P[q]["move"], t) for q in (a, b)]
        sa, sb = P[a]["shapes"][0], P[b]["shapes"][0]
        far, M = [FR.distance(g) for g in sb["pieces"][k:]], sb["places"][0]
        return sum(any(f(q) <= 0 for f in far) for q in (FR.local(M, MV.back(B, MV.at(A, p))) for p in FR.cloud(sa, 0.06)))
    # a crown wheel and a pinion: which way, how fast, teeth in gaps
    crown = {"form": "crown", "name": "c", "at": [0, 0, 0], "teeth": 40, "radius": 4, "depth": 0.4, "both": True}
    for s, w, turn in ((1, "up", -144), (1, "down", 144), (-1, "up", 144)):
        R, P, _ = page([{"id": "a", "move": once(36), "s": [crown]}, {"id": "b", "move": {"meshes": "a"}, "s": [{"form": "gear", "name": "g", "at": [0, -4, s * 1.3155], "toward": w, "teeth": 10, "radius": 1, "depth": 0.6}]}])
        if R.errors:
            say(False, "a pinion on a crown wheel", R.errors[:1])
            continue
        right = sum(inside(P, "b", "a", 0.031 * k, 1) for k in range(1, 5))
        motion(P["b"])["turn"] *= -1
        wrong = sum(inside(P, "b", "a", 0.031 * k, 1) for k in range(1, 5))
        motion(P["b"])["turn"] *= -1
        say(abs(motion(P["b"])["turn"] - turn) < 1e-6 and right < 0.6 * wrong, "a pinion on side %d of a crown wheel, its shaft %s, turns so that the teeth run in the gaps" % (s, w), (motion(P["b"])["turn"], right, wrong))
    R, _, _ = page([{"id": "a", "move": once(36), "s": [crown]}, {"id": "b", "move": {"meshes": "a"}, "s": [{"form": "gear", "name": "g", "at": [0, -4, 2.4], "toward": "up", "teeth": 10, "radius": 1, "depth": 0.6}]}])
    say(len(R.errors) == 1 and "do not meet" in R.errors[0] and "[0.0, -4.0, 1.31" in R.errors[0], "a pinion that stands off is told its place", R.errors[:1])
    R, _, _ = page([{"id": "a", "move": once(36), "s": [{"form": "gear", "name": "h", "at": [0, 0, 0], "teeth": 40, "radius": 4, "depth": 0.4}]}, {"id": "b", "move": {"meshes": "a"}, "s": [{"form": "gear", "name": "g", "at": [0, -4, 1.3], "toward": "up", "teeth": 10, "radius": 1, "depth": 0.6}]}])
    say(len(R.errors) == 1 and "`crown`" in R.errors[0], "two plain wheels on crossed shafts are led to a crown or a worm", R.errors[:1])
    # a worm, driving and driven
    worm, wheel = {"form": "worm", "name": "w", "from": [2, -1, 0], "to": [2, 1, 0], "radius": 0.5, "turns": 4.33, "tooth": 0.3}, {"form": "gear", "name": "g", "at": [0, 0.1, 0], "teeth": 24, "radius": 1.5, "depth": 0.4}
    R, P, _ = page([{"id": "a", "move": once(720, (2, 0, 0), "up"), "s": [worm]}, {"id": "b", "move": {"meshes": "a"}, "s": [wheel]}])
    R2, P2, _ = page([{"id": "b", "move": once(-30, (0, 0.1, 0)), "s": [wheel]}, {"id": "a", "move": {"meshes": "b"}, "s": [worm]}])
    say(not R.errors + R2.errors and abs(motion(P["b"])["turn"] + 30) < 1e-6 and abs(motion(P2["a"])["turn"] - 720) < 1e-6, "a worm lets its wheel on a tooth a turn, and is whirled by it the same way", (R.errors + R2.errors)[:1])
    R, _, _ = page([{"id": "a", "move": once(720, (2, 0, 0), "up"), "s": [dict(worm, turns=2)]}, {"id": "b", "move": {"meshes": "a"}, "s": [wheel]}])
    say(any('"turns": 4.33' in w for w in R.warnings), "a thread that does not fit the teeth is told its turns", R.warnings[:1])
    # a clock spring keeps its length, is wound the right way, and is refused when it would never stop
    coil = {"form": "spiral", "name": "s", "at": [0, 0, 0], "inner": 0.3, "radius": 2, "turns": 5, "depth": 1, "thick": 0.06, "ends": {"from": "key"}}
    long_ = lambda O: sum(math.dist(a, b) for a, b in zip(O[:len(O) // 2], O[1:len(O) // 2]))
    for deg in (1080, -1080):
        R, P, d = page([{"id": "key", "move": once(deg)}, {"id": "hold", "s": [coil]}])
        if R.errors:
            say(False, "a clock spring", R.errors[:1])
            continue
        q = P["hold"]["shapes"][0]["winds"]
        loose, tight = FM.strip(q, 5), FM.strip(q, 8, deg)
        middle = lambda O: sorted(math.hypot(*p) for p in O)[len(O) // 2]
        say(q["way"] == (-1 if deg > 0 else 1) and abs(long_(loose) - long_(tight)) < 0.04 * long_(loose) and middle(tight) < middle(loose) - 0.2 and max(math.hypot(*p) for p in tight) < 2.01, "a shaft that turns %d degrees winds a spring tight: as long as before, and nearer to it" % deg, (q["way"], long_(loose), long_(tight), middle(loose), middle(tight)))
    R, _, _ = page([{"id": "key", "move": {"turns": 1, "hinge": {"at": [0, 0, 0], "toward": "front"}}}, {"id": "hold", "s": [coil]}])
    say(any("for ever" in e for e in R.errors), "a shaft that turns on and on winds no spring", R.errors[:1])
    R, _, _ = page([{"id": "key", "move": once(9000 * 0.4)}, {"id": "hold", "s": [dict(coil, turns=20)]}])
    say(any("there is room for" in e for e in R.errors), "a spring with more turns than fit is refused", R.errors[:1])
    # a drum with pins, and a comb: each tooth goes at the moments of its own pins
    drum = {"form": "pins", "name": "pins", "at": [0, 0, 0], "toward": "right", "radius": 1, "tall": 0.25, "wire": 0.05, "rows": 4, "step": 0.5, "tune": [0, 2, None, [1, 3]]}
    comb = {"form": "box", "name": "teeth", "at": [0, 0, 2.1], "size": [0.3, 0.08, 2], "repeat": {"count": 4, "step": [0.5, 0, 0]}, "pluck": {"by": "pins", "swing": 5, "hinge": {"at": [0, 0, 3], "toward": "right"}}}
    R, P, _ = page([{"id": "drum", "move": {"turns": 0.25, "hinge": {"at": [0, 0, 0], "toward": "right"}}, "s": [drum]}, {"id": "comb", "s": [comb]}])
    k = P["comb"]["shapes"][0].get("plucks") if not R.errors else None
    tops = [[t for t, v in W if v == 1] for W in k["when"]] if k else []
    say(k and [len(t) for t in tops] == [1, 1, 1, 1] and abs(tops[1][0] - tops[3][0]) < 1e-6 and abs(abs(tops[0][0] - tops[2][0]) % 0.5 - 0.25) < 0.01, "each tooth is plucked once in a turn, a chord together, by the tune", R.errors[:1] or tops)
    R, _, _ = page([{"id": "drum", "move": {"turns": 0.25, "hinge": {"at": [0, 0, 0], "toward": "right"}}, "s": [dict(drum, tall=0.05)]}, {"id": "comb", "s": [comb]}])
    say(any("reach 1.05" in e and "begin 1.1" in e for e in R.errors), "pins too short to reach the teeth are told so", R.errors[:1])
    # strewn about: many, apart, in their room, the same each time
    dots = {"form": "ball", "name": "dots", "at": [1, 2, 3], "radius": 0.1, "repeat": {"scatter": 40, "in": [6, 0.4, 6], "round": "up"}}
    (R, P, _), (_, Q, _) = page([{"id": "a", "s": [dots]}]), page([{"id": "a", "s": [dots]}])
    at = [M[9:] for M in P["a"]["shapes"][0]["places"]]
    mid = [sum(p[k] for p in at) / 40 for k in range(3)]
    near = [min(math.dist(p, q) for q in at if q is not p) for p in at]
    say(not R.errors and len(at) == 40 and at == [M[9:] for M in Q["a"]["shapes"][0]["places"]] and all(math.hypot(p[0] - mid[0], p[2] - mid[2]) < 3.7 for p in at) and min(near) > 0.25 and max(near) > 1.15 * min(near), "pieces are strewn in a round pool, apart, in no pattern, the same each time", (R.errors[:1], min(near), max(near)))
    # names: like pieces of one part share one; two parts may not, and that is said once
    ball = lambda n, x: {"form": "ball", "name": n, "at": [x, 0, 0], "radius": 1}
    R, P, d = page([{"id": "a", "s": [ball("b", 0), ball("b", 1), ball("c", 2)]}], steps=[{"lens": {"look": ["b"]}}])
    say(not R.errors and [s["name"] for s in P["a"]["shapes"]] == ["b", "b--2", "c"] and d["steps"][0]["lens"]["look"] == ["b", "b--2"], "a close-up of one name means all the pieces that have it", R.errors[:1])
    R, _, _ = page([{"id": "a", "s": [ball("p%d" % (i % 9), i) for i in range(30)]}, {"id": "z", "s": [ball("p%d" % i, i) for i in range(9)]}])
    say(len(R.errors) == 1 and "9 names" in R.errors[0], "names used in two parts are refused in one message", len(R.errors))
    R, _, _ = page([{"id": "a", "fade": [[0, 0.1], [0.7, 1]]}])
    say(not R.errors and not R.warnings and any("builds up" in n for n in R.notes), "what fades in is no fault, only told of", R.warnings[:1])
    # where the reader stands
    d = {"space": "xyz", "orientation": "upright", "seen": [50, 25]}
    OL.set_orientation(d)
    v = (OL.P("AZ0"), OL.P("EL0"))
    OL.set_orientation({"orientation": "upright", "view": {"base": list(OL.base_now())}})
    say(v == (50.0, 25.0) == (OL.P("AZ0"), OL.P("EL0")) and FR.seen_at(120) is None, "the reader may stand at any angle, and a built page is read back so", v)
    OL.set_orientation({})
    # a muscle and a tendon round a joint
    parts = [{"id": "still", "s": []}, {"id": "bone", "move": once(130), "s": []}, {"id": "soft", "s": []}]
    d = {"format": "illustrate/1", "space": "xyz", "orientation": "upright", "motion": {"play": {"seconds": 4}}, "parts": [dict(id=p["id"], name=p["id"], shapes=[], **({"move": p["move"]} if "move" in p else {})) for p in parts]}
    d["parts"][0]["shapes"] = [{"type": "body", "name": "up", "material": "bone", "limbs": [{"path": [[0, 8, 0], [0, 0, 0]], "radius": [1, 1.4]}]}]
    d["parts"][1]["shapes"] = [{"type": "body", "name": "low", "material": "bone", "limbs": [{"path": [[-1.6, 0, 0], [0, -2.4, 0], [0, -6, 0]], "radius": [0.7, 0.8, 0.8]}]}]
    d["parts"][2]["shapes"] = [{"type": "tube", "name": "front", "path": [[1.2, 8, 0], [2.4, 5, 0], [2, 1, 0], [0.9, -3, 0]], "radius": [0.4, 0.9, 0.3, 0.2], "material": "muscle", "tied": {"to": "bone"}},
                               {"type": "tube", "name": "behind", "path": [[-1.4, 7, 0], [-2, 3, 0], [-2.5, 0, 0]], "radius": [0.4, 0.4, 0.2], "material": "tendon", "tied": {"to": "bone"}}]
    R = validate.Report()
    FR.expand(R, d, validate.check_keys)
    if R.errors or not all("taut" in s["tied"] for s in d["parts"][2]["shapes"]):
        say(False, "a muscle and a tendon are drawn taut", R.errors[:1])
    else:
        for s, name in zip(d["parts"][2]["shapes"], ("a muscle in the bend", "a tendon round the outside")):
            P = [JT.loc(q) for q in s["path"]]
            C = [JT.SF.spline(P, (len(P) - 1) * i / JT.STEPS) for i in range(JT.STEPS + 1)]
            now, rest = JT.relaid(s["tied"], C, 130), JT.relaid(s["tied"], C, 0)
            Q, o = [p for p, _, _ in now], s["tied"]["taut"]["o"]
            turns = sum(abs((lambda t: (t + math.pi) % (2 * math.pi) - math.pi)(math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0]))) for a, b, c in zip(Q, Q[1:], Q[2:]))
            near = min(math.hypot(p[0] - o[0], p[1] - o[1]) for p in Q)
            say(max(math.dist(p, c) for (p, _, _), c in zip(rest, C)) < 0.05 and near > 1.2 and turns < math.radians(230), "%s lies as drawn at rest, runs round the bone and makes no loop" % name, (near, math.degrees(turns)))
            if "give" in s["tied"]["taut"]:
                say(max(f for _, _, f in now) > 1.15 and sum(math.dist(a, b) for a, b in zip(Q, Q[1:])) < 0.85 * sum(math.dist(a, b) for a, b in zip(C, C[1:])), "and it grows thick as it shortens", max(f for _, _, f in now))
            else:
                low = [math.hypot(p[0] - o[0], p[1] - o[1]) for p in Q if p[1] < 0.3 and p[0] < 0]
                say(low and min(low) < 1.95 and sum(low) / len(low) < 2.2, "and it lies close to the joint, not out in a loop", low)
    # rods run straight through a layer
    d = start.load("solid-organ")
    d["parts"][0]["shapes"].append({"type": "units", "kind": "rods", "name": "fine-rods", "in": "rind-body", "count": 40, "width": 0.05, "long": 0.8, "material": "tendon"})
    R, out = validate.validate(d)
    rods = next((sh for p in out["parts"] for sh in p["shapes"] if sh.get("name") == "fine-rods"), None) if out else None
    ends = [[OL.loc(*q[:3]) for q in (L[0], L[-1])] for L in rods["lines"]] if rods else []
    S_ = BD.solid(d, BD.KNOWN["rind-body"]) if rods else None
    say(rods and len(ends) >= 30 and all(abs(S_.out(a)) < 0.2 and S_.out(b) < S_.out(a) - 0.2 for a, b in ends), "rods begin at the outer side of a layer and lead in", R.errors[:1] or len(ends))
    # a coat swells with the body it lies over; a chain of coats is refused in true words
    P_ = [{"id": "a", "name": "A", "shapes": [{"type": "body", "name": "in", "material": "tissue", "limbs": [{"path": [[0, 0, 0], [0, 4, 0]], "radius": [2, 2], "swells": {"by": "deep", "radius": [2.6, 2.6]}}]},
                                              {"type": "body", "name": "coat", "over": "in", "material": "fat", "limbs": [{"path": [[0, 0, 0], [0, 4, 0]], "radius": [2.2, 2.2]}]}]}]
    d, R = {"parts": copy.deepcopy(P_)}, validate.Report()
    BD.expand(R, d, validate.check_keys)
    w = d["parts"][0]["shapes"][1]["limbs"][0].get("swells") or {}
    say(not R.errors and w.get("by") == "deep" and abs(w["radius"][0] - 2.8) < 0.02, "a coat grows along with what it lies over", R.errors[:1] or w)
    d, R = {"parts": copy.deepcopy(P_)}, validate.Report()
    d["parts"][0]["shapes"].append({"type": "body", "name": "third", "over": "coat", "material": "skin", "limbs": [{"path": [[0, 0, 0], [0, 4, 0]], "radius": [2.4, 2.4]}]})
    BD.expand(R, d, validate.check_keys)
    say(len(R.errors) == 1 and "itself lies over 'in'" in R.errors[0], "a coat on a coat is refused, and told what to lie over", R.errors[:1])
    # what is said
    class N:
        pass
    n, w = N(), {"lo": [None, None, 0.0], "hi": [None] * 3}
    n.pts, n.sh, n.layer, n.clip, n.gone, n.pid = [(0, 0, 0.1), (0, 1, 0.3)], {"type": "tube", "name": "t"}, None, None, None, "p"
    near = N()
    near.layer, near.clip, near.win, near.sh, near.pid, near.k = None, "front", None, {"type": "body", "name": "b"}, "q", None
    say("before the cut" in SO.fix_for({"node": n, "near": near, "state": "the opening cut", "cuts": {"front": w}, "tol": 0.01, "gap": 0.0}), "a piece that lies before the cut is told that, not that a box took its hold away")
    say("windTurbine" not in scenes.offer("Wind players breathe in while they blow") and "windTurbine" in scenes.offer("The first wind turbine"), "wind players are no wind turbine", scenes.offer("Wind players breathe in while they blow"))
    got = LOOK.advice("Layout check found problems:\nstep 1: name:Radius / 3D object (84 px within 16 px)\nopening page: name:Radius / 3D object (9 px within 16 px)\nopening page: the label of key has lost its line (case stands before it there)")
    say("found 2 things" in got and got.count("What to do") == 2 and "case stands before it" in got, "the page's check is told once for each thing, with why and what to do", got)
    d = {"parts": [{"id": "wheel", "name": "Drive wheel", "shapes": [{"type": "solid", "name": "rim"}]}, {"id": "knob", "name": "Crank knob", "shapes": [{"type": "solid", "name": "grip"}]}]}
    say(LN.not_there(d, "The knob on its wheel", {"keys": {"grip": 300}}) == [("wheel", "wheel")] and not LN.not_there(d, "The knob on its wheel", {"keys": {"grip": 300, "rim#cap": 40}}), "what a caption names and its circle lacks is noticed")
    say("spiral" in start.free_guide() and str(start.HERE.as_posix()) in start.whole("py scripts/look.py x.html"), "a guide's commands name the scripts by their full path")
    has = lambda *names: lambda n: n if n in names else None
    say([start.python(True, has("py", "python")), start.python(True, has("python")), start.python(False, has("python3", "python")), start.python(False, has("python")), start.python(False, has())] == ["py", "python", "python3", "python", "python3"], "commands start with the name Python has on this computer")
    say(start.with_python("1. `py scripts/build.py a.json` (`python3` elsewhere), then python3 scripts/look.py a.html", "python3") == "1. `python3 scripts/build.py a.json`, then python3 scripts/look.py a.html" and start.with_python("see scripts/start.py and py tests/run_tests.py", "python3") == "see scripts/start.py and py tests/run_tests.py", "and nothing else in a text is changed")
    head = (start.ROOT / "SKILL.md").read_text(encoding="utf-8").split("---\n")[1]
    keys = dict(l.split(": ", 1) for l in head.splitlines())
    say(set(keys) == {"name", "description"} and keys["name"] == "illustrate" and len(keys["description"]) <= 1024 and ": " not in keys["description"] and " #" not in keys["description"], "the skill's name and description are within what every agent reads", len(keys["description"]))
    return failed


def flesh_tests():
    """tissue placed by x, y and z: inlays and small units on a cut face, limbs tied to bones that turn, and what is refused"""
    import body as BD
    import free as FR
    import inner as IN
    import joint as JT
    import moves as MV
    import outline as OL
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  flesh: " + text + ("" if ok else ": %s" % (why,)))

    def shape(out, name):
        return next(sh for p in out["parts"] for sh in p["shapes"] if sh.get("name") == name)

    def errors(kind, change, warn=False):
        d = start.load(kind)
        change(d)
        R = validate.validate(d)[0]
        return R.errors + (R.warnings if warn else [])
    organ, joint = [validate.validate(start.load(k))[1] for k in ("solid-organ", "joint")]
    body = shape(organ, "rind-body")
    BD.expand(validate.Report(), {"cut": {}, "parts": []}, lambda *a: True)
    BD.KNOWN["rind-body"] = body
    BD.CUTS.update(BD.cuts_in(organ))
    S, box = BD.solid(organ, body), organ["cut"]["boxes"]["front"]
    face = BD.face(organ, body, box, 0.3)
    say(len(face) > 200 and all(abs(p[2]) < 1e-6 and S.at(p) < 0 for p in face), "a box of space leaves a flat face on a body, at its own depth")
    P = IN.points(organ, shape(organ, "cones"), 0.3)
    say(len(P) > 60 and all(S.at(p) < 0 for p in P) and not any(S.inlay(S.inlays[0], p) < 0 for p in face), "an inlay lies on that face, inside the body and beside its hollows, and the wall round it is what it leaves", len(P))
    knots, tubes = shape(organ, "knots"), shape(organ, "fine-tubes")
    at = [JT.loc(L[0]) for L in tubes["lines"]]
    say(len(knots["lines"]) == 26 == len(tubes["lines"]) and all(min(math.dist(a, JT.loc(q)) for L in knots["lines"] for q in L) < 0.3 for a in at) and "clip" not in knots and all(math.dist(a, b) > 0.2 for i, a in enumerate(at) for b in at[:i]),
        "as many units as were asked for, apart from one another, and tubes that begin at them")
    say(sum(any(S.inlay(S.inlays[0], (q[0], q[1], 0.0)) < 0 for q in map(JT.loc, L)) for L in tubes["lines"]) >= 24, "and run down into the inlay")
    tree = shape(organ, "branches")
    say(tree["_face"] is True and tree["on"] == "rind-body" and all(abs(JT.loc(q)[2]) < 0.2 for L in tree["lines"] for q in L), "vessels with side cut run over the cut face")
    # a joint: the limb's own rule, at both ends of its way
    m, strap = MV.Moves(joint, OL.Frame(joint)), shape(joint, "front-strap") if joint else None
    m.v["lower"] = 1.0
    now = JT.now(dict(strap, _ends=m, radii=strap["radii"]))
    a, b = JT.loc(strap["path"][0]), JT.loc(strap["path"][-1])
    A, B = JT.loc(now["path"][0]), JT.loc(now["path"][-1])
    say(math.dist(a, A) < 1e-3 and math.dist(MV.at(m.pose("lower"), b), B) < 2e-3 and math.dist(b, B) > 4, "a tied limb keeps the end that is not tied, and its other end goes all the way with the bone", (a, A, b, B))
    o = (0.0, joint["parts"][1]["move"]["line"][0][1])
    far = [math.hypot(q[0] - joint["parts"][1]["move"]["line"][0][0], q[1] - o[1]) for q in map(JT.loc, now["path"])]
    say(min(far) > 1.9 and len(now["path"]) == JT.STEPS + 1 and strap["tied"]["share"][0] == 0 and strap["tied"]["share"][-1] == 1, "and it bends round the joint, not through it", min(far))
    say(JT.held_at(dict(strap, _ends=m), B) == ("tied lower",) and JT.held_at(dict(strap, _ends=m), A) == () and JT.held_at(dict(strap, _ends=m), JT.loc(now["path"][next(i for i, w in enumerate(strap["tied"]["share"]) if w > 0.5)])) is None, "a label holds to it near either end, never to the stretch that bends")
    # one rule on both sides
    js = "".join((ROOT / "assets" / "runtime" / f).read_text(encoding="utf-8") for f in ("inner.js", "tissue.js"))
    say(all("%s:'%s'" % (k, v) in js for k, v in IN.PATTERNS.items() if v) and all(re.search(r"\b%s:\d" % v, js) for v in IN.PATTERNS.values() if v), "the page draws every pattern of an inlay")
    # a bone carried by another, and a tie that is straight
    flat = {"parts": [{"id": "p", "shapes": [{"type": "tube", "path": [[0, 1, 0], [0, -3, 0]], "radius": [0.2, 0.2], "tied": {"to": "b"}}]}, {"id": "b", "shapes": []}]}
    R, sp = validate.Report(), FR.Space(True)
    JT.place(R, flat, sp)
    row = [{"turn": 90, "line": [[0.0, 0.0, 0.0], [0.0, 0.0, 1.0]]}]
    JT.ties(R, flat, sp, {"b": ("play", row)})
    say(not R.errors and any("keeps its length" in w for w in R.warnings) and flat["parts"][0]["shapes"][0]["tied"]["straight"], "a ligament of two points stays straight, and the build says when it would have to stretch", R.warnings)
    hint = re.search(r"with it at \[([^\]]+)\]", " ".join(R.warnings))
    flat["parts"][0]["shapes"][0].update(path=[JT.polar(tuple(map(float, hint.group(1).split(",")))), JT.polar((0, -3, 0))], tied={"to": "b"}) if hint else None
    R = validate.Report()
    JT.ties(R, flat, sp, {"b": ("play", row)})
    say(hint and not R.warnings, "and names a place for its still end that does", R.warnings)
    # what is refused or warned about, each with a way out
    bodies = lambda d, i=0: d["parts"][i]["shapes"][0]
    for kind, change, words, text in (
            ("solid-organ", lambda d: bodies(d)["inlays"][0].pop("limbs"), "an inlay is", "an inlay without limbs or inset"),
            ("solid-organ", lambda d: bodies(d)["inlays"][0].update(pattern="stripes"), "pattern is one of", "an unknown pattern"),
            ("solid-organ", lambda d: bodies(d)["inlays"][0].update(limbs=[{"path": [[0, 3, -2], [1, 3, -2]], "radius": 0.2}]), "lies on the cut face", "an inlay that the cut does not meet"),
            ("solid-organ", lambda d: d["parts"][0]["shapes"][1].update(kind="beads"), "unknown kind of units", "an unknown kind of units"),
            ("solid-organ", lambda d: d["parts"][0]["shapes"][2].update({"from": "nothing"}), "stand before this", "tubes that begin nowhere"),
            ("solid-organ", lambda d: d["parts"][0]["shapes"][1].update({"in": "way-in"}), "nothing cut open is called", "units in a thing that is not cut"),
            ("joint", lambda d: d["parts"][3]["shapes"][0].update(tied={"to": "upper"}), "Parts that move here", "a limb tied to a bone that stands still"),
            ("joint", lambda d: d["parts"][2].update(shapes=[dict(bodies(d, 2), over="lower-bone")]) or d["parts"][2]["shapes"].append({"type": "tube", "name": "x", "path": [[0, 1, 0], [1, 1, 0]], "radius": [0.2, 0.2], "material": "tendon"}), "which moves, but belongs to the part", "a coat of a moving bone in a part that stands still"),
            ("joint", lambda d: d["parts"][1]["shapes"][0]["limbs"][0]["path"].__setitem__(0, [0, 95]), "a place is [x, y, z]", "a point of two numbers")):
        e = errors(kind, change)
        say(any(words in x for x in e), "%s is refused" % text, e[:2])
    e = errors("joint", lambda d: d["parts"][1]["move"].update(swing=-90, hinge={"at": [1.6, -1.6, 0], "toward": "front"}), True)
    say(any("into one another when the joint" in x for x in e), "bones that run into one another on their way are named", e[:3])
    old = start.load("organ")
    old["parts"][0]["move"] = {"by": "beat", "turn": 10}
    old["parts"][0]["shapes"].insert(0, {"type": "body", "name": "b", "material": "bone", "limbs": [{"path": [[0, 2, 0], [0, 4, 0]], "radius": 1}]})
    say(any("start.py joint" in x for x in validate.validate(old)[0].errors), "a body that should move in a file round one axis is sent to the starter joint")
    told = {k: start.named(k) for k in ("kidney", "left lung", "knee joint", "elbow", "tooth", "heart", "eye", "spine")}
    say(told == {"kidney": "solid-organ", "left lung": "solid-organ", "knee joint": "joint", "elbow": "joint", "tooth": "solid-organ", "heart": "organ", "eye": "organ", "spine": "joint"}, "each organ and joint begins from its own kind", told)
    return failed


def face_and_draft_tests():
    """figures on a face; repeated pieces that a box takes away; drafts whose words are not ready; a way that is long; and what the
    build says of names, titles and bands"""
    import contextlib
    import io
    import free as FR
    import lens as LN
    import outline as OL
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  faces and drafts: " + text + ("" if ok else ": %s" % (why,)))

    def page(shapes, **more):
        d = copy.deepcopy(dict({"format": "illustrate/1", "space": "xyz", "orientation": "upright", "cut": {"boxes": {"c": {"front": 0}}}, "parts": [{"id": "p", "name": "P", "shapes": [dict({"type": "solid", "material": "casing"}, **s) for s in shapes]}]}, **more))
        R = validate.Report()
        FR.expand(R, d, validate.check_keys)
        return R, d
    strokes = lambda sh: [[FR.placed(M, q) for q in g["path"]] for M in sh["places"] for g in sh["pieces"]]

    # an L read from before its face: its foot runs to the reader's right, its stem up, whichever way the face points
    reads = {"front": ((1, 0, 0), (0, 1, 0)), "back": ((-1, 0, 0), (0, 1, 0)), "right": ((0, 0, -1), (0, 1, 0)), "left": ((0, 0, 1), (0, 1, 0)), "up": ((1, 0, 0), (0, 0, -1)), "down": ((1, 0, 0), (0, 0, 1))}
    bad = []
    for way, (right, up) in reads.items():
        R, d = page([{"form": "figures", "at": [0, 0, 0], "text": "L", "size": 2, "toward": way}])
        P = strokes(d["parts"][0]["shapes"][0])[0]
        a = tuple(P[-1][k] - P[0][k] for k in range(3))        # from the head of the stem to the end of the foot
        if R.errors or not (FR.dot(a, right) > 0.8 and FR.dot(a, up) < -1.8):
            bad.append((way, R.errors, a))
    say(not bad, "letters read the right way round on every face", bad)
    # a dial, a gauge open at its foot, a drum, a row
    mid = lambda P: tuple((min(q[k] for q in P) + max(q[k] for q in P)) / 2 for k in range(3))
    R, d = page([{"form": "figures", "at": [0, 0, 0], "text": ["I", "I", "I", "I"], "radius": 5, "size": 1, "marks": {"every": 5, "off": 1, "size": 0.5}},
                 {"form": "figures", "at": [0, 0, 0], "text": ["I", "I", "I"], "radius": 5, "angle": [-90, 90], "size": 1},
                 {"form": "figures", "at": [0, 0, 0], "toward": "up", "text": ["I", "I", "I", "I"], "radius": 5, "rim": True, "size": 1},
                 {"form": "figures", "at": [0, 0, 0], "text": ["I", "I"], "step": [3, 0], "size": 1}])
    S = [strokes(sh) for sh in d["parts"][0]["shapes"]] if not R.errors else []
    o = [d["parts"][0]["shapes"][0]["places"][0][9 + k] for k in range(3)] if S else (0, 0, 0)
    where = [[tuple(round(mid(P)[k] - o[k], 2) + 0.0 for k in range(3)) for P in L] for L in S]
    want = [[(0, 5, 0), (5, 0, 0), (0, -5, 0), (-5, 0, 0)], [(-5, 0, 0), (0, 5, 0), (5, 0, 0)], [(0, 0, 5), (5, 0, 0), (0, 0, -5), (-5, 0, 0)], [(0, 0, 0), (3, 0, 0)]]
    say(S and len(S[0]) == 24 and all(math.dist(p, q) < 0.05 for L, M in zip(where, want) for p, q in zip(L, M)), "a list stands round a dial clockwise from the top, round a drum from the front, or in a row, with the lines of a scale", (R.errors[:2], where))
    said = [page([dict({"form": "figures", "at": [0, 0, 0], "text": "AB", "size": 1}, **k)])[0].errors for k in ({"text": "on"}, {"text": [1, 2]}, {"mirror": "z"}, {"marks": {"off": 1, "size": 1}}, {"text": []}, {"text": "A" * 121})]
    say(all(said) and "capital" in said[0][0] and "radius" in said[1][0] and "mirror" in said[2][0], "what cannot be written on a face is refused with what to do", said)

    # of a repeated solid only the copies that a box reaches go with it
    ring = {"form": "rod", "name": "stud", "from": [0, 3, 0], "to": [1, 3, 0], "radius": 0.2, "repeat": {"count": 8, "round": "right", "about": [0, 0, 0]}, "with": "c"}
    R, d = page([ring, {"form": "box", "name": "body", "at": [0, 0, 0], "size": [2, 6, 6]}], steps=[{"lens": {"look": ["stud"]}}])
    got = [(sh["name"], len(sh["places"]), sh.get("with")) for sh in d["parts"][0]["shapes"] if sh["name"] != "body"]
    say(not R.errors and got == [("stud", 5, "c"), ("stud--2", 3, None)] and d["steps"][0]["lens"]["look"] == ["stud", "stud--2"], "of a ring only the copies in the box are taken away, and a close-up still means all", (R.errors, got, d["steps"]))
    one = page([dict(ring, repeat={"count": 3, "step": [2, 0, 0]}, **{"from": [0, 3, 2], "to": [1, 3, 2]}), {"form": "box", "name": "body", "at": [0, 0, 0], "size": [2, 6, 6]}])[1]["parts"][0]["shapes"]
    say([(len(s["places"]), s.get("with")) for s in one if s["name"] != "body"] == [(3, "c")], "a row that lies in the box altogether stays one solid", len(one))

    # a draft builds before its words and pictures exist; a page with a title does not
    d = start.load("free")
    d["boxes"] = [{"title": "[t]", "kind": "related object", "captions": ["[c]"], "bookPicture": "[picture]", "sources": ["[q]"]},
                  {"title": "[A very long placeholder title indeed]", "kind": "related object", "captions": ["[c]"], "bookPicture": {"items": [{"prop": "nothing"}]}, "sources": [{"name": "[n]", "url": "[u]", "quote": "[q]"}]}]
    d["facts"], d["names"] = [{"text": "[f]", "bookPicture": {"items": []}, "source": {"name": "[n]", "url": "https://example.org/a", "quote": "[q]"}}], []
    R, out = validate.validate(d)
    R2, out2 = validate.validate({k: v for k, v in start.load("free").items() if k not in ("boxes", "facts")})
    d["meta"]["title"] = "A lever box"
    R3, out3 = validate.validate(d)
    say(out and sum("placeholder in its place" in n for n in R.notes) == 3 and out2 and len(out2["boxes"]) == 2 and out3 is None and any(e.startswith("boxes/") for e in R3.errors), "a draft builds with side boxes, facts and names that are not ready, and says so", (R.errors[:3], R2.errors[:3], R3.errors[:2]))
    d = start.load("free")
    d["boxes"][0]["title"] = "Mmmmmm wwwwww mmmmm wwww"
    R = validate.validate(d)[0]
    say(any("wide" in n and "letters" in n for n in R.notes), "a title that is too wide is said to be so by its width", R.notes)

    # what a caption speaks of: the reader's names, not an id that says a place
    d = {"parts": [{"id": "side", "name": "Loose wheel", "shapes": [{"type": "solid", "name": "disc"}]}, {"id": "back", "name": "Cover plate", "shapes": [{"type": "solid", "name": "top"}]}, {"id": "x", "name": "Hammer", "shapes": [{"type": "solid", "name": "striker"}]}]}
    got = [set(LN.said_in(d, c)) for c in ("Loose wheel on the far side", "The hammer at the top, back again", "The cover plate and the striker")]
    say(got == [{"wheel"}, {"hammer"}, {"plate", "striker"}], "an id like `side` or `top` is not taken for a word of the caption", got)

    # a thing worked by hand shares its word with a kind, and is built otherwise
    def told(t):
        with contextlib.redirect_stdout(io.StringIO()) as s:
            start.main(["", t])
        return s.getvalue()
    bad = [t for t in ("hand-cranked drill", "hand drill", "manual coffee grinder", "pepper grinder", "safety razor", "wind-up torch", "pneumatic drill", "universal joint", "wing nut", "vacuum tube", "artificial heart") if "begin from `free`" not in told(t)]
    bad += [t for t, k in (("drill", "hand-tool"), ("cordless drill", "hand-tool"), ("coffee grinder", "jar"), ("electric razor", "round"), ("hand mixer", "jar"), ("bicycle pump", "hand-pump"), ("knee joint", "joint"), ("ball and socket joint", "joint"), ("heart", "organ")) if "begin from `%s`" % k not in told(t)]
    say(not bad and "`crown`" in told("hand-cranked drill"), "a thing worked by hand, or that only shares a word with a kind, begins from solids", bad)

    # an arm reaches out furthest on its way, not at its ends
    mv, a = {"turn": 120, "line": [[0, 0, 0], [0, 0, 1]]}, math.radians(-60)
    V = OL.on_its_way(mv, ())
    far = max(q[0] for q in OL.moved({"parts": [{"id": "arm", "move": mv}]}, [(10 * math.cos(a), 10 * math.sin(a), 0.0, "arm")]))
    say(len(V) == 13 and V[0] == 0.0 and V[-1] == 1.0 and far > 9.95 and len(OL.on_its_way({"way": [1, 0, 0]}, ())) == 2, "the drawing keeps its distance all along the way of a part that swings", (V, far))

    # a joint: a band on the near side, a coat of oil
    def joint(change):
        d = start.load("joint")
        for p in d["parts"]:
            for sh in p["shapes"]:
                if sh.get("name") == "side-strap":
                    sh.pop("tied", None)
        change(d, {p["id"]: p for p in d["parts"]})
        return validate.validate(d)
    band = {"type": "tube", "name": "near-band", "path": [[0.07, 0.35, 1.8], [0.2, -3.9, 1.8]], "radius": [[0.45, 0.2], [0.35, 0.2]], "material": "tendon", "tied": {"to": "lower"}}
    R, _ = joint(lambda d, P: P["straps"]["shapes"].append(copy.deepcopy(band)))
    ok = any("Lay it on the cut face" in e and "Move it back" not in e for e in R.errors)

    def laid(d, P):
        d["cut"]["boxes"]["band"] = {"front": 0.2}
        P["straps"]["shapes"].append(dict(band, path=[[0.07, 0.35, 0.22], [0.2, -3.9, 0.22]], cut="band", loose="it lies on the cut face"))
        P["upper"]["shapes"][0]["skin"] = {"thickness": 0.14, "material": "oil"}
    R2, out = joint(laid)
    say(ok and out and any("jelly" in w for w in R2.warnings) and not any("loose pieces" in w for w in R2.warnings), "a ligament before the cut is told how to lie on the cut face, and builds so; oil as a coat is warned of", (R.errors[:2], R2.errors[:2], R2.warnings))
    return failed


def outline_frame(d):
    import outline
    return outline.Frame(d)


def quote_tests():
    """quotes are looked up in what a reader sees of a page, word for word; a page out of reach is no error"""
    import contextlib
    import io
    import quotes as Q
    page = "<html><head><title>T</title><style>p{}</style></head><body><p>The first <a href='x'>kettle</a> had a <b>\u201cwhistle\u201d</b>,<sup class='reference'>[3]</sup> of&nbsp;brass &ndash; a loud one.<br>It was sold in 1923.</p><script>var a = 'It never sang';</script><ul><li>Steam bends the strip and opens the switch.</li></ul></body></html>"
    text, failed = Q.seen(page), 0
    wiki = Q.wikitext("The '''kettle''' boils [[water (molecule)|water]] in a [[Jug]].<ref>{{cite web|title=X}}</ref> {{Infobox|a={{b}}}}It [https://x.org whistles].")

    def get(url):
        if "gone" in url:
            raise OSError("no network")
        return text
    src = lambda q, u="https://a.org/k": {"name": "A", "url": u, "quote": q}
    d = {"boxes": [{"sources": [src(['The first kettle had a "whistle", of brass - a loud one.', "steam bends the strip"])]}, {"sources": [src("It never sang")]}],
         "facts": [{"source": src("The first kettle had a loud whistle of brass")}, {"source": src("anything at all here", "https://gone.org/k")}]}
    with contextlib.redirect_stdout(io.StringIO()) as said:
        n = Q.check(d, get)
    for ok, what, why in ((n == (2, 2, 1) and "The nearest sentence there: \"The first kettle" in said.getvalue(), "found word for word, missed when reworded or only in the page's code, and not an error without a network", (n, said.getvalue())),
                          ("excerpt 1 of 2 (\"The first kettle had a" in said.getvalue() and "excerpt 2 of 2" in said.getvalue(), "the excerpts of one source are told apart", said.getvalue()),
                          (wiki == "The kettle boils water in a Jug. It whistles.", "a wiki page's source is read without its marks", wiki),
                          (Q.sentences(text)[:1] == ["The first kettle had a \u201cwhistle\u201d, of brass \u2013 a loud one."], "a page's sentences come out as they stand there", Q.sentences(text))):
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  quotes: " + what + ("" if ok else ": %s" % (why,)))
    return failed


def firm_tests():
    """a box or a proportion that stands only on an encyclopedia anyone can edit is named in one warning; a fact never is"""
    failed = 0

    def say(ok, what, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  firm sources: " + what + ("" if ok else ": %s" % (why,)))

    wrong = []

    def told(d):
        R = validate.Report()
        validate.check_firm(R, d)
        wrong.extend(R.errors)
        return R.warnings
    src = lambda u: {"name": "A", "url": u, "quote": "four words of it"}
    wiki, firm = src("https://en.wikipedia.org/wiki/Kettle"), src("https://pmc.ncbi.nlm.nih.gov/articles/PMC4643806/")
    page = lambda a, b, p, f=wiki: {"boxes": [{"title": "One", "sources": a}, {"title": "Two", "sources": b}], "likeness": {"proportions": [{"what": "long by wide", "source": p}, {"measure": ["a", "b"]}]}, "facts": [{"source": f}]}
    W = told(page([wiki], [wiki, wiki], wiki))
    say(len(W) == 1 and W[0].startswith("boxes/0/sources: the box \"One\", the box \"Two\" and the proportion \"long by wide\" stand only on") and "hand the page over" in W[0], "one warning names every box and proportion", W)
    W = told(page([firm], [wiki, firm], wiki))
    say(len(W) == 1 and W[0].startswith("likeness/proportions/0/source: the proportion \"long by wide\" stands only on"), "one firm page beside it is enough", W)
    say(not told(page([firm], [firm], firm)) and not told({"boxes": None, "likeness": [], "facts": "offline"}), "a fact may rest on it, and a page without boxes is no trouble")
    yes = ["https://de.m.wikipedia.org/wiki/Auge", "http://WIKIPEDIA.org/", "https://commons.wikimedia.org/wiki/X", "https://www.wikiwand.com/en/Eye", "https://cars.fandom.com/wiki/Engine", "https://www.wikidoc.org/index.php/Heart"]
    no = ["https://www.nasa.gov/wikipedia", "https://example.org/?from=en.wikipedia.org", "https://wiki.seg.org/x", "https://patents.google.com/patent/US4229981A/en", None, "wikipedia"]
    say(all(map(validate.anyones, yes)) and not any(map(validate.anyones, no)), "the wiki family is known by the host of its address", ([u for u in yes if not validate.anyones(u)], [u for u in no if validate.anyones(u)]))
    import start
    say(all("**Firm sources.**" in (start.words_guide("a.json", k) if k in start.SPLIT else start.guide(k, "a.json")) for k in start.KINDS), "every kind's guide says how to find one")
    left = [(p.stem, w) for p in sorted((ROOT / "examples").glob("*.json")) for w in told(json.loads(p.read_text(encoding="utf-8")))]
    say(not left, "every box and proportion of the finished examples has a firm page", left)
    say(not wrong, "it is never an error", wrong)
    return failed


def place_tests():
    """a label may be put by hand into any place its page has; another name is refused with those there are"""
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  places: " + text + ("" if ok else ": %s" % (why,)))

    def put(kind, slot, title="[The thing]"):
        d = start.load(kind)
        d["labels"][0]["slot"], d["meta"]["title"] = slot, title
        return validate.validate(d)
    has = lambda L, *words: any(all(w in t for w in words) for t in L)
    for kind, own, other, every in (("round", "slots", "left-1", True), ("free", "slots", "side-1", False), ("hanging", "slotsUpright", "bottom-1", True), ("joint", "slotsUpright", "top-1", False), ("organ", "slotsNarrow", "bottom-2", False)):
        places = list(validate.LAYOUT[own])
        for s in (other, "middle", "", places[0].upper()):
            R, out = put(kind, s)
            say(not out and not getattr(R, "internal", False) and has(R.errors, "labels/0/slot: there is no place '%s'" % s, ", ".join(places)), "%s: '%s' is refused with those there are" % (kind, s), R.errors[:2])
        built = []
        for s in places if every else places[2:4]:
            R, out = put(kind, s)
            built += [s] if out and out["labels"][0]["slot"] == s else []
            say(not getattr(R, "internal", False) and not has(R.errors, "there is no place"), "%s: '%s' is one" % (kind, s), R.errors[:2])
        say(len(built) >= (len(places) - 2 if every else 1), "%s: a label stands where it is put" % kind, built)
    R, _ = put("hanging", "left-1", "[Something remarkably long standing everywhere]")
    say(has(R.errors, "the title takes the place left-1"), "a place that the title takes is said to be taken", R.errors[:2])
    return failed


def seen_tests():
    """what is drawn is also seen, and goes somewhere: hidden drives, loose leads, limbs that swell unseen, keys that do nothing, things
    behind a cut face; and the small additions beside them: a shape with its own move, the spot of a close-up, petrol, oval tubes"""
    import tempfile
    import body as BD
    import build
    import look
    import outline as OL
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  seen: " + text + ("" if ok else ": %s" % (why,)))
    load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
    said = lambda R, words: [w for w in R.warnings if words in w]

    # a body cut open is hollow to the eye, and one that is not cut is full, whichever part comes last in the file
    import solids as SO
    keep = dict(OL.ORIENT)
    out = validate.validate(load("starters/solid-organ.json"))[1]
    OL.set_orientation(out)
    cut = next(s for p in out["parts"] for s in p["shapes"] if s["type"] == "body" and s.get("clip") and not s.get("over") and s.get("hollows"))
    q = cut["hollows"][0]["limbs"][0]["path"]
    room = OL.loc(*OL.Frame(out).point(q[len(q) // 2][:3]))
    bodies = [[{"id": "b", "shapes": [dict(cut, clip=clip)]}, {"id": "c", "shapes": [dict(cut, name="other", clip=last)]}] for clip in (cut["clip"], None) for last in (cut["clip"], None)]
    far = [next(n for n in SO.nodes_of(dict(out, parts=P), 0.5) if n.pid == "b").dist(room) for P in bodies]
    OL.ORIENT.update(keep)
    say(far[0] == far[1] > 0 and far[2] == far[3] == 0, "a cut body is open to the eye and an uncut one is not, whatever the last shape in the file is", far)

    # a drive that no view shows, and a lead that ends at the wall of a closed cover
    d = load("tests/fixtures/petrol-engine-hidden-chain.json")
    R, out = validate.validate(copy.deepcopy(d))
    w = said(R, "hardly sees")
    say(out and len(R.warnings) == 2 and len(w) == 1 and w[0].startswith("links/timing: a reader hardly sees this chain") and "'exhaustSprocket'" in w[0] and "no close-up" in w[0], "a chain behind the cylinder, with no close-up of it, is warned about, and the page is built", R.errors + R.warnings)
    w = said(R, "'plugLead' leaves 'plugTop'")
    say(len(w) == 1 and w[0].startswith("parts/12/shapes/3/path/3: ") and "at the wall 'coverBack' inside the closed case" in w[0], "so is a plug's lead that ends at the inside of the cover, by its end", R.warnings)
    lead = next(s for p in d["parts"] for s in p["shapes"] if s.get("name") == "plugLead")
    lead["path"] += [[4.5, 21.2, -176], [7.0, 22.0, -176]]
    good = load("examples/petrol-engine.json")
    pieces = ["links", "crankSprocket", "inletSprocket", "exhaustSprocket"]
    d["steps"][3]["lens"] = {k: v for k, v in good["steps"][4]["lens"].items()}
    d["steps"][3]["lens"]["show"] = [{"use": k} for k in pieces + ["inletCam", "inletShaft", "exhaustCam", "exhaustShaft", "cylinderWall", "headBlock", "caseBack"]]
    d["steps"][3]["zone"] = ["exhaust-valve", "piston", "chain"]
    R, out = validate.validate(d)
    say(not said(R, "hardly sees"), "with a close-up of the whole drive it is taken", R.warnings)
    w = said(R, "plugLead")
    say(len(w) == 1 and "ends in mid-air. " in w[0], "a plug's lead that comes out of the cover and ends in the air is still loose", R.warnings)
    say(not said(validate.validate(load("examples/hair-dryer.json"))[0], "its other end"), "a power cord that leaves its machine is not")

    # one shape that moves in a part that stands, on the same engine
    R, out = validate.validate(copy.deepcopy(good))
    flap = next((p for p in (out or {}).get("parts") or [] if p["id"] == "intake-throttle-flap"), {})
    say(out and not R.warnings and [s["name"] for s in flap.get("shapes") or []] == ["throttle-flap", "flap-pin"] and flap["move"]["by"] == "drive" and flap["id"] in out["steps"][0]["zone"] and flap["name"] == "Carburettor",
        "two shapes with one `move` become one part that moves, in their part's steps and by its name", R.errors + R.warnings)
    fuel = [s["material"] for p in out["parts"] for s in p["shapes"] if s.get("name") in ("bowlFuel", "tankFuel")]
    say(fuel == ["petrol", "petrol"] and any(f["kind"] == "petrol" for f in out["flows"]), "its fuel is petrol, still and flowing", fuel)
    bad = copy.deepcopy(good)
    intake = next(i for i, p in enumerate(bad["parts"]) if p["id"] == "intake")
    k = next(j for j, s in enumerate(bad["parts"][intake]["shapes"]) if s["name"] == "throttle-flap")
    for j in (k, k + 1):
        bad["parts"][intake]["shapes"][j]["move"]["by"] = "nothing"
    R = validate.validate(bad)[0]
    say(any(e.startswith("parts/%d/shapes/%d/move/by: " % (intake, k)) for e in R.errors), "what is wrong with such a move is said of the shape", R.errors)
    bad = copy.deepcopy(good)
    bad["parts"][intake]["shapes"][-1]["material"] = "no-such"
    R = validate.validate(bad)[0]
    say(any(e.startswith("parts/%d/shapes/%d/material: " % (intake, len(bad["parts"][intake]["shapes"]) - 1)) for e in R.errors), "and the shapes after it keep their numbers", R.errors)
    bad = copy.deepcopy(good)
    bad["parts"][intake]["shapes"] = [dict(s, move={"by": "drive", "turn": 5}) for s in bad["parts"][intake]["shapes"]]
    R = validate.validate(bad)[0]
    say(any("nothing of the part stays" in e for e in R.errors), "a part of which every shape moves is told to move itself", R.errors[:2])

    # the spot of a close-up
    k = load("examples/kettle.json")
    i = next(i for i, s in enumerate(k["steps"]) if isinstance(s.get("lens"), dict) and "eye" not in s["lens"] and "same" not in s["lens"])
    pid = k["steps"][i]["zone"][0]
    k["steps"][i]["lens"]["spot"] = pid
    R, out = validate.validate(copy.deepcopy(k))
    L = out["steps"][i]["lens"] if out else {}
    say(out and L.get("named") and L["zone"] == [pid] and L["points"] and "_aim" not in L, "a close-up's line ends on the part it names", R.errors + R.warnings)
    k["steps"][i]["lens"]["spot"] = [3.0, 9.0, 0]
    R, out = validate.validate(copy.deepcopy(k))
    say(out and out["steps"][i]["lens"]["spot"][:2] == [3.0, 9.0] and out["steps"][i]["lens"]["line"] == "spot", "or at the point it gives", R.errors)
    k["steps"][i]["lens"]["spot"] = "nobody"
    R = validate.validate(k)[0]
    say(any("no part or shape is called 'nobody'" in e for e in R.errors), "a name that nothing has is refused", R.errors)

    # bodies: a limb that swells unseen, an oval tube, quantities of a body and of the one it lies on
    def grown(shapes, more=None):
        R = validate.Report()
        d = {"parts": [{"id": "p", "name": "P", "shapes": shapes}], "cut": {"layers": {"front": [-60, 60]}}, "motion": {"quantities": {}}}
        BD.expand(R, d, validate.check_keys)
        return R, d
    slab = {"type": "body", "name": "slab", "material": "fat", "limbs": [{"path": [[0, 0, 0], [0, 8, 0]], "radius": 4, "ends": ["cut", "cut"]}]}
    lump = lambda r: dict(slab, limbs=slab["limbs"] + [{"name": "lump", "path": [[r, 4, 90], [r, 5, 90]], "radius": 0.5, "swells": {"by": "q", "radius": 1.6}}])
    R, _ = grown([copy.deepcopy(lump(0))])
    say(len(said(R, "the limb 'lump' of 'slab' swells, and nothing is seen of it")) == 1, "a limb that swells in the middle of a slab is warned about", R.errors + R.warnings)
    R, _ = grown([copy.deepcopy(lump(3.7))])
    say(not R.errors and not R.warnings, "one near its surface is not", R.errors + R.warnings)
    R, d = grown([{"type": "tube", "name": "sac", "path": [[0, 0, 0], [0, 4, 0]], "radius": [[2, 1], [2, 1]], "bore": [[1.6, 0.7], [1.6, 0.7]], "material": "membrane"}])
    sac = d["parts"][0]["shapes"][0]
    say(not R.errors and sac["type"] == "body" and sac["limbs"][0]["radius"] == [[2, 1], [2, 1]] and sac["hollows"][0]["limbs"][0]["radius"][0] == [1.6, 0.7], "a hollow tube may be oval", (R.errors, sac))
    R, _ = grown([{"type": "tube", "name": "sac", "path": [[0, 0, 0], [0, 4, 0]], "radius": [[2, 1], [2, 1]], "bore": 1, "material": "membrane"}])
    say(any("leaves no wall" in e for e in R.errors), "but it keeps a wall both ways", R.errors)
    R, _ = grown([{"type": "body", "name": "ball", "material": "fat", "limbs": [{"path": [[0, 0, 0], [0, 2, 0]], "radius": 2, "roll": 30}]}])
    say(len(said(R, "/roll: ")) == 1, "roll on a round limb is said to do nothing", R.warnings)

    # behind a cut face
    d = start.load("solid-organ")
    d["parts"][-1]["shapes"].append({"type": "tube", "name": "deep-pipe", "path": [[-4, 3, -0.9], [0, 4, -0.9], [4, 2, -0.9]], "radius": [0.25, 0.25, 0.25], "material": "vein"})
    R = validate.validate(copy.deepcopy(d))[0]
    say(len(said(R, "'deep-pipe' of part '%s' lies behind the cut face of" % d["parts"][-1]["id"])) == 1, "a vessel in the solid behind the cut face is warned about", R.errors + R.warnings)
    d["parts"][-1]["shapes"][-1]["path"] = [[-4, 3, 0], [0, 4, 0], [4, 2, 0]]
    R = validate.validate(d)[0]
    say(not said(R, "behind the cut face"), "one that lies along the face is not", R.warnings)

    # keys that do nothing
    def silent(**d):
        R = validate.Report()
        validate.says_nothing(R, d)
        return R.warnings
    part = lambda **s: [{"id": "a", "shapes": [s]}]
    for d, words in (({"cut": {"boxes": {"front": {"front": 0}}}, "parts": part(type="solid")}, "cut/boxes/front: nothing is cut"), ({"cut": {"layers": {"case": [0, 9]}}, "parts": part(type="revolve", layer="case")}, None),
                     ({"cut": {"layers": {"case": [0, 9]}}, "parts": part(type="revolve"), "steps": [{"cut": {"case": [0, 20]}}]}, None),
                     ({"space": "xyz", "face": "end", "parts": []}, "face: "), ({"space": "xyz", "motion": {"glow": {"by": "q", "s": [0, 1, 2, 3]}}, "parts": []}, "motion/glow: "),
                     ({"parts": part(type="contents", motion="boil", reverse=True)}, "/reverse: "), ({"parts": part(type="contents", motion=["boil", "circulate"], reverse=True)}, None)):
        got = silent(**d)
        say(len(got) == bool(words) and (not words or words in got[0]), "%s" % (words + " is told" if words else "a cut or a motion that is used is not"), got)

    # petrol is known everywhere, and `section` steers a close-up
    js = (ROOT / "assets" / "runtime" / "player-1.js").read_text(encoding="utf-8")
    say("petrol" in validate.ROLES and "petrol" in validate.FLOW_KINDS and "petrol" in validate.LIQUID_LOOKS and "petrol" in OL.CLEAR and js.count("petrol:") >= 3 and "'petrol':{" in js, "petrol is a material, a liquid and a flow, here and on the page")

    # a page that stops with an error is noticed, and more than three quantities stop none
    exe = look.browser()
    if exe:
        with tempfile.TemporaryDirectory() as t:
            f = pathlib.Path(t) / "page.html"
            R, out = validate.validate(four(start.load("solid-organ")))
            page = build.assemble(out) if out else ""
            f.write_text(page, encoding="utf-8")
            got = look.stops(f) if out else R.errors
            say(got in ("", None) and got != R.errors, "a cut body with a quantity of its own over one with three gives a page that runs", got)
            f.write_text(page.replace("\n} catch (e) { window.__illustrateFail(e); }", "\nthrow new Error('on purpose');\n} catch (e) { window.__illustrateFail(e); }", 1), encoding="utf-8")
            got = look.stops(f)
            say(got is None or "on purpose" in got, "a page that throws is noticed, with its words", got)
    return failed


def sandbox_tests():
    """what a script does where it may not do all it wants: no folder that only its owner may open, no browser, no name for Python"""
    import contextlib
    import io
    import tempfile
    import build
    import fields
    import look
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  sandbox: " + text + ("" if ok else ": %s" % (why,)))

    @contextlib.contextmanager
    def swapped(*what):
        kept = [(m, k, getattr(m, k)) for m, k, _ in what]
        for m, k, v in what:
            setattr(m, k, v)
        try:
            yield
        finally:
            for m, k, v in kept:
                setattr(m, k, v)
    code = {p.name: p.read_text(encoding="utf-8") for p in sorted((ROOT / "scripts").glob("*.py"))}
    say(not [n for n, c in code.items() if re.search(r"mkdtemp|TemporaryDirectory|NamedTemporaryFile|mkstemp", c)], "no script makes a folder that only its owner may open")
    say(not [n for n, c in code.items() if re.search(r"(?:run|Popen|call|system|check_output)\(\s*\[?f?[\"'](?:py|python3?)\b", c)], "no script starts another Python by a bare name")

    with tempfile.TemporaryDirectory() as t:
        page, modes, mkdir = pathlib.Path(t) / "page.html", [], os.mkdir
        page.write_text("<html></html>", encoding="utf-8")

        def noted(p, mode=0o777, **k):
            modes.append(mode)
            return mkdir(p, mode, **k)
        with swapped((tempfile, "gettempdir", lambda: t)):
            with swapped((os, "mkdir", noted)), look.folder(page) as at:
                (pathlib.Path(at) / "home").mkdir()
                there = [p.name for p in pathlib.Path(t).iterdir()]
            say(len(there) == 2 and modes[0] == (0o777 if os.name == "nt" else 0o700), "on Windows its folder has the rights of the one it lies in", (there, modes))
            try:
                with look.folder(page):
                    raise KeyError
            except KeyError:
                pass
            say([p.name for p in pathlib.Path(t).iterdir()] == ["page.html"], "and is gone when a run ends, or fails")
        with swapped((tempfile, "gettempdir", lambda: str(pathlib.Path(t) / "none"))), look.folder(page) as at:
            beside = pathlib.Path(at).parent.resolve() == pathlib.Path(t).resolve()
        say(beside and len(list(pathlib.Path(t).iterdir())) == 1, "where temporary files cannot be written it lies beside the page, as long as it is needed")

        # a browser that ends as it starts, one that cannot be started, and none
        dies = lambda exe, home, more, url: [sys.executable, "-c", "import sys; sys.stderr.write('[1:2:FATAL:x.cc] Access is denied.'); sys.exit(3)"]
        gone = lambda *a: [str(pathlib.Path(t) / "no-such-browser")]

        def said(f):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = f()
            return code, out.getvalue()

        def made():
            R = validate.Report()
            subject = pathlib.Path(t) / "s.json"
            subject.write_text("{}", encoding="utf-8")
            with swapped((validate, "validate", lambda d: (R, {"labels": []})), (build, "assemble", lambda d: "<html>")):
                return said(lambda: build.build(str(subject), str(pathlib.Path(t) / "s.html")))
        for name, line, exe, words in (("dies", dies, sys.executable, "sandbox"), ("cannot be started", gone, "x", "sandbox"), ("is not there", dies, None, "no Chrome or Edge")):
            with swapped((look, "browser", lambda exe=exe: exe), (look, "command", line)):
                (pathlib.Path(t) / "s.html").unlink(missing_ok=True)
                code, text = made()
                notes = [l for l in text.splitlines() if "was not opened here" in l]
                say(code == 0 and (pathlib.Path(t) / "s.html").exists() and "OK: built" in text and len(notes) == 1 and words in notes[0] and ("look.py" in notes[0] or exe is None), "a page is built where the browser %s, and one line says why it was not opened" % name, (code, text))
                for more in ([], ["--moments"], ["--step", "all"]):
                    code, text = said(lambda: look.main(["", str(page)] + more))
                    lines = [l for l in text.splitlines() if not l.startswith("Drawing ")]
                    if code != 1 or len(lines) != 1 or not lines[0].startswith("NO PICTURE TAKEN: ") or words not in lines[0] or exe and "outside the sandbox" not in lines[0]:
                        break
                else:
                    more = None
                say(more is None, "and look.py fails with one line that names the cause and what to do", (more, code, text))
        with swapped((build, "OPEN", [False]), (look, "opened", None)):
            code, text = made()
        say(code == 0 and "whether it runs is not known: open it, or run" in text, "--unopened still leaves the browser out", (code, text))

        # every step on one sheet
        asked = []

        def take(exe, page, views, out, **how):
            asked.append(views)
            pathlib.Path(out).write_bytes(b"x")
            return [""] * len(views)
        page.write_text('<html>{"format":"illustrate/1","steps":[1,2,3,4,5]}</html>', encoding="utf-8")
        with swapped((look, "browser", lambda: "x"), (look, "take", take)):
            code, text = said(lambda: look.main(["", str(page), "--step", "all"]))
            code2, _ = said(lambda: look.main(["", str(page), "--step", "2"]))
        say((code, code2) == (0, 0) and [v[1] for v in asked[0]] == ["#step=%d,at" % i for i in range(1, 6)] and len(asked[1]) == 1 and (pathlib.Path(t) / "page-stepall.png").exists(), "look.py --step all draws every step on one sheet", (code, text, asked))

    # the name of Python in the commands
    W = "C:\\Users\\x\\Microsoft\\WindowsApps\\"
    has = lambda **k: k.get
    got = [start.command(True, has(py=W + "py.exe", python=W + "python.exe"), lambda at: False, "C:\\Py thon\\python.exe"), start.command(True, has(py=W + "py.exe"), lambda at: True, "C:\\P\\python.exe"),
           start.command(True, has(py=W + "py.exe", python="C:\\P\\python.exe"), lambda at: False, "C:\\P\\python.exe"), start.command(True, has(), lambda at: False, "C:\\P\\python.exe"), start.command(False, has(python3="/usr/bin/python3"), None, "/x")]
    say(got == ['"C:/Py thon/python.exe"', "py", "python", "C:/P/python.exe", "python3"], "where the names of Python start nothing, commands have its full path", got)
    with swapped((start, "COMMAND", ["C:/P/python.exe"])):
        whole = start.whole("`py scripts/look.py x.html`")
    say(whole == "`C:/P/python.exe %s/look.py x.html`" % start.HERE.as_posix() or " " in str(start.HERE), "together with that of the script", whole)
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    look_step = next(l for l in skill.splitlines() if l.startswith("10. "))
    say("outside" in look_step and "sandbox" in look_step and "quotes.py" in look_step and "hand-over" in look_step and "python.exe" in skill, "SKILL.md says what to do in a sandbox")

    # a limit that is enforced is written where the author reads
    row = lambda table, key: next(" ".join(map(str, r)) for k, _, rows, _ in fields.SECTIONS if k == table for r in rows if r[0] == key)
    L = validate.LIMITS
    want = [("top", "simplified", L["simplified"]), ("label", "text", L["label"]), ("label", "text", validate.FEWEST), ("step", "caption", 20), ("proportion", "what", 16), ("source", "name", 12), ("credit", "name", 16), ("credit", "licence", 12), ("credit", "what", 20),
            ("meta", "title", L["title"]), ("meta", "intro", L["intro"]), ("meta", "opening", 14), ("meta", "offCaption", 16), ("meta", "drawingLabel", 40), ("fact", "text", L["fact"]), ("name", "name", L["name"])]
    lost = [(k, q, n) for k, q, n in want if not re.search(r"\b%d\b" % n, row(k, q))]
    say(not lost, "the field tables give the lengths that the build holds a text to", lost)
    lost = [k for k in start.KINDS if not re.search(r"`simplified`[^.;]*14 words", start.words_guide("fan.json", k) if k in start.SPLIT else start.guide(k, "fan.json"))]
    say(not lost and re.search(r"`simplified`[^.;]*14 words", skill), "and every guide, and SKILL.md, that of `simplified`", lost)
    return failed


def small_tests():
    """small pieces side by side that each move their own way (three bones in an ear): one part, one label, and a name for each"""
    import moves as MV
    import route as RO
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  small: " + text + ("" if ok else ": %s" % (why,)))
    d = json.loads((HERE / "fixtures" / "ear-bones.json").read_text(encoding="utf-8"))
    R, out = validate.validate(copy.deepcopy(d))
    say(out and not R.warnings, "a part of which every shape moves its own way is built", (R.errors + R.warnings)[:3])
    if out:
        ids = [p["id"] for p in out["parts"] if p["id"].startswith("bones")]
        say(ids == ["bones", "bones-anvil", "bones-stirrup"] and all(p.get("move") and "rides" not in p for p in out["parts"] if p["id"] in ids) and set(ids) <= set(out["steps"][2]["zone"]), "each of them moves by itself, in the steps of the part", ids)
        box = {n["name"]: n["box"] for n in out.get("names") or []}
        gaps = [validate.gap(box[a], box[b]) for a, b in (("Hammer", "Anvil"), ("Anvil", "Stirrup"), ("Hammer", "Stirrup"))] if len(box) == 3 else []
        say(len(gaps) == 3 and min(gaps) >= 7, "and each has its name, side by side on the free paper", (box, gaps, [n for n in R.notes if "small labels" in n]))
        r, names = out["routes"]["s2"], [n["name"] for n in out.get("names") or []]
        say(r["lens"] and len(r["names"]) == 3 and all(r["names"]), "in the step about them the magnifier's line goes where it crosses none of their names", dict(zip(names, map(bool, r["names"]))))
        wrong = []
        for key, r in out["routes"].items():
            other = [P for P in r["labels"] + [r["lens"]] + r["boxes"] if P]
            for i, own in enumerate(r["names"]):
                rest = other + [P for j, q in enumerate(r["names"]) if q and j != i for P in q]
                if own and (any(RO.line_gap(P, S) < 4.9 for P in own for S in rest) or any(RO.hits(a, b, out["names"][i]["box"], 5.9) for S in rest for a, b in zip(S, S[1:]))):
                    wrong.append((key, names[i]))
        say(not wrong, "and in no view does a line touch a name or its line", wrong)
    # a close-up too near to hold all that its caption speaks of: the message names the key and a value that helps
    near = copy.deepcopy(d)
    near.pop("names", None)
    near["steps"][2]["lens"] = {"look": ["hammer", "anvil", "stirrup"], "caption": "The hammer, anvil and stirrup"}
    R, _ = validate.validate(copy.deepcopy(near))
    w = [x for x in R.warnings if x.startswith("steps/2/lens/caption")]
    m = re.search(r'write "zoom": ([\d.]+) in this step', w[0]) if w else None
    say(m and "\"look\": [" not in w[0], "a close-up too near for its caption is told to write `zoom`", R.errors + R.warnings)
    if m:
        near["steps"][2]["lens"]["zoom"] = float(m.group(1))
        R, page = validate.validate(near)
        say(page and not [x for x in R.warnings if x.startswith("steps/2/lens")], "and with that value the warning is gone", R.errors + R.warnings)

    def alone(**change):
        P = [dict({"id": "a", "shapes": [{"type": "x", "name": "one", "move": {"by": "q"}}, {"type": "x", "name": "two", "move": {"by": "r"}}]}, **change), {"id": "b", "shapes": []}]
        return validate.Report(), {"space": "xyz", "parts": P}
    R, q = alone()
    MV.alone(R, q)
    R.errors = ["parts/0/move/by: no", "parts/0/shapes/0/type: no", "parts/1/move/by: no", "parts/0/name: no", "parts/2/name: no"]
    MV.said_of(R)
    say(R.errors == ["parts/0/shapes/0/move/by: no", "parts/0/shapes/0/type: no", "parts/0/shapes/1/move/by: no", "parts/0/name: no", "parts/1/name: no"], "what is wrong with one is said of the shape as written", R.errors)
    for change, words in (({"move": {"by": "q"}}, "to go with the `move` of the part"), ({}, "to carry 'b'")):
        R, q = alone(**change)
        if not change:
            q["parts"][1]["rides"] = "a"
        MV.alone(R, q)
        say(len(R.errors) == 1 and words in R.errors[0] and "Leave one shape without a `move`" in R.errors[0], "a part that nothing is left of, but that something needs, is refused, with the way out", R.errors)
    return failed


def four(d):
    """the starter of an organ with a body over another: three quantities in the one, a fourth in the other"""
    b = next(s for p in d["parts"] for s in p["shapes"] if s["type"] == "body")
    duct = next(s for p in d["parts"] for s in p["shapes"] if s["type"] == "body" and s is not b)
    Q = d.setdefault("motion", {}).setdefault("quantities", {})
    d["motion"].setdefault("play", {"seconds": 6})
    for i, q in enumerate(("one", "two", "three", "four")):
        Q[q] = {"type": "table", "of": "play", "points": [[0, 0.3], [0.4 + 0.1 * i, 0.8], [1, 0.3]]}
    big = b["limbs"][0]
    wide = lambda r, k: [[round(x * k, 3) for x in v] if isinstance(v, list) else round(v * k, 3) for v in r]
    h = b["hollows"][0]["limbs"]
    big["swells"] = {"by": "one", "radius": wide(big["radius"], 1.02)}
    for q, l in zip(("two", "three"), h * 2):
        if "swells" not in l:
            r = l["radius"] if isinstance(l["radius"], list) else [l["radius"]] * len(l["path"])
            l["swells"] = {"by": q, "radius": wide(r, 0.95)}
    if len(h) < 2:
        r = b["limbs"][0]["radius"]
        b["limbs"].append({"path": copy.deepcopy(big["path"]), "radius": copy.deepcopy(r), "swells": {"by": "three", "radius": wide(r, 1.01)}})
    l = duct["hollows"][0]["limbs"][0]
    r = l["radius"] if isinstance(l["radius"], list) else [l["radius"]] * len(l["path"])
    l["swells"] = {"by": "four", "radius": wide(r, 0.9)}
    duct["over"] = b["name"]
    return d


def swell_tests():
    """bodies that swell and squeeze: the lines of their labels, a squeeze that travels, the way fibres run, the face of a cut that hides what
    lies behind it; and how still a drawing stands as it is turned"""
    import body as BD
    import build
    import flicker
    import outline as OL
    import tempfile
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  swell: " + text + ("" if ok else ": %s" % (why,)))
    d = json.loads((HERE / "fixtures" / "stomach.json").read_text(encoding="utf-8"))
    shape = lambda d, name: next(s for p in d["parts"] for s in p["shapes"] if s.get("name") == name)

    # the squeeze that travels
    R, out = validate.validate(copy.deepcopy(d))
    say(out and not R.warnings, "a stomach with three layers of muscle, a cut face that hides, and a squeeze that runs along it builds without a word", R.errors + R.warnings)
    if not out:
        return failed
    S, w = BD.swollen(out, "stomach-wall", {"roll": 0.6})
    c = w.C[min(range(65), key=lambda i: abs(w.D[i] - 0.6 * w.long))]
    i = w.C.index(c)
    t = tuple(w.C[i + 1][k] - w.C[i - 1][k] for k in range(3))
    n = math.hypot(t[0], t[1])
    at = lambda r: (c[0] - t[1] / n * r, c[1] + t[0] / n * r, c[2])
    far = lambda p: math.dist(p, c)
    most = w.most[0] + (w.most[1] - w.most[0]) * 0.6
    room = w.foot(at(1.0))[3]
    say(abs(far(w.go(at(room))) / room - (1 - most)) < 0.03 and 0 < 2.6 - far(w.go(at(2.6))) < 0.45 * room * most, "where the ring is, the hollow is as much narrower as asked, and the outside goes in less", (far(w.go(at(room))), room, far(w.go(at(2.6)))))
    say(all(math.dist(w.go(w.go(at(r)), True), at(r)) < 0.02 for r in (0.3, 0.9, 1.6, 2.4)), "a place that the ring has moved is found again")
    ends = []
    for v in (0.0, 1.0):
        w.v = v
        ends.append(max(math.dist(w.go(at(r)), at(r)) for r in (0.5, 1.5)))
    say(ends == [0.0, 0.0], "at either end of its way it is not there", ends)

    # the lines of the labels: full, empty, squeezed
    steady, cam = BD.Steady(out), OL.Camera(out["view"]["center"], out["view"]["distance"], off=tuple(out["view"].get("offset") or (0, 0)))
    OL.set_orientation(out)
    F = OL.Frame(out)
    loose = [(l["part"], a) for l in out["labels"] for a in l["anchors"] + l["more"] if len(a) == 3 and l["part"] in steady.whole and not steady.ok(l["part"], OL.spot(F, a), cam)]
    say(not loose, "every point that a label's line may end at lies on its part full and empty", loose[:4])
    old = copy.deepcopy(d)
    next(l for l in old["labels"] if l["part"] == "meal")["anchors"] = [[4.0, 0.0, 0]]
    R, o2 = validate.validate(old)
    A = next(l for l in o2["labels"] if l["part"] == "meal")["anchors"]
    say(o2 and [5.525, 0.0, 90.0] not in A and all(steady.ok("meal", OL.spot(F, a), cam) for a in A), "one written for the full stomach alone is given up for others", A)
    N = next(n for n in out["names"] if n["name"] == "Blood vessels")["to"][0]
    say(any(len(a) == 4 and a[3] == "on stomach-wall" for a in N), "a vessel on the outer rim, which moves away whole, takes the end of its line along", N)

    # what is written wrongly
    def wrong(change, words):
        q = copy.deepcopy(d)
        change(q)
        R = validate.validate(q)[0]
        return [e for e in R.errors if words in e]
    cases = [("fibres of no way", lambda q: shape(q, "stomach-wall").update(fibres="up"), "fibres is"), ("fibres and a pattern", lambda q: shape(q, "stomach-wall").update(pattern="dots"), "another way"),
             ("a face that hides on a whole body", lambda q: shape(q, "mash").pop("cut") and shape(q, "mash").update(opaque=True), "opaque is true, on a body that is cut open"),
             ("a wave of a body that has none", lambda q: shape(q, "mash").update(wave="duodenum-pipe"), "no other body of that name has a `wave`"), ("a squeeze too tight", lambda q: shape(q, "stomach-wall")["wave"].update(squeeze=1.2), "0.05 to 0.95"),
             ("a wave beside the hollow", lambda q: shape(q, "stomach-wall")["wave"].update(path=[[9, 9, 0], [12, 9, 0], [14, 7, 0]]), "beside its hollow"), ("a wave that follows nothing", lambda q: shape(q, "stomach-wall")["wave"].update(by="nothing"), "nothing")]
    lost = [n for n, f, words in cases if not wrong(f, words)]
    say(not lost, "%d wrong ways to write them are named" % len(cases), lost)

    # the page runs, and stands still as it is turned: two surfaces in one place never show by turns
    with tempfile.TemporaryDirectory() as t:
        pages = [(n, pathlib.Path(t) / (n + ".html"), most) for n, most in (("electric-drill", 0.06), ("petrol-engine", 0.03))]
        for n, p, _ in pages:
            R, o = validate.validate(json.loads((ROOT / "examples" / (n + ".json")).read_text(encoding="utf-8")))
            p.write_text(build.assemble(o), encoding="utf-8")
        p = pathlib.Path(t) / "stomach.html"
        p.write_text(build.assemble(out), encoding="utf-8")
        import look
        stop = look.stops(p)
        say(not stop, "its page runs%s" % (" (no browser here: not opened)" if stop is None else ""), stop)
        p.write_text(build.assemble(out).replace("n = vec3(0.04, 0.0, 1.0);", "n = vec3(nothing, 0.0, 1.0);", 1), encoding="utf-8")
        bad = look.stops(p)
        say(stop is None or bad and "A shader of the page does not compile" in bad and "nothing" in bad, "a shader that does not compile, and leaves its pieces out without a word, is noticed", bad)
        for n, p, most in pages:
            V = flicker.views(p)
            say(V is None or flicker.mean(V) < most, "%s hardly flickers as it is turned%s" % (n, " (no browser answered: not measured)" if V is None else ""), V and "%.3f, and %.3f is the most" % (flicker.mean(V), most))
        # what a squeeze runs along keeps a whole face at every stage of its way, and what lies loose in it goes with the wall
        p = pathlib.Path(t) / "stomach.html"
        p.write_text(build.assemble(out), encoding="utf-8")
        V = flicker.ask(p, "SQUEEZE", json.dumps([{"by": "roll", "with": dict(busy=1, **q), "wall": "stomach-wall", "loose": "mash"} for q in ({}, {"empty": 0.9, "full": 0.1})] + [{"by": "slide", "with": {"eaten": 1}, "wall": "gullet-pipe"}]))
        none = " (no browser answered: not looked at)" if V is None else ""
        food, walls = [s for r in (V or [])[:2] for s in r], [s for r in V or [] for s in r]
        bad = [s for s in food if s["hidden"] > 0.04 or s["pieces"] != 1]
        say(not bad, "the food that a squeeze pinches is one piece, and nothing shows through it%s" % none, bad)
        bad = [s for s in food if 0.15 < s["v"] < 0.92 and s["apart"] is not None and s["apart"] > 0.15]
        say(not bad, "the food grows narrow where the wall does%s" % none, bad)
        bad = [s for s in walls if max(s["wall"][0], s.get("food", [0])[0]) > 0.001 or s["wall"][1] > 0.01]
        say(not bad, "a cut face stays in the plane of the cut, and no part of it folds over%s" % none, bad)
    # the build says where one flat side hides another
    import free as FR
    a = {"type": "solid", "form": "box", "material": "steel", "name": "one", "pieces": [{"k": "box", "h": [2, 2, 1]}], "places": [[1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]]}
    b = dict(a, material="brass", name="two", pieces=[{"k": "box", "h": [1, 1, 1]}])
    for deep, many in ((1, 1), (1.1, 0)):
        R = validate.Report()
        FR.same_flat(R, {"parts": [{"id": "p", "shapes": [a, dict(b, pieces=[{"k": "box", "h": [1, 1, deep]}])]}]}, 10)
        say(len(R.warnings) == many, "two flat sides in one plane, one over the other, are %s" % ("told" if many else "no matter when one stands out"), R.warnings)
    return failed


def pour_tests():
    """a tall thing with short flows, parts that come and go and a drink in it, whose file leaves to the build what it can: how it is laid
    out, what its close-ups and its labels show, and that every script can say its letters"""
    import flicker
    import build
    import lens as LN
    import moves as MV
    import outline as OL
    import shutil
    import subprocess
    import tempfile
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  pour: " + text + ("" if ok else ": %s" % (why,)))
    plain = json.loads((HERE / "fixtures" / "espresso.json").read_text(encoding="utf-8"))
    shape = lambda d, name: next(s for p in d["parts"] for s in p["shapes"] if s.get("name") == name)
    part = lambda d, k: next(p for p in d["parts"] if p["id"] == k)

    # what a script says goes to a file or a pipe in any letters
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        (t / "\u0131.json").write_text("{", encoding="utf-8")
        env, bad = dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0"), []
        for line in (["build.py", "\u0131.json"], ["validate.py", "\u0131.json"], ["look.py", "\u0131.html"], ["quotes.py", "\u0131.json"], ["measures.py", "\u0131"], ["start.py", "\u0131"]):
            got = subprocess.run([sys.executable, str(ROOT / "scripts" / line[0])] + line[1:], capture_output=True, cwd=t, env=env)
            if b"Traceback" in got.stderr or "\u0131" not in got.stdout.decode("utf-8", "replace"):
                bad.append((line[0], got.stderr[-200:]))
        say(not bad, "every script prints any letter into a pipe that is set to an old code page", bad)
    lost = [p.name for p in sorted((ROOT / "scripts").glob("*.py")) if "__main__" in p.read_text(encoding="utf-8") and "any_letter()" not in p.read_text(encoding="utf-8")]
    say(not lost, "and so does one that is added", lost)

    # standing or lying: by how large the thing is drawn
    R, out = validate.validate(copy.deepcopy(plain))
    fill = next((int(m.group(1)) for m in (re.search(r"fills (\d+)% of the stage", n) for n in R.notes) if m), 0)
    say(out and not R.warnings and out["orientation"] == "horizontal" and fill >= 80, "a tall machine that says nothing of it is laid out the way that fills the stage", (R.errors + R.warnings)[:2] or fill)
    if not out:
        return failed
    F, asked = validate.Framed, []

    def choose(first, other, d={"space": "xyz", "floats": True}, wrong=False):
        """the way that is taken when the first guess and the other way are drawn so large"""
        def stub(q, ask=None):
            asked.append(q.get("orientation"))
            R = validate.Report()
            if ask == "larger":
                return R, F("upright", "horizontal", first)
            if ask is not None and other <= ask:
                return R, F("horizontal", "upright", other)
            if wrong and q["orientation"] == "horizontal":
                R.errors = ["steps/0/lens: no"]
            return R, q
        kept, validate._validate = validate._validate, stub
        del asked[:]
        try:
            return validate.standing_or_lying(d)[1]
        finally:
            validate._validate = kept
    say(choose(1.0, 1.4) == {"space": "xyz", "orientation": "horizontal"} and choose(1.0, 1.05)["orientation"] == "upright" and choose(1.0, 1.05)["floats"], "the first guess stays unless the other way is clearly larger")
    say(choose(1.0, 1.4, wrong=True)["orientation"] == "upright", "and where the other way does not build")
    given = [choose(1.0, 1.4, d) == d and len(asked) == 1 for d in ({"space": "xyz", "orientation": "upright"}, {"parts": []}, {"space": "xyz", "parts": [{"shapes": [{"type": "contents"}]}]}, {"space": "xyz", "parts": [{"shapes": [{"type": "body"}]}]})]
    say(all(given), "what the file says, a file without places in space, a liquid that stands and a body of tissue are left as they are", given)

    # a liquid never lies on its side
    d = copy.deepcopy(plain)
    d["walls"] = {"in": [[13.3, 1.79], [16.6, 1.79]]}
    w = shape(d, "boiler-water")
    w.clear()
    w.update({"type": "contents", "name": "boiler-water", "wall": "in", "from": 13.31, "level": 16.0, "liquid": "water", "layer": "case"})
    E = validate.validate(dict(copy.deepcopy(d), orientation="horizontal"))[0].errors
    say(E and "lie on its side" in E[0], "a liquid in a vessel that is laid down is refused", E[:2])
    jar = json.loads((ROOT / "examples" / "kettle.json").read_text(encoding="utf-8"))
    E = validate.validate(dict(jar, orientation="horizontal"))[0].errors
    say(any("lie on its side" in e for e in E), "also in a machine described round its axis", E[:2])

    # a short flow shows; a long one is drawn as ever
    peak = lambda L, ray=False: max(OL.flow_ends(L * i / 200, 0, L, ray) for i in range(201))
    sm = lambda x: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, x)))
    long_ = max(abs(OL.flow_ends(L * i / 50, 0, L) - sm(L * i / 50 / 2) * sm((L - L * i / 50) / 2.5)) for L in (7, 12, 40) for i in range(51))
    say(min(peak(L, ray) for L in (0.5, 1.7, 3, 4.5) for ray in (False, True)) > 0.99 and long_ < 1e-9, "a flow shows in full however short its way is, and fades in and out over as much of a long one as before", (peak(1.7), long_))
    if shutil.which("node"):
        js = lambda f, r: re.search(r, (ROOT / "assets" / "runtime" / f).read_text(encoding="utf-8"), re.M).group(0)
        code = "const clamp = (x, a, b) => Math.max(a, Math.min(b, x));" + js("base.js", r"^const smooth = .*$") + js("player-2.js", r"^function flowEnds\(.*$") + "console.log(JSON.stringify([[1.7, false], [4, true], [5, false], [20, false]].map(([L, ray]) => Array.from({length:21}, (_, i) => flowEnds(L*i/20, 0, L, ray)))));"
        got = json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True).stdout or "[]")
        want = [[OL.flow_ends(L * i / 20, 0, L, ray) for i in range(21)] for L, ray in ((1.7, False), (4, True), (5, False), (20, False))]
        say(got and max(abs(a - b) for g, w in zip(got, want) for a, b in zip(g, w)) < 1e-9, "the page fades it as the build counts it", got)

    # a flow through a solid, in the big drawing and in the close-ups
    marks = [[m["kind"] for m in s["lens"].get("marks") or []] for s in out["steps"]]
    say("liquid" in marks[3] and "liquid" in marks[4], "a close-up that names shapes shows the stream that runs through them", marks)
    d = copy.deepcopy(plain)
    shape(d, "coffee-cake").pop("cut")
    told = lambda R: [n for n in R.notes if "is not seen there" in n and "'coffee-cake'" in n]
    say(len(told(validate.validate(d)[0])) == 1 and not told(R), "a stream that a whole solid hides is told, one that runs over a cut face is not", told(R))

    # a lead belongs to what stands at its end
    d = copy.deepcopy(plain)
    shape(d, "wand").update({"form": "tube", "path": [[-1.9, 14.1, -3.5], [-1.86, 11, -3.5], [-1.8, 6.6, -3.5]]})
    for k in ("from", "to"):
        shape(d, "wand").pop(k)
    shape(d, "heater-leg")["path"][1][1] = 17.3
    W = [w for w in validate.validate(d)[0].warnings if " leaves " in w]
    say(len(W) == 1 and "'heater-leg' leaves 'heating-coil'" in W[0], "a tube is held against what stands at its ends, not at a place that only has like numbers", W)

    # what does not show at a step does not show in its close-up; what a skin covers has a pale label without a line
    say([MV.unseen({**plain, "motion": out["motion"], "parts": plain["parts"]}, {"sweep": {"of": "play", "from": a, "to": b}}, 3) for a, b in ((0.25, 0.33), (0.76, 0.9))] == [["stream", "brew", "crema", "bubbles"], ["stream"]], "the build knows which parts do not show at any moment of a step")
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t) / "espresso.html"
        p.write_text(build.assemble(out), encoding="utf-8")
        V = flicker.ask(p, "SHOWN", "[[4, 0.3], [6, 0.8], [6, 0.71], [5, 0.5]]")
    none = " (no browser answered: not looked at)" if V is None else ""
    if V:
        a, b, c, e = V["close"]
        say("bubbles" not in a and "stream" not in a and "puck" in a, "a close-up leaves out what the big drawing does not show at that moment", a)
        say("stream" in e and not any("bubbles" in q and q["bubbles"] > 0.6 for q in (c,)), "and shows it when it does, as much of it", (c, e))
        hidden = {k for k, v in V["shut"].items() if v["pale"] and not v["line"]}
        say(hidden == {"tank", "pump", "boiler", "thermostat", "puck"} and V["shut"]["group"] == {"pale": False, "line": True}, "with the cutaway shut the labels of what is inside are pale and have no line", V["shut"])
        say(not any(v["pale"] for v in V["open"].values()), "and with it open none is", V["open"])
    else:
        say(True, "what the page shows" + none)

    # a dark drink stays dark where it is cut
    js = (ROOT / "assets" / "runtime" / "player-1.js").read_text(encoding="utf-8")
    roles = dict(re.findall(r"^  '?([\w-]+)'?:(\{c:'#.*?\}),?(?: *//.*)?$", js[js.index("const ROLES"):js.index("the subject's frame")], re.M))
    say(set(validate.ROLES) == set(roles), "every role that a file may name has a look on the page", set(validate.ROLES) ^ set(roles))
    light = lambda c: sum(int(c[i:i + 2], 16) for i in (1, 3, 5)) / 765
    dark = [light(re.search(r"cap:'(#\w+)'", roles[k]).group(1)) for k in ("coffee", "coffee-grounds")]
    say(max(dark) < 0.35 and "`coffee-grounds`" in (ROOT / "reference" / "spec.md").read_text(encoding="utf-8"), "coffee and what it is made from are dark on a cut face, and the guide names them", dark)
    return failed


def main():
    from concurrent.futures import ProcessPoolExecutor
    failed, seen, t0 = 0, {}, time.time()
    names = ["=" + p.stem for p in sorted((ROOT / "examples").glob("*.json"))] + [p.stem for p in sorted((HERE / "cases").glob("*.json"))]
    with ProcessPoolExecutor(min(8, os.cpu_count() or 2)) as ex:
        # the examples first, each built once, and some cases to fill the wait; then the longer tests, which look at those
        # same pages, side by side with the other cases
        n = sum(x.startswith("=") for x in names) + 40
        lines, bare = [ex.submit(one, x) for x in names[:n]], [ex.submit(build_one, (x, {"names": None})) for x in NAMED]
        ready = dict([(x[1:] + "{}", r.result()[3]) for x, r in zip(names, lines) if x.startswith("=")] + [r.result() for r in bare])
        longer = [ex.submit(aside, (t, ready)) for t in ("field_tests", "language_tests", "outside_tests", "trunk_tests", "word_tests", "link_tests", "rod_tests", "face_tests", "height_tests", "starter_tests", "quote_tests", "firm_tests", "name_tests", "lens_gate_tests", "window_tests", "line_tests", "through_tests", "runtime_checks", "mech_tests", "driver_tests", "turning_tests", "change_tests", "follow_tests", "steam_tests", "closeup_tests", "surround_tests", "hidden_tests", "system_tests", "still_tests", "tissue_tests", "body_tests", "free_tests", "flesh_tests", "forms_tests", "face_and_draft_tests", "position_tests", "level_tests", "cut_tests", "arrow_tests", "cause_tests", "measure_tests", "place_tests", "chain_tests", "rolling_tests", "source_tests", "swell_tests", "seen_tests", "pour_tests", "sandbox_tests", "small_tests")]
        lines += [ex.submit(one, x) for x in names[n:]]
        for line, bad, sets, _ in (r.result() for r in lines):
            print(line, flush=True)
            failed += bad
            for k, v in sets.items():
                seen.setdefault(k, v)
        n_checks = len(names)
        failed += spec_coverage(seen)
        for t in longer:
            text, bad = t.result()
            print(text, end="", flush=True)
            failed += bad
    sys.path.insert(0, str(HERE))
    import lens_calibration as LC
    agree, n, wrong = LC.run()
    ok = agree >= 57 and n == 61
    print(("PASS" if ok else "FAIL") + "  lens calibration: the gate agrees with the labels on %d of %d close-ups (57 expected)%s" % (agree, n, "" if ok else ": " + "; ".join(wrong[:4])))
    failed += not ok
    print("%s in %.2f s (%d examples and cases)" % ("all cases pass" if not failed else "%d case(s) failed" % failed, time.time() - t0, n_checks))
    return 1 if failed else 0


def runtime_checks():
    """what can be checked of the page without a browser: the check banner is for the author only, every prop of the
    list is drawn by the runtime, and the cut is turned to run along a pipe that grows out of a wall"""
    import scenes
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  " + what)
        return not ok
    rt = ROOT / "assets" / "runtime"
    js = (rt / "player-3.js").read_text(encoding="utf-8")
    shown = re.search(r"function showBanner\(.*?\n\}", js, re.S).group(0)
    self_ = re.search(r"function selfCheck\(.*?\n\}", js, re.S).group(0)
    bad += say("!CHECKING) return" in shown and "if (!CHECKING" in self_, "page: the layout check runs and shows only with #check in the address")
    rect = re.search(r"function blockRects\(.*", js).group(0)
    bad += say("designRect" in rect and "getBoundingClientRect()/" not in js, "page: gaps are measured in design pixels, whatever size the page is shown at")
    p2 = (rt / "player-2.js").read_text(encoding="utf-8")
    cut_ = re.search(r"^function cutAway\(.*", p2, re.M).group(0)
    bad += say("clippingPlanes" in cut_ and "if (!CUT_WALLS) return" in cut_ and "MECH || DATA.extent || " in p2 and "s.type === 'plate' && s.clip" in p2, "page: what the cut has taken away hides nothing, in a boxy machine and beside turned parts (else a cut wall takes the label lines behind it)")
    # up close: tests/parity-harness.html turns and moves the real page; here only that nothing goes round the two rules
    turn = re.search(r"function turnTo\(.*?\n\}", p2, re.S).group(0)
    bad += say(turn.count("viewDist(") == 1 and "ZM.home ? ZM.dist : viewDist(az, el)" in (rt / "player-1.js").read_text(encoding="utf-8"), "page: up close the distance is the turn's own, not the page's, which depends on the side shown")
    move = re.search(r"function moveTo\(.*?\n\}", p2, re.S).group(0)
    bad += say(len(re.findall(r"ZM\.t[xy] = ", p2)) == len(re.findall(r"ZM\.t[xy] = ", move)) + 2, "page: the enlarged view is moved in one place only, which keeps the machine in sight")
    # the examples in the text are the real thing: the fixtures are built from them
    spec = (ROOT / "reference" / "spec.md").read_text(encoding="utf-8")
    shown = lambda head: json.loads(re.search(r"```json\n(.*?)```", spec[spec.index(head):], re.S).group(1))
    kept = lambda n: json.loads((HERE / "fixtures" / (n + ".json")).read_text(encoding="utf-8"))
    a, b = shown("## Machines that are not round"), kept("door-chime")
    bad += say(a["cut"] == b["cut"] and a["parts"][0] == b["parts"][0], "spec: the box-shaped case in the text is the one that builds (tests/fixtures/door-chime.json)")
    a, b = shown("### A second example"), kept("steam-both-sides")
    bad += say(all(b[k] == v for k, v in a.items()), "spec: the steam engine in the text is the one that builds (tests/fixtures/steam-both-sides.json)")
    props = "".join((rt / f).read_text(encoding="utf-8") for f in ("props.js", "props-book.js", "props-states.js", "props-body.js", "strips.js"))
    missing = [k for k in scenes.PROPS if not re.search(r"\b%s\(P" % k, props)]
    bad += say(not missing, "props: all %d props of the list are drawn by the runtime%s" % (len(scenes.PROPS), " (missing: %s)" % ", ".join(missing) if missing else ""))
    sets = [k for k in scenes.SETS if not re.search(r"\b%s:\{" % k, props)]
    bad += say(not sets, "props: all %d settings are drawn by the runtime%s" % (len(scenes.SETS), " (missing: %s)" % ", ".join(sets) if sets else ""))
    import build
    seen, twice = {}, []
    for f in build.RUNTIME_FILES:       # all runtime files share one scope: a name declared twice stops every page
        t = (rt / f).read_text(encoding="utf-8")
        for m in re.finditer(r"^(?:const|let|class|function) +(\w+)|^(?:const|let) [^;\n]*?, (\w+) = ", t, re.M):
            k = m.group(1) or m.group(2)
            twice += [k] if k in seen else []
            seen[k] = f
        for m in re.finditer(r"^(?:const|let) (\w+ = [^,;(\[{]+(?:, \w+ = [^,;(\[{]+)+);", t, re.M):
            for k in re.findall(r"(\w+) = ", m.group(1))[1:]:
                twice += [k] if seen.get(k, f) != f else []
                seen[k] = f
    bad += say(not twice, "page: no name is declared twice in the runtime%s" % (" (%s)" % ", ".join(twice) if twice else ""))
    R, out = validate.validate(json.loads((HERE / "fixtures" / "round-pump.json").read_text(encoding="utf-8")))
    bad += say(out is not None and out["cut"]["layers"]["case"][0] == -90, "cut: the pump's wedge runs along its outlet, so both are cut together")
    return bad


def texts(out, key):
    """the box of every text on the page in one view"""
    k = None if key == "open" else "off" if key == "off" else int(key[1:])
    rects = [r for n, r in validate.page_blocks(out, k).items() if n != "the magnifier" and "of the page" not in n]
    for l in out["labels"]:
        S = validate.slots_of(out)[l["slot"]]
        t = next(p.get("name", "") for p in out["parts"] if p["id"] == l["part"]) + ". " + l["text"]
        ls = validate.wrapped(t, S["w"] * 0.985, 13.5)
        w = max(validate.text_width(x, 13.5) for x in ls)
        x = S["x"] + S["w"] - w if S["side"] == "L" else S["x"]
        rects.append([x, S["y"], x + w, S["y"] + len(ls) * 17.955])
    return rects


def line_tests():
    """no line of the page touches a text: a reported case, a page where a straight leader would cross a label,
    and a table of small layouts; measured here point by point, not with the router's own arithmetic"""
    import math
    import route as RO
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  lines: " + what)
        return not ok

    def nearest(P, rects):
        """the smallest distance from any point of the line to any text"""
        g = 1e9
        for a, b in zip(P, P[1:]):
            n = max(2, int(math.dist(a, b)))
            for i in range(n + 1):
                x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                for r in rects:
                    g = min(g, math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3])))
        return g

    def check_page(out):
        worst = 1e9
        for key, r in out["routes"].items():
            own = [validate.page_blocks(out)["the side box %d" % (out["boxes"].index(b) + 1)] for b in out.get("boxes") or [] if b.get("part")]
            for P in [P for P in r["labels"] + [r["lens"]] if P]:
                worst = min(worst, nearest(P, texts(out, key)))
            for P, o in zip(r["boxes"], own):
                if P:
                    worst = min(worst, nearest(P, [q for q in texts(out, key) if q != o]))
        return worst
    load = lambda n: json.loads((ROOT / "examples" / (n + ".json")).read_text(encoding="utf-8"))
    out = built("blender")
    validate.OL.set_orientation(out)
    step = out["routes"]["s0"]
    F = validate.OL.Frame(out)
    v = out["view"]
    cam = validate.OL.Camera(v["center"], v["distance"], off=v.get("offset", (0, 0)))
    spot = cam.project([validate.OL.loc(*F.point(out["steps"][0]["lens"]["spot"]))])[0]
    old = [RO.go((1140, 312), RO.unit((1140, 312), (630, 470)), 100), (630, 470)]       # as in the reported case
    bad += say(nearest(old, texts(out, "s0")) == 0 and step["lens"] and nearest(step["lens"], texts(out, "s0")) >= 6,
               "the blender's motor step: the magnifier's line keeps clear of the 'Coupling' label it used to cross (%.1f px)" % (nearest(step["lens"], texts(out, "s0")) if step["lens"] else -1))
    # a close-up whose own step shuts the cut again: in the open view its line goes to what the cut has left of the thing, or nowhere
    for n, i in (("heart", 5), ("eye", 1)):
        o = built(n)
        validate.OL.set_orientation(o)
        F, v, L, end = validate.OL.Frame(o), o["view"], o["steps"][i]["lens"], o["routes"]["o%d" % i]["lens"]
        cam_ = validate.OL.Camera(v["center"], v["distance"], off=v.get("offset", (0, 0)))
        at_ = lambda a: cam_.project([validate.OL.loc(*F.point(a))])[0]
        w = o["cut"]["layers"][next(iter(o["steps"][i]["cut"]))]
        left = [a for a in L["points"] + [a for l in o["labels"] if l["part"] in o["steps"][i]["zone"] for a in l["anchors"]] if not w[0] < a[2] < w[1]]
        ok = w[0] < L["spot"][2] < w[1] and L.get("away") and (end is None or math.dist(end[-1], at_(L["spot"])) > 5 and any(math.dist(end[-1], at_(a)) < 1 for a in left))
        bad += say(ok, "%s, after step %d: the magnifier's line does not lead to a place that the open cut has taken away" % (n, i + 1))
    # the page's own code, without a page: once the reader lets go of a step, the lines are laid again, on the plain cut at rest
    import shutil
    import subprocess
    import tempfile
    if not shutil.which("node"):
        print("PASS  lines: letting go of a step was not run (no node here)")
    else:
        for n in ("heart", "eye", "jet-engine", "ducted-fan", "blender"):
            with tempfile.TemporaryDirectory() as t:
                p = pathlib.Path(t) / "built.json"
                p.write_text(json.dumps(built(n)), encoding="utf-8")
                got = subprocess.run(["node", str(HERE / "running.mjs"), "leave", str(p)], capture_output=True, text=True, encoding="utf-8")
            runs = json.loads(got.stdout) if got.returncode == 0 else []
            bad += say(len(runs) == 2 * len(built(n)["steps"]) and all(rest and times == 1 for rest, times in runs), "%s: letting go of any step lays the lines once more, when the cut has come to rest%s" % (n, "" if runs else " (%s)" % got.stderr[-300:]))
    gate = {"rects": texts(out, "s0"), "circle": (1140.0, 312.0, 100.0)}
    none = {"labels": [], "lens": None, "boxes": []}
    crossing = [[(400, 580), (500, 600)], [(400, 600), (500, 580)]]
    bad += say(any("text" in p for p in validate.line_problems(dict(none, lens=old), gate)) and any("touches" in p for p in validate.line_problems(dict(none, labels=crossing), {"rects": [], "circle": None}))
               and not validate.line_problems(step, gate, ()), "the build's own check refuses that old line and two crossing lines, and passes the new ones")
    for n in ("blender", "kettle", "jet-engine", "water-pump", "hair-dryer", "ducted-fan", "petrol-engine", "submarine", "electric-drill", "vacuum-cleaner"):
        o = built(n)
        validate.OL.set_orientation(o)
        w = check_page(o)
        bad += say(w >= 5.9, "%s: every line in every plain view is %.1f px or more from all text" % (n, w))
    # a made-up page with real texts in real places: a straight leader from the text on the right to a part at the lower
    # left would run across the text below the drawing
    base = [r for n, r in validate.page_blocks(load("water-pump")).items() if n != "the magnifier" and "of the page" not in n]
    right, below, circle = (1060, 456, 1215, 492), (772, 534, 945, 588), (1140.0, 312.0, 100.0)
    world = {"rects": base + [right, below], "circle": circle}
    jobs = [{"starts": RO.text_starts("R", right, 0, 2), "ends": [{"p": (640, 590), "k": 0}]}, {"starts": RO.text_starts("B", below, 817, 3), "ends": [{"p": (880, 486), "k": 0}]}]
    lens = {"lens": circle, "starts": RO.rim_starts(circle), "ends": [{"p": (600, 250), "k": 0}]}
    got = RO.page(jobs, lens, [], world)
    P, all3 = got["labels"][0], [q for q in got["labels"] + [got["lens"]] if q]
    ok = len(all3) == 3 and len(P) == 3 and nearest([jobs[0]["starts"][0]["p"], (640, 590)], [below]) == 0 and min(nearest(q, world["rects"]) for q in all3) >= 6 and min(RO.line_gap(all3[i], all3[j]) for i in range(3) for j in range(i)) >= 5
    bad += say(ok, "where a straight leader would cross a label, the line bends round it (%s)" % ([[round(v) for v in q] for q in P] if P else "dropped"))
    # small layouts: one text in the way of a level line; the way round is one 45 degree leg and one level or upright leg
    w = {"rects": [(300, 90, 460, 150)], "circle": None}
    L = {"starts": [{"p": (600, 120), "n": (-1, 0), "k": 0}], "ends": [{"p": (260, 180), "k": 0}]}
    got = RO.solve([L], w)[0][0]
    ang = [round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))) % 45 for a, b in zip(got, got[1:])] if got else [1]
    bad += say(bool(got) and len(got) in (3, 4) and not any(ang) and nearest(got, w["rects"]) >= 6, "a bent line keeps to level, upright and 45 degree legs")
    w = {"rects": [(300, 90, 460, 150)], "circle": None}
    L["ends"] = [{"p": (260, 260), "k": 0}]
    got = RO.solve([L], w)[0][0]
    bad += say(got is not None and len(got) == 2, "a line that can run straight runs straight")
    A = {"starts": [{"p": (100, 100), "n": (1, 0), "k": 0}], "ends": [{"p": (400, 300), "k": 0}]}
    B = {"starts": [{"p": (100, 300), "n": (1, 0), "k": 0}], "ends": [{"p": (400, 100), "k": 0}]}
    two = RO.solve([A, B], {"rects": [], "circle": None})[0]
    bad += say(all(two) and RO.line_gap(*two) >= 5 or two.count(None) == 1, "two lines that would cross do not")
    return bad


def mech_tests():
    """the engine moves as a real one does: measured here from the poses, not with the formulas that make them"""
    engine = built("petrol-engine")
    import math
    import mech as MX
    import solids as SO
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  engine: " + what)
        return not ok
    d = json.loads((ROOT / "examples" / "petrol-engine.json").read_text(encoding="utf-8"))
    m = MX.Mech(d)
    k = m.links["piston"]
    all_ = range(0, 720)
    err, tops = 0.0, []
    for th in all_:
        rod, web, pis = m.pose("piston.rod", th), m.pose("spool crank", th), m.pose("piston", th)
        pin = MX.at(web, (0, 0, k["throw"]))            # the crankpin, on the crank
        gud = MX.at(pis, (0, 0, 0))                     # the gudgeon pin, in the piston
        err = max(err, math.dist(pin, MX.at(rod, (0, 0, 0))), math.dist(gud, MX.at(rod, (0, 0, k["rod"]))), abs(math.dist(pin, gud) - k["rod"]), math.hypot(gud[0], gud[2]))
        tops.append(gud[1])
    bad += say(err < 1e-9, "the rod keeps its length and both its pins at every degree, and the piston stays in line (largest error %.1e)" % err)
    hi, lo = [i for i in all_ if tops[i] > max(tops) - 1e-9], [i for i in all_ if tops[i] < min(tops) + 1e-9]
    bad += say(hi == [0, 360] and lo == [180, 540] and abs(max(tops) - min(tops) - 2 * k["throw"]) < 1e-9, "the piston is at the top at 0 and 360, at the bottom at 180 and 540, two throws apart")
    first = tops.index(next(v for v in tops if v < (max(tops) + min(tops)) / 2))
    bad += say(first < 90, "it passes the middle before the crank is a quarter round (%d degrees), as a real rod makes it" % first)
    # valves: how far each stands open, from where its body is
    open_ = {v: [abs(MX.at(m.pose(v, th), (0, 0, 0))[1] - MX.at(m.pose(v, 300), (0, 0, 0))[1]) for th in all_] for v in ("inlet", "exhaust")}
    lift = {v: max(o) for v, o in open_.items()}
    wide = {v: [th for th in all_ if open_[v][th] > 0.5 * lift[v]] for v in open_}
    shut = [th for th in all_ if open_["inlet"][th] < 1e-9 and open_["exhaust"][th] < 1e-9]
    bad += say(all(0 <= t <= 180 for t in wide["inlet"]) and len(wide["inlet"]) > 90, "suck: the inlet valve is more than half open from %d to %d degrees" % (wide["inlet"][0], wide["inlet"][-1]))
    bad += say(all(540 <= t <= 720 for t in wide["exhaust"]) and len(wide["exhaust"]) > 90, "blow: the exhaust valve is more than half open from %d to %d degrees" % (wide["exhaust"][0], wide["exhaust"][-1]))
    bad += say(set(range(225, 496)) <= set(shut), "squeeze and bang: both valves are shut from %d to %d degrees" % (min(shut), max(shut)))
    sp, fire = d["cycle"]["spark"], next(s for p in d["parts"] for s in p["shapes"] if s["type"] == "charge")["states"]
    q = d["motion"]["quantities"]["sparks"]["points"]
    flash = [th for th in all_ if MX.table(q, th, 720) > 0.5]
    bad += say(330 <= sp < 360 and sp - 2 <= flash[0] <= sp + 5 and flash[-1] < 375 and sp <= min(s[0] for s in fire if s[1] == "fire") < 380, "the spark comes at %d degrees, just before the top, and the gas burns after it" % sp)
    # the camshafts: half the crank's speed, and with it, as a chain turns them
    ang = lambda key, th: math.degrees(math.atan2(*(lambda a, b: (a[0] - b[0], a[1] - b[1]))(MX.at(m.pose(key, th), (0, 0, 1)), MX.at(m.pose(key, th), (0, 0, 0)))))
    turned = lambda key: sum((ang(key, th + 1) - ang(key, th) + 180) % 360 - 180 for th in all_) / 720
    r = [turned("spool " + s) for s in ("crank", "cam-in", "cam-out")]
    bad += say(abs(r[1] / r[0] - 0.5) < 1e-9 and abs(r[1] - r[2]) < 1e-9 and abs(abs(r[0]) - 1) < 1e-9, "the camshafts turn at half the crank's speed, both the way the crank turns")
    # cam and roller: never apart, never into each other
    gap = []
    for v in ("inlet", "exhaust"):
        c = next(s for p in d["parts"] for s in p["shapes"] if s["type"] == "cam" and s["link"] == v)
        cam, ro = "spool " + m.links[v]["cam"], m.links[v]["roller"]
        ring = MX.rim_of(m, c, 720)
        for th in range(0, 720, 4):
            o = MX.back(m.pose(cam, th), MX.at(m.pose(v, th), (0, m.roller_s(v), 0)))
            gap.append(min(SO.seg_d(o[0], o[2], a, b) for a, b in zip(ring, ring[1:] + ring[:1])) - ro)
    bad += say(max(abs(g) for g in gap) < 0.004, "each cam touches its roller all the way round (off by at most %.4f)" % max(abs(g) for g in gap))
    # the chain: closed and evenly linked, round all three wheels, their teeth between its links when the page opens
    c, run = m.links["timing"], MX.run_of(m, m.links["timing"])
    L, F = run["links"], m.pose("about crank")
    mids = [(MX.back(F, m.pose("spool " + w)[1]), z * c["module"] / 2) for w, z in zip(MX.wheels(c), c["teeth"])]

    def along(a, b):        # from link to link along the chain: straight, or round the wheel on which both lie (its fewer teeth make the straight way shorter)
        s = math.dist(a, b)
        r = next((r for o, r in mids if all(abs(math.hypot(q[0] - o[0], q[1] - o[2]) - r) < 0.01 * r for q in (a, b))), None)
        return 2 * r * math.asin(s / 2 / r) if r else s
    step = [along(a, b) for a, b in zip(L, L[1:] + L[:1])]
    bad += say(max(step) - min(step) < 0.01 * max(step) and abs(max(step) / (math.pi * c["module"]) - 1) < 0.02 and min(run["wrap"]) > 90, "the chain is closed, its %d links are alike, and it lies at least %d degrees round each wheel" % (len(L), min(run["wrap"])))
    worst = 9.0
    for i, w in enumerate(MX.wheels(c)):
        rim = MX.rim_of(m, {"type": "gear", "link": "timing", "end": w})
        W, rp, z = m.pose("spool " + w), c["teeth"][i] * c["module"] / 2, c["teeth"][i]
        tips = [math.atan2(*[(a + b) / 2 for a, b in zip(rim[j], rim[j + 1])]) for j in range(2, len(rim), 6)]
        for q in L:
            q = MX.back(W, MX.at(F, (q[0], 0, q[1])))
            if abs(math.hypot(q[0], q[2]) - rp) < 0.01 * rp:
                worst = min(worst, min(abs((t - math.atan2(q[0], q[2])) / (2 * math.pi) * z - round((t - math.atan2(q[0], q[2])) / (2 * math.pi)) * z) for t in tips))
    bad += say(worst > 0.4, "every link on a wheel lies between two teeth (at least %.2f of a tooth from each)" % worst)
    page = next(s for p in engine["parts"] for s in p["shapes"] if s.get("runs"))
    R_ = page["runs"]["runs"]
    bad += say(abs(2 * math.pi * R_["r"] * R_["count"] / sum(math.dist(a, b) for a, b in zip(L, L[1:] + L[:1])) - c["teeth"][0]) < 0.05 and engine["links"]["timing-cam-in"] == engine["links"]["timing-cam-out"] | {"to": "cam-in"}, "one turn of the crank draws as many links along as its wheel has teeth")
    # gears: teeth between teeth
    d = json.loads((ROOT / "examples" / "electric-drill.json").read_text(encoding="utf-8"))
    engine_m, m = m, MX.Mech(d)
    g = [next(s for p in d["parts"] for s in p["shapes"] if s["type"] == "gear" and s["end"] == e) for e in ("from", "to")]
    x = m.links["reduction"]
    rims = [MX.rim_of(m, s) for s in g]
    worst, near = 0.0, 9.0
    for th in range(0, 72, 1):
        A, B = m.pose("spool " + x["from"], th), m.pose("spool " + x["to"], th)
        P = [(lambda q: (q[0], q[2]))(MX.back(A, MX.at(B, (u, 0, w)))) for u, w in rims[1]]
        for u in P:
            ed = min(SO.seg_d(u[0], u[1], a, b) for a, b in zip(rims[0], rims[0][1:] + rims[0][:1])) if math.hypot(*u) < x["module"] * x["teeth"][0] / 2 * 1.2 else 9
            near = min(near, ed)
            if ed < 9 and SO.poly_in(rims[0], u[0], u[1]):
                worst = max(worst, ed)
    bad += say(worst < 0.2 * x["module"] and near < 0.3 * x["module"], "the drill's gears mesh: teeth overlap by at most %.4f and come within %.4f" % (worst, near))
    wheel, m = [[round(v, 5) for v in q_] for q_ in MX.rim_of(m, g[1])[::12]], engine_m
    d = json.loads((ROOT / "examples" / "petrol-engine.json").read_text(encoding="utf-8"))
    # the rules for subjects that would have to be faked, by title
    no = ["V8 engine", "Four-cylinder petrol engine", "An engine with four cylinders", "Radial engine", "Conveyor belt", "Gearbox", "Differential", "Alarm clock", "Pocket watch", "Car", "How a racing car works", "City bus", "Steam locomotive", "Bicycle", "Chainsaw", "Wankel engine"]
    yes = ["V-2 rocket engine", "Turbofan jet engine", "The cooling fan of a car", "Water pump", "Clock radio", "Car vacuum cleaner", "Reduction gearbox", "Block heater"]
    names = {"How a vacuum cleaner works": "vacuum cleaner", "How does an electric drill work?": "electric drill", "Inside a submarine": "submarine", "The cooling fan of a car": "cooling fan", "How an engine with four cylinders works": "engine", "Kettle": "kettle"}
    bad += say(all(MX.heads(t) == n for t, n in names.items()), "a title is read for the machine it names (%s)" % ", ".join(MX.heads(t) for t in names))
    refused = lambda t: (lambda R: (MX.scope(R, {"meta": {"title": t}}), bool(R.errors))[1])(validate.Report())
    wrong = [t for t in no if not refused(t)] + [t for t in yes if refused(t)]
    bad += say(not wrong, "scope: %d titles that cannot be drawn truthfully are refused, %d that only sound like them are not%s" % (len(no), len(yes), "" if not wrong else " (wrong: %s)" % ", ".join(wrong)))
    # the page moves by its own copy of these laws: tests/parity-harness.html compares it with this file
    keys = ["piston", "piston.rod", "inlet", "exhaust", "spool crank", "spool cam-in", "spool cam-out"]
    want = {"example": "petrol-engine", "poses": {k_: {str(th): [round(v, 6) for M, t in [m.pose(k_, th)] for r_ in M for v in r_] + [round(v, 6) for v in m.pose(k_, th)[1]] for th in range(0, 720, 45)} for k_ in keys},
            "rims": {"cam inlet": [[round(v, 5) for v in q_] for q_ in MX.rim_of(m, next(s for p in d["parts"] for s in p["shapes"] if s.get("name") == "inletCam"), 180)[::12]]}, "gear": {"example": "electric-drill", "link": "reduction", "to": wheel}}
    kept = HERE / "fixtures" / "engine-poses.json"
    if "--fixtures" in sys.argv:
        kept.write_text(json.dumps(want) + "\n", encoding="utf-8", newline="\n")
    bad += say(kept.exists() and json.loads(kept.read_text(encoding="utf-8")) == want, "tests/fixtures/engine-poses.json, by which the page is checked, is what the build works out today (else: run with --fixtures)")
    n = sum(1 for r in engine["routes"].values() for P in r["labels"] if P)
    bad += say(n >= 6 * 7, "nearly every label keeps its line in every view (%d lines in %d views)" % (n, len(engine["routes"])))
    return bad


def driver_tests():
    """every moving part has a driver: a drive that is hidden is told and reaches its shafts, and what turns by itself among
    solids has a source"""
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  drivers: " + text + ("" if ok else ": %s" % (why,)))
    load = lambda: json.loads((ROOT / "examples" / "petrol-engine.json").read_text(encoding="utf-8"))
    quiet = lambda R: not R.errors and not R.warnings

    def hidden(told, reaches=True):       # the two camshafts joined by gears, the drive from the crank behind a plain case
        d = load()
        P = {p["id"]: p for p in d["parts"]}
        d["links"].pop("timing")
        d["links"].update(timing={"type": "timing", "from": "crank", "to": "cam-in", "ratio": 0.5, "behind": "chain"}, camgears={"type": "gears", "from": "cam-in", "to": "cam-out", "teeth": [22, 22], "module": round((d["axes"]["cam-in"]["at"][0] + d["axes"]["cam-out"]["at"][0]) / 22, 5)})
        P["cams"]["shapes"] += [{"type": "gear", "link": "camgears", "end": e, "s": 1.5, "thickness": 0.4, "material": "drum-dark"} for e in ("from", "to")]
        P["chain"].update(name="Timing case", shapes=[{"type": "plate", "name": "plain-case", "plane": "cross", "about": "middle", "s": 4.5, "thickness": 0.5, "material": "casing", "outline": [[-3, 25], [3, 25], [2, 4 if reaches else 14], [-2, 4 if reaches else 14]]}])
        d["systems"][1]["parts"].remove("chain")
        gone = {"links", "crankSprocket", "inletSprocket", "exhaustSprocket"}
        for st in d["steps"]:
            st["lens"]["show"] = [q for q in st["lens"]["show"] if q["use"] not in gone]
        d["labels"] = [q for q in d["labels"] if q["part"] != "chain"]
        d["names"] = [n for n in d["names"] if n["part"] != "chain"][:validate.LIMITS["names"] - 1] + ([{"part": "chain", "anchors": [[4.8, 24.2, -145]], "name": "Timing case"}] if told else [])
        return validate.validate(d)[0]
    R = hidden(False)
    say(len(R.errors) == 1 and "the page does not say by what" in R.errors[0] and "'cams'" in R.errors[0] and "`chain`" in R.errors[0], "a shaft whose drive is neither drawn nor told is refused, with the part that turns and what to draw", R.errors[:2])
    R = hidden(True)
    say(not any("does not say" in e or "does not reach" in e for e in R.errors), "a hidden drive whose case has a name is taken", R.errors[:2])
    R = hidden(True, False)
    say(any("does not reach what turns on 'crank'" in e for e in R.errors), "a case that ends short of the shaft hides no drive", R.errors[:2])
    d = load()
    R = validate.validate(d)[0]
    say(quiet(R), "the engine with its chain drawn is taken without a word", (R.errors + R.warnings)[:2])
    # solids placed by x, y and z
    import drivers as DR
    import free as FR

    def page(parts):
        R = validate.Report()
        d = {"format": "illustrate/1", "space": "xyz", "motion": {"play": {"seconds": 4}}, "parts": [{"id": k, "name": k, "move": m, "shapes": [{"type": "solid", "form": "rod", "name": k + "-disc", "from": [x, 0, 0], "to": [x, 0, 1], "radius": 1, "material": "casing"}]} for k, x, m in parts]}
        FR.expand(R, d, validate.check_keys)
        return R, d
    turn = lambda x, n=0.5, **k: dict({"turns": n, "hinge": {"at": [x, 0, 0], "toward": "front"}}, **k)
    R, _ = page([("a", 0, turn(0)), ("b", 5, turn(5))])
    say(not R.errors and any("each turn by themselves" in w and "'a' and 'b'" in w and "`belt`" in w for w in R.warnings), "two wheels that each turn on by themselves are warned about", R.errors + R.warnings)
    R, _ = page([("a", 0, turn(0)), ("b", 5, turn(5, source="a second motor"))])
    say(quiet(R), "one with a source of its own is not", R.errors + R.warnings)
    R, _ = page([("a", 0, turn(0)), ("b", 0, turn(0))])
    say(quiet(R), "nor are two pieces that turn as one", R.errors + R.warnings)
    R, _ = page([("a", 0, turn(0, source="this is far too long to be a source"))])
    say(any("one to six words" in e for e in R.errors), "a source is named in a few words", R.errors)
    import solids as SO

    def apart(x, **k):
        R, d = page([("a", 0, turn(0)), ("b", x, dict({"follows": "a", "ratio": -1, "hinge": {"at": [x, 0, 0], "toward": "front"}}, **k))])
        if not R.errors:
            DR.touching(R, d, SO.nodes_of(d, 0.1), 0.05)
        return R
    say(any("do not touch" in w for w in apart(5).warnings), "a wheel that follows another it does not touch is warned about", apart(5).errors)
    say(quiet(apart(2)), "one that rolls on the other is not", apart(2).errors + apart(2).warnings)
    say(quiet(apart(5, source="hidden gears")), "nor is one whose hidden drive is named", apart(5, source="hidden gears").warnings)

    # what brings the electricity
    def fed(intro, names):
        R = validate.Report()
        DR.powered(R, {"meta": {"intro": intro}, "parts": [{"id": "p%d" % i, "name": n, "shapes": []} for i, n in enumerate(names)]})
        return R.warnings
    for intro, names, warned in (("A fan with an electric motor.", ["Motor", "Case"], True), ("A fan with an electric motor.", ["Motor", "Power cord"], False), ("Electricity from its battery turns it.", ["Motor"], False),
                                 ("Electricity heats it. It leads the water up.", ["Heater"], True), ("It bores holes without electricity.", ["Bit"], False)):
        say(bool(fed(intro, names)) == warned, "%s with %s: %s" % (intro, " and ".join(names), "what brings the electricity is asked for" if warned else "nothing is said"), fed(intro, names))
    return failed


def turning_tests():
    """a shaft that the crank's cycle does not bring back to where it began (a small gear on a big one) still turns on and on"""
    import copy
    import math
    import shutil
    import subprocess
    import tempfile
    import mech as MX
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  turning: " + what)
        return not ok
    load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
    drill, engine = load("examples/electric-drill.json"), load("examples/petrol-engine.json")
    odd = copy.deepcopy(drill)
    odd["links"]["reduction"]["teeth"] = [9, 31]
    m = {k: MX.Mech(d) for k, d in (("drill", drill), ("engine", engine), ("odd", odd), ("starter", load("starters/hand-tool.json")))}
    bad += say([m[k].laps for k in ("drill", "engine", "odd", "starter")] == [4, 1, 31, 4], "the cycles until every shaft is back are counted (%s)" % ", ".join("%s %d" % (k, v.laps) for k, v in m.items()))
    # the checks look at every place such a shaft comes to, not at the first cycle's share of it
    def widest(k, spool, angles):
        at_ = sorted((m[k].rate[spool] * th) % 360 for th in angles)
        return max(b - a for a, b in zip(at_, at_[1:] + [at_[0] + 360]))
    gaps = {k: widest(k, "slow", validate.round_of(m[k], None)) for k in ("drill", "odd")}
    bad += say(max(gaps.values()) <= 15 and len(validate.round_of(m["odd"], None)) <= 361, "lines are looked at all the way round the slow shaft (widest gap %.1f degrees)" % max(gaps.values()))
    bad += say(widest("drill", "slow", validate.round_of(m["drill"], [0, 180])) <= 60, "in a step that shows a part of the turn, too")
    way = lambda P: math.degrees(math.atan2(P[0][0][2], P[0][2][2])) % 360
    seen = sorted(way(P) for P in m["drill"].poses("spool slow", True))
    bad += say(max(b - a for a, b in zip(seen, seen[1:] + [seen[0] + 360])) <= 360 / MX.SWEEP + 1e-6, "and so is the room it takes")
    if not shutil.which("node"):
        print("PASS  turning: the page's own motion was not run (no node here)")
        return bad
    runs = {}
    for k, d in (("drill", drill), ("engine", engine)):
        d = copy.deepcopy(d)
        MX.lay(d)           # (a chain as the page gets it)
        with tempfile.TemporaryDirectory() as t:
            p = pathlib.Path(t) / "machine.json"
            p.write_text(json.dumps(d), encoding="utf-8")
            r = subprocess.run(["node", str(HERE / "turning.mjs"), str(p), "60"], capture_output=True, text=True, encoding="utf-8")
        runs[k] = [json.loads(x) for x in r.stdout.splitlines()] if r.returncode == 0 else None
        if not runs[k]:
            print(r.stderr[-600:])
    even = lambda o: all(abs(b - a) < 1e-3 and abs(t) > 1 for t, a, b in o.values())
    bad += say(all(r and even(r[0]) for r in runs.values()), "on the page every shaft goes the same way by the same step in each frame of a minute (%s)" % ", ".join("%s %.1f turns" % (s, o[0]) for r in runs.values() if r for s, o in r[0].items()))
    bad += say(all(r and all(max(abs(a), abs(b)) < 5 + 1e-3 for _, a, b in r[1].values()) for r in runs.values()), "turned on and back again, none of them jumps where the cycle ends")
    return bad


def change_tests():
    """what changes while a machine works: an eccentric measured from its poses, a spring's room, a colour's quantity"""
    import math
    import mech as MX
    import outline as OL
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  changes: " + what)
        return not ok
    d = json.loads((HERE / "fixtures" / "steam-engine.json").read_text(encoding="utf-8"))
    m, k = MX.Mech(d), d["links"]["valve"]
    err, up = 0.0, []
    shaft = m.frames[m.spools[k["cam"]]["axis"]]
    line = m.frames[k["axis"]]
    rest = MX.back(line, shaft[1])[1] + k["rod"]        # the pin's place on the valve's line in the middle of its travel
    for th in range(360):
        rod, valve = m.pose("valve.rod", th), m.pose("valve", th)
        disc, pin = MX.at(rod, (0, 0, 0)), MX.at(rod, (0, 0, k["rod"]))
        on = MX.back(m.pose("spool crank", th), disc)   # the disc's middle, seen from the turning shaft: it must stand still there
        a = math.radians(m.nose("valve"))
        err = max(err, math.dist(pin, MX.at(valve, (0, rest, 0))), math.dist(disc, pin) - k["rod"], abs(math.hypot(on[0], on[2]) - k["lift"] / 2),
                  math.hypot(on[0] - k["lift"] / 2 * math.sin(a), on[2] - k["lift"] / 2 * math.cos(a)))
        up.append(MX.lift_of(k, th, 360))
    bad += say(err < 1e-9, "the eccentric's disc is fixed to its shaft, its rod keeps its length and ends on the valve's pin at every degree (largest error %.1e)" % err)
    bad += say(abs(max(up) - min(up) - k["lift"]) < 1e-6 and up.index(max(up)) == k["highest"] % 360 and all(abs(up[i] - up[i - 1]) > 1e-6 or i in (70, 71, 250, 251) for i in range(360)),
               "it gives the whole travel (%.3f), is highest at %d degrees and never rests" % (max(up) - min(up), up.index(max(up))))
    wide = [(math.hypot(x, z), i) for i, (x, z) in enumerate(MX.rim_of(m, {"type": "cam", "link": "valve"}))]
    bad += say(abs(max(wide)[0] - k["base"] - k["lift"] / 2) < 1e-3 and abs(min(wide)[0] - k["base"] + k["lift"] / 2) < 1e-3, "its disc is a true circle set off the shaft by half the travel")
    out = validate.validate(json.loads((HERE / "fixtures" / "toaster.json").read_text(encoding="utf-8")))[1]
    sp = next(s for p in out["parts"] for s in p["shapes"] if s.get("squeeze"))
    pts = [q[1] for q in OL.sample_parts({"walls": {}, "parts": [p for p in out["parts"] if p["id"] in ("spring", "lever")]}, 0.5, 24, sweep=True) if q[3] == "spring"]
    bad += say(sp["held"] == "from" and sp["to"] - sp["from"] - 4.4 > 2.05 * sp["wire"] * sp["turns"] and min(pts) < sp["from"] + 0.1, "the toaster's spring is held at its lower end, and shortest it still has room for its %d turns" % sp["turns"])
    bad += say(out["materials"]["slice"] == {"role": "bread", "becomes": "toast", "by": "crust"} and "crust" in [g["of"] for g in out["motion"]["gauges"]], "the bread's colour follows a quantity that a gauge shows")
    return bad


def system_tests():
    """one colour for one system: nothing on the page moves for it, its legend stands free, and its colours are the page's"""
    import re
    import route as RO
    import systems as SY
    import thumbs as TH
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  systems: " + what)
        return not ok
    load = lambda n: json.loads((ROOT / "examples" / (n + ".json")).read_text(encoding="utf-8"))
    ask = {"kettle": 2, "submarine": 4, "petrol-engine": 3}
    moved, tight, notes = [], [], []
    for name, n in ask.items():
        d = load(name)
        ids = [p["id"] for p in d["parts"] if any(SY.paintable(d, sh) for sh in p["shapes"])][:2 * n]
        d["systems"] = [{"name": "Job " + "abcd"[i], "parts": ids[i::n]} for i in range(n)]
        R, out = validate.validate(d)
        plain = built(name)
        if R.errors:
            moved.append("%s: %s" % (name, R.errors[0]))
            continue
        painted = {"url(#b7yellow)"} | {f for f, _ in TH.SORTED.values()}      # the step's parts in its thumbnail: only their colour may differ
        bare = lambda q, k: q.get(k) if k != "steps" else [dict(st, thumb=dict(st["thumb"], items=[it for it in st["thumb"]["items"] if it.get("fill") not in painted])) for st in q[k]]
        moved += ["%s %s" % (name, k) for k in sorted(set(out) | set(plain)) if k not in ("systems", "legend") and bare(out, k) != bare(plain, k)]
        notes += [x for x in R.notes if "coloured by system" in x]
        if "legend" not in out:
            tight.append(name + " has none")
            continue
        r = out["legend"]["box"]
        near = [nm for k in [None, "off"] + list(range(len(d["steps"]))) for nm, q in validate.page_blocks(out, k).items() if "of the page" not in nm and validate.gap(r, q) < 16] + ["the name '%s'" % q["name"] for q in out.get("names") or [] if validate.gap(r, q["box"]) < 16]
        paths = [P for q in out["routes"].values() for P in (q["labels"] + [q["lens"]] + q["boxes"] + [P for N in q.get("names") or [] if N for P in N]) if P]
        near += ["a line" for P in paths if any(RO.hits(a, b, r, RO.M) for a, b in zip(P, P[1:]))]
        tight += ["%s: %s" % (name, x) for x in sorted(set(near))]
    bad += say(not moved, "the hero, the labels, the names, the lines and the boxes are where they were without systems" + ("" if not moved else ": " + "; ".join(moved[:4])))
    bad += say(not tight and len(notes) == 3, "the legend keeps clear of every text, box and line in all states, and the notes say where it stands" + ("" if not tight else ": " + "; ".join(tight[:4])))
    # a page without room: the colours stay, the legend goes, and the build says so
    d, spec = load("ducted-fan"), SY.SPEC
    d["systems"] = [{"name": "Moves the air", "parts": ["rotor", "shaft"]}, {"name": "Straightens it", "parts": ["vanes"]}]
    SY.SPEC = dict(spec, area=[500, 800, 200, 420])      # the middle of the drawing
    try:
        R, out = validate.validate(d)
    finally:
        SY.SPEC = spec
    ok = not R.errors and "legend" not in out and [s["color"] for s in out["systems"]] == ["red", "blue"] and any("it was left out" in x for x in R.notes)
    bad += say(ok, "without free room the legend is left out and the notes say so; the colours stay" + ("" if ok else ": %s %s" % (R.errors[:1], out and out.get("systems"))))
    give = lambda S, flows=(): (lambda q: (SY.colour(q), [s["color"] for s in q["systems"]])[1])({"systems": copy.deepcopy(S), "flows": list(flows)})
    S = [{"name": "a", "parts": ["p"]}, {"name": "b", "parts": ["q"]}, {"name": "c", "parts": ["r"]}, {"name": "d", "parts": ["s"]}]
    ok = give(S) == ["blue", "red", "yellow", "green"] and give(S[:2], [{"kind": "cold", "parts": [{"part": "p"}]}]) == ["red", "blue"] and give([S[0], dict(S[1], color="blue")]) == ["red", "blue"]
    bad += say(ok, "colours are given out in one order, past those asked for and past the colour of a flow in the same parts" + ("" if ok else ": %s" % give(S)))
    js = (ROOT / "assets" / "runtime" / "player-1.js").read_text(encoding="utf-8")
    tints = dict(re.findall(r"(\w+):'(#[0-9a-f]{6})'", re.search(r"system:\{([^}]*)\}", js).group(1)))
    roles = set(re.findall(r"'[a-z-]+':\{c:'(#[0-9a-f]{6})'", js))
    ok = set(tints) == set(SY.COLOURS) | {"plain"} and all(tints[c] in roles for c in SY.COLOURS)
    bad += say(ok, "the page knows the same colours, and each is the tint of one of its painted materials" + ("" if ok else ": %s" % tints))
    own = re.search(r"function tinted\(.*?return sp;", js, re.S).group(0)
    ok = all(("role === '%s'" % r in own) and not SY.paintable({"materials": {}}, {"material": r}) for r in ("marking", "oil", "coffee", "coffee-grounds")) and SY.paintable({"materials": {}}, {"material": "casing"})
    bad += say(ok, "page and build agree that lettering, oil and coffee keep their own colour")
    fills = lambda n: [{it["fill"] for it in st["thumb"]["items"] if it["piece"] == "path"} for st in validate.validate(json.loads((ROOT / "examples" / (n + ".json")).read_text(encoding="utf-8")))[1]["steps"]]
    pump, fan, S = fills("water-pump"), fills("ducted-fan"), {c: v[0] for c, v in TH.SORTED.items()}
    ok = not any("yellow" in f for t in pump for f in t) and S["blue"] in pump[1] and S["yellow"] in pump[2] and {S[None], S["yellow"]} <= pump[0] and all("url(#b7yellow)" in t for t in fan)
    bad += say(ok, "the thumbnails take the systems' colours, and yellow stays the mark of a step where there are none" + ("" if ok else ": %s" % pump))
    return bad


def hidden_tests():
    """what a caption names is not left behind another part of the same subject; a borrowed view shows its own step's flow"""
    import lens as LN
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  hidden: " + what)
        return not ok
    load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))

    def lenses(d, on=True):
        keep = LN.unhidden
        if not on:
            LN.unhidden = lambda *a: None
        try:
            R, out = validate.validate(copy.deepcopy(d))
        finally:
            LN.unhidden = keep
        return R, out
    steam = load("tests/fixtures/steam-both-sides.json")
    (_, new), (_, old) = lenses(steam), lenses(steam, False)
    same = [json.dumps(a["lens"]["eye"]) == json.dumps(b["lens"]["eye"]) for a, b in zip(new["steps"], old["steps"])]
    crank = new["steps"][2]["lens"]
    names = {sh.get("name"): p["id"] for p in steam["parts"] for sh in p["shapes"]}
    F = LN.OL.Frame(new)
    E, T = (LN.OL.loc(*F.point(crank[k])) for k in ("eye", "at"))
    unob = lambda L: LN.measure_view(new, L, {n for n, p in names.items() if p in ("crank", "rod")})["unob"]
    LN.MX.attach(new)
    a, b = unob(old["steps"][2]["lens"]), unob(crank)
    LN.MX.detach(new)
    bad += say(a < 0.6 and b > 0.75 and E[1] > T[1] - 0.1 * LN.math.dist(E, T) and {"postLeft", "postRight"} <= {x["use"] for x in crank["show"]}, "the crank and its rod come out from behind the post of the frame, which is still there (%.0f%% of them to be seen, before %.0f%%)" % (100 * b, 100 * a))
    bad += say(same == [True, True, False, True, True, True], "the other close-ups of that engine stay as they were: a valve in its open chest is in plain view")
    rate = lambda i: [m["rate"] for m in new["steps"][i]["lens"].get("marks") or [] if m["type"] == "flow"]
    bad += say(rate(1) == ["steamTop"] and rate(4) == ["steamLow"] and rate(3) == ["steamLow"] and new["steps"][1]["lens"]["eye"] == new["steps"][4]["lens"]["eye"], "a borrowed view shows what flows in its own step: steam above in 'Down', below in 'Up'")
    bad += say(all(lenses(load("examples/%s.json" % n))[1]["steps"] == lenses(load("examples/%s.json" % n), False)[1]["steps"] for n in ("ducted-fan", "kettle")), "a core inside its coil hides nothing: the examples keep their views")
    d = load("tests/fixtures/door-chime.json")
    d["parts"].append({"id": "cover", "name": "Cover", "shapes": [{"type": "box", "name": "hood", "at": [0, 5.6, 0], "size": [3.4, 4.0, 3.4], "material": "metal-brushed"}]})
    d["steps"][0].update(zone=["coil", "cover"], lens={"caption": "The coil under its cover", "look": ["coil", "cover"]})
    R, out = lenses(d)
    told = [w for w in R.warnings if w.startswith("steps/0/lens")]
    bad += say(out and len(told) == 1 and "the cover stands in front" in told[0] and '"look": ["coil"]' in told[0] and "behind" not in out["steps"][0]["lens"], "a coil under a closed cover: no direction helps, and the build says so")
    d["steps"][0]["lens"]["look"] = ["coil"]
    R, out = lenses(d)
    pipe = load("tests/fixtures/door-chime.json")
    pipe["parts"].append({"id": "can", "name": "Can", "shapes": [{"type": "tube", "name": "canWall", "radius": 1.5, "bore": 1.36, "material": "metal-brushed", "path": [[0, 3.77, 0], [0, 5.6, 0], [0, 7.43, 0]]}]})
    pipe["steps"][0].update(zone=["coil", "can"], lens={"caption": "The coil in its can", "look": ["coil", "can"]})
    bad += say(any("the can stands in front" in w for w in lenses(pipe)[0].warnings), "a wide pipe round it counts as a wall, not as a line")
    bad += say(out and not [w for w in R.warnings if w.startswith("steps/0/lens")] and "hood" not in {x["use"] for x in out["steps"][0]["lens"]["show"]}, "and what it advises works")
    return bad


def surround_tests():
    """what stands round the subject of a close-up: no stray pieces, but always something that tells where it is"""
    import lens as LN
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  surroundings: " + what)
        return not ok
    seen, orig = [], LN.solve

    def spy(dd, ids, hints=None, prev=None, ext=None):
        r = orig(dd, ids, hints, prev, ext)
        if r[0] and not r[2]:
            m = LN.measure_view(dd, r[0], set(ids))
            glass = any(LN.role_of(dd, sh.get("material")) in LN.CLEAR for _, sh in LN._shapes(dd) if sh.get("name") in {x["use"] for x in r[0]["show"]})
            shares = {}
            for k, c in m["keys"].items():
                shares[k.split("#")[0]] = shares.get(k.split("#")[0], 0) + c / (3.1416 * (LN.GRID / 2) ** 2)
            seen.append(((hints or {}).get("caption"), m, glass, shares))
        return r

    def views(d):
        seen.clear()
        LN.solve = spy
        try:
            R, out = validate.validate(d)
        finally:
            LN.solve = orig
        return out, {c: (m, glass, sh) for c, m, glass, sh in seen}
    load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
    steam = load("tests/fixtures/steam-both-sides.json")
    part = {sh.get("name"): p["id"] for p in steam["parts"] for sh in p["shapes"]}
    out, K = views(copy.deepcopy(steam))
    used = lambda out, i: {x["use"] for x in out["steps"][i]["lens"]["show"]}
    m, _, sh = K["The piston in its cylinder"]
    chest = sum(v for n, v in sh.items() if part.get(n) == "chest")
    bad += say(not {part.get(n) for n in sh} & {"frame", "crosshead", "rod"} and chest >= 0.08, "the piston in its cylinder: no post, crosshead or rod beside it, but the chest of the same step with its ports (%.0f%% of the circle)" % (100 * chest))
    bad += say("valvePin" not in used(out, 5) and {"webLeft", "rodBody"} <= used(out, 5), "a pin that hangs in the air is left out beside the flywheel; what the shaft really carries stays")
    alone = copy.deepcopy(steam)
    for i in (1, 4):
        alone["steps"][i]["zone"] = ["piston", "cylinder"]
    out, K = views(alone)
    m, _, sh = K["The piston in its cylinder"]
    bad += say({part.get(n) for n in sh} & {"frame", "crosshead", "chest"} and m["context"] >= 0.08, "with no other piece in the step its neighbours stay: the subject is never left alone (%.0f%% of the circle is something else)" % (100 * m["context"]))
    out, K = views(load("tests/fixtures/door-chime.json"))
    bad += say("bracket" not in used(out, 3) and "floor" in used(out, 3), "the block above the chime's lower bar, held by nothing in the circle, is gone; the floor under the bar stays")
    bad += say("_touch" not in out, "the table of contacts stays out of the page")
    out, K = views(load("examples/ducted-fan.json"))
    bad += say({"duct", "vaneRow"} <= used(out, 0), "a motor inside a duct is not a place of its own: the duct stays round it")
    few = []
    for n in ("blender", "ducted-fan", "hair-dryer", "kettle", "water-pump", "vacuum-cleaner"):
        for c, (m, glass, _) in views(load("examples/%s.json" % n))[1].items():
            if m["context"] < 0.04 and not glass:
                few.append("%s: %s" % (n, c))
    bad += say(not few, "in every example each chosen close-up shows something besides its subject%s" % (": not " + "; ".join(few) if few else ""))
    return bad


def closeup_tests():
    """close-ups show a long part from its side, and only those that looked along one have changed"""
    import math
    import lens as LN
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  close-ups: " + what)
        return not ok
    rod = [(0.3 * math.cos(a), 0.3 * math.sin(a), z / 10) for a in (0, 1.6, 3.1, 4.7) for z in range(80)]
    disc = [(r * math.cos(a / 5), 0.05 * (r % 2), r * math.sin(a / 5)) for r in (1, 2, 3) for a in range(31)]
    cube = [(x, y, z) for x in range(5) for y in range(5) for z in range(5)]
    (v, n), (_, nd), (_, nc) = LN.long_axis(rod), LN.long_axis(disc), LN.long_axis(cube)
    bad += say(abs(v[2]) > 0.999 and n > 5 and nd < 1.2 and nc < 1.2, "a rod is long, along itself; a disc and a cube are not (%.1f, %.2f, %.2f)" % (n, nd, nc))
    bad += say(LN.end_on((0, 0, 1), v, n) and LN.end_on((0.5, 0, 0.87), v, n) and not LN.end_on((0.9, 0, 0.43), v, n) and not LN.end_on((0, 1, 0), LN.long_axis(disc)[0], nd), "end-on is a look along a long part, not one from its side, and a disc has no end")
    kept, orig = {}, LN.solve

    def spy(dd, ids, hints=None, prev=None, ext=None):
        r = orig(dd, ids, hints, prev, ext)
        if r[0]:
            target = [(pid, sh) for pid, sh in LN._shapes(dd) if (pid in ids or sh.get("name") in ids) and not sh.get("auto")]
            pts = LN._extent(dd, LN.said_shapes((hints or {}).get("caption"), target), 0.15)
            kept[(hints or {}).get("caption")] = (r[0]["dir"], *LN.long_axis(pts), "chain" in r[0])
        return r

    def views(d):
        kept.clear()
        LN.solve = spy
        try:
            R, out = validate.validate(d)
        finally:
            LN.solve = orig
        return out, dict(kept)
    fixture = lambda n: json.loads((HERE / "fixtures" / (n + ".json")).read_text(encoding="utf-8"))
    out, K = views(fixture("toaster"))
    lever = K["The lever and its rack"]
    side = abs(LN._dot(lever[0], lever[1]))
    E = LN.OL.loc(*LN.OL.Frame(out).point(out["steps"][0]["lens"]["eye"]))
    T = LN.OL.loc(*LN.OL.Frame(out).point(out["steps"][0]["lens"]["at"]))
    show = {x["use"] for x in out["steps"][0]["lens"]["show"]}
    bad += say(lever[2] > 1.7 and side <= 0.7 and E[1] > T[1] and {"handle", "rack"} <= show, "the toaster's lever is seen from its side and from above, with its handle and its rack (%.1f times longer than wide, %.2f along it)" % (lever[2], side))
    way = lambda o, i: [m["points"][-1][1] - m["points"][0][1] for m in o["steps"][i]["lens"].get("marks") or [] if m.get("kind") == "move"]
    names = [s["name"] for s in out["steps"]]
    bad += say(way(out, names.index("Lower")) and max(way(out, names.index("Lower"))) < 0 < min(way(out, names.index("Pop")) or [-1]), "the arrow on a moving part points the way the step moves it: down as the lever goes down, up as the toast pops")
    d = fixture("door-chime")
    out, K = views(copy.deepcopy(d))
    bars = [K["The upper bar"], K["The lower bar"]]
    bad += say(all(b[2] > 2 and abs(LN._dot(b[0], b[1])) <= 0.7 and b[3] for b in bars), "both bars of the chime are seen from their side (%s)" % ", ".join("%.2f" % abs(LN._dot(b[0], b[1])) for b in bars))
    bad += say(not K["The coil, switched off"][3] and not any("chain" in s["lens"] or "dir" in s["lens"] for s in out["steps"]), "a view that was not end-on is left as it was, and nothing of the search gets into the page")
    d["steps"][1]["lens"]["from"] = "above"
    out, K = views(d)
    bad += say(K["The upper bar"][0][1] > 0.4 and not K["The upper bar"][3], "a side the author asks for with \"from\" is kept")
    out, K = views(json.loads((ROOT / "examples" / "hair-dryer.json").read_text(encoding="utf-8")))
    k = K["The switch in the handle"]
    bad += say(k[2] < 1.7 and not k[3], "a caption that names a piece is about the piece: the dryer's switch faces the reader, though that is along the handle")
    return bad


def steam_tests():
    """steam on both sides of a piston: what the build derives from a slide valve, measured again on the drawn valve itself"""
    import mech as MX
    import steam as ST
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  steam: " + what)
        return not ok
    d = json.loads((HERE / "fixtures" / "steam-both-sides.json").read_text(encoding="utf-8"))
    m, z = MX.Mech(d), d["links"]["valve"]["slide"]
    plate = next(sh for p in d["parts"] for sh in p["shapes"] if sh.get("rides") == "valve" and sh["type"] == "plate")["outline"]
    face = min(q[1] for q in plate) + 0.02          # just under the face that lies on the ports

    def metal(s):
        """is there metal over a port's mouth at the height s of the undisplaced valve? A ray across the drawn outline"""
        return sum((a[0] > s) != (b[0] > s) and a[1] + (s - a[0]) * (b[1] - a[1]) / (b[0] - a[0]) > face for a, b in zip(plate, plate[1:] + plate[:1])) % 2 == 1
    lo, hi = min(q[0] for q in plate), max(q[0] for q in plate)
    worst, both = 0.0, 0
    for th in range(0, 360, 3):
        v = m.pose("valve", th)[1][1]
        for side, (i, e) in ST.openings(m, "valve", th).items():
            a, b = z[side]
            at = [a + (b - a) * (n + 0.5) / 80 - v for n in range(80)]
            fresh = sum(not metal(s) and not lo < s < hi for s in at) / 80
            old = sum(not metal(s) and lo < s < hi for s in at) / 80
            worst, both = max(worst, abs(i - fresh), abs(e - old)), both + (fresh > 0 and old > 0)
    bad += say(worst < 0.03 and not both, "each port is open as far as the drawn valve leaves it (at most %.3f off at 120 angles), and never to steam and exhaust at once" % worst)
    R, out = validate.validate(copy.deepcopy(d))
    q, rooms = out["motion"]["quantities"], {sh.get("side", "above"): sh for p in out["parts"] for sh in p["shapes"] if sh["type"] == "charge"}

    def at(points, th):
        P = points
        k = next(k for k in range(1, len(P)) if P[k][0] >= th)
        return P[k - 1][1] + (P[k][1] - P[k - 1][1]) * (th - P[k - 1][0]) / (P[k][0] - P[k - 1][0])
    axis = m.frames["crank"][1][1]
    pin = lambda th: axis + MX.slide(1.7, 6.0, th)
    right = wrong = 0
    for th in range(0, 360):
        down, up = at(q["pushDown"]["points"], th), at(q["pushUp"]["points"], th)
        going = pin(th + 0.5) - pin(th - 0.5)
        if max(down, up) > 0.3:
            right, wrong = right + ((down > up) == (going < 0)), wrong + ((down > up) != (going < 0))
    bad += say(right > 290 and wrong < 25, "the side with the higher pressure pushes the way the piston goes at %d degrees of the turn; just before the ends, at %d, it already holds the piston back" % (right, wrong))
    kind = lambda S, th: ([s for s in S if s[0] <= th] or [S[-1]])[-1][1]
    one = sum(kind(rooms["above"]["states"], th) != kind(rooms["below"]["states"], th) for th in range(360))
    bad += say(one > 320, "one room is warm with fresh steam and the other pale with spent steam at %d of 360 degrees" % one)
    MX.attach(out)
    off = 0.0
    for th in range(0, 360, 5):
        for s, sh in rooms.items():
            a, b = MX.frozen(sh, th)
            off = max(off, abs((a if s == "above" else b) - pin(th) - sh["crown"]), abs((b if s == "above" else a) - sh["top" if s == "above" else "bottom"]))
    MX.detach(out)
    bad += say(off < 1e-9, "both rooms reach from the piston's face to the cover all the way round")
    n = next(x for x in R.notes if x.startswith("fresh steam comes in"))
    bad += say("above the piston from 358 to 142" in n and "below the piston from 184 to 316" in n, "the build tells the angles: " + n)
    bad += say(out.get("names") and all(all(r["names"]) for r in out["routes"].values()), "every small label stands where its line stays clear all the way round (%d labels, %d views)" % (len(out.get("names") or []), len(out["routes"])))
    turned = copy.deepcopy(d)
    turned["links"]["valve"]["highest"] = 70
    fix = " ".join(validate.validate(turned)[0].errors)
    best = re.search(r'"highest": (\d+)', fix)
    turned["links"]["valve"]["highest"] = int(best.group(1)) if best else 0
    bad += say(bool(best) and not validate.validate(turned)[0].errors, "an eccentric set the wrong way is refused with an angle that works (%s)" % (best and best.group(1)))
    return bad


def follow_tests():
    """lines that go with a part between two positions: measured here point by point on the built data, at every position"""
    import math
    import moves as MV
    import outline as OL
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  follow: " + what)
        return not ok

    def measure(out):
        """for every view and line of a moving part: how far its end is from its part, and from its texts and the other lines on the way"""
        OL.set_orientation(out)
        F, v = OL.Frame(out), out["view"]
        m = MV.attach(out, F)
        ids, ends, gap, apart, n = [l["part"] for l in out["labels"]], 0.0, 1e9, 1e9, 0
        for key, r in out["routes"].items():
            st = out["steps"][int(key[1:])] if key[0] == "s" else {}
            cam = OL.Camera(v["center"], v["distance"], *(st.get("camera") or [0, 0]), st.get("pan", 0), v.get("offset", (0, 0)))
            words = texts(out, key)
            for i, P in enumerate(r["labels"]):
                if ids[i] not in m.mv or not P:
                    continue
                tied = [a for a in (out["labels"][i].get("anchors") or []) + (out["labels"][i].get("more") or []) if len(a) > 3]
                MV.use(out, r["at"])
                a = min(tied, key=lambda a: math.dist(cam.project([OL.spot(F, a)])[0], P[-1]))
                ends = max(ends, math.dist(cam.project([OL.spot(F, a)])[0], P[-1]))
                lo, hi = ((r.get("spans") or {}).get("labels") or {i: None})[i] or (0.0, 1.0)
                for k in range(41):
                    u = lo + (hi - lo) * k / 40
                    MV.use(out, dict(r["at"], **{q: u for q in m.like(ids[i])}))
                    Q = P[:-1] + [cam.project([OL.spot(F, a)])[0]]
                    n += 1
                    for A, B in zip(Q, Q[1:]):
                        for j in range(61):
                            x, y = A[0] + (B[0] - A[0]) * j / 60, A[1] + (B[1] - A[1]) * j / 60
                            gap = min([gap] + [math.hypot(max(q[0] - x, 0, x - q[2]), max(q[1] - y, 0, y - q[3])) for q in words])
                    for j, S in enumerate(r["labels"]):
                        if S and ids[j] not in m.mv:
                            apart = min(apart, validate.RO.line_gap(Q, S))
        MV.detach(out)
        return ends, gap, apart, n
    fixture = lambda n: json.loads((HERE / "fixtures" / (n + ".json")).read_text(encoding="utf-8"))
    R, out = validate.validate(fixture("toaster"))
    e, g, a, n = measure(out)
    bad += say(n > 500 and e < 0.05 and g >= 6 and a >= 4, "the toaster: in every view the ends lie on the bread and the lever (%.2f px off at most), and at %d places of the travel no line comes nearer than %.1f px to a text or %.1f px to another line" % (e, n, g, a))
    at_ = {k: r["at"] for k, r in out["routes"].items()}
    bad += say(at_["open"]["lever"] == 0 and at_["off"]["lever"] == 1 and at_["off"]["bread"] == 1, "it is planned with the rack down on the opening page and up when it is switched off")
    pop = next(s for s in out["steps"] if s["name"] == "Pop")["lens"] if any(s["name"] == "Pop" for s in out["steps"]) else None
    bad += say(pop is None or "rack" not in pop["caption"] or any(x.get("use") == "rack" for x in pop["show"]), "a close-up keeps the moving piece that its caption names")
    d = fixture("door-chime")
    p = next(p for p in d["parts"] if p["id"] == "plunger")
    p["shapes"][0].update(at=[0, 2.8, 0], length=1.9)
    p["move"]["shift"] = [0, 2.8]
    R, out = validate.validate(d)
    i = [l["part"] for l in out["labels"]].index("plunger")
    r = out["routes"]
    bad += say(r["open"]["labels"][i] is None and r["open"]["hidden"] == [i] and r["off"]["labels"][i] and r["off"]["spans"]["labels"][i][1] < 1 and any("no line on the opening page" in q for q in R.notes),
               "a plunger that slides into its coil: no line where it is out of sight (the build says so), elsewhere a line that fades on the way in")
    swept = [k for k, s in enumerate(out["steps"]) if s.get("sweep")]
    bad += say(swept and all(r["s%d" % k]["labels"][i] and r["s%d" % k]["at"]["plunger"] < 0.5 for k in swept), "a step that sweeps it in is planned where it can be seen")
    e, g, a, n = measure(out)
    bad += say(n > 100 and e < 0.05 and g >= 6 and a >= 4, "and those lines are as true (%.2f px off, %.1f px to a text, %.1f px to a line)" % (e, g, a))
    bad += say(not any("at" in r for n in ("kettle", "submarine") for r in built(n)["routes"].values()), "a part that moves by about one percent of the machine (a switch, a vent) keeps its line where it was")
    d = fixture("door-chime")
    F = OL.Frame(d)
    MV.attach(d, F, 10.0)
    c = {"type": "coil", "from": 1.0, "to": 5.0, "squeeze": "plunger", "held": "from", "_drawn": (d["_move"], "plunger")}
    MV.use(d, {"plunger": 0.5})
    bad += say(MV.ends_of(c) == (1.7, 5.0) and MV.ends_of(dict(c, held="to")) == (1.0, 5.7) and MV.ends_of(c, 0) == (1.0, 5.0), "a spring is as long as the part that holds it leaves it")
    return bad


def window_tests():
    """windows in a round skin: what is taken away, what the build takes for visible, and what stays as it was"""
    import math
    import windows as WN
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  windows: " + what)
        return not ok
    d = json.loads((HERE / "fixtures" / "submarine-hull.json").read_text(encoding="utf-8"))
    authored = copy.deepcopy(d["parts"][0]["shapes"][0])
    R, out = validate.validate(d)
    bad += say(out is not None, "a hull with three stepped windows builds%s" % ("" if out else " (%s)" % R.errors[0]))
    if out is None:
        return 1
    sh = next(s for s in out["parts"][0]["shapes"] if s.get("windows"))
    spots = [((8, -60), True), ((8, 60), False), ((11.2, -60), False), ((15.8, -30), True), ((15.8, -90), False), ((12.4, -100), True), ((25, 0), True), ((25, 170), False), ((25, -60 + 360), True)]
    wrong = [q for q, want in spots if WN.inside(sh, *q) is not want or WN.inside(authored, *q) is not want]
    bad += say(not wrong, "skin is gone inside the outlines and nowhere else, rounded or not%s" % (" (wrong at %s)" % wrong if wrong else ""))
    corner = authored["windows"][0]["outline"][0]
    bad += say(len(sh["windows"][0]["outline"]) > 30 and not WN.inside(sh, corner[0] + 0.02, corner[1] + 0.3) and WN.inside(authored, corner[0] + 0.02, corner[1] + 0.3), "corners are rounded")
    OL = validate.OL
    OL.set_orientation(out)
    v = out["view"]
    cam, sight = OL.Camera(v["center"], v["distance"], off=v.get("offset", (0, 0))), validate.Sight(out, OL.extent(out))
    see = lambda r, s, ph: sight.sees(OL.loc(r, s, ph), "nothing", cam, {})
    bad += say(see(1.9, 24, -40) and see(3.3, 8.6, -60), "a part in an opening is seen")
    bad += say(not see(3.3, 11.0, -20) and not see(3.3, 24, 80), "one behind the skin that is left is not")
    # the page opens the same places: tests/parity-harness.html compares it with this file
    sub = json.loads((ROOT / "examples" / "submarine.json").read_text(encoding="utf-8"))
    out = built("submarine")
    validate.OL.set_orientation(out)
    grid = [(round(1.5 + 0.83 * i, 2), -130.3 + 11 * j) for i in range(40) for j in range(19)]
    want = {n: "".join("1" if WN.inside(next(s for p in out["parts"] for s in p["shapes"] if s.get("name") == n), s_, a) else "0" for s_, a in grid) for n in ("skin", "inner")}
    kept = HERE / "fixtures" / "window-points.json"
    if "--fixtures" in sys.argv:
        kept.write_text(json.dumps({"points": grid, "gone": want}) + "\n", encoding="utf-8", newline="\n")
    bad += say(kept.exists() and json.loads(kept.read_text(encoding="utf-8")) == json.loads(json.dumps({"points": grid, "gone": want})), "tests/fixtures/window-points.json is what the build works out today (else: run with --fixtures)")
    # a tank half full: its surface is level, inside the tank, and halfway up
    pool = next(s for p in out["parts"] for s in p["shapes"] if s["type"] == "pool")
    pts = OL.sample_parts({"walls": out["walls"], "parts": [{"id": "x", "shapes": [pool]}]}, 0.3, 24)
    top, F = max(-q[0] for q in pts), OL.Frame(out)
    bad += say(abs(top - (pool["low"] + pool["high"]) / 2) < 1e-6 and sum(abs(-q[0] - top) < 1e-6 for q in pts) > 60 and all(math.hypot(q[0], q[2]) <= F.radius({"wall": pool["outer"]}, q[1]) + 1e-6 for q in pts), "water in a half-full tank stands level and inside it")
    import lens as LN
    st = [LN.step_state(out, s)["water"] for s in out["steps"]]
    bad += say(st[0] < 0.1 and 0.4 < st[1] < 0.6 and st[2] == 1 and 0.4 < st[5] < 0.6, "the steps show the tanks empty, filling, full and emptying (%s)" % ", ".join("%.2f" % v for v in st))
    return bad


def name_tests():
    """the small labels: they change nothing else on the page, keep every rule of the page, go in the stated order, and
    the router twin for forks behaves"""
    import names as NM
    import route as RO
    bad = 0

    def say(ok, what):
        print(("PASS" if ok else "FAIL") + "  small labels: " + what)
        return not ok
    load = lambda n: json.loads((ROOT / "examples" / (n + ".json")).read_text(encoding="utf-8"))
    for n in NAMED:
        d = load(n)
        with_, without = built(n), built(n, names=None)
        validate.OL.set_orientation(with_)
        strip = lambda o: ([l["slot"] for l in o["labels"]], o["view"], {k: {q: v for q, v in r.items() if q != "names"} for k, r in o["routes"].items()})
        same = strip(with_) == strip(without) and "names" not in without and not any("names" in r for r in without["routes"].values())
        out, wrong = with_["names"], []
        blocks = [q for k in [None, "off"] + list(range(len(d["steps"]))) for b, q in validate.page_blocks(with_, k).items() if "of the page" not in b] + [validate.label_rect(with_, l, l["slot"])[0] for l in with_["labels"]]
        for i, a in enumerate(out):
            wrong += ["%s stands %.1f px from another text" % (a["name"], validate.gap(a["box"], q)) for q in blocks + [b["box"] for b in out[i + 1:]] if validate.gap(a["box"], q) < 15.9]
        for key, r in with_["routes"].items():
            other = [P for P in r["labels"] + [r["lens"]] + r["boxes"] if P]
            for i, own in enumerate(r["names"]):
                rest = [P for j, q in enumerate(r["names"]) if q and j != i for P in q]
                for P in own or []:
                    if any(RO.hits(a, b, q, 5.9) for a, b in zip(P, P[1:]) for q in blocks[:0] + [x["box"] for j, x in enumerate(out) if j != i and r["names"][j]]) or any(RO.line_gap(P, S) < 4.9 for S in other + rest):
                        wrong.append("%s: a line of %s comes too close to another" % (key, out[i]["name"]))
                if own and any(RO.hits(a, b, out[i]["box"], 5.9) for S in other for a, b in zip(S, S[1:])):
                    wrong.append("%s: a line runs over %s" % (key, out[i]["name"]))
        bad += say(same and out and not wrong, "%s: %d placed, framing, labels and their lines as without them%s" % (n, len(out), "" if same else " (CHANGED)") + ("" if not wrong else " (%s)" % wrong[0]))
    # with no room at all, nothing is placed, nothing fails and a note says so
    d = load("blender")
    keep, NM.SPEC = NM.SPEC, dict(NM.SPEC, area=[290, 300, 28, 40])
    try:
        R, out = validate.validate(copy.deepcopy(d))
    finally:
        NM.SPEC = keep
    bad += say(out is not None and "names" not in out and any("small labels: 0 of %d placed" % len(d["names"]) in q for q in R.notes), "a page without room for any gets none, with a note and no error")
    # one free place for two names: the first in the list gets it, whichever way round they are listed
    points = next(x for x in built("blender")["names"] if x["name"] == "Lid")["to"][0][:3]
    pair, first = [{"part": "lid", "name": "Lid", "anchors": points}, {"part": "lid", "name": "Rim", "anchors": points}], []
    for q in (pair, pair[::-1]):
        NM.SPEC = dict(keep, area=[768, 800, 60, 84])
        try:
            out = validate.validate(dict(load("blender"), names=q))[1]
        finally:
            NM.SPEC = keep
        first.append([x["name"] for x in (out or {}).get("names", [])])
    bad += say(first == [["Lid"], ["Rim"]], "where only one fits, the first in the list stays (%s, turned round %s)" % (first[0], first[1]))
    # what a name points at is really in view: another piece of the same part hides it, and so does a wall right in front
    OL = validate.OL
    for n, part, shape, inside in (("blender", "motor", "motorShaft", 5.0), ("jet-engine", "compressor", "compStators", None)):
        out = built(n)
        OL.set_orientation(out)
        F, v = OL.Frame(out), out["view"]
        cam, cuts = OL.Camera(v["center"], v["distance"], off=v.get("offset", (0, 0))), out["cut"]["layers"]
        eye = NM.Eye(validate.Sight(out, OL.extent(out)), out)
        pt = lambda a: OL.loc(*F.point(a))
        if inside:
            q = pt([0.18, inside, 30])
            bad += say(eye.sees(q, part, cam, cuts) and not eye.at(shape).sees(q, part, cam, cuts), "a shaft inside its motor's core does not count as seen")
        else:
            sh = next(s for p in out["parts"] for s in p["shapes"] if s.get("name") == shape)
            q = pt([F.radius(sh["tip"], 17.6), 17.6, 30])
            bad += say(not eye.at(shape).sees(q, part, cam, cuts), "a vane tip right behind the casing does not count as seen")
            fork = next(x for x in out["names"] if x["name"] == "Stator vanes")
            bad += say(len(fork["to"]) == 2 and all(eye.at(shape).sees(pt(a), part, cam, cuts) for g in fork["to"] for a in g), "both prongs of the stator vanes go to vanes in view")
    # forks: two prongs from one point, or nothing
    r = [600, 100, 660, 115]
    J = {"starts": RO.name_starts(r, 1), "own": r, "targets": [[{"p": (600, 220), "k": 0}], [{"p": (660, 220), "k": 0}]]}
    got = RO.name_lines(J, {"rects": [], "circle": None}, [])
    bad += say(got and len(got[0]) == 2 and got[0][0][0] == got[0][1][0], "a fork leaves the text at one point")
    got = RO.name_lines(J, {"rects": [(640, 150, 700, 200), (500, 150, 610, 200)], "circle": None}, [[(560, 210), (700, 210)]])
    bad += say(got is None, "a fork that cannot reach every piece is not drawn in part")
    return bad


def spec_coverage(seen):
    """Every key set the validator accepted (seen while checking every example and every case) must be one of the
    sections of scripts/fields.py, and reference/spec.md must hold the tables written from them."""
    import fields
    import spec_tables
    known = set(fields.key_sets().values())
    missing = [(sorted(k), p) for k, p in seen.items() if k not in known]
    ok = not missing
    for keys, path in missing:
        print("FAIL  spec coverage: the keys accepted at %s are not a section of scripts/fields.py: %s" % (path, ", ".join(keys)))
    text = spec_tables.SPEC.read_text(encoding="utf-8")
    if spec_tables.render(text) != text:
        print("FAIL  spec coverage: reference/spec.md tables are out of date (run py scripts/spec_tables.py)")
        ok = False
    for sid, title, rows, snip in fields.SECTIONS:
        for k, *_ in rows:
            if "`%s`" % k not in text:
                print("FAIL  spec coverage: key %s (%s) is not in spec.md" % (k, title))
                ok = False
    if ok:
        print("PASS  spec coverage: %d key sets seen, all documented in spec.md" % len(seen))
    return 0 if ok else 1



def lens_gate_tests():
    """the close-up gate: every close-up of the jet example passes; the unreadable close-ups of a blender page
    (the dial, the coupling, the drink) fail; and a fix the build suggests really makes the build pass"""
    import lens as LN
    import outline as OL
    bad = 0
    d = json.loads((ROOT / "examples" / "jet-engine.json").read_text(encoding="utf-8"))
    OL.set_orientation(d)
    R = validate.Report(); out = copy.deepcopy(d); validate.resolve(R, out, OL.extent(out))
    for i, st in enumerate(out["steps"]):
        f = LN.gate_fails(LN.measure_view(out, st["lens"], set(st["zone"])))
        ok = not f
        print(("PASS" if ok else "FAIL") + "  lens gate: jet close-up %d passes%s" % (i + 1, "" if ok else " (%s)" % f[0][1]))
        bad += not ok
    t4 = json.loads((HERE / "fixtures" / "blender-t4-built.json").read_text(encoding="utf-8"))
    OL.set_orientation(t4)
    for i, what in ((0, "the dial"), (2, "the coupling"), (4, "the drink")):
        f = LN.gate_fails(LN.measure_view(t4, t4["steps"][i]["lens"], set(t4["steps"][i]["zone"])))
        print(("PASS" if f else "FAIL") + "  lens gate: the unreadable close-up of %s fails%s" % (what, " (%s)" % f[0][1] if f else ""))
        bad += not f
    # a hand-set camera that looks away: the build refuses it with a measured fact, and its suggested fix builds
    h = json.loads((ROOT / "examples" / "jet-engine.json").read_text(encoding="utf-8"))
    cap = h["steps"][0]["lens"]["caption"]
    h["steps"][0]["lens"]["at"] = [5.2, 70.0, -48]
    R, _ = validate.validate(copy.deepcopy(h))
    msg = next((e for e in R.errors if e.startswith("steps/0/lens")), "")
    ok1 = "outside the circle" in msg or "covers only" in msg
    ok2 = False
    if "Leave eye, at and fov out" in msg:
        h["steps"][0]["lens"] = {"caption": cap}
        R2, _ = validate.validate(copy.deepcopy(h))
        ok2 = not any(e.startswith("steps/0/lens") for e in R2.errors)
    print(("PASS" if ok1 and ok2 else "FAIL") + "  lens gate: a hand-set close-up that looks away is refused, and the suggested fix builds" + ("" if ok1 and ok2 else " (%s)" % msg[:160]))
    bad += not (ok1 and ok2)
    return bad



def arrow_tests():
    """every turn arrow that the build draws points the way its part turns, and look.py sets its moments by what turns fastest"""
    import lens as LN
    import look
    import mech as MX
    import outline as OL
    import thumbs as TH
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  arrows: " + text + ("" if ok else ": %s" % (why,)))

    def goes(cam, o, line, way):
        """how the side of a turning thing that is nearer to the reader moves on the page: (right, down)"""
        toward = cam.z if cam.up else (-cam.z[1], cam.z[0], cam.z[2])      # (the page's own directions, in the machine's)
        k = sum(a * b for a, b in zip(toward, line))
        n = [a - k * b for a, b in zip(toward, line)]
        v = (line[1] * n[2] - line[2] * n[1], line[2] * n[0] - line[0] * n[2], line[0] * n[1] - line[1] * n[0])
        p = [o[i] + n[i] for i in range(3)]
        a, b = cam.project([p, [p[i] + 0.01 * way * v[i] for i in range(3)]])
        return b[0] - a[0], b[1] - a[1]
    for name, folder, spool in (("jar", "starters", "rotor"), ("round", "starters", "rotor"), ("hanging", "starters", "fan"), ("hand-tool", "starters", "rotor"), ("vacuum-cleaner", "examples", "rotor")):
        src, bad, seen = json.loads((ROOT / folder / (name + ".json")).read_text(encoding="utf-8")), [], 0
        for way in (1, -1):
            d = copy.deepcopy(src)
            d["spools"][spool]["dir"] = way
            _, out = validate.validate(d)
            if not out:         # (blades that would blow against the flow are refused)
                continue
            OL.set_orientation(out)
            cam, M = OL.Camera(0, 60), MX.Mech(out) if out.get("axes") else None
            for i, st in enumerate(out["steps"]):
                for m in (st.get("lens") or {}).get("marks") or []:
                    if m["type"] == "turn":
                        seen += 1
                        bad += [] if (m["to"] - m["from"]) * out["spools"][m["spool"]]["dir"] > 0 else ["the close-up of step %d with dir %d" % (i + 1, way)]
                for a in st["thumb"]["items"]:
                    if a["piece"] == "turn" and "liquid" not in st["zone"]:       # (a stirred liquid is drawn going one way always)
                        seen += 1
                        if M:       # the last wheel of the zone is the large one: the shaft that the gears turn
                            s = "slow" if st["zone"] != ["motor"] else spool
                            F, o = M.frames[out["spools"][s]["axis"]]
                            q = goes(cam, o, [F[k][1] for k in range(3)], 1 if M.rate[s] > 0 else -1)
                        else:
                            q = goes(cam, (0, 0, 0), (0, 1, 0), way)
                        t = [math.radians(a[k]) for k in ("from", "to")]
                        r = (a["rx"] * (math.cos(t[1]) - math.cos(t[0])), a["ry"] * (math.sin(t[1]) - math.sin(t[0])))
                        bad += [] if r[0] * q[0] + r[1] * q[1] > 0.7 * math.hypot(*r) * math.hypot(*q) else ["the thumbnail of step %d with dir %d" % (i + 1, way)]
        say(seen >= 3 and not bad, "%s: close-ups and thumbnails turn as the part does" % name, bad or "only %d arrows" % seen)
    # seen along its line, a wheel turns clockwise or not
    OL.set_orientation({"orientation": "upright"})
    cam = OL.Camera(0, 60)
    a, b = (TH.turn_arrow(cam, tuple(k * x for x in cam.z), 50, 26, 20, 20) for k in (1, -1))
    c = [TH.turn_arrow(cam, tuple(0.8 * z + 0.6 * k * x for z, x in zip(cam.z, cam.x)), 50, 26, 20, 20) for k in (1, -1)]
    say(all(q["from"] > q["to"] and q["rx"] < q["ry"] for q in c), "one that nearly faces them turns the same way seen from the left and from the right", c)
    say(a["to"] < a["from"] and b["to"] > b["from"] and a["rx"] == a["ry"], "a wheel that faces the reader gets a round arrow, anticlockwise when its line points at them", (a, b))
    # a part that swings round more than once: the arrow is the beginning of its way, not a leap across it
    OL.set_orientation({})
    d = {"parts": [{"id": "a", "move": {"by": "play", "turn": 1800, "line": [[0, 0, 0], [0, 1, 0]]}, "shapes": [{"type": "cylinder", "name": "x", "at": [3, 0, 0], "radius": 0.2, "length": 0.5, "material": "casing"}]}]}
    P = [LN._move_marks(dict(d, parts=[dict(d["parts"][0], move=dict(d["parts"][0]["move"], turn=t))]), {}, {"a"})[0]["points"] for t in (1800, -1800)]
    step = [[(q[2] - p[2] + 180) % 360 - 180 for p, q in zip(L, L[1:])] for L in P]
    say(all(0 < x < 90 for x in step[0]) and all(-90 < x < 0 for x in step[1]), "a part that swings round many times gets an arrow the way it sets out", step)
    # moments of the running page
    load = lambda n: json.loads((ROOT / "examples" / (n + ".json")).read_text(encoding="utf-8"))
    say((look.gap_of(load("petrol-engine")), look.gap_of(load("blender")), look.gap_of(load("kettle"))) == (0.056, 0.028, 0.5), "look.py --moments: the fastest shaft sets the time between two pictures", [look.gap_of(load(n)) for n in ("petrol-engine", "blender", "kettle")])
    shell, player = [(ROOT / "assets" / "runtime" / f).read_text(encoding="utf-8") for f in ("shell.html", "player-3.js")]
    say(shell.count("<head>") == 1 and all(w in player for w in ("  goStep,", "paintPictures:", "zoom:(x,y,k)", "data:() => DATA", "dbg:{parts, scene, renderer, LENS, camera")), "look.py --moments finds in the page what it works with")
    text, size = look.sheet("x.html", [("a", "#moment=0,0,0.1,3,0"), ("b", "#moment=0,1,0.1,3,0"), ("c", "#moment=0,2,0.1,3,0")], k=0.8, across=3, more="<!--dots-->")
    say(text.endswith("<!--dots-->") and size == (3072, 662), "look.py --moments puts three moments in a row", size)
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        wrong = [look.main(["", "x.html", "--moments"] + m) for m in (["--shut"], ["--step", "ten"], ["0"], ["50"])]
    say(wrong == [2] * 4, "look.py --moments refuses what does not go with it", wrong)
    # what is chopped stays chopped
    q = load("blender")["motion"]
    say(q["quantities"][q["gauges"][1]["of"]]["type"] == "latch", "the blender's gauge of what is chopped never falls")
    return failed



def chain_tests():
    """a chain round toothed wheels placed by x, y and z, as the build lays it out and as the page runs it; and a stirred liquid"""
    import shutil
    import subprocess
    import tempfile
    import free as FR
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  chain: " + text + ("" if ok else ": %s" % (why,)))
    wheel = lambda n, at, z, **k: dict({"type": "solid", "form": "gear", "name": n, "at": at, "teeth": z, "radius": z / 8, "depth": 0.3, "material": "steel"}, **k)
    three = [("a", [0, 0, 0], 16), ("b", [12, 0, 0], 32), ("c", [6, 7, 0], 12)]

    def page(wheels, around, turns=0.5, change=None, **more):
        d = {"format": "illustrate/1", "space": "xyz", "orientation": "upright", "motion": {"play": {"seconds": 4}}, "parts": [
            {"id": "p" + n, "name": n, "move": {"belt": "chain"} if i else {"turns": turns, "hinge": {"at": at, "toward": "front"}}, "shapes": [wheel(n, at, z)]} for i, (n, at, z) in enumerate(wheels)]
            + [{"id": "chain", "name": "Chain", "shapes": [dict({"type": "solid", "form": "chain", "name": "chain", "around": around, "material": "steel"}, **more)]}]}
        if change:
            change(d)
        R = validate.Report()
        FR.expand(R, d, validate.check_keys)
        return R, d

    def teeth(sh, turned=0.0):
        """the directions of a wheel's teeth in space, from its middle, once it has turned so far about z"""
        M, z = sh["places"][0], len(sh["pieces"][0]["outline"]) // 6
        a = math.degrees(math.atan2(M[4], M[1]))
        return [(a + turned + 360 * k / z) % 360 for k in range(z)], z, (M[9], M[10])
    ratio = lambda d, k: next(e["turns"] for p in d["parts"] if p["id"] == k for e in p["move"]["each"])
    idler = [("a", [0, 0, 0], 16), ("b", [12, 0, 0], 32), ("i", [5, -2.7, 0], 10)]
    cases = {"two wheels": (three[:2], ["a", "b"]), "three wheels": (three, ["a", "b", "c"]), "a tensioner outside": (idler, ["a", "b", {"gear": "i", "outside": True}]),
             "the same the other way round": (idler, ["a", {"gear": "i", "outside": True}, "b"])}
    for text, (W, around) in cases.items():
        for turns in (0.5, -0.5):
            R, d = page(W, around, turns)
            if R.errors or R.warnings:
                say(False, text, (R.errors + R.warnings)[:2])
                continue
            sh = d["parts"][-1]["shapes"][0]
            r, L = sh["runs"], sum(math.dist(p, q) for p, q in zip(sh["runs"]["line"], sh["runs"]["line"][1:] + sh["runs"]["line"][:1]))
            say(all(abs(ratio(d, "p" + n) - turns * W[0][2] / z * (-1 if n == "i" else 1)) < 1e-4 for n, _, z in W[1:]) and abs(r["r"] * 2 * math.pi - W[0][2] * r["link"][0]) < 1e-3
                and abs(L - r["count"] * r["link"][0]) < 0.02 and abs(r["link"][0] / (math.pi / 4) - 1) < 0.02,
                "%s: speeds and directions go by the teeth, and a turn draws as many links along as its wheel has teeth" % text, (r["count"], r["link"], L))
            if not shutil.which("node"):
                continue
            with tempfile.TemporaryDirectory() as t:
                f = pathlib.Path(t) / "d.json"
                f.write_text(json.dumps(d), encoding="utf-8")
                got = subprocess.run(["node", str(HERE / "running.mjs"), "chain", str(f)], capture_output=True, text=True, encoding="utf-8")
            if got.returncode:
                say(False, "the page's own chain runs", got.stderr[-300:])
                continue
            got, worst = json.loads(got.stdout)[0], 0.0
            for by, links in zip((0, 50, 400), got["links"]):      # the first wheel anticlockwise so far, in degrees
                for i, p in enumerate(d["parts"][:-1]):
                    A, z, o = teeth(p["shapes"][0], by * ratio(d, p["id"]) / turns)
                    on = [q for q in links if abs(math.dist(q[:2], o) / (z / 8) - 1) < 0.055]
                    for q in on:
                        a = math.degrees(math.atan2(q[1] - o[1], q[0] - o[0]))
                        worst = max(worst, min(abs((a - b + 180) % 360 - 180) for b in A) * z / 360)
                    worst = max(worst, 9.0 * (not on))
            say(got["sound"] and worst < 0.3, "%s: on the page every link on a wheel stands over a tooth, at rest and after 50 and 400 degrees (off by at most %.2f of a tooth)" % (text, worst), worst)
    # what is refused, and what the message says to do
    no = [("a wheel beside the others", three[:2], ["a", "b"], lambda d: d["parts"][1]["shapes"][0].update(at=[12, 0, 1]), ["1.00 beside 'a'", "[12.0, 0.0, 0.0]"]),
          ("teeth of another size", three[:2], ["a", "b"], lambda d: d["parts"][1]["shapes"][0].update(radius=3), ["one chain cannot fit both", '"radius": 4 for its 32 teeth', '"teeth": 24']),
          ("a wheel inside the loop", [three[0], three[1], ("c", [6, 0.3, 0], 8)], ["a", "b", "c"], None, ["passes the wheel 'c'", '"outside": true']),
          ("a wheel the chain hardly touches", [three[0], ("b", [12, 0, 0], 16), ("c", [6, 1.6, 0], 8)], ["a", "b", "c"], None, ["hardly lies on it", "45 at least", "outward"]),
          ("wheels too close", [three[0], ("b", [6.2, 0, 0], 32)], ["a", "b"], None, ["stand too close"]),
          ("shafts at an angle", three[:2], ["a", "b"], lambda d: d["parts"][1]["shapes"][0].update(toward="up"), ["cannot twist"]),
          ("a part in place of its wheel", three[:2], ["pa", "b"], None, ["'pa' is no toothed wheel", "names its wheel, 'a'"]),
          ("wheels written as those of a belt", three[:2], [{"at": [0, 0, 0], "radius": 2, "on": "pa"}, {"at": [12, 0, 0], "radius": 4, "on": "pb"}], None, ["names 2 to 8 toothed wheels", '"around": ["a", "b"]']),
          ("wheels too thick for its width", three[:2], ["a", "b"], lambda d: d["parts"][-1]["shapes"][0].update(width=0.3), ["no room for a wheel 0.3 thick"]),
          ("a chain that is repeated", three[:2], ["a", "b"], lambda d: d["parts"][-1]["shapes"][0].update(mirror="z"), ["takes no `mirror`"]),
          ("too many links", [("a", [0, 0, 0], 16), ("b", [120, 0, 0], 32)], ["a", "b"], None, ["at most 240"]),
          ("its first wheel driven by it", three[:2], ["a", "b"], lambda d: d["parts"][0].update(move={"belt": "chain"}), ["is driven by 'pa'"]),
          ("a chain in a part that moves", three[:2], ["a", "b"], lambda d: d["parts"][-1].update(move={"turns": 1, "hinge": {"at": [0, 0, 0]}}), ["runs with its wheels"])]
    for text, W, around, change, words in no:
        R, _ = page(W, around, change=change)
        say(len(R.errors) == 1 and all(w in R.errors[0] for w in words), "%s: refused once, with what to do" % text, R.errors[:3])
    R, d = page(three[:2], ["a", "b"], change=lambda d: d["parts"][1].pop("move"))
    say(not R.errors and any('"belt": "chain"' in w for w in R.warnings), "a wheel that does not go by its chain is warned about", R.errors + R.warnings)
    R, d = page(three[:2], ["a", "b"], change=lambda d: d["parts"][0].pop("move") and d["parts"][1].pop("move"))
    say(not R.errors and "on" not in d["parts"][-1]["shapes"][0]["runs"] and any("stands still" in w for w in R.warnings), "a chain whose first wheel stands still is drawn and warned about", R.errors + R.warnings)
    R, d = page(three[:2], ["a", "b"], 4)
    say(not R.errors and any("the eye cannot follow" in w for w in R.warnings), "a chain too fast to follow is warned about", R.errors + R.warnings)
    # the vanes of a wheel that throws outward
    d = json.loads((ROOT / "examples" / "water-pump.json").read_text(encoding="utf-8"))
    vanes = next(s for p in d["parts"] for s in p["shapes"] if s.get("name") == "vanes")
    say(vanes["curve"] * d["spools"][vanes["spool"]]["dir"] < 0, "the pump's vanes trail the way the wheel turns", vanes)
    vanes["curve"] = 200
    say(any(e.startswith("parts/") and "/curve" in e for e in validate.validate(d)[0].errors), "a vane that would go more than a third of the way round is refused")
    # a pouring lip grows outward from its rim, in the page as in the build
    import outline as OL
    lip = {"type": "spout", "at": [5, 20, 0], "length": 2, "width": 1.5, "material": "glass"}
    out = [q[2] for q in OL.sample_parts({"parts": [{"id": "lip", "shapes": [lip]}]}, 0.5, 12)]
    js = (ROOT / "assets" / "runtime" / "player-1.js").read_text(encoding="utf-8")
    say(min(out) > 4.99 and max(out) > 6.99 and "geo:spoutGeo(sh), axis:'radial', anchor:'base'" in js, "a spout begins at its rim and points outward", (min(out), max(out)))
    # a liquid goes round with what stirs it
    ways = {}
    for way in (1, -1):
        d = json.loads((ROOT / "examples" / "blender.json").read_text(encoding="utf-8"))
        d["spools"]["rotor"]["dir"] = way
        R, d = validate.validate(d)
        if R.errors:
            say(False, "the blender with its blades turning the other way", R.errors[:1])
            return failed
        sh = next(s for p in d["parts"] for s in p["shapes"] if s["type"] == "contents")
        marks = [m["points"] for s in d["steps"] for m in s["lens"].get("marks") or [] if m.get("kind") == "liquid"]
        ways[way] = (sh.get("way"), [1 if m[-1][2] > m[0][2] else -1 for m in marks])
        if shutil.which("node"):
            with tempfile.TemporaryDirectory() as t:
                f = pathlib.Path(t) / "d.json"
                f.write_text(json.dumps(d), encoding="utf-8")
                got = subprocess.run(["node", str(HERE / "running.mjs"), "whirl", str(f)], capture_output=True, text=True, encoding="utf-8")
            on, back = json.loads(got.stdout)[0] if not got.returncode else ([0], [0])
            say(all(5 < way * v < 60 for v in on) and all(5 < -way * v < 60 for v in back), "with `dir` %d the page's drink and fruit go round with the blades, and back when they run back" % way, got.stderr[-300:] or (on[:4], back[:4]))
    say(ways[1][0] is None and ways[-1][0] == -1 and set(ways[1][1]) == {1} and set(ways[-1][1]) == {-1}, "a liquid knows which way it is stirred, and the marks of its whirl go that way", ways)
    return failed


def outside_tests():
    """the outside of a limb round its joint (`flesh` of a tube): what the build makes of it, and what is refused"""
    import joint as JT
    import outline as OL
    import soft as SF
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  the outside of a limb: " + text + ("" if ok else ": %s" % (why,)))

    def limb(d):
        return next((sh for p in d["parts"] for sh in p["shapes"] if "flesh" in sh or sh.get("name") == "limb"), None)

    def tried(change):
        d = start.load("joint")
        change(d, limb(d))
        return validate.validate(d)
    R, out = tried(lambda d, sh: None)
    sh = limb(out)
    say(not R.errors and set(sh["flesh"]) == {"skin", "fat"} and 0 < sh["flesh"]["skin"] < sh["flesh"]["fat"] < 0.2 * max(sh["radii"]) and sh["ends"] == ["cut", "cut"], "the starter joint has one, with skin, fat and two flat ends", R.errors[:2] or sh)
    say("taut" not in sh["tied"] and sh["tied"]["share"][0] == 0 and sh["tied"]["share"][-1] == 1, "it bends at the hinge and lies still along either bone", sh["tied"])
    say(out["extent"][2] >= 1.1 * max(sh["deeps"]), "the cut comes in from before its skin", out["extent"])
    dist, room = JT.hollow(sh, SF.along(OL.Frame(out), sh, 0.3))
    mid = JT.loc(sh["path"][1])
    say(room(mid) and dist(mid) > 0 and dist((mid[0] + sh["radii"][1] - 0.1, mid[1], mid[2])) == 0 and dist((mid[0] + 9, mid[1], mid[2])) > 4, "its skin is solid, and it has room inside", (room(mid), dist(mid)))
    was = [list(q) for q in sh["path"]]

    def other_way(d, sh):
        sh["path"].reverse()
        sh["radius"].reverse()
        sh.update(tied={"from": "lower"}, flesh={"skin": 0.3})
    R, out = tried(other_way)
    sh = limb(out)
    say(not R.errors and sh["path"] == was and sh["tied"]["to"] == "lower" and sh["flesh"]["skin"] == 0.3 and "fat" in sh["flesh"], "it may be written from either end, and says how thick a coat is", R.errors[:2] or sh["path"])
    for change, words, text in (
            (lambda d, sh: sh.pop("tied"), "is tied to the bone that turns", "one that no bone holds"),
            (lambda d, sh: sh.update(tied={"to": "upper"}), "is tied to the bone that turns", "one tied to the bone that stands still"),
            (lambda d, sh: sh.update(path=sh["path"][:2], radius=sh["radius"][:2]), "three or more points", "one of two points"),
            (lambda d, sh: sh.pop("cut"), "hides the whole joint", "one that is not cut open"),
            (lambda d, sh: sh.update(flesh={"skin": 0}), "flesh is true, or", "skin without a thickness"),
            (lambda d, sh: sh.update(flesh="yes"), "flesh is true, or", "a word for it"),
            (lambda d, sh: d["parts"][-1]["shapes"].append(dict(copy.deepcopy(sh), name="second")), "a joint has one outside", "a second one"),
            (lambda d, sh: d["parts"][1].update(move=[d["parts"][1]["move"], dict(d["parts"][1]["move"], swing=20)]), "bends about one hinge", "one round two hinges")):
        e = tried(change)[0].errors
        say(any(words in x for x in e), "%s is refused" % text, e[:2])
    d = start.load("organ")
    d["parts"][0]["shapes"].append({"type": "tube", "path": [[1, 1, 0], [1, 3, 0], [1, 5, 0]], "radius": [1, 1, 1], "material": "skin", "flesh": True})
    e = validate.validate(d)[0].errors
    say(any("placed by x, y and z" in x for x in e), "and so is one in a file described round an axis", e[:2])
    return failed

def trunk_tests():
    """a limb that leaves the trunk (`trunk` of a tube with `flesh`): the block of the body beside it, and what is refused"""
    import joint as JT
    import outline as OL
    import soft as SF
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  a limb at the trunk: " + text + ("" if ok else ": %s" % (why,)))

    def tried(change=lambda d, sh, mv: None, swing=-45, joint="hip", middle="right", only=True):
        d = start.load("joint")
        sh = next(sh for p in d["parts"] for sh in p["shapes"] if "flesh" in sh)
        mv = next(p["move"] for p in d["parts"] if "move" in p)
        mv["swing"], k = swing, 1.0 if joint == "hip" else 0.64
        sh.update(path=[[0, 0, 0], [-1.2 * k, -5 * k, 0], [-2 * k, -11 * k, 0], [-2.4 * k, -17 * k, 0]], radius=[8.4 * k, 8.3 * k, 7.6 * k, 6.8 * k], trunk={"joint": joint, "middle": middle})
        change(d, sh, mv)
        if only:        # the trunk alone, looked at without the rest of the page
            R = validate.Report()
            JT.check_trunk(R, "limb", d, sh)
            return R, None, JT.block(d, sh)
        R, out = validate.validate(d)
        return R, out, next((s for p in out["parts"] for s in p["shapes"] if s.get("flesh")), None) if out else None
    R, out, sh = tried(only=False)
    t = sh and sh["trunk"]
    say(not R.errors and t and set(t) == {"limbs", "points", "blend", "fold", "first", "planes"} and [p[:3] for p in t["planes"]] == [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]] and sh["radii"][0] == sh["deeps"][0] == 8.4, "a hip has a block of the body beside it, cut toward the middle and above", R.errors[:2] or t)
    if t:
        dist, room = JT.hollow(sh, SF.along(OL.Frame(out), sh, 0.5))
        x, y = t["planes"][0][3], t["planes"][1][3]
        say(room((x - 3, y - 3, 0)) and dist((x + 5, y - 3, 0)) >= 4.9 and dist((x - 3, y + 5, 0)) >= 4.9, "there is room in the block, and nothing of it beyond its flat sides", (dist((x + 5, y - 3, 0)), dist((x - 3, y + 5, 0))))
        say(out["extent"][2] >= max(math.hypot(q[0], q[2]) for q in JT.trunk_points(sh)) and any("cut flat at x = 8 and y = 13" in n for n in R.notes), "the cut comes in from before it, and the build says where it ends", (out["extent"], R.notes[:3]))
    for kw, sides, text in (
            (dict(swing=45, middle="left"), [[-1, 0, 0], [0, 1, 0]], "a left hip"),
            (dict(swing=110, middle="away"), [[0, 0, -1], [0, 1, 0]], "a hip seen from the side"),
            (dict(swing=-90, joint="shoulder", only=False), [[1, 0, 0], [0, -1, 0]], "a shoulder, cut below")):
        R, out, sh = tried(**kw)
        say(not R.errors and sh and [list(p[:3]) if out else list(p[0]) for p in (sh["trunk"] if out else sh)["planes"]] == sides and not any("swings no more" in w for w in R.warnings), text + " builds", R.errors[:2] or R.warnings)
    B = [JT.block({"parts": [{"id": "b", "move": {"swing": s, "hinge": {"at": [0, 0, 0], "toward": "front"}}}]}, {"path": [[0, 0, 0]], "radius": [8.4], "tied": {"to": "b"}, "trunk": {"joint": "hip", "middle": "away"}}) for s in (100, -100)]
    say(B[0]["limbs"][2]["path"][0][0] < 0 < B[1]["limbs"][2]["path"][0][0], "seen from the side it faces the way the limb swings", [b["limbs"][2]["path"][0] for b in B])
    for kw, change, words, text in (
            ({}, lambda d, sh, mv: sh.update(trunk={"joint": "knee", "middle": "right"}), "trunk is {", "a joint that has no trunk"),
            ({}, lambda d, sh, mv: sh.update(trunk={"joint": "hip"}), "trunk is {", "one without its middle"),
            ({}, lambda d, sh, mv: sh.update(trunk="hip"), "trunk is {", "a word for it"),
            ({}, lambda d, sh, mv: sh["trunk"].update(front="left"), "cannot face the way its middle lies", "a body that faces its own middle"),
            ({}, lambda d, sh, mv: sh.pop("flesh"), "belongs to the outside of a limb", "one without `flesh`"),
            ({}, lambda d, sh, mv: sh["path"].__setitem__(0, [0, 11, 0]), "drawn from its joint down", "a limb that begins above its joint"),
            ({}, lambda d, sh, mv: sh["trunk"].update(ends=[14, 13]), "cannot be cut there", "a block beyond the middle of the body"),
            ({"swing": 45}, lambda d, sh, mv: None, "through the trunk", "a limb that swings the wrong way")):
        e = tried(change, **kw)[0].errors
        say(any(words in x for x in e), "%s is refused" % text, e[:2])
    R = tried(swing=-80)[0]
    say(any("no more than 50 degrees out to the side" in w and "\"swing\": -50" in w for w in R.warnings), "a hip that goes too far out is told how far, and which view bends it forward", R.warnings[:3])
    return failed


def measure_tests():
    """the table of measures of the body (reference/measures.json), and what the build says of a drawing beside it. No network: that
    each quote stands on its page is looked up by py scripts/quotes.py reference/measures.json"""
    import measures as MS
    import quotes as Q
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  measures: " + text + ("" if ok else ": %s" % (why,)))
    T, bad = MS.table(), []
    used = set()
    for k, t in T["structures"].items():
        for m in t["measures"]:
            for f in m["from"]:
                used.add(f["source"])
                nums = {float(x) for x in re.findall(r"\d*\.?\d+", " ".join(f["quote"] if isinstance(f["quote"], list) else [f["quote"]]))}
                if f["as"] not in MS.AS or not 0 < f["is"][0] <= f["is"][1] or m["unit"] not in ("mm", "degrees", "times") or f["as"] != "sd" and any(not any(abs(v * z - n) < 1e-6 for n in nums for z in (1, 0.1)) for v in f["is"]) or len(nums) < 2:
                    bad.append((k, m["name"], f["source"]))
        bad += [(k, a) for a in t.get("ask", []) if not set(a) <= set(MS.rows(k))]
        bad += [(k, m["back"]) for m in t["measures"] if m.get("back", m["name"]) not in MS.rows(k)]
        bad += [(k, "listed in %d bytes" % len(MS.listed(k).encode("utf-8")))] if len(MS.listed(k).encode("utf-8")) > 2000 else []
    say(not bad and used == set(T["sources"]) and all(set(v) == {"name", "url", "who", "rights"} and v["url"].startswith("https://") for v in T["sources"].values()), "every range has a source, and stands in that source's words", bad or used ^ set(T["sources"]))
    say(MS.FILE.stat().st_size <= 50000 and MS.FILE.with_name("measures-credits.md").read_text(encoding="utf-8") == MS.credits(), "the table is small, and its credits name every source", MS.FILE.stat().st_size)
    got = list(Q.sources(T))
    say(len(got) == sum(len(m["from"]) for t in T["structures"].values() for m in t["measures"]) and all(s["url"] and s["quote"] for _, s in got), "its quotes can be looked up like those of a subject", len(got))
    say(Q.door("https://en.wikipedia.org/wiki/Knee") == "https://en.wikipedia.org/wiki/Knee" and "db=pmc" in Q.door("https://pmc.ncbi.nlm.nih.gov/articles/PMC6780862/") and "id=33048245" in Q.door("https://pubmed.ncbi.nlm.nih.gov/33048245/"), "an article of the medical library is read where programs may read it")
    names = {"The knee joint": "knee", "Human heart": "heart", "How the left kidney works": "kidney", "the eye": "eye", "Artificial knee": None, "Ear thermometer": None, "Vacuum cleaner": None, "The spleen": None, "Needle eye": None}
    say({n: MS.called(n) for n in names} == names, "a title names a structure of the table, or none", {n: MS.called(n) for n in names})

    def swing(what, v, **more):
        d = start.load("joint")
        d["likeness"]["structure"] = what
        next(p for p in d["parts"] if "move" in p)["move"].update(dict({"swing": v}, **more))
        R = validate.Report()
        MS.look(d)
        MS.swings(R)
        return R
    both = {"when": [[0, 0.3], [0.3, 1], [0.6, 0], [1, 0.3]]}
    say(not swing("knee", 140).warnings and not swing("knee", -140).warnings and not swing("finger", 100).warnings and not swing("ankle", -62, **both).warnings and not swing("ankle", 62).warnings, "a joint that goes as far as in life gets no warning")
    w = swing("elbow", 118).warnings
    say(len(w) == 1 and "here bending 118 degrees, in life bending 144 to 150" in w[0], "a swing is not taken for a turn about the length of the limb", w)
    w = swing("knee", 110).warnings
    say(len(w) == 1 and w[0].startswith("parts/") and "here bending 110 degrees, in life bending 132 to 148 (CDC" in w[0] and '"swing": 140' in w[0], "one that does not is told the range, the source and what would be true", w)
    w = swing("ankle", -30, **both).warnings
    say(len(w) == 1 and "toes up" in w[0] and "toes down" in w[0] and "with its rest at" in w[0], "a joint that goes both ways is held against both", w)
    R = swing("shoulder", 90)
    say(not R.warnings and "shoulder blade" in str(R.notes) and swing("shoulder", 220).warnings, "an arm lifted on a shoulder blade that stands still is no fault", (R.warnings, R.notes))

    def told(change, kind="joint"):
        d = start.load(kind)
        change(d)
        return validate.validate(d)[0]
    pair = lambda **k: dict({"measure": ["thigh bone depth", "shin bone depth"], "of": ["upper-bone", "wide"], "to": ["lower-bone", [0, -3, 0]]}, **k)
    of_knee = lambda *p: lambda d: d["likeness"].update(structure="knee", proportions=list(p))
    R = told(of_knee(pair(to=["upper-bone", "high"])))
    say(not R.errors and any("likeness/proportions/0" in w and "in life 0.98 to 1.37 (Clin Orthop Surg" in w for w in R.warnings), "two sizes of the table are compared without a source of one's own", R.errors or R.warnings)
    for change, needle, text in ((of_knee(pair(measure=["thigh", "shin"])), "measure names two sizes of the table", "a size that the table has not is refused"),
                                 (of_knee(pair(to=["lower-bone", [50, 0, 0]])), "no limb of 'lower-bone' runs through that place", "so is a place outside the limb"),
                                 (of_knee({"of": ["upper-bone", "wide"], "to": ["lower-bone", "wide"]}), "required key 'source' is missing", "without a measure the source is still asked for"),
                                 (of_knee({"measure": ["thigh bone depth", "shin bone depth"], "to": ["lower-bone", "wide"]}), "required key 'of' is missing", "a measure of nothing is told so"),
                                 (lambda d: d["likeness"].update(structure="spine"), "the table of measures has no structure 'spine'", "a structure must be one of the table")):
        R = told(change)
        say(any(needle in e for e in R.errors), text, R.errors[:3])
    say(MS.wanted({"likeness": {"knownBy": []}}) and [MS.NOW.clear(), MS.NOW.update(structure="knee"), MS.wanted({"likeness": {}})][2][0] and not [MS.NOW.update(structure="kidney"), MS.wanted({"likeness": {"of": "rind-body"}})][1], "a page of the body without a proportion is asked for one")
    return failed


def cause_tests():
    """a message names what is really in the way, and what it advises has been tried"""
    import body as BD
    import joint as JT
    import lens as LN
    import mech as MX
    import outline as OL
    import start
    failed = 0

    def say(ok, text, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  causes: " + text + ("" if ok else ": %s" % (why,)))

    def check(kind, change):
        d = start.load(kind)
        change(d)
        R, out = validate.validate(d)
        return R, out
    part = lambda d, k: next(p for p in d["parts"] if p["id"] == k)
    shape = lambda d, k: next(sh for p in d["parts"] for sh in p["shapes"] if sh.get("name") == k)
    has = lambda L, *words: any(all(w in t for w in words) for t in L)

    # rows of blades beside a second shaft
    snip = json.loads(re.search(r"```json\n(.*?)```", start.sections("spec.md")["Gears in a machine that lies down"], re.S).group(1))

    def geared(d, spool="rotor", hub=None):
        d["parts"].append({"id": "gears", "name": "Gears", "shapes": copy.deepcopy(snip["shapes"])})
        d.update({k: copy.deepcopy(v) for k, v in snip.items() if k != "shapes"}, flows=[])
        part(d, "case")["shapes"].append({"type": "revolve", "name": "front", "profile": [[0, -0.3], [3.4, -0.3], [3.4, 0.1], [0, 0.1]], "whole": True, "material": "casing"})
        part(d, "shaft")["shapes"][0]["profile"][0][1] = 1
        part(d, "wheel")["shapes"] = [{"type": "blades", "name": "row", "at": 5.2, "count": 5, "chord": [0.7, 0.7], "stagger": [40, 60], "thickness": 0.1, "hub": 0.4, "tip": 1.4, "material": "brass", "spool": spool}] + (hub or [])
        for k in ("names", "labels"):
            d[k] = [q for q in d[k] if q["part"] != "wheel"]
        for q in d["steps"]:
            q.pop("flows", None)
    row = {"type": "blades", "name": "row", "at": 5.2, "count": 5, "spool": "rotor"}
    machine = {"parts": [], "spools": dict(snip["spools"], loose={"speed": "spin", "max": 1, "dir": 1}), "cut": {"layers": {"case": [-105, 45], "core": [-100, 10]}}}

    def placed(sh):
        R = validate.Report()
        MX.check_place(R, validate.Ctx(machine), "x", sh, snip["axes"], snip["links"], {"rotor", "slow"})
        return R.errors
    say(not placed(row), "a row of blades turns with the spool on the axis `main`", placed(row))
    e = placed(dict(row, spool="slow"))
    say(has(e, "turns about 'tool'", '"spool": "rotor"') and len(e) == 1, "on another shaft it is refused, with the spool that will do", e)
    e = placed({"type": "blades", "name": "row", "about": "tool"})
    say(has(e, "takes no", "about") and len(e) == 1, "a row that stands still names no axis", e)
    e = placed({"type": "revolve", "name": "ring", "about": "tool", "profile": [[0.5, 0], [1, 0], [1, 1]]})
    say(has(e, '"clip": "case"', "core"), "a turned shape off the axis is told the file's own cut layers", e)
    R, out = check("round", geared)
    say(out and not has(R.errors, "blades"), "and such a machine builds", R.errors[:2])

    def nosed(d):
        geared(d, hub=[{"type": "lathe", "name": "nose", "profile": [[0.4, -1.8], [0.9, -1.6], [0.9, -0.9], [0.4, -0.8]], "spool": "own", "material": "brass"}])
        d["spools"]["own"] = {"speed": "spin", "max": 0.9, "dir": 1}
        shape(d, "rod")["profile"][0][1] = -1.4
        shape(d, "front")["profile"] = [[0.33, -0.3], [3.4, -0.3], [3.4, 0.1], [0.33, 0.1]]
    R, out = check("round", nosed)
    say(has(R.errors, "runs through 'nose'", "with no hole", '"revolve"', '"spool": "rotor"'), "a shaft in a turned shape without a hole: the message says to bore it, or to let both turn as one", R.errors[:2])

    # a subject in solid tissue
    def deep(d):
        part(d, "artery")["shapes"].append({"type": "tube", "name": "coil", "path": [[2.4, 2.2, -0.9], [3, 1.6, -0.9], [3.6, 1.2, -0.9]], "radius": [0.35, 0.35, 0.3], "material": "vein"})
        d["steps"][0]["lens"] = {"look": ["coil"], "caption": "The coil in the rind"}
    R, _ = check("solid-organ", deep)
    say(has(R.errors, "lies inside the solid 'rind-body'", '"hollows"'), "a close-up of a piece in solid tissue names that tissue and asks for a hollow round it", R.errors[:2])
    m = {"unob": 0.1, "front": {"wall": 60, "a": 5, "b": 5}}
    d = {"parts": [{"id": "case", "shapes": [{"name": k, "type": "ring"} for k in ("wall", "a", "b", "c", "it")]}]}
    keep, LN.measure_view, ext, OL.extent, some, LN._extent = LN.measure_view, lambda *a: m, OL.extent, lambda d: (0, 10, 5), LN._extent, lambda *a: []
    try:
        one_, two, none = [LN.buried(d, {}, {"it"}) for m["front"] in ({"wall": 60, "a": 5, "b": 5}, {"wall": 40, "a": 35, "b": 25}, {"wall": 25, "a": 25, "b": 25, "c": 25})]
    finally:
        LN.measure_view, OL.extent, LN._extent = keep, ext, some
    say(one_[0] == ["wall"] and two[0] == ["wall", "a"] and none is None, "one or two things that hide most of a subject are named, many are not", (one_, two, none))

    # the wall of a hollow is seen from within it
    R, out = check("solid-organ", lambda d: (d["likeness"].update(knownBy=["rind-body", "basin", "duct"]), d["names"].__setitem__(2, {"part": "way-out", "shape": "basin", "name": "Basin"})))
    say(out and not has(R.warnings, "basin") and any(n["name"] == "Basin" for n in out["names"]), "a hollow that lies open can be named and is known by its wall", R.errors + R.warnings)
    lone = copy.deepcopy(start.load("solid-organ"))
    shape(lone, "rind-body")["hollows"][0]["part"] = "core"
    lone["names"] = [{"part": "core", "shape": "basin", "name": "Basin"}]
    R, out = validate.validate(lone)
    say(out and out.get("names"), "also when it belongs to another part than its body", R.errors[:1])

    # thin bodies
    thin = lambda r: lambda d: part(d, "artery")["shapes"].append({"type": "body", "name": "cord", "material": "artery", "loose": "it lies before the rest", "limbs": [{"path": [[-5, 5.4, 2.9], [-4.7, 0, 3.2], [-5, -5, 2.9]], "radius": r}]})
    W = [check("solid-organ", thin(r))[0].warnings for r in ([0.04] * 3, [0.2] * 3, [0.2, 0.2, 0.03])]
    say(has(W[0], "'cord' is thinner", "`tube`") and not has(W[1], "thinner") and not has(W[2], "thinner"), "a body thinner than the page can draw is warned of, a thin tip is not", [[t for t in w if "thinner" in t] for w in W])

    # the skin of a limb
    def bent(path):
        def change(d):
            s = next(sh for p in d["parts"] for sh in p["shapes"] if sh.get("flesh"))
            s["path"], s["radius"] = path, s["radius"][:1] + [s["radius"][2]] * (len(path) - 2) + s["radius"][-1:]
        return change
    low = [[-0.8, 8.3, 0], [-0.6, 4, 0], [-0.4, 0, 0], [-0.4, -3.4, 0], [4, -4, 0], [9, -4, 0]]
    R, _ = check("joint", bent(low))
    say(has(R.errors + R.warnings, "cannot follow this path", "beside the hinge"), "a limb whose path turns far below its hinge is told of", (R.errors + R.warnings)[:3])
    R, out = validate.validate(start.load("joint"))
    say(out and not has(R.warnings, "cannot follow"), "one that turns at the hinge is not", R.warnings)

    def both(d):
        k = next(p for p in d["parts"] if isinstance(p.get("move"), dict))
        k["move"] = [dict(k["move"], swing=20), dict(k["move"], swing=-20)]
    R, _ = check("joint", both)
    say(has(R.errors, "in one swing", "resting place", '"stops"'), "a limb with two swings is told how to draw one", R.errors[:2])
    sh = {"type": "tube", "name": "skin", "flesh": {"skin": 0.1, "fat": 0.3}, "path": [[0, 10, 0], [0, 0, 0], [0, -10, 0]]}
    P = JT.pushed({"parts": [{"id": "skin", "shapes": [sh]}, {"id": "bone", "shapes": []}]}, OL.Frame({}), [(2.0, 0.0, 0.0, "bone"), (2.0, 12.0, 0.0, "bone"), (3.0, 0.0, 0.0, "skin")])
    say(len(P) == 8 and abs(max(q[0] for q in P) - 2.4) < 1e-9, "the skin is reckoned with as far out as a moving bone pushes it", P)

    # the shape of the drawing, not its labels
    q = lambda x, y, k: (x, y, k)
    scene = type("S", (), {"views": [{"occ": {0: [q(300, 300, "a"), q(1030, 320, "flow in")]}}]})
    t = validate.one_way({"parts": [{"id": "a", "name": "Ear"}]}, scene, 0.95, 0.4)
    say("wide and low" in t[0] and "from 'Ear' to the flow 'in'" in t[0] and "not the labels" in t[0] and "standing" in t[1], "a wide low drawing is said to be one", t)

    # whose fault a small drawing is: measured with shorter labels, and with one fewer
    few = {"parts": [{"id": k, "name": k.title()} for k in "abc"], "steps": [{"zone": ["a", "b"]}], "labels": [{"part": k, "text": "It turns the wheel round and round%s." % (" again" * n)} for n, k in enumerate("abc")]}
    asked = lambda share: lambda L: share(len(L), max(len(l["text"].split()) for l in L))
    got = [validate.labels_hold(few, 0.3, asked(f)) for f in (
        lambda n, w: 0.6 if w <= 4 else 0.3, lambda n, w: 0.6 if n < 3 else 0.3, lambda n, w: 0.6 if n < 3 and w <= 4 else 0.3, lambda n, w: 0.33, lambda n, w: None)]
    say(got[0] and "are long" in got[0][0] and "60%" in got[0][0] and got[0][1].startswith("Shorten them, the longest first ('C', now 9 words"), "long labels that keep the drawing small are blamed for it", got[0])
    say(got[1] and "3 labels stand beside it" in got[1][0] and "without that of 'C'" in got[1][0] and "names" in got[1][1], "one label too many is, where shorter ones would not help", got[1])
    say(got[2] and "and they are long" in got[2][0] and "One of the two alone" in got[2][1], "both are, where it takes both", got[2])
    say(got[3:] == [None, None], "and none of them where the drawing would hardly grow", got[3:])
    small = lambda R: [w for w in R.warnings if w.startswith("view")]
    fixture = lambda n: json.loads((HERE / "fixtures" / n).read_text(encoding="utf-8"))
    ear = fixture("ear.json")
    ear["likeness"]["proportions"] = [{"measure": ["hammer length", "drum height"], "of": ["hammer", "high"], "to": ["drum-skin", "high"]}]
    R, out = validate.validate(ear)
    say(out and has(small(R), "wide and low", "Its own shape is the limit, not the labels"), "an ear from its funnel to its nerve is small by its own shape", R.errors[:1] + small(R))
    fan = fixture("ceiling-fan-six-labels.json")
    R, out = validate.validate(fan)
    say(out and has(small(R), "6 labels stand beside it", "'Capacitor'", "52%") and not has(small(R), "Its own shape"), "a ceiling fan is small by the number of its labels", R.errors[:1] + small(R))
    fan["labels"] = [l for l in fan["labels"] if l["part"] != "capacitor"]
    fan["names"].append({"part": "capacitor", "name": "Capacitor"})
    R, out = validate.validate(fan)
    say(out and not small(R) and has(R.notes, "fills 52% of the stage"), "and as large as the message says when its advice is taken", R.errors[:1] + small(R))
    R, out = check("hanging", lambda d: d.update(view={"distance": 190}))
    say(out and has(small(R), "the file sets view.distance"), "one set far off by hand is small by that", R.errors[:1] + small(R))
    R, out = check("hanging", lambda d: [l.update(text="Pushes refreshing currents steadily throughout the whole apartment underneath everybody sitting beneath the ceiling.") for l in d["labels"]])
    say(out and has(small(R), "are long", "cut to 4 words") and not has(small(R), "Its own shape"), "one with long labels is small by their length", R.errors[:1] + small(R))

    # what a circle shows of what it was asked to
    d = {"parts": [{"id": "wheel", "move": {"each": [{"turns": 1, "line": ([0, 0, 0], [0, 0, 1])}]}, "shapes": [{"type": "sphere", "name": "knob", "at": [5, 0, 90], "radius": 0.4, "material": "steel"}]}]}
    see = lambda at, far: {"eye": [math.hypot(at[0], far), 0, math.degrees(math.atan2(at[0], far))], "at": [abs(at[0]), 0, 90], "fov": 30}
    ext, OL.extent = OL.extent, lambda d: (-6, 6, 6)
    try:
        near, wide = LN.turned_away(d, {}, see([5, 0], 6), ["knob"]), LN.turned_away(d, {}, see([0, 0], 40), ["knob"])
        d["parts"][0]["move"]["each"][0]["when"] = [[0, 0], [0.5, 0], [0.6, 1]]
        rest = LN.turned_away(d, {"play": [0, 0.4]}, see([5, 0], 6), ["knob"])
    finally:
        OL.extent = ext
    say(near and near[0] == "knob" and near[1] < 0.05 and wide is None and rest is None, "a part that turns out of its close-up is found; one with its whole round in it, or at rest, is not", (near, wide, rest))
    d = {"parts": [{"id": "p", "shapes": [{"type": "sphere", "name": n, "at": [r, 0, 90], "radius": 0.4, "material": "steel"} for n, r in (("one", 5), ("two", 1), ("three", 5.5))]}]}
    ext, OL.extent = OL.extent, lambda d: (-6, 6, 6)
    try:
        got = LN.unseen(d, see([5, 0], 6), ["one", "two", "three"], {"keys": {"one": 200}})
    finally:
        OL.extent = ext
    say([(n, away) for n, _, away in got] == [("two", True), ("three", False)], "what `look` names and the circle does not show is said, outside it or hidden", got)
    d = start.load("free")
    d["lens"] = {"step": 2}
    say(has(validate.validate(d)[0].errors, '"opening": {"step": 2}'), "the step of the opening close-up is told its place")
    return failed


def language_tests():
    """a page in another language than English: its own words, the ones a file brings, and the checks of its texts"""
    import shutil
    import subprocess
    import tempfile
    import build
    import language as LA
    failed = 0

    def say(ok, what, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  language: " + what + ("" if ok else ": %s" % ascii(why)))
    T, rt = LA.TABLE, ROOT / "assets" / "runtime"
    holes = lambda t: sorted(re.findall(r"\{\w+\}", t))
    bad = ["%s/%s" % (c, k) for c, W in T.items() for k in set(T["en"]) | set(W) if not W.get(k, "").strip() or holes(W[k]) != holes(T["en"].get(k, ""))]
    say(list(T) == ["en", "zh", "es", "hi", "pt", "fr", "ru", "ja", "de", "tr"] and not bad, "each of the ten tables has every word, with its numbers and names", bad[:5])
    bad = ["%s %s" % (c, q) for c, W in T.items() for q in LA.crowded(W, validate.text_width)]
    say(not bad, "and every word fits its place", bad[:3])
    shell = (rt / "shell.html").read_text(encoding="utf-8")
    asked = set(re.findall(r"\{\{(\w+)\}\}", shell)) | {k for f in build.RUNTIME_FILES for k in re.findall(r"\bword\('(\w+)'", (rt / f).read_text(encoding="utf-8"))}
    say(len(asked) > 25 and asked <= set(T["en"]), "the page asks for no word that the table lacks", asked - set(T["en"]))
    mended = [c for c in T["tr"].values() if re.search("[\u015e\u015f\u011e\u011f\u0131\u0130\u00f6\u00fc\u00e7]", c)]
    say(len(mended) > 15 and not any(re.search(r"\b(?:kapali|acik|adim|calis)", c) for c in T["tr"].values()), "Turkish is written with its own letters")

    fan = json.loads((ROOT / "examples" / "ducted-fan.json").read_text(encoding="utf-8"))

    def page(code, **meta):
        d = copy.deepcopy(fan)
        d["meta"].update({"language": code, "english": "ducted fan"} if code != "en" else {}, **meta)
        d["meta"] = {k: v for k, v in d["meta"].items() if v is not None}
        R, out = validate.validate(d)
        return R, out and build.assemble(out), d
    said = lambda R: next((n for n in R.notes if n.startswith("language: the page's own words")), None)
    listed = lambda n: json.loads(n[n.index('"words": ') + 9:])
    body = lambda h: h[h.index("<body>"):h.index('<script type="application/json"')]
    left = lambda h: [w for k, w in T["en"].items() if ">%s<" % w in body(h) or '"%s"' % w in body(h)]
    R, h, _ = page("en")
    say(h and '<html lang="en">' in h and "Scroll to zoom. Click a part to single it out." in h and len(left(h)) > 12 and not R.notes[0].startswith("language") and "{{" not in body(h), "an English page is as it was", R.errors[:2])
    R, h, _ = page("tr")
    say(h and '<html lang="tr">' in h and not left(h) and ">Kaynaklar<" in h and '"play": "Oynat"' in h and said(R) is None, "a shipped language: no English word is left in the page's own", h and left(h) or R.errors[:2])
    R, h, d = page("pl")
    note = said(R)
    say(h and not R.errors and note and listed(note) == {k: T["en"][k] for k in LA.needed(d)} and "Reset view" in body(h), "another language: it builds with English words, and one note lists exactly the ones to write", R.errors[:2] or note)
    many = listed(note) if note else {}
    say(15 < len(many) < 30 and "colours" not in many and "hintTouch" not in many and "proportions" not in many and "off" not in many, "only words that this page shows are asked for", list(many))
    mine = {k: "\u017c" + re.sub("[A-Za-z]+(?![^{]*})", "\u00f3", w) for k, w in many.items()}
    R, h, _ = page("pl", words=mine)
    say(h and said(R) is None and not left(h) and mine["resetView"] in body(h), "with them in `meta.words` the note is gone and so is the English", R.errors[:2] or h and left(h))
    half = {k: w for k, w in mine.items() if k not in ("play", "sources")}
    R, h, _ = page("pl", words=half)
    say(h and said(R) and set(listed(said(R))) == {"play", "sources"} and ">Sources<" in body(h), "a half-filled block leaves only the rest to write", R.errors[:2] or said(R))
    W = LA.words_of({"meta": {"language": "pl", "words": {"hintMouse": "a", "percent": "{n} %"}}})
    say(W["hintTouch"] == "a" and W["percentSaid"] == "{n} %" and W["step"] == "{n}: {name}" and W["play"] == "Play", "what is left out reads as its nearest word, else English")
    say(LA.words_of({"meta": {"language": "de", "words": {"play": "Los"}}})["play"] == "Los" and LA.words_of({"meta": {"language": "zh-TW"}})["play"] == "Play" and LA.words_of({"meta": {"language": "pt-BR"}})["play"] == T["pt"]["play"], "a file may say a word of a shipped language its own way")
    for words, says in (({"plai": "x"}, "no word called 'plai'"), ({"showStep": "x"}, "should hold {n}"), ({"play": ""}, "plain text"), (["x"], "an object")):
        R, _, _ = page("pl", words=words)
        say(any(says in e for e in R.errors), "a word that cannot be used is refused (%s)" % says, R.errors[:2])
    R, h, _ = page("ar")
    say(h and '<html lang="ar" dir="rtl">' in h and any("right to left" in n for n in R.notes) and said(R), "a language read from right to left turns the texts of the page", R.errors[:2])
    say(not any(LA.to_left(c) for c in T), "and no other does")
    R, _, _ = page("de", english=None)
    say(any(e.startswith("meta/english") for e in R.errors), "a page in another language says in English what it draws", R.errors[:2])
    R, _, _ = page("en", english="fan")
    say(any(e.startswith("meta/english") for e in R.errors), "an English one does not", R.errors[:2])
    R, _, _ = page("de", title="Auto", english="car")
    say(any("not supported yet" in e for e in R.errors), "what cannot be drawn is refused in every language", R.errors[:2])

    # the measures of a text
    def spoken(code):
        LA.use({"meta": {"language": code}})
    checked = lambda f, *a, **k: (lambda R: (f(R, *a, **k), R.errors + R.warnings)[1])(validate.Report())
    spoken("tr")
    say(LA.lower("ISITICI \u0130\u011eNE") == "\u0131s\u0131t\u0131c\u0131 i\u011fne", "the small letters of Turkish", LA.lower("ISITICI"))
    say(validate.LA.word("percent", n=40) == "%40", "a Turkish percentage")
    say(LA.sentences("19. y\u00fczy\u0131lda bulundu.") == 1 and LA.sentences("Su \u0131s\u0131n\u0131r. Buhar \u00e7\u0131kar.") == 2, "an ordinal ends no sentence")
    spoken("de")
    say(LA.sentences("Um 1850, im 19. Jahrhundert, z. B. in Wien, war das neu.") == 1 and not LA.unit_in("5 W\u00fcrfel") and not validate.UNIT_RE.search("5 W\u00fcrfel") and LA.unit_in("80 Grad") and LA.many_in("Tausende Tropfen"), "German dots, units and magnitudes")
    say(checked(validate.long_word, "x", "Geschwindigkeitsregelungsanlage", 100, 12) and not checked(validate.long_word, "x", "Der Regler", 100, 12), "a word wider than its column is named")
    LA.use({"meta": {"language": "de"}, "parts": [{"id": "lid", "name": "Deckel"}, {"id": "motor", "name": "Motor"}], "names": [{"part": "motor", "shape": "fanWheel", "name": "L\u00fcfterrad"}]})
    say(LA.speaks_of("Das L\u00fcfterrad unter dem Deckel") == ["fan Wheel", "lid"], "a caption is followed to the parts it names", LA.speaks_of("Das L\u00fcfterrad unter dem Deckel"))
    spoken("zh")
    zh = "\u7535\u8ba9\u58f6\u5e95\u7684\u52a0\u70ed\u5668\u53d8\u70ed\uff0c\u6c34\u5f00\u4e86\u3002"
    say(LA.count(zh) == 7 and LA.sentences(zh + zh) == 2 and LA.sentences(zh) == 1 and LA.count(LA.first(zh, 3)) == 3, "Chinese is measured without spaces", LA.count(zh))
    lines = validate.wrapped(zh * 3, 100, 12.5)
    say("".join(lines) == zh * 3 and all(validate.text_width(x, 12.5) <= 113 for x in lines) and not any(x[0] in "\uff0c\u3002" for x in lines), "and broken into lines, none of which begins with a comma", lines)
    say(checked(validate.check_text, "x", "\u6c34" * 34, 16) and not checked(validate.check_text, "x", "\u6c34" * 32, 16), "sixteen words are thirty-two characters")
    spoken("ja")
    say(LA.count("\u30b9\u30a4\u30c3\u30c1") == 2 and LA.count("\u96fb\u6c17") == 1, "Japanese: three kana or two Han characters to a word")
    spoken("hi")
    say(LA.count("\u092a\u093e\u0928\u0940 \u0909\u092c\u0932\u0924\u093e \u0939\u0948\u0964") == 3 and LA.sentences("\u092a\u093e\u0928\u0940 \u0939\u0948\u0964 \u092d\u093e\u092a \u0939\u0948\u0964") == 2 and validate.text_width("\u0915\u0941", 10) == validate.text_width("\u0915", 10), "Hindi: words, the end of a sentence, a sign that adds no width")
    spoken("ru")
    say(LA.count("\u0412\u043e\u0434\u0430 \u043a\u0438\u043f\u0438\u0442") == 2 and validate.text_width("\u0449", 10) > validate.text_width("\u0433", 10), "Russian words are counted, and its letters have widths")
    say(not checked(validate.check_text, "x", "\u0427\u0430\u0439\u043d\u0438\u043a \u2014 \u044d\u0442\u043e \u043a\u0443\u0432\u0448\u0438\u043d."), "and it may use its long dash")
    spoken("th")
    say(len(validate.wrapped("\u0e19\u0e49\u0e33\u0e23\u0e49\u0e2d\u0e19" * 6, 60, 12)) > 1, "Thai breaks without spaces too")
    LA.use({})
    say(LA.english() and LA.lower("ISI") == "isi" and validate.words("a b-c, 3 --") == 3 and LA.sentences("In 19. Then.") == 2, "and English is measured as before")

    if shutil.which("node"):
        with tempfile.TemporaryDirectory() as t:
            f = pathlib.Path(t) / "d.json"
            f.write_text(json.dumps({"meta": {"language": "tr"}, "simplified": ["x"], "measured": [{"what": "i\u011fne", "sources": []}]}), encoding="utf-8")
            got = subprocess.run(["node", str(HERE / "running.mjs"), "sources", str(f)], capture_output=True, text=True, encoding="utf-8")
        say(T["tr"]["simplifies"] in got.stdout and "\u0130\u011fne" in got.stdout, "the list of sources, with the capital of a Turkish i", got.stdout[:200] or got.stderr[-200:])
    return failed


def source_tests():
    """what a subject file rests on reaches the page: every source, what the drawing simplifies, and the credits"""
    import shutil
    import subprocess
    import tempfile
    import build
    import quotes
    import start
    failed = 0

    def say(ok, what, why=""):
        nonlocal failed
        failed += not ok
        print(("PASS" if ok else "FAIL") + "  sources: " + what + ("" if ok else ": %s" % (why,)))
    credit = {"name": "Open Bone Library", "url": "https://example.org/bones", "licence": "CC BY 4.0", "what": "The outline of the kneecap"}
    load = lambda n: json.loads((ROOT / "examples" / (n + ".json")).read_text(encoding="utf-8"))
    data = lambda page: json.loads(re.search(r'id="illustrate-data">(.*?)</script>', page, re.S).group(1))

    # every example: what the file gives, looked for in the data of the finished page
    lost, n = [], 0
    for p in sorted((ROOT / "examples").glob("*.json")):
        d = load(p.stem)
        got = data(build.assemble(build.give_sources(copy.deepcopy(built(p.stem)), d)))
        have = [s for b in got.get("boxes") or [] for s in b["sources"]] + [f["source"] for f in got["facts"]] + [s for m in got.get("measured") or [] for s in m["sources"]]
        want = [s for _, s in quotes.sources(d) if s]
        n += len(want)
        lost += ["%s: %s" % (p.stem, s["name"]) for s in want if s not in have]
    say(n > 50 and not lost, "every source of every example is in the page's data", lost[:3] or n)
    heart = build.give_sources(copy.deepcopy(built("heart")), load("heart"))
    say(len(heart["measured"]) == len(load("heart")["likeness"]["proportions"]) and all(m["what"] and m["sources"] for m in heart["measured"]) and "credits" not in heart, "a proportion comes with what was measured, and no credits means none")
    got = build.give_sources({}, {"meta": {"title": "The knee joint"}, "parts": [], "likeness": {"structure": "knee", "proportions": [{"measure": ["thigh bone depth", "shin bone depth"], "of": ["a", "deep"], "to": ["b", "deep"]}]}})["measured"][0]
    say(got["what"] == "thigh bone depth by shin bone depth" and got["sources"] and all(s["name"] and s["url"].startswith("http") and s["quote"] for s in got["sources"]), "one held against the table of measures shows the table's sources", got)

    # a page without side boxes has none to show
    d = start.load("still")
    d.update(facts="offline")
    d.pop("boxes", None)
    R, out = validate.validate(d)
    page = out and build.assemble(build.give_sources(out, d))
    say(page and not data(page).get("boxes") and "measured" not in data(page), "a page with no side boxes still builds", R.errors[:2])

    # credits: from the file, from the build, both, and never twice
    d = load("kettle")
    d["credits"] = [credit]
    R, out = validate.validate(d)
    say(out and data(build.assemble(build.give_sources(out, d)))["credits"] == [credit], "the credits of the file reach the page, once", R.errors[:2])
    more = dict(credit, what="The groove under it")
    say(build.give_sources({"credits": [more]}, {"credits": [credit]}, [more, credit])["credits"] == [credit, more], "and so do those that the build has")
    for bad, says in (([], "1 to 8"), ([{k: v for k, v in credit.items() if k != "licence"}], "'licence' is missing"), ([dict(credit, url="bones")], "real http(s) address")):
        R = validate.Report()
        validate.check_credits(R, {"credits": bad})
        say(any(says in e for e in R.errors), "a credit that is not whole is refused (%s)" % says, R.errors)

    # what the drawing simplifies: the list, what is refused, and the page that has none
    told = ["The wiring is left out.", "Wall thickness is an estimate."]
    d = load("kettle")
    d["simplified"] = told
    R, with_ = validate.validate(d)
    with_ = with_ and build.give_sources(with_, d)
    say(with_ and data(build.assemble(with_))["simplified"] == told and not R.warnings and not any(n.startswith("simplified") for n in R.notes), "what the drawing simplifies reaches the page", (R.errors + R.warnings)[:2])
    d.pop("simplified")
    R, bare = validate.validate(d)
    bare = bare and build.give_sources(bare, d)
    said = [n for n in R.notes if n.startswith("simplified: ")]
    say(bare and "simplified" not in bare and bare == {k: v for k, v in with_.items() if k != "simplified"} and not R.warnings and len(said) == 1 and '"simplified": ["' in said[0], "a file without the list builds the same page, with a note that says what to write", (R.errors + R.warnings + said)[:2])
    for bad, says in (("The wiring is left out.", "1 to 3 short sentences"), ({"a": "b"}, "1 to 3 short sentences"), ([], "1 to 3 short sentences"), (None, "1 to 3 short sentences"), (told * 2, "1 to 3 short sentences"), ([3], "missing or empty"), ([" "], "missing or empty"), ([["The wiring."]], "missing or empty"),
                      ([" ".join(["word"] * 15) + "."], "more than 14"), (["The wiring is left out. The valve is too."], "more than one sentence"), (["The wiring is left out. The valve is too."], "one sentence of up to 14 words"), (["The wiring is <b>left out</b>."], "contains < or >"), (["The wiring \u2014 left out."], "long dash")):
        R = validate.Report()
        validate.check_simplified(R, {"simplified": bad})
        say(any(e.startswith("simplified") and says in e for e in R.errors), "what is no such list is refused (%s)" % json.dumps(bad)[:40], R.errors[:2])
    R = validate.Report()
    validate.check_simplified(R, {"simplified": [" ".join(["word"] * 14) + "."] * 3})
    say(not R.errors, "three sentences of fourteen words are not", R.errors)
    R, out = validate.validate(dict(d, simplified="The wiring is left out."))
    say(out is None and len(R.errors) == 1, "and such a file builds no page", R.errors[:2])
    R = validate.Report()
    start.still(R, {"meta": {"title": "Thermos flask"}, "simplified": start.load("still")["simplified"]})
    say(any(e.startswith("simplified/0") and "square brackets" in e for e in R.errors), "a starter's placeholder may not stay on a finished page", R.errors)
    missing = [p.stem for p in sorted((ROOT / "examples").glob("*.json")) + sorted(start.STARTERS.glob("*.json")) if not json.loads(p.read_text(encoding="utf-8")).get("simplified")]
    say(not missing, "every example says what it simplifies, and every starter has a place for it", missing)
    if shutil.which("node"):
        def listed(page):
            with tempfile.TemporaryDirectory() as t:
                f = pathlib.Path(t) / "d.json"
                f.write_text(json.dumps(page), encoding="utf-8")
                got = subprocess.run(["node", str(HERE / "running.mjs"), "sources", str(f)], capture_output=True, text=True, encoding="utf-8")
            return json.loads(got.stdout)[0] if not got.returncode else "failed: " + got.stderr[-300:]
        a, b = listed(with_), listed(bare)
        group = '<h3>What this drawing simplifies</h3><ul role="list">' + "".join("<li><p>%s</p></li>" % t for t in told) + "</ul>"
        say(b.startswith("<h3>Facts</h3>") and a == group + b, "the list of sources begins with it, and without it is as it was", (a[:200], b[:200]))
        say(listed({}) is None and listed({"simplified": told}) == group, "a page with nothing to list has no such control")

    shell, js = [(ROOT / "assets" / "runtime" / f).read_text(encoding="utf-8") for f in ("shell.html", "sources.js")]
    say('rel="noopener"' in js and 'target="_blank"' in js and "'Escape'" in js and re.search(r'<button id="sources"[^>]*aria-controls="sourceList"', shell), "the list opens from a button, shuts with Escape, and its links open apart")
    say(re.search(r'</div>\s*<p id="turn">', shell), "nothing stands between the page and the note under it, which goes when the drawing is enlarged")
    return failed


if __name__ == "__main__":
    sys.exit(main())
