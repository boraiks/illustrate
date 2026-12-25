"""Build one offline HTML page from an illustrate subject file. Python standard library only.

    py scripts/build.py subject.json -o subject.html      (python elsewhere)
    py scripts/build.py subject.json --draft              (sooner: the first framing that fits, not the best one)
    py scripts/build.py --examples                        (the pages of examples/, beside their subject files; -o for another folder)

The subject is checked first (scripts/validate.py); nothing is written when a check fails. The page holds the fixed
runtime, three.js r170 (MIT), the Cabin font (SIL OFL 1.1) and the subject data, and needs no network.
"""
import base64
import html
import json
import pathlib
import re
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
RUNTIME = ROOT / "assets" / "runtime"
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import quotes  # noqa: E402
import validate  # noqa: E402

RUNTIME_FILES = ["base.js", "pictures-base.js", "pictures-more.js", "pictures.js", "book.js", "scenes.js", "props.js", "props-book.js", "props-states.js", "props-body.js", "routes.js", "mech.js", "body.js", "tissue.js", "inner.js", "solid.js", "player-1.js", "strips.js", "player-2.js", "player-3.js"]


def classic_three(src):
    """three.js ships as an ES module ending in one export statement; make it a classic script setting window.THREE."""
    m = list(re.finditer(r"export\s*\{([^}]*)\}\s*;?\s*$", src))
    if len(m) != 1:
        raise SystemExit("three.js: expected exactly one trailing export statement")
    m = m[0]
    pairs = []
    for item in m.group(1).split(","):
        item = item.strip()
        if not item:
            continue
        parts = re.split(r"\s+as\s+", item)
        local, name = (parts[0], parts[1]) if len(parts) == 2 else (parts[0], parts[0])
        pairs.append(name + ":" + local)
    body = src[: m.start()] + "window.THREE={" + ",".join(pairs) + "};"
    if "</script" in body.lower():
        raise SystemExit("three.js contains </script")
    return "(function(){\"use strict\";\n" + body + "\n})();"


def font_css(data):
    b64 = base64.b64encode(data).decode("ascii")
    return ("/* Font: Cabin, Copyright 2018 The Cabin Project Authors (https://github.com/impallari/Cabin), SIL Open Font License 1.1\n"
            "   (assets/fonts/OFL.txt). Latin subset, weight axis 400-700, embedded as WOFF. */\n"
            "@font-face{font-family:\"Illustrate Cabin\";font-style:normal;font-weight:400 700;font-display:block;"
            "src:url(data:font/woff;base64," + b64 + ") format(\"woff\");}")


def build(src_path, out_path):
    t0 = time.time()
    try:
        data = json.loads(pathlib.Path(src_path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        validate.SR.say("ERROR: %s is not valid JSON: %s (line %d, column %d)" % (src_path, e.msg, e.lineno, e.colno))
        return 1
    R, resolved = validate.validate(data)
    for w in R.warnings:
        validate.SR.say("WARNING " + w)
    if R.errors:
        for e in R.errors:
            validate.SR.say("ERROR " + e)
        validate.SR.say("%d problem%s; nothing was built." % (len(R.errors), "" if len(R.errors) == 1 else "s"))
        return 1
    for n in R.notes:
        validate.SR.say("NOTE " + n)
    if validate.DRAFT[0]:
        validate.SR.say("NOTE built as a draft: the drawing may stand larger and nearer the middle without --draft")
    page = assemble(resolved)   # with label slots, framing, lens views, detail and thumbnails filled in
    out = pathlib.Path(out_path)
    out.write_text(page, encoding="utf-8", newline="\n")
    n = sum(1 for _ in quotes.sources(data))
    if n:
        validate.SR.say("NOTE sources: %d; whether each quote stands on its page is not checked here: py scripts/quotes.py %s" % (n, src_path))
    validate.SR.say("OK: built %s (%d bytes, %d labels placed) in %.2f s" % (out, len(page.encode("utf-8")), len(resolved["labels"]), time.time() - t0))
    if data.get("space"):
        validate.SR.say("NEXT: py scripts/look.py %s, then look at the picture and read what the page's own check says of it: lines that cross once parts have moved show only there" % out_path)
    return 0


def assemble(data, tokens=False):
    """the page for checked, resolved data; with tokens=True the text and data are left as @@TITLE@@, @@INTRO@@,
    @@LABEL@@ and @@DATA@@ for the test harness to fill"""
    page = (RUNTIME / "shell.html").read_text(encoding="utf-8")
    runtime = "\n".join((RUNTIME / f).read_text(encoding="utf-8") for f in RUNTIME_FILES)
    layout = json.loads((RUNTIME / "layout.json").read_text(encoding="utf-8"))
    runtime = runtime.replace("/*@@LAYOUT@@*/null", json.dumps({"slots": layout["slots"], "slotsUpright": layout["slotsUpright"], "slotsBoth": layout["slotsBoth"], "slotsNarrow": layout["slotsNarrow"], "lines": layout["lines"], "wide": layout["wide"], "names": layout["names"]}))
    three = classic_three((ROOT / "assets" / "three" / "three.module.min.js").read_text(encoding="utf-8"))
    font = font_css((ROOT / "assets" / "fonts" / "illustrate-cabin.woff").read_bytes())
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/").replace("<!--", "<\\!--")
    meta = data["meta"]
    subs = {"/*@@FONT@@*/": font, "/*@@THREE@@*/": three, "/*@@RUNTIME@@*/": runtime, "/*@@DATA@@*/": blob,
            "/*@@TITLE@@*/": html.escape(meta["title"]), "/*@@INTRO@@*/": html.escape(meta["intro"]),
            "/*@@DRAWING_LABEL@@*/": html.escape(meta["drawingLabel"], quote=True), "/*@@LANG@@*/": html.escape(meta.get("language", "en"), quote=True)}
    for k in subs:
        if k not in page:
            raise SystemExit("runtime shell is missing the marker " + k)
    # replace the big blobs last, so text in them is never taken for a marker
    if tokens:
        subs.update({"/*@@TITLE@@*/": "@@TITLE@@", "/*@@INTRO@@*/": "@@INTRO@@", "/*@@DRAWING_LABEL@@*/": "@@LABEL@@", "/*@@DATA@@*/": "@@DATA@@"})
    for k in ["/*@@TITLE@@*/", "/*@@INTRO@@*/", "/*@@DRAWING_LABEL@@*/", "/*@@LANG@@*/", "/*@@FONT@@*/", "/*@@DATA@@*/", "/*@@RUNTIME@@*/", "/*@@THREE@@*/"]:
        page = page.replace(k, subs[k])
    return page


def main(argv):
    args = [a for a in argv[1:] if a != "--draft"]
    validate.DRAFT[0] = "--draft" in argv
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    src = args[0]
    out = None
    if "-o" in args:
        i = args.index("-o")
        out = args[i + 1] if i + 1 < len(args) else None
    if src == "--examples":
        home = pathlib.Path(out) if out else ROOT / "examples"
        home.mkdir(parents=True, exist_ok=True)
        return max(build(str(p), str(home / (p.stem + ".html"))) for p in sorted((ROOT / "examples").glob("*.json")))
    if not out:
        out = str(pathlib.Path(src).with_suffix(".html"))
    return build(src, out)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
