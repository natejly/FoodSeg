"""DEV report of the pre-registered posefix arms: harness score (per-item strict / per-name / per-scan medians, scene-clustered CIs, paired vs B and the ceilings, gap closed, pose / depth error) plus
runtime including the cached component seconds of combinations and the number of scenes an arm refused.

    python -m eval.posefix_arm_report --runs ROOT --arms a_icp,b_pg,... --gtinfo F --scenes LIST --stored STORED --out DIR [--extra LABEL=DIR[:RUNG[:VAR]] ...] [--boot N]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def run_extras(root: Path, arm: str, scenes: list[str]) -> dict:
    secs, ref, n = [], 0, 0
    for sc in scenes:
        f = Path(root) / arm / "B" / "segbench" / f"{sc}.json"
        if not f.exists():
            continue
        j = json.loads(f.read_text())
        if "error" in j:
            continue
        info = j.get("arm_info") or {}
        comp = info.get("components") or {}
        add = 0.0
        refused = bool(info.get("refused"))
        for k in ("pose", "bias"):
            c = comp.get(k)
            if c:
                if c.get("cached"):
                    add += float(c.get("seconds", 0.0))
                refused = refused or bool(c.get("refused"))
        secs.append(float(j.get("total_seconds", 0.0)) + add)
        ref += refused
        n += 1
    return {"runtime_incl_components_s": float(np.median(secs)) if secs else float("nan"), "refused": ref, "n": n}


def main(argv=None):
    from eval import posefix_harness as H
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True); ap.add_argument("--arms", required=True); ap.add_argument("--gtinfo", type=Path, required=True)
    ap.add_argument("--scenes", type=Path, required=True); ap.add_argument("--stored", default=None); ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--extra", action="append", default=[]); ap.add_argument("--boot", type=int, default=5000); ap.add_argument("--title", default="posefix arms, DEV")
    ap.add_argument("--extra-stored", action="append", default=[], help="LABEL=DIR[:RUNG[:VAR]] reference runs (e.g. P from the stored runs)")
    a = ap.parse_args(argv)
    gtinfo = json.loads(a.gtinfo.read_text())
    scenes = [(s, Path(d).name) for s, d in (ln.split("\t") for ln in a.scenes.read_text().splitlines() if ln.strip())]
    arms = {k: str(a.runs / k) for k in a.arms.split(",")}
    arms.update(dict(sp.split("=", 1) for sp in a.extra + a.extra_stored))
    res = H.score(arms, scenes, gtinfo, a.stored, a.boot)
    names = [sc for _, sc in scenes]
    for k in arms:
        if (a.runs / k).exists():
            res["arms"][k].update(run_extras(a.runs, k, names))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "report.json").write_text(json.dumps(res, default=float, indent=1))
    md = H.render_md(res, a.title)
    md += "\n## Runtime (median s per scene, arm + volume run + cached component seconds of combinations) and refused scenes\n\n| arm | runtime s | refused scenes | scenes |\n|---|---|---|---|\n"
    for k, r in res["arms"].items():
        if "refused" in r:
            md += f"| {k} | {r['runtime_incl_components_s']:.0f} | {r['refused']} | {r['n']} |\n"
    (a.out / "report.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
