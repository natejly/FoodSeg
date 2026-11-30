"""Tables for the plated run_meal error-attribution ladder (numpy only; runs anywhere).

    python -m eval.plated_ladder_report ROOT GT_INFO.json [--ov OVROOT] > LADDER_tables.md

ROOT/{gt,sam}/<rung>/<set>/<scene>.json from eval.plated_ladder_run; GT_INFO = merged output of eval.plated_ladder_gt. Strict per-item APE (eval.honest_metric.scene_rows:
a scored GT item without its own kept item is missed = 100 %). Median APE with scene-clustered bootstrap CI (10000, seed 0); change vs B = paired scene-clustered bootstrap
of the median difference (eval.synthstack_report.boot). `--ov` (SAM arm only): overlap files from eval.samlift_freed (the strict pick of the blob member).
Post-hoc GT oracles on the GT-mask arm (group = GT items whose surface points are within 4 mm, union-find; scored members only):
  +Part  GT partition: the group's estimated total is kept, split in GT proportions        +Tot  GT group total: the group total is set to GT, split in the estimated proportions
  +Part+Tot = exact for every grouped item (what is left is the isolated items).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.honest_metric import boot_median, scene_rows
from eval.synthstack_report import boot

TOUCH: dict = {}
STRATA = ["all", "bowl", "plate", "stacked", "touching", "isolated", "small"]


def load(root: Path, arm: str, rung: str) -> dict:
    out = {}
    for f in sorted((root / arm / rung).glob("*/s*.json")):
        if f.name.endswith(".lift.npz"):
            continue
        j = json.loads(f.read_text())
        if "error" not in j and j.get("gt_match"):
            out[f"{j['set']}:{j['scene']}"] = j
    return out


def rows_of(runs: dict, ov_root: Path | None, rung: str) -> list[dict]:
    rows = []
    for k, j in runs.items():
        ov = None
        if ov_root is not None:
            p = ov_root / rung / j["set"] / f"{j['scene']}.json"
            ov = {tuple(map(int, a.split(","))): n for a, n in json.loads(p.read_text())["cnt"].items()} if p.exists() else None
        rr, _ = scene_rows(j, k, ov=ov)
        rows += rr
    return rows


def oracle(rows: list[dict], info: dict, part: bool, tot: bool) -> list[dict]:
    """GT group oracles (module docstring)."""
    by: dict = {}
    for r in rows:
        g = info[r["scene"]]["items"].get(str(r["gid"]))
        by.setdefault((r["scene"], g["group"] if g else r["gid"]), []).append(r)
    out = []
    for mem in by.values():
        if len(mem) < 2:
            out += [dict(r) for r in mem]
            continue
        e = [0.0 if r["est"] is None else r["est"] for r in mem]
        g = [r["vol"] for r in mem]
        se, sg = sum(e), sum(g)
        for r, ei, gi in zip(mem, e, g):
            r = dict(r)
            if part and tot:
                r["est"] = gi
            elif part:
                r["est"] = se * gi / sg
            elif tot and se > 0:
                r["est"] = sg * ei / se
            out.append(r)
    return out


def strata(rows: list[dict], info: dict, small_ml: float) -> dict[str, list[int]]:
    ix = {s: [] for s in STRATA}
    for n, r in enumerate(rows):
        i = info[r["scene"]]["items"].get(str(r["gid"]))
        if i is None:
            continue
        ix["all"].append(n)
        ix["bowl" if info[r["scene"]]["container"] == "bowl" else "plate"].append(n)
        t = TOUCH.get((r["scene"], r["gid"]), 0.0)                 # rm_match GT touch (as results/robustness/STRATA.md tertiles 0.040 / 0.184)
        if i["stack_frac"] >= 0.10:
            ix["stacked"].append(n)
        if t >= 0.184:
            ix["touching"].append(n)
        if t < 0.040:
            ix["isolated"].append(n)
        if r["vol"] <= small_ml:
            ix["small"].append(n)
    return ix


def apes(rows: list[dict]) -> np.ndarray:
    return np.array([100.0 if r["est"] is None else 100 * abs(r["est"] / r["vol"] - 1) for r in rows])


def table(title: str, cols: dict[str, list[dict]], info: dict, small_ml: float, ref: str) -> str:
    """cols: name -> rows (same GT items, same order). One line per column: median [CI] by stratum, change vs ref."""
    ref_rows = cols[ref]
    ix = strata(ref_rows, info, small_ml)
    sc = np.array([r["scene"] for r in ref_rows], object)
    A = {k: apes(v) for k, v in cols.items()}
    out = [f"### {title}\n", "| rung | n | median APE [95 % CI] | change vs " + ref + " [CI] | % < 10 | " + " | ".join(STRATA[1:]) + " |", "|---|---|---|---|---|" + "---|" * (len(STRATA) - 1)]
    for k, a in A.items():
        m, lo, hi = boot_median(a, sc)
        d = ""
        if k != ref:
            dd, ci = boot(sc, a, A[ref])
            d = f"{dd:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]"
        cells = [f"{np.median(a[ix[s]]):.1f} ({len(ix[s])})" if len(ix[s]) >= 3 else "" for s in STRATA[1:]]
        out.append(f"| {k} | {len(a)} | **{m:.1f}** [{lo:.1f}, {hi:.1f}] | {d} | {100 * (a < 10).mean():.0f} | " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("gt_info", type=Path)
    ap.add_argument("--ov", type=Path)
    ap.add_argument("--arm", default="gt")
    ap.add_argument("--rungs", help="comma list; default: every rung dir of the arm")
    a = ap.parse_args(argv)
    info = json.loads(a.gt_info.read_text())
    rungs = a.rungs.split(",") if a.rungs else sorted(p.name for p in (a.root / a.arm).iterdir() if p.is_dir())
    for j in load(a.root, a.arm, rungs[0]).values():
        for g_ in j["gt_match"]["gt_items"]:
            TOUCH[(f"{j['set']}:{j['scene']}", int(g_["id"]))] = float(g_["touch"])
    R = {r: rows_of(load(a.root, a.arm, r), a.ov, r) for r in rungs}
    keys = None
    for r in rungs:
        k = {(x["scene"], x["gid"]) for x in R[r]}
        keys = k if keys is None else keys & k
    print(f"<!-- arm {a.arm}: {len(keys)} scored GT items scored in every rung ({', '.join(f'{r} {len(R[r])}' for r in rungs)}) -->\n")
    for r in rungs:
        R[r] = sorted((x for x in R[r] if (x["scene"], x["gid"]) in keys), key=lambda x: (x["scene"], x["gid"]))
    allv = np.array([x["vol"] for x in R[rungs[0]]])
    small_ml = float(np.percentile(allv, 100 / 3))
    print(f"small = GT volume <= {small_ml:.1f} mL (lowest tercile of the {len(allv)} scored items); touching = GT touch fraction >= 0.184 (top tertile), isolated = touch < 0.040 (bottom tertile), stacked = footprint share under a neighbour >= 0.10; strata overlap\n")
    g = lambda *n: {k: R[k] for k in n if k in R}                                              # noqa: E731
    if a.arm == "gt":
        post = {}
        for b in ("B", "DPNS"):
            if b in R:
                post[f"{b}+Part"], post[f"{b}+Tot"], post[f"{b}+Part+Tot"] = (oracle(R[b], info, True, False), oracle(R[b], info, False, True), oracle(R[b], info, True, True))
        R.update(post)
        print(table("One input at a time (each on top of B)", g("B", "Bc", "D", "P", "N", "S", "B+Part", "B+Tot", "B+Part+Tot", "Mn", "H0", "E"), info, small_ml, "B"))
        print(table("Cumulative", g("B", "D", "DP", "DPN", "DPNS", "DPNS+Part", "DPNS+Tot", "DPNS+Part+Tot"), info, small_ml, "B"))
        print(table("Leave one out from the all-run-level-oracle point DPNS", g("DPNS", "PNS", "DNS", "DPS", "DPN"), info, small_ml, "DPNS"))
        if all(k in R for k in ("DPN", "DPNS", "B")):
            ex = {}
            for t in (15, 30, 60, 120):                      # shell 0 only where the (shell-on) estimate is small: a non-oracle size gate
                rr = []
                for x, y in zip(R["DPN"], R["DPNS"]):
                    rr.append(dict(y) if (x["est"] is not None and x["est"] <= t) else dict(x))
                ex[f"DPN, shell 0 where est <= {t} mL"] = rr
            print(table("Shell 0 only for small items (size gate on the estimate, no GT)", {"DPN": R["DPN"], "DPNS": R["DPNS"], **ex}, info, small_ml, "DPN"))
    else:
        print(table("SAM 3 masks (C1: single food item, merge none)", R, info, small_ml, "B"))


if __name__ == "__main__":
    main()
