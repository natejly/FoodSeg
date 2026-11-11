"""Collect gap variants, the real run_meal RM0 rows and SAM-mask rows into one small JSON (plain python, cluster).

    python -m eval.synthstack_gap_collect ROOT_DIR DS OUT.json
ROOT_DIR = resume_synthstack/out ; reads gap_DS/<variant>/<scene>.json, gap_DS/gt/<scene>.json, rm0_DS/scans/*/result.json, sam_DS/<variant>/*.json, sam_DS/scans/*/result_sam.json
"""
import json
import sys
from pathlib import Path


def variants(root: Path) -> dict:
    out = {}
    if not root.exists():
        return out
    for v in sorted(p for p in root.iterdir() if p.is_dir() and p.name not in ("gt", "scans")):
        out[v.name] = {f.stem: json.loads(f.read_text()) for f in sorted(v.glob("s*.json"))}
    return out


def main() -> None:
    out_dir, ds, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    res = {"gap": variants(out_dir / f"gap_{ds}"), "sam_gap": variants(out_dir / f"sam_{ds}"), "rm0": {}, "rm_sam": {}, "gt": {}}
    g = out_dir / f"gap_{ds}" / "gt"
    for f in sorted(g.glob("s*.json")) if g.exists() else []:
        res["gt"][f.stem] = json.loads(f.read_text())
    for p in sorted((out_dir / f"rm0_{ds}" / "scans").glob("s*/result.json")):
        r = json.loads(p.read_text())
        res["rm0"][p.parent.name] = [{k: it.get(k) for k in ("id", "name", "volume_ml", "volume_envelope_ml", "n_points")} for it in r["items"]]
    for p in sorted((out_dir / f"sam_{ds}" / "scans").glob("s*/result_sam.json")):
        r = json.loads(p.read_text())
        res["rm_sam"][p.parent.name] = [{k: it.get(k) for k in ("id", "name", "volume_ml", "volume_envelope_ml", "n_points")} for it in r["items"]]
    out.write_text(json.dumps(res))
    print({k: len(v) for k, v in res.items()}, {k: len(v) for k, v in res["gap"].items()})


if __name__ == "__main__":
    main()
