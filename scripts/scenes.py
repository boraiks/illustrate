"""The side pictures: pen and wash drawings (and the older scenes) put together from props (scripts/props.json). Structure, sizes and
sense are checked here; the runtime (assets/runtime/scenes.js, props.js) paints them. Python standard library only."""
import json
import math
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
LIB = json.loads((HERE / "props.json").read_text(encoding="utf-8"))
PROPS, SETS, HELPERS = LIB["props"], LIB["sets"], set(LIB["helpers"])
SCENE_KEYS = {"set", "place", "items", "height", "turn", "tilt", "fov", "sky", "clouds", "fit", "zoom", "shift"}
BOOK_KEYS = {"items", "height", "turn", "tilt", "fov", "fit", "zoom", "shift", "ground", "shade", "patch", "notes"}
ITEM_KEYS = {"prop", "at", "turn", "tip", "scale", "floor"}
RANGES = {"height": (60, 150), "turn": (-90, 90), "tilt": (3, 45), "fov": (8, 45), "fit": (0.4, 1), "zoom": (0.5, 3), "clouds": (0, 1)}
SOLIDS = {"box": {"size"}, "cylinder": {"size"}, "ball": {"size"}, "ring": {"size"}, "turned": {"profile"}, "limb": {"points", "radii"}, "plate": {"outline", "thickness"}}
SOLID_KEYS = {"shape", "size", "profile", "points", "radii", "outline", "thickness", "smooth", "at", "rot", "color", "color2", "surface", "pattern", "patternSize", "round"}
SIZES = {"box": 3, "cylinder": (2, 3), "ball": (1, 2, 3), "ring": 2}
HOLDS = {"person", "sleeveHands", "handsDown"}      # what they hold may hang in the air
FREE = HELPERS | {"hose", "pipe", "hailstone", "drop", "bird", "airliner", "helicopter", "sleeveHands", "handsDown", "bonnet", "tailFan", "groundBlock"}


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def vec(v, *n):
    return isinstance(v, list) and len(v) in n and all(is_num(x) for x in v)


def color_ok(v):
    return isinstance(v, str) and (v in LIB["paints"] or re.match(r"^#[0-9a-fA-F]{6}$", v) is not None)


def height_of(o, base):
    """how high the picture of a box or a fact is on the page, in either style"""
    for k in ("bookPicture", "picture"):
        h = (o.get(k) or {}).get("height") if isinstance(o.get(k), dict) else None
        if is_num(h):
            return h
    return base


def check_side(R, path, o, w, base, scene, width):
    """the picture of a box or a fact: a bookPicture; with "sidePictures": "scene" (or for ?side=scene) a scene"""
    if scene or "picture" in o:
        check_scene(R, path + "/picture", o.get("picture"), w)
    if "bookPicture" in o:
        check_book(R, path + "/bookPicture", o["bookPicture"], w, height_of(o, base), width)
    elif "picture" not in o and not scene:
        R.err(path + "/bookPicture", "there is no picture", "Every side box and every fact shows its subject: draw the thing itself, {\"turn\": -20, \"items\": [{\"prop\": \"blender\"}]} (spec, Pictures).")
    elif not scene:
        R.warn(path + "/picture", "this scene is drawn in pen and wash with its setting left out, so its things stand small and apart",
               "Compose a \"bookPicture\" for it: one thing, or a tight group, as large as the frame allows (spec, Pictures).")


def check_scene(R, path, pic, w=214):
    """a box's or a fact's picture; w is its width on the page in px"""
    if not isinstance(pic, dict) or not pic:
        R.err(path, "there is no picture", "Every side box and every fact shows its subject: compose a scene, {\"set\": \"counter\", \"items\": [{\"prop\": \"blender\", \"at\": [0, 0]}]} (reference/library.md).")
        return
    if "view" in pic or any(isinstance(i, dict) and "piece" in i for i in (pic.get("items") or []) if isinstance(pic.get("items"), list)):
        R.err(path, "this is a flat picture made of pieces; side pictures are 3D scenes made of props", "Write {\"set\": ..., \"items\": [{\"prop\": ..., \"at\": [x, z]}]} (reference/library.md). Flat pieces are only for step thumbnails.")
        return
    bad = [k for k in pic if k not in SCENE_KEYS]
    for k in bad:
        R.err(path + "/" + k, "unknown key", "A scene has: %s." % ", ".join(sorted(SCENE_KEYS)))
    for k, (lo, hi) in RANGES.items():
        if k in pic and not (is_num(pic[k]) and lo <= pic[k] <= hi):
            R.err(path + "/" + k, "should be a number from %s to %s, got %r" % (lo, hi, pic[k]), "Leave it out for the default.")
    st = pic.get("set", "studio")
    if st not in SETS:
        R.err(path + "/set", "unknown setting %r" % (st,), "Use one of %s." % ", ".join(SETS))
        st = "studio"
    if "sky" in pic and pic["sky"] not in LIB["skies"]:
        R.err(path + "/sky", "unknown sky %r" % (pic["sky"],), "Use one of %s." % ", ".join(LIB["skies"]))
    if "shift" in pic and not vec(pic["shift"], 2):
        R.err(path + "/shift", "should be [right, up] as shares of the picture's half size", "For example [0, -0.2].")
    pl = pic.get("place")
    if pl is not None:
        if not isinstance(pl, dict):
            R.err(path + "/place", "should be an object", "Such as {\"wall\": \"cream\"}.")
        else:
            for k, v in pl.items():
                if k in ("color", "wall"):
                    if not color_ok(v):
                        R.err(path + "/place/" + k, "unknown colour %r" % (v,), "Use a named paint (reference/library.md) or #rrggbb.")
                elif k in ("rug", "window", "tiles"):
                    if not isinstance(v, bool):
                        R.err(path + "/place/" + k, "should be true or false", "Write true or false.")
                elif k == "windowAt":
                    if not is_num(v):
                        R.err(path + "/place/" + k, "should be a number (metres along the wall)", "For example -1.5.")
                else:
                    R.err(path + "/place/" + k, "unknown key", "A place takes color, wall, rug, window, windowAt, tiles.")
    items = pic.get("items")
    if not isinstance(items, list) or not items:
        R.err(path + "/items", "a picture needs at least one prop", "Show the thing the text is about (reference/library.md).")
        return
    if len(items) > 40:
        R.err(path + "/items", "a picture has more than 40 props", "Show one clear moment: three to six things.")
        return
    n0 = len(R.errors)
    for i, it in enumerate(items):
        check_item(R, path + "/items/%d" % i, it)
    if len(R.errors) > n0 or bad:
        return
    if all(i["prop"] in HELPERS for i in items):
        R.err(path + "/items", "the picture shows only wind, arrows or weather, no real thing", "Show the thing the text is about; build it with \"made\" if the library lacks it.")
        return
    sense(R, path, pic, SETS[st]["surface"], w)


def check_book(R, path, pic, w, h, width):
    """a picture composed for the book style: things floating on the paper, with at most a few words beside them;
    width(text) measures a caption in page px"""
    if not isinstance(pic, dict):
        R.err(path, "a book picture should be an object", "{\"turn\": -20, \"items\": [{\"prop\": \"blender\"}]}")
        return
    for k in pic:
        if k in ("set", "place", "sky", "clouds"):
            R.err(path + "/" + k, "a book picture has no setting: its things float on the paper", "Leave it out. A soft shadow comes by itself; a patch of ground is \"patch\".")
        elif k not in BOOK_KEYS:
            R.err(path + "/" + k, "unknown key", "A book picture has: %s." % ", ".join(sorted(BOOK_KEYS)))
    for k, (lo, hi) in dict(RANGES, shade=(0, 1)).items():
        if k in pic and k in BOOK_KEYS and not (is_num(pic[k]) and lo <= pic[k] <= hi):
            R.err(path + "/" + k, "should be a number from %s to %s, got %r" % (lo, hi, pic[k]), "Leave it out for the default.")
    if "shift" in pic and not vec(pic["shift"], 2):
        R.err(path + "/shift", "should be [right, up] as shares of the picture's half size", "For example [0, -0.2].")
    if pic.get("ground", "shadow") not in ("shadow", "none"):
        R.err(path + "/ground", "should be shadow or none", "Use none for things in the air.")
    pa = pic.get("patch")
    if pa is not None and not (isinstance(pa, dict) and set(pa) <= {"color", "size", "at", "water"} and color_ok(pa.get("color")) and vec(pa.get("size"), 2) and min(pa["size"]) > 0 and ("at" not in pa or vec(pa["at"], 2)) and isinstance(pa.get("water", False), bool)):
        R.err(path + "/patch", "should be {color, size: [across, deep]}, with at and water if needed", "{\"color\": \"leaf\", \"size\": [2, 1.2]}")
    items = pic.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= 40:
        R.err(path + "/items", "a book picture needs 1 to 40 props", "One main thing, or a tight group.")
        return
    n0 = len(R.errors)
    for i, it in enumerate(items):
        check_item(R, path + "/items/%d" % i, it)
    notes = pic.get("notes", [])
    if not isinstance(notes, list) or len(notes) > 3:
        R.err(path + "/notes", "at most 3 captions in a picture", "Two or three words each; the sentence belongs under the picture.")
        return
    rects = []
    for i, n in enumerate(notes):
        p = path + "/notes/%d" % i
        if not isinstance(n, dict) or not isinstance(n.get("text"), str) or not n["text"].strip() or not vec(n.get("at"), 2):
            R.err(p, "a caption needs text and at: [x, y]", "{\"text\": \"Fan air\", \"at\": [150, 90], \"to\": [1, 0.5, 0]}")
            continue
        for k in n:
            if k not in ("text", "at", "to", "align"):
                R.err(p + "/" + k, "unknown key", "A caption has text, at, align, to.")
        if "to" in n and not vec(n["to"], 3):
            R.err(p + "/to", "should be a point [x, height, z] in metres", "On the thing the words name.")
        if n.get("align", "left") not in ("left", "right"):
            R.err(p + "/align", "should be left or right", "right: at is the top right corner of the words.")
        ls = n["text"].split("\n")
        if len(ls) > 2 or any(len(x.split()) > 3 for x in ls):
            R.err(p + "/text", "a caption in a picture has at most 2 lines of 3 words", "Name the part; explain it in the text under the picture.")
        tw = max(width(x) for x in ls)
        x0 = n["at"][0] - (tw if n.get("align") == "right" else 0)
        r = (x0, n["at"][1], x0 + tw, n["at"][1] + 12.5 * len(ls))
        if r[0] < 0 or r[1] < 0 or r[2] > w or r[3] > h:
            R.err(p + "/at", "the caption runs out of the picture (it needs %d x %d px at %s in a picture of %d x %d)" % (math.ceil(tw), round(12.5 * len(ls)), [round(v) for v in n["at"]], w, h), "Move it inward, or shorten it.")
        for j, q in enumerate(rects):
            if max(q[0] - r[2], r[0] - q[2], q[1] - r[3], r[1] - q[3]) < 2:
                R.err(p + "/at", "this caption touches caption %d" % (j + 1), "Move one of them.")
        rects.append(r)
    if len(R.errors) > n0:
        return
    if all(i["prop"] in HELPERS for i in items):
        R.err(path + "/items", "the picture shows only wind, arrows or weather, no real thing", "Show the thing the text is about.")
        return
    sense(R, path, dict(pic, set="air") if pic.get("ground") == "none" else pic, 0, w)


def check_item(R, ip, it):
    if not isinstance(it, dict) or not isinstance(it.get("prop"), str):
        R.err(ip, "a picture's item should be {\"prop\": name, \"at\": [x, z], ...}", "See reference/library.md.")
        return
    name = it["prop"]
    spec = PROPS.get(name)
    if spec is None:
        import difflib
        near = difflib.get_close_matches(name, list(PROPS), 3, 0.5)
        R.err(ip + "/prop", "there is no prop '%s'" % name, ("Did you mean %s? " % " or ".join(near) if near else "") + "Pick one from reference/library.md, or put it together with \"made\" from simple solids.")
        return
    if "at" in it and not vec(it["at"], 2, 3):
        R.err(ip + "/at", "should be [x, z] or [x, height, z] in metres", "x runs to the right, z toward the reader; height starts at the table or the ground.")
    if "turn" in it and not is_num(it["turn"]):
        R.err(ip + "/turn", "should be degrees", "0 faces the reader; positive turns it to the right.")
    if "tip" in it and not vec(it["tip"], 2):
        R.err(ip + "/tip", "should be [forward, sideways] in degrees", "For example [20, 0].")
    if "scale" in it and not (is_num(it["scale"]) and 0.05 <= it["scale"] <= 20):
        R.err(ip + "/scale", "should be from 0.05 to 20", "Props already have their true size; leave scale out unless the picture needs one enlarged.")
    if "floor" in it and not isinstance(it["floor"], bool):
        R.err(ip + "/floor", "should be true or false", "true stands it on the floor below the table or counter.")
    ps = spec["params"]
    for k in it:
        if k not in ps and k not in ITEM_KEYS:
            R.err(ip + "/" + k, "prop '%s' has no key '%s'" % (name, k), "Its own keys: %s." % (", ".join(sorted(ps)) or "none"))
    for k in spec["required"]:
        if k not in it:
            R.err(ip + "/" + k, "prop '%s' needs '%s'" % (name, k), "Add it (%s)." % ps[k])
    for k, t in ps.items():
        if k not in it:
            continue
        v, kp = it[k], ip + "/" + k
        if t == "num":
            if not (is_num(v) and -200 <= v <= 200):
                R.err(kp, "should be a number", "Sizes are in metres, angles in degrees.")
        elif t == "int":
            if not (isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 200) or (k == "skin" and v not in (1, 2, 3, 4)):
                R.err(kp, "should be a whole number" + (" from 1 to 4" if k == "skin" else ""), "See reference/library.md.")
        elif t == "bool":
            if not isinstance(v, bool):
                R.err(kp, "should be true or false", "Write true or false.")
        elif t in ("color", "color|bool"):
            if not (color_ok(v) or v is True and k in ("coat", "apron", "dress", "pack", "gloves") or t == "color|bool" and isinstance(v, bool)):
                R.err(kp, "unknown colour %r" % (v,), "Use a named paint (%s ...) or #rrggbb." % ", ".join(LIB["paints"][:8]))
        elif t == "point3":
            if not vec(v, 3):
                R.err(kp, "should be a point [x, height, z] in metres", "Measured from the prop's own foot point.")
        elif t == "points3":
            if not (isinstance(v, list) and 2 <= len(v) <= 40 and all(vec(p, 3) for p in v)):
                R.err(kp, "should be 2 to 40 points [x, height, z]", "Write [[x, y, z], [x, y, z], ...].")
        elif t.startswith("enum:"):
            opts = t[5:].split("|")
            if v not in opts:
                R.err(kp, "should be one of %s, got %r" % (", ".join(opts), v), "Pick one of those.")
        elif t == "solids":
            check_solids(R, kp, v)


def check_solids(R, path, sol):
    if not isinstance(sol, list) or not 1 <= len(sol) <= 80:
        R.err(path, "should be a list of 1 to 80 solids", "[{\"shape\": \"box\", \"size\": [0.3, 0.2, 0.2], \"at\": [0, 0.1, 0], \"color\": \"red\"}]")
        return
    for i, q in enumerate(sol):
        p = path + "/%d" % i
        if not isinstance(q, dict) or q.get("shape") not in SOLIDS:
            R.err(p + "/shape", "a solid's shape is one of %s" % ", ".join(SOLIDS), "Pick one.")
            continue
        for k in q:
            if k not in SOLID_KEYS:
                R.err(p + "/" + k, "unknown key", "A solid takes %s." % ", ".join(sorted(SOLID_KEYS)))
        for k in SOLIDS[q["shape"]]:
            if k not in q:
                R.err(p + "/" + k, "a %s needs '%s'" % (q["shape"], k), "See reference/library.md.")
        n = SIZES.get(q["shape"])
        if n and "size" in q and not (vec(q["size"], *(n if isinstance(n, tuple) else (n,))) and all(x > 0 for x in q["size"])):
            R.err(p + "/size", "a %s's size is %s positive numbers" % (q["shape"], {"box": "3 [width, height, depth]", "cylinder": "2 or 3 [radius, height, top radius]", "ball": "1 to 3 [radius across, up, deep]", "ring": "2 [radius, thickness]"}[q["shape"]]), "In metres.")
        for k, m in (("profile", 2), ("outline", 2), ("points", 3)):
            if k in q and not (isinstance(q[k], list) and 2 <= len(q[k]) <= 80 and all(vec(z, m) for z in q[k])):
                R.err(p + "/" + k, "should be a list of points with %d numbers each" % m, "At least two points" + (" [radius, height] from the bottom up." if k == "profile" else "."))
        if "radii" in q and not (isinstance(q["radii"], list) and len(q["radii"]) >= 2 and all((is_num(z) and z > 0) or (vec(z, 2) and min(z) > 0) for z in q["radii"])):
            R.err(p + "/radii", "should be a radius, or [across, deep], for each point", "For example [0.03, 0.02].")
        if "thickness" in q and not (is_num(q["thickness"]) and q["thickness"] > 0):
            R.err(p + "/thickness", "should be a positive number", "In metres.")
        for k in ("at", "rot"):
            if k in q and not vec(q[k], 3):
                R.err(p + "/" + k, "should be three numbers", "at in metres [x, height, z]; rot in degrees.")
        for k in ("color", "color2"):
            if k in q and not color_ok(q[k]):
                R.err(p + "/" + k, "unknown colour %r" % (q[k],), "Use a named paint or #rrggbb.")
        for k in ("round", "patternSize"):
            if k in q and not (is_num(q[k]) and q[k] >= 0):
                R.err(p + "/" + k, "should be a number from 0", "In metres.")
        if "smooth" in q and not isinstance(q["smooth"], bool):
            R.err(p + "/smooth", "should be true or false", "Write true or false.")
        if "surface" in q and q["surface"] not in LIB["surfaces"]:
            R.err(p + "/surface", "unknown surface %r" % (q["surface"],), "Use one of %s." % ", ".join(LIB["surfaces"]))
        if "pattern" in q and q["pattern"] not in LIB["patterns"]:
            R.err(p + "/pattern", "unknown pattern %r" % (q["pattern"],), "Use one of %s." % ", ".join(LIB["patterns"]))


# ---------------- does the picture make sense? ----------------
def bounds(it, drop):
    """a rough box round a prop: [x0, y0, z0, x1, y1, z1] in metres"""
    a = it.get("at") or [0, 0]
    a = [a[0], 0, a[1]] if len(a) == 2 else list(a)
    if it.get("floor"):
        a[1] -= drop
    k = it.get("scale", 1)
    pts = it.get("points")
    if it["prop"] == "made":
        q = []
        for s in it["solids"]:
            c = s.get("at", [0, 0, 0])
            z = s.get("size") or []
            if s["shape"] == "box":
                e = [z[0] / 2, z[1] / 2, z[2] / 2]
            elif s["shape"] == "cylinder":
                e, c = [max(z[0], z[-1] if len(z) == 3 else 0), z[1] / 2, max(z[0], z[-1] if len(z) == 3 else 0)], [c[0], c[1] + z[1] / 2, c[2]]
            elif s["shape"] == "ball":
                e = (z * 3)[:3] if len(z) == 1 else [z[0], z[1], z[-1] if len(z) == 3 else z[0]]
            elif s["shape"] == "ring":
                e = [z[0] + z[1]] * 3
            else:
                ps = s.get("points") or [[p[0], p[1], 0] for p in s.get("outline") or s.get("profile")]
                q += [[c[j] + p[j] for j in range(3)] for p in ps]
                continue
            q += [[c[j] - e[j] for j in range(3)], [c[j] + e[j] for j in range(3)]]
        lo, hi = [min(p[j] for p in q) for j in range(3)], [max(p[j] for p in q) for j in range(3)]
    elif pts:
        r = it.get("radius", it.get("spread", 0.05))
        lo, hi = [min(p[j] for p in pts) - r for j in range(3)], [max(p[j] for p in pts) + r for j in range(3)]
    else:
        z = list(PROPS[it["prop"]]["size"] or [1, 1, 1])
        if is_num(it.get("tall")):
            f = it["tall"] / z[1]
            z = [z[0] * f, z[1] * f, z[2] * f] if it["prop"] in ("tree", "waterTower", "windTurbine", "mountain") else [z[0], it["tall"], z[2]]
        for j, n in ((0, "width"), (2, "depth")):
            if is_num(it.get(n)):
                z[j] = it[n]
        lo, hi = [-z[0] / 2, 0, -z[2] / 2], [z[0] / 2, z[1], z[2] / 2]
        if it["prop"] == "wellSection":
            lo[1], hi[1] = -(it.get("deep") or 9), 1.3
        if it["prop"] in ("trumpet", "baton", "bonnet", "hailstone"):
            lo[1], hi[1] = -z[1] / 2, z[1] / 2
        if "tip" in it:
            m = max(z)
            lo, hi = [-m, -m * 0.4, -m], [m, m, m]
    if it.get("turn"):
        t = math.radians(it["turn"])
        c, s = abs(math.cos(t)), abs(math.sin(t))
        mx, mz, ex, ez = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, (hi[0] - lo[0]) / 2, (hi[2] - lo[2]) / 2
        cx, cz = mx * math.cos(t) + mz * math.sin(t), -mx * math.sin(t) + mz * math.cos(t)
        fx, fz = ex * c + ez * s, ex * s + ez * c
        lo, hi = [cx - fx, lo[1], cz - fz], [cx + fx, hi[1], cz + fz]
    return [a[j] + lo[j] * k for j in range(3)] + [a[j] + hi[j] * k for j in range(3)]


def sense(R, path, pic, surface, w):
    items = pic["items"]
    bx = [bounds(i, surface) for i in items]
    real = [b for i, b in zip(items, bx) if i["prop"] not in HELPERS]
    span = max(max(b[3] for b in real) - min(b[0] for b in real), max(b[4] for b in real) - min(b[1] for b in real), 1e-6)
    for i, (it, b) in enumerate(zip(items, bx)):
        ip = path + "/items/%d" % i
        if it["prop"] in FREE:
            continue
        ground = -surface if it.get("floor") else 0
        tol = 0.04 * max(b[4] - b[1], b[3] - b[0]) + 0.02
        if b[1] > ground + tol and pic.get("set") != "air":
            held = False
            for j, (o, q) in enumerate(zip(items, bx)):
                if j == i or o["prop"] in HELPERS:
                    continue
                reach = 0.55 * o.get("scale", 1) if o["prop"] in HOLDS else tol
                if all(b[k] - reach <= q[k + 3] and q[k] - reach <= b[k + 3] for k in range(3)):
                    held = True
                    break
            if not held:
                R.err(ip + "/at", "the %s hangs in the air: nothing is under it and nobody holds it" % it["prop"],
                      "Stand it on the ground (leave the height out), put a table under it, or move it to a hand.")
        if (b[4] - b[1]) / span < 0.035 and (b[3] - b[0]) / span < 0.05:
            R.warn(ip, "the %s would be only a few pixels large beside the rest of the picture" % it["prop"],
                   "Props have their true sizes. Choose things of like size, bring this one to the front, or enlarge it with \"scale\".")
