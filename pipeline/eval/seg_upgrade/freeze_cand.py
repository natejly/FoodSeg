"""Apply the plan's Freeze rule and the grid selection to compare.py outputs (dev only). Pure functions on {arm: summary} + a CLI that reads cmp_*.json.

summary per arm = {"own": own-item rate (0-1), "extra": extra items per scene, "mcd_c1": mean capped paired diff vs C1 (point), "strict": strict median}.
Freeze rule (plan "Decision rules"): among C1, C2, C3, C4, C4m drop an arm with mcd_c1 > +1.0 or extra > extra(C0) + 0.25; of the rest CAND = highest own; arms within
0.5 points (0.005) of the top own rate: prefer the ones needing no adapter, then the lower strict median. Nothing left -> CAND = C1.
Grid rule (DEV.md protocol): same two guards; highest own; within 0.5 points of the top own rate, the lower mcd_c1.

    python -m eval.seg_upgrade.freeze_cand CMP_DIR [--grid g01,...]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

NO_ADAPTER = {"C0", "C1", "C2"}
TOL = 0.005


def passes(s: dict, c0_extra: float) -> bool:
    return s["mcd_c1"] <= 1.0 and s["extra"] <= c0_extra + 0.25


def freeze(summ: dict[str, dict], c0_extra: float, pool=("C1", "C2", "C3", "C4", "C4m")) -> tuple[str, list[str], str]:
    ok = [a for a in pool if a in summ and passes(summ[a], c0_extra)]
    if not ok:
        return "C1", [], "no candidate survives the guards -> C1"
    top = max(summ[a]["own"] for a in ok)
    tied = [a for a in ok if summ[a]["own"] >= top - TOL]
    free = [a for a in tied if a in NO_ADAPTER]
    pick = min(free or tied, key=lambda a: summ[a]["strict"])
    return pick, ok, f"survivors {ok}; top own {top:.4f}; within 0.5 pt: {tied}; adapter-free among them: {free}"


def grid_pick(summ: dict[str, dict], c0_extra: float) -> tuple[str | None, list[str]]:
    ok = [a for a in summ if passes(summ[a], c0_extra)]
    if not ok:
        return None, []
    top = max(summ[a]["own"] for a in ok)
    return min((a for a in ok if summ[a]["own"] >= top - TOL), key=lambda a: summ[a]["mcd_c1"]), ok


def load(cmp_dir: Path, arms: list[str], need_c0: bool = True) -> tuple[dict, float]:
    """-> ({arm: summary}, C0 extra items per scene) from cmp_<arm>_vs_C1.json (C1 itself from cmp_C1_vs_C0.json)."""
    c1c0 = json.loads((cmp_dir / "cmp_C1_vs_C0.json").read_text())
    out = {"C1": {"own": c1c0["own_item_rate"]["C1"], "extra": c1c0["extra_items_per_scene"]["C1"], "mcd_c1": 0.0, "strict": c1c0["strict_median"]["C1"][0]}}
    for a in arms:
        need = [cmp_dir / f"cmp_{a}_vs_C1.json"] + ([cmp_dir / f"cmp_{a}_vs_C0.json"] if need_c0 else [])
        missing = [str(f) for f in need if not f.exists()]
        if missing:
            raise FileNotFoundError(f"missing compare output for arm {a}: {missing}")
        j = json.loads(need[0].read_text())
        out[a] = {"own": j["own_item_rate"][a], "extra": j["extra_items_per_scene"][a], "mcd_c1": j["mean_capped_diff"][0], "strict": j["strict_median"][a][0]}
    return out, c1c0["extra_items_per_scene"]["C0"]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmp_dir", type=Path)
    ap.add_argument("--grid", default=None, help="comma list of grid arm names: print the grid pick")
    ap.add_argument("--arms", default="C2,C3,C4,C4m")
    a = ap.parse_args(argv)
    if a.grid:
        g, c0x = load(a.cmp_dir, a.grid.split(","), need_c0=False)
        g.pop("C1")
        print(json.dumps({"grid_pick": grid_pick(g, c0x), "c0_extra": c0x, "grid": g}, indent=1))
    else:
        s, c0x = load(a.cmp_dir, a.arms.split(","))
        print(json.dumps({"freeze": freeze(s, c0x), "c0_extra": c0x, "summ": s}, indent=1))


if __name__ == "__main__":
    main()
