"""Parts that go between two positions with a quantity (parts[].move): where each one stands in every view of the page, so
that lines, visibility and close-ups are judged where the reader sees it. A point on such a part is written as it lies with
the part at rest, with a fourth member that names the part ([r, s, phi, "move lever"]); it then goes with the part, as points
on a crank's parts do (mech.py). Everything stands at rest until a view is set. A part that moves by less than 1.5 percent of
the machine (a switch that tips, a vent that lifts) is left out: the tip of a line covers as much, and its line had better
stand still. Python standard library only."""
import contextlib
import math

STILL = (((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), (0.0, 0.0, 0.0))


def at(P, p):
    M, t = P
    return tuple(M[i][0] * p[0] + M[i][1] * p[1] + M[i][2] * p[2] + t[i] for i in range(3))


def back(P, p):
    M, t = P
    q = [p[i] - t[i] for i in range(3)]
    return tuple(M[0][i] * q[0] + M[1][i] * q[1] + M[2][i] * q[2] for i in range(3))


def free_pose(mv, v):
    """a move placed by x, y and z: a turn about any line (a point of it, its direction), then a shift any way"""
    M, t = STILL
    if mv.get("turn"):
        o, (x, y, z) = mv["line"]
        a = math.radians(mv["turn"]) * v
        c, n, k = math.cos(a), math.sin(a), 1 - math.cos(a)
        M = ((c + x * x * k, x * y * k - z * n, x * z * k + y * n), (y * x * k + z * n, c + y * y * k, y * z * k - x * n), (z * x * k - y * n, z * y * k + x * n, c + z * z * k))
        w = at((M, (0.0, 0.0, 0.0)), o)
        t = tuple(o[i] - w[i] for i in range(3))
    s = mv.get("way") or (0.0, 0.0, 0.0)
    return M, tuple(t[i] + s[i] * v for i in range(3))


FAR = 0.015


class Moves:
    def __init__(self, d, F):
        self.mv = {p["id"]: p["move"] for p in d["parts"] if isinstance(p.get("move"), dict)}
        self.by = {k: m["by"] for k, m in self.mv.items()}
        self.v = {k: 0.0 for k in self.mv}
        self.pivot = {k: F.point(m.get("pivot") or [0, 0, 0]) for k, m in self.mv.items()}

    def __deepcopy__(self, memo):
        return self

    def pose(self, pid, v=None):
        """the page's moverPose: a turn about the pivot, then a shift outward along the pivot's phi and along the axis"""
        v = self.v[pid] if v is None else v
        if not v:
            return STILL
        m, (r, s, ph) = self.mv[pid], self.pivot[pid]
        if "line" in m or "way" in m:
            return free_pose(m, v)
        a, t = math.radians(ph), math.radians(m.get("turn") or 0) * v
        o = (r * math.sin(a), s, r * math.cos(a))
        x, y, z = {"axial": (0.0, 1.0, 0.0), "radial": (math.sin(a), 0.0, math.cos(a))}.get(m.get("axis"), (math.cos(a), 0.0, -math.sin(a)))
        c, n, k = math.cos(t), math.sin(t), 1 - math.cos(t)
        M = ((c + x * x * k, x * y * k - z * n, x * z * k + y * n), (y * x * k + z * n, c + y * y * k, y * z * k - x * n), (z * x * k - y * n, z * y * k + x * n, c + z * z * k))
        up, along = m.get("shift") or (0, 0)
        w = at((M, (0.0, 0.0, 0.0)), o)
        return (M, (o[0] - w[0] + up * v * math.sin(a), o[1] - w[1] + along * v, o[2] - w[2] + up * v * math.cos(a)))

    def carry(self, key, p, v=None):
        return at(self.pose(key[5:], v), p)

    def home(self, pid, p):
        """where a point of the part, seen now, lies when the part is at rest"""
        return back(self.pose(pid), p)

    def like(self, pid):
        """the parts that go together with this one: they follow the same quantity"""
        return [k for k in self.mv if self.by[k] == self.by[pid]]


def attach(d, F, size=None):
    """tell every shape of a part that moves far enough (size: the machine's) which part it goes with"""
    import outline as OL
    if size is None:
        s0, s1, R = OL.extent(d)
        size = max(s1 - s0, 2 * R)
    m = d.get("_move")
    if not m:
        if not any(isinstance(p.get("move"), dict) for p in d["parts"]):
            return None
        m = Moves(d, F)
        for p in [p for p in d["parts"] if p["id"] in m.mv]:
            pts, end = OL.sample_parts({"walls": d.get("walls"), "parts": [p]}, max(size / 40, 1e-3), 12, solid=True), m.pose(p["id"], 1.0)
            if max((math.dist(at(end, q[:3]), q[:3]) for q in pts), default=0.0) < FAR * size:
                del m.mv[p["id"]], m.v[p["id"]], m.by[p["id"]]
        if not m.mv:
            return None
    d["_move"] = m
    for p in d["parts"]:
        for sh in p["shapes"]:
            if p["id"] in m.mv:
                sh["_move"] = (m, p["id"])
            if sh.get("type") == "coil" and sh.get("squeeze") in m.mv:
                sh["_drawn"] = (m, sh["squeeze"])
            if sh.get("type") == "charge" and sh.get("link") in m.mv and not d.get("axes"):
                sh["_drawn"] = (m, sh["link"])
    return m


def detach(d):
    d.pop("_move", None)
    for p in d["parts"]:
        for sh in p["shapes"]:
            sh.pop("_move", None)
            sh.pop("_drawn", None)


def use(d, v=None):
    """from here on the moving parts stand there ({part: 0..1}); None: at rest"""
    m = d.get("_move")
    if m:
        m.v = {k: (v or {}).get(k, 0.0) for k in m.mv}


def ends_of(sh, v=None):
    """from where to where a coil reaches now: the end that a moving part holds goes with it"""
    w = sh.get("_drawn")
    if not w or not sh.get("held"):
        return sh["from"], sh["to"]
    h = w[0].mv[w[1]]["shift"][1] * (w[0].v[w[1]] if v is None else v)
    return (sh["from"], sh["to"] + h) if sh["held"] == "to" else (sh["from"] + h, sh["to"])


def room_of(sh):
    """from where to where the air beside a hand-moved piston reaches now"""
    w = sh.get("_drawn")
    face = sh["crown"] + (w[0].mv[w[1]]["shift"][1] * w[0].v[w[1]] if w else 0.0)
    return (sh["bottom"], max(sh["bottom"] + 1e-3, face)) if sh.get("side") == "below" else (face, max(face + 1e-3, sh["top"]))


def short(d, pid):
    """with a part's springs as short as they get: what is on them then is on them always. (Other parts: as they stand)"""
    m, at_ = d.get("_move"), {}
    for p in d["parts"] if m else []:
        for sh in p["shapes"] if p["id"] == pid else []:
            if sh.get("_drawn") and sh.get("held"):
                L = [e[1] - e[0] for e in (ends_of(sh, 0.0), ends_of(sh, 1.0))]
                at_.update({k: float(L[1] < L[0]) for k in m.like(sh["squeeze"])})
    return resting(d, dict(m.v, **at_)) if at_ else contextlib.nullcontext()


@contextlib.contextmanager
def resting(d, v=None):
    m = d.get("_move")
    kept = dict(m.v) if m else None
    use(d, v)
    try:
        yield
    finally:
        if m:
            m.v = kept


def key_of(sh):
    q = sh.get("_move")
    return "move " + q[1] if q else None


def stands(d, st):
    """the positions at which the moving parts come to rest in a view, one after the other: ({part: 0..1}, ...). st: a step,
    None for the opening page, "off" for the switched-off machine. A step that sweeps a quantity rests at both its ends;
    one that sets off an event (a switch that jumps) rests after it"""
    import lens as LN
    m = d.get("_move")
    if not m:
        return []
    clamp = lambda v: max(0.0, min(1.0, v))
    where = lambda hold: (lambda Q: {k: clamp(Q.get(q, 0.0)) for k, q in m.by.items()})(LN.step_state(d, {"hold": hold} if hold else None))
    if st is None or st == "off":
        return [where({"drive": 0.0} if st else {})]
    hold, sw = dict(st.get("hold") or {}), st.get("sweep")
    if sw:
        return [where(dict(hold, **{sw["of"]: sw[e]})) for e in ("from", "to")]
    out, done = [where(hold)], dict(hold)
    for ev in (d.get("motion") or {}).get("events") or []:
        if ev["when"] in hold and (hold[ev["when"]] >= ev["above"] if "above" in ev else hold[ev["when"]] <= ev["below"]):
            done.update(ev["set"])
    if done != hold:
        out.append(where(done))
    return out


def look(d, st):
    """stand as a step's close-up is judged: where the part comes to rest (after its sweep, after the event it sets off)"""
    S = stands(d, st)
    if S:
        use(d, S[-1])


def between(a, b, n=10):
    return [{k: a[k] + (b[k] - a[k]) * i / n for k in a} for i in range(n + 1)]


def whole(m, plan, n=10):
    """every position each group of parts can take, the others where they stand in this view"""
    out, seen = [], set()
    for k in m.mv:
        if m.by[k] not in seen:
            seen.add(m.by[k])
            out += [dict(plan, **{q: i / n for q in m.like(k)}) for i in range(n + 1)]
    return out
