"""Paired (per scored GT item) strict-metric comparison of run variants vs the first, scene-clustered bootstrap (eval.synthstack_report.boot).

    python -m eval.samprompt_strict_paired --runs ROOT --ov OVROOT --variants default,fs,... --sets gtrain,gval,v3train,v3val

Per scored GT item (key scene, gid; identical in every variant):  strict = eval.honest_metric rule (one GT item per kept item, best point overlap; absorbed / dropped = 100 %);
group = APE of the item's kept item against the SUM of the GT volumes it owns (cancellation allowed), unowned = 100 %.  Prints median APE and diff vs the first variant [95 % CI].
"""
import argparse
import json
from pathlib import Path

import numpy as np

from eval.honest_metric import ape, scene_rows
from eval.samlift_report import check_sets, load
from eval.synthstack_report import boot


def per_item(runs: dict, ovroot: Path, v: str, require_source: bool = False, require_ov: bool = False) -> dict:
    out = {}
    for scn, j in runs.items():
        s_, f_ = scn.split(":", 1)
        p = ovroot / v / s_ / f"{f_}.json"
        if require_ov and not p.exists():
            raise ValueError(f"overlap file missing for {scn} ({p}); benchmark scoring needs one per scene")
        ov = {tuple(map(int, k.split(","))): n for k, n in json.loads(p.read_text())["cnt"].items()} if p.exists() else None
        rows, grows = scene_rows(j, scn, ov=ov, require_source=require_source)
        its = {int(k): v_ for k, v_ in j["gt_match"]["items"].items()}
        gape = {g["item"]: float(ape(g["est"], g["gt"])) for g in grows}
        for r in rows:
            gi = next((i for i, it in its.items() if r["gid"] in it.get("gt_ids", []) and i in gape), None)
            out[(scn, r["gid"])] = (100.0 if r["missed"] else float(ape(r["est"], r["vol"])), gape.get(gi, 100.0), r["missed"])
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--ov", type=Path, required=True)
    ap.add_argument("--variants", required=True)
    ap.add_argument("--sets", required=True)
    a = ap.parse_args(argv)
    check_sets(a.sets.split(","))
    vs = a.variants.split(",")
    data = {v: per_item(load(a.runs, v, a.sets.split(",")), a.ov, v) for v in vs}
    keys = sorted(set.intersection(*(set(d) for d in data.values())))
    sc = np.array([k[0] for k in keys], object)
    col = lambda v, c: np.array([data[v][k][c] for k in keys], float)   # noqa: E731
    print(f"{len(keys)} GT items in {len(set(sc))} scenes\n\n| variant | strict median APE | strict vs {vs[0]} [95% CI] | group-sum median APE | group-sum vs {vs[0]} [95% CI] | % GT missed |\n|---|---|---|---|---|---|")
    for v in vs:
        row = [f"{np.median(col(v, 0)):.1f}"]
        for c in (0, 1):
            if v == vs[0]:
                row.append("-" if c == 0 else f"{np.median(col(v, 1)):.1f}")
            else:
                d, ci = boot(sc, col(v, c), col(vs[0], c))
                row.append(f"{d:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]" if c == 0 else f"{np.median(col(v, 1)):.1f}")
                if c == 0:
                    pass
        # strict vs, group-sum vs
        ds = "-" if v == vs[0] else "%+.1f [%+.1f, %+.1f]" % ((lambda d, ci: (d, *ci))(*boot(sc, col(v, 0), col(vs[0], 0))))
        dg = "-" if v == vs[0] else "%+.1f [%+.1f, %+.1f]" % ((lambda d, ci: (d, *ci))(*boot(sc, col(v, 1), col(vs[0], 1))))
        print(f"| {v} | {np.median(col(v, 0)):.1f} | {ds} | {np.median(col(v, 1)):.1f} | {dg} | {100 * np.mean([data[v][k][2] for k in keys]):.1f} |")


if __name__ == "__main__":
    main()
