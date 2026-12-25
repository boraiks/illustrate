"""Parts that take their motion from another part, in a file placed by x, y and z: wheels whose teeth mesh or that a belt joins, a
wheel or a slide that follows another at a ratio, a wheel let on tooth by tooth, a part that rests on the outline of a moving
one, a slider or a rocker pinned to a crank's rod, and a swing to and fro. The author says what drives what; the angles, the
directions and the lifts over time are worked out here, and the page plays them like any other motion (free.ways). Python
standard library only."""
import math
import re

import moves as MV

LINKS = ("meshes", "belt", "follows", "steps", "rests", "pinned", "sways")
KEYS = {"meshes": {"meshes"}, "belt": {"belt"}, "follows": {"follows", "ratio", "radius", "hinge", "slide", "source", "_axis"}, "steps": {"steps", "teeth", "stroke", "hinge"},
        "rests": {"rests", "slide", "swing", "hinge"}, "pinned": {"pinned", "slide", "hinge"}, "sways": {"sways", "swing", "slide", "hinge"}}
GRID = 160


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) < 1e5


def triple(v):
    return isinstance(v, list) and len(v) == 3 and all(num(x) for x in v)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def size(v):
    return math.sqrt(dot(v, v))


def less(a, b):
    return tuple(a[k] - b[k] for k in range(3))


def moves_of(p):
    mv = p.get("move")
    return [m for m in (mv if isinstance(mv, list) else [mv]) if isinstance(m, dict)]


def solids_of(p):
    return [sh for sh in p.get("shapes") or [] if isinstance(sh, dict) and sh.get("type") == "solid"] if isinstance(p.get("shapes"), list) else []


def parts_of(d):
    return {p["id"]: (i, p) for i, p in enumerate(d.get("parts") or []) if isinstance(p, dict) and isinstance(p.get("id"), str)}


# ---------------- before the solids are worked out ----------------
def shift(R, d):
    """a part written elsewhere: `shift` is added to every place in it, its hinges and its labels' points too"""
    for pid, (i, p) in parts_of(d).items():
        if "shift" not in p:
            continue
        by = p.pop("shift")
        if not triple(by):
            R.err("parts/%d/shift" % i, "shift is [x, y, z]: how far the whole part is moved from where it is written", "\"shift\": [2, 0, 0] moves it 2 to the right, with its hinge.")
            continue
        go = lambda v: [round(a + b, 6) for a, b in zip(v, by)] if triple(v) else v
        for sh in solids_of(p):
            for k in ("at", "from", "to"):
                if k in sh:
                    sh[k] = go(sh[k])
            if isinstance(sh.get("path"), list):
                sh["path"] = [dict(q, at=go(q.get("at"))) if isinstance(q, dict) else go(q) for q in sh["path"]]
            if isinstance(sh.get("around"), list):
                sh["around"] = [dict(q, at=go(q.get("at"))) if isinstance(q, dict) else q for q in sh["around"]]
            rep = sh.get("repeat")
            for q in rep if isinstance(rep, list) else [rep]:
                if isinstance(q, dict) and "round" in q:
                    q["about"] = go(q.get("about", [0, 0, 0]))
            for h in sh.get("holes") or [] if isinstance(sh.get("holes"), list) else []:
                if isinstance(h, dict):
                    for k in ("at", "from", "to"):
                        if k in h:
                            h[k] = go(h[k])
        for m in moves_of(p):
            if isinstance(m.get("hinge"), dict) and "at" in m["hinge"]:
                m["hinge"] = dict(m["hinge"], at=go(m["hinge"]["at"]))
        for key in ("labels", "names"):
            for v in d.get(key) or [] if isinstance(d.get(key), list) else []:
                if isinstance(v, dict) and v.get("part") == pid and isinstance(v.get("anchors"), list):
                    v["anchors"] = [go(a) for a in v["anchors"]]


def mesh(R, d, FR):
    """every {"meshes": part} and {"belt": solid} as a `follows` with its ratio and its hinge; a wheel driven by teeth is turned
    a little so that its teeth stand in the gaps of the other"""
    P, done = parts_of(d), set()

    def gears(p):
        return [sh for sh in solids_of(p) if sh.get("form") == "gear" and triple(sh.get("at")) and num(sh.get("radius")) and sh["radius"] > 0 and isinstance(sh.get("teeth"), int)
                and sh["teeth"] > 0 and num(sh.get("depth")) and "repeat" not in sh and FR.way(sh.get("toward", "front")) and num(sh.get("spin", 0))]

    def others(p, form):
        ok = lambda sh: num(sh.get("radius")) and sh["radius"] > 0 and num(sh.get("spin", 0)) and "repeat" not in sh and "mirror" not in sh and (
            triple(sh.get("from")) and triple(sh.get("to")) and sh["from"] != sh["to"] and num(sh.get("turns")) and sh["turns"] > 0 if form == "worm" else
            triple(sh.get("at")) and isinstance(sh.get("teeth"), int) and sh["teeth"] > 0 and num(sh.get("depth")) and FR.way(sh.get("toward", "front")))
        return [sh for sh in solids_of(p) if sh.get("form") == form and ok(sh)]

    def one(pid):
        if pid in done:
            return
        done.add(pid)
        i, p = P[pid]
        for k, m in enumerate(moves_of(p)):
            kind = "meshes" if "meshes" in m else "belt" if "belt" in m else None
            if not kind:
                continue
            path, on = "parts/%d/move%s/%s" % (i, "/%d" % k if isinstance(p["move"], list) else "", kind), m[kind]
            if set(m) != {kind}:
                R.err(path, "a wheel that %s takes its speed, its direction and its hinge from there" % ("meshes" if kind == "meshes" else "a belt turns"), "Write \"move\": {\"%s\": \"%s\"} and nothing else in it." % (kind, on))
                m.pop(kind)
            elif kind == "belt":
                belt(R, P, FR, path, pid, m, one)
            else:
                teeth(path, pid, p, m, on)

    def teeth(path, pid, p, m, on):
        if not isinstance(on, str) or on not in P or on == pid:
            R.err(path, "meshes names the part whose wheel drives this one", "One of: %s." % ", ".join(q for q in P if q != pid and gears(P[q][1])))
            m.pop("meshes")
            return
        one(on)
        pairs = []
        for a in gears(P[on][1]):
            for b in gears(p):
                w, v = FR.way(a.get("toward", "front")), FR.way(b.get("toward", "front"))
                if abs(dot(w, v)) < 0.999:
                    continue
                q = less(b["at"], a["at"])
                h = dot(q, w)
                flat = tuple(q[j] - h * w[j] for j in range(3))
                c, r = size(flat), a["radius"] + b["radius"]
                pairs.append(((abs(c - r) + max(0.0, abs(h) - (a["depth"] + b["depth"]) / 2)) / r, a, b, w, v, flat, c, h))
        for form, meet in (("crown", crowned), ("worm", wormed)):
            for swap, X, Y in ((False, others(P[on][1], form), gears(p)), (True, others(p, form), gears(P[on][1]))):
                for x in X:
                    for y in Y:
                        got = meet(FR, x, y)
                        if got:
                            pairs.append((got["off"], x, y, got, swap))
        got = min(pairs, key=lambda q: q[0]) if pairs else None
        if got and isinstance(got[3], dict):
            crossed(R, path, pid, on, m, got)
            return
        if not pairs:
            slant = bool(gears(P[on][1])) and bool(gears(p))
            R.err(path, "'%s' and '%s' have no two wheels whose teeth can meet%s" % (pid, on, ": their shafts do not run the same way" if slant else ""), "Shafts that run the same way: two solids of the form `gear` with the same `toward`. Shafts that cross: a `crown` (teeth on its face) with a `gear`, or a `worm` with a `gear`. For wheels without teeth: {\"follows\": \"%s\", \"ratio\": -first radius / second radius, \"hinge\": {...}}." % on)
            m.pop("meshes")
            return
        _, a, b, w, v, flat, c, h = min(pairs, key=lambda q: q[0])
        na, nb, r = a.get("name", on), b.get("name", pid), a["radius"] + b["radius"]
        tooth = min(g["tooth"] if num(g.get("tooth")) and g["tooth"] > 0 else 2.1 * g["radius"] / g["teeth"] for g in (a, b))
        if abs(h) >= (a["depth"] + b["depth"]) / 2:
            R.err(path, "'%s' and '%s' lie beside each other, not in one plane: %.2f apart along their shafts" % (nb, na, abs(h)), "Move '%s' by %s, or the other one towards it." % (nb, [round(-h * x, 3) + 0.0 for x in w]))
        elif abs(c - r) > 0.4 * tooth:
            to = [round(a["at"][j] + (flat[j] / c if c > 1e-6 else 0) * r + h * w[j], 3) + 0.0 for j in range(3)]
            R.err(path, "the teeth of '%s' and '%s' do not meet: their middles are %.2f apart, and their radii add up to %.2f" % (nb, na, c, r),
                  "Put '%s', with everything on its shaft, at %s (a part's \"shift\" moves all of it); or change a radius: radii go as the numbers of teeth." % (nb, to))
        pa, pb = a["radius"] / a["teeth"], b["radius"] / b["teeth"]
        if not 1 / 1.12 < pa / pb < 1.12:
            R.warn(path, "the teeth of '%s' and '%s' are not the same size: %d teeth on a radius of %g, %d on %g" % (nb, na, b["teeth"], b["radius"], a["teeth"], a["radius"]),
                   "Teeth that mesh are alike: give '%s' %d teeth." % (nb, max(6, round(b["radius"] / pa))))
        if c > 1e-6 and "mirror" not in b:      # stand its teeth in the gaps
            e1 = tuple(x / c for x in flat)
            top = lambda g, toward: FR.about(FR.basis(toward)[1], toward, g.get("spin", 0))
            angle = lambda x, y: math.atan2(dot(cross(x, y), w), dot(x, y))        # from x to y, about w
            x1 = angle(top(a, w), e1) * a["teeth"] / (2 * math.pi)
            x2 = angle(top(b, v), tuple(-x for x in e1)) * b["teeth"] / (2 * math.pi)
            off = (x2 - (0.5 - x1)) % 1.0
            off -= off > 0.5
            b["spin"] = round(b.get("spin", 0) + off * 360 / b["teeth"] * (1 if dot(v, w) > 0 else -1), 4)
        m.clear()
        m.update(follows=on, ratio=-a["teeth"] / b["teeth"], hinge={"at": list(b["at"]), "toward": list(w)})
    for pid in P:
        one(pid)


# ---------------- teeth that meet round a corner: a crown wheel or a worm (x) with a plain wheel (y) ----------------
def tops(FR, sh, w):
    """the two ways across a wheel or a worm as it is drawn: right-handed with its own way w, turned by its spin"""
    U, V = FR.basis(w)
    U, V = [FR.about(q, w, sh.get("spin", 0)) for q in (U, V)]
    return (tuple(-q for q in U) if dot(cross(U, V), w) < 0 else U), V


def angle_to(FR, sh, w, d):
    """from the first tooth of a wheel to this direction, about the wheel's own way, in teeth"""
    top = FR.about(FR.basis(w)[1], w, sh.get("spin", 0))
    return math.atan2(dot(cross(top, d), w), dot(top, d)) * sh["teeth"] / (2 * math.pi)


def crowned(FR, x, y):
    """a crown wheel and the pinion that runs on its face, or None when their shafts do not cross at a right angle"""
    import forms as FM
    w, v = FR.way(x.get("toward", "front")), FR.way(y.get("toward", "front"))
    if abs(dot(w, v)) > 0.02:
        return None
    q = less(y["at"], x["at"])
    h = dot(q, w)
    s = (1 if h >= 0 else -1) if x.get("both") else 1
    flat = tuple(q[k] - h * w[k] for k in range(3))
    e = tuple(k * (1 if dot(flat, v) >= 0 else -1) for k in v)           # its shaft points at the crown's middle
    t = FM.tooth_of(x)
    want = tuple(x["at"][k] + e[k] * x["radius"] + s * w[k] * (x["depth"] / 2 + 0.55 * t + y["radius"]) for k in range(3))
    miss = less(y["at"], want)
    k = 1 if dot(e, v) > 0 else -1
    off = math.sqrt((dot(miss, w) / (0.45 * t)) ** 2 + (dot(miss, e) / (0.3 * (x.get("width", 2.4 * t) + y["depth"]))) ** 2 + (dot(miss, cross(w, e)) / (0.5 * t)) ** 2)
    # a tooth further along the crown (about w) stands further along the pinion by s k
    return {"off": off, "want": want, "ratio": s * k * x["teeth"] / y["teeth"], "sx": 1, "sy": s * k, "px": angle_to(FR, x, w, e), "py": angle_to(FR, y, v, tuple(-s * c for c in w)), "wx": w, "wy": v,
            "sizes": (2 * math.pi * x["radius"] / x["teeth"], 2 * math.pi * y["radius"] / y["teeth"]), "what": "crown"}


def wormed(FR, x, y):
    """a worm and the wheel it drives. Its thread is right-handed: turned about its own way it draws the wheel's teeth back along it"""
    import forms as FM
    d = less(x["to"], x["from"])
    L = size(d)
    w, v = tuple(k / L for k in d), FR.way(y.get("toward", "front"))
    if abs(dot(w, v)) > 0.02:
        return None
    t = FM.tooth_of(x)
    along = dot(less(y["at"], x["from"]), w)
    foot = tuple(x["from"][k] + w[k] * along for k in range(3))
    q = less(foot, y["at"])
    h = dot(q, v)
    flat = tuple(q[k] - h * v[k] for k in range(3))
    c = size(flat)
    e = tuple(k / c for k in flat) if c > 1e-6 else cross(w, v)
    want = tuple(foot[k] - e[k] * (x["radius"] + y["radius"]) - w[k] * (along - min(max(along, 0.15 * L), 0.85 * L)) for k in range(3))
    miss = less(y["at"], want)
    off = math.sqrt((dot(miss, e) / (0.45 * t)) ** 2 + (dot(miss, v) / (0.5 * y["depth"])) ** 2 + (dot(miss, w) / (0.3 * L)) ** 2)
    s = 1 if dot(cross(v, e), w) > 0 else -1
    P_ = (L - t) / x["turns"]          # (free: the thread begins and ends half its height inside)
    U, V = tops(FR, x, w)
    n = tuple(-k for k in e)
    return {"off": off, "want": want, "ratio": -s / y["teeth"], "sx": 1, "sy": s, "px": -((0.5 * t - along) / P_ + math.atan2(dot(n, V), dot(n, U)) / (2 * math.pi)), "py": angle_to(FR, y, v, e), "wx": w, "wy": v,
            "sizes": (P_, 2 * math.pi * y["radius"] / y["teeth"]), "what": "worm", "turns": (L - t) * y["teeth"] / (2 * math.pi * y["radius"])}


def crossed(R, path, pid, on, m, pair):
    """write out which way and how fast the second of the two turns, and stand its teeth in the gaps of the first"""
    _, x, y, g, swap = pair
    mine, other = (x, y) if swap else (y, x)
    na, nb = other.get("name", on), mine.get("name", pid)
    if g["off"] > 1:
        nx, ny = x.get("name", pid if swap else on), y.get("name", on if swap else pid)
        R.err(path, "the teeth of '%s' and '%s' do not meet" % (nb, na), "Put '%s', with everything on its shaft, at %s (a part's \"shift\" moves all of it). %s" % (ny, [round(k, 3) + 0.0 for k in g["want"]],
              "Its shaft points at the middle of '%s', and it rolls on the teeth of its face." % nx if g["what"] == "crown" else "It stands beside the thread, as far off as both radii together."))
    a, b = g["sizes"]
    if not 1 / 1.15 < a / b < 1.15:
        if g["what"] == "worm":
            R.warn(path, "one turn of the thread of '%s' is %.2f long, and a tooth of '%s' is %.2f wide" % (x.get("name", "it"), a, y.get("name", "it"), b), "Give the worm \"turns\": %.3g: each turn lets the wheel on by one tooth." % g["turns"])
        else:
            R.warn(path, "the teeth of '%s' and '%s' are not the same size: %d on a radius of %g, %d on %g" % (nb, na, mine["teeth"], mine["radius"], other["teeth"], other["radius"]), "Teeth that mesh are alike: give '%s' %d teeth." % (nb, max(6, round(2 * math.pi * mine["radius"] / (b if swap else a)))))
    if swap:            # the crown or the worm is driven
        k = g["px"] - (g["sx"] * (g["sy"] * g["py"] - 0.5))
    else:
        k = g["py"] - (g["sy"] * (g["sx"] * g["px"] - 0.5))
    k = k % 1.0
    k -= k > 0.5
    per = -360.0 if swap and g["what"] == "worm" else 360.0 / mine["teeth"]
    mine["spin"] = round(mine.get("spin", 0) + k * per, 4)
    at = list(mine["at"]) if "at" in mine else list(mine["from"])
    m.clear()
    m.update(follows=on, ratio=1 / g["ratio"] if swap else g["ratio"], hinge={"at": at, "toward": list(g["wx"] if swap else g["wy"])}, _axis=list(g["wy"] if swap else g["wx"]))


def belt(R, P, FR, path, pid, m, one):
    """a wheel that a belt turns: the first wheel of the belt drives, the others go the same way round"""
    name = m.pop("belt")
    sh = next((s for _, p in P.values() for s in solids_of(p) if s.get("form") == "belt" and s.get("name") == name), None)
    L = [q for q in sh.get("around") or [] if isinstance(q, dict) and triple(q.get("at")) and num(q.get("radius")) and q["radius"] > 0] if sh and isinstance(sh.get("around"), list) else []
    mine, w = next((q for q in L[1:] if q.get("on") == pid), None), FR.way(sh.get("toward", "front")) if sh else None
    if not mine or L[0].get("on") not in P or L[0]["on"] == pid or w is None:
        R.err(path, "no belt called '%s' runs from another part's wheel round one of '%s'" % (name, pid),
              "The belt is a solid that says whose wheels it goes round, the driving one first: {\"form\": \"belt\", \"name\": \"%s\", \"around\": [{\"at\": [0, 0, 0], \"radius\": 0.6, \"on\": \"motor-shaft\"}, {\"at\": [0, 9, 0], \"radius\": 1.7, \"on\": \"%s\"}], ...}." % (name, pid))
        return
    one(L[0]["on"])
    m.update(follows=L[0]["on"], ratio=L[0]["radius"] / mine["radius"], hinge={"at": list(mine["at"]), "toward": list(w)})


# ---------------- parts that turn on and on, tied to the clock when something depends on where they stand ----------------
def tie(R, d, P):
    """a part that turns on and on keeps no time with the clock. One that lifts, pushes or lets on another part has to: it is
    given whole turns in a round"""
    sec = (((d.get("motion") or {}).get("quantities") or {}).get("play") or {}).get("seconds")
    owner = {sh.get("name"): (pid, sh) for pid, (_, p) in P.items() for sh in p.get("shapes") or [] if isinstance(sh, dict) and sh.get("name")}
    todo, seen = [], set()
    for _, p in P.values():
        for m in moves_of(p):
            for k in ("rests", "steps"):
                todo += [x for x in (m.get(k) if isinstance(m.get(k), list) else [m.get(k)]) if isinstance(x, str)]
            e = owner.get(m["pinned"], (0, {}))[1].get("ends") if isinstance(m.get("pinned"), str) else None
            todo += [x for x in e.values() if isinstance(x, str)] if isinstance(e, dict) else []
        todo += [sh["pluck"]["by"] for sh in p.get("shapes") or [] if isinstance(sh, dict) and isinstance(sh.get("pluck"), dict)]
    while todo:
        k = todo.pop()
        k = k if k in P else owner.get(k, (None,))[0]
        if k is None or k in seen:
            continue
        seen.add(k)
        p = P[k][1]
        todo += [x for x in [p.get("rides")] + [m.get("follows") for m in moves_of(p)] if isinstance(x, str)]
        for m in moves_of(p):
            if num(m.get("turns")) and m["turns"] and "when" not in m and "by" not in m and sec:
                n = round(m["turns"] * sec) or (1 if m["turns"] > 0 else -1)
                if abs(n / sec - m["turns"]) > 0.02 * abs(m["turns"]):
                    R.notes.append("'%s' turns %d time%s in a round of %g seconds, not %.2f: what depends on it has to find it in the same place each time" % (k, abs(n), "" if abs(n) == 1 else "s", sec, abs(m["turns"] * sec)))
                m.pop("turns")
                m.update(swing=360 * n, when=[[0, 0], [1, 1]], on=True)


# ---------------- motions that come from another part ----------------
def true_pose(E, v):
    return MV.free_pose({"each": E}, v)


def slim(T, tol):
    """a table [moment, place] with the points left out that lie on the line between their neighbours"""
    keep, todo = {0, len(T) - 1}, [(0, len(T) - 1)]
    while todo:
        a, b = todo.pop()
        far, k = 0.0, None
        for i in range(a + 1, b):
            y = T[a][1] + (T[b][1] - T[a][1]) * (T[i][0] - T[a][0]) / ((T[b][0] - T[a][0]) or 1)
            if abs(T[i][1] - y) > far:
                far, k = abs(T[i][1] - y), i
        if far > tol:
            keep.add(k)
            todo += [(a, k), (k, b)]
    return [[round(T[i][0], 5), round(T[i][1], 5) + 0.0] for i in sorted(keep)]


def grid(rows, n=GRID):
    """the moments at which moving parts are looked at: all that their motions name, and even ones between"""
    return sorted(t for t in {round(i / n, 5) for i in range(n + 1)} | {round(q[0], 5) for E in rows for e in E for q in e.get("when") or []} if 0 <= t <= 1)


def hinge_line(R, path, m, S, FR, default=None):
    h = m.get("hinge")
    if h is None and default is not None:
        return default
    w = FR.way(h.get("toward", "front")) if isinstance(h, dict) and not set(h) - {"at", "toward"} else None
    if w is None or not triple(h.get("at")):
        R.err(path + "/hinge", "a hinge is {\"at\": [x, y, z], \"toward\": a direction}", "The middle of the wheel or the pin it turns on, and the way its shaft points.")
        return None
    return [[round(v, 5) for v in S.pt(h["at"])], [round(v, 6) for v in S.dir(w)]]


def compiled(R, path, m, S, FR, row, geo):
    """one motion that says where it comes from: (what it follows, its motions as the page plays them), or None. row(part):
    everything that moves that part; geo: {pid, P, clock}"""
    kind = next(k for k in LINKS if k in m)
    n0, P, pid = len(R.errors), geo["P"], geo["pid"]
    if set(m) - KEYS[kind]:
        R.err(path, "`%s` stands by itself: %s does not go with it" % (kind, ", ".join("`%s`" % k for k in sorted(set(m) - KEYS[kind]))), "With `%s` go: %s. A second motion of the part is a second member of the list `move`." % (kind, ", ".join(sorted(KEYS[kind] - {kind, "_axis"})) or "nothing else"))
        return None
    if kind in ("sways", "steps", "rests", "pinned") and not geo["clock"]:
        R.err(path + "/" + kind, "there is no clock to follow", "Write \"motion\": {\"play\": {\"seconds\": 6}}.")
        return None
    if "slide" in m and not (triple(m["slide"]) and any(m["slide"])) or any(k in m and not (num(m[k]) and m[k]) for k in ("swing", "ratio", "radius")):
        R.err(path, "swing, ratio and radius are numbers, slide is [x, y, z], and none is 0", "Leave out what the part does not do.")
        return None
    if kind == "sways":
        n = m["sways"]
        if not (isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= 12) or ("swing" in m) == ("slide" in m):
            R.err(path + "/sways", "sways says how many times it goes to and fro in one round, 1 to 12, with a `swing` or a `slide`: how far to each side", "A pendulum: {\"sways\": 1, \"swing\": 6, \"hinge\": {\"at\": [0, 9, 0], \"toward\": \"front\"}}.")
            return None
        e = {"when": [[round(k / (16 * n), 5), round(math.sin(2 * math.pi * k / 16), 5) + 0.0] for k in range(16 * n + 1)]}
        if "slide" in m:
            return "play", [dict({"way": [round(v, 5) for v in S.dir(m["slide"])]}, **e)]
        line = hinge_line(R, path, m, S, FR)
        return line and ("play", [dict({"turn": m["swing"], "line": line}, **e)])
    if kind == "rests":
        return rests(R, path, m, S, FR, row, geo)
    if kind == "pinned":
        return pinned(R, path, m, S, FR, row, geo)
    on = m[kind]
    if not isinstance(on, str) or on not in P or on == pid:
        R.err(path + "/" + kind, "%s names the part that drives this one" % kind, "One of: %s." % ", ".join(k for k in P if k != pid and (P[k][1].get("move") or P[k][1].get("rides"))))
        return None
    up = row(on)
    if not up or not up[1]:
        if len(R.errors) == n0:
            R.err(path + "/" + kind, "'%s' does not move, so nothing can follow it" % on, "Give '%s' its `move`, or let this part follow the one that begins the motion." % on)
        return None
    by, E = up
    T = [e for e in E if "turn" in e or "turns" in e]
    if kind == "steps":
        return steps(R, path, m, S, FR, by, E, T, geo)
    if "radius" in m:       # a wheel rolled round by a rack
        W, line = [e for e in E if "way" in e], hinge_line(R, path, m, S, FR)
        if not W or "ratio" in m or "slide" in m:
            R.err(path + "/radius", "radius is for a wheel turned by something that slides: '%s' %s" % (on, "does not slide" if not W else "slides, and ratio or slide do not go with it"), "Between two that turn write \"ratio\".")
            return None
        return line and (by, [dict({k: v for k, v in e.items() if k in ("when", "on")}, turn=round(math.degrees(size(e["way"]) / m["radius"]), 4), line=line) for e in W])
    if not T:
        R.err(path + "/follows", "'%s' slides and does not turn" % on, "A wheel turned by a rack: {\"follows\": \"%s\", \"radius\": 2, \"hinge\": {...}}. What only goes along with it says \"rides\": \"%s\"." % (on, on))
        return None
    if "slide" in m:        # let down or drawn along by something that turns: so far for each whole turn
        if "ratio" in m or "hinge" in m or any("turns" in e or e.get("on") for e in T):
            R.err(path + "/slide", "slide says how far it goes for each whole turn of '%s'%s" % (on, ", which turns on and on: nothing slides for ever" if any("turns" in e or e.get("on") for e in T) else ""), "Let '%s' `swing` so far in a round, with a `when`. No ratio and no hinge go with a slide." % on)
            return None
        return by, [dict({"when": e["when"]} if "when" in e else {}, way=[round(v * e["turn"] / 360, 5) for v in S.dir(m["slide"])]) for e in T]
    line = hinge_line(R, path, m, S, FR, T[0]["line"])
    if line is None:
        return None
    out = []
    for e in T:
        c = dot(e["line"][1], line[1]) if "_axis" not in m else dot(e["line"][1], S.dir(tuple(m["_axis"])))         # (teeth that meet round a corner: by the way the other wheel points)
        k, key = m.get("ratio", 1) * (1 if abs(c) < 0.999 or c > 0 else -1), "turn" if "turn" in e else "turns"
        out.append(dict({x: y for x, y in e.items() if x in ("when", "on")}, **{key: round(e[key] * k, 6), "line": line}))
    return by, out


def steps(R, path, m, S, FR, by, E, T, geo):
    """a wheel let on by a part that goes to and fro"""
    z = m.get("teeth") or next((len(sh["pieces"][0]["outline"]) // 6 for sh in geo["P"][geo["pid"]][1]["shapes"] if sh.get("form") == "gear" and sh.get("pieces")), None)
    if not (isinstance(z, int) and 3 <= z <= 200) or m.get("stroke", "both") not in ("both", "out", "back"):
        R.err(path + ("/stroke" if isinstance(z, int) and 3 <= z <= 200 else "/teeth"), "a wheel let on step by step has 3 to 200 teeth, and stroke is \"both\" (the usual), \"out\" or \"back\"",
              "An escape wheel: {\"steps\": \"anchor\", \"teeth\": 15, \"hinge\": {...}} goes on half a tooth each time the anchor passes its middle. A ratchet: \"stroke\": \"out\" goes on a tooth while the lever goes out, and rests while it comes back.")
        return None
    line = hinge_line(R, path, m, S, FR)
    if line is None:
        return None
    if by != "play" or any("turns" in e or e.get("on") for e in E):
        R.err(path + "/steps", "'%s' does not go to and fro with the clock" % m["steps"], "Give it a `sways`, or a `when` that comes back to where it began.")
        return None
    M = grid([E])
    X = [sum(MV.place_of(e, t) * (e["turn"] if "turn" in e else size(e["way"])) for e in (T or E)) for t in M]
    lo, hi = min(X), max(X)
    if hi - lo < 1e-6 or abs(X[0] - X[-1]) > 0.02 * (hi - lo):
        R.err(path + "/steps", "'%s' does not come back to where it began, so the wheel would not go on evenly" % m["steps"], "Let it swing out and back within the round.")
        return None
    mid, tooth = (lo + hi) / 2, 360.0 / z
    if m.get("stroke", "both") != "both":
        sg, gone, W = 1 if m["stroke"] == "out" else -1, 0.0, [[M[0], 0.0]]
        for a, b, t in zip(X, X[1:], M[1:]):
            gone += max(0.0, sg * (b - a)) / (hi - lo)
            W.append([t, gone])
        return "play", [{"turn": round(tooth * gone, 5), "line": line, "when": slim([[t, g / gone] for t, g in W], 0.004), "on": True}]
    signs = [0 if abs(x - mid) < 1e-4 * (hi - lo) else 1 if x > mid else -1 for x in X]
    last, zero, at = next(s for s in reversed(signs) if s), None, []
    for t, s in zip(M, signs):
        if s == 0:
            zero = t if zero is None else zero
            continue
        if s != last:
            at.append(zero if zero is not None else t)
        last, zero = s, None
    at = sorted(at)
    n, gap = len(at), min([(b - a) % 1.0 or 1.0 for a, b in zip(at, at[1:] + at[:1])])
    long_, W = min(0.08, 0.4 * gap), [[0.0, 0.0]]
    for j, t in enumerate(at):
        t = min(t, 1 - long_)
        W += [[t, j / n], [t + 0.5 * long_, (j + 0.3) / n], [t + long_, (j + 1) / n]]
    W = [q for i, q in enumerate(W + [[1.0, 1.0]]) if not i or q[0] > (W + [[1.0, 1.0]])[i - 1][0] + 1e-6]
    return "play", [{"turn": round(tooth * n / 2, 5), "line": line, "when": [[round(a, 5), round(b, 5)] for a, b in W], "on": True}]


# ---------------- a slider or a rocker pinned to a rod whose other end is driven ----------------
def pinned(R, path, m, S, FR, row, geo):
    """the crank and its rod: the rod keeps its length, so its far end can only be in one place on the slider's or the rocker's way"""
    P, pid, name = geo["P"], geo["pid"], m["pinned"]
    rod = next((sh for _, p in P.values() for sh in solids_of(p) if sh.get("name") == name and sh.get("form") == "rod" and isinstance(sh.get("ends"), dict)), None)
    e = rod["ends"] if rod else {}
    mine = next((k for k in ("from", "to") if e.get(k) == pid), None)
    other = {"from": "to", "to": "from"}.get(mine)
    if not mine or e.get(other) == pid or e.get(other) not in P:
        R.err(path + "/pinned", "pinned names a rod with one end on '%s' and the other on the part that drives it" % pid,
              "In a part that stands still: {\"type\": \"solid\", \"form\": \"rod\", \"name\": \"%s\", \"from\": [the crank's pin], \"to\": [the pin on '%s'], \"radius\": 0.2, \"ends\": {\"from\": \"crank\", \"to\": \"%s\"}, ...}." % (name if isinstance(name, str) else "con-rod", pid, pid))
        return None
    if ("slide" in m) == ("hinge" in m):
        R.err(path, "a part pinned to a rod goes one way: along a `slide` (only its direction counts) or about a `hinge`", "A piston: {\"pinned\": \"%s\", \"slide\": [0, 1, 0]}. A rocker: {\"pinned\": \"%s\", \"hinge\": {\"at\": [x, y, z], \"toward\": \"front\"}}." % (name, name))
        return None
    n0, up = len(R.errors), row(e[other])
    if not up or not up[1] or up[0] != "play" or any("turns" in q for q in up[1]):
        if len(R.errors) == n0:
            R.err(path + "/pinned", "'%s', at the other end of '%s', does not move with the clock `play`" % (e[other], name), "Give it \"turns\", or a `swing` with a `when`: the rod then drives '%s'." % pid)
        return None
    C = (row(P[pid][1]["rides"]) or (None, []))[1] if isinstance(P[pid][1].get("rides"), str) and P[pid][1]["rides"] in P else []
    M, L = rod["places"][0], FR.length_of(rod)
    ends = {"from": (M[9], M[10], M[11])}
    ends["to"] = tuple(ends["from"][k] + L * (M[2], M[5], M[8])[k] for k in range(3))
    a0, b0 = ends[other], ends[mine]
    line = hinge_line(R, path, m, S, FR) if "hinge" in m else None
    if "hinge" in m and line is None:
        return None
    if line:
        o, w = line
        q = less(b0, o)
        h = dot(q, w)
        u = tuple(q[k] - h * w[k] for k in range(3))
        r = size(u)
        if r < 1e-6:
            R.err(path + "/hinge", "the rod is pinned on the hinge itself, so it cannot turn '%s'" % pid, "Pin it some way off.")
            return None
        u = tuple(x / r for x in u)
        v, foot = cross(w, u), tuple(o[k] + h * w[k] for k in range(3))
    else:
        way = FR.unit(S.dir(m["slide"]))
    was, out, bad = 0.0, [], (0.0, 0.0)
    for t in grid([up[1], C]):
        a = MV.back(true_pose(C, t), MV.at(true_pose(up[1], t), a0))
        if line:        # b = foot + r (u cos + v sin), as far from a as the rod is long
            f = less(foot, a)
            A, B, K = 2 * r * dot(f, u), 2 * r * dot(f, v), L * L - dot(f, f) - r * r
            D = math.hypot(A, B)
            if D < 1e-9 or abs(K) > D:
                bad = max(bad, ((abs(K) - D) / (2 * L), t))
                K = max(-D, min(D, K))
            mid, half = math.atan2(B, A), math.acos(max(-1.0, min(1.0, K / D))) if D > 1e-9 else 0.0
            s = min((was + (mid + sg * half - was + math.pi) % (2 * math.pi) - math.pi for sg in (1, -1)), key=lambda x: abs(x - was))
        else:
            f = less(b0, a)
            g = dot(f, way)
            K = g * g - dot(f, f) + L * L
            if K < 0:
                bad = max(bad, (math.sqrt(dot(f, f) - g * g) - L, t))
                K = 0.0
            s = min((-g + math.sqrt(K), -g - math.sqrt(K)), key=lambda x: abs(x - was))
        was = s
        out.append([t, s])
    if bad[0] > 0.002 * L:
        R.err(path + "/pinned", "the rod '%s' is %.2f long and cannot reach '%s' at the moment %.2f: it is about %.2f too short or too long" % (name, L, pid, bad[1], bad[0]),
              "Make the rod longer than the crank's reach%s, or the crank smaller." % (", or pin it further from the hinge" if line else ""))
        return None
    most = max((s for _, s in out), key=abs)
    if abs(most) < 1e-6:
        return "play", []
    if abs(out[0][1] - out[-1][1]) > 0.03 * abs(most):
        R.warn(path + "/pinned", "'%s' stands elsewhere at the end of the round than at its beginning, and will jump" % pid, "Let '%s' make whole turns in a round." % e[other])
    W = slim([[t, s / most] for t, s in out], 0.002)
    lo, hi = min(s for _, s in out), max(s for _, s in out)
    R.notes.append("'%s' is driven by the rod '%s': it goes %s to and fro" % (pid, name, "%.0f degrees" % math.degrees(hi - lo) if line else "%.2f" % (hi - lo)))
    if line:
        return "play", [{"turn": round(math.degrees(most), 4), "line": line, "when": W}]
    return "play", [{"way": [round(x * most, 5) for x in way], "when": W}]


# ---------------- a part that rests on the outline of a moving one ----------------
def halves(L, q):
    """a turned shape cut by a plane that runs along its axis at the distance q: its two halves [across, along]"""
    P = [(math.sqrt(max(0.0, r * r - q * q)), w) for r, w in L]
    return [P, [(-x, w) for x, w in P]] if max(x for x, _ in P) > 1e-6 else []


def hull(P):
    P = sorted(set((round(x, 6), round(y, 6)) for x, y in P))
    if len(P) < 3:
        return P
    out = []
    for Q in (P, P[::-1]):
        h = []
        for p in Q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        out += h[:-1]
    return out


def sections(FR, sh, n, h):
    """the outlines, as points in space, that the plane across n at the height h cuts from a solid"""
    out = []
    for M in sh["places"]:
        U, V, W, o = (M[0], M[3], M[6]), (M[1], M[4], M[7]), (M[2], M[5], M[8]), (M[9], M[10], M[11])
        put = lambda L: out.append([tuple(o[k] + u * U[k] + v * V[k] + w * W[k] for k in range(3)) for u, v, w in L])
        c = dot(W, n)
        for g in sh["pieces"]:
            if g["k"] == "box":
                a, b, d = g["h"]
                g = {"k": "plan", "outline": [[-a, -b], [a, -b], [a, b], [-a, b]], "w": [-d, d]}
            if g["k"] == "shell":
                g = dict(g, k="plan")
            if abs(c) > 0.999 and g["k"] in ("plan", "turned", "ball"):
                at = (h - dot(o, n)) / c
                if g["k"] == "plan" and g["w"][0] - 1e-6 <= at <= g["w"][1] + 1e-6:
                    put([(q[0], q[1], at) for q in g["outline"]])
                elif g["k"] == "turned":
                    r = max([a[0] + (b[0] - a[0]) * (at - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > 1e-9 else max(a[0], b[0]) for a, b in zip(g["loop"], g["loop"][1:] + g["loop"][:1]) if min(a[1], b[1]) - 1e-6 <= at <= max(a[1], b[1]) + 1e-6] or [0])
                    if r > 1e-6:
                        put([(u, v, at) for u, v in FR.circle(0, 0, r)])
                elif g["k"] == "ball" and abs(at) < g["r"][2]:
                    f = math.sqrt(1 - (at / g["r"][2]) ** 2)
                    put([(g["r"][0] * f * x, g["r"][1] * f * y, at) for x, y in FR.circle(0, 0, 1)])
                continue
            q, nu, nv = h - dot(o, n), dot(U, n), dot(V, n)       # across the axis, along the plane: (nv, -nu)
            if abs(c) < 0.001 and g["k"] == "turned":
                for L in halves(g["loop"], abs(q)):
                    put([(q * nu + x * nv, q * nv - x * nu, w) for x, w in L])
                continue
            if abs(c) < 0.001 and g["k"] == "plan":
                X = []
                for a, b in zip(g["outline"], g["outline"][1:] + g["outline"][:1]):
                    da, db = a[0] * nu + a[1] * nv - q, b[0] * nu + b[1] * nv - q
                    if (da > 0) != (db > 0):
                        t = da / (da - db)
                        X.append((a[0] + (b[0] - a[0]) * t) * nv - (a[1] + (b[1] - a[1]) * t) * nu)
                X.sort()
                for x0, x1 in zip(X[::2], X[1::2]):
                    put([(q * nu + x * nv, q * nv - x * nu, w) for x, w in ((x0, g["w"][0]), (x1, g["w"][0]), (x1, g["w"][1]), (x0, g["w"][1]))])
                continue
            pts = FR.surface(g, 1e9 if g["k"] != "tube" else 0.5)      # any other way round: as wide as it is seen along n
            e1 = max((U, V, W), key=lambda e: 1 - dot(e, n) ** 2)
            e1 = FR.unit(tuple(e1[k] - dot(e1, n) * n[k] for k in range(3)))
            e2 = cross(n, e1)
            X = [tuple(o[k] + u * U[k] + v * V[k] + w * W[k] for k in range(3)) for u, v, w in pts]
            if X and min(dot(x, n) for x in X) - 1e-6 <= h <= max(dot(x, n) for x in X) + 1e-6:
                out.append([tuple(a * e1[k] + b * e2[k] + h * n[k] for k in range(3)) for a, b in hull([(dot(x, e1), dot(x, e2)) for x in X])])
    return [q for q in out if len(q) > 2]


def ring(P, flip=False):
    """an outline with the way it runs: (points, is its inside on the left?)"""
    return P, (sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) > 0) != flip


def edges(rings, x0, x1, whole):
    """the sides of each outline over this stretch: (left end, right end, does one who goes up come in here?). A side that jumps
    from one end of the turn to the other (behind a hinge) is none"""
    out = []
    for P, left in rings:
        E = [(a, b, left) if a[0] <= b[0] else (b, a, not left) for a, b in zip(P, P[1:] + P[:1]) if max(a[0], b[0]) >= x0 and min(a[0], b[0]) <= x1 and abs(a[0] - b[0]) > 1e-9 and abs(a[1] - b[1]) < (whole[1] - whole[0]) / 2]
        if E:
            out.append(E)
    return out


def spans(E, x, whole):
    """where the outlines are met going up at x: [[from, to]]; whole: the lowest and the highest place there is"""
    out = []
    for L in E:
        Y = sorted((a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]), in_) for a, b, in_ in L if a[0] <= x < b[0])
        lo = whole[0] if Y and not Y[0][1] else None
        for y, in_ in Y:
            if in_:
                lo = y if lo is None else lo
            elif lo is not None:
                out.append((lo, y))
                lo = None
        if lo is not None:
            out.append((lo, whole[1]))
    return out


def lift(low, B, most, whole):
    """how far the outlines of a part must go up so that they stand on B: exact, for both are made of straight pieces.
    low: ((left, right), the part's edges, where it has corners)"""
    (x0, x1), EA, XA = low
    EB = edges(B, x0, x1, whole)
    if not EB:
        return 0.0
    best, eps = 0.0, 1e-6 * max(1.0, x1 - x0)
    for x in set(XA) | {p[0] for L in EB for e in L for p in e[:2] if x0 < p[0] < x1}:
        for y in (x - eps, x + eps):
            a = spans(EA, y, whole) if x0 < y < x1 else None
            if a:
                a = min(a, key=lambda q: max(q[0], -q[1], 0.0))[0] if whole[1] < 1e4 else min(q[0] for q in a)      # (about a hinge: the arm itself, not what lies behind the pin)
                for lo, hi in spans(EB, y, whole):
                    if lo < a + most and hi - a > best:
                        best = hi - a
    return best


def rests(R, path, m, S, FR, row, geo):
    """a follower: at every moment only as far out of its place as what it rests on pushes it"""
    P, pid = geo["P"], geo["pid"]
    solids = lambda k: [sh for sh in solids_of(P[k][1]) if sh.get("pieces")]
    on = m["rests"] if isinstance(m["rests"], list) else [m["rests"]]
    names = {}
    for k in P:
        for sh in solids(k):
            if sh.get("name"):
                names.setdefault(FR.plain_name(sh["name"]), (k, []))[1].append(sh)
    if not 1 <= len(on) <= 4 or not all(isinstance(x, str) and (x in P and x != pid or x in names and names[x][0] != pid) for x in on):
        R.err(path + "/rests", "rests names the part or the shape whose outline carries this one", "A pin on a key: {\"rests\": \"blade\", \"slide\": [0, 3, 0]}.")
        return None
    if ("swing" in m) == ("slide" in m) or "swing" in m and abs(m["swing"]) > 180:
        R.err(path, "a part that rests on another goes one way: a `slide` [x, y, z] or a `swing` (180 degrees at most) about its hinge, as far as it can go at most", "Write the part where it lies when nothing lifts it: {\"rests\": \"cam\", \"slide\": [0, 2, 0]}.")
        return None
    n0, E = len(R.errors), []
    for x in on:
        k, L = (x, solids(x)) if x in P else names[x]
        up = row(k)
        if len(R.errors) > n0:
            return None
        E.append((x, L, up[1] if up else []))
        if up and (up[0] != "play" or any("turns" in e for e in up[1])):
            R.err(path + "/rests", "'%s' does not move with the clock `play`" % x, "Give it a `when` or a `swing` in the round, not a `by`.")
            return None
    carrier = P[pid][1].get("rides")
    C = (row(carrier) or (None, []))[1] if isinstance(carrier, str) and carrier in P else []
    if any("turns" in e for e in C):
        R.err(path + "/rests", "'%s' rides on a part that turns on and on" % pid, "Let '%s' `swing` in the round, with a `when`." % carrier)
        return None
    if not any(q for _, _, q in E) and not C:
        R.err(path + "/rests", "nothing moves here: neither '%s' nor '%s'" % (on[0], pid), "Give '%s' its `move`." % on[0])
        return None
    mine = solids(pid)
    if not mine or not any(L for _, L, _ in E):
        return None
    line = hinge_line(R, path, m, S, FR) if "swing" in m else None
    axis = lambda sh: (sh["places"][0][2], sh["places"][0][5], sh["places"][0][8])
    if "slide" in m:
        d = tuple(S.dir(m["slide"]))
        most = size(d)
        d = tuple(x / most for x in d)
        axes = [axis(sh) for L in [x[1] for x in E] + [mine] for sh in L if sh["pieces"][0]["k"] in ("plan", "shell")] + [tuple(S.dir(q)) for q in ((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))]
        n = next((w for w in axes if abs(dot(w, d)) < 0.02), None) or FR.basis(d)[0]
    elif line is None:
        return None
    else:
        n, most = tuple(line[1]), math.radians(abs(m["swing"]))
        d = FR.basis(n)[1]
    span = lambda L: (lambda q: (min(q), max(q)))([dot(FR.placed(M, c), n) for sh in L for M in sh["places"] for g in sh["pieces"] for c in FR.corners(g)])
    a, b = span(mine), span([sh for _, L, _ in E for sh in L])
    if min(a[1], b[1]) - max(a[0], b[0]) < 1e-6:
        R.err(path + "/rests", "'%s' and '%s' pass beside each other: there is %.2f between them across the way they move" % (pid, on[0], max(a[0], b[0]) - min(a[1], b[1])), "Put both in one plane, or make one of them deeper.")
        return None
    h = (max(a[0], b[0]) + min(a[1], b[1])) / 2
    e1 = cross(d, n)            # so that e1, d and n are right, up and toward the eye
    sg = 1 if "slide" in m or m["swing"] > 0 else -1
    A3 = [q for sh in mine for q in sections(FR, sh, n, h)]
    if not A3:
        R.err(path + "/rests", "'%s' has nothing where '%s' passes" % (pid, on[0]), "Put both in one plane.")
        return None
    large = max(max(math.dist(p, q[0]) for p in q) for q in A3) or 1
    flat = lambda p: (dot(p, e1), dot(p, d))
    o = flat(line[0]) if line else None

    def polar(L):
        """an outline about the hinge: how far out, and how far round the way the part swings"""
        out = []
        for a, b in zip(L, L[1:] + L[:1]):
            k_ = max(1, min(40, int(40 * math.dist(a, b) / large)))
            for i in range(k_):
                x, y = a[0] + (b[0] - a[0]) * i / k_ - o[0], a[1] + (b[1] - a[1]) * i / k_ - o[1]
                out.append((math.hypot(x, y), sg * math.atan2(y, x)))
        return out, ring(L)[1] == (sg > 0)

    def counted(Q, mid):
        """angles counted from the middle of the part that swings"""
        return [([(r, (t - mid + math.pi) % (2 * math.pi) - math.pi) for r, t in q], left) for q, left in Q]
    whole, mid = (-math.pi, math.pi) if line else (-1e9, 1e9), 0.0
    if line:
        A = [polar([flat(p) for p in q]) for q in A3]
        far = max((p for q, _ in A for p in q), key=lambda p: p[0])[0]
        L_ = [p[1] for q, _ in A for p in q if p[0] > 0.9 * far]
        mid = L_[0] + sum((x - L_[0] + math.pi) % (2 * math.pi) - math.pi for x in L_) / len(L_)
        A = counted(A, mid)
    else:
        A = [ring([flat(p) for p in q]) for q in A3]
    x0, x1 = min(p[0] for q, _ in A for p in q), max(p[0] for q, _ in A for p in q)
    low = ((x0, x1), edges(A, x0, x1, whole), [p[0] for q, _ in A for p in q])
    drivers = [([q for sh in L for q in sections(FR, sh, n, h)], K) for _, L, K in E]
    out, need, met, zero = [], (0.0, 0.0), False, (0.0, 0.0, 0.0)
    for t in grid([K for _, _, K in E] + [C]):
        s, seen, Ci = 0.0, False, true_pose(C, t)
        for Q3, K in drivers:
            D = true_pose(K, t)
            rel = lambda p: MV.back(Ci, MV.at(D, p))
            if not Q3 or dot(less(rel(n), rel(zero)), n) < 0.999 or abs(dot(rel(Q3[0][0]), n) - h) > 0.02 * large + 1e-3:
                continue        # turned out of the plane: it does not carry the part now
            seen = True
            B = [[flat(rel(p)) for p in q] for q in Q3]
            s = max(s, lift(low, counted([polar(q) for q in B], mid) if line else [ring(q) for q in B], most, whole))
        if not seen and out:
            s = out[-1][1] * most
        met = met or s > 0
        need = max(need, (s, t))
        out.append([t, s / most])
    if not met:
        R.warn(path + "/rests", "'%s' never touches '%s': it does not move" % (pid, on[0]), "Write it where it lies when nothing lifts it, in the way of the other.")
        return "play", []
    say = lambda v: "%.0f degrees" % math.degrees(v) if line else "%.2f" % v
    if need[0] > 1.005 * most:
        R.err(path + ("/swing" if line else "/slide"), "'%s' is pushed %s by '%s' at the moment %.2f, and may go %s at most" % (pid, say(need[0]), on[0], need[1], say(most)),
              "Let it go further, or write it further out of the way: its place in the file is where it lies when nothing pushes it.")
        return None
    if abs(out[0][1] - out[-1][1]) > 0.03:
        R.warn(path + "/rests", "'%s' stands elsewhere at the end of the round than at its beginning, and will jump" % pid, "Let '%s' end the round where it began, or a whole turn further." % on[0])
    W = slim([[t, min(1.0, s)] for t, s in out], 0.004)
    R.notes.append("'%s' rests on %s, which pushes it up to %s" % (pid, " and ".join("'%s'" % x for x in on), say(need[0])))
    return "play", [dict({"turn": m["swing"], "line": line} if line else {"way": [round(v, 5) for v in S.dir(m["slide"])]}, when=W)]


# ---------------- does a part that moves run through another? ----------------
def pierced(R, d, S_, size_, label):
    """a part on its way through a solid that it does not touch at rest"""
    nodes, by = S_, {}
    for n in nodes:
        by.setdefault(n.pid, []).append(n)
    rows = {p["id"]: p["move"]["each"] if "each" in p["move"] else [{k: v for k, v in p["move"].items() if k in ("turn", "line", "way")}] for p in d["parts"] if isinstance(p.get("move"), dict) and MV.is_free(p["move"])}
    follows = {p["id"]: p["move"].get("by") for p in d["parts"] if isinstance(p.get("move"), dict)}
    tol, said = 0.012 * size_, []
    near = lambda a, b, g: all(a[0][k] - g <= b[1][k] and b[0][k] - g <= a[1][k] for k in range(3))
    for pid, E in rows.items():
        if any("turns" in e or e.get("on") for e in E):
            continue
        T = [0.0] + [i / 12 for i in range(1, 13)]
        for n in by.get(pid, []):
            if n.sh.get("ends") or n.sh.get("tied") or n.sh.get("riders") or n.sh.get("loose"):
                continue
            pts = n.pts[:: max(1, len(n.pts) // 160)]
            for t in T[1:]:
                D = MV.free_pose({"each": E}, t)
                q = [MV.at(D, p) for p in pts]
                box = [[f(p[k] for p in q) for k in range(3)] for f in (min, max)]
                for o in nodes:
                    if o.pid == pid or (pid, o.pid) in said or (o.pid, pid) in said or o.sh.get("ends") or o.sh.get("tied") or o.sh.get("riders") or o.sh.get("loose") or o.sh.get("material") in ("glass", "water") or o.pid in rows and any("turns" in e or e.get("on") for e in rows[o.pid]):
                        continue
                    if o.pid in rows:
                        if follows.get(o.pid) != follows.get(pid):
                            continue
                        Do = MV.free_pose({"each": rows[o.pid]}, t)
                        q2 = [MV.back(Do, p) for p in q]
                        box2 = [[f(p[k] for p in q2) for k in range(3)] for f in (min, max)]
                    else:
                        q2, box2 = q, box
                    if not near(box2, (o.lo, o.hi), -tol):
                        continue
                    deep = [p for p in q2 if all(o.lo[k] + tol < p[k] < o.hi[k] - tol for k in range(3)) and o.dist(p) <= 0 and all(o.dist(tuple(p[j] + s * tol * (j == k) for j in range(3))) <= 0 for k in range(3) for s in (1, -1))]
                    if len(deep) < 2:
                        continue
                    if any(near((x.lo, x.hi), (y.lo, y.hi), 0) and any(y.dist(p) <= 0.005 * size_ for p in x.pts[:: max(1, len(x.pts) // 300)]) for x in by[pid] for y in by[o.pid]):
                        said.append((pid, o.pid))       # (they touch at rest: they belong together)
                        continue
                    said.append((pid, o.pid))
                    R.warn("parts", "%s runs through %s at the moment %.2f" % (label(n), label(o), t), "Let it go less far, put a hole where it passes, or move one of them aside.")


# ---------------- said to move, and still ----------------
VERB = r"(?:turn|spin|rotate|swing|creep|fall|rise|slide|rock|move|drop|sink|roll|climb|jump|tick|wobble|tip|nod|bob)s?"
THING = r"(?!\s+(?:the|a|an|its|their|both|each|every|two|three|all|other|this|that|them|it|on or|off|into|electric|heat|power|energy)\b)"


def said(R, d):
    """a label or a step that says a part turns, falls or creeps, while the part has no move"""
    still = {p["id"]: p for p in d["parts"] if not p.get("move") and not any(MV.held(sh) or sh.get("runs") or sh.get("squeeze") or sh.get("plucks") for sh in p["shapes"])}
    told = {}
    for i, l in enumerate(d.get("labels") or []):
        m = re.search(r"(?:^|\band |\bthen |, |\bit |\bthey |\bthat |\bwhich )(%s)\b%s|\bits (?:\w+ )?(fall|swing|turning|rocking)\b" % (VERB, THING), str(l.get("text", "")), re.I)
        if m and l.get("part") in still:
            told.setdefault(l["part"], ("labels/%d/text" % i, "its label says \"%s\"" % " ".join(m.group(0).split()).strip(", ")))
    for i, s in enumerate(d.get("steps") or []):
        cap = str(s.get("caption", ""))
        for pid, p in still.items():
            for name in {str(p.get("name", "")).lower(), pid.replace("-", " ")} - {""}:
                n = re.escape(name) + ("" if name.endswith("s") else "s?")
                m = re.search(r"\b(?:the|two|its|both|all|and|a|big|small|first|last|\w+er) %s (?:then |now |slowly |also |all )?(%s)\b%s" % (n, VERB, THING), cap, re.I) or \
                    re.search(r"\b(?:turn|spin|move|swing|rock|lift|lower|raise|push|pull|drive|draw|throw|tip)(?:s|es)? (?:round |up |down )?(?:(?:the|its|two|both|all|each|three) )+(?:\w+ )?%s\b(?! (?:with|against|onto|on|in|into)\b)" % n, cap, re.I)
                if m:
                    told.setdefault(pid, ("steps/%d/caption" % i, "step %d says \"%s\"" % (i + 1, " ".join(m.group(0).split()))))
    for pid, (path, why) in told.items():
        R.warn(path, "'%s' has no `move`, and %s" % (pid, why), "Let it move: \"turns\", \"meshes\", \"follows\", \"rests\", \"pinned\" or a `when` (guide, What moves). If the real one is too slow to see, let it go faster here. Or say in words what the picture shows.")
