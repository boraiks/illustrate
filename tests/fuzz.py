"""Fuzz the gate: mutate the examples in many ways and check that each mutant is either refused by the validator with a
message, or builds into a page that loads and passes its own check.

    py tests/fuzz.py [--per 300] [--seed 1] [--jobs 8]

Python side: every mutant goes through validate(); a Python exception or a hang is a leak. Mutants the validator
accepts are written to tests/fuzz-out/ (mutants.json and template.html); open tests/fuzz-harness.html in a browser
served from the skill's parent folder to load each one in a frame and run its own check. Standard library only.
"""
import copy
import json
import multiprocessing as mp
import pathlib
import random
import sys
import time
import traceback

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))

EXAMPLES = ["ducted-fan", "hair-dryer", "water-pump", "blender", "jet-engine", "kettle", "petrol-engine", "submarine", "electric-drill", "vacuum-cleaner", "../tests/fixtures/toaster", "../tests/fixtures/steam-engine", "../tests/fixtures/steam-both-sides",
            "../tests/fixtures/desk-fan", "../tests/fixtures/ceiling-fan", "../tests/fixtures/hand-pump", "../starters/jar", "../starters/hanging"]
OTHER = [None, True, False, 0, -1, 1e6, 0.5, -3.7, "", "x", "word " * 60, [], {}, [1, 2], [[0, 0]], [[0, 0, 0]], {"a": 1}, "\u2603\U0001F600", "<b>x</b>"]


def paths(v, pre=()):
    out = [pre]
    if isinstance(v, dict):
        for k, x in v.items():
            out += paths(x, pre + (k,))
    elif isinstance(v, list):
        for i, x in enumerate(v):
            out += paths(x, pre + (i,))
    return out


def get(d, p):
    for k in p:
        d = d[k]
    return d


def put(d, p, v):
    get(d, p[:-1])[p[-1]] = v


def ids_of(d):
    ids = set()
    for p in d.get("parts", []):
        ids.add(p.get("id"))
        for sh in p.get("shapes", []):
            if sh.get("name"):
                ids.add(sh["name"])
    ids |= set((d.get("motion") or {}).get("quantities", {}))
    ids |= {f.get("id") for f in d.get("flows", [])}
    ids |= set(d.get("walls") or {}) | set(d.get("materials") or {}) | set(d.get("spools") or {}) | set((d.get("cut") or {}).get("layers", {}))
    return sorted(x for x in ids if isinstance(x, str))


def lens_variant(d, rnd, ids):
    """a close-up written in one of the many ways an author might, right or wrong"""
    parts = [p.get("id") for p in d.get("parts", [])]
    pick = lambda: rnd.choice([rnd.choice(parts), rnd.choice(ids) if ids else "x", "nope", 3, None])
    c = rnd.random()
    if c < 0.15:
        return rnd.choice([None, "previous", {}, {"caption": rnd.choice(["Close", "", "word " * 20, 7])}, {"same": rnd.choice([1, 2, 9, 0, "1"])}])
    if c < 0.75:
        L = {}
        for k, vals in (("look", [[pick()], [pick(), pick()], [], "fan", None]), ("hide", [[pick()], [], "x", [3]]),
                        ("recipe", ["section", "rotor", "inside", "whole", "nope", 2]), ("from", ["side", "front", "back", "above", "below", "front-quarter", "x"]),
                        ("zoom", [0.3, 1, 2.5, 4, 0, -1, 99, "2"]), ("caption", ["The part, close up", "", 5]),
                        ("marks", [[], [{"type": "turn", "s": 1, "from": 0, "to": 90}], [{"type": "flow", "kind": "liquid", "points": [[1, 2, 3]]}], "x"])):
            if rnd.random() < 0.45:
                L[k] = rnd.choice(vals)
        return L
    pt = lambda: [rnd.choice([0, 1, 5, -3, 1e4, "a"]), rnd.choice([0, 2, 10, -50, 1e5]), rnd.choice([0, 90, -40, 720, 1e5])]
    return {"eye": pt(), "at": pt(), "fov": rnd.choice([30, 1, 170, 0, -5, "x"]), "spot": pt(), "caption": "Hand set",
            "show": rnd.choice([[{"use": pick()}], [], [{"use": pick(), "section": True}], "x"])}


def scene_variant(d, rnd):
    """a side picture put together at random, right or wrong"""
    import scenes
    part = lambda: rnd.choice([p.get("id") for p in d.get("parts", [])] + ["nope"])
    val = {"unit": lambda: rnd.choice([0, 0.4, 1, 1, 2]), "swing": lambda: rnd.choice([-1, 0, 0.5, 1, "x"]), "parts": lambda: [part()], "partPaints": lambda: {part(): rnd.choice(["yellow", "nope"])}, "partMoves": lambda: {part(): rnd.choice([0, 1, 4])},
           "fills": lambda: [{"from": 0, "to": rnd.choice([2, -1]), "outer": rnd.choice([1, "x"])}], "angle": lambda: rnd.choice([0, 90, 400, 900, "x"]), "machineArrows": lambda: [{"points": [[1, 0, 0], [1, 4, 0]]}],
           "num": lambda: rnd.choice([0, 0.01, 0.5, 1, 3, -1, 150, "x"]), "int": lambda: rnd.choice([0, 1, 3, 8, 200, -1, 1.5]), "bool": lambda: rnd.choice([True, False, 1]),
           "color": lambda: rnd.choice(scenes.LIB["paints"] + ["#12ab9f", "nope", True]), "color|bool": lambda: rnd.choice(["red", False, True, 3]),
           "point3": lambda: rnd.choice([[0.2, 1.1, 0.4], [0, 0, 0], [5, 9, -7], [1, 2]]), "points3": lambda: [[rnd.uniform(-1, 1), rnd.uniform(0, 2), rnd.uniform(-1, 1)] for _ in range(rnd.choice([1, 2, 3, 9]))],
           "solids": lambda: [{"shape": rnd.choice(["box", "ball", "cylinder", "blob"]), "size": rnd.choice([[0.2, 0.2, 0.2], [0.1], [0.1, 0.2], [0, 1, 1]])} for _ in range(rnd.choice([0, 1, 4]))]}
    items = []
    for _ in range(rnd.choice([1, 2, 3, 5])):
        k = rnd.choice(list(scenes.PROPS))
        it = {"prop": k, "at": rnd.choice([[0, 0], [rnd.uniform(-1, 1), rnd.uniform(-1, 1)], [0, 1, 0]])}
        for q, t in scenes.PROPS[k]["params"].items():
            if q in scenes.PROPS[k]["required"] or rnd.random() < 0.4:
                it[q] = rnd.choice(t[5:].split("|") + (["nope"] if rnd.random() < 0.1 else [])) if t.startswith("enum:") else val[t]()
        for q, vs in (("turn", [30, -170, "x"]), ("scale", [0.3, 2, 0]), ("tip", [[20, 0], [0, 90], 5]), ("floor", [True, 2])):
            if rnd.random() < 0.12:
                it[q] = rnd.choice(vs)
        items.append(it)
    pic = {"set": rnd.choice(list(scenes.SETS) + ["moon"]), "items": items}
    for q, vs in (("turn", [-60, 0, 70, 300]), ("tilt", [3, 30, 45, 0]), ("fov", [8, 45, 90]), ("zoom", [0.5, 3]), ("sky", ["night", "dusk", "x"]), ("height", [70, 100, 900])):
        if rnd.random() < 0.25:
            pic[q] = rnd.choice(vs)
    where = rnd.choice(["boxes", "facts"])
    if not isinstance(d.get(where), list) or not d[where]:
        return "no %s" % where
    i = rnd.randrange(len(d[where]))
    if rnd.random() < 0.6:      # the same for the book style, the page's own
        if rnd.random() < 0.9:
            for q in ("set", "sky"):
                pic.pop(q, None)
        for q, vs in (("ground", ["none", "shadow", "x"]), ("patch", [{"color": "leaf", "size": [1, 1]}, {"color": "nope"}, {"color": "water", "size": [2, 1], "water": True}]), ("shade", [0, 1, 5]),
                      ("notes", [[{"text": "Fan air", "at": [4, 4], "to": [0, 0.2, 0]}], [{"text": "Fan\nair", "at": [150, 80], "align": "right"}], [{"text": "Too long a caption here", "at": [0, 0]}], "x", [{"text": "Off", "at": [400, 3]}]])):
            if rnd.random() < 0.3:
                pic[q] = rnd.choice(vs)
        d[where][i]["bookPicture"] = pic
        return "%s/%d/bookPicture -> %s" % (where, i, json.dumps(pic)[:110])
    d[where][i]["picture"] = pic
    if rnd.random() < 0.5:
        d["sidePictures"] = "scene"
    elif rnd.random() < 0.5:
        d[where][i].pop("bookPicture", None)        # an old file, drawn in pen and wash
    return "%s/%d/picture -> %s" % (where, i, json.dumps(pic)[:110])


def strip_variant(d, rnd):
    """a strip or a row put together at random, right or wrong"""
    import scenes
    st = {k: [q for q, t in p["params"].items() if t in ("unit", "swing")] for k, p in scenes.PROPS.items()}
    k = rnd.choice([k for k in st if st[k]] + ["machine"])
    parts = [p.get("id") for p in d.get("parts", [])]
    val = lambda: rnd.choice([0, 0.2, 0.5, 0.8, 1, 1, 3, "x"] if rnd.random() < 0.3 else [0, 0.2, 0.5, 0.8, 1])
    state = lambda: {rnd.choice(st[k]): val()} if k != "machine" else rnd.choice([{"paint": {rnd.choice(parts + ["nope"]): rnd.choice(["red", "yellow", "nope"])}}, {"hide": [rnd.choice(parts)]}, {"arrows": [{"points": [[0, -3, 0], [0, 3, 0]]}]}, {"fill": [{"from": 0, "to": 3, "outer": rnd.choice([1, "x", [[0, 1], [3, 2]]])}]}])
    words_ = ["Cold at first.", "Then warmer, because it grows.", "Now it snaps, so it stops.", "Later it rests, but only once."]
    n = rnd.choice([1, 2, 3, 3, 3, 4, 5])
    if rnd.random() < 0.65:
        b = {"title": "How it changes", "kind": "strip", "bookPicture": {"height": rnd.choice([60, 70, 84, 84, 98, 150]), "ground": rnd.choice(["none", "shadow"]), "items": [dict({"id": "a", "prop": k}, **state())]},
             "frames": [dict({"caption": words_[i % 4]}, **({"change": {rnd.choice(["a", "a", "a", "a", "a", "a", "b"]): state()}} if i else {})) for i in range(n)]}
        for f in b["frames"]:
            for q, vs in (("step", [1, 2, 3, 9, "1"]), ("drive", [0, 0.5, 1, 2]), ("add", [[{"prop": "flowArrow", "points": [[0, 0, 0.1], [0.1, 0.1, 0.1]], "width": 0.03}], "x"]), ("remove", [["a"], []]), ("turn", [30])):
                if rnd.random() < 0.10:
                    f[q] = rnd.choice(vs)
        if rnd.random() < 0.4:
            b["numbered"] = rnd.choice([True, False, 1])
    else:
        b = {"title": "Kinds of it", "kind": "row", "bookPicture": {"turn": rnd.choice([-20, 20]), "ground": "none"}, "frames": [{"caption": words_[i % 4], "items": [{"prop": rnd.choice(["mug", "teapot", "kettle", "blender", "battery", "balloon", "house", "turbojet"])}]} for i in range(n)]}
        if rnd.random() < 0.6:
            b["toScale"] = rnd.choice([False, False, True, "no"])
    if not isinstance(d.get("boxes"), list) or len(d["boxes"]) != 2:
        return "no boxes"
    b["sources"] = copy.deepcopy((d["boxes"][0] or {}).get("sources")) if isinstance(d["boxes"][0], dict) else []
    d["boxes"][rnd.choice([1, 1, 1, 1, 1, 0])] = b
    return "boxes/1 -> %s" % json.dumps(b)[:120]


def name_variant(d, rnd):
    """small labels put together at random, right or wrong"""
    ps = [p for p in d.get("parts") or [] if isinstance(p, dict) and p.get("id")]
    out = []
    if rnd.random() < 0.5:      # well formed, but any piece of any part, seen or not, in any number and order
        words = ["Rim", "Back plate", "Small round window", "Long outer cover", "Knob end", "Inner wall", "Seal", "Wire guide"]
        rnd.shuffle(words)
        for w in words[:rnd.choice([1, 3, 5, 8])]:
            p = rnd.choice(ps)
            named = [s for s in p.get("shapes") or [] if isinstance(s, dict) and isinstance(s.get("name"), str)]
            n = {"part": p["id"], "name": w}
            if named:
                s = rnd.choice(named)
                n["shape"] = s["name"]
                if s.get("type") in ("blades", "array") and rnd.random() < 0.6:
                    n["fork"] = rnd.choice([2, 3])
            elif any(isinstance(q, dict) and q.get("part") == p["id"] for q in d.get("labels") or []):
                continue
            out.append(n)
        d["names"] = out
        return "names (well formed) -> %s" % json.dumps(out)[:80]
    for _ in range(rnd.choice([1, 2, 3, 5, 8, 9])):
        p = rnd.choice(ps)
        named = [s["name"] for s in p.get("shapes") or [] if isinstance(s, dict) and isinstance(s.get("name"), str)]
        n = {"part": p["id"], "name": rnd.choice(["Rim", "Back plate", "Small round window", "Lid", "a b c d e", "HPC", "Name.", "", 7, None, p.get("name")])}
        k = rnd.random()
        if k < 0.35 and named:
            n["shape"] = rnd.choice(named + ["nope"])
            if rnd.random() < 0.5:
                n["fork"] = rnd.choice([2, 3, 1, True, "2", [1, 2]])
        elif k < 0.55:
            n["anchors"] = rnd.choice([[[rnd.uniform(0, 8), rnd.uniform(-2, 30), rnd.uniform(-180, 180)]], [], [[1]], "x", [[1e9, 0, 0]]])
        elif k < 0.75:
            n["fork"] = rnd.choice([[[rnd.uniform(0, 8), rnd.uniform(0, 30), -30], [rnd.uniform(0, 8), rnd.uniform(0, 30), -30]], named[:3], [[2, 2, 0]], 2, {}, [None, 3], [[], []]])
        if rnd.random() < 0.3:
            del n["name"]
        out.append(n)
    d["names"] = out if rnd.random() < 0.95 else rnd.choice([{}, "x", 3, [None], [[]]])
    return "names -> %s" % json.dumps(d["names"])[:90]


def event_variant(d, rnd, ids):
    """events, holds, moving parts, the switch and boiling, written right or wrong"""
    qs = list(((d.get("motion") or {}).get("quantities") or {}).keys()) or ["x"]
    pick = lambda: rnd.choice(qs + ["drive", "nope", 3, None])
    val = lambda: rnd.choice([0, 1, 0.5, -1, 99, "1", None, [1]])
    c = rnd.random()
    if c < 0.3:
        evs = [{k: v for k, v in (("when", pick()), (rnd.choice(["above", "below", "over"]), val()), ("set", rnd.choice([{"drive": val()}, {pick(): val()}, {}, "x"]))) if rnd.random() < 0.9}
               for _ in range(rnd.choice([1, 2, 9]))]
        d.setdefault("motion", {})["events"] = rnd.choice([evs, {}, "x", []])
        return "motion/events -> %s" % json.dumps(d["motion"]["events"])[:80]
    if c < 0.55 and d.get("steps"):
        i = rnd.randrange(len(d["steps"]))
        d["steps"][i]["hold"] = rnd.choice([{pick(): val()}, {"drive": val(), pick(): val()}, {}, [], "x", {"drive": 0.5}])
        return "steps/%d/hold -> %s" % (i, json.dumps(d["steps"][i]["hold"])[:60])
    if c < 0.8 and d.get("parts"):
        i = rnd.randrange(len(d["parts"]))
        mv = {k: v for k, v in (("by", pick()), ("turn", rnd.choice([30, -400, "x", 0])), ("axis", rnd.choice(["round", "axial", "radial", "up"])),
                                 ("pivot", rnd.choice([[1, 2, 3], [1, 2], "x"])), ("shift", rnd.choice([[0.2, 0], [1], "x"]))) if rnd.random() < 0.7}
        d["parts"][i]["move"] = rnd.choice([mv, {}, "x"])
        return "parts/%d/move -> %s" % (i, json.dumps(d["parts"][i]["move"])[:60])
    if c < 0.9:
        dr = d.setdefault("motion", {}).setdefault("drive", {})
        dr["kind"] = rnd.choice(["switch", "lever", "dial", 1])
        dr["labels"] = rnd.choice([["Off", "On"], ["Off", "Idle", "Full"], ["Off", "Switched on"], ["Off"], "x"])
        return "motion/drive kind %r labels %r" % (dr["kind"], dr["labels"])
    for p_ in d.get("parts", []):
        for sh in p_.get("shapes", []):
            if sh.get("type") == "contents":
                sh[rnd.choice(["bubbles", "warm"])] = pick()
                sh["motion"] = rnd.choice([["circulate", "boil"], "boil", ["vortex", "boil", "circulate"], "still", ["boil", "nope"]])
                return "contents bubbles/warm/motion -> %s" % json.dumps(sh.get("motion"))
    return "no contents"


def link_variant(d, rnd):
    """an engine whose crank, rod, valves, gears or timing are changed a little or a lot, or whose links are something else"""
    ln = d.get("links") or {}
    near = lambda v: v * rnd.choice([0.98, 1.02, 0.9, 1.1, 0.7, 1.5, 0, -1])
    c = rnd.random()
    if c < 0.4:
        k = rnd.choice(sorted(ln))
        nums = [q for q, v in ln[k].items() if isinstance(v, (int, float)) and not isinstance(v, bool)]
        q = rnd.choice(nums) if nums else "teeth"
        ln[k][q] = near(ln[k][q]) if nums else [rnd.choice([12, 22, 44]), rnd.choice([12, 22, 44])]
        return "links/%s/%s -> %r" % (k, q, ln[k][q])
    if c < 0.55:
        k = rnd.choice(sorted(d["axes"]))
        if rnd.random() < 0.7:
            i = rnd.choice([0, 1, 2])
            d["axes"][k]["at"][i] = "x" if rnd.random() < 0.05 else d["axes"][k]["at"][i] + rnd.choice([0.05, -0.05, 0.5, 90])
        else:
            d["axes"][k]["toward"] = rnd.choice([0, 90, 180, "along", "up", None])
        return "axes/%s -> %s" % (k, json.dumps(d["axes"][k]))
    if c < 0.7:
        k = rnd.choice(["belt", "bevel", "escapement", "slider", "gears", "follower", "timing", "chain", 3])
        ln[rnd.choice(["more", rnd.choice(sorted(ln))])] = rnd.choice([{"type": k}, {"type": k, "from": "crank", "to": "cam-in"}, {"type": k, "from": "crank", "to": [rnd.choice(["cam-in", "crank", "nope", 3])], "teeth": rnd.choice([[10, 20], [10], "x"]), "module": 0.132}, dict(rnd.choice(list(ln.values()))), []])
        return "a link of type %r" % (k,)
    if c < 0.8:
        d["cycle"][rnd.choice(["spark", "start", "kind", "crank"])] = rnd.choice([0, 100, 330, 350, 700, 900, "turn", "four-stroke", "cam-in", None])
        return "cycle -> %s" % json.dumps(d["cycle"])
    if c < 0.9 and d.get("steps"):
        st = rnd.choice(d["steps"])
        st[rnd.choice(["crank", "crank", "moment"])] = rnd.choice([[0, 180], [180, 0], [100, 110], [0, 720], [-20, 90], 300, "x", None])
        return "a step's crank -> %r %r" % (st.get("crank"), st.get("moment"))
    p = rnd.choice(d["parts"])
    sh = rnd.choice(p["shapes"])
    k = rnd.choice(["about", "rides", "spool", "clip", "bore", "holes", "squeeze", "link", "s", "thickness"])
    sh[k] = rnd.choice(["crank", "piston", "piston.rod", "inlet", "cam-in", "block", "nope", 0.3, 2, [[[0, 0], [1, 0], [0, 1]]]])
    return "%s %s -> %r" % (sh.get("name"), k, sh[k])


def window_variant(d, rnd):
    """a skin whose windows move, grow, overlap or turn into nonsense; a tank with other walls or levels; other sweeps"""
    shapes = [s for p in d["parts"] for s in p["shapes"]]
    c = rnd.random()
    if c < 0.65:
        sh = rnd.choice([s for s in shapes if s.get("windows")])
        w = rnd.choice(sh["windows"])
        k = rnd.random()
        if k < 0.5:
            a, b = rnd.choice([(0, 0), (0.4, 0), (-0.6, 0), (0, 8), (0, -15), (2.5, 0), (9, 0), (0, 90)])
            w["outline"] = [[q[0] + a, q[1] + b] for q in w["outline"]]
        elif k < 0.7:
            i = rnd.randrange(len(w["outline"]))
            w["outline"][i] = rnd.choice([[w["outline"][i][0] + rnd.uniform(-3, 3), w["outline"][i][1] + rnd.uniform(-40, 40)], [1e9, 0], ["x", 1], [], None])
        elif k < 0.85:
            w["round"] = rnd.choice([0, 0.05, 0.6, 3, -1, "x"])
        else:
            sh["windows"] = rnd.choice([sh["windows"] * 2, [], [w], [{"outline": [[8, -100], [12, -100], [12, 0], [8, 0]]}], "x"])
        return "windows of %s -> %s" % (sh.get("name"), json.dumps(sh["windows"])[:60])
    if c < 0.85:
        sh = rnd.choice([s for s in shapes if s.get("type") == "pool"])
        k = rnd.choice(["from", "to", "low", "high", "outer", "inner", "by", "liquid"])
        sh[k] = rnd.choice([0, 3, 7, -3, 40, "tankOut", "hullOut", "nope", "water", "oil", None])
        return "pool %s -> %r" % (k, sh[k])
    st = rnd.choice(d["steps"])
    st["sweep"] = rnd.choice([{"of": "water", "from": 0, "to": 1}, {"of": "depth", "from": 1, "to": 0, "seconds": 2}, {"of": "nope", "from": 0, "to": 1}, {"of": "water"}, "x", {"of": "water", "from": 0, "to": 1, "seconds": 99}])
    return "sweep -> %s" % json.dumps(st["sweep"])


def change_variant(d, rnd):
    """materials that turn into others, springs and eccentrics with other or impossible values"""
    c = rnd.random()
    springs = [s for p in d["parts"] for s in p["shapes"] if s.get("squeeze") or s.get("type") == "coil"]
    ecc = [k for k in (d.get("links") or {}).values() if "rod" in k and k.get("type") == "follower"]
    if springs and c < 0.4:
        s = rnd.choice(springs)
        k = rnd.choice(["squeeze", "at", "turns", "wire", "from", "to", "r"])
        s[k] = rnd.choice([0, -2, 0.02, 3, 40, "nope", "lever", None, [1, 2], [4.5, -90], [1, 2, 3], d["parts"][0]["id"]])
        return "spring %s -> %r" % (k, s[k])
    if ecc and c < 0.7:
        k = rnd.choice(["rod", "highest", "base", "lift", "opens", "roller"])
        ecc[0][k] = rnd.choice([0, 0.4, 1.2, 3, 12, 400, -90, "x", None])
        return "eccentric %s -> %r" % (k, ecc[0][k])
    d.setdefault("materials", {})["turner"] = {"role": rnd.choice(["bread", "wood", "copper", "glass", "nope", 3]), "becomes": rnd.choice(["toast", "forged", "brass", "paint-blue", "hot-wire", None]), "by": rnd.choice(list(d["motion"]["quantities"]) + ["drive", "nope", 1])}
    sh = rnd.choice([s for p in d["parts"] for s in p["shapes"] if isinstance(s.get("material"), str)] or [{}])
    sh["material"] = "turner"
    return "material -> %s" % json.dumps(d["materials"]["turner"])


def steam_variant(d, rnd):
    """slide valves, their ports, the rooms on both sides and what follows them, with other or impossible values"""
    k = next(k for k in d["links"].values() if "slide" in k)
    c = rnd.random()
    if c < 0.4:
        s = rnd.choice(["body", "hollow", "above", "below"])
        k["slide"][s] = rnd.choice([[14.6, 18.4], [15.5, 17.5], [17.7, 17.9], [17, 17.4], [15.1, 15.3], [15, 15], [18, 14], [0, 1e6], [None, 2], "x", None, [1, 2, 3], []]) if rnd.random() < 0.7 else [v + rnd.uniform(-0.3, 0.3) for v in k["slide"][s]]
        return "slide %s -> %r" % (s, k["slide"][s])
    if c < 0.6:
        n = rnd.choice(["highest", "lift", "rod"])
        k[n] = rnd.choice([0, 0.2, 0.8, 1.4, 4.4, 70, 200, 250, 270, 300, -110, "x", None])
        return "valve %s -> %r" % (n, k[n])
    if c < 0.8:
        rooms = [s for p in d["parts"] for s in p["shapes"] if s.get("type") == "charge"]
        s = rnd.choice(rooms)
        n = rnd.choice(["side", "crown", "top", "bottom", "valve", "states", "r", "by", "link"])
        if n in s and rnd.random() < 0.3:
            s.pop(n)
            return "charge without %s" % n
        s[n] = rnd.choice(["above", "below", "left", "valve", "piston", "on", 0, 5.3, 6.3, 14.12, 18.92, 40, None, [[0, "steam", 1], [180, "spent", 0.3]], [[0, "ice", 1]]])
        return "charge %s -> %r" % (n, s[n])
    q = d["motion"]["quantities"]
    p = q[rnd.choice([n for n, v in q.items() if v.get("type") == "port"])]
    n = rnd.choice(["valve", "side", "shows"])
    p[n] = rnd.choice(["above", "below", "in", "out", "push", "valve", "piston", "nope", 3, None, []])
    return "port %s -> %r" % (n, p[n])


def follow_variant(d, rnd):
    """parts that move farther, less, round another point or by another quantity, and points and sweeps that go with them"""
    p = rnd.choice([p for p in d["parts"] if isinstance(p.get("move"), dict)])
    c, mv = rnd.random(), p["move"]
    if c < 0.45:
        mv["shift"] = [rnd.choice([0, 0.4, -2, 6]), rnd.choice([0, 0.1, 1, 2.8, -3, 9, 60])]
    elif c < 0.6:
        mv.update(turn=rnd.choice([5, 40, -90, 180, 400]), pivot=[rnd.choice([0, 2, 5]), rnd.choice([1, 6]), rnd.choice([0, 90, -120])], axis=rnd.choice(["round", "radial", "axial", "up"]))
    elif c < 0.7:
        mv["by"] = rnd.choice(["drive", "nope", 3] + list((d.get("motion") or {}).get("quantities") or {}))
    elif c < 0.85:
        for l in d.get("labels") or []:
            if l.get("part") == p["id"]:
                l["anchors"] = [[rnd.choice([0, 0.4, 3, 30]), rnd.choice([1, 5, 8.2, 40]), rnd.choice([0, 80, 200])] + rnd.choice([[], [], ["move " + p["id"]], ["move x"], [7]])]
    elif d.get("steps"):
        s = rnd.choice(d["steps"])
        s["sweep"] = {"of": mv.get("by"), "from": rnd.choice([0, 0.5, 1]), "to": rnd.choice([0, 0.2, 1, 3]), "seconds": rnd.choice([0.2, 1, 5])}
    return "follow %s -> %s" % (p["id"], json.dumps([mv, [s.get("sweep") for s in d.get("steps") or []][-1:]])[:110])


def system_variant(d, rnd):
    """parts sorted into systems: mostly well, sometimes with a slip"""
    ids = [p["id"] for p in d.get("parts") or [] if isinstance(p, dict) and isinstance(p.get("id"), str)]
    rnd.shuffle(ids)
    n = rnd.choice([1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 5])
    S = [{"name": rnd.choice(["Moves the air", "Turns", "Holds", "Leads the water", "Heats", "Steers"]) + (" " + "abcde"[i] if rnd.random() < 0.8 else ""), "parts": ids[i::n][:rnd.choice([1, 2, 4])]} for i in range(n)]
    for s in S:
        if rnd.random() < 0.2:
            s["color"] = rnd.choice(["blue", "red", "yellow", "green", "blue", "red", "yellow", "green", "pink", "#123456", None, 3, ["red"], {}])
    if rnd.random() < 0.3:
        s = rnd.choice(S)
        k = rnd.choice(["name", "parts", "color", "extra"])
        s[k] = rnd.choice(["", None, 7, [], {}, [ids[0]] if ids else [], [["rod"]], [None], "Far too long a name for this", True])
    d["systems"] = S if rnd.random() < 0.95 else rnd.choice([{}, "x", None, 3, [1, 2], [None, None], [[], []]])
    return " + systems %s" % json.dumps(d["systems"])[:90]


def mutate(base, rnd):
    d = copy.deepcopy(base)
    if any(isinstance(k, dict) and "slide" in k for k in (d.get("links") or {}).values()) and rnd.random() < 0.6:
        return d, steam_variant(d, rnd)
    if any(isinstance(p, dict) and isinstance(p.get("move"), dict) for p in d.get("parts", [])) and rnd.random() < 0.35:
        return d, follow_variant(d, rnd)
    if any(isinstance(m, dict) and "becomes" in m for m in (d.get("materials") or {}).values()) or any(isinstance(k, dict) and "highest" in k for k in (d.get("links") or {}).values()):
        if rnd.random() < 0.6:
            return d, change_variant(d, rnd)
    if any(isinstance(s, dict) and s.get("windows") for p in d.get("parts", []) for s in p.get("shapes", [])) and rnd.random() < 0.6:
        return d, window_variant(d, rnd)
    if "links" in d and rnd.random() < 0.6:
        return d, link_variant(d, rnd)
    if rnd.random() < 0.15:
        return d, event_variant(d, rnd, ids_of(d))
    if rnd.random() < 0.18:
        return d, strip_variant(d, rnd)
    if rnd.random() < 0.15:
        return d, name_variant(d, rnd)
    if rnd.random() < 0.3:
        return d, scene_variant(d, rnd)
    if rnd.random() < 0.2 and d.get("steps"):
        i = rnd.randrange(len(d["steps"]))
        d["steps"][i]["lens"] = L = lens_variant(d, rnd, ids_of(d))
        return d, "steps/%d/lens -> %s" % (i, json.dumps(L)[:80])
    ps = [p for p in paths(d) if p]
    p = rnd.choice(ps)
    v = get(d, p)
    kind = rnd.random()
    ids = ids_of(d)
    if isinstance(v, bool) or v is None:
        nv = rnd.choice(OTHER)
        desc = "replace with %r" % (nv,)
    elif isinstance(v, (int, float)) and kind < 0.6:
        nv = rnd.choice([v * 0, -v - 1, v * 10, v * 1000, v * 1e-6, v + 1e5, -1e9, 1e9])
        desc = "number %r -> %r" % (v, nv)
    elif isinstance(v, str) and kind < 0.6:
        nv = rnd.choice(["", "a" * 400, " ".join(["word"] * 50), "nope", rnd.choice(ids) if ids else "nope", v.upper(), v + v])
        desc = "string -> %r" % (nv[:30],)
    elif isinstance(v, list) and kind < 0.6:
        c = rnd.random()
        if c < 0.25:
            nv = []
        elif c < 0.5:
            nv = v + v + v
        elif c < 0.75:
            nv = v[:1]
        else:
            nv = list(reversed(v))
        desc = "list (%d) -> (%d)" % (len(v), len(nv))
    elif isinstance(v, dict) and kind < 0.5 and v:
        k = rnd.choice(sorted(v, key=str))
        del v[k]
        return d, "%s: removed %r" % ("/".join(map(str, p)), k)
    else:
        nv = rnd.choice(OTHER)
        desc = "replace %s with %r" % (type(v).__name__, (nv[:20] if isinstance(nv, str) else nv))
    put(d, p, nv)
    return d, "%s: %s" % ("/".join(map(str, p)), desc)


def work(args):
    name, i, data, desc = args
    import validate
    t0 = time.time()
    try:
        R, out = validate.validate(data)
    except Exception:
        return name, i, desc, "crash", traceback.format_exc(limit=3)[-600:], None, time.time() - t0
    if getattr(R, "internal", False):
        return name, i, desc, "internal", R.errors[0][:300], None, time.time() - t0
    if R.errors:
        return name, i, desc, "refused", R.errors[0][:200], None, time.time() - t0
    return name, i, desc, "accepted", "", out, time.time() - t0


def main(argv):
    per = int(argv[argv.index("--per") + 1]) if "--per" in argv else 150
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 1
    jobs = int(argv[argv.index("--jobs") + 1]) if "--jobs" in argv else max(2, (mp.cpu_count() or 4) - 2)
    rnd, turn = random.Random(seed), random.Random(seed + 1)
    tasks = []
    for name in EXAMPLES:
        base = json.loads((ROOT / "examples" / (name + ".json")).read_text(encoding="utf-8"))
        n = per // 2 if name in ("jet-engine", "petrol-engine", "submarine") else per
        for i in range(n):
            m, desc = mutate(base, rnd) if rnd.random() < 0.88 else (copy.deepcopy(base), "as it is")
            if rnd.random() < 0.25:         # what stands outside a step, in white or by a word that is none
                m["outsideStep"] = rnd.choice(["white", "white", "white", "faded", "paper", True, 1, None, ["white"], {"white": 1}])
                desc += " + outsideStep %s" % json.dumps(m["outsideStep"])
            if rnd.random() < 0.3 or desc.startswith("as it is"):
                desc += system_variant(m, rnd)
            if turn.random() < 0.15:        # the end that faces the reader
                m["face"] = turn.choice(["start", "end", "end", "side", "front", True, None, ["end"]])
                desc += " + face %s" % json.dumps(m["face"])
            tasks.append((name, i, m, desc))
    t0 = time.time()
    res = []
    with mp.Pool(jobs) as pool:
        handles = [pool.apply_async(work, (t,)) for t in tasks]
        for t, h in zip(tasks, handles):
            try:
                res.append(h.get(timeout=120))
            except mp.TimeoutError:
                res.append((t[0], t[1], t[3], "hang", "no answer in 120 s", None, 120))
        pool.terminate()
    counts = {}
    for r in res:
        counts[r[3]] = counts.get(r[3], 0) + 1
    out_dir = HERE / "fuzz-out"
    out_dir.mkdir(exist_ok=True)
    acc = [{"id": "%s-%d" % (r[0], r[1]), "desc": r[2], "data": r[5]} for r in res if r[3] == "accepted"]
    for m in acc[::2]:          # every other page draws its side pictures the older way
        m["data"]["sidePictures"] = "scene"
    for m in acc[1::2]:         # and the others draw what a step is not about in white
        m["data"]["outsideStep"] = "white"
    (out_dir / "mutants.json").write_text(json.dumps(acc, ensure_ascii=False), encoding="utf-8")
    import build
    tpl = build.assemble(json.loads((ROOT / "examples" / "ducted-fan.json").read_text(encoding="utf-8")), tokens=True)
    tpl = tpl.replace("<head>", "<head><script>window.__errs=[];addEventListener('error',function(e){__errs.push(String(e.message||e))});</script>", 1)
    (out_dir / "template.html").write_text(tpl, encoding="utf-8", newline="\n")
    print("%d mutants in %.0f s with %d jobs: %s" % (len(res), time.time() - t0, jobs, ", ".join("%s %d" % kv for kv in sorted(counts.items()))))
    for r in res:
        if r[3] in ("crash", "hang", "internal"):
            print(ascii("LEAK %s %s-%d %s | %s" % (r[3].upper(), r[0], r[1], r[2], r[4].strip().replace("\n", " "))))
    print("accepted mutants for the browser harness: %d (tests/fuzz-out/mutants.json)" % len(acc))
    (out_dir / "python-results.json").write_text(json.dumps([r[:5] for r in res], ensure_ascii=False), encoding="utf-8")
    return 1 if counts.get("crash") or counts.get("hang") or counts.get("internal") else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
