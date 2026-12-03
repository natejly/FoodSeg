"""Part A of heatmap phase 2: heatmap-driven NAME assignment on kept SAM instances (volumes and instances unchanged).  Local, numpy + scipy only.

Pre-declaration: docs/HEATMAP_CONSENSUS.md section "Phase 2, Part A".  Inputs per scene: `<scene>.heat.npz` (GT-free evidence, `eval.heat_field`), the baseline / G0 run JSON
(`eval.volseg_run`: kept items with `volume_pipeline_ml`, `volume_envelope_ml`, ...) and its `lift.npz` (instance label of every fused point).  Oracle food names and per-name counts
(heat.npz `names` / `counts`) are the only GT-derived inputs of the assignment; `gt_match` / gtinfo are used for scoring only.

    SceneData  = load_scene(...)                    instances, GT rows (scoring only)
    S          = evidence_matrix(sd, cfg)           (n_inst, K) heatmap evidence of name k over instance i
    assign     = solve(sd, S, cfg)                  {item id: [(name, fraction)] | None (non-food)}
    ev         = evaluate(sd, assign)               per-name volume / name accuracy / kcal records
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree

from eval import heat_core as H
from eval import heat_volume as HV
from eval import volseg_score as VS

# ----------------------------------------------------------------------------- reference unit masses (A2 prior; GT-free)
# Typical mass of ONE item, grams, from USDA FoodData Central SR Legacy 2018-04 `food_portion.csv` household-measure rows (file read for this table; row used in the comment).  Where no
# single-item row exists the nearest portion is used and flagged "~".  A weak log-normal prior (sigma 0.9 in ln units, a factor 2.5) is placed on the item MASS, mass = the pipeline's
# own envelope-volume x density rule (foodscan.density_table.estimate_mass), so no new density table enters.  None of these numbers comes from the MetaFood3D sheets or any GT.
UNIT_G = {
    "apple": 182.0,            # medium (3" dia)
    "avocado": 201.0,          # 1 avocado
    "broccoli": 91.0,          # ~ cup chopped (a floret group)
    "cauliflower": 107.0,      # ~ cup chopped
    "chicken nugget": 16.0,    # piece (Denny's)
    "chicken tender": 52.0,    # ~ cooked breast unit
    "chicken wings": 32.0,     # ~ wing, bone removed, fried
    "cinnamon roll": 65.0,     # bun
    "cookies": 12.9,           # cookie
    "crab cake": 60.0,         # cake
    "doughnut": 60.0,          # geometric mean of cruller 41 and oval 85
    "egg": 50.0,               # large
    "falafel": 17.0,           # patty
    "gyoza": 38.0,             # ~ one filled dumpling (pierogi 114 / 3)
    "kiwi": 69.0,              # fruit
    "meatloaf": 56.0,          # ~ slice
    "melons": 210.0,           # ~ geometric mean of ball cup 154 and wedge 286
    "muffin": 57.0,            # muffin
    "peach": 150.0,            # medium
    "pizza": 155.0,            # slice
    "quickbread": 60.0,        # slice
    "salmon grill": 120.0,     # ~ between half fillet and fillet
    "sausages": 25.0,          # ~ link
    "strawberry": 18.0,        # large
    "tofu": 81.0,              # quarter block
    "tomato": 123.0,           # medium whole
    "tomato slice": 20.0,      # slice, medium
    "waffle": 35.0,
}
SIG_LNM = 0.9
N_VIEW_CAP = 8


def norm(s) -> str:
    return str(s).lower().strip()


# ----------------------------------------------------------------------------- colour
def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    c = np.asarray(rgb, np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16.0 / 116.0)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


# ----------------------------------------------------------------------------- scene data
class SceneData:
    """One scene of one instance arm (H0 or G0)."""

    def __init__(self):
        self.scene = ""
        self.key = ""
        self.names: list[str] = []
        self.counts: list[int] = []
        self.Z: dict = {}
        self.items: dict[int, dict] = {}          # kept item id -> {vol, env, foot, height, name_own, own_gt, n_pts, idx(points of the ROI)}
        self.gt: dict[int, dict] = {}             # GT row per scored GT item: {name, vol, item (kept item id of the strict match), missed}
        self.gt_names: dict[str, float] = {}      # GT volume per name (scored items)
        self.votes: dict[int, dict] = {}          # lift name_px votes per item (geometric count-stage baseline)
        self.meta: dict = {}
        self.truth: dict | None = None            # truth.json scene entry (kcal)
        self.fg: np.ndarray | None = None
        self.lab_roi: np.ndarray | None = None
        self.h0_names: dict = {}


def load_scene(field: Path, run_root: Path, scene: str, sset: str, gtinfo: dict, manifest: dict, truth: dict | None = None) -> SceneData | None:
    f = run_root / f"{scene}.json"
    if not f.exists():
        return None
    j = json.loads(f.read_text())
    if "error" in j or not j.get("gt_match") or not j.get("items"):
        return None
    Z = dict(np.load(field / f"{scene}.heat.npz", allow_pickle=False))
    for k in ("prompts", "names"):
        Z[k] = [str(x) for x in Z[k]]
    lz = np.load(run_root / f"{scene}.lift.npz", allow_pickle=True)
    lab_roi = lz["lift_label"][Z["roi_idx"]]
    inst = json.loads(str(lz["instances"]))
    sd = SceneData()
    sd.scene, sd.key, sd.Z = scene, f"{sset}:{scene}", Z
    sd.names = [norm(n) for n in Z["names"]]
    sd.counts = [int(c) for c in Z["counts"]]
    sd.meta = {"stratum": manifest[scene].get("stratum"), "container": gtinfo[sd.key]["container"], "sparse": scene.startswith("s9010"), "n_items": manifest[scene].get("n_items"), "recipe": manifest[scene].get("recipe")}
    gi = gtinfo[sd.key]
    arm = VS.scene_arm(j, sd.key, "raw", "none", gi)
    sd.gt = {int(g): {"name": d["name"], "vol": d["vol"], "item": (None if d["missed"] else d["item"]), "missed": d["missed"]} for g, d in arm["gt"].items()}
    sd.gt_names = {n: t[0] for n, t in arm["names"].items()}
    own = {int(k): v.get("gt_ids", []) for k, v in j["gt_match"]["items"].items()}
    gvol = {int(g["id"]): float(g["volume_ml"]) for g in j["gt_match"]["gt_items"] if g["scored"]}
    gname = {int(g["id"]): norm(gi["items"][str(g["id"])]["name"]) for g in j["gt_match"]["gt_items"] if g["scored"]}
    lab_names = j.get("label_names") or {}
    for it in j["items"]:
        i = int(it["id"])
        v = it.get("volume_pipeline_ml") if it.get("volume_pipeline_ml") is not None else it.get("volume_ml")
        if v is None:
            continue
        mem = [g for g in own.get(i, []) if g in gvol]
        gm = j["gt_match"]["items"].get(str(i)) or {}
        sd.items[i] = {"n_gt": int(gm.get("n_gt", 0)), "target_ml": float(gm.get("target_ml") or 0.0), "vol": float(v), "env": float(it.get("mass_volume_ml", it.get("volume_envelope_ml") or 0.0)), "foot": it.get("footprint_cm2"), "height": it.get("height_mm"),
                       "name_own": norm(lab_names.get(str(i)) or it.get("name")), "own_name": gname[max(mem, key=lambda g: gvol[g])] if mem else None,
                       "idx": np.nonzero(lab_roi == i)[0], "mass_pipeline": it.get("mass_g"), "ratio": (float(it["volume_ml"]) / float(it["volume_pipeline_ml"])
                                                                                                        if it.get("volume_pipeline_ml") else 1.0)}
        sd.votes[i] = (inst.get(str(i)) or {}).get("name_px") or {}
    sd.fg = (lab_roi > 0) & (lab_roi < 252)
    sd.meta["container_pred"] = (j.get("support") or {}).get("container")
    sd.lab_roi = lab_roi
    sd.h0_names = json.loads(str(Z["h0_names"])) if "h0_names" in Z else {}
    if truth is not None:
        sd.truth = truth
    return sd


# ----------------------------------------------------------------------------- evidence
_POST_CACHE: dict = {}


def posterior(sd: SceneData, beta: float, rescale: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """(names-only p (n, K), p_background (n,)) of the H1 posterior (frozen phase-1 settings: eps .02, c_t .3) with the per-name rescale computed over the BASELINE foreground points."""
    cache = sd.__dict__.setdefault("_post", {})                 # per-object cache (an id()-keyed global would return a stale posterior after garbage collection)
    k = (beta, rescale)
    if k not in cache:
        cfg = {**HV.DEFAULT, "beta": beta, "rescale": rescale}
        p = HV.posterior_cfg(sd.Z, cfg, sd.fg)
        cache[k] = (H.food_names(p), p[:, -1].astype(np.float64))
    return cache[k]


def border_dist(sd: SceneData, ids: list[int]) -> dict[int, np.ndarray]:
    """per point of each instance: distance (m) to the nearest point of ANOTHER kept instance (capped 0.05)."""
    X = sd.Z["xyz"].astype(np.float64)
    allidx = np.concatenate([sd.items[i]["idx"] for i in ids]) if ids else np.zeros(0, int)
    lab = np.concatenate([np.full(len(sd.items[i]["idx"]), i) for i in ids]) if ids else np.zeros(0, int)
    out = {i: np.full(len(sd.items[i]["idx"]), 0.05) for i in ids}
    if len(ids) < 2 or not len(allidx):
        return out
    tree = cKDTree(X[allidx])
    for i in ids:
        pts = X[sd.items[i]["idx"]]
        if not len(pts):
            continue
        oth = lab != i
        t2 = cKDTree(X[allidx[oth]])
        d, _ = t2.query(pts, k=1, distance_upper_bound=0.05)
        out[i] = np.where(np.isfinite(d), d, 0.05)
    return out


def instance_stats(sd: SceneData, cfg: dict) -> dict:
    """Per instance: weighted mean log p / mean p / argmax shares (names-only), mean background probability, mean Lab colour, ln volume; weights = min(views, cap)/cap x border weight."""
    beta = cfg.get("beta", 1.0)
    q, pbg = posterior(sd, beta, cfg.get("rescale", True))
    ids = sorted(sd.items)
    d0 = cfg.get("d0", 0.0)
    bd = border_dist(sd, ids) if d0 > 0 else {}
    lab = rgb_to_lab(sd.Z["rgb"])
    K = len(sd.names)
    out = {"ids": ids, "logp": np.zeros((len(ids), K)), "p": np.zeros((len(ids), K)), "share": np.zeros((len(ids), K)), "bg": np.zeros(len(ids)), "lab": np.zeros((len(ids), 3)),
           "n": np.zeros(len(ids))}
    for r, i in enumerate(ids):
        idx = sd.items[i]["idx"]
        if not len(idx):
            out["logp"][r] = out["p"][r] = out["share"][r] = 1.0 / max(K, 1)
            out["lab"][r] = np.nan
            continue
        w = np.minimum(sd.Z["nviews"][idx].astype(np.float64), N_VIEW_CAP) / N_VIEW_CAP
        if d0 > 0:
            w = w * (1.0 - np.exp(-bd[i] / d0))
        w = w + 1e-6
        ws = w.sum()
        qi = q[idx].astype(np.float64)
        out["logp"][r] = (w[:, None] * np.log(qi + 1e-3)).sum(0) / ws
        out["p"][r] = (w[:, None] * qi).sum(0) / ws
        am = qi.argmax(1)
        out["share"][r] = np.bincount(am, weights=w, minlength=K) / ws
        out["bg"][r] = float((w * pbg[idx]).sum() / ws)
        out["lab"][r] = (w[:, None] * lab[idx]).sum(0) / ws
        out["n"][r] = len(idx)
    out["lnv"] = np.log(np.maximum([sd.items[i]["vol"] for i in ids], 1e-3))
    return out


def name_colour(sd: SceneData, cfg: dict) -> np.ndarray:
    """(K, 3) heatmap colour model of each name: mean Lab of the baseline foreground points weighted by q_k^2 (GT-free)."""
    q, _ = posterior(sd, cfg.get("beta", 1.0), cfg.get("rescale", True))
    lab = rgb_to_lab(sd.Z["rgb"])
    m = sd.fg
    w = q[m].astype(np.float64) ** 2 + 1e-9
    return (w.T @ lab[m]) / w.sum(0)[:, None]


def item_mass(sd: SceneData, i: int, name: str) -> float:
    from foodscan.density_table import estimate_mass
    it = sd.items[i]
    if name not in it.setdefault("_mass", {}):
        try:
            it["_mass"][name] = float(estimate_mass(name, None, it["env"], it["foot"], it["height"])["mass_g"])
        except Exception:                                                                   # noqa: BLE001
            it["_mass"][name] = float(it["mass_pipeline"] or 0.0)
    return it["_mass"][name]


def evidence_matrix(sd: SceneData, cfg: dict, st: dict | None = None) -> tuple[np.ndarray, dict]:
    """S (n_inst, K): A1 = weighted aggregated heatmap evidence (cfg agg 'logp' | 'p').  A2 priors (cfg lam_v, lam_o, lam_c) are added when their weights are > 0."""
    st = st or instance_stats(sd, cfg)
    S = st["logp"].copy() if cfg.get("agg", "logp") == "logp" else st["p"].copy()
    ids, K = st["ids"], len(sd.names)
    if cfg.get("lam_v", 0) > 0 or cfg.get("lam_o", 0) > 0:
        lnu = np.array([np.log(UNIT_G.get(n, 60.0)) for n in sd.names])
        lnm = np.array([[np.log(max(item_mass(sd, i, n), 1e-3)) for n in sd.names] for i in ids])
        if cfg.get("lam_v", 0) > 0:
            S = S - cfg["lam_v"] * 0.5 * ((lnm - lnu[None, :]) / SIG_LNM) ** 2
        if cfg.get("lam_o", 0) > 0 and len(ids) >= 2 and K >= 2:
            zi = (st["lnv"] - st["lnv"].mean()) / (st["lnv"].std() + 1e-6)
            zk = (lnu - lnu.mean()) / (lnu.std() + 1e-6)
            S = S + cfg["lam_o"] * zi[:, None] * zk[None, :]
    if cfg.get("lam_c", 0) > 0:
        mu = name_colour(sd, cfg)
        dc = np.linalg.norm(np.nan_to_num(st["lab"], nan=0.0)[:, None, :] - mu[None, :, :], axis=2) / 20.0
        S = S - cfg["lam_c"] * dc
    return S, st


# ----------------------------------------------------------------------------- assignment
def _coherence(cols_name: list[int], st: dict, lam_s: float) -> float:
    """lam_s x sum over names with >= 2 holders of n_k (var(ln v) / 0.25 + mean_c var(Lab_c) / 100)."""
    if lam_s <= 0:
        return 0.0
    pen = 0.0
    byk = defaultdict(list)
    for r, k in enumerate(cols_name):
        if k >= 0:
            byk[k].append(r)
    for k, rs in byk.items():
        if len(rs) >= 2:
            lv = st["lnv"][rs]
            lb = np.nan_to_num(st["lab"][rs], nan=0.0)
            pen += len(rs) * (lv.var() / 0.25 + lb.var(0).mean() / 100.0)
    return lam_s * pen


def solve(sd: SceneData, S: np.ndarray, st: dict, cfg: dict) -> tuple[dict, dict]:
    """Count-constrained assignment.  Required slots (name k x count) get a bonus M so they are filled whenever instances suffice; with more instances than slots every extra
    instance joins its best name (same-name fragment) unless its mean background probability exceeds tau_bg (-> non-food, name None); with fewer, a name left unfilled may take a
    share of an instance whose argmax shares are bimodal (both >= f_bi).  A2 (lam_s > 0) refines the Hungarian result by swaps with a same-name coherence penalty.
    -> ({item id: [(name, fraction)] or None}, diagnostics)"""
    ids = st["ids"]
    n, K = S.shape
    diag = {"n_inst": n, "n_slots": int(sum(sd.counts)), "extra": [], "nonfood": [], "bimodal": []}
    if n == 0:
        return {}, diag
    slots = [k for k in range(K) for _ in range(sd.counts[k])]
    T = len(slots)
    M = 1e3
    best = S.argmax(1)
    cost = np.full((n, T + n), 1e9)
    for s, k in enumerate(slots):
        cost[:, s] = -S[:, k] - M
    flag = (st["bg"] > cfg["tau_bg"]) if cfg.get("tau_bg") is not None else np.zeros(n, bool)
    for i in range(n):                                    # an instance that looks like background is the first candidate for "extra" (-> non-food) when instances outnumber slots
        cost[i, T + i] = -S[i, best[i]] - (M / 2 if flag[i] else 0.0)
    r, c = linear_sum_assignment(cost)
    col = {int(a): int(b) for a, b in zip(r, c)}

    def names_of(colmap):
        return [slots[colmap[i]] if colmap[i] < T else int(best[i]) for i in range(n)]

    lam_s = cfg.get("lam_s", 0.0)
    if lam_s > 0 and n >= 3:
        def J(colmap):
            return sum(-cost[i, colmap[i]] for i in range(n)) - _coherence(names_of(colmap), st, lam_s)
        cur = J(col)
        improved = True
        guard = 0
        while improved and guard < 20:
            improved, guard = False, guard + 1
            for a in range(n):
                for b in range(a + 1, n):
                    if col[a] == col[b]:
                        continue
                    col2 = dict(col)
                    col2[a], col2[b] = col[b], col[a]
                    if (col2[a] >= T and col2[a] != T + a) or (col2[b] >= T and col2[b] != T + b):
                        continue                                                # private columns are bound to their instance
                    v = J(col2)
                    if v > cur + 1e-9:
                        col, cur, improved = col2, v, True
    out: dict = {}
    filled = defaultdict(int)
    for i in range(n):
        if col[i] < T:
            out[ids[i]] = [(sd.names[slots[col[i]]], 1.0)]
            filled[slots[col[i]]] += 1
    for i in range(n):
        if col[i] >= T:                                                          # extra instance
            diag["extra"].append(ids[i])
            if cfg.get("tau_bg") is not None and st["bg"][i] > cfg["tau_bg"]:
                out[ids[i]] = None
                diag["nonfood"].append(ids[i])
            else:
                out[ids[i]] = [(sd.names[int(best[i])], 1.0)]
    unfilled = [k for k in range(K) if filled[k] < sd.counts[k]]
    f_bi = cfg.get("f_bi")
    if f_bi is not None and unfilled and n < T:
        used = set()
        for k2 in unfilled:
            cand = []
            for i in range(n):
                if ids[i] in used or out.get(ids[i]) is None:
                    continue
                k1 = sd.names.index(out[ids[i]][0][0])
                if k1 == k2:
                    continue
                s1, s2 = st["share"][i, k1], st["share"][i, k2]
                if s1 >= f_bi and s2 >= f_bi:
                    cand.append((min(s1, s2), i, k1, s1, s2))
            if cand:
                _, i, k1, s1, s2 = max(cand)
                out[ids[i]] = [(sd.names[k1], s1 / (s1 + s2)), (sd.names[k2], s2 / (s1 + s2))]
                used.add(ids[i])
                diag["bimodal"].append({"item": ids[i], "names": [sd.names[k1], sd.names[k2]], "shares": [float(s1), float(s2)]})
    return out, diag


# ----------------------------------------------------------------------------- comparators
def own_names_assignment(sd: SceneData) -> dict:
    """The arm's own item names (names outside the oracle name set are unassigned; the namesP convention of eval.volseg_score)."""
    return {i: ([(it["name_own"], 1.0)] if it["name_own"] in sd.names else None) for i, it in sd.items.items()}


def oracle_identity_assignment(sd: SceneData) -> dict:
    """CEILING (uses GT): each kept item carries the name of the (largest) GT item it owns; orphan fragments keep their own name when it is an oracle name."""
    out = {}
    for i, it in sd.items.items():
        nm = it["own_name"] or (it["name_own"] if it["name_own"] in sd.names else None)
        out[i] = [(nm, 1.0)] if nm else None
    return out


def hungarian_count_assignment(sd: SceneData) -> dict:
    """The geometric count stage's renaming alone (eval.segmethods.geom_count.assign_names): Hungarian between the instances' 2D name-vote shares (lift name_px) and the name slots;
    instances not given a slot keep their own name."""
    ids = sorted(sd.items)
    slots = [n for n, c in zip(sd.names, sd.counts) for _ in range(c)]
    out = {i: ([(sd.items[i]["name_own"], 1.0)] if sd.items[i]["name_own"] in sd.names else None) for i in ids}
    if not ids or not slots:
        return out
    V = np.zeros((len(ids), len(slots)))
    for a, i in enumerate(ids):
        v = sd.votes.get(i) or {sd.items[i]["name_own"]: 1.0}
        tot = max(sum(v.values()), 1e-9)
        for b, n in enumerate(slots):
            V[a, b] = sum(px for k, px in v.items() if norm(k) == n) / tot
    r, c = linear_sum_assignment(-V)
    for a, b in zip(r, c):
        out[ids[a]] = [(slots[b], 1.0)]
    return out


# ----------------------------------------------------------------------------- scoring
def _kcal_per_g(name: str) -> tuple[float, bool]:
    from foodscan.nutrition import generic_per100g, local_per100g
    p = local_per100g(name)
    if p is None:
        return generic_per100g()["kcal"] / 100.0, True
    return p["kcal"] / 100.0, False


def evaluate(sd: SceneData, assign: dict, kcal: bool = True) -> dict:
    """-> {'names': {name: [gt_ml, est_ml]}, 'tot': [gt, est], 'acc': {gid: bool}, 'n_gt', 'kcal': {...} | None, 'item_ape_named': {gid: ape}}.
    Volume is the item's raw pipeline volume; a fractional assignment adds fraction x volume to each of its names; non-food items leave the total."""
    est: dict = defaultdict(float)
    tot = 0.0
    for i, it in sd.items.items():
        a = assign.get(i)
        if a is None:
            continue
        tot += it["vol"]
        for n, f in a:
            if n in sd.gt_names:
                est[n] += f * it["vol"]
    names = {n: [g, est.get(n, 0.0)] for n, g in sd.gt_names.items() if g > 0}
    acc, item_named = {}, {}
    for gid, g in sd.gt.items():
        i = g["item"]
        a = assign.get(i) if i is not None else None
        pn = max(a, key=lambda x: x[1])[0] if a else None
        acc[gid] = bool(pn == g["name"])
        item_named[gid] = (abs(sd.items[i]["vol"] / g["vol"] - 1) * 100 if (i is not None and acc[gid]) else 100.0)
    out = {"names": names, "tot": [sum(g["vol"] for g in sd.gt.values()), tot], "acc": acc, "item_ape_named": item_named, "kcal": None}
    if kcal and sd.truth is not None:
        tr = {int(x["id"]): x for x in sd.truth["items"] if x["volume_ml"] > 1.0 and not x.get("off_container")}
        if tr and all(x.get("mass_g") and x.get("kcal") is not None for x in tr.values()):
            kn_est: dict = defaultdict(float)
            kitem: dict = {}
            ktot = 0.0
            for i, it in sd.items.items():
                a = assign.get(i)
                if a is None:
                    continue
                kc = 0.0
                for n, f in a:
                    cg, _ = _kcal_per_g(n)
                    kk = f * cg * item_mass(sd, i, n)
                    kn_est[n] += kk
                    kc += kk
                kitem[i] = kc
                ktot += kc
            kn_gt: dict = defaultdict(float)
            for g, x in tr.items():
                kn_gt[norm(x["name"])] += float(x["kcal"])
            krow = {}
            for gid, x in tr.items():
                i = sd.gt[gid]["item"] if gid in sd.gt else None
                krow[gid] = abs(kitem.get(i, 0.0) / float(x["kcal"]) - 1) * 100 if i is not None else 100.0
            out["kcal"] = {"names": {n: [g, kn_est.get(n, 0.0)] for n, g in kn_gt.items() if g > 0}, "tot": [sum(kn_gt.values()), ktot], "item_ape": krow}
    return out


def units(evals: dict[str, dict], what: str, filt=None) -> dict[str, np.ndarray]:
    """scene -> array of unit errors (APE %): what = name | scan | item_named | acc_err (1 - accuracy, %) | kname | kscan | kitem."""
    out = {}
    for sc, e in evals.items():
        if what == "name":
            v = [(n, t) for n, t in sorted(e["names"].items()) if t[0] > 0 and (filt is None or filt(sc, n))]
            out[sc] = np.array([abs(t[1] / t[0] - 1) * 100 for n, t in v])
        elif what == "scan":
            out[sc] = np.array([abs(e["tot"][1] / e["tot"][0] - 1) * 100]) if e["tot"][0] > 0 else np.zeros(0)
        elif what == "item_named":
            out[sc] = np.array([v for g, v in sorted(e["item_ape_named"].items()) if filt is None or filt(sc, g)])
        elif what == "acc":
            out[sc] = np.array([100.0 * a for g, a in sorted(e["acc"].items()) if filt is None or filt(sc, g)])
        elif e["kcal"] is None:
            out[sc] = np.zeros(0)
        elif what == "kname":
            v = [(n, t) for n, t in sorted(e["kcal"]["names"].items()) if t[0] > 0 and (filt is None or filt(sc, n))]
            out[sc] = np.array([abs(t[1] / t[0] - 1) * 100 for n, t in v])
        elif what == "kscan":
            out[sc] = np.array([abs(e["kcal"]["tot"][1] / e["kcal"]["tot"][0] - 1) * 100])
        elif what == "kitem":
            out[sc] = np.array([v for g, v in sorted(e["kcal"]["item_ape"].items()) if filt is None or filt(sc, g)])
    return out
