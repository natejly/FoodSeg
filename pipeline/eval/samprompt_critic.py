"""Learned "does this SAM mask hold more than one food" critic, trained on synthetic TRAINING scenes only.

    python -m eval.samprompt_critic build --dump D --list L --out X.npz        # features + GT labels per candidate detection
    python -m eval.samprompt_critic train --train X_train.npz --test X_dev.npz --out model.pkl [--report J]

Candidate = a detection segment_scan would keep: "food" >= FOOD_THRESH, a scene-name prompt >= its name threshold (the replay of foodscan.segment).
Label multi = the mask holds >= 2 GT food items (second item >= 200 px and >= 15 % of the mask).  RGB + the frame's other detections only (no depth,
no GT at test time).  Features: size/shape (area share, solidity, bbox fill, elongation, border), agreement of other detections (distinct name masks that fit
inside, same-prompt masks inside), colour bimodality (Lab 2-means distance, share, spatial coherence), interior edge strength, distance-transform peaks.
Reserved sets are refused.  The trained model is a sklearn HistGradientBoostingClassifier; `Critic` wraps it for samprompt_dump.
"""
from __future__ import annotations

import argparse
import json
import pickle
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from eval.samlift_report import check_sets
from foodscan import segment

FEATURES = ["area", "score", "is_food", "vague", "solidity", "bbox_fill", "elong", "border", "n_name_sub", "name_sub_cov", "n_same_in", "n_any_in",
            "c_dist", "c_min_share", "c_std", "c_ratio", "c_cc", "L_std", "a_std", "b_std", "edge_p90", "edge_frac", "dt_max", "dt_peaks"]
SCALE = 0.5            # features are computed on half-resolution masks / images (1008 -> 504)


def candidates(rb, names: list[str]):
    """Yield (fi, prompt, score, mask, det index) for every detection segment_scan keeps from ReplayBackend `rb` (same thresholds / caps)."""
    prompts = segment.prompt_names(names, 12, False)
    thr = {segment.FOOD: segment.FOOD_THRESH, **segment.name_thresholds(prompts)}
    for fi in sorted(int(k) for k in rb.idx["frames"]):
        for p, t in thr.items():
            if p not in rb.pi:
                continue
            ms, ss = rb.detect(fi, p)
            for i in np.argsort(-ss)[:40]:
                if ss[i] >= t:
                    yield fi, p, float(ss[i]), ms[i], int(i)


def multi_label(mask: np.ndarray, gt: np.ndarray) -> int:
    ids, c = np.unique(gt[mask & (gt > 0) & (gt < 252)], return_counts=True)
    c = np.sort(c)[::-1]
    return int(len(c) >= 2 and c[1] >= 200 and c[1] >= 0.15 * mask.sum())


def _small(m: np.ndarray) -> np.ndarray:
    return cv2.resize(m.astype(np.uint8), None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_NEAREST).astype(bool)


def features(lab: np.ndarray, grad: np.ndarray, mask: np.ndarray, score: float, prompt: str, others: list) -> list[float]:
    """lab: (h,w,3) f32 Lab and grad (h,w) of the half-res image; mask: half-res bool; others: [(prompt, half-res mask)] of the frame's other candidates."""
    h, w = mask.shape
    a = float(mask.sum())
    ys, xs = np.nonzero(mask)
    cnts, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnt = max(cnts, key=cv2.contourArea)
    hull = max(cv2.contourArea(cv2.convexHull(cnt)), 1.0)
    (_, _), (rw, rh), _ = cv2.minAreaRect(cnt)
    sub, any_in, same_in, cov = set(), 0, 0, np.zeros_like(mask)
    for q, om in others:
        oa = float(om.sum())
        if oa < 0.1 * a or oa > 0.9 * a:
            continue
        if (om & mask).sum() / oa >= 0.7:
            any_in += 1
            same_in += q == prompt
            if q != prompt and q != segment.FOOD:
                sub.add(q)
                cov |= om
    pix = lab[mask]
    sel = pix[np.random.default_rng(0).permutation(len(pix))[:3000]].astype(np.float32)
    if len(sel) >= 10:
        _, lb, ctr = cv2.kmeans(sel, 2, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0), 1, cv2.KMEANS_PP_CENTERS)
        lb = lb.ravel()
        dist = float(np.linalg.norm(ctr[0] - ctr[1]))
        share = float(min(lb.mean(), 1 - lb.mean()))
        within = float(np.mean([sel[lb == k].std(0).mean() if (lb == k).any() else 0 for k in (0, 1)]))
        full = np.zeros(mask.shape, np.int8)
        full[mask] = (np.linalg.norm(pix[:, None, :] - ctr[None], axis=2).argmin(1) + 1).astype(np.int8)
        cc = []
        for k in (1, 2):
            lab_cc, n = ndi.label(full == k)
            cc.append(np.bincount(lab_cc.ravel())[1:].max() / max((full == k).sum(), 1) if n else 0)
        c_cc = float(np.mean(cc))
    else:
        dist = share = within = c_cc = 0.0
    inner = ndi.binary_erosion(mask, iterations=3)
    g = grad[inner] if inner.any() else np.zeros(1)
    dt = ndi.distance_transform_edt(mask)
    dmax = float(dt.max())
    pk = (dt == ndi.maximum_filter(dt, size=max(3, int(0.3 * dmax) * 2 + 1))) & (dt >= 0.6 * dmax)
    return [a / (h * w), score, float(prompt == segment.FOOD), float(prompt in segment.VAGUE_NAMES), a / hull, a / max((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1), 1),
            max(rw, rh) / max(min(rw, rh), 1.0), float(xs.min() == 0 or ys.min() == 0 or xs.max() == w - 1 or ys.max() == h - 1),
            len(sub), float((cov & mask).sum() / a), same_in, any_in, dist, share, within, dist / (within + 1e-3), c_cc, *pix.std(0).tolist(),
            float(np.percentile(g, 90)), float((g > 20).mean()), dmax / np.sqrt(a), float(ndi.label(pk)[1])]


def frame_inputs(img: Image.Image):
    """Half-res Lab image and Sobel gradient of L for `features`."""
    rgb = cv2.resize(np.asarray(img.convert("RGB")), None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = cv2.GaussianBlur(lab[..., 0], (3, 3), 0)
    return lab, np.hypot(cv2.Sobel(L, cv2.CV_32F, 1, 0), cv2.Sobel(L, cv2.CV_32F, 0, 1)) / 4


def load_frame(sd: Path, fi: int, hw: tuple) -> Image.Image:
    f = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))[fi]
    return Image.open(f).convert("RGB").resize(hw[::-1], Image.BILINEAR)


def iter_ctx(sd: Path, rb, min_area: float = 0.002, with_gt: bool = True):
    """One dict per candidate detection of scene `sd` (ReplayBackend `rb`): fi, prompt, i, score, mask, small, others [(prompt, small mask)], img, lab, grad, label (multi, or None)."""
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
    cand = list(candidates(rb, names))
    gtp = sorted((sd / "gt/masks").glob("*.png")) if with_gt else []
    for fi in sorted({c[0] for c in cand}):
        hw = tuple(rb.idx["frames"][str(fi)]["hw"])
        img = load_frame(sd, fi, hw)
        lab, grad = frame_inputs(img)
        gt = np.asarray(Image.open(gtp[fi]).resize(hw[::-1], Image.NEAREST)) if with_gt else None
        fc = [c for c in cand if c[0] == fi]
        sm = [(c[1], _small(c[3])) for c in fc]
        for k, c in enumerate(fc):
            if c[3].sum() < min_area * hw[0] * hw[1] or not sm[k][1].any():
                continue
            yield dict(fi=fi, prompt=c[1], score=c[2], mask=c[3], i=c[4], small=sm[k][1], others=sm[:k] + sm[k + 1:], img=img, lab=lab, grad=grad,
                       label=multi_label(c[3], gt) if with_gt else None, gt=gt)


def build(dump_root: Path, lines: list) -> dict:
    from foodscan.sam_replay import ReplayBackend
    X, y, meta = [], [], []
    for sset, d in lines:
        sd = Path(d)
        f = dump_root / sset / f"{sd.name}.npz"
        if not f.exists():
            continue
        for c in iter_ctx(sd, ReplayBackend(f)):
            X.append(features(c["lab"], c["grad"], c["small"], c["score"], c["prompt"], c["others"]))
            y.append(c["label"])
            meta.append((sset, sd.name, c["fi"], c["prompt"]))
        print("built", sset, sd.name, len(y), flush=True)
    return dict(X=np.array(X, np.float32), y=np.array(y), sset=np.array([m[0] for m in meta]), scene=np.array([m[1] for m in meta]),
                fi=np.array([m[2] for m in meta]), prompt=np.array([m[3] for m in meta]))


def metrics(y: np.ndarray, p: np.ndarray, thr: float) -> dict:
    from sklearn.metrics import average_precision_score, roc_auc_score
    pr = p >= thr
    tp, fp, fn = int((pr & (y == 1)).sum()), int((pr & (y == 0)).sum()), int((~pr & (y == 1)).sum())
    return {"n": len(y), "pos": int(y.sum()), "auc": float(roc_auc_score(y, p)), "ap": float(average_precision_score(y, p)), "thr": float(thr),
            "precision": tp / max(tp + fp, 1), "recall": tp / max(tp + fn, 1), "f1": 2 * tp / max(2 * tp + fp + fn, 1), "acc": float(((p >= thr) == (y == 1)).mean())}


def pick_threshold(y: np.ndarray, p: np.ndarray) -> float:
    ts = np.linspace(0.05, 0.95, 91)
    return float(ts[np.argmax([metrics(y, p, t)["f1"] for t in ts])])


class Critic:
    """P(multi) for an iter_ctx dict (same call as samprompt_vlm.VlmCritic.prob)."""

    def __init__(self, path: Path):
        z = pickle.loads(Path(path).read_bytes())
        self.model, self.thr = z["model"], z["thr"]

    def prob(self, c: dict) -> float:
        return float(self.model.predict_proba([features(c["lab"], c["grad"], c["small"], c["score"], c["prompt"], c["others"])])[0, 1])


def _load(p, look: bool = False) -> dict:
    """p = one npz or several joined by '+' (sbatch --export splits on commas)."""
    zs = [np.load(q, allow_pickle=False) for q in str(p).split("+")]
    d = {k: np.concatenate([z[k] for z in zs]) for k in zs[0].files}
    check_sets(set(d["sset"].tolist()), look)
    return d


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build")
    b.add_argument("--dump", type=Path, required=True)
    b.add_argument("--list", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--sets", default=None)
    t = sp.add_parser("train")
    t.add_argument("--train", required=True, help="X npz, several joined by '+' (sbatch --export splits on commas)")
    t.add_argument("--test", type=Path, required=True)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--report", type=Path, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "build":
        lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
        if a.sets:
            lines = [x for x in lines if x[0] in a.sets.split(",")]
        check_sets({x[0] for x in lines})
        np.savez_compressed(a.out, **build(a.dump, lines))
        return
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.model_selection import GroupKFold, cross_val_predict
    tr, te = _load(a.train), _load(a.test)
    assert not set(tr["scene"].tolist()) & set(te["scene"].tolist())
    gb = lambda: HistGradientBoostingClassifier(max_depth=4, learning_rate=0.08, max_iter=250, l2_regularization=1.0, random_state=0)   # noqa: E731
    oof = cross_val_predict(gb(), tr["X"], tr["y"], groups=tr["scene"], cv=GroupKFold(5), method="predict_proba")[:, 1]
    thr = pick_threshold(tr["y"], oof)
    m = gb().fit(tr["X"], tr["y"])
    pt = m.predict_proba(te["X"])[:, 1]
    rep = {"train_cv_oof": metrics(tr["y"], oof, thr), "test": metrics(te["y"], pt, thr)}
    for name in ("area", "n_name_sub", "c_dist", "dt_peaks"):                      # single-feature baselines (AUC only)
        rep["test_auc_" + name] = metrics(te["y"], te["X"][:, FEATURES.index(name)], 0.5)["auc"]
    rep["test_by_prompt_kind"] = {k: metrics(te["y"][s], pt[s], thr) for k, s in
                                  (("food", te["X"][:, 2] == 1), ("name", te["X"][:, 2] == 0)) if s.sum() and 0 < te["y"][s].sum() < s.sum()}
    a.out.write_bytes(pickle.dumps({"model": m, "thr": thr, "features": FEATURES}))
    if a.report:
        a.report.write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
