"""How much a page's drawing flickers while it is turned: surfaces in one place that show by turns, lines that jump.

    py tests/flicker.py examples/spine.html ...       one line for each page, and its worst views      (python elsewhere)
    py tests/flicker.py --dpr 2 page.html             as on a screen with two points for each of the page's

Of every thousand points of the drawing, how many go one way and come back when it turns by a hair, each by how strongly it does: the mean
over the views in flicker.js. Under 0.05 nothing is seen; two parts that fight for one surface give 0.2 to 4. Needs an installed Chrome or
Edge. Standard library only.
"""
import html
import json
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "scripts"))
import look  # noqa: E402

MARK = "window.__illustrate = {"


def views(page, dpr=1):
    """[(view, score), ...] of a built page, or None where no browser is installed or none answers"""
    return ask(page, "FLICKER", "", dpr)


def ask(page, what, given, dpr=1):
    """what a function of one of the .js files here answers, put into a page's own scope: FLICKER is that of flicker.js"""
    exe = look.browser()
    if not exe:
        return None
    text = pathlib.Path(page).read_text(encoding="utf-8")
    if text.count(MARK) != 1:
        raise SystemExit("ERROR: %s is not a page of this skill" % page)
    text = text.replace(MARK, (HERE / (what.lower() + ".js")).read_text(encoding="utf-8") + "\n" + MARK[:-1] + "{ %s," % what, 1)
    text = text.replace("</body>", "<script>addEventListener('load', () => document.fonts.ready.then(() => setTimeout(() => { let r; try { r = window.__illustrate." + what + "(" + given + "); } catch (e) { r = String(e.stack || e); } document.documentElement.dataset.flicker = JSON.stringify(r); }, 1500)))</script></body>", 1)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        copy = pathlib.Path(t) / "page.html"
        copy.write_text(text, encoding="utf-8")
        line = [a if not a.startswith("--virtual-time-budget") else "--virtual-time-budget=6000" for a in look.command(exe, pathlib.Path(t) / "home", ["--window-size=%s" % ("1920,1080" if dpr < 1.5 else "1280,800"), "--force-device-scale-factor=%g" % dpr, "--dump-dom"], copy.as_uri())]
        try:
            got = subprocess.run(line, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=300).stdout.decode("utf-8", "replace")
        except (subprocess.TimeoutExpired, OSError):
            return None
    m = re.search(r'data-flicker="([^"]*)"', got)
    r = json.loads(html.unescape(m.group(1))) if m else None
    if isinstance(r, str):
        raise SystemExit("ERROR: %s: %s" % (page, r))
    return r


def mean(V):
    return sum(v for _, v in V) / len(V)


def main(argv):
    dpr = float(argv[argv.index("--dpr") + 1]) if "--dpr" in argv else 1
    pages = [a for a in argv[1:] if a.endswith(".html")]
    if not pages:
        print(__doc__)
        return 2
    for p in pages:
        V = views(p, dpr)
        print("%s: %s" % (p, "not measured: no browser answered" if V is None else "%.3f; worst %s" % (mean(V), ", ".join("%s %.3f" % (s, v) for s, v in sorted(V, key=lambda q: -q[1])[:3]))), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
