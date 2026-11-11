"""Collect hull-excess runs into small per-scan CSVs (run on the cluster; the fit / stats scripts run locally).

    python -m eval.hull_collect ROOT OUTDIR [--scans-mf3d DIR --scans-nv DIR --scans-nvd DIR --scans-n5 DIR]

ROOT = resume_hull/out with <SET>/<VAR>/A/orbit/<key>.json (SET mf3d|nvc|nvd|mf3dn5, optional TAG prefix on VAR dirs: any dir name works) and
analytic*/res/*.json. Writes OUTDIR/<set>.csv: key, truth, flags, est_<var> (sum of volume_ml over items with a positive envelope = the
benchmark's definition), and for dump variants model_<var> (shell-model volume before the hidden correction, mL), raw_<var>, f<var>_<feature>.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
from pathlib import Path


def est(res: dict):
    its = [i for i in res.get("items", []) if i.get("volume_envelope_ml", 0) > 0]
    return float(sum(i["volume_ml"] for i in its)) if its else None


def load(p: Path):
    if not p.exists():
        return None
    j = json.loads(p.read_text())
    return None if "error" in j else j["result"]


def scan_set(root: Path, name: str, scans: Path, kind: str, held: set, dev: set) -> list:
    vdirs = sorted(d.name for d in (root / name).glob("*") if (d / "A/orbit").is_dir() and not d.name.startswith("views"))
    rows = []
    keys = sorted({f.stem for v in vdirs for f in (root / name / v / "A/orbit").glob("*.json")})
    for key in keys:
        g = json.loads((scans / "orbit" / key / "gt.json").read_text())
        if kind == "mf3d":
            if g["bowl"]:
                continue
            wt = bool(g["watertight"])
            row = {"key": key, "truth": g["mesh_vol"] if wt else g["vol_gt"], "watertight": int(wt), "heldout": int(key in held), "dev": int(key in dev),
                   "category": g.get("category")}
        else:
            if g["truth_src"] == "ref":
                continue
            row = {"key": key, "truth": g["vol_gt"], "watertight": 1, "heldout": 0, "dev": 0, "category": g.get("category")}
        for v in vdirs:
            r = load(root / name / v / "A/orbit" / f"{key}.json")
            if r is None or est(r) is None:
                continue
            row[f"est_{v}"] = est(r)
            it = max((i for i in r["items"] if i.get("volume_envelope_ml", 0) > 0), key=lambda i: i["volume_envelope_ml"])
            c = (r.get("support") or {}).get("carve") or {}
            row[f"used_{v}"] = int(bool(c.get("used")))
            row["sigma_mm"], row["margin_mm"] = c.get("sigma_mm"), c.get("margin_mm")
            row[f"raw_{v}"] = it.get("carve_raw_ml")
            row[f"model_{v}"] = it.get("carve_model_ml")
            row[f"hidden_{v}"] = it.get("hidden_ml")
            for k, x in (it.get("hull_feat") or {}).items():
                row[f"f{v}_{k}"] = x
        rows.append(row)
    return rows


def write(p: Path, rows: list) -> None:
    if not rows:
        print("no rows", p)
        return
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(p, len(rows))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--scans-mf3d", type=Path, default=Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36/data/metafood3d/e2e_scans"))
    ap.add_argument("--scans-nv", type=Path, default=Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36/data/nv3d_e2e/scans"))
    ap.add_argument("--scans-nvd", type=Path, default=Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36/data/nv3d_e2e/scans_dd"))
    ap.add_argument("--scans-n5", type=Path, default=Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_hull/data/mf3d_n5"))
    ap.add_argument("--scans-dd", type=Path, default=Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_pose2/data/mf3d_dd"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    held = set((a.root / "keys_mf3d_heldout.txt").read_text().strip().split(","))
    allk = set((a.root / "keys_mf3d.txt").read_text().strip().split(","))
    for name, sc, kind in (("mf3d", a.scans_mf3d, "mf3d"), ("mf3dn5", a.scans_n5, "mf3d"), ("mf3dd", a.scans_dd, "mf3d"), ("nvc", a.scans_nv, "nv"), ("nvd", a.scans_nvd, "nv")):
        if (a.root / name).exists():
            write(a.out / f"{name}.csv", scan_set(a.root, name, sc, kind, held, allk - held))
    rows = []
    for f in sorted(glob.glob(str(a.root / "synth_v4/scans/*/result.json"))):
        r = json.loads(Path(f).read_text())
        for it in r["items"]:
            if it.get("gt_ml") is None or it["gt_ml"] <= 1 or it.get("off_container") or it.get("stack_frac_any") is None or "ship_hid_frac_ml" not in it:
                continue
            rows.append({"scene": Path(f).parent.name, "id": it["id"], "name": it["name"], "truth": it["gt_ml"], "stack": it["stack_frac_any"],
                         "est_default": it.get("ship_auto_ml"), "est_C": it["ship_model_ml"], "est_gAC": it["ship_hid_geom_ml"],
                         "est_fAC": it["ship_hid_frac_ml"], "est_rAC": it["ship_hid_reg_ml"]})
    write(a.out / "synth.csv", rows)
    for d in sorted(a.root.glob("analytic*")):
        rows = []
        for f in sorted(glob.glob(str(d / "res/*.json"))):
            r = json.loads(Path(f).read_text())
            row = {"key": r["key"], "set": r["set"], "sigma": r["sigma"], "truth": r["truth_ml"]}
            for v, x in r.items():
                if isinstance(x, dict) and "error" not in x and x.get("vol") is not None:
                    row[f"est_{v}"] = x["vol"]
                    row[f"raw_{v}"], row[f"model_{v}"], row[f"hidden_{v}"] = x.get("raw"), x.get("model"), x.get("hidden")
                    c = x.get("carve") or {}
                    row[f"used_{v}"] = int(bool(c.get("used")))
                    for k, y in (x.get("feat") or {}).items():
                        row[f"f{v}_{k}"] = y
            rows.append(row)
        write(a.out / f"{d.name}.csv", rows)


if __name__ == "__main__":
    main()
