"""MF3D EASY-single, stage 2a: why did the capture QA gate `E2_near_plane` reject scenes, and does the failure follow the object or the draw?  (docs/MF3D_SINGLE.md section 2)

CPU only.  Reads what every attempt of every scene kept: an accepted attempt under ROOT/{gen,T2,T6}/{specs,scans}/<sid>, a rejected attempt under ROOT/rejected/<sid>.a<k>/{gen,T2,T6}/...  Nothing is
rendered, no pipeline stage runs, no volume estimate is read, no image is opened: only the specs (camera poses, table objects, dish), the noise-free depth maps `gt/depth_clean` (the maps the gate's own
number is taken from) and the labelled ground-truth surface samples `gt/points.npz`.  The classification of the closest pixel is the one of `tools.valcap_e2cause` (imported, unchanged).

  scan    --root ROOT --out DIR [--sids "a b"] [--captures T2,T6]
          DIR/frames_all.tsv    one row per frame of every attempt and capture: ring, nominal and drawn elevation, distance, closest noise-free depth, level (fail < 0.06 m, warn < 0.10 m, ok),
                                and for the frames below 0.10 m the cause of the closest pixel (food_item | dish_rim | dish_well | table_object | table | mat | unlabelled), the object, the camera
          DIR/rings.tsv         one row per attempt, capture and ring: number of frames, closest and median depth, frames below 0.06 / 0.10 m
          DIR/attempts.tsv      one row per attempt and capture: verdict by the gate's own threshold, closest depth, the deciding frame and its cause, nearest approach of any camera centre to the food, the
                                dish, the table and a table object, the food (name, top, extent), the dish, the number of table objects and of tall ones (>= 5 cm)
          DIR/distractors.tsv   one row per attempt, capture and table object: name, distance from the dish axis, top, nearest approach of any camera centre
          DIR/meta.json         what was read and what was missing
  report  --in DIR --objects easy_objects.tsv --split easy_split_v2.tsv --out OUTDIR      the tables of the diagnosis (numbers from the files of `scan` only)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

FAIL_M = 0.06            # synth.qa_geom GEOM_THRESH["E2_near_m"]["fail"]
WARN_M = 0.10            # ... ["warn"]
TALL_M = 0.05            # a table object this tall counts as tall (docs/VAL_CAPTURE.md section 5)
N_STOCK = 24
ARM_DIR = {"T0": "gen", "T2": "T2", "T6": "T6"}
RING_NAME_T6 = {0: "15", 1: "30", 2: "50", 3: "70", 4: "top"}
LABEL_TABLE, LABEL_CLUTTER, LABEL_DISH = 252, 253, 254
FRAME_COLS = ["sid", "attempt", "accepted", "cap", "frame", "ring", "ring_el_deg", "el_deg", "dist_m", "raised_for_rim", "blocked_by", "min_depth_m", "level", "cause", "majority_cause", "obj_name", "obj_top_m",
              "obj_radius_m", "pt_height_m", "cam_height_m", "cam_radius_m", "cam_el_about_dish_deg", "nn_cam_gt_m", "nn_cam_gt_what", "radial_gap_m", "az_offset_deg"]
RING_COLS = ["sid", "attempt", "accepted", "cap", "ring", "n_frames", "min_depth_m", "median_depth_m", "n_below_006", "n_below_010", "median_cam_height_m", "median_dist_m"]
ATTEMPT_COLS = ["sid", "attempt", "accepted", "cap", "n_frames", "gate_fail", "min_depth_m", "deciding_frame", "deciding_ring", "deciding_ring_el_deg", "deciding_cause", "deciding_object", "deciding_object_top_m",
                "n_fail_frames", "n_warn_frames", "fail_rings", "min_cam_to_food_m", "min_cam_to_dish_m", "min_cam_to_table_m", "min_cam_to_distractor_m", "item_name", "item_category", "item_top_m", "item_rmax_m",
                "dish_kind", "dish_R_m", "dish_H_m", "median_dist_ring0_m", "n_distractors", "n_tall", "tall_names", "nearest_tall_cam_m", "nearest_tall_radius_m"]
DIS_COLS = ["sid", "attempt", "accepted", "cap", "idx", "name", "radius_m", "top_m", "glass", "fmt", "min_cam_dist_m", "min_cam_xy_m"]


# ------------------------------------------------------------------------------------------------------------------------ which attempts exist
def find_attempts(root, sids=None) -> list[dict]:
    """The accepted attempt of every scene with a done marker (capture dirs directly under ROOT) and every rejected attempt (ROOT/rejected/<sid>.a<k>[.<stamp>]/...)."""
    root = Path(root)
    out: list[dict] = []
    for f in sorted((root / "state" / "done").glob("s*.json")):
        d = json.loads(f.read_text())
        out.append({"sid": f.stem, "attempt": int(d["attempt"]), "accepted": True, "base": root})
    for d in sorted((root / "rejected").glob("s*.a*")):
        m = re.fullmatch(r"(s\d{6})\.a(\d+)(\.\d+)?", d.name)
        if m:
            out.append({"sid": m.group(1), "attempt": int(m.group(2)), "accepted": False, "base": d})
    keep = set(sids) if sids else None
    return [a for a in out if keep is None or a["sid"] in keep]


def capture_paths(a: dict, cap: str) -> tuple[Path, Path]:
    b = Path(a["base"]) / ARM_DIR[cap]
    return b / "scans" / a["sid"], b / "specs" / a["sid"] / "spec.json"


# ------------------------------------------------------------------------------------------------------------------------ frame metadata from the spec
def frame_meta(spec: dict, cap: str, n: int) -> dict[int, dict]:
    """Per frame index: ring (T6: 0..4 and its name; T2: `stock` for the first 24 frames, `low` after), nominal and drawn elevation, distance, whether the distance was raised for the rim clearance,
    the table object that blocked the first choice of azimuth.  Read from spec['lowring']['frames'] (slot = frame index); frames that are not described get empty fields."""
    meta: dict[int, dict] = {i: {"ring": "", "ring_el_deg": None, "el_deg": None, "dist_m": None, "raised": None, "blocked_by": None} for i in range(n)}
    lr = (spec or {}).get("lowring") or {}
    for f in lr.get("frames") or []:
        if f.get("dropped"):
            continue
        s = f.get("slot")
        if s is None or not (0 <= int(s) < n):
            continue
        if cap == "T6":
            ring = RING_NAME_T6.get(f.get("ring"), str(f.get("ring")))
        else:
            ring = "low"
        meta[int(s)] = {"ring": ring, "ring_el_deg": f.get("ring_el_deg", lr.get("el_deg")), "el_deg": f.get("el_deg"), "dist_m": f.get("dist_m"), "raised": f.get("raised_for_rim"),
                        "blocked_by": f.get("blocked_by")}
    if cap == "T2":
        for i in range(min(N_STOCK, n)):
            meta[i]["ring"] = "stock"
    return meta


# ------------------------------------------------------------------------------------------------------------------------ geometry per attempt
def _tree(P):
    from scipy.spatial import cKDTree
    return cKDTree(P) if len(P) else None


def min_dist(tree, centres) -> float | None:
    return float(tree.query(centres, k=1)[0].min()) if tree is not None and len(centres) else None


def distractor_rows(geo, centres: np.ndarray) -> list[dict]:
    """One record per table object of the scene: its name, distance from the dish axis, top, and the nearest approach (3-D, and horizontal) of any camera centre to its labelled surface samples."""
    rows = []
    for k, d in enumerate(geo.dis):
        P = geo.cl[geo.cl_group == k] if len(geo.cl) else np.zeros((0, 3))
        loc = d.get("location") or [None, None]
        t = _tree(P)
        t_xy = _tree(P[:, :2]) if len(P) else None
        rows.append({"idx": k, "name": d.get("name"), "radius_m": float(np.hypot(loc[0], loc[1])) if loc[0] is not None else None, "top_m": geo.dis_top[k], "glass": bool(d.get("glass")), "fmt": d.get("fmt"),
                     "min_cam_dist_m": min_dist(t, centres), "min_cam_xy_m": min_dist(t_xy, centres[:, :2]) if t_xy is not None else None})
    return rows


def class_min_dists(geo, centres: np.ndarray) -> dict:
    """Nearest approach of any camera centre to the food, the dish, the table and the table objects (labelled ground-truth samples; a lower bound of what the camera can see: the gate grades the visible depth)."""
    out = {}
    item_ids = set(geo.items)
    masks = {"food": np.isin(geo.lab, list(item_ids)), "dish": geo.lab == LABEL_DISH, "table": geo.lab == LABEL_TABLE, "distractor": geo.lab == LABEL_CLUTTER}
    for k, m in masks.items():
        out[k] = min_dist(_tree(geo.X[m]), centres) if m.any() else None
    return out


def depth_min_of_frame(scan: Path, i: int, fr: dict):
    dw, dh = int(fr["depthWidth"]), int(fr["depthHeight"])
    d = np.fromfile(scan / "gt" / "depth_clean" / f"{i:06d}.f32", "<f4").reshape(dh, dw)
    ok = np.isfinite(d) & (d > 0)
    return d, (float(d[ok].min()) if ok.any() else None)


def level_of(dmin) -> str:
    if dmin is None:
        return "na"
    return "fail" if dmin < FAIL_M else ("warn" if dmin < WARN_M else "ok")


def scan_capture(a: dict, cap: str, scan: Path, spec: dict) -> dict:
    """The frame, ring, attempt and distractor rows of ONE capture of ONE attempt."""
    from tools import valcap_e2cause as vc
    geo = vc.SceneGeo(scan, spec)
    c2w = np.array(spec["camera"]["c2w"], float)
    frames = geo.sc.frames
    n = len(frames)
    if len(c2w) != n:
        raise ValueError(f"{a['sid']} {cap}: {len(c2w)} spec poses but {n} frames")
    centres = c2w[:, :3, 3]
    meta = frame_meta(spec, cap, n)
    n_stock = N_STOCK if cap == "T2" else 0
    base = {"sid": a["sid"], "attempt": a["attempt"], "accepted": int(a["accepted"]), "cap": cap}
    frows, mins = [], []
    for i, fr in enumerate(frames):
        d, dmin = depth_min_of_frame(scan, i, fr)
        mins.append(dmin)
        cam = vc.cam_summary(c2w[i])
        m = meta[i]
        row = dict(base, frame=i, ring=m["ring"], ring_el_deg=m["ring_el_deg"], el_deg=m["el_deg"], dist_m=m["dist_m"], raised_for_rim=m["raised"], blocked_by=m["blocked_by"], min_depth_m=dmin, level=level_of(dmin),
                   cam_height_m=cam["height_m"], cam_radius_m=cam["radius_m"], cam_el_about_dish_deg=cam["elevation_deg_about_dish_centre"])
        if dmin is not None and dmin < WARN_M:
            rec = vc.frame_record(geo, i, d, geo.sc.K(i), c2w[i], geo.sc.image_size(i), n_stock=n_stock, thr=WARN_M)
            o = rec["object"] or {}
            row.update(cause=rec["cause"], majority_cause=rec["majority_cause"], obj_name=o.get("name") or o.get("kind"), obj_top_m=o.get("top_m"), obj_radius_m=o.get("radius_m") or o.get("r_max_m"),
                       pt_height_m=rec["point"]["height_m"], nn_cam_gt_m=rec["nearest_gt_sample_to_camera"]["dist_m"], nn_cam_gt_what=rec["nearest_gt_sample_to_camera"]["name"],
                       radial_gap_m=rec["radial_gap_camera_minus_point_m"], az_offset_deg=rec["azimuth_offset_deg"])
        frows.append(row)
    # rings
    rrows = []
    for ring in sorted({r["ring"] for r in frows}, key=lambda s: (str(s) == "", str(s))):
        sel = [r for r in frows if r["ring"] == ring and r["min_depth_m"] is not None]
        if not sel:
            continue
        v = np.array([r["min_depth_m"] for r in sel])
        dd = [r["dist_m"] for r in sel if r["dist_m"] is not None]
        rrows.append(dict(base, ring=ring, n_frames=len(sel), min_depth_m=float(v.min()), median_depth_m=float(np.median(v)), n_below_006=int((v < FAIL_M).sum()), n_below_010=int((v < WARN_M).sum()),
                          median_cam_height_m=float(np.median([r["cam_height_m"] for r in sel])), median_dist_m=float(np.median(dd)) if dd else None))
    # attempt
    valid = [(r["min_depth_m"], r) for r in frows if r["min_depth_m"] is not None]
    dmin_all, dec = min(valid, key=lambda t: t[0]) if valid else (None, None)
    dis = distractor_rows(geo, centres)
    tall = [d for d in dis if d["top_m"] is not None and d["top_m"] >= TALL_M]
    cm = class_min_dists(geo, centres)
    it = next(iter(geo.items.values()), {})
    iid = next(iter(geo.items), None)
    st = geo.item_stats.get(iid, {}) if iid is not None else {}
    r0 = [r["dist_m"] for r in frows if r["ring"] == ("15" if cap == "T6" else "low") and r["dist_m"] is not None]
    nt = min(tall, key=lambda d: d["min_cam_dist_m"] if d["min_cam_dist_m"] is not None else 9.0) if tall else None
    arow = dict(base, n_frames=n, gate_fail=int(dmin_all is not None and dmin_all < FAIL_M), min_depth_m=dmin_all, deciding_frame=dec["frame"] if dec else None, deciding_ring=dec["ring"] if dec else None,
                deciding_ring_el_deg=dec["ring_el_deg"] if dec else None, deciding_cause=dec.get("cause") if dec else None, deciding_object=dec.get("obj_name") if dec else None,
                deciding_object_top_m=dec.get("obj_top_m") if dec else None, n_fail_frames=sum(1 for r in frows if r["level"] == "fail"), n_warn_frames=sum(1 for r in frows if r["level"] == "warn"),
                fail_rings=",".join(sorted({str(r["ring"]) for r in frows if r["level"] == "fail"})), min_cam_to_food_m=cm["food"], min_cam_to_dish_m=cm["dish"], min_cam_to_table_m=cm["table"],
                min_cam_to_distractor_m=cm["distractor"], item_name=it.get("name"), item_category=it.get("category"), item_top_m=st.get("top_m"), item_rmax_m=st.get("r_max_m"),
                dish_kind=geo.cont.get("kind"), dish_R_m=float(geo.cont["R"]), dish_H_m=float(geo.cont["H"]), median_dist_ring0_m=float(np.median(r0)) if r0 else None, n_distractors=len(dis), n_tall=len(tall),
                tall_names=",".join(str(d["name"]) for d in tall), nearest_tall_cam_m=nt["min_cam_dist_m"] if nt else None, nearest_tall_radius_m=nt["radius_m"] if nt else None)
    drows = [dict(base, **d) for d in dis]
    return {"frames": frows, "rings": rrows, "attempt": arow, "distractors": drows}


# ------------------------------------------------------------------------------------------------------------------------ run over a root
def fmt(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.5g}" if abs(v) < 1e5 else f"{v:.1f}"
    return str(v)


def write_tsv(path, rows: list[dict], cols: list[str]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join(fmt(r.get(c)) for c in cols) + "\n")


def run_scan(root, out, sids=None, captures=("T2", "T6"), log=print) -> dict:
    atts = find_attempts(root, sids)
    F, R, A, D = [], [], [], []
    meta = {"root": str(root), "n_attempts": len(atts), "captures": list(captures), "missing": [], "errors": []}
    for a in atts:
        for cap in captures:
            scan, spec_p = capture_paths(a, cap)
            if not (scan / "gt.json").exists() or not spec_p.exists():
                meta["missing"].append(f"{a['sid']} a{a['attempt']} {cap}")
                continue
            try:
                r = scan_capture(a, cap, scan, json.loads(spec_p.read_text()))
            except Exception as e:      # noqa: BLE001
                meta["errors"].append(f"{a['sid']} a{a['attempt']} {cap}: {type(e).__name__}: {e}")
                continue
            F += r["frames"]
            R += r["rings"]
            A.append(r["attempt"])
            D += r["distractors"]
        log(f"{a['sid']} a{a['attempt']} ({'accepted' if a['accepted'] else 'rejected'}) read")
    write_tsv(Path(out) / "frames_all.tsv", F, FRAME_COLS)
    write_tsv(Path(out) / "rings.tsv", R, RING_COLS)
    write_tsv(Path(out) / "attempts.tsv", A, ATTEMPT_COLS)
    write_tsv(Path(out) / "distractors.tsv", D, DIS_COLS)
    meta.update(n_frame_rows=len(F), n_attempt_rows=len(A), n_distractor_rows=len(D))
    (Path(out) / "meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    return meta


# ------------------------------------------------------------------------------------------------------------------------ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("scan")
    p.add_argument("--root", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--sids", default="")
    p.add_argument("--captures", default="T2,T6")
    p = sp.add_parser("report")
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--objects", required=True)
    p.add_argument("--split", required=True)
    p.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "scan":
        m = run_scan(a.root, a.out, a.sids.split() or None, tuple(c for c in a.captures.split(",") if c))
        print(f"mf3_e2diag scan: {m['n_attempts']} attempts, {m['n_attempt_rows']} capture rows, {m['n_frame_rows']} frames, {len(m['missing'])} missing, {len(m['errors'])} errors")
        for e in m["errors"][:10]:
            print("ERROR", e)
        return 1 if m["errors"] else 0
    if a.cmd == "report":
        from tools import mf3_e2report
        mf3_e2report.report(a.inp, a.objects, a.split, a.out)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
