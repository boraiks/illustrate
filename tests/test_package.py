"""Check what the skill is packed with: the files of the ZIP from GitHub, the version, and the gallery of the README.

    py tests/test_package.py        (python elsewhere)

The files are found by reading .gitattributes (export-ignore) and .gitignore; git itself is not needed. Exit code 1 if a check fails.
Standard library only.
"""
import fnmatch
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOST = 150        # files in the ZIP
SITE_ONLY = {"brain", "hand-drill", "kidney", "knee", "liver", "lock", "music-box", "skin", "spine", "stomach"}        # pages without a subject file in examples/


def text(name):
    return (ROOT / name).read_text(encoding="utf-8")


def rules():
    """the patterns of what stays out of the ZIP: ignored by git, or marked export-ignore"""
    ignored = [l.strip() for l in text(".gitignore").splitlines() if l.strip() and not l.startswith("#")]
    marked = [l.split()[0] for l in text(".gitattributes").splitlines() if "export-ignore" in l.split()[1:] and not l.startswith("#")]
    for p in ignored + marked:
        if p.startswith("!") or "**" in p:
            raise SystemExit("ERROR: this test does not read the pattern %r; teach it to" % p)
    return ignored + marked


def fits(path, is_dir, pattern):
    """whether a pattern names this path (written from the root of the repository, with /)"""
    if pattern.endswith("/") and not is_dir:
        return False
    p = pattern.rstrip("/")
    if "/" not in p:        # a bare name counts in every folder
        return fnmatch.fnmatchcase(path.rsplit("/", 1)[-1], p)
    P, Q = p.lstrip("/").split("/"), path.split("/")
    return len(P) == len(Q) and all(fnmatch.fnmatchcase(q, x) for q, x in zip(Q, P))


def packed():
    """the files of the ZIP, as paths from the root of the repository"""
    R, out = rules(), []

    def walk(folder):
        for f in sorted(folder.iterdir()):
            path = f.relative_to(ROOT).as_posix()
            if path == ".git" or any(fits(path, f.is_dir(), r) for r in R):
                continue
            if f.is_dir():
                walk(f)
            else:
                out.append(path)
    walk(ROOT)
    return out


def main():
    failed = 0

    def say(ok, what):
        nonlocal failed
        failed += not ok
        print("%s %s" % ("ok  " if ok else "FAIL", what))

    files = packed()
    say(len(files) <= MOST, "the ZIP holds %d files, at most %d" % (len(files), MOST))
    say({"SKILL.md", "README.md", "LICENSE", "CHANGELOG.md", "scripts/build.py"} <= set(files), "the ZIP holds the skill, its licence and its changelog")
    say(not [f for f in files if f.startswith(("tests/", ".github/"))], "the ZIP holds no tests and no workflow")

    newest = re.search(r"^## (\d+\.\d+\.\d+) - \d{4}-\d\d-\d\d$", text("CHANGELOG.md"), re.M)
    say(bool(newest), "the newest entry of CHANGELOG.md has a version and a date")
    head = text("SKILL.md").split("---\n")[1]
    version = re.search(r"^\s*version:\s*\"?([^\"\s]+)\"?\s*$", head, re.M)
    if version:
        say(bool(newest) and version.group(1) == newest.group(1), "SKILL.md and CHANGELOG.md name the same version (%s)" % version.group(1))
    else:
        print("--   SKILL.md names no version, so there is none to compare")

    names = sorted(set(re.findall(r"/examples/([a-z0-9-]+)\.html", text("README.md"))))
    lost = [n for n in names if n not in SITE_ONLY and not (ROOT / "examples" / (n + ".json")).is_file()]
    say(bool(names) and not lost, "each of the %d pages in the README's gallery has a subject file or stands on the site only%s" % (len(names), ": not " + ", ".join(lost) if lost else ""))

    print("all checks pass" if not failed else "%d checks failed" % failed)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
