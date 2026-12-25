"""Look at a built page: the shut thing, the opening page with its layout check, and every step with its close-up, side by side in
one picture; or one view alone, larger. What the page's own check finds is printed as well.

    py scripts/look.py subject.html                 writes subject-look.png beside it      (python elsewhere)
    py scripts/look.py subject.html --step 3        that step alone, at full size: subject-step3.png
    py scripts/look.py subject.html --play 0.34     the opening page at that moment of the clock `play` (with --step: that step)
    py scripts/look.py subject.html --shut          the thing with its cutaway closed, alone
    ... -o there.png                                writes there

Every picture stands still at one moment, so that two runs agree: a step that shows a stretch of the clock at the end of it, all
else at the clock's start.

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


def sheet(page, steps):
    """a page that shows the subject's page in all these states"""
    url = pathlib.Path(page).resolve().as_uri()
    views = [("shut", "#shut,at"), ("opening page, checked", "#check,at")] + [("step %d" % (i + 1), "#step=%d,at" % (i + 1)) for i in range(steps)]
    cells = "".join('<div style="width:%dpx;height:%dpx"><b>%s</b><iframe src="%s%s"></iframe></div>' % (W * K, H * K + 22, n, url, h) for n, h in views)
    rows = (len(views) + 1) // 2
    return ("<!DOCTYPE html><meta charset=utf-8><style>body{margin:0;font:15px sans-serif;display:grid;grid-template-columns:1fr 1fr;background:#ddd}div{overflow:hidden;position:relative}b{display:block;height:22px;padding-left:8px}"
            "iframe{border:0;width:%dpx;height:%dpx;transform:scale(%g);transform-origin:0 0;background:#fff}</style>%s" % (W, H, K, cells), (int(2 * W * K), int(rows * (H * K + 22))))


def command(exe, home, more, url):
    return [exe, "--headless=new", "--user-data-dir=" + str(home), "--hide-scrollbars", "--allow-file-access-from-files", "--enable-unsafe-swiftshader", "--no-first-run", "--virtual-time-budget=60000"] + more + [url]


def main(argv):
    args, ask, i = [], {}, 1
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "--step", "--play"):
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
    name = "-look" if not alone else ("-shut" if "--shut" in ask else "") + ("-step" + ask["--step"] if "--step" in ask else "") + ("-at" + ask["--play"].replace(".", "_") if "--play" in ask else "")
    out = pathlib.Path(ask.get("-o") or page.with_name(page.stem + name + ".png")).resolve()
    exe = browser()
    if not exe:
        print("No Chrome or Edge was found, so no picture was taken. Open %s in any browser and step through it, or go by what the build says." % page)
        return 0
    text = page.read_text(encoding="utf-8")
    steps = len(json.JSONDecoder().raw_decode(text[text.index('{"format":"illustrate/1"'):])[0]["steps"]) if '{"format":"illustrate/1"' in text else 6
    if int(ask.get("--step", 1)) > steps:
        print("ERROR: the page has %d steps" % steps)
        return 2
    out.unlink(missing_ok=True)
    said = ""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        text, (w, h) = sheet(page, steps)
        at = pathlib.Path(t) / "sheet.html"
        at.write_text(text, encoding="utf-8")
        url, moment = at.as_uri(), "at" + ("=" + ask["--play"] if "--play" in ask else "")
        if alone:
            w, h, url = W, H, page.resolve().as_uri() + "#" + ",".join((["shut"] if "--shut" in ask else []) + (["step=" + ask["--step"]] if "--step" in ask else []) + [moment])
        check = None if alone else subprocess.Popen(command(exe, pathlib.Path(t) / "second", ["--window-size=%d,%d" % (W, H), "--dump-dom"], page.resolve().as_uri() + "#check,at"), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            subprocess.run(command(exe, pathlib.Path(t) / "first", ["--window-size=%d,%d" % (w, h), "--screenshot=" + str(out)], url), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
            if check:
                got = re.search(r'id="checkBanner"[^>]*>([^<]*)<', check.communicate(timeout=300)[0].decode("utf-8", "replace"))
                said = html.unescape(got.group(1)).strip() if got else ""
        except subprocess.TimeoutExpired:
            if check:
                check.kill()
            print("The browser took longer than five minutes; no picture was taken. Open %s yourself." % page)
            return 1
    if not out.exists():
        print("The browser gave no picture. Open %s yourself." % page)
        return 1
    if alone:
        print("OK: %s" % out)
        return 0
    print(said or "The page's own check gave no answer: read its banner in the picture.")
    print("OK: %s. Look at it: what would a stranger call this thing? Does each circle show what its caption names, and does its line lead to that very thing? Is a large surface bare? One view larger: --step 3; another moment: --play 0.34" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
