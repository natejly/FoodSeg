"""Nutrition5k end-to-end plated calorie benchmark, single overhead RGB-D frame (results/n5k_e2e/PREREG.md).

Stages (cluster = Bouchet, laptop = GPT calls only):
    split    N5K OUT                     TUNE / TEST / TEST-G id lists (cluster)
    export   N5K IDS OUT                 overhead rgb.png -> small JPEG (cluster)
    qwen     N5K IDS OUT                 B0 names: foodscan.naming.name_scan on the frame, vLLM Qwen3-VL-8B (cluster, $OPENAI_BASE_URL)
    oracle   N5K IDS OUT                 O-N names: the dish's N5k ingredient names, largest true mass first (cluster)
    gptnames JPEGDIR IDS OUT             B1 names: gpt-6.2-sol on the frame (laptop)
    seg      N5K IDS OUT NAMES...        SAM 3, C1 config ("single food item", merge none), one npz per dish (cluster GPU); NAMES = arm=file.json
    geom     N5K IDS SEGDIR OUT          per item: volume (V1 ring plane / V2 container surface), mass, L1 kcal (cluster CPU)
    crops    GEOM OUT                    item crops for the GPT kcal/g assist (cluster)
    assist   GEOM CROPS OUT              B2: gpt_assist.assist per item (laptop)
    score    N5K GEOM OUT [--assist F]   tables (anywhere)

Single-view variant: volume is the height-map integral above a plane (an envelope, hidden undersides included). The orbit steps
(TSDF fusion, carving, pose refinement, the learned volume correction) do not apply to one frame.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

try:        # the vLLM env (qwen stage) has no open3d; only the geometry / scoring stages need these
    from eval.nutrition5k import (F_PX, UP, backproject, dish_volume, is_bowl, load_depth_m, read_metadata, read_split, ring_plane,
                                  BOWL_RIM, ON_SCALE_RIM)
except ModuleNotFoundError as _e:
    if _e.name != "open3d":
        raise

SEED = 20261130
GENERIC_PROMPT = "single food item"
MIN_PX = 150            # an item smaller than this (about 1 cm2) is dropped
MAX_ITEMS_ASSIST = 3    # B2: items priced by the GPT assist per dish (TUNE ran with 5; TEST-G uses 3 for budget, PREREG amendment 1)
ARMS = ("B0", "B1", "ON")      # name sources: Qwen3-VL-8B, gpt-6.2-sol, true N5k ingredients


def jpg(rgb_bgr: np.ndarray, q: int = 90) -> bytes:
    return cv2.imencode(".jpg", rgb_bgr, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()


def ids_of(path) -> list[str]:
    return [l.strip() for l in open(path) if l.strip()]


def jdump(obj, path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj))


# ------------------------------------------------------------------ split
def cmd_split(a):
    root, out = Path(a.n5k), Path(a.out)
    img = root / "imagery/realsense_overhead"
    meta = read_metadata(root)
    ok = lambda d: d in meta and (img / d / "rgb.png").exists() and (img / d / "depth_raw.png").exists()   # noqa: E731
    tr = sorted(d for d in read_split(root, "depth_train_ids") if ok(d))
    te = sorted(d for d in read_split(root, "depth_test_ids") if ok(d))
    rng = np.random.default_rng(SEED)
    tune = sorted(rng.choice(tr, 100, replace=False).tolist())
    testg = [te[i] for i in rng.permutation(len(te))[:250]]
    out.mkdir(parents=True, exist_ok=True)
    for n, v in (("tune_ids", tune), ("test_ids", te), ("test_g_ids", testg)):
        (out / f"{n}.txt").write_text("\n".join(v) + "\n")
    print(len(tr), "train with overhead;", len(te), "test; tune", len(tune), "test_g", len(testg))


def cmd_export(a):
    img = Path(a.n5k) / "imagery/realsense_overhead"
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for d in ids_of(a.ids):
        (out / f"{d}.jpg").write_bytes(jpg(cv2.imread(str(img / d / "rgb.png")), 90))


# ------------------------------------------------------------------ names
def cmd_qwen(a):
    from foodscan import naming
    img = Path(a.n5k) / "imagery/realsense_overhead"
    ids = ids_of(a.ids)
    res = json.loads(Path(a.out).read_text()) if Path(a.out).exists() else {}

    def one(d):
        rgb = cv2.cvtColor(cv2.imread(str(img / d / "rgb.png")), cv2.COLOR_BGR2RGB)
        try:
            items = naming.name_scan([rgb], backend="openai")      # the main path's naming call (Qwen3-VL-8B via vLLM), one view
        except Exception as e:                                      # noqa: BLE001
            return d, {"names": [], "error": type(e).__name__}
        return d, {"names": [i["name"] for i in items], "container": [i.get("container") for i in items]}
    todo = [d for d in ids if d not in res]
    with ThreadPoolExecutor(a.workers) as ex:
        for k, (d, r) in enumerate(ex.map(one, todo)):
            res[d] = r
            if k % 50 == 0:
                print("qwen", k, len(todo), flush=True)
    jdump(res, a.out)


def cmd_oracle(a):
    meta = read_metadata(Path(a.n5k))
    out = {}
    for d in ids_of(a.ids):
        ing = sorted(meta[d]["ingredients"], key=lambda t: -t[1])
        out[d] = {"names": [n for n, _ in ing]}
    jdump(out, a.out)


GPT_SYSTEM = ("You are labelling an overhead photo of a plated meal (a cafeteria dish on a scale) for a nutrition study. "
              "List every distinct food item in the scene, most prominent first. Give each the most specific common name a diner or a menu would use "
              "('green curry', 'scrambled eggs', 'roasted potatoes', not 'curry', 'eggs', 'vegetables'). "
              "A sauce, dressing, topping or garnish that is visibly separate from the food beneath it is its own item. "
              "Do not merge distinct foods. Do not list utensils, the table, the plate or bowl, or drinks. "
              "For each item give count (the number of separate pieces or servings of it visible, 1 for a single mass) and confidence (0 to 1 that the name is right).")
GPT_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["items"], "properties": {"items": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["name", "count", "confidence"],
    "properties": {"name": {"type": "string"}, "count": {"type": "integer"}, "confidence": {"type": "number"}}}}}}
PRICE = {"in": 10.0, "out": 40.0}      # assumed $/MTok (sync); true prices unknown (same assumption as results/gpt_naming)
MODEL = "gpt-6.2-sol"


def cost(u) -> float:
    return (u["in"] * PRICE["in"] + u["out"] * PRICE["out"]) / 1e6


def cmd_gptnames(a):
    import base64

    from foodscan.gpt_assist import _make_client, check_model
    check_model(MODEL)
    cl = _make_client()
    assert cl is not None, "no OPENAI_API_KEY"
    res = json.loads(Path(a.out).read_text()) if Path(a.out).exists() else {}
    jd = Path(a.jpegdir)

    def one(d):
        b = base64.b64encode((jd / f"{d}.jpg").read_bytes()).decode()
        c = [{"type": "input_image", "image_url": "data:image/jpeg;base64," + b, "detail": "high"}, {"type": "input_text", "text": "List the food items in this scene."}]
        r = cl.responses.create(model=MODEL, instructions=GPT_SYSTEM, input=[{"role": "user", "content": c}], max_output_tokens=8000,
                                reasoning={"effort": "medium"}, text={"format": {"type": "json_schema", "name": "foods", "strict": True, "schema": GPT_SCHEMA}})
        u = {"in": r.usage.input_tokens, "out": r.usage.output_tokens}
        try:
            items = json.loads(r.output_text)["items"]
        except Exception:                                           # noqa: BLE001
            items = []
        return d, {"names": [i["name"] for i in items], "items": items, "usage": u}
    todo = [d for d in ids_of(a.ids) if d not in res]
    spent = sum(cost(v["usage"]) for v in res.values())
    with ThreadPoolExecutor(8) as ex:
        for k, (d, r) in enumerate(ex.map(one, todo)):
            res[d] = r
            spent += cost(r["usage"])
            if k % 25 == 0:
                jdump(res, a.out)
                print("gpt names", k, len(todo), f"assumed ${spent:.2f}", flush=True)
    jdump(res, a.out)
    print(f"gpt names done {len(res)}, assumed ${spent:.2f}")


# ------------------------------------------------------------------ segmentation (single frame, image mode of foodscan.segment)
def segment_dish(be, img, names, cache, container_prior=None):
    """One frame, the main path's image-mode logic: generic 'single food item' (C1) at 0.3 + simplified-name prompts + container / clutter classes,
    refine_frame, instance naming (_choose_name, name_generic), merge none. Returns (label map uint16 HxW, {label: name})."""
    from PIL import Image

    from foodscan import segment as S
    prompts = S.prompt_names(names, 12, False)
    origin = S.prompt_origin(names, 12, False)
    nth = S.name_thresholds(prompts)
    ath = S.AUX_THRESH
    aux = [(nm, "container") for nm in S.CONTAINER_PROMPTS] + [(nm, "clutter") for nm in S.CLUTTER_PROMPTS]
    fixed_of = {"container": S.CONTAINER, "clutter": S.CLUTTER}
    acc = S.LabelAccumulator(960, np.uint16)
    raw = {"next": S.FIRST_RAW_ID}

    def take():
        raw["next"] += 1
        return raw["next"] - 1

    def det(prompt, thr):
        if prompt not in cache:
            ms, ss = be.detect(cache["_state"], GENERIC_PROMPT if prompt == S.FOOD else prompt)
            cache[prompt] = (np.asarray(ms).astype(bool), np.asarray(ss, np.float32))
        ms, ss = cache[prompt]
        keep = np.argsort(-ss)[:40]
        return [(float(ss[i]), acc._fit(ms[i])) for i in keep if ss[i] >= thr]
    food_l = det(S.FOOD, S.FOOD_THRESH)
    name_d = {nm: det(nm, nth[nm]) for nm in prompts}
    for nm, k in aux:
        for s, m in det(nm, ath[k]):
            acc.add(0, fixed_of[k], s, m, S.KIND_PRIOR[k])
    food = {take(): (s, m) for s, m in food_l}
    dets = [(take(), nm, s, m) for nm, lst in name_d.items() for s, m in lst]
    name_px, gsc = {}, {}
    if food or dets:
        S._emit(acc, 0, S.refine_frame(food, dets, 0.7, 0.05), name_px, gsc)
    meta = {g: {"name": S._choose_name(px), "name_px": px} for g, px in name_px.items()}
    S.name_generic(meta, prompts)
    lab = acc.frame(0)
    out = {}
    for g, v in meta.items():
        if (lab == g).sum() >= MIN_PX:
            out[g] = origin.get(v["name"], v["name"])         # "food" stays "food"
    return lab, out


def cmd_seg(a):
    from PIL import Image

    from foodscan import segment as S
    img = Path(a.n5k) / "imagery/realsense_overhead"
    names = {k: json.loads(Path(v).read_text()) for k, v in (x.split("=", 1) for x in a.names)}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    be = S.Sam3ImageBackend(min_thresh=S.NAME_THRESH)
    ids = [d for d in ids_of(a.ids) if not (out / f"{d}.npz").exists()]
    for k, d in enumerate(ids):
        pil = Image.open(img / d / "rgb.png").convert("RGB")
        cache = {"_state": be.set_image(pil)}
        z = {}
        for arm, nm in names.items():
            if d not in nm:                                          # e.g. B1 names exist for TUNE + TEST-G only
                continue
            lab, inst = segment_dish(be, pil, nm.get(d, {}).get("names") or [], cache)
            z[f"lab_{arm}"] = lab
            z[f"meta_{arm}"] = np.array(json.dumps({str(g): n for g, n in inst.items()}))
        np.savez_compressed(out / f"{d}.npz", **z)
        if k % 20 == 0:
            print("seg", k, len(ids), flush=True)


# ------------------------------------------------------------------ geometry, mass, L1 kcal
def _price(name, vol_ml, fp, hh):
    from foodscan.density_table import estimate_mass
    from foodscan.nutrition import generic_per100g, local_per100g
    m = estimate_mass(name, None, vol_ml, fp, hh)
    per = (local_per100g(name) if name != "food" else generic_per100g()) or generic_per100g()
    return {"kind": m["kind"], "mass": float(m["mass_g"]), "dens": float(m["density_used_g_ml"]), "kcal100": float(per["kcal"]), "src": per["source"]}


def _item_vols(depth, lab, items):
    """Per item {v1: ring-plane height map volume, v2: container-surface volume (bowl: fitted dish surface, plate / off-scale: ring plane), fp cm2, hh mm}."""
    from foodscan.volume import height_map_volume
    union = np.isin(lab, list(items))
    plane = ring_plane(depth, union)
    H, W = depth.shape
    valid = depth > 0
    px_area = np.where(valid, (depth / F_PX) ** 2 * 1e4, np.nan)
    mean_area = float(np.nanmean(px_area[union])) if np.isfinite(px_area[union]).any() else (0.359 / F_PX) ** 2 * 1e4
    maps = {}
    try:
        r = dish_volume(depth, union, maps=maps)
        fallback = r["n_dishes"] == 0 or r["dish_rim_mm"] < 1000 * ON_SCALE_RIM
        bowl = (not fallback) and r["dish_rim_mm"] > 1000 * BOWL_RIM
    except Exception:                                                # noqa: BLE001
        bowl = False
    out = {}
    for g in items:
        m = lab == g
        obj = backproject(depth, cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
        h = plane.height(obj)
        obj = obj[(h > 0) & (h < 0.15)]
        v1 = height_map_volume(obj, plane) if len(obj) >= 4 else 0.0
        v2 = v1
        if bowl:
            t = maps["dish_thick"][m]
            ok = np.isfinite(t)
            v2 = float(np.nansum(t[ok] * px_area[m][ok]) * 100 + (~ok).sum() * (t[ok].mean() if ok.any() else 0.0) * 100 * mean_area) if ok.any() else 0.0
        hv = plane.height(backproject(depth, m))
        out[g] = {"v1": float(v1), "v2": float(v2), "bowl": bool(bowl),
                  "fp": float(np.nansum(px_area[m]) + (~valid[m]).sum() * mean_area),
                  "hh": float(1000 * np.percentile(hv, 98)) if len(hv) else 0.0}
    return out


def geom_one(args):
    n5k, d, segdir = args
    from foodscan import matching
    matching.set_level("L1")
    depth = load_depth_m(Path(n5k) / "imagery/realsense_overhead" / d / "depth_raw.png")
    z = np.load(Path(segdir) / f"{d}.npz")
    rec = {}
    for arm in ARMS:
        if f"lab_{arm}" not in z:
            continue
        lab, inst = z[f"lab_{arm}"], {int(g): n for g, n in json.loads(str(z[f"meta_{arm}"])).items()}
        if lab.shape != depth.shape:
            lab = cv2.resize(lab, depth.shape[::-1], interpolation=cv2.INTER_NEAREST)
        items = []
        if inst:
            try:
                vols = _item_vols(depth, lab, inst)
            except Exception as e:                                   # noqa: BLE001
                vols, items = {}, [{"error": repr(e)}]
            for g, n in inst.items():
                if g not in vols:
                    continue
                v = vols[g]
                it = {"g": g, "name": n, "px": int((lab == g).sum()), **v}
                for tag in ("v1", "v2"):
                    if v[tag] > 0:
                        it[f"p_{tag}"] = _price(n, v[tag], v["fp"], v["hh"])
                items.append(it)
        rec[arm] = items
    return d, rec


def cmd_geom(a):
    from multiprocessing import Pool
    ids = ids_of(a.ids)
    with Pool(a.workers) as p:
        res = dict(p.imap_unordered(geom_one, [(a.n5k, d, a.segdir) for d in ids], chunksize=4))
    jdump(res, a.out)
    print("geom", len(res))


def cmd_crops(a):
    """Crops of the largest MAX_ITEMS_ASSIST items of arm B1 (by v1 volume), read from the dish rgb + the seg npz."""
    g = json.loads(Path(a.geom).read_text())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for d, rec in g.items():
        z = np.load(Path(a.segdir) / f"{d}.npz")
        if "lab_B1" not in z:
            continue
        rgb = cv2.imread(str(Path(a.n5k) / "imagery/realsense_overhead" / d / "rgb.png"))
        lab = z["lab_B1"]
        lab = cv2.resize(lab, rgb.shape[1::-1], interpolation=cv2.INTER_NEAREST) if lab.shape != rgb.shape[:2] else lab
        its = sorted([i for i in rec.get("B1", []) if i.get("p_v1")], key=lambda i: -i["v1"])[:MAX_ITEMS_ASSIST]
        for it in its:
            ys, xs = np.nonzero(lab == it["g"])
            mx, my = (xs.max() - xs.min() + 1) * 0.15, (ys.max() - ys.min() + 1) * 0.15
            x0, y0 = max(0, int(xs.min() - mx)), max(0, int(ys.min() - my))
            x1, y1 = min(rgb.shape[1], int(xs.max() + 1 + mx)), min(rgb.shape[0], int(ys.max() + 1 + my))
            (out / f"{d}_{it['g']}.jpg").write_bytes(jpg(rgb[y0:y1, x0:x1], 85))
            manifest[f"{d}_{it['g']}"] = {"dish": d, "g": it["g"]}
    jdump(manifest, out / "manifest.json")
    print("crops", len(manifest))


def cmd_assist(a):
    """B2 on the laptop: gpt_assist.assist per item (1 crop, geometry from V1, name = the B1 name), kcal/g only; cost counter with a hard cap."""
    from foodscan import gpt_assist
    cl = gpt_assist._make_client()
    assert cl is not None, "no OPENAI_API_KEY"
    usage = {"in": 0, "out": 0}
    orig = cl.responses.create

    def counted(**kw):
        r = orig(**kw)
        usage["in"] += r.usage.input_tokens
        usage["out"] += r.usage.output_tokens
        return r
    cl.responses.create = counted
    g = json.loads(Path(a.geom).read_text())
    man = json.loads((Path(a.crops) / "manifest.json").read_text())
    res = json.loads(Path(a.out).read_text()) if Path(a.out).exists() else {}
    ids = set(ids_of(a.ids)) if a.ids else None
    todo = [k for k, v in man.items() if k not in res and (ids is None or v["dish"] in ids)]

    def one(k):
        if cost(usage) > a.cap:
            return k, "capped"
        d, gid = man[k]["dish"], man[k]["g"]
        it = next(i for i in g[d]["B1"] if i["g"] == gid)
        geom = {"carved": it["v1"], "fp": it["fp"], "hh": it["hh"]}
        r = gpt_assist.assist([(Path(a.crops) / f"{k}.jpg").read_bytes()], [it["name"]], geom, model=MODEL, cl=cl)
        return k, r
    with ThreadPoolExecutor(8) as ex:
        for j, (k, r) in enumerate(ex.map(one, todo)):
            if r != "capped":
                res[k] = r
            if j % 25 == 0:
                jdump(res, a.out)
                print("assist", j, len(todo), f"assumed ${cost(usage):.2f}", flush=True)
    jdump(res, a.out)
    print(f"assist done {len(res)} items, usage {usage}, assumed ${cost(usage):.2f}")
    Path(str(a.out) + ".usage").write_text(json.dumps(usage))


# ------------------------------------------------------------------ scoring
def dish_pred(items, tag="v1", assist=None, dish=None, kcal_gt_g=None):
    """(mass, kcal, mass-weighted kcal/g, n priced) of the priced items; assist = {item key: result} replaces kcal/g of those items."""
    m = k = 0.0
    n = 0
    for it in items:
        p = it.get(f"p_{tag}")
        if not p:
            continue
        kg = p["kcal100"] / 100
        if assist is not None:
            r = assist.get(f"{dish}_{it['g']}")
            if r:
                kg = r["per100"]["kcal"] / 100
        m += p["mass"]
        k += p["mass"] * kg
        n += 1
    return m, k, (k / m if m > 0 else float("nan")), n


def stats(pred, gt):
    pred, gt = np.asarray(pred, float), np.asarray(gt, float)
    ape = 100 * np.abs(pred - gt) / gt
    return {"n": len(gt), "median_ape": float(np.median(ape)), "mean_ape": float(ape.mean()), "mae": float(np.abs(pred - gt).mean()),
            "mae_pct_mean": float(100 * np.abs(pred - gt).mean() / gt.mean()), "bias_pct": float(100 * (pred.sum() / gt.sum() - 1)),
            "within10": float(100 * (ape <= 10).mean()), "within20": float(100 * (ape <= 20).mean())}


def boot(vals_a, vals_b=None, n=2000, seed=0, f=np.mean):
    """95% CI of f(a) or of f(a) - f(b) (paired), resampling dishes."""
    rng = np.random.default_rng(seed)
    a_ = np.asarray(vals_a, float)
    b_ = None if vals_b is None else np.asarray(vals_b, float)
    out = []
    for _ in range(n):
        i = rng.integers(0, len(a_), len(a_))
        out.append(f(a_[i]) - (0 if b_ is None else f(b_[i])))
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]


def arm_table(meta, geom, ids, assist=None):
    """Per-dish predictions of every arm. Failure convention: a dish with no priced item predicts 0."""
    rows = {}
    for d in ids:
        gt = meta[d]
        kgt_g = gt["kcal"] / gt["mass"]
        rec = geom[d]
        r = {"gt_mass": gt["mass"], "gt_kcal": gt["kcal"]}
        for tag in ("v1", "v2"):
            for arm in ARMS:
                m, k, kg, n = dish_pred(rec.get(arm, []), tag)
                r[f"{arm}_{tag}"] = {"mass": m, "kcal": k, "n": n,
                                     "O_mass": gt["mass"] * kg if n else 0.0,        # true mass x the arm's own mass-weighted kcal/g
                                     "O_kcalg": m * kgt_g}                            # the arm's mass x the dish's true kcal/g
            if assist is not None:
                m, k, kg, n = dish_pred(rec.get("B1", []), tag, assist, d)
                r[f"B2_{tag}"] = {"mass": m, "kcal": k, "n": n, "O_mass": gt["mass"] * kg if n else 0.0, "O_kcalg": m * kgt_g}
        rows[d] = r
    return rows


def cmd_score(a):
    meta = read_metadata(Path(a.n5k))
    geom = json.loads(Path(a.geom).read_text())
    ids = [d for d in ids_of(a.ids) if d in geom]
    bad = [d for d in ids if meta[d]["kcal"] <= 0 or meta[d]["mass"] <= 0]       # APE undefined: excluded and reported (PREREG amendment 4)
    ids = [d for d in ids if d not in bad]
    print("excluded (GT kcal or mass <= 0):", len(bad), bad)
    assist = json.loads(Path(a.assist).read_text()) if a.assist else None
    rows = arm_table(meta, geom, ids, assist)
    out = {"n_dishes": len(ids), "excluded": bad, "arms": {}}
    gm = np.array([rows[d]["gt_mass"] for d in ids])
    gk = np.array([rows[d]["gt_kcal"] for d in ids])
    keys = [k for k in rows[ids[0]] if isinstance(rows[ids[0]][k], dict)]
    for k in keys:
        arm = k.split("_")[0]
        sel = [i for i, d in enumerate(ids) if ("B1" if arm == "B2" else arm) in geom[d]]      # B1 / B2 exist for TUNE + TEST-G dishes only
        if not sel:
            continue
        di = [ids[i] for i in sel]
        gm, gk = np.array([rows[d]["gt_mass"] for d in di]), np.array([rows[d]["gt_kcal"] for d in di])
        mass = np.array([rows[d][k]["mass"] for d in di])
        kc = np.array([rows[d][k]["kcal"] for d in di])
        ok = np.array([rows[d][k]["n"] > 0 for d in di])
        ape = 100 * np.abs(kc - gk) / gk
        o = {"kcal": stats(kc, gk), "mass": stats(mass, gm), "n_failed": int((~ok).sum()),
             "kcal_ci_median": boot(ape, f=np.median), "kcal_ci_mean": boot(ape),
             "O_mass_kcal": stats([rows[d][k]["O_mass"] for d in di], gk),
             "O_kcalg_kcal": stats([rows[d][k]["O_kcalg"] for d in di], gk), "n_dishes": len(di)}
        if ok.any():
            o["kcal_ok_only"] = stats(kc[ok], gk[ok])
        out["arms"][k] = o
    jdump({"summary": out, "rows": rows}, a.out)
    for k, o in out["arms"].items():
        print(f"{k:8s} kcal med {o['kcal']['median_ape']:5.1f} mean {o['kcal']['mean_ape']:5.1f} | mass med {o['mass']['median_ape']:5.1f} mean {o['mass']['mean_ape']:5.1f} "
              f"mae% {o['mass']['mae_pct_mean']:5.1f} | O_mass {o['O_mass_kcal']['median_ape']:5.1f} O_kcalg {o['O_kcalg_kcal']['median_ape']:5.1f} | failed {o['n_failed']}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *pos, **opt):
        p = sub.add_parser(name)
        for x in pos:
            p.add_argument(x)
        for k, v in opt.items():
            p.add_argument("--" + k, type=type(v) if v is not None else str, default=v)
        p.set_defaults(fn=fn)
        return p
    add("split", cmd_split, "n5k", "out")
    add("export", cmd_export, "n5k", "ids", "out")
    add("qwen", cmd_qwen, "n5k", "ids", "out", workers=32)
    add("oracle", cmd_oracle, "n5k", "ids", "out")
    add("gptnames", cmd_gptnames, "jpegdir", "ids", "out")
    add("seg", cmd_seg, "n5k", "ids", "out").add_argument("names", nargs="+")
    add("geom", cmd_geom, "n5k", "ids", "segdir", "out", workers=8)
    add("crops", cmd_crops, "n5k", "geom", "segdir", "out")
    add("assist", cmd_assist, "geom", "crops", "out", ids=None, cap=22.0)
    add("score", cmd_score, "n5k", "ids", "geom", "out", assist=None)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
