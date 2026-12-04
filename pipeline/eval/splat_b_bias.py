"""splatfuse stage B: SIGNED volume bias next to every APE of the stage B table (rule of docs/SPLAT_FUSION.md section 6; `sp2_report` / `volseg_score` print the APE and only some of the signed biases).

    python -m eval.splat_b_bias --list LIST --gtinfo GT --manifest MAN --frozen FROZEN --b $S/splat/b --sp2 $S/sp2 --out OUT.json [--tags P0,S24,N13,N3] [--boot 2000]

Same inputs and same scenes as `scripts/bouchet/splat_b_score.sbatch`; no new arm, nothing tuned.  Per arm, median signed error (est / gt - 1, %) with a scene-clustered 95 % CI, and the paired difference to P0 (same units):
  item (strict) / name (owner-named) / nameP (pipeline's own item names) / scan  from the volume run JSONs (`volseg_score.units(signed=True)`, runs root `<b>/vol_runs`),
  per-name and per-scan volume with the pipeline's own names (own) and the frozen A1 assignment (A1)  from `heat_name.evaluate` (`names` = {name: [gt_ml, est_ml]}, `tot`).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import heat_name as N
from eval import sp2_names as SN
from eval import volseg_score as V


def name_units(field: Path, runs: Path, lines, gi, man, cfg) -> dict:
    out = {k: {"name": {}, "scan": {}} for k in ("own", "A1")}
    for sset, d in lines:
        sc = Path(d).name
        try:
            sd = N.load_scene(field, runs, sc, sset, gi, man, None)
        except FileNotFoundError:
            sd = None
        if sd is None or not sd.items:
            continue
        ev = SN.evaluate_scene(sd, cfg)
        for k in ("own", "A1"):
            e = ev[k]
            out[k]["name"][sc] = np.array([(t[1] / t[0] - 1) * 100 for n, t in sorted(e["names"].items()) if t[0] > 0])
            out[k]["scan"][sc] = np.array([(e["tot"][1] / e["tot"][0] - 1) * 100]) if e["tot"][0] > 0 else np.zeros(0)
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--gtinfo", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--frozen", type=Path, required=True)
    ap.add_argument("--b", type=Path, required=True)
    ap.add_argument("--sp2", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tags", default="P0,S24,N13,N3")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    tags = a.tags.split(",")
    gi, man, cfg = json.loads(a.gtinfo.read_text()), json.loads(a.manifest.read_text())["scenes"], json.loads(a.frozen.read_text())["A1"]
    lines = [ln.split("\t")[:2] for ln in a.list.read_text().splitlines() if ln.strip()]
    scenes = [(s, Path(d).name) for s, d in lines]
    # volume run JSONs
    arms = {t: V.load_arm(a.b / "vol_runs", f"{t}:B:raw", scenes, gi) for t in tags}
    common = sorted(set.intersection(*[set(x["scenes"]) for x in arms.values()]))
    sub = {t: {"scenes": {s: v for s, v in x["scenes"].items() if s in common}} for t, x in arms.items()}
    per: dict = {t: {kind: V.units(sub[t], kind, signed=True) for kind in ("item", "name", "nameP", "scan")} for t in tags}
    # per-name / per-scan with the pipeline's own names and the A1 assignment
    for t in tags:
        field = a.b / "field" / "S24" if t == "S24" else a.sp2 / "field" / "P0"
        runs = a.sp2 / "out" / "P0" / "B" / "segbench" if t == "P0" else (a.b / "out" / "S24" / "B" / "segbench" if t == "S24" else a.b / "fixed" / t)
        nu = name_units(field, runs, lines, gi, man, cfg)
        for k in ("own", "A1"):
            per[t][f"{k}_name"], per[t][f"{k}_scan"] = nu[k]["name"], nu[k]["scan"]
    res = {"n_common_volume_scenes": len(common), "arms": {}}
    kinds = ["item", "name", "nameP", "scan", "own_name", "own_scan", "A1_name", "A1_scan"]
    for t in tags:
        r = {}
        for kind in kinds:
            sc = [s for s in common if s in per[t][kind]]
            r[kind] = V.boot_stat(per[t][kind], sc, a.boot)
            sc2 = [s for s in sc if s in per["P0"][kind]]
            r["d_" + kind] = None if t == "P0" else V.paired(per[t][kind], per["P0"][kind], sc2, a.boot)
        res["arms"][t] = r
    a.out.write_text(json.dumps(res, default=float))
    f = lambda x: "n/a" if x is None or x[3] == 0 else f"{x[0]:+.1f} [{x[1]:+.1f}, {x[2]:+.1f}] (n={x[3]})"          # noqa: E731
    L = [f"Stage B signed volume bias, median est/gt - 1 in % [scene-clustered 95 % CI] (n units); d = paired difference to P0 in points; {len(common)} scenes", "",
         "| arm | " + " | ".join(f"{k} | d {k}" for k in kinds) + " |", "|---|" + "---|---|" * len(kinds)]
    for t in tags:
        L.append(f"| {t} | " + " | ".join(f"{f(res['arms'][t][k])} | {'ref' if t == 'P0' else f(res['arms'][t]['d_' + k])}" for k in kinds) + " |")
    a.out.with_suffix(".md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
