"""Benchmark VLM food naming: semantic match to GT names + downstream kcal/g error.

    # vLLM server already up on $OPENAI_BASE_URL (see scripts/bouchet/naming_bench.sbatch)
    python -m eval.naming_bench gen   --dataset n5k --model Qwen/Qwen3-VL-8B-Instruct --prompt base --out ../results/naming
    python -m eval.naming_bench score --dataset n5k --model Qwen/Qwen3-VL-8B-Instruct --prompt base --out ../results/naming
    python -m eval.naming_bench selfcheck

Prompts (foodscan.naming.PROMPTS): base = items/ingredients, atomic = atomic items + area + hidden.
Backend: --backend openai (vLLM) gemini ($GEMINI_API_KEY) or responses (OpenAI Responses API, $OPENAI_API_KEY); nothing else changes.
Output: <out>/<model>/<prompt>/<dataset>/{preds.jsonl,gen.json,summary.json,calibration.txt}
"""
import argparse
import csv
import io
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

PROJ = Path(os.environ.get("PROJ", "/nfs/roberts/project/cpsc4900/cpsc4900_njl36"))
N5K = PROJ / "datasets/Nutrition5k"
FSEG = PROJ / "datasets/FoodSeg103"
TAUS = (0.6, 0.7, 0.8, 0.9)
EMBEDDER = "BAAI/bge-large-en-v1.5"


# ---------------------------------------------------------------- data
def n5k_gt(split="test"):
    """{dish: [(ingredient, grams)]}, plus {dish: (total_kcal, total_g)}. Row = id, kcal, g, fat, carb, prot, then 7-col groups."""
    ids = (N5K / f"dish_ids/splits/depth_{split}_ids.txt").read_text().split()
    want, gt, tot = set(ids), {}, {}
    for f in ("dish_metadata_cafe1.csv", "dish_metadata_cafe2.csv"):
        for row in csv.reader(open(N5K / "metadata" / f)):
            if row and row[0] in want:
                acc = {}
                for i in range(6, len(row) - 6, 7):
                    acc[row[i + 1].strip().lower()] = acc.get(row[i + 1].strip().lower(), 0) + float(row[i + 2])
                gt[row[0]] = list(acc.items())
                tot[row[0]] = (float(row[1]), float(row[2]))
    return ids, gt, tot


def n5k_ingredients():
    rows = list(csv.reader(open(N5K / "metadata/ingredients_metadata.csv")))[1:]
    return [r[0].strip().lower() for r in rows], np.array([float(r[2]) for r in rows])


def fseg_gt():
    import pandas as pd
    id2l = {int(k): v.strip().lower() for k, v in json.load(open(FSEG / "id2label.json")).items()}
    df = pd.read_parquet(FSEG / "data/validation-00000-of-00001.parquet", columns=["id", "classes_on_image"])
    ids = [str(i) for i in df["id"]]
    return ids, {i: [(id2l[c], None) for c in sorted(set(cl)) if c != 0] for i, cl in zip(ids, df["classes_on_image"])}


def n5k_image(dish):
    from PIL import Image
    return np.array(Image.open(N5K / f"imagery/realsense_overhead/{dish}/rgb.png").convert("RGB"))


def fseg_images():
    import pandas as pd
    from PIL import Image
    df = pd.read_parquet(FSEG / "data/validation-00000-of-00001.parquet", columns=["id", "image"])
    return {str(i): (lambda b=im["bytes"]: np.array(Image.open(io.BytesIO(b)).convert("RGB"))) for i, im in zip(df["id"], df["image"])}


def side_views(dish, k, cache={}):
    """K side frames for a dish: sharpest frame per camera A-D (camera C is upside-down -> rotated 180), long side <= 768.
    Fewer than K cameras: top up with the remaining frames, evenly spaced in time. [] if the dish has none."""
    from PIL import Image
    if not cache:
        for r in csv.DictReader(open(N5K / "side_frames/index.csv")):
            cache.setdefault(r["dish_id"], []).append(r)
    rows = cache.get(dish, [])
    best = {}
    for r in rows:
        if r["camera"] not in best or float(r["sharpness"]) > float(best[r["camera"]]["sharpness"]):
            best[r["camera"]] = r
    pick = [best[c] for c in sorted(best)][:k]
    rest = sorted((r for r in rows if r not in pick), key=lambda r: int(r["frame_idx"]))
    need = min(k - len(pick), len(rest))
    pick += [rest[int(j)] for j in np.linspace(0, len(rest) - 1, need)] if need > 1 else rest[len(rest) // 2:][:need]
    out = []
    for r in pick:
        im = Image.open(r["path"]).convert("RGB")
        if r["camera"] == "C":
            im = im.rotate(180)
        im.thumbnail((768, 768))
        out.append(np.array(im))
    return out


# ---------------------------------------------------------------- generation
def parse(text):
    t = text.strip()
    d = json.loads(t[t.find("{"):t.rfind("}") + 1])
    if not isinstance(d.get("items"), list):
        raise ValueError("no items list")
    return d


def gen(a):
    from foodscan import naming
    from foodscan.naming import name_foods
    if a.dataset == "n5k":
        ids = n5k_gt()[0]
        load = {i: (lambda i=i: n5k_image(i)) for i in ids}
    else:
        ids = fseg_gt()[0]
        load = fseg_images()
    if a.views:  # multi-view: only dishes that have side frames
        have = {r["dish_id"] for r in csv.DictReader(open(N5K / "side_frames/index.csv"))}
        ids = [i for i in ids if i in have]
    ids = ids[: a.n] if a.n else ids

    def one(i):
        err = None
        for k in range(5):  # retry with exponential backoff (rate limits, transient 5xx)
            try:
                fr = [load[i]()] + (side_views(i, a.views) if a.views else [])
                return {"id": i, "raw": name_foods(fr, backend=a.backend, model=a.model, prompt=a.prompt, raw=True,
                                                    constrained=a.constrained, multiview=bool(a.views)), "n_images": len(fr)}
            except Exception as e:
                err = repr(e)[:300]
                time.sleep(2 ** (k + 1))
        return {"id": i, "raw": None, "error": err}  # request failure, recorded as a miss

    t0 = time.time()
    with ThreadPoolExecutor(a.workers) as ex:
        rows = list(ex.map(one, ids))
    dt = time.time() - t0
    d = outdir(a)
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "preds.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    json.dump({"n": len(rows), "seconds": dt, "images_per_s": len(rows) / dt, "backend": a.backend, "model": a.model,
               "prompt": a.prompt, "constrained": a.constrained, "views": a.views, "usage": dict(naming.USAGE), "temperature_accepted": naming._TEMP_OK[0]}, open(d / "gen.json", "w"), indent=1)
    print(f"{a.dataset} {a.prompt}: {len(rows)} images in {dt:.0f}s = {len(rows)/dt:.2f} img/s")


def outdir(a):
    return Path(a.out) / (a.model.split("/")[-1] + ("-constrained" if a.constrained else "")) / a.prompt / a.dataset


# ---------------------------------------------------------------- matching
def norm(s):
    """lowercase, strip punctuation, crude singularisation per word (floor for exact match)."""
    out = []
    for w in re.sub(r"[^a-z0-9 ]", " ", s.lower()).split():
        if w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"
        elif w.endswith(("ches", "shes", "xes", "sses", "oes")):
            w = w[:-2]
        elif w.endswith("s") and not w.endswith(("ss", "us")) and len(w) > 3:
            w = w[:-1]
        out.append(w)
    return " ".join(out)


def match(P, G, emb):
    """Hungarian on cosine. Returns sim matrix, matched (pred idx, gt idx) pairs."""
    S = emb(P) @ emb(G).T
    r, c = linear_sum_assignment(-S)
    return S, list(zip(r, c))


def prf(tp, np_, ng):
    p, r = (tp / np_ if np_ else 0.0), (tp / ng if ng else 0.0)
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def dedupe(xs):
    return list(dict.fromkeys(x for x in xs if x))


def eval_set(P, G, g, emb, pairs_out=None):
    """One image, one candidate set. G names, g grams or None. Returns per-tau stats + best-sim."""
    if not P:
        return {"tau": {t: (0.0, 0.0, 0.0, 0.0, 0.0) for t in TAUS}, "best": [0.0] * len(G), "exact": (0.0, 0.0, 0.0)}
    S, m = match(P, G, emb)
    if pairs_out is not None:
        pairs_out += [(P[i], G[j], float(S[i, j])) for i, j in m]
    tau = {}
    for t in TAUS:
        hit = [j for i, j in m if S[i, j] >= t]
        p, r, f = prf(len(hit), len(P), len(G))
        mr = r5 = float("nan")
        if g is not None:
            tot = sum(g)
            mr = sum(g[j] for j in hit) / tot
            big = [j for j in range(len(G)) if g[j] / tot >= 0.05]
            r5 = sum(j in hit for j in big) / len(big) if big else float("nan")
        tau[t] = (p, r, f, mr, r5)
    Pn, Gn = {norm(x) for x in P}, {norm(x) for x in G}
    return {"tau": tau, "best": S.max(0).tolist(), "exact": prf(len(Pn & Gn), len(Pn), len(Gn))}


def agg(rows):
    """Macro mean over images."""
    out = {"tau": {}, "mean_best_sim": float(np.mean([b for r in rows for b in r["best"]])),
           "exact": dict(zip("PRF1", np.mean([r["exact"] for r in rows], 0).round(4).tolist()))}
    for t in TAUS:
        v = np.array([r["tau"][t] for r in rows])
        out["tau"][str(t)] = dict(zip(["P", "R", "F1", "mass_R", "R_ge5pct"], np.nanmean(v, 0).round(4).tolist()))
    return out


GENERIC = {"food", "meal", "dish", "item", "plate", "bowl", "lunch", "dinner", "snack", "cuisine"}


def schema_valid(d, prompt):
    """Required fields present and typed; area_fraction in [0,1]; items non-empty."""
    isstr = lambda x: isinstance(x, str)
    try:
        items = d["items"]
        if not items or not all(isinstance(it, dict) and isstr(it["name"]) and it["name"].strip() for it in items):
            return False
        if prompt == "base":
            return all(isinstance(it["ingredients"], list) and all(map(isstr, it["ingredients"])) and isstr(it["container"]) for it in items)
        num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x <= 1
        return (all(isstr(d[k]) for k in ("dish", "cuisine", "container"))
                and all(isstr(it["prep"]) and num(it["area_fraction"]) for it in items)
                and isinstance(d["hidden"], list) and all(isinstance(h, dict) and isstr(h["name"]) and isstr(h["reason"]) for h in d["hidden"]))
    except (KeyError, TypeError):
        return False


def degenerate(d):
    """No items, or every item name generic ('food', 'meal', ...)."""
    names = [norm(str(it.get("name", ""))) for it in d.get("items", []) if isinstance(it, dict)]
    return not any(n and n not in GENERIC for n in names)


def candidate_sets(d, prompt):
    """name lists for each scored variant (+ per-name area weights for 'items')."""
    items = [it for it in d["items"] if isinstance(it, dict) and str(it.get("name", "")).strip()]
    names = [str(it["name"]).strip().lower() for it in items]
    if prompt == "base":
        ing = [str(x).strip().lower() for it in items for x in (it.get("ingredients") or [])]
        extra, key = ing, "items+ingredients"
    else:
        extra = [str(h.get("name", "")).strip().lower() for h in (d.get("hidden") or []) if isinstance(h, dict)]
        key = "items+hidden"
    area = []
    for it in items:
        try:
            area.append(float(it.get("area_fraction")))
        except (TypeError, ValueError):
            area.append(float("nan"))
    return {"items": dedupe(names), key: dedupe(names + extra), "_extra": dedupe(extra), "_ordered": names, "_area": area}


def kcal_pred(names, area, ing_names, ing_kcal, emb, mode, fallback):
    """Mean kcal/g of the nearest N5k ingredient to each name. mode: equal | order (1/rank) | area."""
    if not names:
        return fallback, True
    k = ing_kcal[(emb(names) @ emb(ing_names).T).argmax(1)]
    if mode == "equal":
        w = np.ones(len(k))
    elif mode == "order":
        w = 1.0 / np.arange(1, len(k) + 1)
    else:
        w = np.nan_to_num(np.array(area, float), nan=0.0)
        if w.sum() <= 0:
            return fallback, True
    return float((k * w).sum() / w.sum()), False


# ---------------------------------------------------------------- scoring
def make_embedder():
    from sentence_transformers import SentenceTransformer
    m, cache = SentenceTransformer(EMBEDDER, device="cuda" if _cuda() else "cpu"), {}

    def emb(xs):
        new = [x for x in dict.fromkeys(xs) if x not in cache]
        if new:
            for x, v in zip(new, m.encode(new, normalize_embeddings=True, batch_size=256)):
                cache[x] = v
        return np.stack([cache[x] for x in xs])
    return emb


def _cuda():
    import torch
    return torch.cuda.is_available()


def score(a, emb=None):
    emb = emb or make_embedder()
    d = outdir(a)
    preds = [json.loads(l) for l in open(d / "preds.jsonl")]
    if a.restrict:  # score this (single-view) run only on the dishes in another preds.jsonl, e.g. the multi-view one
        keep = {json.loads(l)["id"] for l in open(a.restrict)}
        preds = [r for r in preds if r["id"] in keep]
        d = d.parent / (d.name + "_sub")
        d.mkdir(exist_ok=True)
    tot = ing_names = ing_kcal = base_kcal = None  # only used on n5k paths (guarded by g is not None)
    if a.dataset == "n5k":
        _, gt, tot = n5k_gt()
        ing_names, ing_kcal = n5k_ingredients()
        _, _, trtot = n5k_gt("train")
        base_kcal = float(np.mean([k / m for k, m in trtot.values()]))
    else:
        _, gt = fseg_gt()
    parsed, fails, valid, degen = {}, [], 0, 0
    for r in preds:
        try:
            dd = parse(r["raw"])
            valid += schema_valid(dd, a.prompt)
            degen += degenerate(dd)
            parsed[r["id"]] = candidate_sets(dd, a.prompt)
        except Exception as e:
            degen += 1  # unparsable output counts as degenerate
            fails.append({"id": r["id"], "error": r.get("error") or repr(e)[:120], "raw": (r["raw"] or "")[:300]})
    rows, pairs, worst = {}, [], []
    kc = {}  # (variant, mode) -> [(pred, true)]
    hid = {t: [] for t in TAUS}
    for r in preds:
        i = r["id"]
        G = [n for n, _ in gt[i]]
        g = [x for _, x in gt[i]] if a.dataset == "n5k" else None
        if g is not None:
            tru = tot[i][0] / tot[i][1]
        c = parsed.get(i) or {"items": [], "_extra": [], "_ordered": [], "_area": []}
        for v in ("items", "items+ingredients" if a.prompt == "base" else "items+hidden"):
            res = eval_set(c.get(v, []), G, g, emb, pairs if v == "items" else None)
            rows.setdefault(v, []).append(res)
            if v == "items":
                worst.append((res["tau"][0.7][2], i, c["items"], G))
            if g is not None:
                for mode in ("equal", "order", "area"):
                    if mode == "area" and (a.prompt == "base" or v != "items"):
                        continue
                    nm = c["items"] if v == "items" else c["items"] + c["_extra"]
                    # order/area weights follow the raw (undeduped) item order; deduped list is close enough for equal
                    if mode != "equal":
                        nm = c["_ordered"] + ([] if v == "items" else c["_extra"])
                    ar = c["_area"] if v == "items" else []
                    kc.setdefault((v, mode), []).append((*kcal_pred(nm, ar, ing_names, ing_kcal, emb, mode, base_kcal), tru))
        if a.prompt == "atomic" and parsed.get(i) and c["_extra"]:
            S, m = match(c["_extra"], G, emb)
            for t in TAUS:
                hid[t].append(sum(S[p, q] >= t for p, q in m) / len(c["_extra"]))
    out = {"model": a.model, "prompt": a.prompt, "dataset": a.dataset, "embedder": EMBEDDER, "n": len(preds),
           "parse_fail": len(fails), "parse_fail_rate": len(fails) / len(preds),
           "format": {"parse_rate": 1 - len(fails) / len(preds), "schema_valid_rate": valid / len(preds), "degenerate_rate": degen / len(preds)},
           "mean_n_items": float(np.mean([len(v["items"]) for v in parsed.values()])) if parsed else 0.0,
           "mean_n_gt": float(np.mean([len(gt[r["id"]]) for r in preds])),
           "variants": {v: agg(rs) for v, rs in rows.items()}}
    if a.prompt == "atomic":
        out["hidden_only_precision"] = {str(t): float(np.mean(v)) if v else None for t, v in hid.items()}
        out["mean_n_hidden"] = float(np.mean([len(v["_extra"]) for v in parsed.values()])) if parsed else 0.0
    if a.dataset == "n5k":
        tr = np.array([tot[r["id"]][0] / tot[r["id"]][1] for r in preds])
        out["kcal_per_g"] = {"true_mean": float(tr.mean()), "global_mean_baseline": {
            "value": base_kcal, "MAE": float(np.abs(tr - base_kcal).mean()), "pct_err": float((np.abs(tr - base_kcal) / tr).mean() * 100)}}
        for (v, mode), xs in kc.items():
            p, fb, t = (np.array(x) for x in zip(*xs))
            out["kcal_per_g"][f"{v}/{mode}"] = {"MAE": float(np.abs(p - t).mean()), "pct_err": float((np.abs(p - t) / t).mean() * 100),
                                                 "n_fallback_to_global_mean": int(fb.sum())}
    # calibration: ~30 random Hungarian-matched pairs (items variant) within +-0.03 of each tau
    rng, cal, lines = np.random.RandomState(0), {}, []
    for t in TAUS:
        near = [p for p in pairs if abs(p[2] - t) <= 0.03]
        pick = [near[k] for k in rng.permutation(len(near))[:30]]
        cal[str(t)] = sorted(pick, key=lambda p: p[2])
        lines += [f"== tau {t}: {len(near)} pairs within +-0.03 ==", *[f"{s:.3f}  pred={p!r}  gt={q!r}" for p, q, s in cal[str(t)]]]
    (d / "calibration.txt").write_text("\n".join(lines))
    out["calibration_pairs"] = cal
    out["parse_failures"] = fails[:10]
    out["worst_items_f1_at_0.7"] = [{"id": i, "f1": f, "pred": p, "gt": G} for f, i, p, G in sorted(worst, key=lambda x: x[0])[:10]]
    json.dump(out, open(d / "summary.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("calibration_pairs", "worst_items_f1_at_0.7", "parse_failures")}, indent=1))


# ---------------------------------------------------------------- self-check
def selfcheck():
    vocab = {}

    def emb(xs):  # one-hot: identical strings cos 1, else 0
        e = np.zeros((len(xs), 64))
        for k, x in enumerate(xs):
            e[k, vocab.setdefault(x, len(vocab))] = 1
        return e
    r = eval_set(["rice", "egg", "kale"], ["rice", "egg", "oil", "salt"], [70, 25, 3, 2], emb)
    assert np.allclose(r["tau"][0.9], (2 / 3, 0.5, 4 / 7, 0.95, 1.0)), r  # mass recall 95 %, both >=5% items found
    assert norm("Tomatoes") == norm("tomato") == "tomato" and norm("fries") == "fry" and norm("peaches") == "peach"
    assert parse('```json\n{"items": [{"name": "x"}]}\n```')["items"][0]["name"] == "x"
    cs = candidate_sets({"items": [{"name": "Rice", "area_fraction": 0.5}], "hidden": [{"name": "Oil"}]}, "atomic")
    assert not schema_valid({"items": [{"name": "x", "ingredients": [], "container": "plate"}], "dish": "", "cuisine": "", "container": "", "hidden": []}, "atomic")
    assert schema_valid({"items": [{"name": "x", "ingredients": ["y"], "container": "plate"}]}, "base") and degenerate({"items": [{"name": "Food"}]})
    assert cs["items+hidden"] == ["rice", "oil"] and cs["_area"] == [0.5]
    print("selfcheck ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["gen", "score", "selfcheck"])
    ap.add_argument("--dataset", choices=["n5k", "foodseg"])
    ap.add_argument("--model", default="Qwen/Qwen3-VL-8B-Instruct")
    ap.add_argument("--backend", default="openai", choices=["openai", "gemini", "responses"])
    ap.add_argument("--prompt", default="base", choices=["base", "atomic"])
    ap.add_argument("--out", default="../results/naming")
    ap.add_argument("--constrained", action="store_true", help="vLLM JSON-schema constrained decoding (openai backend)")
    ap.add_argument("--n", type=int, default=0, help="first N images only (smoke test)")
    ap.add_argument("--views", type=int, default=0, help="gen: add K side frames to the overhead image (multi-view, n5k only)")
    ap.add_argument("--restrict", help="score: preds.jsonl whose dish ids to restrict to (writes <dataset>_sub/)")
    ap.add_argument("--workers", type=int, default=32)
    a = ap.parse_args()
    {"gen": gen, "score": score, "selfcheck": lambda a: selfcheck()}[a.stage](a)
