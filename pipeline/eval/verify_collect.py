"""Collect verification runs AND the previously recorded runs into one small CSV per set, WITHOUT any exclusion (cluster side; stdlib only).

    python verify_collect.py OUTDIR            (run on the cluster; writes OUTDIR/<set>.csv, OUTDIR/<set>_vols.json)

One row per scan directory (all of them: MF3D bowls, open meshes, NV-3D 'ref'-truth scans), columns: key, bowl, watertight, truth_src, truth_mesh (mesh_vol for
watertight MF3D, else vol_gt), vol_gt, and per run label L: estsum_L (sum of volume_ml over items with volume_envelope_ml > 0, the benchmark definition),
estall_L (sum over all items), nitems_L, status_L (ok | missing | error | noitem).  Labels: rec_<tag><var> from resume_hull/out, ver_<tag><var> from verify/out.
Also <set>_vols.json: per key, per label, the list of per-item (volume_ml, envelope) pairs for exact (bit-level) comparison.
"""
import csv
import json
import sys
from pathlib import Path

P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
SETS = {"mf3d": P / "data/metafood3d/e2e_scans", "mf3dd": P / "resume_pose2/data/mf3d_dd", "nvc": P / "data/nv3d_e2e/scans", "nvd": P / "data/nv3d_e2e/scans_dd"}
RUNS = {  # set -> list of (label, out dir under rec / ver)
    "mf3d": ["default", "fAC", "pr_default"], "nvc": ["default", "fAC", "pr_default"],
    "nvd": ["default", "pr_default", "pr_fAC", "pr2_default", "pr2_fAC"], "mf3dd": ["default", "pr_default", "pr_fAC", "pr2_default", "pr2_fAC"],
}


def load(p):
    if not p.exists():
        return "missing", None
    j = json.loads(p.read_text())
    if "error" in j:
        return "error", None
    items = j["result"].get("items", [])
    return "ok", j["result"]


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, sc in SETS.items():
        keys = sorted(d.name for d in (sc / "orbit").iterdir() if (d / "gt.json").exists())
        rows, vols = [], {}
        for k in keys:
            g = json.loads((sc / "orbit" / k / "gt.json").read_text())
            wt = bool(g.get("watertight"))
            r = {"key": k, "category": g.get("category"), "bowl": int(bool(g.get("bowl"))), "watertight": int(wt), "truth_src": g.get("truth_src", ""), "vol_gt": g.get("vol_gt"),
                 "truth_mesh": g["mesh_vol"] if (wt and g.get("mesh_vol") == g.get("mesh_vol")) else g.get("vol_gt")}
            vols[k] = {}
            for root, pre in ((P / "resume_hull/out", "rec"), (P / "verify/out", "ver")):
                for v in RUNS[name]:
                    lab = f"{pre}_{v}"
                    st, res = load(root / name / v / "A/orbit" / f"{k}.json")
                    if st == "ok":
                        items = res.get("items", [])
                        rf = ((res.get("support") or {}).get("pose_correct") or {}).get("refine") or {}
                        r[f"refmode_{lab}"] = rf.get("mode", "")
                        r[f"gainfood_{lab}"] = rf.get("gain_food", "")
                        pos = [i for i in items if i.get("volume_envelope_ml", 0) > 0]
                        r[f"estsum_{lab}"] = sum(i["volume_ml"] for i in pos) if pos else ""
                        r[f"estall_{lab}"] = sum(i.get("volume_ml", 0) for i in items) if items else ""
                        r[f"nitems_{lab}"] = len(pos)
                        if not pos:
                            st = "noitem"
                        vols[k][lab] = [(i.get("volume_ml"), i.get("volume_envelope_ml")) for i in items]
                    r[f"status_{lab}"] = st
            rows.append(r)
        cols = list(dict.fromkeys(c for r in rows for c in r))
        with open(out / f"{name}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        (out / f"{name}_vols.json").write_text(json.dumps(vols))
        print(name, len(rows))


main()
