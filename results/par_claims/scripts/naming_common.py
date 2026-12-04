"""Shared helpers of the naming claims audit (results/par_claims/naming.json): docs/CROP_NAMING.md and docs/NAME_3D.md.

Nothing here fits or tunes anything.  Bootstrap = the one of eval.cropname_core.paired_acc_delta / eval.name3d_score.Boot: scene-clustered, B = 2000 draws,
np.random.default_rng(0).integers(0, n_scenes, n_scenes) per draw over the SORTED scene names, percentile 2.5 / 97.5 of the weighted mean, so the numbers
can be compared with the committed ones to the last digit.

Plate / bowl label of a scene = gt.json["container"]["kind"] of the scene under SCANS (the rule of eval.cropname_score: kind == "plate" -> plate, anything
else -> bowl; the 69 scenes hold only the kinds "plate" (36) and "bowl" (33)).

Run with  /home/nate/venvs/foodseg-cls/bin/python -I <script>  (the scripts add nothing to sys.path; they read JSON only).
"""
from __future__ import annotations

import json
from math import comb
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
RES = REPO / "results"
DOCS = REPO / "docs"
OUT = RES / "par_claims" / "naming_recompute"
SCRATCH = Path("/home/nate/data/foodseg_par/claims/naming")
SCANS = Path("/home/nate/data/foodseg/scans")                       # local copy of the 69 plated scenes (gt.json holds the container kind)
N3D_LOCAL = Path("/home/nate/data/foodseg_main/name3d")             # local copy of the name3d scoring outputs (per-item records; NOT committed)


def is_dev(scene: str) -> bool:
    """eval.cropname_core.is_dev: DEV = pilot s9010xx and scene number N % 4 in (0, 1); TEST = N % 4 in (2, 3)."""
    n = int(scene[1:])
    return scene.startswith("s9010") or n % 4 in (0, 1)


def containers(scenes=None) -> dict:
    out = {}
    for p in sorted(SCANS.glob("s90*")):
        if scenes is not None and p.name not in scenes:
            continue
        k = json.loads((p / "gt.json").read_text())["container"]["kind"]
        out[p.name] = "plate" if k == "plate" else "bowl"
    return out


def boot_ci(x, scenes, B: int = 2000, seed: int = 0):
    """(mean, lo, hi) of the scene-clustered bootstrap of the mean of x (item-level values or paired differences)."""
    x = np.asarray(x, float)
    sc = np.array(scenes, object)
    u = np.unique(sc)
    idx = [np.flatnonzero(sc == s) for s in u]
    rng = np.random.default_rng(seed)
    d = [x[np.concatenate([idx[i] for i in rng.integers(0, len(u), len(u))])].mean() for _ in range(B)]
    return float(x.mean()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def mcnemar(a, b) -> dict:
    """a = arm outcomes, b = baseline outcomes (0/1): b_ = baseline wrong and arm right, c_ = baseline right and arm wrong, exact two-sided binomial p."""
    a, b = np.asarray(a), np.asarray(b)
    b_ = int(((a == 1) & (b == 0)).sum())
    c_ = int(((a == 0) & (b == 1)).sum())
    n = b_ + c_
    p = 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(0, min(b_, c_) + 1)) / 2 ** n)
    return {"b": b_, "c": c_, "p": p}


def f1(v, pct=True) -> str:
    return f"{100 * v:.1f}" if pct else f"{v:.1f}"


def fci(t, pct=True) -> str:
    k = 100 if pct else 1
    return f"{t[0] * k:.1f} [{t[1] * k:.1f}, {t[2] * k:.1f}]"


def dump(obj, name: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    p.write_text(json.dumps(obj, indent=1, default=float))
    return p
