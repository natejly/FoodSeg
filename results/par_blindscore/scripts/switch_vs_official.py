"""For every alternative reading (a named switch) run the scorer on a row directory and compare with the official summary:
which quantities of the official summary does the alternative reading NOT reproduce?  (evidence for which reading the
official scorer uses; a reading that changes nothing on these rows cannot be decided by them).

usage (from the work directory):
  DEV (default):  python results/par_blindscore/scripts/switch_vs_official.py [scratch dir]
  validation:     python results/par_blindscore/scripts/switch_vs_official.py <scratch dir> --rows <val rows dir> \
                      --official <summary.json> --mc results/par_blindscore/val/mc_spread.json --set-name VAL
writes <scratch>/switch_vs_official.md (the table of results/par_blindscore/<set>/switch_vs_official.md).
"""
import argparse
import contextlib
import io
import json
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "pipeline", "eval"))
import par_blindscore as pb  # noqa: E402
import par_blindscore_compare as pc  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("out", nargs="?", default="/tmp/par_blindscore_switch_vs_official")
ap.add_argument("--rows", default=REPO + "/results/frozen/dev")
ap.add_argument("--official", default=None, help="official summary.json (default: <rows>/summary.json)")
ap.add_argument("--mc", default=REPO + "/results/par_blindscore/dev/mc_spread.json")
ap.add_argument("--set-name", default="DEV")
a = ap.parse_args()

rows, out = a.rows, a.out
os.makedirs(out, exist_ok=True)
with open(a.official or (rows + "/summary.json")) as fh:
    off = json.load(fh)
with open(a.mc) as fh:
    mc = json.load(fh)
extra = pc.c9_records(rows, 0, 10000)
ALTS = [
    ("default (reference)", []),
    ("A16 --tie-tolerance 1e-9", ["--tie-tolerance", "1e-9"]),
    ("A28 --s4-unknown exclude", ["--s4-unknown", "exclude"]),
    ("A04 --rnri-basis scenes", ["--rnri-basis", "scenes"]),
    ("A01 --missed-share-basis items", ["--missed-share-basis", "items"]),
    ("A03 --pct-method lower", ["--pct-method", "lower"]),
    ("A03 --pct-method higher", ["--pct-method", "higher"]),
    ("A03 --pct-method nearest", ["--pct-method", "nearest"]),
    ("A03 --pct-method midpoint", ["--pct-method", "midpoint"]),
    ("A05 --name-norm collapse", ["--name-norm", "collapse"]),
    ("A05 --exact-source published", ["--exact-source", "published"]),
    ("A06 --label-precedence not_supported", ["--label-precedence", "not_supported"]),
    ("A09 --found-only-clusters nonempty", ["--found-only-clusters", "nonempty"]),
    ("A10 --item-kcal-scope kcal_pop", ["--item-kcal-scope", "kcal_pop"]),
    ("A11 --mass-suspect-source items", ["--mass-suspect-source", "items"]),
    ("A23 --item-values published", ["--item-values", "published"]),
    ("A25 --subset-clusters all_scenes", ["--subset-clusters", "all_scenes"]),
]
lines = ["| alternative reading (switch) | EXACT | MC | DIFFERENT | quantities of the official summary that the alternative does not reproduce |", "|---|---|---|---|---|"]
for k, (name, extra_args) in enumerate(ALTS):
    d = f"{out}/{k:02d}"
    with contextlib.redirect_stdout(io.StringIO()):
        rc = pb.main(["--rows", rows, "--out", d] + extra_args)
    assert rc == 0, (name, rc)
    with open(d + "/blind.json") as fh:
        blind = json.load(fh)
    c = pc.run_compare(off, blind, mc["spread"], extra)
    cnt = {}
    for r in c.rows:
        cnt[r[4]] = cnt.get(r[4], 0) + 1
    diff = [r[0] for r in c.rows if r[4] == "DIFFERENT"]
    shown = ", ".join(diff[:6]) + (f", ... ({len(diff)} in all)" if len(diff) > 6 else "")
    lines.append(f"| {name} | {cnt.get('EXACT', 0)} | {cnt.get('MC', 0)} | {cnt.get('DIFFERENT', 0)} | "
                 f"{shown or 'none (' + a.set_name + ' cannot decide this reading)'} |")
    print(lines[-1][:200], flush=True)
with open(os.path.join(out, "switch_vs_official.md"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
