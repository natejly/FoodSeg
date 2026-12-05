#!/usr/bin/env python3
"""MAIN/valrep: independent recomputation of the volume rows of results/valrep/consensus/consensus.json (docs/VAL_REPEAT.md section 10).

    python3 scripts/valrep_consensus_check.py          (from anywhere; exit 0 = every number agrees to 1e-9, 1 = a disagreement)

It reads the RAW row files (results/frozen/val for capture 1, results/valrep/pipe/rep{2,3}[_m]/score_rows for captures 2 and 3) and the list val_plates_3valid.txt, takes the middle value of the three `V_hat` of an
item with np.sort (not np.median), the mean with np.mean, and computes the errors and the single-capture / consensus medians, the signed medians, the shares improved / worse / tied, the correlations and the between-capture spreads
by its own code.  It does NOT import `eval.valrep_consensus`; the only shared code is the scorer's `eval.frozen_score.boot1` / `boot2` (the bootstrap of the rule, imported unchanged by both).  Compared with consensus.json: 23 numbers
per row (FROZEN1 and CAP, automatic order and family M), volume, the 92 three-capture scenes.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT))
from eval import frozen_score as FS  # noqa: E402

R = ROOT / "results"


def rows(p, arm):
    d = {}
    for r in csv.DictReader(open(p)):
        if r["arm"] == arm:
            d[(r["scene"], int(r["gid"]))] = (float(r["V_g"]), float(r["V_hat"]))
    return d


def main() -> int:
    s3 = {ln.split()[0] for ln in open(R / "valrep" / "val_plates_3valid.txt") if ln.strip()}
    sources = (("auto", R / "frozen/val/rows_items.csv", R / "valrep/pipe/rep2/score_rows/rows_items.csv", R / "valrep/pipe/rep3/score_rows/rows_items.csv"),
               ("M", R / "frozen/val/famm/m_rows/rows_items.csv", R / "valrep/pipe/rep2_m/score_rows/rows_items.csv", R / "valrep/pipe/rep3_m/score_rows/rows_items.csv"))
    J = json.load(open(R / "valrep/consensus/consensus.json"))["results"]["rows"]
    bad = 0
    for fam, ex, r2, r3 in sources:
        for arm in ("FROZEN1", "CAP"):
            a, b, c = rows(ex, arm), rows(r2, arm), rows(r3, arm)
            keys = sorted(k for k in a if k[0] in s3)
            assert len(keys) == 366 and all(k in b and k in c for k in keys)
            assert all(a[k][0] == b[k][0] == c[k][0] for k in keys)                         # the truth is identical in the three captures
            vg = np.array([a[k][0] for k in keys])
            V = np.array([[a[k][1], b[k][1], c[k][1]] for k in keys])
            lab = np.array([k[0] for k in keys], object)

            def ape(v):
                return 100 * np.abs(v / vg - 1)
            cons = np.sort(V, axis=1)[:, 1]                                                  # the middle value
            e1, ec, em = ape(V[:, 0]), ape(cons), ape(V.mean(axis=1))
            sd = 100 * V.std(axis=1, ddof=1) / vg
            o_b1c, o_b2, o_b2m = FS.boot1(ec, lab, np.median, 10000), FS.boot2(ec, e1, lab, np.median, 10000), FS.boot2(em, e1, lab, np.median, 10000)
            v = J[f"{fam}/{arm}"]["vol"]
            m = v["variants"]["med3"]
            mine = {"consensus median APE": float(np.median(ec)), "existing median APE": float(np.median(e1)), "consensus lo": o_b1c[1], "consensus hi": o_b1c[2],
                    "difference": o_b2["point"], "difference lo": o_b2["lo"], "difference hi": o_b2["hi"], "difference p": o_b2["p"],
                    "mean-of-three median APE": float(np.median(em)), "mean-of-three difference": o_b2m["point"], "sd median": float(np.median(sd)), "sd pooled rms": float(np.sqrt(np.mean(sd ** 2))),
                    "signed median existing": float(np.median(100 * (V[:, 0] / vg - 1))), "signed median consensus": float(np.median(100 * (cons / vg - 1))),
                    "n improved": int((ec < e1).sum()), "n worse": int((ec > e1).sum()), "n tied": int((ec == e1).sum())}
            mine.update({f"single capture {i + 1} median APE": float(np.median(ape(V[:, i]))) for i in range(3)})
            mine.update({f"pearson r({i + 1},{j + 1})": float(np.corrcoef(100 * (V[:, i] / vg - 1), 100 * (V[:, j] / vg - 1))[0, 1]) for i, j in ((0, 1), (0, 2), (1, 2))})
            theirs = {"consensus median APE": m["cons"]["point"], "existing median APE": m["base"]["point"], "consensus lo": m["cons"]["lo"], "consensus hi": m["cons"]["hi"],
                      "difference": m["paired"]["point"], "difference lo": m["paired"]["lo"], "difference hi": m["paired"]["hi"], "difference p": m["p"],
                      "mean-of-three median APE": v["variants"]["mean3"]["cons"]["point"], "mean-of-three difference": v["variants"]["mean3"]["paired"]["point"],
                      "sd median": v["spread_S3"]["all_items"]["sd_pct_median"], "sd pooled rms": v["spread_S3"]["all_items"]["sd_pct_rms"],
                      "signed median existing": v["single_S3"]["1"]["signed_median"], "signed median consensus": m["cons_signed_median"],
                      "n improved": m["n_improved"], "n worse": m["n_worse"], "n tied": m["n_tied"]}
            theirs.update({f"single capture {i + 1} median APE": v["single_S3"][str(i + 1)]["ape"]["point"] for i in range(3)})
            theirs.update({f"pearson r({i + 1},{j + 1})": v["correlation_S3"][f"{i + 1}-{j + 1}"]["pearson"] for i, j in ((0, 1), (0, 2), (1, 2))})
            assert set(mine) == set(theirs)
            mx = max(abs(mine[k] - theirs[k]) for k in mine)
            bad += mx > 1e-9
            print(f"{fam}/{arm:8s} {len(mine)} numbers compared with consensus.json, max abs difference {mx:.1e}")
    print("ALL AGREE" if not bad else "DISAGREEMENT")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
