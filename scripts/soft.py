"""Shapes of soft bodies: a limb (a tube that is thicker and thinner along its line, whole or hollow: a muscle, a bone, a
vessel, a stomach) and a turned shape that swells (it goes from one outline to another with a quantity: a pupil, a lens, a
chamber that squeezes). The page draws both by the same rules (assets/runtime/player-1.js: spline, limbAt, SWELLS; keep the
two alike). Python standard library only."""
import math


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def spline(P, u):
    """the page's smooth line through the points P (centripetal Catmull-Rom), at u = 0 .. len(P) - 1"""
    n = len(P)
    i = min(n - 2, max(0, int(u)))
    w = u - i
    p1, p2 = P[i], P[i + 1]
    p0 = P[i - 1] if i else tuple(2 * p1[k] - p2[k] for k in range(3))
    p3 = P[i + 2] if i + 2 < n else tuple(2 * p2[k] - p1[k] for k in range(3))
    d = [math.dist(a, b) ** 0.5 for a, b in ((p0, p1), (p1, p2), (p2, p3))]
    d1 = d[1] if d[1] > 1e-4 else 1.0
    d0, d2 = d[0] if d[0] > 1e-4 else d1, d[2] if d[2] > 1e-4 else d1
    out = []
    for k in range(3):
        a, b, c, e = p0[k], p1[k], p2[k], p3[k]
        t1 = ((b - a) / d0 - (c - a) / (d0 + d1) + (c - b) / d1) * d1
        t2 = ((c - b) / d1 - (e - b) / (d1 + d2) + (e - c) / d2) * d1
        out.append(b + t1 * w + (-3 * b + 3 * c - 2 * t1 - t2) * w * w + (2 * b - 2 * c + t1 + t2) * w * w * w)
    return tuple(out)


def limb_at(R, u):
    """how thick a limb is at u = 0 .. len(R) - 1: smooth, and never beyond the values it runs between"""
    n = len(R)
    i = min(n - 2, max(0, int(u)))
    w, d = u - i, [R[k + 1] - R[k] for k in range(n - 1)]

    def lean(k):
        if k == 0 or k == n - 1:
            return d[min(k, n - 2)]
        a, b = d[k - 1], d[k]
        return 2 * a * b / (a + b) if a * b > 0 else 0.0
    m0, m1 = lean(i), lean(i + 1)
    return (2 * w ** 3 - 3 * w * w + 1) * R[i] + (w ** 3 - 2 * w * w + w) * m0 + (3 * w * w - 2 * w ** 3) * R[i + 1] + (w ** 3 - w * w) * m1


def line_of(F, sh):
    """the points of a limb's path in the machine's frame, angles taken the short way round"""
    q = [list(F.point(p)) for p in sh["path"]]
    for a, b in zip(q, q[1:]):
        while b[2] - a[2] > 180:
            b[2] -= 360
        while b[2] - a[2] < -180:
            b[2] += 360
    return [(r * math.sin(math.radians(f)), s, r * math.cos(math.radians(f))) for r, s, f in q]


def along(F, sh, step):
    """[(centre, outer radius, inner radius)] along a limb"""
    P, out = line_of(F, sh), []
    bores = sh.get("bores") or ([sh["bore"]] * len(P) if sh.get("bore") else None)
    for i in range(len(P) - 1):
        m = max(3, min(40, int(math.ceil(math.dist(P[i], P[i + 1]) / step))))
        for j in range(m + (i == len(P) - 2)):
            u = i + j / m
            out.append((spline(P, u), limb_at(sh["radii"], u), limb_at(bores, u) if bores else 0.0))
    return out


def rings(F, sh, step, n=16):
    """[(centre, [points round it])] of a limb's outer side"""
    C, out = along(F, sh, step), []
    for i, (c, r, _) in enumerate(C):
        a, b = C[max(0, i - 1)][0], C[min(len(C) - 1, i + 1)][0]
        t = [b[k] - a[k] for k in range(3)]
        L = math.sqrt(sum(v * v for v in t)) or 1
        t = [v / L for v in t]
        e = (0.0, 0.0, 1.0) if abs(t[2]) < 0.8 else (1.0, 0.0, 0.0)
        u = (t[1] * e[2] - t[2] * e[1], t[2] * e[0] - t[0] * e[2], t[0] * e[1] - t[1] * e[0])
        L = math.sqrt(sum(v * v for v in u)) or 1
        u = [v / L for v in u]
        w = (t[1] * u[2] - t[2] * u[1], t[2] * u[0] - t[0] * u[2], t[0] * u[1] - t[1] * u[0])
        out.append((c, [tuple(c[k] + r * (math.cos(2 * math.pi * j / n) * u[k] + math.sin(2 * math.pi * j / n) * w[k]) for k in range(3)) for j in range(n)]))
    return out


def distance(C):
    """the distance from a point to a limb, and a test for its hollow; C: along()"""
    def near(p):
        best = (1e9, 0.0)
        for (a, ra, ia), (b, rb, ib) in zip(C, C[1:]):
            v = [b[k] - a[k] for k in range(3)]
            q = [p[k] - a[k] for k in range(3)]
            L2 = sum(x * x for x in v) or 1e-12
            t = max(0.0, min(1.0, sum(x * y for x, y in zip(q, v)) / L2))
            d = math.sqrt(sum((q[k] - t * v[k]) ** 2 for k in range(3)))
            r = ra + (rb - ra) * t
            if d - r < best[0]:
                best = (d - r, d - (ia + (ib - ia) * t))
        return best

    def dist(p):
        out, inn = near(p)
        return max(0.0, out, -inn if inn < 0 else 0.0)
    return dist, lambda p: near(p)[1] < 0


def check_limb(R, path, sh):
    """a tube whose radius (and bore) is a list, one for each point of its path. Afterwards `radius` and `bore` are the largest"""
    P = sh.get("path")
    for k, many in (("radius", "radii"), ("bore", "bores")):
        v = sh.get(k)
        if not isinstance(v, list):
            continue
        if not isinstance(P, list) or len(v) != len(P):
            R.err(path + "/" + k, "a tube that changes its thickness has one %s for each point of its path: %s" % (k, "%d for %d points" % (len(v), len(P)) if isinstance(P, list) else "the path is a run along a wall"), "Write as many numbers as the path has points, or one number for the whole tube.")
            return False
        if not all(is_num(x) and x > 0 for x in v):
            R.err(path + "/" + k, "every %s is a number above 0" % k, "An end that runs out to a point: 0.05.")
            return False
        sh[many] = [float(x) for x in v]
        sh[k] = max(sh[many])
    if "bores" in sh and "radii" not in sh and is_num(sh.get("radius")):
        sh["radii"] = [float(sh["radius"])] * len(sh["bores"])
    if "radii" in sh:
        for k in ("clamps", "wound"):
            if k in sh:
                R.err(path + "/" + k, "a tube that changes its thickness takes no %s" % k, "Leave it out, or give the tube one radius.")
                return False
        if is_num(sh.get("bore")):
            B = sh.get("bores") or [float(sh["bore"])] * len(sh["radii"])
            bad = [i for i, (a, b) in enumerate(zip(sh["radii"], B)) if b >= 0.97 * a]
            if bad:
                R.err(path + "/bore", "at point %d the hollow (radius %g) leaves no wall in a body of radius %g" % (bad[0] + 1, B[bad[0]], sh["radii"][bad[0]]), "Make it about %.2f there." % (0.8 * sh["radii"][bad[0]]))
                return False
    return True


# ---------------- a turned shape that swells ----------------
def check_swells(R, C, path, sh, check_keys, loop_ok):
    w = sh["swells"]
    if not check_keys(R, path + "/swells", w, {"to", "by"}, {"to", "by"}):
        return
    for k in ("holes", "windows", "vents", "spool", "about", "rides", "clip", "faces"):
        if k in sh:
            R.err(path + "/swells", "a shape that swells takes no %s" % k, "Give the piece that swells an outline of its own, without %s." % k)
            return
    if w.get("by") not in C.quantities:
        R.err(path + "/swells/by", "unknown quantity %r" % (w.get("by"),), "Name a quantity: at 0 the shape has its `profile`, at 1 the outline `to`.")
    if loop_ok(R, path + "/swells/to", w.get("to")) and isinstance(sh.get("profile"), list) and len(w["to"]) != len(sh["profile"]):
        R.err(path + "/swells/to", "the second outline has %d points and the profile has %d" % (len(w["to"]), len(sh["profile"])), "Each point goes straight to the point of the same number: give both outlines the same number of points, in the same order.")


def swelling(d):
    return [sh for p in d.get("parts") or [] for sh in p.get("shapes") or [] if sh.get("type") == "revolve" and sh.get("swells")]


def stand(d, Q):
    """give every shape that swells the outline it has at these quantities (`profile`); what was written stays in swells.from"""
    for sh in swelling(d):
        w = sh["swells"]
        w.setdefault("from", [list(q) for q in sh["profile"]])
        v = max(0.0, min(1.0, Q.get(w["by"], 0.0)))
        sh["profile"] = [[round(a[0] + (b[0] - a[0]) * v, 4), round(a[1] + (b[1] - a[1]) * v, 4)] + list(a[2:]) for a, b in zip(w["from"], w["to"])]


# ---------------- a turned outline without corners ----------------
def curve(P, n=4):
    """a closed outline [[r, s, smooth], ...] drawn as one soft line through its points: a point marked 1 is passed in a curve, the
    others stay corners. A soft point on the axis is passed level, as the two halves of a round body meet there"""
    m, out = len(P), []
    flat = lambda q: (q[0], q[1], 0.0)
    soft = lambda q: len(q) > 2 and bool(q[2])
    for i in range(m):
        a, b = P[i], P[(i + 1) % m]
        out.append(list(a))
        on_axis = a[0] < 1e-6 and b[0] < 1e-6
        if on_axis or not (soft(a) or soft(b)) or math.dist(a[:2], b[:2]) < 1e-6:
            continue

        def beyond(p, q, other):       # the point before p (seen from q): its neighbour, its mirror image on the axis, or straight on from a corner
            if not soft(p):
                return tuple(2 * x - y for x, y in zip(flat(p), flat(q)))
            if p[0] < 1e-6:
                return (-q[0], q[1], 0.0)
            return flat(other)
        L = [beyond(a, b, P[i - 1]), flat(a), flat(b), beyond(b, a, P[(i + 2) % m])]
        for j in range(1, n):
            q = spline(L, 1 + j / n)
            out.append([round(max(0.0, q[0]), 4), round(q[1], 4), 1])
    return out


def curved(R, d):
    """write out every turned shape that is `curved` as the soft line it stands for"""
    for i, p in enumerate(d.get("parts") or []):
        for j, sh in enumerate(p.get("shapes") or [] if isinstance(p, dict) and isinstance(p.get("shapes"), list) else []):
            if not isinstance(sh, dict) or "curved" not in sh:
                continue
            path = "parts/%d/shapes/%d" % (i, j)
            if sh.get("type") != "revolve" or sh.pop("curved") is not True or "faces" in sh:
                R.err(path + "/curved", "curved is true, on a revolve without faces", "It draws the profile as one soft line through its points marked 1. Leave it out for a shape with straight sides.")
                continue
            good = lambda q: isinstance(q, list) and len(q) >= 3 and all(isinstance(x, list) and len(x) in (2, 3) and all(is_num(v) for v in x) for x in q)
            w = sh.get("swells") if isinstance(sh.get("swells"), dict) else {}
            if good(sh.get("profile")):
                same = good(w.get("to")) and len(w["to"]) == len(sh["profile"])
                if same:        # the same points are soft in both outlines, or their numbers would differ
                    w["to"] = curve([q[:2] + p_[2:] for q, p_ in zip(w["to"], sh["profile"])])
                sh["profile"] = curve(sh["profile"])
