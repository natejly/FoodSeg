"""Verifier-2 collector (stdlib only, run on the cluster login node):  python3 verify2_collect.py OUT.csv

One row per (set, cfg, key) for every scan json under $PROJ/verify2/out/<set>/<cfg>/A/orbit, INCLUDING scans that errored, have no item or whose truth is
excluded (status column), so nothing is dropped silently.  est = sum of volume_ml over items with volume_envelope_ml > 0 (the benchmark's rule, own code),
truth = mesh_vol (watertight MF3D) / vol_gt (non-watertight MF3D sheet, NV-3D), None for MF3D bowls and NV-3D truth_src == 'ref'.
Reference columns (same est rule): rec = the recorded final run ($PROJ/resume_final/out/<set>/<cfg>), and per-config older runs listed in REFS.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
V2 = P / "verify2"
SC = {"mf3d": P / "data/metafood3d/e2e_scans", "mf3dd": P / "resume_pose2/data/mf3d_dd", "mf3dn5": P / "resume_hull/data/mf3d_n5",
      "nvc": P / "data/nv3d_e2e/scans", "nvd": P / "data/nv3d_e2e/scans_dd"}
for s in ("nv_s1", "nv_s1x15", "mf_s1", "mf_s1x15", "nv_n5", "nv_n5_dd", "mfn5_dd"):
    SC[s] = V2 / "data" / s
D = lambda *a: P.joinpath(*a)                                                               # noqa: E731
REFS = {
    ("mf3d", "L"): {"detfix_r2": D("detfix/out/mf3d/r2_default"), "verify_default": D("verify/out/mf3d/default"), "rd_legacy": D("resume_default/out/mf3d/legacy")},
    ("nvc", "L"): {"detfix_r2": D("detfix/out/nvc/r2_default"), "verify_default": D("verify/out/nvc/default"), "rd_legacy": D("resume_default/out/nvc/legacy")},
    ("nvd", "L"): {"detfix_r2": D("detfix/out/nvd/r2_default"), "verify_default": D("verify/out/nvd/default")},
    ("mf3dd", "L"): {"verify_default": D("verify/out/mf3dd/default")},
    ("mf3dn5", "L"): {"hull_default": D("resume_hull/out/mf3dn5/default")},
    ("mf3d", "P"): {"rd_new": D("resume_default/out/mf3d/new"), "rd2_r0_D": D("resume_default2/out/mf3d/r0_D")},
    ("nvc", "P"): {"rd_new": D("resume_default/out/nvc/new"), "rd2_r0_D": D("resume_default2/out/nvc/r0_D")},
    ("nvd", "P"): {"rd2_r0_D": D("resume_default2/out/nvd/r0_D")},
    ("mf3dd", "P"): {"rd2_r0_D": D("resume_default2/out/mf3dd/r0_D")},
    ("mf3dn5", "P"): {"rd2_r0_D": D("resume_default2/out/mf3dn5/r0_D")},
}


def truth_of(g: dict, mf: bool):
    if mf:
        if g.get("bowl"):
            return None
        return g.get("mesh_vol") if g.get("watertight") else g.get("vol_gt")
    return None if g.get("truth_src") == "ref" else g.get("vol_gt")


def est_of(j: dict):
    its = [i for i in (j.get("result") or {}).get("items", []) if (i.get("volume_envelope_ml") or 0) > 0]
    return (sum(i["volume_ml"] for i in its), max(its, key=lambda i: i["volume_envelope_ml"]), len(its)) if its else (None, None, 0)


def load(d: Path, key: str):
    f = d / "A/orbit" / f"{key}.json"
    if not f.exists():
        return None
    try:
        return json.loads(f.read_text())
    except Exception:                                                                       # noqa: BLE001
        return {"error": "unreadable json"}


def main() -> None:
    rows = []
    for sd in sorted((V2 / "out").iterdir()):
        if sd.name.startswith("synth_") or sd.name.startswith("analytic_") or sd.name not in SC:
            continue
        mf = sd.name.startswith("mf")
        for cd in sorted(sd.iterdir()):
            if cd.name.startswith("views_") or not (cd / "A/orbit").is_dir():
                continue
            setn, cfg = sd.name, cd.name
            refs = {"rec": D("resume_final/out", setn, cfg[:1] if cfg[:1] in "FPL" and cfg not in ("Fr", "Fv", "Fs", "Fd") else cfg)}
            if cfg in ("F2",):
                refs["rec"] = D("resume_final/out", setn, "F")
            if cfg in ("Fr", "Fv", "Fs", "Fd", "Pv", "Ps") or setn in ("nv_s1", "nv_s1x15", "mf_s1", "mf_s1x15", "nv_n5", "nv_n5_dd", "mfn5_dd"):
                refs.pop("rec", None)
            refs.update(REFS.get((setn, cfg), {}))
            for f in sorted((cd / "A/orbit").glob("*.json")):
                key = f.stem
                gt = json.loads((SC[setn] / "orbit" / key / "gt.json").read_text()) if (SC[setn] / "orbit" / key / "gt.json").exists() else {}
                t = truth_of(gt, mf)
                j = load(cd, key)
                row = {"set": setn, "cfg": cfg, "key": key, "truth": t, "watertight": gt.get("watertight"), "bowl": gt.get("bowl"), "truth_src": gt.get("truth_src")}
                if j is None or "error" in j:
                    row.update(status="error", err=str((j or {}).get("error"))[:120])
                    rows.append(row)
                    continue
                e, big, n = est_of(j)
                res = j.get("result") or {}
                sup = res.get("support") or {}
                rf = (sup.get("pose_correct") or {}).get("refine") or {}
                sl = (big or {}).get("support_local") or {}
                row.update(status="noitem" if e is None else ("excluded" if t is None else "ok"), est=e, n_items=n, seconds=j.get("seconds"),
                           refine_mode=rf.get("mode"), gain_food=rf.get("gain_food"), gain_all=rf.get("gain_all"), gain_sil=rf.get("gain_sil"),
                           sl_status=str(sl.get("status", ""))[:24], sl_dz=sl.get("dz_mm"), dish=(sup.get("dish_surface") or {}).get("status", "")[:12],
                           stride=(sup.get("views") or {}).get("fuse_stride"), step_deg=(sup.get("views") or {}).get("step_deg"),
                           sigma=(sup.get("carve") or {}).get("sigma_mm"))
                for name, rd in refs.items():
                    r = load(rd, key)
                    row[f"ref_{name}"] = None if (r is None or "error" in r) else est_of(r)[0]
                rows.append(row)
    cols = list(dict.fromkeys(c for r in rows for c in r))
    with open(sys.argv[1], "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, restval="")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows ->", sys.argv[1])


if __name__ == "__main__":
    main()
