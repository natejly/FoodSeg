"""Truth for the instance-aware merge study: for every logged touching same-name pair of a run (merge.pairs of a final_synth_run rung), the majority GT
instance under each label's points (lift.npz xyz / lift_label of the run dir vs gt/points.npz, <= 4 mm) and the pair's truth (same GT instance or not).

    python -m eval.merge_truth RUN_ROOT RUNG DS_SCENES_GLOB OUT.json      e.g. out/m3_v3_sam R2m0sam '/.../nvpilot_v3/*/scans/s*' pairs_truth.json
Uses GT only to LABEL pairs for the study, never in the rule.
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


def seam_3d(xyz, lab, a, b, plane, r=0.004):
    """3D seam features (study only; plane = GT table plane): valley depth of the contact below the lower item top, and the normal break at the seam."""
    pa, pb = xyz[lab == a], xyz[lab == b]
    ta, tb = cKDTree(pa), cKDTree(pb)
    ca = pa[tb.query(pa)[0] <= r]
    cb = pb[ta.query(pb)[0] <= r]
    C = np.concatenate([ca, cb])
    if len(C) < 10:
        return {"valley_mm": None, "valley_rel": None, "ang": None}
    h = lambda p: p @ plane[0] - plane[1]
    top = min(np.percentile(h(pa), 90), np.percentile(h(pb), 90))
    valley = top - np.median(h(C))
    cen = C.mean(0)

    def nrm(p):
        q = p[np.linalg.norm(p - cen, axis=1) < 0.008]
        if len(q) < 10:
            return None
        n = np.linalg.svd(q - q.mean(0))[2][2]
        return n if n @ plane[0] > 0 else -n
    na_, nb_ = nrm(pa), nrm(pb)
    ang = float(np.degrees(np.arccos(np.clip(na_ @ nb_, -1, 1)))) if na_ is not None and nb_ is not None else None
    return {"valley_mm": 1e3 * float(valley), "valley_rel": float(valley / max(top, 1e-3)), "ang": ang}


def main() -> None:
    root, rung, pat, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
    SD = {Path(p).name: Path(p) for p in glob.glob(pat) if ".tmp" not in p}
    rows = []
    for f in sorted((root / rung).glob("*.json")):
        j = json.loads(f.read_text())
        pairs = (j.get("merge") or {}).get("pairs") or []
        if not pairs:
            continue
        sc = j["scene"]
        z = np.load(root / "scans" / sc / "lift.npz")
        xyz, lab = z["xyz"].astype(float), z["lift_label"].astype(int)
        tp = json.loads((SD[sc] / "gt.json").read_text())["table_plane_arkit"]
        pn = np.array(tp["normal"], float)
        pn /= np.linalg.norm(pn)
        plane = (pn, float(pn @ np.array(tp["point"], float)))
        g = np.load(SD[sc] / "gt/points.npz")
        tree, lg = cKDTree(g["xyz"]), g["label"]
        info = {}
        for k in {p["a"] for p in pairs} | {p["b"] for p in pairs}:
            p = xyz[lab == k]
            dd, jj = tree.query(p[:: max(len(p) // 600, 1)])
            gl = lg[jj][(dd < 0.004) & (lg[jj] > 0) & (lg[jj] < 252)]
            if len(gl):
                c = np.bincount(gl)
                info[k] = (int(c.argmax()), float(c.max() / len(gl)), int((lab == k).sum()))
            else:
                info[k] = (-1, 0.0, int((lab == k).sum()))
        for p in pairs:
            ga, gb = info[p["a"]], info[p["b"]]
            rows.append({**p, "scene": sc, "gtA": ga[0], "gtB": gb[0], "purA": ga[1], "purB": gb[1], "nA": ga[2], "nB": gb[2],
                         "same": bool(ga[0] == gb[0] and ga[0] > 0), **seam_3d(xyz, lab, p["a"], p["b"], plane)})
    out.write_text(json.dumps(rows, default=float))
    print(len(rows), "pairs;", sum(r["same"] for r in rows), "same GT instance")


if __name__ == "__main__":
    main()
