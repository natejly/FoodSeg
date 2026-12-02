"""3D instance-segmentation benchmark scorer (segbench).

INPUT FORMAT (prediction, per scene)
  <scene>.seg.npz   xyz (N,3) float32 metres, world frame (same frame as the GT cloud)
                    label (N,) int32: 0 = background/unassigned, >0 = predicted instance id
  <scene>.seg.json  optional {"instances": {id: {"name": str, "volume_ml": float}}}
  A foodscan <scene>.lift.npz (+ <scene>.json) is accepted transparently: `from_lift` keeps ids < 252, maps 253 (clutter) and
  254 (container) to 0, takes names from the 'instances' JSON and volumes from items[] of the run json.  `convert_run_dir`
  converts a whole run dir.  Run dirs may have one extra subdir level (auto-detected, or --pred-subdir).

GT (per scan dir): gt.json items[] {id,name,volume_ml,...}; gt/points.npz xyz (M,3), label (M,) uint8.
  Labels 1..K = food items (ids from gt.json).  Non-food labels: 252 = TABLE (synth/qa_common.py: TABLE_ID=252; also
  synth/finalize.py "252 table"), 253 = clutter/distractor, 254 = container.  They are not GT items; predicted points landing
  on them count as leakage / false positives for the 'extra' logic.  (Frame alignment pred<->GT is assumed, not verified;
  the scorer reports the median GT->pred nearest-neighbour distance and warns when the bboxes do not overlap or it is huge.)

METHOD
  Evaluation is on the GT cloud: every GT point takes the label of its nearest pred point within --tol-mm (default 6 mm),
  else it is unassigned (0).  NN-from-GT is robust to the pred/GT density difference (no per-point-count bias), and penalises
  missing coverage because uncovered GT points are unassigned.  Pred instance P_j = GT points (food or not) assigned j, so
  leaking onto table/plate enlarges the union.  IoU(i,j) = |G_i & P_j| / |G_i | P_j|.
  Reverse transfer (pred point -> nearest GT point within tol) gives each instance a 'leak' (fraction of its points whose GT label is
  not a food item) and its majority GT class, used for 'extra'.

PER-ITEM OUTCOME (first rule that fires; thresholds are module constants)
  1 missed : best IoU < MISS_IOU or fraction of the item's points assigned to any instance < FRAC_HOLD
  2 merged : the item's best pred (max overlap) is a 'merge pred': one that holds >= FRAC_HOLD of >= 2 GT items; every item that
             holds >= FRAC_HOLD of that pred is merged (assigned to all items involved)
  3 split  : >= 2 pred instances each hold >= FRAC_HOLD of the item's points
  4 clean  : best IoU >= CLEAN_IOU (rules above did not fire)
  5 poor   : otherwise
  extra (per scene): unmatched pred (not in the Hungarian matching at IoU > 0.5) with >= MIN_PRED_PTS points whose majority
  reverse label is non-food or none.
  mIoU = Hungarian-matched IoU summed / n_gt (unmatched GT = 0).  PQ/SQ/RQ at IoU > 0.5; FP = unmatched preds with
  >= MIN_PRED_PTS pred points or GT-domain points.
  Name accuracy: matched pairs (IoU>=0.5): exact (lower/strip) and substring either way; NaN when pred has no names.
  Volume: APE for matched items ('matched-only', NaN if unmatched); 'strict' counts unmatched GT items as 100.
  Contacts: contact zone of a = GT pts of a within --contact-mm of GT pts of b; score = fraction assigned to a's best-match
  pred; pair_separated = best preds distinct and both fractions >= 0.5.  Contacts come from the manifest, else (auto) GT pairs
  with any points within AUTO_CONTACT_MM (source 'auto').

MANIFEST: {"scenes": {scene: {"stratum","kind","contacts":[[a,b],..],"scan_dir"}}} or a list of records with "scene" key.
CLI: python -m eval.segbench_score --pred DIR --scenes LIST --manifest M.json --out OUT [--baseline DIR] [--scan-root DIR]
     [--tol-mm 6] [--contact-mm 10] [--boot 2000] [--pred-subdir S] [--min-pred-pts 30] [--gt-visible]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree

try:
    from eval.honest_metric import boot_median
except Exception:  # pragma: no cover
    boot_median = None

FRAC_HOLD = 0.20
MISS_IOU = 0.10
CLEAN_IOU = 0.50
MIN_PRED_PTS = 30
AUTO_CONTACT_MM = 3.0
NAN = float("nan")
OUTCOMES = ("clean", "merged", "split", "missed", "poor")


# ------------------------------------------------------------------ adapters / io
def from_lift(lift_npz, run_json=None) -> dict:
    """foodscan lift npz (+ optional run json) -> {'xyz','label','instances'} in seg format."""
    z = np.load(lift_npz, allow_pickle=False)
    xyz = np.asarray(z["xyz"], np.float32)
    lab = np.asarray(z["lift_label"]).astype(np.int32)
    lab = np.where((lab > 0) & (lab < 252), lab, 0).astype(np.int32)
    inst = {}
    if "instances" in z.files:
        try:
            raw = json.loads(str(z["instances"]))
            for k, v in raw.items():
                if 0 < int(k) < 252:
                    inst[str(int(k))] = {"name": (v or {}).get("name") if isinstance(v, dict) else str(v)}
        except Exception:
            pass
    if run_json is not None and Path(run_json).exists():
        for it in json.loads(Path(run_json).read_text()).get("items", []):
            k = str(int(it["id"]))
            if int(k) < 252:
                d = inst.setdefault(k, {})
                if d.get("name") is None and it.get("name") is not None:
                    d["name"] = it["name"]
                if it.get("volume_ml") is not None:
                    d["volume_ml"] = float(it["volume_ml"])
    return {"xyz": xyz, "label": lab, "instances": inst}


def save_seg(path_stem, pred: dict) -> None:
    np.savez_compressed(str(path_stem) + ".seg.npz", xyz=pred["xyz"].astype(np.float32), label=pred["label"].astype(np.int32))
    Path(str(path_stem) + ".seg.json").write_text(json.dumps({"instances": pred.get("instances", {})}))


def convert_run_dir(run_dir, out_dir) -> list[str]:
    """Convert every <scene>.lift.npz under run_dir (recursive) to <out_dir>/<scene>.seg.npz/.json."""
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    done = []
    for f in sorted(Path(run_dir).rglob("*.lift.npz")):
        sc = f.name[:-len(".lift.npz")]
        save_seg(out / sc, from_lift(f, f.with_name(sc + ".json")))
        done.append(sc)
    return done


def find_pred(pred_dir, scene, subdir=None):
    """-> (path, kind) or (None, None). Looks in pred_dir[/subdir] then one level of subdirs."""
    base = Path(pred_dir) / subdir if subdir else Path(pred_dir)
    cands = [base]
    if not subdir:
        cands += sorted(p for p in base.glob("*") if p.is_dir())
    for d in cands:
        for suf, kind in ((".seg.npz", "seg"), (".lift.npz", "lift")):
            if (d / (scene + suf)).exists():
                return d / (scene + suf), kind
    return None, None


def load_pred(pred_dir, scene, subdir=None):
    p, kind = find_pred(pred_dir, scene, subdir)
    if p is None:
        return None
    if kind == "lift":
        return from_lift(p, p.with_name(scene + ".json"))
    z = np.load(p)
    pred = {"xyz": np.asarray(z["xyz"], np.float32), "label": np.asarray(z["label"]).astype(np.int32), "instances": {}}
    j = p.with_name(scene + ".seg.json")
    if j.exists():
        pred["instances"] = json.loads(j.read_text()).get("instances", {})
    return pred


def hidden_mask(sd: Path, xyz, lab) -> np.ndarray:
    """True for GT item points that no frame of the scan sees (gt/underside.npz hidden_<id>, stored in the WORLD frame; points.npz is ARKit frame:
    p_arkit = world_to_arkit @ p_world, verified bit-exact on the pilot scenes).  All-False when the files are missing."""
    hid = np.zeros(len(lab), bool)
    up, gj = sd / "gt" / "underside.npz", sd / "gt.json"
    if not (up.exists() and gj.exists()):
        return hid
    w2a = json.loads(gj.read_text()).get("world_to_arkit")
    if w2a is None:
        return hid
    W = np.asarray(w2a, float)
    u = np.load(up)
    for k in u.files:
        if not k.startswith("hidden_"):
            continue
        i = int(k.split("_")[1])
        idx = np.flatnonzero(lab == i)
        if not len(idx) or not len(u[k]):
            continue
        h = (u[k].astype(float) @ W[:3, :3].T + W[:3, 3])
        d, nn = cKDTree(xyz[idx].astype(float)).query(h)    # each hidden sample is one of the item's GT samples (distance ~0)
        hid[idx[nn[d < 1e-4]]] = True
    return hid


def load_gt(scan_dir, visible_only=False) -> dict:
    """visible_only: drop item GT points that no camera frame sees (undersides, hidden contact), so recall is not capped by unobservable surface."""
    sd = Path(scan_dir)
    z = np.load(sd / "gt" / "points.npz")
    xyz, lab = np.asarray(z["xyz"], np.float32), np.asarray(z["label"]).astype(np.int32)
    if visible_only:
        keep = ~hidden_mask(sd, xyz, lab)
        xyz, lab = xyz[keep], lab[keep]
    items = []
    if (sd / "gt.json").exists():
        items = [dict(it) for it in json.loads((sd / "gt.json").read_text()).get("items", [])]
    if not items:
        items = [{"id": int(i), "name": None} for i in np.unique(lab) if 0 < i < 252]
    return {"xyz": xyz, "label": lab, "items": items}


def load_manifest(path) -> dict:
    if not path or not Path(path).exists():
        return {}
    m = json.loads(Path(path).read_text())
    if isinstance(m, dict) and "scenes" in m:
        m = m["scenes"]
    if isinstance(m, list):
        return {str(r.get("scene", r.get("scene_id"))): r for r in m}
    return {str(k): (v if isinstance(v, dict) else {}) for k, v in m.items()}


# ------------------------------------------------------------------ scoring
def _norm(s):
    return str(s).lower().strip() if s else None


def _contact_pairs(gxyz, glab, ids, contact_mm, pairs):
    """-> {(a,b): (zone_a_idx, zone_b_idx)} point-index arrays into the GT cloud."""
    out = {}
    trees = {i: cKDTree(gxyz[glab == i]) for i in ids if (glab == i).sum()}
    idx = {i: np.flatnonzero(glab == i) for i in trees}
    for a, b in pairs:
        if a not in trees or b not in trees:
            continue
        da = trees[b].query(gxyz[idx[a]], distance_upper_bound=contact_mm / 1000)[0]
        db = trees[a].query(gxyz[idx[b]], distance_upper_bound=contact_mm / 1000)[0]
        out[(a, b)] = (idx[a][np.isfinite(da)], idx[b][np.isfinite(db)])
    return out


def score_scene(gt: dict, pred: dict | None, tol_mm=6.0, contact_mm=10.0, contacts=None, auto_contacts=None,
                min_pred_pts=MIN_PRED_PTS) -> dict:
    """-> {'items': [row dicts], 'scene': dict, 'pairs': [dict]}.  contacts: list of [gtidA, gtidB] or None."""
    tol = tol_mm / 1000
    gxyz, glab = gt["xyz"], gt["label"]
    items = gt["items"]
    ids = [int(it["id"]) for it in items]
    K = len(ids)
    id2k = {i: k for k, i in enumerate(ids)}
    gk = np.full(len(glab), K, np.int64)                     # K = non-food row
    for i, k in id2k.items():
        gk[glab == i] = k
    gsize = np.array([(gk == k).sum() for k in range(K)], float)

    sc = {"n_gt": K, "missing_pred": pred is None or len(pred["xyz"]) == 0, "median_nn_mm": NAN, "frame_warn": ""}
    pl_ids = np.zeros(0, np.int64)
    assign = np.zeros(len(glab), np.int64)                   # pred label per GT point (0 = unassigned)
    rev_food = rev_cls = None
    pnames, pvols = {}, {}
    if not sc["missing_pred"]:
        pxyz, plab = pred["xyz"], pred["label"].astype(np.int64)
        d, nn = cKDTree(pxyz).query(gxyz)
        food_d = d[gk < K] if (gk < K).any() else d
        sc["median_nn_mm"] = float(np.median(food_d) * 1000)
        lo = np.maximum(gxyz.min(0), pxyz.min(0)); hi = np.minimum(gxyz.max(0), pxyz.max(0))
        if (hi < lo).any():
            sc["frame_warn"] = "pred/GT bboxes do not overlap"
        elif sc["median_nn_mm"] > 10 * tol_mm:
            sc["frame_warn"] = "median GT->pred NN %.0f mm: frames look misaligned" % sc["median_nn_mm"]
        if sc["frame_warn"]:
            print("WARN: " + sc["frame_warn"], file=sys.stderr)
        assign = np.where(d <= tol, plab[nn], 0)
        pl_ids = np.unique(plab[plab > 0])
        pnames = {int(k): _norm(v.get("name")) for k, v in pred.get("instances", {}).items() if str(k).lstrip("-").isdigit()}
        pvols = {int(k): v.get("volume_ml") for k, v in pred.get("instances", {}).items() if str(k).lstrip("-").isdigit()}
        # reverse transfer for pred instances
        sel = plab > 0
        dr, nr = cKDTree(gxyz).query(pxyz[sel], distance_upper_bound=tol)
        rv = np.full(sel.sum(), -1, np.int64)                # -1 none
        ok = np.isfinite(dr)
        rv[ok] = gk[nr[ok]]                                  # K = non-food
        rev_food, rev_cls = plab[sel], rv
    J = len(pl_ids)
    ac = np.zeros(len(assign), np.int64)
    if J:
        m = assign > 0
        ac[m] = np.searchsorted(pl_ids, assign[m]) + 1
    C = np.bincount(gk * (J + 1) + ac, minlength=(K + 1) * (J + 1)).reshape(K + 1, J + 1).astype(float)
    Gs = gsize[:, None]
    Ps = C.sum(0)[None, 1:]
    Cf = C[:K, 1:]
    iou = Cf / np.maximum(Gs + Ps - Cf, 1) if J else np.zeros((K, 0))
    frac = Cf / np.maximum(Gs, 1) if J else np.zeros((K, 0))

    # Hungarian
    match = {}                                               # k -> col (0-based over preds)
    if K and J:
        r, c = linear_sum_assignment(-iou)
        match = {int(a): int(b) for a, b in zip(r, c) if iou[a, b] > 0}
    tp = {k: j for k, j in match.items() if iou[k, j] > 0.5}
    miou_items = np.array([iou[k, match[k]] if k in match else 0.0 for k in range(K)])

    # pred stats (points, leak, majority class)
    pstat = []
    for c, j in enumerate(pl_ids):
        if rev_food is None:
            break
        rv = rev_cls[rev_food == j]
        n = len(rv)
        leak = float(np.mean((rv == K) | (rv == -1))) if n else NAN
        cats = np.where(rv < 0, K + 1, rv)
        maj = int(np.bincount(cats, minlength=K + 2).argmax()) if n else K + 1
        pstat.append({"id": int(j), "n_pts": n, "gt_pts": int(Ps[0, c]), "leak": leak, "major_food": maj < K})
    matched_cols = set(tp.values())
    extras = [p for c, p in enumerate(pstat) if c not in matched_cols and p["n_pts"] >= min_pred_pts and not p["major_food"]]
    fps = [p for c, p in enumerate(pstat) if c not in matched_cols and (p["n_pts"] >= min_pred_pts or p["gt_pts"] >= min_pred_pts)]
    TP, FP, FN = len(tp), len(fps), K - len(tp)
    SQ = float(np.mean([iou[k, j] for k, j in tp.items()])) if TP else 0.0
    RQ = TP / (TP + 0.5 * FP + 0.5 * FN) if (TP + FP + FN) else NAN
    PQ = SQ * RQ if RQ == RQ else NAN

    # merge preds
    merge_items = set()
    if J:
        best = iou.argmax(1) if K else np.zeros(0, int)
        for j in range(J):
            holders = [k for k in range(K) if frac[k, j] >= FRAC_HOLD]
            if len(holders) >= 2 and any(best[k] == j for k in holders):
                merge_items.update(holders)

    have_names = any(v for v in pnames.values())
    rows = []
    bestj = {}
    for k, it in enumerate(items):
        row = {"item_id": ids[k], "name": it.get("name"), "n_gt_pts": int(gsize[k])}
        if J and gsize[k] > 0:
            j = int(iou[k].argmax()); bi = float(iou[k, j]); assigned = float(frac[k].sum())
            nhold = int((frac[k] >= FRAC_HOLD).sum())
        else:
            j, bi, assigned, nhold = -1, 0.0, 0.0, 0
        if j >= 0 and bi <= 0:
            j = -1
        bestj[k] = j
        if bi < MISS_IOU or assigned < FRAC_HOLD:
            oc = "missed"
        elif k in merge_items:
            oc = "merged"
        elif nhold >= 2:
            oc = "split"
        elif bi >= CLEAN_IOU:
            oc = "clean"
        else:
            oc = "poor"
        mp = tp.get(k)
        pid = int(pl_ids[mp]) if mp is not None else None
        nm = _norm(it.get("name"))
        pn = pnames.get(pid) if pid is not None else None
        row.update(outcome=oc, best_iou=bi, iou=float(miou_items[k]), best_pred=int(pl_ids[j]) if j >= 0 else "",
                   matched_pred=pid if pid is not None else "", n_holders=nhold,
                   name_ok=(NAN if not have_names or mp is None else float(pn is not None and pn == nm)),
                   name_sub=(NAN if not have_names or mp is None else float(bool(pn and nm and (pn in nm or nm in pn)))))
        gv = it.get("volume_ml")
        ev = pvols.get(pid) if pid is not None else None
        has_vol = any(v is not None for v in pvols.values()) and gv
        ape = abs(float(ev) - gv) / gv * 100 if (has_vol and ev is not None) else NAN
        row["volume_ape"] = ape
        row["volume_ape_strict"] = (100.0 if (has_vol and mp is None) else ape)
        rows.append(row)

    # contacts
    src = "manifest" if contacts else ("auto" if auto_contacts is not False else "none")
    pairs_list = [tuple(int(x) for x in p) for p in (contacts or [])]
    if not contacts and auto_contacts is not False and K > 1:
        cm = _contact_pairs(gxyz, glab, ids, AUTO_CONTACT_MM, [(a, b) for x, a in enumerate(ids) for b in ids[x + 1:]])
        pairs_list = [p for p, (za, zb) in cm.items() if len(za) or len(zb)]
    zones = _contact_pairs(gxyz, glab, ids, contact_mm, pairs_list)
    prow = []
    incontact = set()
    zfrac = {}
    for (a, b), (za, zb) in zones.items():
        incontact.update((a, b))
        ka, kb = id2k[a], id2k[b]
        fr = []
        for kk, z in ((ka, za), (kb, zb)):
            j = bestj[kk]
            f = float(np.mean(assign[z] == pl_ids[j])) if (len(z) and j >= 0) else (NAN if not len(z) else 0.0)
            fr.append(f)
            zfrac.setdefault(kk, []).append(f)
        sep = bool(bestj[ka] >= 0 and bestj[kb] >= 0 and bestj[ka] != bestj[kb] and fr[0] >= 0.5 and fr[1] >= 0.5)
        prow.append({"a": a, "b": b, "frac_a": fr[0], "frac_b": fr[1], "pair_separated": float(sep), "source": src,
                     "n_zone_a": len(za), "n_zone_b": len(zb)})
    for k, row in enumerate(rows):
        row["in_contact"] = int(ids[k] in incontact)
        fs = [f for f in zfrac.get(k, []) if f == f]
        row["contact_frac"] = float(np.mean(fs)) if fs else NAN

    sc.update(miou=float(miou_items.mean()) if K else NAN, PQ=PQ, SQ=SQ, RQ=RQ, TP=TP, FP=FP, FN=FN, n_pred=J,
              extras=len(extras), contact_source=src, extra_ids=[p["id"] for p in extras],
              mean_leak=float(np.nanmean([p["leak"] for p in pstat])) if pstat else NAN)
    return {"items": rows, "scene": sc, "pairs": prow}


# ------------------------------------------------------------------ run + aggregation
def parse_scenes(arg) -> list[str]:
    p = Path(arg)
    if p.exists():
        return [s.strip() for s in p.read_text().splitlines() if s.strip() and not s.startswith("#")]
    return [s.strip() for s in arg.split(",") if s.strip()]


def _kabsch(A, B, w):
    """Weighted rigid R, t with B ~ A @ R.T + t."""
    ma, mb = (A * w[:, None]).sum(0) / w.sum(), (B * w[:, None]).sum(0) / w.sum()
    U, _, Vt = np.linalg.svd(((A - ma) * w[:, None]).T @ (B - mb))
    R = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
    return R, mb - R @ ma


def estimate_alignment(gxyz, pxyz, mode="translation", glab=None, gates=(0.03, 0.02, 0.012, 0.008), iters=15, trim=0.8, per_class=3000, seed=0) -> dict:
    """ONE transform per scene mapping the predicted/lifted cloud onto the whole GT cloud (all GT labels incl. container 254 / table 252).
    Uses the cloud's xyz only: never predicted labels, never per-item fits.  The GT side is subsampled with equal total weight per GT class
    (item / container / table; `glab`, evaluation-side only) so the big table plane cannot dominate the lateral components.  Trimmed ICP (closest
    `trim` fraction inside the gate, gate 30 -> 8 mm).  mode 'translation' | 'rigid'.
    -> {'R','t','res_med_mm','n_inl','shift_mm','rot_deg'};  x_aligned = x @ R.T + t."""
    rng = np.random.default_rng(seed)
    G = np.asarray(gxyz, np.float64)
    glab = np.zeros(len(G), np.int64) if glab is None else np.asarray(glab)
    sel = np.concatenate([rng.choice(np.flatnonzero(glab == c), min(int((glab == c).sum()), per_class), replace=False) for c in np.unique(glab)])
    Gs, cl = G[sel], glab[sel]
    w = np.zeros(len(sel))
    for c in np.unique(cl):
        w[cl == c] = 1.0 / (cl == c).sum()
    P = np.asarray(pxyz, np.float64)
    tree = cKDTree(P)
    R, t = np.eye(3), np.zeros(3)                      # GT -> cloud:  g @ R.T + t
    for gate in gates:
        for _ in range(iters):
            Q = Gs @ R.T + t
            d, nn = tree.query(Q, distance_upper_bound=gate)
            m = np.isfinite(d)
            if m.sum() < 200:
                break
            m &= d <= np.quantile(d[m], trim)
            if mode == "translation":
                step = (w[m, None] * (P[nn[m]] - Q[m])).sum(0) / w[m].sum()
                t = t + step
                if np.linalg.norm(step) < 1e-5:
                    break
            else:
                R2, t2 = _kabsch(Q[m], P[nn[m]], w[m])
                R, t = R2 @ R, R2 @ t + t2
    d, _ = tree.query(Gs @ R.T + t, distance_upper_bound=0.03)
    ok = np.isfinite(d)
    Ri = R.T                                           # cloud -> GT:  x @ Ri.T + ti
    ti = -R.T @ t
    rot = float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))
    return {"R": Ri, "t": ti, "res_med_mm": float(np.median(d[ok]) * 1000) if ok.any() else NAN, "n_inl": int(ok.sum()),
            "shift_mm": float(np.linalg.norm(ti) * 1000), "rot_deg": rot}


def apply_alignment(pred: dict, al: dict) -> dict:
    return {**pred, "xyz": (np.asarray(pred["xyz"], np.float64) @ al["R"].T + al["t"]).astype(np.float32)}


def run_arm(pred_dir, scenes, manifest, scan_root, tol_mm, contact_mm, subdir=None, min_pred_pts=MIN_PRED_PTS, gt_visible=False,
            align="none", align_ref=None) -> dict:
    """align: 'none' | 'translation' | 'rigid' (see estimate_alignment).  align_ref: dir of reference preds (e.g. the baseline lift runs) whose
    whole cloud defines the transform for every method, so it cannot depend on the method's labelling; default = the method's own cloud."""
    items, scs, pairs = [], [], []
    for s in scenes:
        mrec = manifest.get(s, {})
        sd = mrec.get("scan_dir") or (Path(scan_root) / s if scan_root else None)
        if sd is None or not (Path(sd) / "gt" / "points.npz").exists():
            print("WARN: no GT for %s, skipped" % s, file=sys.stderr)
            continue
        gt = load_gt(sd, gt_visible)
        pred = load_pred(pred_dir, s, subdir) if pred_dir else None
        if pred is None:
            print("WARN: missing pred for %s -> all items missed" % s, file=sys.stderr)
        ainfo = {"align": align}
        if align != "none" and pred is not None and len(pred["xyz"]):
            ref = load_pred(align_ref, s, subdir) if align_ref else pred
            if ref is None or not len(ref["xyz"]):
                print("WARN: no align reference for %s, left unaligned" % s, file=sys.stderr)
            else:
                gfull = load_gt(sd, False)
                al = estimate_alignment(gfull["xyz"], ref["xyz"], align, glab=gfull["label"])
                pred = apply_alignment(pred, al)
                ainfo.update(align_shift_mm=al["shift_mm"], align_rot_deg=al["rot_deg"], align_res_med_mm=al["res_med_mm"], align_n_inl=al["n_inl"],
                             align_t_m=json.dumps([float(x) for x in al["t"]]), align_R=json.dumps(np.asarray(al["R"]).round(6).tolist()))
        r = score_scene(gt, pred, tol_mm, contact_mm, mrec.get("contacts"), None, min_pred_pts)
        meta = {"scene": s, "stratum": mrec.get("stratum", "unknown"), "kind": mrec.get("kind", "unknown")}
        items += [{**meta, **x} for x in r["items"]]
        scs.append({**meta, **ainfo, **r["scene"]})
        pairs += [{**meta, **x} for x in r["pairs"]]
    return {"items": items, "scenes": scs, "pairs": pairs}


def _ratio_stat(num, den, idx):
    n = num[idx].sum(1); d = den[idx].sum(1)
    return np.where(d > 0, n / np.maximum(d, 1e-12), np.nan)


def boot_ratio(num, den, B=2000, seed=0):
    """Scene-clustered bootstrap of sum(num)/sum(den) over scenes -> (point, lo, hi)."""
    num = np.asarray(num, float); den = np.asarray(den, float)
    if den.sum() <= 0:
        return (NAN,) * 3
    S = len(num)
    idx = np.random.default_rng(seed).integers(0, S, (B, S))
    d = _ratio_stat(num, den, idx)
    return float(num.sum() / den.sum()), float(np.nanpercentile(d, 2.5)), float(np.nanpercentile(d, 97.5))


def boot_diff(na, da, nb, db, B=2000, seed=0):
    """Paired scene-clustered bootstrap of ratio(a) - ratio(b) -> (point, lo, hi)."""
    na, da, nb, db = (np.asarray(x, float) for x in (na, da, nb, db))
    if da.sum() <= 0 or db.sum() <= 0:
        return (NAN,) * 3
    S = len(na)
    idx = np.random.default_rng(seed).integers(0, S, (B, S))
    d = _ratio_stat(na, da, idx) - _ratio_stat(nb, db, idx)
    return float(na.sum() / da.sum() - nb.sum() / db.sum()), float(np.nanpercentile(d, 2.5)), float(np.nanpercentile(d, 97.5))


def _isn(x):
    return x == x


# metric -> (level, numerator fn, denominator fn) on item rows / scene rec / pair rows
ITEM_METRICS = {
    "mIoU": lambda r: (r["iou"], 1),
    "best_iou": lambda r: (r["best_iou"], 1),
    **{o + "_rate": (lambda o: lambda r: (float(r["outcome"] == o), 1))(o) for o in OUTCOMES},
    "name_acc": lambda r: (r["name_ok"], 1) if _isn(r["name_ok"]) else (0, 0),
    "name_acc_substr": lambda r: (r["name_sub"], 1) if _isn(r["name_sub"]) else (0, 0),
    "contact_frac": lambda r: (r["contact_frac"], 1) if _isn(r["contact_frac"]) else (0, 0),
}
SCENE_METRICS = {"PQ": "PQ", "SQ": "SQ", "RQ": "RQ", "extras_per_scene": "extras"}
HEADLINE = ["mIoU", "clean_rate", "merged_rate", "split_rate", "missed_rate", "poor_rate", "PQ", "extras_per_scene"]


def per_scene_arrays(res, scene_list, metric, item_filter=None, scene_filter=None):
    ni = np.zeros(len(scene_list)); di = np.zeros(len(scene_list))
    pos = {s: i for i, s in enumerate(scene_list)}
    if metric in SCENE_METRICS:
        for r in res["scenes"]:
            if r["scene"] in pos and (scene_filter is None or scene_filter(r)):
                v = r[SCENE_METRICS[metric]]
                if _isn(v):
                    ni[pos[r["scene"]]] += v; di[pos[r["scene"]]] += 1
    elif metric == "pair_separated":
        for r in res["pairs"]:
            if r["scene"] in pos and (scene_filter is None or scene_filter(r)):
                ni[pos[r["scene"]]] += r["pair_separated"]; di[pos[r["scene"]]] += 1
    elif metric == "volume_ape_med":
        raise ValueError
    else:
        fn = ITEM_METRICS[metric]
        for r in res["items"]:
            if r["scene"] in pos and (item_filter is None or item_filter(r)) and (scene_filter is None or scene_filter(r)):
                n, d = fn(r)
                ni[pos[r["scene"]]] += n; di[pos[r["scene"]]] += d
    return ni, di


def groups(res):
    g = {"overall": (None, None)}
    for key in ("stratum", "kind"):
        for v in sorted({r[key] for r in res["scenes"]}):
            g["%s=%s" % (key, v)] = (None, (lambda key, v: lambda r: r[key] == v)(key, v))
    g["contact"] = ((lambda r: r["in_contact"] == 1), None)
    g["no_contact"] = ((lambda r: r["in_contact"] == 0), None)
    return g


ALL_METRICS = HEADLINE + ["best_iou", "name_acc", "name_acc_substr", "contact_frac", "pair_separated"]


def summarize(res, B=2000, seed=0) -> dict:
    scene_list = [r["scene"] for r in res["scenes"]]
    out = {"n_scenes": len(scene_list), "n_items": len(res["items"]), "groups": {}}
    for gname, (ifl, sfl) in groups(res).items():
        gs = {}
        for m in ALL_METRICS:
            if gname in ("contact", "no_contact") and m in SCENE_METRICS:
                continue
            n, d = per_scene_arrays(res, scene_list, m, ifl, sfl)
            gs[m] = dict(zip(("est", "lo", "hi"), boot_ratio(n, d, B, seed)), n=int(d.sum()))
        # volume APE (median)
        vals, scs = [], []
        for strict, key in ((False, "volume_ape"), (True, "volume_ape_strict")):
            vv, ss = [], []
            for r in res["items"]:
                if (ifl is None or ifl(r)) and (sfl is None or sfl(r)) and _isn(r[key]):
                    vv.append(r[key]); ss.append(r["scene"])
            if vv and boot_median is not None:
                p = boot_median(np.array(vv), np.array(ss), B=min(B, 1000), seed=seed)
                gs["median_APE_" + ("strict" if strict else "matched")] = dict(zip(("est", "lo", "hi"), p), n=len(vv))
        out["groups"][gname] = gs
    out["frame_warnings"] = [r["scene"] for r in res["scenes"] if r["frame_warn"]]
    out["missing_pred"] = [r["scene"] for r in res["scenes"] if r["missing_pred"]]
    return out


def paired(res_a, res_b, B=2000, seed=0) -> dict:
    sa = {r["scene"] for r in res_a["scenes"]}; sb = {r["scene"] for r in res_b["scenes"]}
    common = sorted(sa & sb)
    out = {"n_common": len(common), "only_arm": sorted(sa - sb), "only_baseline": sorted(sb - sa), "diff": {}}
    if len(sa ^ sb) > 0.1 * max(len(sa | sb), 1):
        print("WARN: scene sets differ materially (arm %d, baseline %d, common %d); using intersection"
              % (len(sa), len(sb), len(common)), file=sys.stderr)
    for m in HEADLINE:
        na, da = per_scene_arrays(res_a, common, m)
        nb, db = per_scene_arrays(res_b, common, m)
        out["diff"][m] = dict(zip(("est", "lo", "hi"), boot_diff(na, da, nb, db, B, seed)))
    return out


def _f(t):
    return "%.3f [%.3f, %.3f]" % (t["est"], t["lo"], t["hi"]) if t and _isn(t["est"]) else "n/a"


def write_outputs(out_dir, res, summ, pair=None, base_summ=None):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    for name, key in (("rows.csv", "items"), ("scenes.csv", "scenes"), ("pairs.csv", "pairs")):
        rs = res[key]
        keys = list(dict.fromkeys(k for r in rs for k in r))
        with open(out / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, keys); w.writeheader()
            for r in rs:
                w.writerow({k: (json.dumps(v) if isinstance(v, list) else v) for k, v in r.items()})
    blob = {"arm": summ}
    if pair:
        blob["paired_vs_baseline"] = pair
    if base_summ:
        blob["baseline"] = base_summ
    (out / "summary.json").write_text(json.dumps(blob, indent=1, default=str))
    md = ["# segbench summary", "", "scenes %d, GT items %d; missing preds: %s; frame warnings: %s" % (
        summ["n_scenes"], summ["n_items"], summ["missing_pred"] or "none", summ["frame_warnings"] or "none"), ""]
    for g, gs in summ["groups"].items():
        md += ["## " + g, "", "| metric | est [95% CI] | n |", "|---|---|---|"]
        md += ["| %s | %s | %s |" % (m, _f(v), v.get("n", "")) for m, v in gs.items()]
        md.append("")
    if pair:
        md += ["## paired difference (arm - baseline), %d common scenes" % pair["n_common"], "", "| metric | diff [95% CI] |", "|---|---|"]
        md += ["| %s | %s |" % (m, _f(v)) for m, v in pair["diff"].items()]
        md.append("")
    (out / "summary.md").write_text("\n".join(md))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pred", required=True)
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--baseline", default=None)
    ap.add_argument("--scan-root", default=None)
    ap.add_argument("--pred-subdir", default=None)
    ap.add_argument("--tol-mm", type=float, default=6.0)
    ap.add_argument("--contact-mm", type=float, default=10.0)
    ap.add_argument("--min-pred-pts", type=int, default=MIN_PRED_PTS)
    ap.add_argument("--gt-visible", action="store_true", help="score against GT item points seen by at least one frame (drops undersides/hidden surface); default scores the full GT surface")
    ap.add_argument("--align", choices=("none", "translation", "rigid"), default="none",
                    help="estimate ONE GT<->lifted-cloud transform per scene (whole cloud vs whole GT, all labels, trimmed ICP, no predicted labels) and apply it to the "
                         "prediction before scoring; default none = old behaviour.  Recorded per scene in scenes.csv (align_*).")
    ap.add_argument("--align-ref", default=None, help="dir with reference preds (e.g. baseline C0 lift runs) whose cloud defines the transform for all methods (recommended)")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    scenes = parse_scenes(a.scenes)
    man = load_manifest(a.manifest)
    kw = dict(scan_root=a.scan_root, tol_mm=a.tol_mm, contact_mm=a.contact_mm, subdir=a.pred_subdir, min_pred_pts=a.min_pred_pts, gt_visible=a.gt_visible,
              align=a.align, align_ref=a.align_ref)
    res = run_arm(a.pred, scenes, man, **kw)
    summ = summarize(res, a.boot)
    pair = base_summ = None
    if a.baseline:
        bres = run_arm(a.baseline, scenes, man, **kw)
        base_summ = summarize(bres, a.boot)
        pair = paired(res, bres, a.boot)
    write_outputs(a.out, res, summ, pair, base_summ)
    o = summ["groups"]["overall"]
    print("scenes %d items %d | mIoU %s | clean %s | merged %s | PQ %s" % (
        summ["n_scenes"], summ["n_items"], _f(o["mIoU"]), _f(o["clean_rate"]), _f(o["merged_rate"]), _f(o["PQ"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
