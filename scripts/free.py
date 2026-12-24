"""Solids placed freely in space: a file with "space": "xyz" writes every place as [x, y, z], x to the right, y up and z toward
the reader, however the thing stands. Each `solid` names a form (a box, a plan with a depth, a turned shape, a rod, a tube, a
lens, a spring, a ball, a gear wheel) with the sizes a person would measure. Here they become a few plain pieces, each with a
place of its own, and all other points of the file are written in the machine's own [r, s, phi]; so labels, steps, close-ups
and the checks work on them as on any other shape. The page draws the same pieces (assets/runtime/solid.js, the twin of what is
measured here). Python standard library only."""
import math

import expand as EX
import soft as SF
import solids as SO

NAMED = {"right": (1.0, 0.0, 0.0), "left": (-1.0, 0.0, 0.0), "up": (0.0, 1.0, 0.0), "down": (0.0, -1.0, 0.0), "front": (0.0, 0.0, 1.0), "back": (0.0, 0.0, -1.0)}
FORMS = {"box": ({"at", "size", "round", "wall", "open", "holes"}, {"at", "size"}),
         "plan": ({"at", "outline", "depth", "holes", "round", "curved", "bevel", "wall", "open"}, {"at", "outline", "depth"}),
         "turned": ({"at", "profile", "curved"}, {"at", "profile"}),
         "rod": ({"from", "to", "radius", "bore"}, {"from", "to", "radius"}),
         "tube": ({"path", "radius", "bore", "bend"}, {"path", "radius"}),
         "lens": ({"at", "radius", "edge", "front", "back"}, {"at", "radius", "edge"}),
         "spring": ({"from", "to", "radius", "turns", "wire"}, {"from", "to", "radius", "turns", "wire"}),
         "ball": ({"at", "radius"}, {"at", "radius"}),
         "gear": ({"at", "teeth", "radius", "tooth", "depth", "bore"}, {"at", "teeth", "radius", "depth"})}
SHARED = {"type", "form", "name", "material", "toward", "spin", "cut", "with", "repeat", "mirror", "loose"}
FACES_ON = {"box": "front", "plan": "front", "turned": "up", "lens": "left", "gear": "front", "ball": "up"}      # toward, when it is not said
MOST = 400          # copies of one solid


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) < 1e5


def triple(v):
    return isinstance(v, list) and len(v) == 3 and all(is_num(x) for x in v)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(v):
    n = math.sqrt(dot(v, v))
    return tuple(x / n for x in v)


def way(v):
    """a direction: one of six words, or [x, y, z]; None when it is neither"""
    if isinstance(v, str):
        return NAMED.get(v)
    return unit(v) if triple(v) and dot(v, v) > 1e-12 else None


def about(p, axis, deg):
    """a point or direction turned about an axis through the origin, anticlockwise as seen from the axis's tip"""
    a = math.radians(deg)
    c, s, d, w = math.cos(a), math.sin(a), dot(p, axis), cross(axis, p)
    return tuple(p[k] * c + w[k] * s + axis[k] * d * (1 - c) for k in range(3))


def basis(w):
    """the two directions an outline is drawn in, across `toward`: x and y for front and back, z and y for right and left, x and z
    for up and down; for a slanting one, level and upward"""
    m = max(range(3), key=lambda k: abs(w[k]))
    if abs(w[m]) > 1 - 1e-9:
        return [((0.0, 0.0, 1.0), (0.0, 1.0, 0.0)), ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0)), ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0))][m]
    v = unit(tuple((0.0, 1.0, 0.0)[k] - w[1] * w[k] for k in range(3)))
    u = cross(v, w)
    lead = u[0] if abs(u[0]) > 1e-9 else u[2]
    return (u if lead > 0 else tuple(-x for x in u)), v


# ---------------- outlines ----------------
def circle(u, v, r, n=48):
    return [[u + r * math.sin(2 * math.pi * k / n), v + r * math.cos(2 * math.pi * k / n)] for k in range(n)]


def area(P):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) / 2


def rounded(P, r):
    """the outline with every corner drawn as an arc of this radius, less where its sides are too short for it"""
    if r <= 0:
        return P
    out, n = [], len(P)
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        p, q = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1])
        lp, lq = math.hypot(*p), math.hypot(*q)
        if min(lp, lq) < 1e-9:
            continue
        cos = max(-1.0, min(1.0, (p[0] * q[0] + p[1] * q[1]) / (lp * lq)))
        half = math.acos(cos) / 2
        if half > math.radians(86) or half < 1e-3:
            out.append(list(b))
            continue
        t = min(r / math.tan(half), 0.48 * lp, 0.48 * lq)
        A, B = (b[0] + p[0] / lp * t, b[1] + p[1] / lp * t), (b[0] + q[0] / lq * t, b[1] + q[1] / lq * t)
        k, rr = max(2, int(math.ceil((math.pi - 2 * half) / math.radians(12)))), t * math.tan(half)
        m = unit((p[0] / lp + q[0] / lq, p[1] / lp + q[1] / lq, 0.0))
        o = (b[0] + m[0] * rr / math.sin(half), b[1] + m[1] * rr / math.sin(half))
        a0, a1 = math.atan2(A[1] - o[1], A[0] - o[0]), math.atan2(B[1] - o[1], B[0] - o[0])
        d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [[o[0] + rr * math.cos(a0 + d * j / k), o[1] + rr * math.sin(a0 + d * j / k)] for j in range(k + 1)]
    return out


def inside(P, w):
    """the outline a wall's thickness further in, or None when there is no room for one"""
    n, s, out = len(P), 1 if area(P) > 0 else -1, []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        p, q = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        lp, lq = math.hypot(*p) or 1e-9, math.hypot(*q) or 1e-9
        e, f = (-p[1] / lp * s, p[0] / lp * s), (-q[1] / lq * s, q[0] / lq * s)
        k = max(0.25, 1 + e[0] * f[0] + e[1] * f[1])
        out.append([b[0] + w * (e[0] + f[0]) / k, b[1] + w * (e[1] + f[1]) / k])
    ok = area(out) * s > 0 and all(SO.poly_in(P, *q) and min(SO.seg_d(q[0], q[1], x, y) for x, y in zip(P, P[1:] + P[:1])) > 0.9 * w for q in out)
    return out if ok else None


def outline(R, path, v, what="outline"):
    """an outline as written: points [u, v] and arcs; a list of points, or None with the reason reported"""
    if isinstance(v, list) and any(isinstance(q, list) and q and q[0] == "arc" for q in v):
        v = EX.arcs(R, path, v)
        if not v:
            return None
    if not (isinstance(v, list) and len(v) >= 3 and all(isinstance(q, list) and len(q) in (2, 3) and all(is_num(x) for x in q) for q in v)):
        R.err(path, "an %s is a list of three or more points [u, v]" % what, "Trace it once round. A corner may be an arc: [\"arc\", u, v, radius, from, to].")
        return None
    P = [list(q) for q in v]
    if len(P) > 3 and math.dist(P[0][:2], P[-1][:2]) < 1e-9:
        P.pop()
    return P


def crosses(P):
    n = len(P)
    return next(((i, j) for i in range(n) for j in range(i + 2, n) if (i or j < n - 1) and SO.cross(P[i], P[(i + 1) % n], P[j], P[(j + 1) % n])), None)


def opening(R, path, h):
    """a hole in a plan: an outline, or a round or square one by its place and size"""
    if isinstance(h, list):
        P = outline(R, path, h, "opening")
        return P and [q[:2] for q in P]
    at = h.get("at") if isinstance(h, dict) else None
    if isinstance(at, list) and len(at) == 2 and all(is_num(x) for x in at):
        if is_num(h.get("radius")) and h["radius"] > 0:
            return circle(at[0], at[1], h["radius"])
        s = h.get("size")
        if isinstance(s, list) and len(s) == 2 and all(is_num(x) and x > 0 for x in s):
            return rounded([[at[0] + a * s[0] / 2, at[1] + b * s[1] / 2] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], h.get("round", 0) if is_num(h.get("round", 0)) else 0)
    R.err(path, "a hole is an outline, or {\"at\": [u, v], \"radius\": ...} or {\"at\": [u, v], \"size\": [a, b]}", "Its place is measured as the outline's points are.")
    return None


# ---------------- one form into pieces ----------------
def slab(O, w0, w1, holes=(), bevel=0.0):
    return {"k": "plan", "outline": [q[:2] for q in O], "holes": [[q[:2] for q in h] for h in holes], "w": [w0, w1], "bevel": bevel}


def hollow(R, path, O, w0, w1, wall, open_, holes):
    """an outline pulled up to a closed body with a hollow in it: the wall round it, and an end each side (a "low" and a "high"
    one) with holes, or none where it is open"""
    I = inside(O, wall)
    if I is None or w1 - w0 <= (2 - len(open_)) * wall * 1.05:
        R.err(path + "/wall", "a wall of %g leaves no hollow in this body" % wall, "Make it thinner: about a twentieth of its size looks right.")
        return []
    if any(not SO.poly_in(I, *q) for h in holes.values() for c in h for q in c):
        R.err(path + "/holes", "a hole runs into the walls beside it", "Make it smaller, or move it toward the middle: the hollow reaches from %.3g to %.3g and from %.3g to %.3g about the solid's middle." % tuple(f(q[k] for q in I) for k in (0, 1) for f in (min, max)))
        return []
    return [{"k": "shell", "outline": [q[:2] for q in O], "inner": I, "w": [w0, w1], "wall": wall, "open": sorted(open_), "holes": {e: holes.get(e, []) for e in ("low", "high")}}]


def slabs(g):
    """a hollow body as the wall round it and its two ends, for measuring"""
    if g["k"] != "shell":
        return [g]
    (w0, w1), t, op = g["w"], g["wall"], g["open"]
    return [slab(g["outline"], w0 + (0 if "low" in op else t), w1 - (0 if "high" in op else t), [g["inner"]])] + [slab(g["outline"], a, a + t, g["holes"][e]) for e, a in (("low", w0), ("high", w1 - t)) if e not in op]


SIDES = {"right": (0, 1), "left": (0, -1), "up": (1, 1), "down": (1, -1), "front": (2, 1), "back": (2, -1)}


def box(R, path, sh, w):
    """a box, its size along x, y and z before it is turned: (pieces, toward). Its rounded edges run along `toward`; a hollow one
    can be open, or have holes, in the two sides that face along it"""
    size, wall, rnd = sh["size"], sh.get("wall", 0), sh.get("round", 0)
    if not (triple(size) and min(size) > 0):
        R.err(path + "/size", "size is [x, y, z]: how wide, how high, how deep", "Three numbers above 0.")
        return [], w
    op = sh.get("open", [])
    op = [op] if isinstance(op, str) else op
    hs = sh.get("holes", [])
    if not isinstance(op, list) or not all(isinstance(q, str) and q in SIDES for q in op) or not isinstance(hs, list) or not all(isinstance(h, dict) and h.get("side") in SIDES for h in hs):
        R.err(path + ("/holes" if isinstance(hs, list) and hs else "/open"), "a side is one of %s" % ", ".join(SIDES), "\"open\": \"up\" for a box without a lid; \"holes\": [{\"side\": \"left\", \"at\": [x, y, z], \"radius\": 2}].")
        return [], w
    if (op or hs) and not wall:
        R.err(path + "/wall", "only a hollow box can be open or have holes", "Write \"wall\": the thickness of its walls.")
        return [], w
    axes = {SIDES[q][0] for q in op}
    if len(axes) > 1:
        R.err(path + "/open", "a box is open in one side or in two that face each other", "Build it from several solids, or cut a large hole in the other side.")
        return [], w
    axes = axes or {SIDES[h["side"]][0] for h in hs if max(range(3), key=lambda j: abs(w[j])) not in {SIDES[q["side"]][0] for q in hs}}      # (a side with a hole is best one of its ends)
    if axes and (sh.get("toward") is None or op):
        k = min(axes)
        if op and sh.get("toward") is not None and abs(w[k]) < 0.99:
            R.err(path + "/toward", "the open side does not face along `toward`", "Leave `toward` out: a box takes it from its open side.")
            return [], w
        if abs(w[k]) < 0.99:
            w = tuple(float(j == k) for j in range(3))
    k = max(range(3), key=lambda j: abs(w[j]))
    if abs(w[k]) < 0.99:
        R.err(path + "/toward", "a box points along x, y or z", "Turn it with `spin`, in degrees about `toward`: \"toward\": \"front\", \"spin\": 45. For another slant write a `plan`.")
        return [], w
    s = 1 if w[k] > 0 else -1
    U, V = basis(w)
    i, j = [max(range(3), key=lambda q: abs(d[q])) for d in (U, V)]
    hu, hv, hw = size[i] / 2, size[j] / 2, size[k] / 2
    if not rnd and not wall:
        return [{"k": "box", "h": [hu, hv, hw]}], w
    O = rounded([[-hu, -hv], [hu, -hv], [hu, hv], [-hu, hv]], rnd)
    if not wall:
        return [slab(O, -hw, hw, (), min(0.35 * rnd, 0.2 * hw))], w
    holes = {}
    for n, h in enumerate(hs):
        p, at = "%s/holes/%d" % (path, n), h.get("at")
        if not triple(at):
            R.err(p + "/at", "a hole's place is a point [x, y, z] in space", "For example the middle of the lens that sits in it.")
            continue
        if SIDES[h["side"]][0] != k:      # through the wall round it: worked out where the solid stands
            sh.setdefault("_voids", []).append((p, h))
            continue
        q = opening(R, p, {"at": [at[i] - sh["at"][i], at[j] - sh["at"][j]], **{x: h[x] for x in ("radius", "size", "round") if x in h}})
        if q and not all(SO.poly_in(O, *x) for x in q):
            R.err(p, "the hole runs over the edge of its side", "The side reaches from %g to %g and from %g to %g." % (sh["at"][i] - hu, sh["at"][i] + hu, sh["at"][j] - hv, sh["at"][j] + hv))
        elif q:
            holes.setdefault("high" if SIDES[h["side"]][1] * s > 0 else "low", []).append(q)
    return hollow(R, path, O, -hw, hw, wall, {"high" if SIDES[q][1] * s > 0 else "low" for q in op}, holes), w


def voids(R, sh, S):
    """holes through the walls round a box, where they are in the machine's own frame"""
    out = []
    for p, h in sh.pop("_voids", []):
        k, sg = SIDES[h["side"]]
        a, b = [j for j in range(3) if j != k]
        s, r = h.get("size"), h.get("radius")
        if not (is_num(r) and r > 0 or isinstance(s, list) and len(s) == 2 and all(is_num(x) and x > 0 for x in s)):
            R.err(p, "a hole has a radius, or a size [a, b]", "The two numbers of a size run along the other two directions, in the order x, y, z.")
            continue
        c, half = list(h["at"]), [r, r] if r else [x / 2 for x in s]
        c[k] = sh["at"][k] + sg * (sh["size"][k] - sh["wall"]) / 2
        if any(abs(h["at"][j] - sh["at"][j]) + w > sh["size"][j] / 2 - sh["wall"] * 0.99 for j, w in ((a, half[0]), (b, half[1]))):
            R.err(p, "the hole runs over the edge of its side", "Make it smaller, or move it toward the middle of that side.")
            continue
        e = lambda j: [round(x, 6) for x in S.dir(tuple(float(i == j) for i in range(3)))]
        out.append({"at": [round(x, 5) for x in S.pt(c)], "deep": round(0.51 * sh["wall"] + 1e-4, 5), "axis": e(k), "u": e(a), **({"r": r} if r else {"half": half})})
    return out


def in_void(q, h):
    d = tuple(q[k] - h["at"][k] for k in range(3))
    if abs(dot(d, h["axis"])) > h["deep"]:
        return False
    u, v = dot(d, h["u"]), dot(d, cross(h["axis"], h["u"]))
    return u * u + v * v < h["r"] ** 2 if h.get("r") else abs(u) < h["half"][0] and abs(v) < h["half"][1]


def bulge(r, h, n=8):
    """the points [r, height] of a lens's face, from its edge to the axis: a piece of a ball of this height"""
    if abs(h) < 1e-9:
        return [[0.0, 0.0]]
    R0 = (r * r + h * h) / (2 * abs(h))
    top = math.asin(min(1.0, r / R0))
    return [[R0 * math.sin(top * (1 - k / n)), math.copysign(R0 * math.cos(top * (1 - k / n)) - (R0 - abs(h)), h)] for k in range(1, n + 1)]


def fillet(P, r):
    """a line through points in space with its corners rounded"""
    out = [tuple(P[0])]
    for a, b, c in zip(P, P[1:], P[2:]):
        p, q = [tuple(x[k] - b[k] for k in range(3)) for x in (a, c)]
        lp, lq = math.sqrt(dot(p, p)), math.sqrt(dot(q, q))
        if min(lp, lq) < 1e-9:
            continue
        half = math.acos(max(-1.0, min(1.0, dot(p, q) / (lp * lq)))) / 2
        if half > math.radians(87) or r <= 0:
            out.append(tuple(b))
            continue
        t = min(r / math.tan(max(half, 0.05)), 0.48 * lp, 0.48 * lq)
        A, B = [tuple(b[k] + x[k] / l * t for k in range(3)) for x, l in ((p, lp), (q, lq))]
        for j in range(9):
            u = j / 8
            out.append(tuple((1 - u) ** 2 * A[k] + 2 * u * (1 - u) * b[k] + u * u * B[k] for k in range(3)))
    return out + [tuple(P[-1])]


def pieces(R, path, sh):
    """one solid as written: (its pieces in their own [u, v, w], its place, its u, v and w in space), or None"""
    form, n0 = sh["form"], len(R.errors)
    for k in ("wall", "round", "bevel", "bore", "bend", "tooth"):
        if k in sh and not (is_num(sh[k]) and sh[k] >= 0):
            R.err(path + "/" + k, "should be a number, 0 or more", "Leave it out for none.")
    for k in ("depth", "edge", "wire", "turns") + (("radius",) if form in ("tube", "lens", "spring", "gear") else ()):
        if k in sh and not (is_num(sh[k]) and sh[k] > 0):
            R.err(path + "/" + k, "should be a number above 0", "Measure it on the real thing.")
    for k in ("at", "from", "to"):
        if k in sh and not triple(sh[k]):
            R.err(path + "/" + k, "a place is [x, y, z]: right, up, toward the reader", "Three numbers.")
    if "spin" in sh and not is_num(sh["spin"]):
        R.err(path + "/spin", "spin is degrees about `toward`", "Above 0 it turns anticlockwise, as seen with `toward` pointing at you.")
    w = way(sh.get("toward", FACES_ON.get(form, "up")))
    if w is None:
        R.err(path + "/toward", "toward is right, left, up, down, front, back, or a direction [x, y, z]", "It is the way the depth, the turning axis or the lens points.")
    if len(R.errors) > n0:
        return None
    at, got = sh.get("at"), []
    if form == "box":
        got, w = box(R, path, sh, w)
    elif form in ("plan", "gear"):
        if form == "gear":
            z, r = sh["teeth"], sh["radius"]
            if not (isinstance(z, int) and 6 <= z <= 200):
                R.err(path + "/teeth", "a wheel has 6 to 200 teeth", "Count them on the real one; a very fine one may have fewer.")
                return None
            t = sh.get("tooth", 2.1 * r / z)
            O = [[rr * math.sin(a), rr * math.cos(a)] for i in range(z) for f, rr in ((-0.36, r - 0.55 * t), (-0.245, r), (-0.12, r + 0.45 * t), (0.12, r + 0.45 * t), (0.245, r), (0.36, r - 0.55 * t)) for a in [2 * math.pi * (i + f) / z]]
            holes, wall = [circle(0, 0, sh["bore"])] if sh.get("bore") else [], 0
        else:
            O, wall = outline(R, path + "/outline", sh["outline"]), sh.get("wall", 0)
            if O and sh.get("curved"):
                far = min(q[0] for q in O) - 1        # (a soft line keeps off an axis; a plan has none)
                O = [[q[0] + far, q[1]] for q in SF.curve([[q[0] - far] + q[1:] for q in O])]
            if O:
                O = rounded([q[:2] for q in O], sh.get("round", 0))
                bad = crosses(O)
                if bad:
                    R.err(path + "/outline", "the outline crosses itself near [%.3g, %.3g]" % tuple(O[bad[0]]), "Trace it once round without crossing.")
            holes = [opening(R, "%s/holes/%d" % (path, i), h) for i, h in enumerate(sh.get("holes") or [])] if isinstance(sh.get("holes", []), list) else [None]
            ends = [h.get("side") if isinstance(h, dict) else None for h in sh.get("holes") or []] if None not in holes else []
            if any(e is not None and (not wall or not isinstance(e, str) or e not in NAMED or abs(dot(NAMED[e], w)) < 0.7) for e in ends):
                R.err(path + "/holes", "`side` names the end of a hollow plan that a hole is in", "Without it the hole goes through both ends.")
                return None
        if len(R.errors) > n0 or not O or None in holes:
            return None
        h = sh["depth"] / 2
        if wall:
            op = sh.get("open", [])
            op = [op] if isinstance(op, str) else op
            if not isinstance(op, list) or not all(isinstance(q, str) and q in NAMED and abs(dot(NAMED[q], w)) > 0.7 for q in op):
                R.err(path + "/open", "a hollow plan can be open at the end it points to and at the other one", "Its ends face %s." % " and ".join(q for q in NAMED if abs(dot(NAMED[q], w)) > 0.7))
                return None
            got = hollow(R, path, O, -h, h, wall, {"high" if dot(NAMED[q], w) > 0 else "low" for q in op}, {x: [h for h, e in zip(holes, ends) if e is None or (dot(NAMED[e], w) > 0) == (x == "high")] for x in ("high", "low")})
        else:
            got = [slab(O, -h, h, holes, min(sh.get("bevel", 0), 0.45 * sh["depth"]))]
    elif form == "turned":
        P = outline(R, path + "/profile", sh["profile"], "profile")
        if P and min(q[0] for q in P) < 0:
            R.err(path + "/profile", "a profile's points are [distance from its axis, way along it], and one distance is below 0", "Trace one half of the section only.")
        elif P:
            P = [q[:2] for q in (SF.curve(P) if sh.get("curved") else P)]
            bad = crosses(P)
            if bad:
                R.err(path + "/profile", "the profile crosses itself near [%.3g, %.3g]" % tuple(P[bad[0]]), "Trace the section once round: out along one side, back along the other.")
            got = [{"k": "turned", "loop": P}]
    elif form == "rod":
        r = sh["radius"] if isinstance(sh["radius"], list) else [sh["radius"]] * 2
        d = tuple(sh["to"][k] - sh["from"][k] for k in range(3))
        L, b = math.sqrt(dot(d, d)), sh.get("bore", 0)
        if len(r) != 2 or not all(is_num(x) and x >= 0 for x in r) or max(r) <= 0 or L < 1e-6 or b >= max(min(r), 1e-9) and b > 0:
            R.err(path + "/radius", "a rod runs from one point to another, with a radius or [at from, at to], and a bore less than that", "For example \"from\": [0, 0, 0], \"to\": [0, 4, 0], \"radius\": 0.5.")
            return None
        at, w = sh["from"], unit(d)
        got = [{"k": "turned", "loop": [[b, 0.0], [r[0], 0.0], [r[1], L], [b, L]]}]
    elif form == "tube":
        P = sh["path"]
        if not (isinstance(P, list) and len(P) >= 2 and all(triple(q) for q in P)):
            R.err(path + "/path", "a path is two or more points [x, y, z]", "The middle line of the pipe or wire.")
            return None
        at, w = [0.0, 0.0, 0.0], (0.0, 0.0, 1.0)
        got = [{"k": "tube", "path": [list(q) for q in fillet(P, sh.get("bend", 2 * sh["radius"]))], "r": sh["radius"], **({"bore": sh["bore"]} if sh.get("bore") else {})}]
        if sh.get("bore", 0) >= sh["radius"]:
            R.err(path + "/bore", "the bore is as wide as the tube", "Make it smaller than the radius, %g." % sh["radius"])
    elif form == "lens":
        r, e = sh["radius"], sh["edge"] / 2
        f, b = sh.get("front", 0), sh.get("back", 0)
        if not (is_num(f) and is_num(b) and max(abs(f), abs(b)) <= r and sh["edge"] + f + b > 0):
            R.err(path + "/front", "front and back say how far each face bulges out in its middle (below 0: how far it is hollowed)", "A burning glass of radius 3: \"edge\": 0.3, \"front\": 0.6, \"back\": 0.6.")
            return None
        top, low = bulge(r, f), bulge(r, b)
        got = [{"k": "turned", "loop": [[r, -e], [r, e]] + [[x, e + y] for x, y in top] + [[x, -e - y] for x, y in reversed(low)]}]
    elif form == "spring":
        d = tuple(sh["to"][k] - sh["from"][k] for k in range(3))
        L = math.sqrt(dot(d, d))
        if L < 2.05 * sh["wire"] * sh["turns"]:
            R.err(path + "/turns", "%g turns of a wire of radius %g need a length of %.2f, and this spring is %.2f long" % (sh["turns"], sh["wire"], 2.05 * sh["wire"] * sh["turns"], L), "At most %d turns." % max(1, int(L / 2.05 / sh["wire"])))
            return None
        at, w = sh["from"], unit(d)
        got = [{"k": "coil", "r": sh["radius"], "w": [sh["wire"], L - sh["wire"]], "turns": sh["turns"], "wire": sh["wire"]}]
    elif form == "ball":
        r = sh["radius"] if isinstance(sh["radius"], list) else [sh["radius"]] * 3
        if len(r) != 3 or not all(is_num(x) and x > 0 for x in r):
            R.err(path + "/radius", "a ball has one radius, or three: along x, y and z", "Numbers above 0.")
            return None
        U, V = basis(w)
        got = [{"k": "ball", "r": [math.sqrt(sum((d[k] * r[k]) ** 2 for k in range(3))) for d in (U, V, w)]}]
    if len(R.errors) > n0 or not got:
        return None
    U, V = basis(w) if form != "tube" else ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    a = sh.get("spin", 0)
    if a:
        U, V = about(U, w, a), about(V, w, a)
    return got, tuple(map(float, at)), (U, V, w)


def flipped(p):
    """a piece seen in a mirror that turns its u about (so that its u, v and w are right-handed)"""
    if p["k"] == "plan":
        return dict(p, outline=[[-q[0], q[1]] for q in p["outline"]], holes=[[[-q[0], q[1]] for q in h] for h in p["holes"]])
    if p["k"] == "shell":
        return dict(p, outline=[[-q[0], q[1]] for q in p["outline"]], inner=[[-q[0], q[1]] for q in p["inner"]], holes={e: [[[-q[0], q[1]] for q in h] for h in H] for e, H in p["holes"].items()})
    return dict(p, path=[[-q[0], q[1], q[2]] for q in p["path"]]) if p["k"] == "tube" else p


def copies(R, path, v, at, B):
    """the places of a repeated solid: a row by `step`, or a ring by `round`, or both one after the other"""
    out = [(at, B)]
    for i, q in enumerate(v if isinstance(v, list) else [v]):
        n, w = (q.get("count"), way(q.get("round", "up"))) if isinstance(q, dict) else (None, None)
        if not (isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= MOST) or set(q) - {"count", "step", "round", "about", "angle"} or ("step" in q) == ("round" in q) or "step" in q and not triple(q["step"]) or w is None or not triple(q.get("about", [0, 0, 0])) or not is_num(q.get("angle", 360)):
            R.err(path, "repeat is {\"count\": 5, \"step\": [2, 0, 0]} for a row or {\"count\": 8, \"round\": \"right\", \"about\": [x, y, z]} for a ring, or a list of two of them", "angle: how far round, 360 when it is left out.")
            return None
        if "step" in q:
            out = [(tuple(a[k] + q["step"][k] * j for k in range(3)), b) for a, b in out for j in range(n)]
        else:
            o, full = q.get("about", [0, 0, 0]), q.get("angle", 360)
            turn = [full * j / (n if abs(full) >= 360 else max(1, n - 1)) for j in range(n)]
            out = [(tuple(x + y for x, y in zip(o, about(tuple(a[k] - o[k] for k in range(3)), w, t))), tuple(about(d, w, t) for d in b)) for a, b in out for t in turn]
    if len(out) > MOST:
        R.err(path, "%d copies of one solid; at most %d" % (len(out), MOST), "Draw fewer, a little larger: the reader sees a row, not a number.")
        return None
    return out


# ---------------- the file in the machine's own places ----------------
class Space:
    """x, y and z of the file in the machine's own frame. The main axis runs through the middle of the thing: the framing, the
    camera and the turning go by it"""
    def __init__(self, up, middle=(0.0, 0.0, 0.0)):
        self.up, self.o = up, middle

    def dir(self, p):
        return (p[0], p[1], p[2]) if self.up else (-p[1], p[0], p[2])

    def pt(self, p):
        return self.dir(tuple(p[k] - self.o[k] for k in range(3)))

    def polar(self, p):
        q = self.pt(p)
        return [round(math.hypot(q[0], q[2]), 4), round(q[1], 4), round(math.degrees(math.atan2(q[0], q[2])), 3)]


def local(M, p):
    """a point of the machine as a piece measures it"""
    q = (p[0] - M[9], p[1] - M[10], p[2] - M[11])
    return tuple(M[k] * q[0] + M[3 + k] * q[1] + M[6 + k] * q[2] for k in range(3))


def placed(M, q):
    return tuple(M[3 * k] * q[0] + M[3 * k + 1] * q[1] + M[3 * k + 2] * q[2] + M[9 + k] for k in range(3))


def expand(R, d, check_keys):
    """every solid into its pieces, every other point into [r, s, phi]. Nothing is done to a file without \"space\""""
    P = [p for p in d.get("parts") or [] if isinstance(p, dict) and isinstance(p.get("shapes"), list)]
    cut = d.get("cut") if isinstance(d.get("cut"), dict) else {}
    if "space" not in d:
        for i, p in enumerate(d.get("parts") or []):
            for j, sh in enumerate(p.get("shapes") or [] if isinstance(p, dict) and isinstance(p.get("shapes"), list) else []):
                if isinstance(sh, dict) and sh.get("type") == "solid":
                    R.err("parts/%d/shapes/%d/type" % (i, j), "a solid is placed by x, y and z", "Write \"space\": \"xyz\" in the file; every place in it is then [x, y, z].")
        if "boxes" in cut:
            R.err("cut/boxes", "a box is cut away in a file whose places are x, y and z", "Write \"space\": \"xyz\", or cut by `layers`.")
        if isinstance(d.get("motion"), dict) and "play" in d["motion"] or any(isinstance(s, dict) and "play" in s for s in (d.get("steps") if isinstance(d.get("steps"), list) else [])):
            R.err("motion/play", "play belongs to a file whose places are x, y and z", "Write a quantity of type \"clock\", and let a step `sweep` it.")
        return not R.errors
    if d["space"] != "xyz":
        R.err("space", "space is \"xyz\"", "x to the right, y up, z toward the reader. Leave it out for a machine described round its axis.")
        return False
    solids, called, n0 = [], {}, len(R.errors)
    for i, p in enumerate(d["parts"]):
        for j, sh in enumerate(p.get("shapes") or [] if isinstance(p, dict) and isinstance(p.get("shapes"), list) else []):
            path = "parts/%d/shapes/%d" % (i, j)
            if not isinstance(sh, dict) or sh.get("type") != "solid":
                continue
            if isinstance(sh.get("name"), str):
                if sh["name"] in called:
                    R.err(path + "/name", "two solids are called '%s' (the other: %s)" % (sh["name"], called[sh["name"]]), "Give each its own name: labels and close-ups find a piece by it. Many like pieces are one solid with `repeat`.")
                called.setdefault(sh["name"], path)
            if sh.get("form") not in FORMS:
                R.err(path + "/form", "unknown form %r" % (sh.get("form"),), "Use one of: %s." % ", ".join(FORMS))
                continue
            may, must = FORMS[sh["form"]]
            if not check_keys(R, path, sh, may | SHARED, must | {"type", "form", "material"}):
                continue
            got = pieces(R, path, sh)
            if not got:
                continue
            all_ = copies(R, path + "/repeat", sh["repeat"], got[1], got[2]) if "repeat" in sh else [got[1:]]
            m = sh.get("mirror")
            if m is not None and m not in ("x", "y", "z"):
                R.err(path + "/mirror", "mirror is \"x\", \"y\" or \"z\": the same again on the other side of 0", "\"mirror\": \"z\" makes the far wall of a pair.")
            if all_:
                solids.append((p, sh, got[0], all_, m))
    if len(R.errors) > n0:
        return False
    if not solids and not any(sh for p in P for sh in p["shapes"]):
        return True
    # where the thing lies, so that the main axis can run through its middle
    round_ = any(isinstance(sh, dict) and sh.get("type") != "solid" for p in P for sh in p["shapes"])        # (a shape described round the axis is there: then the axis is where x, y and z are 0)
    lo, hi = [1e9] * 3, [-1e9] * 3
    for p, sh, got, all_, m in solids:
        q = [c for g in got for c in corners(g)]
        for at, B in all_:
            for c in q:
                for k in range(3):
                    v = at[k] + B[0][k] * c[0] + B[1][k] * c[1] + B[2][k] * c[2]
                    for x in (v, -v) if m and "xyz".index(m) == k else (v,):
                        lo[k], hi[k] = min(lo[k], x), max(hi[k], x)
    if "orientation" not in d and solids:
        d["orientation"] = "upright" if hi[1] - lo[1] > 0.95 * (hi[0] - lo[0]) else "horizontal"
    up = d.get("orientation") == "upright"
    mid = [round((a + b) / 2, 3) for a, b in zip(lo, hi)]
    S = Space(up, (0.0, 0.0, 0.0) if round_ or not solids else (mid[0], 0.0, mid[2]) if up else (0.0, mid[1], mid[2]))
    for p, sh, got, all_, m in solids:
        twin = [tuple(tuple(-v[k] if k == "xyz".index(m) else v[k] for k in range(3)) for v in (at, *B)) for at, B in all_] if m else []
        keep = {k: sh[k] for k in ("name", "material", "with", "loose") if k in sh}
        if "_voids" in sh:
            if len(all_) > 1 or m or sh.get("spin"):
                R.err("parts", "the box '%s' has holes in sides that do not face each other, and is repeated, mirrored or turned" % sh.get("name", ""), "Write such a box out by itself, without `repeat`, `mirror` and `spin`.")
            keep["voids"] = voids(R, sh, S)
        if "cut" in sh:
            keep["clip"] = sh["cut"]
        made = []
        for places in ([(at, *B) for at, B in all_], twin):
            if places:
                own, M = got, []
                turned = dot(cross(places[0][1], places[0][2]), places[0][3]) < 0
                if turned:
                    own = [flipped(g) for g in got]
                for at, U, V, W in places:
                    U, V, W, o = S.dir(tuple(-x for x in U) if turned else U), S.dir(V), S.dir(W), S.pt(at)
                    M.append([round(v, 6) for k in range(3) for v in (U[k], V[k], W[k])] + [round(v, 5) for v in o])
                made.append(dict(keep, type="solid", form=sh["form"], pieces=[tidy(g) for g in own], places=M))
        sh.clear()
        sh.update(made[0])
        for k, q in enumerate(made[1:]):
            if q.get("name"):
                q["name"] += "-far"
            p["shapes"].append(q)
    points(R, d, S, check_keys)
    boxes(R, d, S, check_keys)
    return len(R.errors) == n0


def tidy(g):
    r = lambda v: [r(x) for x in v] if isinstance(v, (list, tuple)) else {k: r(x) for k, x in v.items()} if isinstance(v, dict) else round(v, 5) if isinstance(v, float) else v
    return {k: r(v) for k, v in g.items()}


def corners(g):
    """the corners of the room a piece takes, in its own measures"""
    if g["k"] == "box":
        b = [(-v, v) for v in g["h"]]
    elif g["k"] == "ball":
        b = [(-v, v) for v in g["r"]]
    elif g["k"] in ("plan", "shell"):
        b = [(min(q[k] for q in g["outline"]), max(q[k] for q in g["outline"])) for k in (0, 1)] + [g["w"]]
    elif g["k"] == "tube":
        b = [(min(q[k] for q in g["path"]) - g["r"], max(q[k] for q in g["path"]) + g["r"]) for k in range(3)]
    else:
        r, w = (max(q[0] for q in g["loop"]), [q[1] for q in g["loop"]]) if g["k"] == "turned" else (g["r"] + g["wire"], g["w"])
        b = [(-r, r), (-r, r), (min(w), max(w))]
    return [(x, y, z) for x in b[0] for y in b[1] for z in b[2]]


def points(R, d, S, check_keys):
    """labels, flows, marks, moves: all their places into [r, s, phi]"""
    def one(path, v):
        if not triple(v):
            R.err(path, "a place is [x, y, z]: right, up, toward the reader", "Three numbers.")
            return [0, 0, 0]
        return S.polar(v)

    def run(path, L):
        """a line through points, with places between them: straight in space, and so in steps when it is written round an axis"""
        if not isinstance(L, list) or len(L) < 2 or not all(triple(q) for q in L):
            R.err(path, "a path is two or more points [x, y, z]", "Right, up, toward the reader.")
            return L if isinstance(L, list) else []
        out = [S.polar(L[0])]
        for a, b in zip(L, L[1:]):
            n = 6 if len(L) < 12 else 2
            out += [S.polar(tuple(a[k] + (b[k] - a[k]) * i / n for k in range(3))) for i in range(1, n + 1)]
        return out
    lists = lambda k: [(i, v) for i, v in enumerate(d.get(k) or []) if isinstance(v, dict)] if isinstance(d.get(k), list) else []
    for key in ("labels", "names", "boxes"):
        for i, v in lists(key):
            if isinstance(v.get("anchors"), list):
                v["anchors"] = [one("%s/%d/anchors/%d" % (key, i, j), a) for j, a in enumerate(v["anchors"])]
    for i, f in lists("flows"):
        if "path" in f:
            f["path"] = run("flows/%d/path" % i, f["path"])
            if f.get("kind") == "light":
                f["sharp"] = True
    mo = d.get("motion")
    play = mo.pop("play", None) if isinstance(mo, dict) else None
    if play is not None:
        sec = play.get("seconds") if isinstance(play, dict) and set(play) <= {"seconds"} else None
        if not (is_num(sec) and 1 <= sec <= 30):
            R.err("motion/play", "play is {\"seconds\": 6}: how long the whole round takes, 1 to 30", "It makes a clock that goes from 0 to 1 again and again; `when` of a move reads it.")
            play = None
        else:
            mo["quantities"] = dict({"play": {"type": "clock", "seconds": sec}}, **(mo.get("quantities") or {}))
    for i, s in lists("steps"):
        if "play" in s:
            v = s.pop("play")
            if play is None:
                R.err("steps/%d/play" % i, "there is no clock to follow", "Write \"motion\": {\"play\": {\"seconds\": 6}}.")
            elif is_num(v) and 0 <= v <= 1:
                s.setdefault("hold", {})["play"] = v
            elif isinstance(v, list) and len(v) == 2 and all(is_num(x) and 0 <= x <= 1 for x in v) and v[0] < v[1] and "sweep" not in s:
                s["sweep"] = {"of": "play", "from": v[0], "to": v[1]}
            else:
                R.err("steps/%d/play" % i, "play is the stretch of the clock this step shows, [from, to] between 0 and 1, or the moment it rests at", "For example \"play\": [0.25, 0.45].")
        for j, m in enumerate(s.get("marks") or [] if isinstance(s.get("marks"), list) else []):
            if isinstance(m, dict) and m.get("type") == "push":
                m["from"], m["to"] = [one("steps/%d/marks/%d/%s" % (i, j, k), m.get(k)) for k in ("from", "to")]
            elif isinstance(m, dict):
                R.err("steps/%d/marks/%d" % (i, j), "in a file placed by x, y and z a mark is a push", "{\"type\": \"push\", \"from\": [x, y, z], \"to\": [x, y, z]}. A part that swings shows its way in the close-up by itself.")
    for i, p in enumerate(d.get("parts") or []):
        mv = p.get("move") if isinstance(p, dict) else None
        if not isinstance(mv, dict):
            continue
        path, h = "parts/%d/move" % i, mv.get("hinge", {})
        if not check_keys(R, path, mv, {"by", "when", "swing", "hinge", "slide"}, set()):
            continue
        if not ("swing" in mv or "slide" in mv) or "swing" in mv and not is_num(mv["swing"]) or "slide" in mv and not triple(mv["slide"]):
            R.err(path, "a part swings (degrees) about a hinge, or slides [x, y, z], or both", "{\"by\": \"open\", \"swing\": 45, \"hinge\": {\"at\": [x, y, z], \"toward\": \"front\"}} or {\"by\": \"open\", \"slide\": [0, 3, 0]}; `by` names a quantity, or `when` lists its moments.")
            continue
        w = way(h.get("toward", "front")) if isinstance(h, dict) and not set(h) - {"at", "toward"} else None
        if "swing" in mv and (w is None or not triple(h.get("at"))):
            R.err(path + "/hinge", "a hinge is {\"at\": [x, y, z], \"toward\": a direction}", "The line it turns about: \"front\" for a lever that tips to the right and the left as the reader sees it.")
            continue
        if "when" in mv:
            t = mv["when"]
            if not (isinstance(t, list) and len(t) >= 2 and all(isinstance(q, list) and len(q) == 2 and all(is_num(x) and 0 <= x <= 1 for x in q) for q in t) and all(a[0] < b[0] for a, b in zip(t, t[1:]))):
                R.err(path + "/when", "when lists [moment, place]: moments rising from 0 to 1, place 0 at rest and 1 moved", "For example [[0.3, 0], [0.4, 1], [0.7, 1], [0.8, 0]].")
                continue
            of = mv.get("by", "play" if play is not None else "drive")
            if of == "play" and play is None:
                R.err(path + "/when", "there is no clock to follow", "Write \"motion\": {\"play\": {\"seconds\": 6}}, or name a quantity in `by`.")
                continue
            d.setdefault("motion", {}).setdefault("quantities", {})["%s-moves" % p.get("id")] = {"type": "table", "of": of, "points": [list(q) for q in t]}
            by = "%s-moves" % p.get("id")
        else:
            by = mv.get("by")
        new = {"by": by}
        if mv.get("swing"):
            new.update(turn=mv["swing"], line=[[round(v, 5) for v in S.pt(h["at"])], [round(v, 6) for v in S.dir(w)]])
        if mv.get("slide"):
            new["way"] = [round(v, 5) for v in S.dir(mv["slide"])]
        p["move"] = new


def boxes(R, d, S, check_keys):
    """what `cut.boxes` takes away: boxes of space, in the machine's own frame (a side that is not given is open)"""
    c = d.get("cut")
    if c is None:
        return
    b = c.get("boxes") if isinstance(c, dict) else None
    if b is None:
        return
    if not isinstance(b, dict):
        R.err("cut/boxes", "should be an object of named boxes", "{\"case\": {\"front\": 0}} takes away everything before z = 0 from what names it as its `cut`.")
        return
    for k, v in list(b.items()):
        path = "cut/boxes/" + k
        if k in (c.get("layers") or {}):
            R.err(path, "there is a cut layer of this name too", "Give each its own name.")
        if not check_keys(R, path, v, {"front", "from", "to"}, set()):
            continue
        if "front" in v and is_num(v["front"]) and not ("from" in v or "to" in v):
            lo, hi = [None, None, v["front"]], [None] * 3
        elif triple(v.get("from")) and triple(v.get("to")) and all(x < y for x, y in zip(v["from"], v["to"])) and "front" not in v:
            lo, hi = v["from"], v["to"]
        else:
            R.err(path, "a box is {\"front\": z}, all that lies before that z, or {\"from\": [x, y, z], \"to\": [x, y, z]} with the smaller numbers first", "Begin with {\"front\": 0}: the thing is cut flat through its middle.")
            continue
        ends = [[None] * 3, [None] * 3]
        for a in range(3):
            for e, x in enumerate((lo[a], hi[a])):
                if x is not None:
                    q = x - S.o[a]
                    m, sg = (a, 1) if S.up else ((1, 1) if a == 0 else (0, -1) if a == 1 else (2, 1))
                    ends[e if sg > 0 else 1 - e][m] = round(sg * q, 5)
        b[k] = {"lo": ends[0], "hi": ends[1]}


# ---------------- what the build measures ----------------
def ring(r, n):
    return [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def surface(g, step, faces=1):
    """points on a piece's surface in its own measures, about a step apart along its edges and `faces` steps apart on its faces"""
    many = lambda L, least=1, most=40, by=1: max(least, min(most, int(math.ceil(L / step / by))))
    out = []
    if g["k"] == "shell":
        return [q for x in slabs(g) for q in surface(x, step, faces)]
    if g["k"] == "box":
        h = g["h"]
        for a in range(3):
            b, c = (a + 1) % 3, (a + 2) % 3
            nb, nc = many(2 * h[b]), many(2 * h[c])
            for s in (-1, 1):
                for i in range(nb + 1):
                    for j in range(nc + 1):
                        if i % faces == 0 and j % faces == 0 or i in (0, nb) or j in (0, nc):
                            q = [0.0] * 3
                            q[a], q[b], q[c] = s * h[a], h[b] * (2 * i / nb - 1), h[c] * (2 * j / nc - 1)
                            out.append(tuple(q))
    elif g["k"] == "plan":
        O, H, (w0, w1) = [tuple(q) for q in g["outline"]], [[tuple(q) for q in h] for h in g["holes"]], g["w"]
        nw = many(w1 - w0)
        for L in [O] + H:
            for q in SO.line_pts(L + L[:1], step):
                out += [(q[0], q[1], w0 + (w1 - w0) * k / nw) for k in range(nw + 1)]
        u0, u1, v0, v1 = min(q[0] for q in O), max(q[0] for q in O), min(q[1] for q in O), max(q[1] for q in O)
        nu, nv = many(u1 - u0, 3, by=faces), many(v1 - v0, 3, by=faces)
        for i in range(nu):
            for j in range(nv):
                q = (u0 + (u1 - u0) * (i + 0.5) / nu, v0 + (v1 - v0) * (j + 0.5) / nv)
                if SO.poly_in(O, *q) and not any(SO.poly_in(h, *q) for h in H):
                    out += [(q[0], q[1], w0), (q[0], q[1], w1)]
    elif g["k"] == "turned":
        L = [tuple(q) for q in g["loop"]]
        for r, w in SO.line_pts(L + L[:1], step):
            out += [(x, y, w) for x, y in ring(r, many(2 * math.pi * r, 12, 72))] if r > 1e-6 else [(0.0, 0.0, w)]
    elif g["k"] == "coil":
        n = max(24, int(g["turns"] * 20))
        for i in range(n + 1):
            a, w = 2 * math.pi * g["turns"] * i / n, g["w"][0] + (g["w"][1] - g["w"][0]) * i / n
            out += [((g["r"] + k * g["wire"]) * math.cos(a), (g["r"] + k * g["wire"]) * math.sin(a), w + j * g["wire"]) for k, j in ((-1, 0), (1, 0), (0, -1), (0, 1))]
    elif g["k"] == "ball":
        a, b, c = g["r"]
        for i in range(9):
            t = math.pi * i / 8
            out += [(a * math.sin(t) * x, b * math.sin(t) * y, c * math.cos(t)) for x, y in ring(1.0, 16)]
    else:
        P = [tuple(q) for q in g["path"]]
        for a, b in zip(P, P[1:]):
            d = tuple(b[k] - a[k] for k in range(3))
            if dot(d, d) < 1e-12:
                continue
            w = unit(d)
            U, V = basis(w)
            for q in SO.line_pts([a, b], step):
                out += [tuple(q[k] + g["r"] * (x * U[k] + y * V[k]) for k in range(3)) for x, y in ring(1.0, 8)]
    return out


def distance(g):
    """how far a point lies outside a piece, in its own measures"""
    if g["k"] == "shell":
        far = [distance(x) for x in slabs(g)]
        return lambda p: min(f(p) for f in far)
    if g["k"] == "box":
        a, b, c = g["h"]
        return lambda p: math.sqrt(max(0.0, abs(p[0]) - a) ** 2 + max(0.0, abs(p[1]) - b) ** 2 + max(0.0, abs(p[2]) - c) ** 2)
    if g["k"] == "plan":
        O, H, (w0, w1) = g["outline"], g["holes"], g["w"]
        return lambda p: math.hypot(SO.poly_d(O, p[0], p[1], H), max(0.0, w0 - p[2], p[2] - w1))
    if g["k"] == "turned":
        L = g["loop"]
        return lambda p: SO.poly_d(L, math.hypot(p[0], p[1]), p[2])
    if g["k"] == "coil":
        r, w, (a, b) = g["r"], g["wire"], g["w"]
        return lambda p: math.hypot(max(0.0, abs(math.hypot(p[0], p[1]) - r) - w), max(0.0, a - w - p[2], p[2] - b - w))
    if g["k"] == "ball":
        r = g["r"]
        return lambda p: max(0.0, math.sqrt(sum((p[k] / r[k]) ** 2 for k in range(3))) - 1) * min(r)
    S = [tuple(q) for q in g["path"]]
    solid_ = lambda p: min(SO.rod(p, a, b, g["r"]) for a, b in zip(S, S[1:]))
    if not g.get("bore"):
        return solid_
    return lambda p: max(solid_(p), g["bore"] - min(SO.rod(p, a, b, 0.0) for a, b in zip(S, S[1:])))


def cloud(sh, step, faces=1):
    """points all over a solid and its copies, in the machine's own frame"""
    own = [q for g in sh["pieces"] for q in surface(g, step, faces)]
    out = [placed(M, q) for M in sh["places"] for q in own]
    return [q for q in out if not any(in_void(q, h) for h in sh["voids"])] if sh.get("voids") else out


def out_of(sh, w):
    """is a solid that is taken away whole reached by this box?"""
    return any(SO.taken(q, w) for q in cloud(sh, 1e9))


def nodes(Node, pid, sh, step):
    """a solid for the check that all is one body: one node for each copy"""
    own, far = [q for g in sh["pieces"] for q in surface(g, step)], [distance(g) for g in sh["pieces"]]
    for k, M in enumerate(sh["places"]):
        n = Node(pid, sh, k if len(sh["places"]) > 1 else None)
        n.pts = [placed(M, q) for q in own]
        n.dist = lambda p, M=M: (lambda q: min(f(q) for f in far))(local(M, p))
        if sh.get("voids"):
            n.pts = [q for q in n.pts if not any(in_void(q, h) for h in sh["voids"])]
            n.dist = lambda p, f=n.dist: next((0.5 * min(h.get("r") or 1e9, *(h.get("half") or [1e9])) for h in sh["voids"] if in_void(p, h)), 0.0) or f(p)
        n.box()
        yield n


def face(sh, w, step):
    """points of the faces that a box, cut away, leaves on a solid"""
    out = []
    for M in sh["places"]:
        c = [placed(M, q) for g in sh["pieces"] for q in corners(g)]
        lo, hi = [min(q[k] for q in c) for k in range(3)], [max(q[k] for q in c) for k in range(3)]
        far = [distance(g) for g in sh["pieces"]]
        for a in range(3):
            b, c_ = (a + 1) % 3, (a + 2) % 3
            for v in (w["lo"][a], w["hi"][a]):
                if v is None or not lo[a] < v < hi[a]:
                    continue
                side = [(max(lo[k], w["lo"][k] if w["lo"][k] is not None else -1e9), min(hi[k], w["hi"][k] if w["hi"][k] is not None else 1e9)) for k in (b, c_)]
                n = [max(1, min(60, int((e - s) / step))) for s, e in side]
                for i in range(n[0]):
                    for j in range(n[1]):
                        q = [0.0] * 3
                        q[a], q[b], q[c_] = v, side[0][0] + (side[0][1] - side[0][0]) * (i + 0.5) / n[0], side[1][0] + (side[1][1] - side[1][0]) * (j + 0.5) / n[1]
                        if min(f(local(M, q)) for f in far) <= 1e-9 and not any(in_void(q, h) for h in sh.get("voids") or ()):
                            out.append(tuple(q))
    return out
