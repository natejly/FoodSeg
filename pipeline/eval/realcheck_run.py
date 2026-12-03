"""realcheck step 2/3: the shipped run_meal on the REAL phone scans, full frame set and evenly spaced frame subsets (label-free precision, weighed items as the only truth).

    python -m eval.realcheck_run run --scans DIR [DIR ...] --masks-from RESULT_ROOT --out OUT --tag TAG [--n 12,24,48,96,all] [--phases 4] [--kw JSON] [--dish-arm NAME] [--ckpt CKPT]
                                     [--shard i --nshards n]
    python -m eval.realcheck_run list --scans DIR ... [--n ...] [--phases 4]

Inputs per real scan: the scan dir (rgb / depth / conf / frames.jsonl, never modified: a work copy of symlinks is made) and the stored SAM 3 masks of the original run
(`geom_real/masks/<scan>`, per-frame label PNGs + instances.json).  The stored instances are all named "fruit" (the SAM prompt); the work copy rewrites instances.json with the
oracle names of the meal (the weighed items: kiwi, sweet potato; map from NAMES below, id -> name read from the stored run_meal result) so merge-by-name behaves as in the stored run.
Frame subsets: n frames evenly spaced over the N valid frames, phase p of P shifts the grid by p/P of a step (positions floor((k + p/P) N / n)), so the within-scan spread over phases is a
precision estimate of the subset itself; n = all is the single full run.  Masks of unused frames stay in the work copy and are ignored (labels are looked up by frame index).
Per run the JSON keeps every item (volume_ml = after the learned correction when --ckpt is given and >= 2 items, volume_pipeline_ml = before), the support / plane / pose-refine info,
and timings.  Output OUT/<tag>/<scan>__n<n>_p<p>.json (existing files are skipped: resumable).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

import numpy as np

# ids of the stored mask labels -> oracle names (read from the stored results/real_meals/<scan>/result.json: items id -> name, lift.merged_ids sends 3 -> 2)
NAMES = {
    "20261017_212836_scan": {"1": "kiwi", "2": "sweet potato", "3": "sweet potato"},
    "20261017_213105_scan": {"1": "sweet potato", "2": "kiwi"},
}


VARIANTS = {"norefine": {"pose_refine": False}, "nosl": {"support_local": False}, "noup": {"up_hint": None},
            "maskev": {"support_local": True, "halo_fix": True, "mask_carve": True}, "legacy": {"carve_legacy": True}}


def subset_positions(N: int, n: int | None, phase: int, phases: int) -> list[int]:
    if n is None or n >= N:
        return list(range(N))
    pos = np.floor((np.arange(n) + phase / max(phases, 1)) * N / n).astype(int)
    return sorted(set(int(p) for p in pos))


def make_work(scan: Path, masks_src: Path, work: Path, positions: list[int]) -> list[int]:
    """Symlink work copy of `scan` holding only frames `positions` of frames.jsonl (original `index` kept) and the oracle-named masks.  Returns the frame indices used."""
    rows = [ln for ln in (scan / "frames.jsonl").read_text().splitlines() if ln.strip()]
    keep = [rows[p] for p in positions]
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth"):
        if (scan / sub).exists():
            os.symlink(scan / sub, work / sub)
    (work / "frames.jsonl").write_text("\n".join(keep) + "\n")
    shutil.copy(scan / "meta.json", work / "meta.json")
    md = work / "masks"
    md.mkdir()
    for p in masks_src.iterdir():
        if p.suffix == ".png" or (p.suffix == ".json" and p.stem.isdigit()):
            os.symlink(p, md / p.name)
    inst = json.loads((masks_src / "instances.json").read_text())
    nm = NAMES[scan.name]
    for k, v in inst.items():
        v["name"] = nm.get(k, v["name"])
        v["kind"] = "food"
    (md / "instances.json").write_text(json.dumps(inst))
    shutil.copy(masks_src / "concepts.json", md / "concepts.json") if (masks_src / "concepts.json").exists() else None
    return [json.loads(r)["index"] for r in keep]


def jobs(scans: list[Path], ns: list, phases: int):
    out = []
    for sc in scans:
        N = sum(1 for ln in (sc / "frames.jsonl").read_text().splitlines() if ln.strip())
        for n in ns:
            ph = [0] if n is None or n >= N else list(range(phases))
            out += [(sc, n, p) for p in ph]
    return out


def run_job(sc: Path, n, p: int, phases: int, a, kw_extra: dict) -> dict:
    from foodscan.run_meal import run
    N = sum(1 for ln in (sc / "frames.jsonl").read_text().splitlines() if ln.strip())
    pos = subset_positions(N, n, p, phases)
    work = a.work / a.tag / f"{sc.name}__n{n or 'all'}_p{p}"
    t0 = time.time()
    msrc = a.masks_from / sc.name
    msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
    idx = make_work(sc, msrc, work, pos)
    kw = dict(kw_extra)
    rec: dict = {}
    if a.dish_arm:
        from eval.dishfit_arms import make_arm
        kw["dish_fn"] = make_arm(a.dish_arm, rec)
    if a.ckpt:
        kw["learned_correction"] = a.ckpt
    r = run(work, masks_dir=work / "masks", nutrition=False, poses="arkit", merge="name", volume="auto", **kw)
    r.update(scan=sc.name, n=n or "all", n_frames=len(idx), phase=p, tag=a.tag, kw=kw_extra, dish_arm=a.dish_arm, arm_info=rec.get("arm_info"), seconds=round(time.time() - t0, 1))
    r["frame_indices"] = idx
    lp = work / "lift.npz"
    if a.keep_lift and lp.exists():
        shutil.copy(lp, a.out / a.tag / f"{sc.name}__n{n or 'all'}_p{p}.lift.npz")
    shutil.rmtree(work, ignore_errors=True)
    return r


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "list"])
    ap.add_argument("--scans", type=Path, nargs="+", required=True)
    ap.add_argument("--masks-from", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--work", type=Path, default=Path("/tmp/realcheck_work"))
    ap.add_argument("--tag", default="base")
    ap.add_argument("--n", default="12,24,48,96,all")
    ap.add_argument("--phases", type=int, default=4)
    ap.add_argument("--kw", default="{}")
    ap.add_argument("--variant", default=None, choices=[None, "norefine", "nosl", "noup", "maskev", "legacy"],
                    help="named run_meal kwargs (shell-quoting-free): norefine (pose_refine off), nosl (support_local off), noup (up_hint None: no gravity gate), maskev (support_local + halo_fix + mask_carve), legacy (carve_legacy)")
    ap.add_argument("--dish-arm", default=None)
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--keep-lift", action="store_true")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    ns = [None if x == "all" else int(x) for x in a.n.split(",")]
    J = jobs(a.scans, ns, a.phases)
    if a.cmd == "list":
        for sc, n, p in J:
            print(sc.name, n or "all", p)
        print(len(J), "jobs")
        return
    kw_extra = {**json.loads(a.kw), **VARIANTS.get(a.variant, {})}
    (a.out / a.tag).mkdir(parents=True, exist_ok=True)
    for sc, n, p in J[a.shard::a.nshards]:
        f = a.out / a.tag / f"{sc.name}__n{n or 'all'}_p{p}.json"
        if f.exists():
            continue
        try:
            r = run_job(sc, n, p, a.phases, a, kw_extra)
        except Exception as e:  # noqa: BLE001
            r = {"scan": sc.name, "n": n or "all", "phase": p, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
            print(sc.name, n, p, "ERROR", repr(e), flush=True)
        f.write_text(json.dumps(r, indent=1, default=str))
        print(sc.name, n or "all", p, [(i["name"], round(i["volume_ml"], 1)) for i in r.get("items", [])], r.get("seconds"), flush=True)


if __name__ == "__main__":
    main()
