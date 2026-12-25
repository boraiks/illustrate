"""Look at a built page: the shut thing, the opening page with its layout check, and every step with its close-up, side by side in
one picture; or one view alone, larger. What the page's own check finds is printed as well.

    py scripts/look.py subject.html                 writes subject-look.png beside it      (python elsewhere)
    py scripts/look.py subject.html --step 3        that step alone, at full size: subject-step3.png
    py scripts/look.py subject.html --play 0.34     the opening page at that moment of the clock `play` (with --step: that step)
    py scripts/look.py subject.html --position Half  with the page's own slider at that stop, or at a place from 0 to 1
    py scripts/look.py subject.html --shut          the thing with its cutaway closed, alone
    ... -o there.png                                writes there

Every picture stands still at one moment, so that two runs agree: a step that shows a stretch of the clock at the end of it, all
else at the clock's start. The whole sheet takes one to three minutes: a tool that stops a command after two should run it in the
background or with a longer limit. A view that has not drawn is taken again, and then named: no picture is passed as right that is not.

It asks an installed Chrome or Edge (or Chromium) for the picture; nothing is installed and nothing is left behind. Without such a
browser it says so and does nothing: open the page yourself, or go by what the build says. Standard library only.
"""
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

W, H, K = 1280, 800, 0.62        # a page, and how large it stands on the sheet
NAMES = ("chrome", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge", "microsoft-edge")
PLACES = [r"%ProgramFiles%\Google\Chrome\Application\chrome.exe", r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe", r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
          r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe", r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
          "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/Applications/Chromium.app/Contents/MacOS/Chromium"]


def browser():
    """an installed browser that can take a picture by itself, or None"""
    return next((p for p in [shutil.which(n) for n in NAMES] + [os.path.expandvars(p) for p in PLACES] if p and os.path.isfile(p)), None)


def sheet(page, views, w=W, h=H, k=K, across=2):
    """a page that shows the subject's page in these states [(name, what stands after its #)], one opened after the other, and
    writes down which of them have really drawn"""
    url = pathlib.Path(page).resolve().as_uri()
    head = 22 if len(views) > 1 else 0
    cells = "".join('<div style="width:%dpx;height:%dpx">%s<iframe data-src="%s%s"></iframe></div>' % (w * k, h * k + head, "<b>%s</b>" % n if head else "", url, s) for n, s in views)
    rows = (len(views) + across - 1) // across
    return ("<!DOCTYPE html><meta charset=utf-8><style>body{margin:0;font:15px sans-serif;display:grid;grid-template-columns:%s;background:#ddd}div{overflow:hidden;position:relative}b{display:block;height:22px;padding-left:8px}"
            "iframe{border:0;width:%dpx;height:%dpx;transform:scale(%g);transform-origin:0 0;background:#fff}#said{display:none}</style>%s<pre id=said></pre><script>"
            "const F = [...document.querySelectorAll('iframe')], S = F.map(() => null); let at = -1;"
            "const next = () => { at++; if (F[at]){ const i = at; F[i].src = F[i].dataset.src; setTimeout(() => { if (at === i) next(); }, 25000); } };"
            "addEventListener('message', e => { const i = F.findIndex(f => f.contentWindow === e.source); if (i < 0 || !e.data || e.data.illustrate !== 'drawn') return; S[i] = e.data.said || ''; document.getElementById('said').textContent = JSON.stringify(S); if (i === at) next(); });"
            "document.getElementById('said').textContent = JSON.stringify(S); next();</script>" % (" ".join(["1fr"] * across), w, h, k, cells), (int(across * w * k), int(rows * (h * k + head))))


def command(exe, home, more, url):
    return [exe, "--headless=new", "--user-data-dir=" + str(home), "--hide-scrollbars", "--allow-file-access-from-files", "--enable-unsafe-swiftshader", "--no-first-run", "--virtual-time-budget=240000"] + more + [url]


def take(exe, page, views, out, **how):
    """the picture of these states: what each of them said once it had drawn (None: it never did), or None when the browser took too long"""
    text, (w, h) = sheet(page, views, **how)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        at = pathlib.Path(t) / "sheet.html"
        at.write_text(text, encoding="utf-8")
        try:
            got = subprocess.run(command(exe, pathlib.Path(t) / "home", ["--window-size=%d,%d" % (w, h), "--dump-dom", "--screenshot=" + str(out)], at.as_uri()), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=420).stdout
        except subprocess.TimeoutExpired:
            return None
    m = re.search(r'<pre id="?said"?[^>]*>(.*?)</pre>', got.decode("utf-8", "replace"), re.S)
    try:
        return json.loads(html.unescape(m.group(1)))
    except (AttributeError, ValueError):
        return [None] * len(views)


# what the page's own check may find: how it begins or what it holds, why it is so, and what to do
MEND = [
    (r"^name:(.+?) / 3D object", "the drawing comes into the small label's place at that moment: a part moves there, or a muscle or cord goes along with one",
     "Give that name an `anchors` point on a side that stays free, move it further down in `names`, or take it out."),
    (r"^label:(.+?) / 3D object|^(.+?) / 3D object", "the drawing comes too near this text at that moment", "Shorten that text, or give its label another place in the list. Making the drawing smaller does not help: the build enlarges it again. If it is a joint or an arm, let it swing less far."),
    (r"the label of (.+?) has lost its line", "the build had a line for it, and on the real drawing something hides the place it leads to", "Give that label an `anchors` point that is seen from where the reader stands (right, up, toward the reader), cut open what stands before it, or let the part begin its round where it can be seen."),
    (r"close-up shows next to nothing", "the circle is filled by one plain face", "Look from less near (\"zoom\": 0.6), name a piece with an edge or a shape of its own in \"look\", or \"hide\" the large one."),
    (r"(?:line|cross|passes|touch)", "lines or texts come into one another's way as a part moves", "Make one of the two labels a small name, give it an `anchors` point on the other side, or change the order of the labels."),
    (r" gap ", "two blocks of the page stand too near one another", "Shorten the longer text."),
    (r"page edge", "the drawing runs to the edge of the page", "Let a part that swings out there turn less, or write \"view\": {\"distance\": ...} a tenth above the one the build names in its note on the framing."),
]


def advice(said):
    """what the check found, each thing once with the views it was seen in, and why and what to do"""
    if "\n" not in (said or ""):
        return said
    found = {}
    for t in said.split("\n")[1:]:
        m = re.match(r"((?:cut|opening page|step|off|sources)[^:]*): (?=.)(.*)", t) or re.match(r"()(.*)", t)
        view, what = m.group(1), re.sub(r" ?\(\d+ px within \d+ px\)", "", m.group(2))
        what = re.sub(r"^(?:step \d+|opening page)[^:]*: ", "", what)
        found.setdefault(what, []).append(re.sub(r"^cut [\d.]+, (?:lever [\d.]+, )?", "", view))
    out = ["The page's own check found %d thing%s:" % (len(found), "" if len(found) == 1 else "s")]
    for what, V in found.items():
        V = list(dict.fromkeys(v for v in V if v))
        why, do = next(((w, d) for r, w, d in MEND if re.search(r, what)), ("", ""))
        out.append("  - %s%s%s" % (what, " (%s)" % ("; ".join(V[:3]) + ("; and %d more views" % (len(V) - 3) if len(V) > 3 else "")) if V else "", ".\n      Why: %s. What to do: %s" % (why, do) if why else ""))
    return "\n".join(out)


def moment_of(pos, said):
    """the moment of the clock at a place of the page's slider: a stop's name, or 0 to 1. A text when it has none such"""
    if not pos:
        return "this page has no slider that sets a position (motion.position in the subject file)"
    k = next((k for n, k in pos["stops"] if n.lower() == said.strip().lower()), None)
    if k is None and re.fullmatch(r"0?\.\d+|[01](\.0*)?", said):
        k = float(said)
    if k is None:
        return "--position is one of %s, or a place between them from 0 to 1" % ", ".join(n for n, _ in pos["stops"])
    W = pos["way"]
    i = next((i for i in range(1, len(W)) if k <= W[i][0]), len(W) - 1)
    (a, s), (b, t) = W[i - 1], W[i]
    return s + (t - s) * max(0.0, min(1.0, (k - a) / ((b - a) or 1)))


def main(argv):
    args, ask, i = [], {}, 1
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "--step", "--play", "--position"):
            ask[a] = argv[i + 1] if i + 1 < len(argv) else ""
            i += 1
        elif a == "--shut":
            ask[a] = True
        else:
            args.append(a)
        i += 1
    if len(args) != 1 or args[0] in ("-h", "--help") or not args[0].endswith(".html"):
        print(__doc__)
        return 2
    if "--step" in ask and not re.fullmatch(r"[1-9]", ask["--step"]) or "--play" in ask and not re.fullmatch(r"0?\.\d+|[01](\.0*)?", ask["--play"]):
        print("ERROR: --step is the number of a step, from 1; --play a moment of the clock, from 0 to 1: --step 3 --play 0.34")
        return 2
    page, alone = pathlib.Path(args[0]), bool(set(ask) - {"-o"})
    if not page.is_file():
        print("ERROR: there is no page %s; build it first" % page)
        return 2
    name = "-look" if not alone else ("-shut" if "--shut" in ask else "") + ("-step" + ask["--step"] if "--step" in ask else "") + ("-at" + ask["--play"].replace(".", "_") if "--play" in ask else "") + ("-" + re.sub(r"[^a-z0-9]+", "-", ask["--position"].lower()) if "--position" in ask else "")
    out = pathlib.Path(ask.get("-o") or page.with_name(page.stem + name + ".png")).resolve()
    exe = browser()
    if not exe:
        print("No Chrome or Edge was found, so no picture was taken. Open %s in any browser and step through it, or go by what the build says." % page)
        return 0
    text = page.read_text(encoding="utf-8")
    data = json.JSONDecoder().raw_decode(text[text.index('{"format":"illustrate/1"'):])[0] if '{"format":"illustrate/1"' in text else {}
    steps = len(data.get("steps") or range(6))
    if "--position" in ask:
        t = moment_of((data.get("motion") or {}).get("position"), ask["--position"])
        if isinstance(t, str) or "--play" in ask or "--step" in ask:
            print("ERROR: " + (t if isinstance(t, str) else "--position is a moment of the opening page: leave --play and --step out"))
            return 2
        ask["--play"] = "%.5f" % t
    if int(ask.get("--step", 1)) > steps:
        print("ERROR: the page has %d steps" % steps)
        return 2
    out.unlink(missing_ok=True)
    moment = "at" + ("=" + ask["--play"] if "--play" in ask else "")
    if alone:
        views, how = [("this view", "#" + ",".join((["shut"] if "--shut" in ask else []) + (["step=" + ask["--step"]] if "--step" in ask else []) + [moment]))], dict(k=1, across=1)
    else:
        views, how = [("shut", "#shut,at"), ("opening page, checked", "#check,at")] + [("step %d" % (i + 1), "#step=%d,at" % (i + 1)) for i in range(steps)], {}
        print("Drawing %d views of the page; this takes one to three minutes." % len(views), flush=True)
    said = take(exe, page, views, out, **how)
    if said is not None and None in said:
        print("Not every view had drawn (%s): once more." % ", ".join(n for (n, _), s in zip(views, said) if s is None), flush=True)
        said = take(exe, page, views, out, **how) or said
    if said is None:
        print("The browser took longer than seven minutes; no picture was taken. Close other programs that keep the computer busy and try again, or open %s yourself." % page)
        return 1
    if not out.exists():
        print("The browser gave no picture. Open %s yourself." % page)
        return 1
    blank = [n for (n, _), s in zip(views, said) if s is None]
    if blank:
        print("NOT DRAWN: %s. The picture %s is not to be trusted there, and nothing was checked. Take it again when the computer is less busy; if it stays so, open %s in a browser and read what it says." % (", ".join(blank), out, page))
        return 1
    if alone:
        print("OK: %s" % out)
        return 0
    print(advice(said[1]) or "The page's own check gave no answer: read its banner in the picture.")
    print("OK: %s. Look at it: what would a stranger call this thing? Does each circle show what its caption names, and does its line lead to that very thing? Is a large surface bare? One view larger: --step 3; another moment: --play 0.34" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
