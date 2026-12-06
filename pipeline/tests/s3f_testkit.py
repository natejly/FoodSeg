"""Helpers of the tests of stage 2a of track MAIN/s3dfit (eval.s3f_*): a synthetic mirror (the layout of `$S` below one root, built from the synthetic scene of tests/s3deasy_synth.py: a sphere of known size, a toy carve
capture, SAM 3D 'meshes' that are icospheres), a cells file with cluster paths, fake oracle alignments of stage 1a, and synthetic item rows with known errors.  No DEV, TEST or sealed file."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402

from eval import s3dfit_ceil_rows as CR  # noqa: E402
from eval import s3dfit_data as D  # noqa: E402
from eval import s3f_core as K  # noqa: E402

TAGS = {"EASY_T0_ip_B_sam_stock": ("ip", "B", "sam"), "EASY_T0_v3b_B_sam_stock": ("v3b", "B", "sam"), "EASY_T0_ip_B_gt_stock": ("ip", "B", "gt"), "EASY_T0_ip_NP_gt_stock": ("ip", "NP", "gt"),
        "EASY_T0_v3b_B_gt_stock": ("v3b", "B", "gt"), "EASY_T0_v3b_NP_gt_stock": ("v3b", "NP", "gt")}
SCENE = SY.SCENE


def make_mirror(root: Path, picks=range(0, 24, 8)) -> dict:
    """The synthetic scene under `<root>/syn`, a mirror `<root>/mirror` with the layout below $S (symlinks), the six cell tags of stage 1a (copies of the one synthetic capture), and the cells file with CLUSTER paths."""
    root = Path(root)
    sc = SY.make_scene(root / "syn", picks=picks)
    m = root / "mirror"
    for d in ("s3deasy", "mf3d/gen/scans", "mf3d/var/v3b_nom/stock", "s3dfit"):
        (m / d).mkdir(parents=True, exist_ok=True)
    for tag in TAGS:
        if tag != sc["celltag"]:
            shutil.copytree(sc["stock"] / "captures" / sc["celltag"], sc["stock"] / "captures" / tag)
    os.symlink(sc["stock"], m / "s3deasy" / "stock")
    os.symlink(sc["views"], m / "s3deasy" / "views")
    os.symlink(sc["sam"], m / "s3deasy" / "sam3d_out")
    os.symlink(sc["scan"], m / "mf3d" / "gen" / "scans" / SCENE)
    os.symlink(sc["scan"], m / "mf3d" / "var" / "v3b_nom" / "stock" / SCENE)
    lines = []
    for tag, (sensor, rung, masks) in TAGS.items():
        scan = f"{K.S_CLUSTER}/mf3d/{'gen/scans' if sensor == 'ip' else 'var/v3b_nom/stock'}/{SCENE}"
        lines.append(f"{tag}\tEASY\t{scan}\tT0\t{sensor}\t{rung}\t{masks}\t-\tstock\t1\tDEV")
    cells = root / "cells.tsv"
    cells.write_text("\n".join(lines) + "\n")
    return {"root": root, "mirror": m, "cells": cells, "sc": sc}


def make_align(mk: dict) -> Path:
    """Fake stage-1a alignments (`ceil/align/<masks>/<scene>.json`): every view's mesh placed exactly on the true sphere (an 'oracle placement' with IoU 0.95), its solid in the cache of the mirror."""
    m, sc = mk["mirror"], mk["sc"]
    cache = D.SolidCache(m / "s3dfit" / "solidcache")
    import trimesh
    mesh = trimesh.creation.icosphere(subdivisions=3, radius=SY.R_LOCAL)
    V, Fc = np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces)
    key = cache.key(V.astype(float), Fc)
    cache.solid(V.astype(float), Fc)
    s = SY.R_TRUE / SY.R_LOCAL
    A = (s * np.eye(3)).tolist()
    b = [0.0, SY.R_TRUE, 0.0]
    out = m / "s3dfit" / "ceil" / "align"
    for masks in ("gt", "sam"):
        views = {}
        for k in sc["picks"]:
            views[f"{k:06d}"] = {"iou": 0.9 + 0.001 * k, "chamfer_mm": 0.5, "vol_ratio": 1.0, "mesh_key": key, "A": A, "b": b, "8": {"A": A, "b": b, "iou": 0.95, "k": 1.0},
                                 "placements": {"ip": {"up": [0.0, 1.0, 0.0]}, "v3b": {"up": [0.0, 1.0, 0.0]}}}
        K.write_json(out / masks / f"{SCENE}.json", {"scene": SCENE, "masks": masks, "iid": 1, "n_views": len(views), "n_aligned": len(views), "views": views})
    return out


META = CR.META


def make_rows(n_cat: int = 10, per_cat: int = 2, arms: dict | None = None, masks: str = "gt", rung: str = "B", sensors=("ip", "v3b"), flagged_every: int = 0) -> pd.DataFrame:
    """Synthetic item rows in the format of results/s3deasy/item_rows.csv: scenes in n_cat categories, true volumes 60 + 7 i mL, the baselines stock|stock, carve|stock, plane|stock and the arms of `arms`
    ({name: f(true, i, sensor) -> volume})."""
    rows, i = [], 0
    for ci in range(n_cat):
        for _ in range(per_cat):
            scene, true = f"s99{i:04d}", 60.0 + 7.0 * i
            for sensor in sensors:
                tag = f"EASY_T0_{sensor}_{rung}_{masks}_stock"
                vals = {"stock|stock": true * 1.15, "carve|stock": true * 1.10, "plane|stock": true * (1 + 0.08 * (-1) ** i)}
                for name, fn in (arms or {}).items():
                    vals[name] = fn(true, i, sensor)
                for arm, v in vals.items():
                    rows.append({"scene": scene, "gt_id": 1, "item_id": 1, "category": f"cat{ci}", "object": f"obj{i}", "sensor": sensor, "masks": masks, "rung": rung, "arm": arm, "kind": "x", "volume_ml": v, "true_vol_ml": true,
                                 "n_meshes": np.nan, "n_views": np.nan, "frames_used": np.nan, "fallback": np.nan, "note": "", "flagged": bool(flagged_every and i % flagged_every == 0), "gt_convexity": 0.9, "v_stock": true * 1.15,
                                 "v_carve": true * 1.10, "v_plane": vals["plane|stock"], "v_env": true * 1.3, "hidden_ml": 3.0, "celltag": tag})
            i += 1
    return pd.DataFrame(rows)
