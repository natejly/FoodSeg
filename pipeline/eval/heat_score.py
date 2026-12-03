"""Scoring of the heatmap arms against the baseline, reusing eval.volseg_score (per-name APE, scene-clustered bootstrap, paired deltas).

An *arm* here = {scene: rec}, rec = {"names": {name: [gt_ml, est_ml]}, "tot": [gt_ml, est_ml], "unassigned": ml, "feats": {name: {...}}}.  Sources:
  from_runs   a volseg run directory (H0, G0, H3: run_meal JSONs scored with volseg_score.scene_arm, owner-named or the pipeline's own item names),
  from_alloc  an H2 allocation (eval.heat_volume.scene_alloc): per-name expected volume.
GT per-name volume = sum of the scored GT items of the name (gtinfo.json of eval.volseg_gtinfo); a name's stratum from the GT contact components
(items within 4 mm, scored items only): touch_diff (touches an item of ANOTHER name), touch_same (touches only same-name items), isolated.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from eval import volseg_score as VS


def norm(s) -> str:
    return str(s).lower().strip()


def gt_names(gi: dict) -> tuple[dict, dict]:
    """{name: gt volume}, {name: meta} for one gtinfo scene entry (scored items)."""
    its = [x for x in gi["items"].values() if x["scored"]]
    vol: dict = defaultdict(float)
    for x in its:
        vol[norm(x["name"])] += float(x["vol"])
    comp: dict = defaultdict(list)
    for x in its:
        comp[x["comp"]].append(norm(x["name"]))
    meta = {}
    for n in vol:
        mine = [x for x in its if norm(x["name"]) == n]
        td = any(any(m != n for m in comp[x["comp"]]) for x in mine)
        ts = (not td) and any(len(comp[x["comp"]]) >= 2 for x in mine)
        meta[n] = {"dup": len(mine) >= 2, "touch": "touch_diff" if td else "touch_same" if ts else "isolated", "n_items": len(mine)}
    return dict(vol), meta


def from_runs(root: Path, tag: str, rung: str, var: str, scenes: list[tuple[str, str]], gtinfo: dict, names_key: str = "namesP") -> dict:
    arm = VS.load_arm(root, f"{tag}:{rung}:{var}", scenes, gtinfo)
    out = {}
    for sc, d in arm["scenes"].items():
        out[sc] = {"names": d[names_key], "tot": d["tot"], "unassigned": d["unassigned"], "gt": d["gt"], "feats": {}}
    return out


def from_alloc(allocs: dict[str, dict | None], gtinfo_by_scene: dict) -> dict:
    out = {}
    for sc, a in allocs.items():
        if a is None:
            continue
        gv, _ = gt_names(gtinfo_by_scene[sc])
        names = {n: [gv[n], a["est"].get(n, 0.0)] for n in gv}
        out[sc] = {"names": names, "tot": [sum(gv.values()), a["tot"]],
                   "unassigned": a.get("unassigned", 0.0), "feats": a.get("feats", {}), "gt": {}}
    return out


def name_units(arm: dict, scenes: list[str], gmeta: dict, filt=None, signed: bool = False) -> dict[str, np.ndarray]:
    """Per-scene arrays of per-name APE (%) (signed: est / gt - 1), names sorted; filt(meta) selects names."""
    out = {}
    for sc in scenes:
        if sc not in arm:
            continue
        v = [(n, t) for n, t in sorted(arm[sc]["names"].items()) if t[0] > 0 and (filt is None or filt(gmeta[sc][n]))]
        e = np.array([(t[1] / t[0] - 1) * 100 for n, t in v])
        out[sc] = e if signed else np.abs(e)
    return out


def scan_units(arm: dict, scenes: list[str], signed: bool = False) -> dict[str, np.ndarray]:
    out = {}
    for sc in scenes:
        if sc in arm and arm[sc]["tot"][0] > 0:
            e = np.array([(arm[sc]["tot"][1] / arm[sc]["tot"][0] - 1) * 100])
            out[sc] = e if signed else np.abs(e)
    return out


def misalloc(arm: dict, scenes: list[str], rescale: bool = False) -> dict[str, np.ndarray]:
    """Energy-relevant view per scene: sum_k |est_k - gt_k| / (2 sum gt) = volume that sits with the wrong food, as a fraction of the plate volume.
    rescale: est first rescaled to the GT total (pure allocation, total error removed).  Unassigned est volume counts as wrong."""
    out = {}
    for sc in scenes:
        if sc not in arm:
            continue
        nm = arm[sc]["names"]
        gt = np.array([t[0] for t in nm.values()])
        est = np.array([t[1] for t in nm.values()])
        if rescale and est.sum() > 0:
            est = est * gt.sum() / est.sum()
        out[sc] = np.array([(np.abs(est - gt).sum() + (0 if rescale else arm[sc].get("unassigned", 0.0))) / (2 * gt.sum())]) * 100
    return out


def summarize(U: dict, scenes: list[str], B: int, fn=np.median) -> str:
    st = VS.boot_stat(U, [s for s in scenes if s in U], B, fn=fn)
    return VS.fmt(st)


def delta(Ua: dict, Ub: dict, scenes: list[str], B: int) -> str:
    return VS.fmt(VS.paired(Ua, Ub, scenes, B))


def pooled_median(U: dict, scenes: list[str]) -> float:
    a = [U[s] for s in scenes if s in U and len(U[s])]
    return float(np.median(np.concatenate(a))) if a else float("nan")


def loso(unit_by_cfg: dict[str, dict[str, np.ndarray]], scenes: list[str]) -> tuple[dict[str, np.ndarray], dict[str, str]]:
    """Leave-one-scene-out selection: for every scene take the config whose pooled median over the OTHER scenes is lowest; returns that scene's units under it."""
    out, pick = {}, {}
    for s in scenes:
        rest = [x for x in scenes if x != s]
        best = min(unit_by_cfg, key=lambda c: pooled_median(unit_by_cfg[c], rest))
        pick[s] = best
        if s in unit_by_cfg[best]:
            out[s] = unit_by_cfg[best][s]
    return out, pick


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    from scipy.stats import spearmanr
    if len(x) < 4:
        return float("nan")
    return float(spearmanr(x, y)[0])
