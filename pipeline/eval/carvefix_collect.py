"""Collect carve-fix runs into per-scan CSVs (small; the stats script carvefix_stats.py runs locally).

    python -m eval.carvefix_collect ROOT SCANS_ROOT_MF3D SCANS_ROOT_NV OUTDIR

ROOT = resume_carve/out with mf3d|nvc|nvd/<VAR>/A/orbit/<key>.json, analytic/res/*.json, synth_v4/scans/*/result.json.
Writes OUTDIR/{mf3d,nvc,nvd,synth,analytic}.csv. est = sum of volume_ml over items with a positive envelope (the benchmark's definition).
"""
import csv
import glob
import json
import sys
from pathlib import Path

VARS = ["default", "A", "B", "C", "AC", "ABC"]


def est(res: dict) -> float | None:
    its = [i for i in res.get("items", []) if i.get("volume_envelope_ml", 0) > 0]
    return float(sum(i["volume_ml"] for i in its)) if its else None


def ld(p: Path):
    if not p.exists():
        return None
    j = json.loads(p.read_text())
    return None if "error" in j else j["result"]


def scans(root: Path, gts: Path, kind: str, out: Path, held: set, dev: set) -> None:
    rows = []
    for f in sorted((root / "default/A/orbit").glob("*.json")):
        key = f.stem
        g = json.loads((gts / key / "gt.json").read_text())
        if kind == "mf3d":
            if g["bowl"]:
                continue
            wt = bool(g["watertight"])
            truth = g["mesh_vol"] if wt else g["vol_gt"]
            extra = {"watertight": int(wt), "heldout": int(key in held), "dev": int(key in dev)}
        else:
            if g["truth_src"] == "ref":
                continue
            truth, extra = g["vol_gt"], {"watertight": 1, "heldout": 0, "dev": 0}
        R = {v: ld(root / v / "A/orbit" / f"{key}.json") for v in VARS}
        if any(r is None or est(r) is None for r in R.values()):
            continue
        d = R["default"]["support"]["carve"] or {}
        c = R["C"]["items"][0] if R["C"]["items"] else {}
        rows.append({"key": key, "truth": truth, **extra, "used": int(bool(d.get("used"))), "sigma_mm": d.get("sigma_mm"), "margin_mm": d.get("margin_mm"),
                     "why": d.get("why"), "C_raw_ml": c.get("carve_raw_ml"), "C_iface_cm2": c.get("carve_interface_cm2"),
                     **{f"est_{v}": est(R[v]) for v in VARS}, **{f"used_{v}": int(bool((R[v]["support"]["carve"] or {}).get("used"))) for v in VARS}})
    write(out / f"{kind}.csv", rows)


def write(p: Path, rows: list) -> None:
    if not rows:
        print("no rows", p)
        return
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(p, len(rows))


def main() -> None:
    root, mf, nv, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    held = set((root / "keys_mf3d_heldout.txt").read_text().strip().split(","))
    allk = set((root / "keys_mf3d.txt").read_text().strip().split(","))
    scans(root / "mf3d", mf / "orbit", "mf3d", out, held, allk - held)
    scans(root / "nvc", nv / "scans/orbit", "nvc", out, set(), set())
    scans(root / "nvd", nv / "scans_dd/orbit", "nvd", out, set(), set())
    rows = []
    for f in sorted(glob.glob(str(root / "synth_v4/scans/*/result.json"))):
        r = json.loads(Path(f).read_text())
        for it in r["items"]:
            if it.get("gt_ml") is None or it["gt_ml"] <= 1 or it.get("off_container") or it.get("stack_frac_any") is None:
                continue
            a = it.get("ship_auto_ml")
            rows.append({"scene": Path(f).parent.name, "id": it["id"], "name": it["name"], "truth": it["gt_ml"], "stack": it["stack_frac_any"],
                         "est_default": a, "est_C": it.get("ship_model_ml", a), "raw": it.get("ship_raw_ml"), "iface_cm2": it.get("ship_iface_cm2"),
                         "used": int(bool(it.get("ship_auto_used"))), "sigma_mm": it.get("ship_sigma_mm"), "margin_mm": it.get("ship_margin_mm")})
    write(out / "synth.csv", rows)
    rows = []
    for f in sorted(glob.glob(str(root / "analytic/res/*.json"))):
        r = json.loads(Path(f).read_text())
        if "error" in r:
            print("analytic error", f, r["error"])
            continue
        rows.append({"key": r["key"], "sigma_mm": r["sigma_mm"], "truth": r["truth_ml"], **{f"est_{v}": (r[v] or {}).get("vol") for v in VARS},
                     "used": int(bool(((r["default"] or {}).get("carve") or {}).get("used"))), "margin_mm": ((r["default"] or {}).get("carve") or {}).get("margin_mm"),
                     "C_raw_ml": (r["C"] or {}).get("raw"), "C_iface_cm2": (r["C"] or {}).get("iface_cm2")})
    write(out / "analytic.csv", rows)


if __name__ == "__main__":
    main()
