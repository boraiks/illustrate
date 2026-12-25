"""Tissue in a file whose places are x, y and z: the points of bodies, limbs, vessels and valves in the machine's own [r, s, phi];
limbs that are `tied` at their ends to parts that move, as a ligament, a tendon, an artery or a muscle is to the bones of a
joint; and a look at whether the bones of a joint run into one another on their way. The page draws a tied limb by the same rule
(assets/runtime/inner.js, the twin of what is measured here). Python standard library only."""
import math

import moves as MV
import soft as SF

PLACED = {"tube", "body", "vessels", "units", "valve"}        # tissue that is written by points alone
RIDE = PLACED | {"hollow", "inlay", "solid", "folds"}
STEPS = 60            # places along a tied limb at which it is worked out where it goes
OWN = {"_level", "_fine", "_face"}        # what the build notes on a shape of tissue for itself and for the page: no keys of the file
is_num = SF.is_num


def triple(v):
    return isinstance(v, list) and len(v) == 3 and all(is_num(x) for x in v)


def loc(q):
    a = math.radians(q[2])
    return (q[0] * math.sin(a), q[1], q[0] * math.cos(a))


def polar(p):
    return [round(math.hypot(p[0], p[2]), 4), round(p[1], 4), round(math.degrees(math.atan2(p[0], p[2])), 3)]


def shapes(d):
    for i, p in enumerate(d.get("parts") or []):
        if isinstance(p, dict) and isinstance(p.get("shapes"), list):
            for j, sh in enumerate(p["shapes"]):
                if isinstance(sh, dict):
                    yield "parts/%d/shapes/%d" % (i, j), p, sh


def limbs(path, sh):
    """[(path, limb, a limb of the body itself?)]"""
    if sh["type"] == "tube":
        return [(path, sh)]
    if sh["type"] != "body":
        return []
    rows = lambda k, o, at: [("%s/%s/%d" % (at, k, n), l) for n, l in enumerate(o.get(k) or []) if isinstance(l, dict)] if isinstance(o.get(k, []), list) else []
    out = rows("limbs", sh, path)
    for k in ("hollows", "inlays"):
        for at, h in rows(k, sh, path):
            out += rows("limbs", h, at) + rows("pillars", h, at)
    return out


def flesh(d):
    return [q for q in shapes(d) if q[2].get("type") in PLACED]


def on_axis(sh):
    """is this shape described round the axis? Then the axis stays where x, y and z are 0"""
    return sh.get("type") not in PLACED | {"solid"} and not (sh.get("type") == "folds" and "on" in sh)


def room(d, lo, hi):
    """the room that the tissue takes, beside that of the solids"""
    for path, _, sh in flesh(d):
        L = limbs(path, sh) if sh["type"] == "tube" else [q for q in limbs(path, sh) if "/hollows/" not in q[0] and "/inlays/" not in q[0]]
        for _, l in L:
            P, r = l.get("path"), l.get("radius")
            flat = [x for v in (r if isinstance(r, list) else [r]) for x in (v if isinstance(v, list) else [v]) if is_num(x)]
            for q in P if isinstance(P, list) else []:
                if triple(q) and flat:
                    for k in range(3):
                        lo[k], hi[k] = min(lo[k], q[k] - max(flat)), max(hi[k], q[k] + max(flat))


def place(R, d, S):
    """every point of the tissue from [x, y, z] into [r, s, phi]"""
    def one(path, v):
        if not triple(v):
            R.err(path, "a place is [x, y, z]: right, up, toward the reader", "Three numbers.")
            return [0, 0, 0]
        return S.polar(v)

    def run(path, L):
        if not isinstance(L, list) or len(L) < 1:
            R.err(path, "should list points [x, y, z]", "Right, up, toward the reader.")
            return []
        return [one("%s/%d" % (path, i), q) for i, q in enumerate(L)]
    for path, _, sh in flesh(d):
        if "cut" in sh:
            if "clip" in sh:
                R.err(path + "/cut", "`cut` and `clip` say the same", "Keep `cut`: the box of space that opens it.")
            sh["clip"] = sh.pop("cut")
        for at, l in limbs(path, sh):
            if "path" in l:
                l["path"] = run(at + "/path", l["path"])
            if isinstance(l.get("swells"), dict) and "path" in l["swells"]:
                l["swells"]["path"] = run(at + "/swells/path", l["swells"]["path"])
            if isinstance(l.get("radius"), list):
                l["_level"] = True         # the deep way of a flat limb faces the reader
        if sh["type"] == "body":
            sh["_fine"] = True
        if sh["type"] in ("vessels", "units") and "from" in sh and not isinstance(sh["from"], str):
            sh["from"] = one(path + "/from", sh["from"])
        if sh["type"] == "vessels" and isinstance(sh.get("to"), list):
            sh["to"] = [run("%s/to/%d" % (path, i), w) if isinstance(w, list) and w and isinstance(w[0], list) else one("%s/to/%d" % (path, i), w) for i, w in enumerate(sh["to"])] if sh["to"] and isinstance(sh["to"][0], list) else [one(path + "/to", sh["to"])]
        if isinstance(sh.get("avoid"), list):
            sh["avoid"] = [one("%s/avoid/%d" % (path, i), q[:3]) + q[3:] if isinstance(q, list) else q for i, q in enumerate(sh["avoid"])]
        if sh["type"] == "units" and "at" in sh:
            sh["at"] = run(path + "/at", sh["at"])
        if sh["type"] == "valve":
            for k in ("at", "toward"):
                if k in sh:
                    sh[k] = one("%s/%s" % (path, k), sh[k])
            if isinstance(sh.get("moves"), dict) and "to" in sh["moves"]:
                sh["moves"]["to"] = one(path + "/moves/to", sh["moves"]["to"])
            if isinstance(sh.get("cords"), dict) and isinstance(sh["cords"].get("to"), list):
                sh["cords"]["to"] = [one(path + "/cords/to", q) if isinstance(q, list) else q for q in sh["cords"]["to"]]


def together(R, d):
    """what belongs to a body that moves goes with it: its hollows and inlays in other parts, and what runs over it"""
    P = {p["id"]: p for p in d["parts"] if isinstance(p, dict) and isinstance(p.get("id"), str)}
    goes = lambda pid: pid in P and ("move" in P[pid] or "rides" in P[pid])
    home = {sh["name"]: p["id"] for _, p, sh in shapes(d) if sh.get("type") in ("body", "tube") and isinstance(sh.get("name"), str) and isinstance(p.get("id"), str)}
    need = []
    for path, p, sh in shapes(d):
        if sh.get("type") == "body" and goes(p.get("id")):
            for k in ("hollows", "inlays"):
                for h in sh.get(k) or [] if isinstance(sh.get(k, []), list) else []:
                    if isinstance(h, dict):
                        home[h.get("name")] = p["id"]
                        if h.get("part", p["id"]) != p["id"]:
                            need.append((path, h["part"], p["id"], h.get("name")))
    under = lambda sh: sh.get("on") if sh.get("type") == "vessels" else sh.get("in") if sh.get("type") == "units" else sh.get("over") if sh.get("type") == "body" else None
    for path, p, sh in shapes(d):
        on = under(sh)
        if isinstance(on, str) and on in home and home[on] != p.get("id") and goes(home[on]):
            need.append((path, p.get("id"), home[on], sh.get("name") or sh["type"]))
    for path, pid, on, what in need:
        if pid not in P or P[pid].get("rides") == on:
            continue
        if goes(pid) or any(isinstance(sh, dict) and home.get(under(sh)) != on for sh in P[pid]["shapes"]):
            R.err(path, "'%s' lies on or in a body of '%s', which moves, but belongs to the part '%s', which does not go with it" % (what, on, pid), "Move it into the part '%s'; or write \"rides\": \"%s\" in the part '%s', and keep in that only what goes along." % (on, on, pid))
        else:
            P[pid]["rides"] = on


# ---------------- limbs whose ends go with parts that move ----------------
def ties(R, d, S, rows):
    """`tied` of a limb, checked, with the share in which each place along it goes with either end"""
    n = 0
    for path, p, sh in shapes(d):
        if "tied" not in sh:
            continue
        t, movers = sh["tied"], [k for k, v in rows.items() if v]
        if sh.get("type") != "tube" or not isinstance(sh.get("path"), list) or len(sh["path"]) < 2:
            R.err(path + "/tied", "only a limb is tied: a `tube` along a path of points", "A ligament: {\"type\": \"tube\", \"path\": [[x, y, z], [x, y, z]], \"radius\": [0.4, 0.4], \"material\": \"tendon\", \"tied\": {\"from\": ..., \"to\": ...}}. A steel spring or rod is a solid with `ends`.")
            continue
        if not isinstance(t, dict) or not t or set(t) - {"from", "to", "bend"} or not set(t) & {"from", "to"} or not all(isinstance(v, str) and v in movers for k, v in t.items() if k != "bend"):
            R.err(path + "/tied", "tied says which moving part holds an end: {\"from\": part} for the first point of the path, {\"to\": part} for the last, or both", "Parts that move here: %s. An end that is not named stays where you wrote it, on what stands still." % (", ".join(movers) or "none"))
            continue
        if p.get("move") or p.get("rides"):
            R.err(path + "/tied", "'%s' is tied to other parts, and its own part '%s' moves too" % (sh.get("name", "it"), p["id"]), "Put it into a part that stands still: its ends take it along.")
            continue
        bend = t.pop("bend", None)
        if bend is not None and not (isinstance(bend, list) and len(bend) == 2 and all(is_num(x) and 0 <= x <= 1 for x in bend) and bend[0] < bend[1] and len(sh["path"]) > 2):
            R.err(path + "/tied/bend", "bend is the stretch of a limb of three or more points that bends, as two shares of its length", "\"bend\": [0.6, 1]: the first six tenths lie still. Without it the build takes the stretch that passes the hinge.")
            continue
        if "swells" in sh:
            R.err(path + "/tied", "a limb is either tied or it swells", "Leave `swells` out: a tied muscle is drawn as long as its ends are apart.")
            continue
        if len({rows[k][0] for k in t.values()}) > 1:
            R.err(path + "/tied", "its two ends follow different things (%s)" % " and ".join(sorted({rows[k][0] for k in t.values()})), "Let both parts move by the same clock or the same control.")
            continue
        n += 1
        sh.setdefault("name", "%s-tied-%d" % (p["id"], n))
        P = [loc(q) for q in sh["path"]]
        U = [(len(P) - 1) * i / STEPS for i in range(STEPS + 1)]
        C = [SF.spline(P, u) if len(P) > 2 else tuple(P[0][k] + (P[1][k] - P[0][k]) * u for k in range(3)) for u in U]
        D = [0.0]
        for a, b in zip(C, C[1:]):
            D.append(D[-1] + math.dist(a, b))
        L = D[-1] or 1.0
        A, B = rest(rows, t)
        turn, way = next(((e["line"], e["turn"] if e in B else -e["turn"]) for e in B + A if e.get("turn")), (None, 0))
        w, straight = [x / L for x in D], len(P) == 2
        if not straight and turn:         # it bends where it passes the hinge, and lies still along either bone
            o, x = turn
            off = lambda q: math.dist(q, tuple(o[k] + x[k] * sum((q[j] - o[j]) * x[j] for j in range(3)) for k in range(3)))
            i = min(range(len(C)), key=lambda k: off(C[k]))
            o_, x_, t_ = tuple(C[i][k] - o[k] for k in range(3)), x, tuple(C[min(i + 1, len(C) - 1)][k] - C[max(i - 1, 0)][k] for k in range(3))
            pulls = sum(a * b for a, b in zip((x_[1] * o_[2] - x_[2] * o_[1], x_[2] * o_[0] - x_[0] * o_[2], x_[0] * o_[1] - x_[1] * o_[0]), t_)) * way > 0
            half = max((1.1 if pulls else 1.7) * off(C[i]), 0.08 * L)       # stretched round the outside of the bend, or folded in it: there it takes more room
            a, b = max(0.0, D[i] - half), min(L, D[i] + half)
            if bend:
                a, b = bend[0] * L, bend[1] * L
            half, lo = (b - a) / 2 or 1e-6, a
            w = [(lambda f: f * f * (3 - 2 * f))(max(0.0, min(1.0, (x_ - lo) / (2 * half)))) for x_ in D]
        sh["tied"] = dict(t, share=[round(x, 4) for x in w], straight=straight)
        if straight:
            T = sorted({0.0, 1.0} | {q[0] for k in t.values() for m in rows[k][1] for q in m.get("when") or []})
            T = sorted(set(T) | {(a + b) / 2 for a, b in zip(T, T[1:])})
            def lengths(Q):
                return [(math.dist(*ends(sh, Q, lambda k: {"each": rows[k][1]}, {k: v for k in t.values()})), v) for v in T]

            def off_by(Q):
                L_ = [x for x, _ in lengths(Q)]
                return max(max(L_) / (L_[0] or 1e-9), L_[0] / (min(L_) or 1e-9))
            long = lengths(P)
            if off_by(P) > 1.18:
                x, v = max(long, key=lambda q: abs(math.log(max(q[0], 1e-9) / (long[0][0] or 1e-9))))
                still = {"to": 0, "from": 1}[next(iter(t))] if len(t) == 1 and turn else None
                hint = "Let the two parts that hold it swing by more nearly the same angle, or fix it nearer the hinge on one of them."
                if still is not None:         # how far toward the hinge does its still end have to go?
                    A, o = P[-still], turn[0]
                    o = tuple(o[k] + turn[1][k] * sum((A[j] - o[j]) * turn[1][j] for j in range(3)) for k in range(3))
                    for i in range(1, 21):
                        q = tuple(A[k] + (o[k] - A[k]) * i / 20 for k in range(3))
                        if off_by([q, P[1]] if not still else [P[0], q]) <= 1.12:
                            hint = "Its end on the bone that stands still has to lie near the hinge line: with it at [%s] it keeps its length (the build tried it)." % ", ".join("%.3g" % (x_ + 0.0) for x_ in back_of(S, q))
                            break
                R.warn(path + "/tied", "'%s' is %.2f long as you wrote it and %.2f when the joint has gone %s: a ligament keeps its length" % (sh["name"], long[0][0], x, "all the way" if v == 1 else "to %.2g of its round" % v),
                       hint + " A tendon that wraps round a bone gets three or more points in its path, and then bends.")


def back_of(S, p):
    """a place of the machine as the file writes it"""
    q = p if S.up else (p[1], -p[0], p[2])
    a = math.radians(-S.lean)
    q = (q[0] * math.cos(a) - q[1] * math.sin(a), q[0] * math.sin(a) + q[1] * math.cos(a), q[2])
    return tuple(q[k] + S.o[k] for k in range(3))


def each(mv):
    return mv["each"] if "each" in mv else [mv]


def rest(rows, t):
    """the motions of the parts at either end, without those that both have in common: one of them rides on the other"""
    A, B = [each(rows[t[k]] if isinstance(rows[t[k]], dict) else {"each": rows[t[k]][1]}) if k in t else [] for k in ("from", "to")]
    n = shared(A, B)
    return A[n:], B[n:]


def shared(A, B):
    n = 0
    while n < min(len(A), len(B)) and A[n] == B[n]:
        n += 1
    return n


def partly(E, v, share):
    """where these motions have taken a part when they have gone only this share of their way"""
    P = MV.STILL
    for e in E:
        if "turns" not in e:
            P = MV.times(P, MV.free_pose({k: q for k, q in e.items() if k != "when"}, MV.place_of(e, v) * share))
    return P


def ends(sh, P, mv, at):
    """the two ends of a straight limb now. mv(part): its move, at: {part: where its quantity stands}"""
    t = sh["tied"]
    return tuple(MV.at(partly(each(mv(t[k])), at[t[k]], 1.0), q) if k in t else q for k, q in (("from", P[0]), ("to", P[-1])))


def poses(t, mv, at):
    """where each of the places along a bending limb is taken: [pose]"""
    A, B = [each(mv(t[k])) if k in t else [] for k in ("from", "to")]
    n, va, vb = shared(A, B), at.get(t.get("from"), 0.0), at.get(t.get("to"), 0.0)
    P0 = partly(A[:n], va, 1.0)
    return [MV.times(P0, MV.times(partly(A[n:], va, 1.0 - w), partly(B[n:], vb, w))) for w in t["share"]]


def held_at(sh, q):
    """a point seen on a tied limb: () when it stays where it is, ("tied " + part,) when it goes along with that part, None for one
    between the two, to which no label line can hold"""
    t, P = sh["tied"], [loc(x) for x in now(sh)["path"]]
    if len(P) == 2:
        P = [tuple(P[0][k] + (P[1][k] - P[0][k]) * i / STEPS for k in range(3)) for i in range(STEPS + 1)]
    elif len(P) != STEPS + 1:
        P = [SF.spline(P, (len(P) - 1) * i / STEPS) for i in range(STEPS + 1)]
    w = t["share"][min(range(STEPS + 1), key=lambda i: math.dist(P[i], q[:3]))]
    end = "from" if w < 0.06 else "to" if w > 0.94 else None
    return None if end is None else ("tied " + t[end],) if end in t else ()


def now(sh):
    """a tied limb as it lies in the view at hand"""
    m, t = sh.get("_ends"), sh["tied"]
    if not m or not any(m.v.get(k) for k in (t.get("from"), t.get("to")) if k in m.mv):
        return sh
    P = [loc(q) for q in sh["path"]]
    mv, at = (lambda k: m.mv.get(k) or {"each": []}), {k: m.v.get(k, 0.0) for k in (t.get("from"), t.get("to")) if k}
    U = [(len(P) - 1) * i / STEPS for i in range(STEPS + 1)]
    if t["straight"]:
        a, b = ends(sh, P, mv, at)
        C = [tuple(a[k] + (b[k] - a[k]) * w for k in range(3)) for w in t["share"]]
    else:
        C = [MV.at(M, SF.spline(P, u)) for M, u in zip(poses(t, mv, at), U)]
    out = dict(sh, path=[polar(q) for q in C])
    for k in ("radii", "deeps", "bores"):
        if k in sh:
            out[k] = [SF.limb_at(sh[k], u) for u in U]
    return out


# ---------------- do the bones of a joint keep clear of one another? ----------------
def clock(d, mv):
    """what a move really follows, and the table that leads from it to the quantity named in `by`, if there is one of its own"""
    q = ((d.get("motion") or {}).get("quantities") or {}).get(mv["by"]) or {}
    return (q["of"], q["points"]) if q.get("type") == "table" and str(mv["by"]).endswith("-moves") else (mv["by"], None)


def contacts(R, d, ext):
    """a body that moves, looked at along its way: does it run into one that it does not at rest?"""
    import body as BD
    B = [(p["id"], sh) for _, p, sh in shapes(d) if sh.get("type") == "body" and not sh.get("over")]
    mv = {p["id"]: p["move"] for p in d["parts"] if isinstance(p.get("move"), dict)}
    size, worst = max(ext[1] - ext[0], 2 * ext[2]), {}
    for i, (a, x) in enumerate(B):
        for b, y in B[i + 1:]:
            if a == b or not (a in mv or b in mv) or a in mv and b in mv and mv[a] == mv[b]:
                continue
            SX, SY, P = BD.solid(d, x), BD.solid(d, y), BD.points(d, y, size / 30)
            clocks = {clock(d, mv[k])[0] for k in (a, b) if k in mv}
            if len(clocks) > 1:         # they follow different things
                continue
            tables = [clock(d, mv[k])[1] for k in (a, b) if k in mv]
            V = sorted({q for k in (a, b) if k in mv for q in MV.moments(mv[k], 10)} | {q[0] for T in tables if T for q in T} | {0.0, 0.25, 0.5, 0.75})
            deep = []
            for v in V:
                A, C = [MV.free_pose(mv[k], MV.place_of({"when": clock(d, mv[k])[1]}, v)) if k in mv else MV.STILL for k in (a, b)]
                deep.append((max(0.0, -min((SX.out(MV.back(A, MV.at(C, q))) for q in P[:: max(1, len(P) // 500)]), default=0.0)), v))
            most, v = max(deep)
            if most > deep[0][0] + 0.03 * size and most > 0.2 * min(SX.size, SY.size):
                R.warn("parts", "'%s' and '%s' run %.2g into one another when the joint has gone %s (at rest: %.2g)" % (x["name"], y["name"], most, "all the way" if v == 1 else "to %.2g" % v, deep[0][0]),
                       "Put the hinge in the middle of the round end that the other turns about, or make the end that turns away smaller on the side it turns to.")


def follow(n, F, size):
    """the node of a tied limb (solids.py) asked where it lies in the view at hand"""
    sh, m, kept = n.sh, n.sh["_ends"], {}
    who = [k for k in MV.held(sh) if k in m.mv]

    def dist(p):
        v = tuple(round(m.v.get(k, 0.0), 3) for k in who)
        if v not in kept:
            kept[v] = SF.distance(SF.along(F, now(sh), size / 40))[0]
        return kept[v](p)
    here, Q = dict(m.v), []
    try:
        for v in sorted({round(x, 3) for k in who for x in MV.moments(m.mv[k], 10)} | {0.0, 0.25, 0.5, 0.75, 1.0}):
            m.v = dict(here, **{k: v for k in who})
            Q += [loc(q) for q in now(sh)["path"]]
    finally:
        m.v = here
    r = max(sh.get("radii", [sh.get("radius", 0.0)]) + (sh.get("deeps") or []))
    n.dist, n.loop, n.near, n.legs = dist, None, None, None
    n.lo, n.hi = [min(q[k] for q in Q) - r for k in range(3)], [max(q[k] for q in Q) + r for k in range(3)]
