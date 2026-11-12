"""Safety check: single-item scans must be unchanged with the learned correction enabled.

    python -m synth_learn.rm_safety --ckpt model_sam.pkl --out DIR [--results ROOT_OF_final3_RESULTS]

Applies the checkpoint (synth_learn.apply, gate = >= 2 kept items) to the stored run_meal results of the single-item sets (eval.mf3d_e2e_run `A/orbit/<key>.json`, GT masks, oracle name):
MF3D held-out 63, NV-3D clean 99, NV-3D drifted test half 41 (= drifted minus the 58 dev keys).  Reports per set: scans, scans with >= 2 kept items (the gate would be active),
median APE of run_meal and of run_meal + correction (est = sum of volume_ml over items with an envelope, as eval.real_defaults_stats), and the number of scans whose volume changed.
The stored results are from a different pipeline snapshot than the checkpoint's (version check forced: the gate, not the version, is what is being tested).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from synth_learn import apply as AP

P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
RES = P / "resume_plated/out/reg_code_final3"
KEYS = P / "resume_final/devA"
SCANS = {"mf3d": P / "data/metafood3d/e2e_scans", "nvc": P / "data/nv3d_e2e/scans", "nvd": P / "data/nv3d_e2e/scans_dd"}


def keys_of(name: str, kind: str, scans: Path) -> list[str]:
    allk = sorted(d.name for d in (scans / "orbit").iterdir() if (d / "gt.json").exists())
    if name == "mf3d_heldout63":
        return sorted(set((KEYS / "keys_mf3d_heldout.txt").read_text().strip().split(",")) & set(allk))
    if name == "nvd_test41":
        dev = set((KEYS / "keys_nvd_dev.txt").read_text().strip().split(","))
        return [k for k in allk if k not in dev]
    return allk


def main(argv=None) -> None:
    from eval import real_defaults_stats as RS
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--results", type=Path, default=RES)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    rows, summ = [], {}
    for name, kind in (("mf3d_heldout63", "mf3d"), ("nvc99", "nvc"), ("nvd_test41", "nvd")):
        e0, e1, n_gate, changed = [], [], 0, 0
        for k in keys_of(name, kind, SCANS[kind]):
            g = json.loads((SCANS[kind] / "orbit" / k / "gt.json").read_text())
            t = RS.truth_of(kind, g)
            j = RS.load(a.results / kind / "F", k)
            if j is None or t is None or not t > 0:
                continue
            res = j["result"]
            its = [i for i in res.get("items", []) if (i.get("volume_envelope_ml") or 0) > 0]
            if not its:
                continue
            out = AP.apply_result(res, a.ckpt, None, force=True)
            v0 = sum(i["volume_ml"] for i in out["items"] if (i.get("volume_envelope_ml") or 0) > 0)
            v1 = sum(i["volume_learned_ml"] for i in out["items"] if (i.get("volume_envelope_ml") or 0) > 0)
            gate = len(res["items"]) >= 2
            n_gate += gate
            changed += int(abs(v1 - v0) > 1e-9)
            e0.append(100 * (v0 / t - 1))
            e1.append(100 * (v1 / t - 1))
            rows.append({"set": name, "key": k, "n_items": len(res["items"]), "truth_ml": t, "run_meal_ml": v0, "with_correction_ml": v1, "gate_active": gate})
        e0, e1 = np.array(e0), np.array(e1)
        summ[name] = {"scans": len(e0), "scans_with_>=2_items": int(n_gate), "scans_changed": changed, "median_APE_run_meal_%": float(np.median(np.abs(e0))) if len(e0) else None,
                      "median_APE_with_correction_%": float(np.median(np.abs(e1))) if len(e1) else None}
        print(name, summ[name])
    (a.out / "safety.json").write_text(json.dumps(summ, indent=1))
    import csv
    with open(a.out / "safety_scans.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["set"])
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
