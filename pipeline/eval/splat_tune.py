"""splatfuse stage A tuning: the pre-declared one-at-a-time grid on the EVEN (plate) tune scenes, and the selection rule (docs/SPLAT_FUSION.md section 2).

    python -m eval.splat_tune grid                      # print the declared configurations
    python -m eval.splat_tune run --root DIR --list LIST --refit-dir DIR [--scenes ...] [--only-cfg a,b]   # fit + evaluate every configuration (resumable)
    python -m eval.splat_tune select --root DIR --scenes s901000,s901002,s902004,s902000 --out frozen_A.json [--tag-prefix tune_]

Selection: among the configurations whose mean held-out depth error vs the clean GT depth (median abs over plate + food pixels, paired with the raw LiDAR on the same pixels) is not above the raw LiDAR's,
the highest mean held-out PSNR; ties (within 0.05 dB) go to the cheaper (fewer iterations, then lower depth weight).  Everything is read from the per-scene JSONs of eval.splat_run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

BASE = {"iters": 1500, "refine_stop": 1200, "w_depth": 4.0, "sh_degree": 0, "grow_grad2d": 2e-4}
GRID = {
    "base": {},
    "it3000": {"iters": 3000, "refine_stop": 2400},
    "it300": {"iters": 300, "refine_stop": 300},          # no densification: the LiDAR initialisation only
    "it800": {"iters": 800, "refine_stop": 640},
    "dep1": {"w_depth": 1.0},
    "dep16": {"w_depth": 16.0},
    "sh1": {"sh_degree": 1},
    "grow1e-4": {"grow_grad2d": 1e-4},
    "grow4e-4": {"grow_grad2d": 4e-4},
}


def configs() -> dict:
    return {k: {**BASE, **v} for k, v in GRID.items()}


def load(root: Path, tag: str, scene: str) -> dict | None:
    f = root / tag / f"{scene}.json"
    if not f.exists():
        return None
    z = json.loads(f.read_text())
    return None if "error" in z else z


def summarise(root: Path, tag: str, scenes: list[str]) -> dict | None:
    zs = [load(root, tag, s) for s in scenes]
    zs = [z for z in zs if z]
    if len(zs) < len(scenes):
        return None
    ev = lambda z, g, r: z["heldout"]["depth"][g][r]["med_abs_mm"]                 # noqa: E731
    sp = np.mean([(ev(z, "paired_splat", "plate") + ev(z, "paired_splat", "food")) / 2 for z in zs])
    li = np.mean([(ev(z, "paired_lidar", "plate") + ev(z, "paired_lidar", "food")) / 2 for z in zs])
    return {"n": len(zs), "psnr": float(np.mean([z["heldout"]["psnr"] for z in zs])), "ssim": float(np.mean([z["heldout"]["ssim"] for z in zs])),
            "lpips": float(np.mean([z["heldout"].get("lpips", np.nan) for z in zs])), "depth_splat_mm": float(sp), "depth_lidar_mm": float(li), "depth_ok": bool(sp <= li),
            "fit_s": float(np.mean([z["fit_seconds"] for z in zs])), "n_gauss": float(np.mean([z["n_gaussians"] for z in zs])),
            "scale_pct_max": float(max(abs(z["scale_check"]["scale_pct"]) for z in zs)), "ratio_dev_max": float(max(abs(z["heldout"]["depth_ratio_median"] - 1) for z in zs))}


def select(root: Path, scenes: list[str], prefix: str) -> dict:
    cfgs = configs()
    rows = {k: summarise(root, prefix + k, scenes) for k in cfgs}
    ok = {k: r for k, r in rows.items() if r and r["depth_ok"]}
    if not ok:
        raise SystemExit("no configuration passes the depth condition")
    best = max(r["psnr"] for r in ok.values())
    tied = [k for k, r in ok.items() if r["psnr"] >= best - 0.05]
    pick = min(tied, key=lambda k: (cfgs[k]["iters"], cfgs[k]["w_depth"], cfgs[k]["sh_degree"]))
    return {"selected": pick, "cfg": cfgs[pick], "table": rows, "scenes": scenes, "rule": "highest mean held-out PSNR among configs with splat depth error (plate+food, paired) <= raw LiDAR; ties within 0.05 dB -> cheaper"}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["grid", "select", "run"])
    ap.add_argument("--list", type=Path)
    ap.add_argument("--refit-dir", type=Path)
    ap.add_argument("--only-cfg", default="")
    ap.add_argument("--root", type=Path)
    ap.add_argument("--scenes", default="s901000,s901002,s902004,s902000")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--tag-prefix", default="tune_")
    a = ap.parse_args(argv)
    if a.cmd == "grid":
        for k, v in configs().items():
            print(k, json.dumps(v))
        return
    if a.cmd == "run":
        from eval import splat_run
        for k, v in configs().items():
            if a.only_cfg and k not in a.only_cfg.split(","):
                continue
            splat_run.main(["--list", str(a.list), "--out", str(a.root), "--refit-dir", str(a.refit_dir), "--tag", a.tag_prefix + k, "--cfg", json.dumps(v), "--only", a.scenes, "--no-full-res", "--no-save-splat"])
        return
    r = select(a.root, a.scenes.split(","), a.tag_prefix)
    for k, t in r["table"].items():
        print(k, None if t is None else {x: (round(y, 3) if isinstance(y, float) else y) for x, y in t.items()})
    print("SELECTED", r["selected"], r["cfg"])
    if a.out:
        a.out.write_text(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
