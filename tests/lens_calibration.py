"""The close-up gate against close-ups a person has judged.

tests/fixtures/calib holds, for every lens of every example and of every outside test's page (as the tester built it
and as the build makes it now), the subject file, the built page's data and a label: 1 when a stranger reads the
close-up at a glance, 0 when not. The gate's verdict on each close-up (lens.judge) must agree with the label.

    py tests/lens_calibration.py            the agreement, and every close-up the gate gets wrong
    py tests/lens_calibration.py --table    every close-up with its measures
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))

import lens as LN  # noqa: E402
import outline as OL  # noqa: E402

CAL = HERE / "fixtures" / "calib"


def run(table=False):
    index = json.loads((CAL / "labels.json").read_text(encoding="utf-8"))
    agree = n = 0
    wrong = []
    for page in index:
        src = json.loads((CAL / (page["name"] + ".src.json")).read_text(encoding="utf-8"))
        built = json.loads((CAL / (page["name"] + ".built.json")).read_text(encoding="utf-8"))
        OL.set_orientation(built)
        verdicts = LN.judge(src, built)
        for i, (lab, (reasons, m)) in enumerate(zip(page["labels"], verdicts)):
            ok = not reasons
            n += 1
            if ok == bool(lab):
                agree += 1
            else:
                wrong.append("%s step %d: labelled %s, the gate says %s" % (page["name"], i + 1, "readable" if lab else "unreadable",
                                                                              "readable" if ok else "unreadable (%s)" % reasons[0][1]))
            if table:
                print("%-20s %d  label %d  gate %d  %s  %s" % (page["name"], i + 1, lab, ok, " ".join("%s=%.2f" % (k, m[k]) for k in ("share", "unob", "crop", "parts", "depth", "detail", "caps") if k in m),
                                                         [r[0] for r in reasons]))
    return agree, n, wrong


if __name__ == "__main__":
    a, n, wrong = run("--table" in sys.argv)
    print("the gate agrees with the labels on %d of %d close-ups" % (a, n))
    for w in wrong:
        print("  " + w)
    sys.exit(0 if a == n else 1)
