"""Every moving part has a driver: what turns, lifts or slides is joined, by something the page shows, to what moves it.

What the file says and what this can tell from it:
- Beside a crank (`axes` and `links`): every shaft but the first is turned by a link. Its wheels, its chain or its cam have to be
  drawn, in one plane; the crank has to have a pin where its rod sits; a drive that runs hidden names the case it runs in
  (`behind`), and that case reaches both shafts and has a label or a small name.
- Solids placed by x, y and z: one part begins the motion, and what it drives says so (`meshes`, `belt`, `follows`, `rides` and
  so on). Two parts that each turn on and on by themselves, or one that follows another without touching it, are likely a
  mistake; `source` names what moves such a part when nothing drawn does.
- One main axis and nothing else: a spool has a speed, and no key says what turns it. Nor does a part that goes with a quantity
  or by its own moments say whose hand, spring or flow it is. Of these nothing is said.
- A page that says electricity drives its machine draws, or at least names, what brings it: a cord, a cable, a battery, a
  generator. Without any of them it is warned.
Python standard library only."""
import math
import re

import language as LA

FOLLOWS = []        # the `follows` of the file in hand as the author wrote them: [(part, the part it follows, path, has a source)]


def shapes(d):
    return [("parts/%d/shapes/%d" % (i, j), p, sh) for i, p in enumerate(d["parts"]) for j, sh in enumerate(p["shapes"])]


def on_spool(d, m, spool):
    """the parts that turn on this shaft, as a reader would name them"""
    L = list(dict.fromkeys(p["id"] for _, p, sh in shapes(d) if m.key_of(sh) == "spool " + spool))
    return " and ".join("'%s'" % k for k in L[:3]) or "the shaft '%s'" % spool


SAYS = re.compile(r"\b(?<!without )(?<!no )(?:electricity|electric (?:motor|coil|heater|current))\b", re.I)
BRINGS = re.compile(r"\b(?:(?:power|mains) lead|(?:cord|cable|wire|wiring|flex|plug|mains|batter(?:y|ies)|cell|accumulator|solar|dynamo|generator|magneto|alternator|charger|terminal)s?)\b", re.I)


def powered(R, d):
    """an electric machine shows what brings its electricity, or says it in words (a warning, never more: words are only words)"""
    if not LA.english():
        return
    texts = [(d.get("meta") or {}).get(k) for k in ("intro", "opening")] + [q.get("text") for q in d.get("labels") or []] + [q.get("caption") for q in d.get("steps") or []]
    names = [q.get("name") for q in d.get("names") or []] + [x.get(k) for p in d.get("parts") or [] for x in [p] + (p.get("shapes") or []) for k in ("id", "name")]
    said = next((t for t in texts if isinstance(t, str) and SAYS.search(t)), None)
    if said and not any(BRINGS.search(re.sub(r"(?<=[a-z])(?=[A-Z])|[-_]", " ", t)) for t in texts + names if isinstance(t, str)):
        R.warn("parts", "the page says \"%s\", and nothing on it brings the electricity" % said,
               "Draw what the real thing has: a power cord out of the case (a shape {\"type\": \"tube\", \"name\": \"cord\", ..., \"material\": \"rubber\"}), or its battery. If it lies out of the picture, say so in a label.")


def told(d, pid):
    """does the page name this part?"""
    return any(isinstance(q, dict) and q.get("part") == pid for k in ("labels", "names") for q in d.get(k) or [])


# ---------------- beside a crank: what the file says ----------------
def drawn(R, d, m):
    """is each link that moves something there to be seen?"""
    S = shapes(d)
    for k, x in m.links.items():
        p, mine = "links/" + k, [(q, sh) for q, _, sh in S if sh.get("link") == k]
        if x["type"] in ("gears", "chain"):
            ends = {"from": x["from"], "to": x["to"]} if x["type"] == "gears" else {w: w for w in [x["from"]] + x["to"]}
            have = {e: (q, sh) for q, sh in mine if sh["type"] == "gear" for e in [sh["end"]]}
            moved = [w for w in (x["to"] if x["type"] == "chain" else [x["to"]])]
            who = " and ".join(on_spool(d, m, w) for w in moved)
            if x["type"] == "chain" and not any(sh["type"] == "chain" for _, sh in mine):
                R.err(p, "%s would turn with nothing to turn it: the chain of '%s' is not drawn" % (who, k), "Draw it: a shape {\"type\": \"chain\", \"link\": \"%s\", \"s\": ..., \"width\": ..., \"material\": \"shaft-light\"}, in one plane with its wheels." % k)
                continue
            if x.get("behind"):
                if have:
                    R.err(p + "/behind", "the wheels of '%s' are said to be hidden in '%s', and one is drawn" % (k, x["behind"]), "Draw both and leave `behind` out, or draw neither.")
                hidden(R, d, m, k, x, p)
                continue
            lost = [e for e in ends if e not in have]
            if lost:
                R.err(p, "%s would turn with nothing to turn it: of the %s '%s' no wheel is drawn on '%s'" % (who, "gears" if x["type"] == "gears" else "chain", k, "' and '".join(ends[e] for e in lost)),
                      "Draw %s: a shape {\"type\": \"gear\", \"link\": \"%s\", \"end\": \"%s\", ...} in the part that turns there.%s" % ("it" if len(lost) == 1 else "them", k, lost[0], " If they run in a closed case, name its part in the link: \"behind\": \"gear-case\"." if x["type"] == "gears" and not have else ""))
            elif x["type"] == "gears":
                (_, a), (q, b) = have["from"], have["to"]
                at = m.pose("spool " + x["from"])
                inv = [sum(at[0][i][1] * (P[i] - at[1][i]) for i in range(3)) for P in (point(m, x["from"], a["s"]), point(m, x["to"], b["s"]))]
                off = abs(inv[0] - inv[1])
                if off >= (a["thickness"] + b["thickness"]) / 2:
                    R.err(q + "/s", "the two wheels of '%s' lie beside each other, %.2f apart along their shafts, so neither can turn the other" % (k, off), "Give both the same place along their shafts.")
        elif x["type"] == "timing":
            hidden(R, d, m, k, x, p)
        elif x["type"] == "follower":
            rides = next((pt["id"] for _, pt, sh in S if sh.get("rides") == k), None)
            cam = next((sh for _, sh in mine if sh["type"] == "cam"), None)
            if rides and not cam:
                R.err(p, "'%s' would move with nothing to move it: the %s of '%s' is not drawn" % (rides, "eccentric's disc" if "rod" in x else "cam", k), "Draw it on its shaft: a shape {\"type\": \"cam\", \"link\": \"%s\", \"s\": 0, \"thickness\": ..., ...}." % k)


def point(m, spool, s):
    """the middle of a shaft at its own s, in the machine's frame"""
    M, t = m.frames[m.spools[spool]["axis"]]
    return tuple(t[i] + M[i][1] * s for i in range(3))


def hidden(R, d, m, k, x, p):
    """a drive that is not shown is said to be there: the reader is told which case hides it"""
    if not told(d, x["behind"]):
        R.err(p + "/behind", "%s would turn, and the page does not say by what: the drive '%s' runs hidden in '%s', which has neither a label nor a small name" % (on_spool(d, m, x["to"]), k, x["behind"]),
              "Best draw it, a link of type `chain` with its wheels or `gears`, where the cut shows it. If it is hidden in the real thing too, give '%s' a label that says what runs in it." % x["behind"])


# ---------------- beside a crank: what the drawing shows ----------------
def reach(a, b, gap):
    """do two solids come this near to one another?"""
    if any(a.lo[k] > b.hi[k] + gap or b.lo[k] > a.hi[k] + gap for k in range(3)):
        return False
    return any(n.dist(q) <= gap for n, o in ((a, b), (b, a)) for q in o.pts[:: max(1, len(o.pts) // 1500)])


def joined(R, d, m, nodes, size, gap):
    """d as it was written; nodes: every solid as the page opens"""
    for k, x in m.links.items():
        if x["type"] == "slider":
            rod = [n for n in nodes if n.key == k + ".rod"]
            along = [q[1] for n in rod for q in n.raw]
            if along and not any(n.key == "spool " + x["crank"] and n.own((0.0, min(along) + (max(along) - min(along)) * i / 8, x["throw"])) <= 0 for n in nodes for i in range(9)):
                part = next((n.pid for n in rod), k)
                R.err("links/" + k, "the crank has no pin where the rod '%s' sits on it: neither would move the other" % part, "Draw it on the crank's spool: {\"type\": \"cylinder\", \"at\": [%g, 0, 0], ...}, long enough to reach through the rod." % x["throw"])
    for k, x in (d.get("links") or {}).items():
        if not x.get("behind"):
            continue
        case = [n for n in nodes if n.pid == x["behind"]]
        for w in (x["from"], x["to"]):
            if not any(reach(a, b, gap) for a in case for b in nodes if b.key == "spool " + w):
                R.err("links/%s/behind" % k, "the drive '%s' is said to run in '%s', which does not reach what turns on '%s'" % (k, x["behind"], w), "Let the case reach both shafts, or lead the shaft into it.")


# ---------------- a liquid that is stirred ----------------
def stirred(d, sh):
    """the way a liquid is carried round, 1 toward growing phi or -1: with the part that reaches furthest into it and turns"""
    import mech as MX
    import outline as OL
    F, M, best = OL.Frame(d), MX.Mech(d) if d.get("axes") else None, (0, 1)
    top = sh["level"] if not isinstance(sh["level"], dict) else max(sh["level"]["from"], sh["level"]["to"])
    for p in d["parts"]:
        own = [(e.get("turns") or e["turn"]) * e["line"][1][1] for e in (p.get("move") or {}).get("each") or [] if e.get("line") and (e.get("turns") or e.get("turn")) and abs(e["line"][1][1]) > 0.9]
        for q in p["shapes"]:
            key = M.key_of(q) if M else None
            s = key[6:] if key and key.startswith("spool ") else q.get("spool")
            way = M.rate[s] if M and s in M.rate else d["spools"][s].get("dir", 1) if s in (d.get("spools") or {}) else own[0] if own else 0
            if q is sh or not way:
                continue
            pts = OL.sample_parts(dict(d, parts=[dict(p, shapes=[q])]), 0.5, 12, solid=True)
            n = sum(1 for x in pts if sh["from"] <= x[1] <= top and math.hypot(x[0], x[2]) < F.radius({"wall": sh["wall"]}, x[1]))
            best = max(best, (n, 1 if way > 0 else -1), key=lambda v: v[0])
    if best[0]:
        return best[1]
    dirs = {v.get("dir", 1) for v in (d.get("spools") or {}).values()}
    return -1 if dirs == {-1} else 1


def whirls(d, asked):
    """a liquid whose stirrer turns toward falling phi: the page swirls it that way, and the marks of its whirl in a close-up are
    turned round too. asked: the steps as the author wrote them, whose own marks stay"""
    for p in d["parts"]:
        for sh in p["shapes"]:
            mv = sh.get("motion") or "still"
            if sh.get("type") != "contents" or not {"vortex", "circulate"} & set([mv] if isinstance(mv, str) else mv) or stirred(d, sh) > 0:
                continue
            sh["way"] = -1
            for i, s in enumerate(d.get("steps") or []):
                L, own = s.get("lens") or {}, (asked[i].get("lens") if i < len(asked) and isinstance(asked[i], dict) else None) or {}
                for m in [] if own.get("marks") or "eye" not in L else L.get("marks") or []:
                    if m.get("type") == "flow" and m.get("kind") == "liquid" and m.get("rate") == sh.get("by") and len(m["points"]) == 3:
                        m["points"] = [[r, y, round(2 * L["eye"][2] - a, 1)] for r, y, a in m["points"]]


# ---------------- solids placed by x, y and z ----------------
def begun(R, d, way):
    """before the motions are worked out: the parts that begin a motion which goes on and on, and what follows what"""
    FOLLOWS.clear()
    P = [(i, p, m, "parts/%d/move%s" % (i, "/%d" % j if isinstance(p["move"], list) else "")) for i, p in enumerate(d.get("parts") or []) if isinstance(p, dict) and isinstance(p.get("move"), (dict, list))
         for j, m in enumerate(p["move"] if isinstance(p["move"], list) else [p["move"]]) if isinstance(m, dict)]
    roots = []
    for i, p, m, path in P:
        src = m.get("source")
        if "source" in m and not (isinstance(src, str) and 1 <= len(src.split()) <= 6):
            R.err(path + "/source", "source says in one to six words what moves the part when nothing that is drawn does", "For example \"a second motor\", \"the wind\", \"a finger\".")
        if isinstance(m.get("follows"), str):
            FOLLOWS.append((p.get("id"), m["follows"], path, "source" in m or "slide" in m))
        h = m.get("hinge")
        if m.get("turns") and isinstance(h, dict) and isinstance(h.get("at"), list) and len(h["at"]) == 3 and all(isinstance(v, (int, float)) for v in h["at"]):
            w = way(h.get("toward", "front"))
            if w and not any(r[2] == m["turns"] and same_line(r[1], (h["at"], w)) for r in roots):
                roots.append((p.get("id"), (h["at"], w), m["turns"], path, "source" in m))
    free = [r for r in roots if not r[4]]
    if len(free) > 1:
        a, b = free[0], free[1]
        R.warn(b[3], "'%s' and '%s' each turn by themselves, and nothing joins one to the other" % (a[0], b[0]),
               "If one turns the other, say how: {\"meshes\": \"%s\"}, a `belt` round a wheel of each, or {\"follows\": \"%s\", \"ratio\": ...}. If '%s' has a source of its own, name it: \"source\": \"a second motor\"." % (a[0], a[0], b[0]))


def same_line(a, b):
    (p, u), (q, v) = a, b
    if abs(sum(x * y for x, y in zip(u, v))) < 0.999:
        return False
    d = [y - x for x, y in zip(p, q)]
    t = sum(x * y for x, y in zip(d, u))
    return math.sqrt(max(0.0, sum(x * x for x in d) - t * t)) < 1e-3


def touching(R, d, nodes, gap):
    """a part that follows another round a shaft of its own: do the two touch, or does a belt or a cord touch both?"""
    by, line = {}, {}
    for n in nodes:
        by.setdefault(n.pid, []).append(n)
    for p in d["parts"]:
        L = [e["line"] for e in (p.get("move") or {}).get("each", [p.get("move") or {}]) if e.get("line")]
        if L:
            line[p["id"]] = L[-1]
    ties = [n for n in nodes if n.sh.get("form") in ("belt", "chain", "tube", "spring")]
    for pid, on, path, known in FOLLOWS:
        if known or pid not in line or on not in line or same_line(line[pid], line[on]):
            continue
        A, B = by.get(pid, []), by.get(on, [])
        near = lambda X, Y: any(reach(a, b, gap) for a in X for b in Y)
        if A and B and not near(A, B) and not any(near([t], A) and near([t], B) for t in ties):
            R.warn(path + "/follows", "'%s' follows '%s' round a shaft of its own, and the two do not touch: the reader sees it turn with nothing to turn it" % (pid, on),
                   "Draw what joins them: a wheel of each whose teeth meet (`meshes`), a `belt`, a cord. If it is hidden in the real thing too, name it, \"source\": \"hidden gears\", and say so in its label.")
