"""VAL capture: object-level view of the E2_near_plane failures of the validation set (docs/VAL_CAPTURE.md section 5; the set is NOT sealed).

Input: the finished T2 scans / specs ($S/valcap/T2) and the cause records of `eval.valcap e2cause` (e2_causes.json).  For EVERY distractor (table object) of EVERY scene with a T2 scan: its kind, height (highest labelled
surface sample above the table), distance of its footprint centre from the dish axis, and the closest approach of the 8 low camera centres to its labelled surface samples (3-D distance, horizontal distance, camera height
minus object top at that frame); whether it is the object that decided an E2 failure.  Aggregates answer: which kinds, which heights, which approach distances trip the gate, and how large the clearance of the passing scenes is.
Numbers only (+ nothing is rendered).  Run:  python -m tools.valcap_e2report --manifest M --out $S/valcap --e2cause J --dest DIR
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

TALL_M = 0.05                    # a distractor whose highest sample is >= 5 cm above the table is "tall" (flat: cutlery, napkin, phone, board)
APPROACH_BINS = (0.0, 0.06, 0.10, 0.15, 0.25, 9.9)
RADIUS_BINS = (0.0, 0.20, 0.25, 0.30, 0.35, 0.40, 9.9)
N_STOCK = 24


def _bin(x: float, edges) -> str:
    for lo, hi in zip(edges[:-1], edges[1:]):
        if lo <= x < hi:
            return f"{lo:.2f}-{hi:.2f}" if hi < 9 else f">={lo:.2f}"
    return "?"


def scene_distractors(sid: str, scan, spec: dict, caused_idx: set[int]) -> dict:
    from scipy.spatial import cKDTree
    from tools.valcap_e2cause import SceneGeo
    geo = SceneGeo(scan, spec)
    c2w = np.array(spec["camera"]["c2w"], float)
    cams = c2w[N_STOCK:, :3, 3]
    ring = {"radius_m": [float(np.hypot(c[0], c[1])) for c in cams], "height_m": [float(c[2]) for c in cams]}
    out = []
    for k, d in enumerate(geo.dis):
        X = geo.cl[geo.cl_group == k] if len(geo.cl) else np.zeros((0, 3))
        rec = {"index": k, "name": d.get("name"), "fmt": d.get("fmt"), "glass": bool(d.get("glass")), "radius_m": float(np.hypot(*d["location"][:2])), "top_m": geo.dis_top[k], "n_samples": int(len(X)),
               "decided_e2_failure": k in caused_idx}
        if len(X) and len(cams):
            t = cKDTree(X)
            dist, ix = t.query(cams)
            j = int(np.argmin(dist))
            dxy = np.hypot(*(cams[:, None, :2] - X[None, ::max(1, len(X) // 3000), :2]).transpose(2, 0, 1)).min(1)
            rec.update(approach_3d_m=float(dist[j]), approach_xy_m=float(dxy.min()), approach_frame=N_STOCK + j, cam_height_at_approach_m=float(cams[j, 2]),
                       cam_minus_top_m=(float(cams[j, 2]) - rec["top_m"]) if rec["top_m"] is not None else None, cam_radius_at_approach_m=float(np.hypot(*cams[j, :2])))
        else:
            rec.update(approach_3d_m=None, approach_xy_m=None, approach_frame=None, cam_height_at_approach_m=None, cam_minus_top_m=None, cam_radius_at_approach_m=None)
        out.append(rec)
    return {"ring": ring, "distractors": out}


def run(acc: list[dict], out_root, e2cause: dict, arm: str = "T2") -> dict:
    scenes: dict = {}
    for r in acc:
        sid = r["scene"]
        ec = e2cause["scenes"].get(sid)
        scan, spec_f = Path(out_root) / arm / "scans" / sid, Path(out_root) / arm / "specs" / sid / "spec.json"
        if ec is None or not (scan / "gt.json").exists() or not spec_f.exists():
            continue
        caused = {int(f["object"]["index"]) for f in ec["frames"] if f["level"] == "fail" and f.get("cause") == "table_object" and (f.get("object") or {}).get("index") is not None}
        rec = scene_distractors(sid, scan, json.loads(spec_f.read_text()), caused)
        rec.update(e2_failed=bool(ec["e2_failed"]), recipe=ec["recipe"], n_items=ec["n_items"])
        scenes[sid] = rec
    inst = [dict(d, sid=s, e2_failed=v["e2_failed"]) for s, v in scenes.items() for d in v["distractors"]]
    tall = [d for d in inst if d["top_m"] is not None and d["top_m"] >= TALL_M]
    flat = [d for d in inst if d["top_m"] is not None and d["top_m"] < TALL_M]

    def tab(items, keyfn):
        g: dict = {}
        for d in items:
            e = g.setdefault(str(keyfn(d)), {"n": 0, "decided_e2_failure": 0, "approach_lt_0.10": 0})
            e["n"] += 1
            e["decided_e2_failure"] += bool(d["decided_e2_failure"])
            e["approach_lt_0.10"] += bool(d["approach_3d_m"] is not None and d["approach_3d_m"] < 0.10)
        return {k: g[k] for k in sorted(g)}

    def q(v):
        v = sorted(x for x in v if x is not None)
        return None if not v else {"n": len(v), "min": v[0], "p10": v[int(0.1 * (len(v) - 1))], "median": v[len(v) // 2], "max": v[-1]}
    ring_r = [x for v in scenes.values() for x in v["ring"]["radius_m"]]
    ring_h = [x for v in scenes.values() for x in v["ring"]["height_m"]]
    notf = [d for d in tall if not d["decided_e2_failure"]]
    sc_tall = Counter(min(sum(1 for d in v["distractors"] if d["top_m"] is not None and d["top_m"] >= TALL_M), 2) for v in scenes.values())
    sc_fail = Counter(min(sum(1 for d in v["distractors"] if d["top_m"] is not None and d["top_m"] >= TALL_M), 2) for v in scenes.values() if v["e2_failed"])
    return {"tall_threshold_m": TALL_M, "n_scenes": len(scenes), "n_distractors": len(inst), "n_tall": len(tall), "n_flat": len(flat),
            "low_camera_ring": {"radius_m": q(ring_r), "height_m": q(ring_h)},
            "by_kind": tab(inst, lambda d: d["name"]), "by_height_class": {"tall": tab(tall, lambda d: "tall")["tall"] if tall else {}, "flat": tab(flat, lambda d: "flat")["flat"] if flat else {}},
            "tall_by_footprint_radius": tab(tall, lambda d: _bin(d["radius_m"], RADIUS_BINS)), "tall_by_approach_3d": tab([d for d in tall if d["approach_3d_m"] is not None], lambda d: _bin(d["approach_3d_m"], APPROACH_BINS)),
            "flat_by_approach_3d": tab([d for d in flat if d["approach_3d_m"] is not None], lambda d: _bin(d["approach_3d_m"], APPROACH_BINS)),
            "approach_3d_m_of_tall_that_decided_a_failure": q([d["approach_3d_m"] for d in tall if d["decided_e2_failure"]]),
            "approach_3d_m_of_tall_that_did_not": q([d["approach_3d_m"] for d in notf]),
            "approach_xy_m_of_tall_that_decided_a_failure": q([d["approach_xy_m"] for d in tall if d["decided_e2_failure"]]),
            "approach_xy_m_of_tall_that_did_not": q([d["approach_xy_m"] for d in notf]),
            "camera_minus_top_m_of_tall_that_decided_a_failure": q([d["cam_minus_top_m"] for d in tall if d["decided_e2_failure"]]),
            "scenes_by_number_of_tall_distractors": {"all": {str(k): sc_tall.get(k, 0) for k in (0, 1, 2)}, "e2_failed": {str(k): sc_fail.get(k, 0) for k in (0, 1, 2)}},
            "flat_distractors_that_decided_a_failure": sum(1 for d in flat if d["decided_e2_failure"]), "scenes": {s: scenes[s] for s in sorted(scenes)}}


def markdown(r: dict) -> str:
    f = lambda x: "n/a" if not x else f"min {x['min']:.3f}, p10 {x['p10']:.3f}, median {x['median']:.3f}, max {x['max']:.3f} (n {x['n']})"      # noqa: E731
    L = ["# E2_near_plane at the level of the table objects (validation set, T2 captures)", "",
         f"* {r['n_scenes']} scenes, {r['n_distractors']} table objects (distractors): {r['n_tall']} tall (highest sample >= {r['tall_threshold_m'] * 100:.0f} cm), {r['n_flat']} flat; a flat object decided a failure in {r['flat_distractors_that_decided_a_failure']} scenes",
         f"* the 8 low camera centres of all scenes: distance from the dish axis {f(r['low_camera_ring']['radius_m'])} m; height above the table {f(r['low_camera_ring']['height_m'])} m",
         f"* tall objects that decided a failure: closest approach of a low camera centre (3-D) {f(r['approach_3d_m_of_tall_that_decided_a_failure'])} m; horizontal {f(r['approach_xy_m_of_tall_that_decided_a_failure'])} m; camera height minus object top {f(r['camera_minus_top_m_of_tall_that_decided_a_failure'])} m",
         f"* tall objects that did NOT decide a failure: closest approach (3-D) {f(r['approach_3d_m_of_tall_that_did_not'])} m; horizontal {f(r['approach_xy_m_of_tall_that_did_not'])} m",
         f"* scenes by number of tall objects {r['scenes_by_number_of_tall_distractors']['all']} (key 2 = two or more); of the E2-failed scenes {r['scenes_by_number_of_tall_distractors']['e2_failed']}", "",
         "## By kind (all objects)", "", "| kind | n | decided an E2 failure | closest approach < 0.10 m |", "|---|---|---|---|"]
    L += [f"| {k} | {v['n']} | {v['decided_e2_failure']} | {v['approach_lt_0.10']} |" for k, v in r["by_kind"].items()]
    for title, key in (("Tall objects by distance of the footprint centre from the dish axis (m)", "tall_by_footprint_radius"), ("Tall objects by closest approach of a low camera centre, 3-D (m)", "tall_by_approach_3d"),
                       ("Flat objects by closest approach of a low camera centre, 3-D (m)", "flat_by_approach_3d")):
        L += ["", f"## {title}", "", "| bin | n | decided an E2 failure | closest approach < 0.10 m |", "|---|---|---|---|"]
        L += [f"| {k} | {v['n']} | {v['decided_e2_failure']} | {v['approach_lt_0.10']} |" for k, v in r[key].items()]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--e2cause", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--arm", default="T2")
    a = ap.parse_args(argv)
    from eval import confirmcap as cc
    from eval import valcap as vc
    with vc.patched():
        acc = vc.accepted_plate_val(cc.read_jsonl(a.manifest))
    res = run(acc, a.out, json.loads(Path(a.e2cause).read_text()), a.arm)
    d = Path(a.dest)
    d.mkdir(parents=True, exist_ok=True)
    (d / "e2_report.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
    (d / "e2_report.md").write_text(markdown(res))
    print(f"{res['n_scenes']} scenes, {res['n_distractors']} distractors ({res['n_tall']} tall); by_kind {({k: v['decided_e2_failure'] for k, v in res['by_kind'].items()})}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
