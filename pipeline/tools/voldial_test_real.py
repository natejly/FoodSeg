"""voldial_test_real: the four real item-scan cells under every arm of the frozen file (docs/VOL_DIAL.md A7 item 8).  Pure numpy / pandas.

  PYTHONPATH=pipeline:. python3 -m tools.voldial_test_real --f7-dir results/voldial/test/real_f7 [--real-cells results/corrfit_real/real_cells.csv] [--frozen results/voldial/frozen.json]
        [--out-md results/voldial/test/real_cells_arms.md] [--out-json results/voldial/test/real_cells_arms.json]

The volumes of the stock gate, the forced carve and plane closing are the committed ones (`results/corrfit_real/real_cells.csv`, the rows n = all: the four cells, truth = the weighed mass over the handbook density, NOT a
measured volume); the F7 volumes of C4 and C5 come from the job of `tools.voldial_real_f7` (the forced-carve run), whose own stock / carve / plane volumes are compared with the committed ones (identity).  Every arm is computed
through the frozen file's definition (`eval.voldial_test.arm_volume`), and C1, C2, C3 and R0 are compared with `results/voldial/round2a/tables/g3.csv` (APE of the real cells).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from eval import voldial_test as VT

SCAN_A, SCAN_B = "20261017_212836", "20261017_213105"
ORDER = ((SCAN_A, "kiwi"), (SCAN_A, "sweet potato"), (SCAN_B, "sweet potato"), (SCAN_B, "kiwi"))
G3_POINTS = 2.0
G3_NAMES = {"C1": "blend|w0.75", "C2": "plane|stock", "C3": "blend|w0.5", "R0": "stock|stock"}


def flat_h(f7: dict | None) -> dict:
    """The `h_<variant>_<setting>_ml` columns of an item's F7 entry (the flattening of eval.voldial_hull.flat_columns)."""
    out: dict = {}
    for var, d in ((f7 or {}).get("vol") or {}).items():
        for key, v in d.items():
            out[f"h_{var}_{key}_ml"] = float(v)
    return out


def read_f7_runs(f7_dir: Path, scan: str, knob: str = "stock") -> dict:
    out = {}
    for mode in ("auto", "carve"):
        f = Path(f7_dir) / f"{scan}_scan__nall_p0_{mode}__{knob}.json"
        if not f.exists():
            raise FileNotFoundError(f)
        j = json.loads(f.read_text())
        if "error" in j:
            raise RuntimeError(f"{f.name}: {j['error']}")
        out[mode] = {i["name"]: i for i in j["items"]}
    return out


def real_frame(real_cells: Path, f7_dir: Path) -> tuple[pd.DataFrame, dict]:
    d = pd.read_csv(real_cells).astype({"n": str})
    d = d[d["n"] == "all"].set_index(["scan", "item"])
    rows, ident = [], {"max_abs_stock_ml": 0.0, "max_abs_carve_ml": 0.0, "max_abs_plane_ml": 0.0}
    for scan, item in ORDER:
        t = d.loc[(scan, item)]
        runs = read_f7_runs(f7_dir, scan)
        a, c = runs["auto"][item], runs["carve"][item]
        ident["max_abs_stock_ml"] = max(ident["max_abs_stock_ml"], abs(float(a["volume_ml"]) - float(t["stock_ml"])))
        ident["max_abs_carve_ml"] = max(ident["max_abs_carve_ml"], abs(float(c.get("volume_carved_ml") if c.get("volume_carved_ml") is not None else a["volume_ml"]) - float(t["carve_ml"])))
        ident["max_abs_plane_ml"] = max(ident["max_abs_plane_ml"], abs(float(a["volume_plane_ml"]) - float(t["plane_ml"])))
        f7 = flat_h(c.get("f7"))
        rows.append({"scene": f"{scan}:{item}", "scan": scan, "item": item, "true_vol_ml": float(t["truth_ml"]), "v_stock": float(t["stock_ml"]), "v_carve": float(t["carve_ml"]), "v_plane": float(t["plane_ml"]), **f7})
    return pd.DataFrame(rows), ident


def arms_on_real(fr: pd.DataFrame, frozen: dict) -> dict:
    arms = {aid: a for aid, a in frozen["arms"].items() if "T0" in a["captures"]}
    truth = fr["true_vol_ml"].to_numpy(float)
    out = {}
    for aid, a in arms.items():
        v = VT.arm_volume(fr, a)
        out[aid] = {"label": a["label"], "role": a["role"], "volume_ml": [float(x) for x in v], "signed_pct": [float(x) for x in 100.0 * (v - truth) / truth], "ape_pct": [float(x) for x in 100.0 * np.abs(v - truth) / truth]}
    gate = np.array(out["R0"]["ape_pct"])
    for aid, o in out.items():
        ape = np.array(o["ape_pct"])
        o["mean_ape_pct"], o["worst_ape_pct"] = float(ape.mean()), float(ape.max())
        o["worst_excess_over_gate_points"] = float((ape - gate).max())
        o["g3_pass"] = bool((ape - gate).max() <= G3_POINTS + 1e-12)
    return out


def to_md(res: dict) -> str:
    cells = [f"{'A' if s == SCAN_A else 'B'} {i}" for s, i in ORDER]
    out = ["# The four real cells under every arm of the frozen file (A7 item 8)", "",
           "Signed error in % of the truth (V - V_truth) / V_truth. **Caption: the truth is the weighed mass over the handbook density, not a measured volume (kiwi 90.5 mL, sweet potato 252 mL); two scans of two foods; development data, it selects nothing.** A = scan 20261017_212836, B = scan 20261017_213105.", "",
           "| arm | label | " + " | ".join(cells) + " | mean abs error | worst abs error | G3 worst excess over R0 (points) | G3 |", "|---|---|" + "---|" * (len(cells) + 4)]
    for aid, o in res["arms"].items():
        lab = o["label"].replace("|", "/")
        out.append(f"| {aid} | {lab} | " + " | ".join(f"{x:+.1f}" for x in o["signed_pct"]) + f" | {o['mean_ape_pct']:.1f} | {o['worst_ape_pct']:.1f} | {o['worst_excess_over_gate_points']:+.1f} | {'pass' if o['g3_pass'] else 'fail'} |")
    out += ["", f"Identity of the F7 job's own volumes with the committed real cells (`results/corrfit_real/real_cells.csv`, largest absolute difference in mL): stock {res['identity']['max_abs_stock_ml']:.3g}, carve {res['identity']['max_abs_carve_ml']:.3g}, plane {res['identity']['max_abs_plane_ml']:.3g}.",
            f"C1, C2, C3 and R0 against `results/voldial/round2a/tables/g3.csv` (APE of the four cells, largest absolute difference in percentage points): {res['g3_csv_max_abs_diff_points']:.3g}.", ""]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--f7-dir", type=Path, required=True)
    ap.add_argument("--real-cells", type=Path, default=Path("results/corrfit_real/real_cells.csv"))
    ap.add_argument("--frozen", type=Path, default=Path("results/voldial/frozen.json"))
    ap.add_argument("--g3", type=Path, default=Path("results/voldial/round2a/tables/g3.csv"))
    ap.add_argument("--out-md", type=Path, default=Path("results/voldial/test/real_cells_arms.md"))
    ap.add_argument("--out-json", type=Path, default=Path("results/voldial/test/real_cells_arms.json"))
    a = ap.parse_args(argv)
    frozen = VT.load_frozen(a.frozen)
    fr, ident = real_frame(a.real_cells, a.f7_dir)
    arms = arms_on_real(fr, frozen)
    g3 = pd.read_csv(a.g3).set_index("config")
    diffs = []
    for aid, name in G3_NAMES.items():
        for k, (scan, item) in enumerate(ORDER):
            diffs.append(abs(arms[aid]["ape_pct"][k] - float(g3.loc[name, f"ape_{scan}:{item}"])))
    res = {"frozen_sha256": frozen["sha256"], "cells": [f"{s}:{i}" for s, i in ORDER], "true_vol_ml": [float(x) for x in fr["true_vol_ml"]], "identity": ident, "g3_csv_max_abs_diff_points": float(max(diffs)), "arms": arms,
           "f7_columns_used": VT.f7_columns({k: v for k, v in frozen["arms"].items() if "T0" in v["captures"]})}
    a.out_json.parent.mkdir(parents=True, exist_ok=True)
    a.out_json.write_text(json.dumps(res, indent=1))
    a.out_md.write_text(to_md(res))
    print(json.dumps({"identity": ident, "g3_csv_max_abs_diff_points": res["g3_csv_max_abs_diff_points"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
