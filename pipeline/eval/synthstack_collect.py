"""Collect per-item rows of a synthstack_run root into one small JSON (plain python, runs on the cluster).

    python -m eval.synthstack_collect ROOT OUT.json
"""
import json
import sys
from pathlib import Path

KEEP = ("id", "name", "gt_ml", "ship_auto_ml", "ship_model_ml", "ship_raw_ml", "ship_plane_ml", "ship_auto_used", "ship_why", "ship_sigma_mm", "amodal_add_ml", "a_obs_cm2", "kind",
        "stack_frac_any", "volume_envelope_ml", "n_points")


def main() -> None:
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    rows, pe = [], {}
    for p in sorted((root / "scans").glob("s*/result.json")):
        r = json.loads(p.read_text())
        pe[p.parent.name] = {k: v for k, v in r.get("pose_err", {}).items()}
        for it in r["items"]:
            rows.append({"scene": p.parent.name, **{k: it.get(k) for k in KEEP}})
    out.write_text(json.dumps({"rows": rows, "pose_err": pe}))
    print(len(rows), "items", len(pe), "scenes")


if __name__ == "__main__":
    main()
