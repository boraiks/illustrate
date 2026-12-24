"""Look at a built page: the shut thing, the opening page with its layout check, and every step with its close-up, side by side in
one picture.

    py scripts/look.py subject.html                 writes subject-look.png beside it      (python elsewhere)
    py scripts/look.py subject.html -o there.png

It asks an installed Chrome or Edge (or Chromium) for the picture; nothing is installed and nothing is left behind. Without such a
browser it says so and does nothing: open the page yourself, or go by what the build says. Standard library only.
"""
import json
import os
import pathlib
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
    views = [("shut", "#shut"), ("opening page, checked", "#check")] + [("step %d" % (i + 1), "#step=%d" % (i + 1)) for i in range(steps)]
    cells = "".join('<div style="width:%dpx;height:%dpx"><b>%s</b><iframe src="%s%s"></iframe></div>' % (W * K, H * K + 22, n, url, h) for n, h in views)
    rows = (len(views) + 1) // 2
    return ("<!DOCTYPE html><meta charset=utf-8><style>body{margin:0;font:15px sans-serif;display:grid;grid-template-columns:1fr 1fr;background:#ddd}div{overflow:hidden;position:relative}b{display:block;height:22px;padding-left:8px}"
            "iframe{border:0;width:%dpx;height:%dpx;transform:scale(%g);transform-origin:0 0;background:#fff}</style>%s" % (W, H, K, cells), (int(2 * W * K), int(rows * (H * K + 22))))


def main(argv):
    args = [a for a in argv[1:] if a != "-o"]
    if not args or args[0] in ("-h", "--help") or not args[0].endswith(".html"):
        print(__doc__)
        return 2
    page = pathlib.Path(args[0])
    if not page.is_file():
        print("ERROR: there is no page %s; build it first" % page)
        return 2
    out = pathlib.Path(args[1] if len(args) > 1 else page.with_name(page.stem + "-look.png")).resolve()
    exe = browser()
    if not exe:
        print("No Chrome or Edge was found, so no picture was taken. Open %s in any browser and step through it, or go by what the build says." % page)
        return 0
    text = page.read_text(encoding="utf-8")
    steps = len(json.JSONDecoder().raw_decode(text[text.index('{"format":"illustrate/1"'):])[0]["steps"]) if '{"format":"illustrate/1"' in text else 6
    out.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        text, (w, h) = sheet(page, steps)
        at = pathlib.Path(t) / "sheet.html"
        at.write_text(text, encoding="utf-8")
        cmd = [exe, "--headless=new", "--user-data-dir=" + str(pathlib.Path(t) / "profile"), "--window-size=%d,%d" % (w, h), "--hide-scrollbars", "--allow-file-access-from-files", "--enable-unsafe-swiftshader", "--no-first-run",
               "--virtual-time-budget=60000", "--screenshot=" + str(out), at.as_uri()]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        except subprocess.TimeoutExpired:
            print("The browser took longer than five minutes; no picture was taken. Open %s yourself." % page)
            return 1
    if not out.exists():
        print("The browser gave no picture. Open %s yourself." % page)
        return 1
    print("OK: %s. Look at it: what would a stranger call this thing? Does each circle show what its caption names? Is a large surface bare? What does the banner say?" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
