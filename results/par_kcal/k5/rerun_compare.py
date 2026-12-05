"""K5: compare the outputs of the held-out scoring with those of a second, identical run (stdlib only).

usage: rerun_compare.py <first output dir> <second output dir> <event.log> <rerun.log> <out txt>
Every file except run.json (it carries the time of the run) is compared byte for byte; the lines of run.json that differ are listed;
the independent checks' verdict lines of the two runner logs are copied.  Exit status 1 when a file differs.
"""
import hashlib
import os
import sys


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def verdict(log):
    for line in open(log, encoding="utf-8"):
        if line.startswith("independent check of"):
            return line.split(": ", 1)[1].strip() if ": " in line else line.strip()
    return "(no independent-check line found)"


def main(argv):
    a, b, log_a, log_b, out = argv
    names_a = sorted(n for n in os.listdir(a) if n != "SHA256SUMS.txt")
    names_b = sorted(os.listdir(b))
    lines = [
        "K5 rerun comparison. Second identical run of scripts/par_kcal_heldout.sh (same freeze commit 56eeedee718c75472399f06c924d99bd8ba6fe8d,"
        " same two input files, same checkout) into a scratch directory outside the repository;"
        " every file except run.json compared byte for byte.",
        "first run: results/par_kcal/heldout/ ; second run: /home/nate/data/foodseg_par/kcal/k5/rerun/",
    ]
    bad = 0
    if names_a != names_b:
        lines.append("FILE LISTS DIFFER: first %s ; second %s" % (names_a, names_b))
        bad += 1
    for n in names_a:
        pa, pb = os.path.join(a, n), os.path.join(b, n)
        if n == "run.json":
            la = open(pa, encoding="utf-8").read().splitlines()
            lb = open(pb, encoding="utf-8").read().splitlines()
            diff = []
            if len(la) != len(lb):
                diff.append("different number of lines: %d and %d" % (len(la), len(lb)))
            else:
                for x, y in zip(la, lb):
                    if x != y:
                        diff.append("first:  " + x.strip())
                        diff.append("second: " + y.strip())
            lines.append("run.json: not compared as a whole (it carries the time of the run); %d line(s) differ" % (len([d for d in diff if d.startswith("first")])))
            lines.extend("    " + d for d in diff)
            continue
        if not os.path.exists(pb):
            lines.append("%s: MISSING in the second run" % n)
            bad += 1
        elif open(pa, "rb").read() == open(pb, "rb").read():
            lines.append("%s: byte-identical, sha256 %s" % (n, sha(pa)))
        else:
            lines.append("%s: DIFFERENT (sha256 %s and %s)" % (n, sha(pa), sha(pb)))
            bad += 1
    lines.append("files in the first run (without SHA256SUMS.txt): %d; files in the second run: %d" % (len(names_a), len(names_b)))
    lines.append("independent check of the first run (%s): %s" % (os.path.basename(log_a), verdict(log_a)))
    lines.append("independent check of the second run (%s): %s" % (os.path.basename(log_b), verdict(log_b)))
    lines.append("RESULT: " + ("all files except run.json are byte-identical" if bad == 0 else "%d difference(s)" % bad))
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
