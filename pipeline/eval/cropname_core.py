"""Scoring core of the crop-naming study (docs/CROP_NAMING.md): name normalisation, name equivalence, item <-> GT mapping, re-pricing, aggregate metrics.

NAME NORMALISATION (exact match): lower case, '_' and '-' to space, punctuation dropped, whitespace collapsed, each word singularised by
naming._norm (a trailing 's' dropped unless 'ss'): 'Cookies' == 'cookie', 'chicken_nugget' == 'chicken nuggets'.  Nothing else (no synonyms).
LENIENT MATCH (what matters downstream; both compared to the TRUE name, through the same L1b lookups the pipeline uses):
    row    the two names resolve to the same FNDDS / nutrition-table row (nutrition_source string equal; two names that both have no row never match unless exact)
    price  kcal per gram within 15 % AND density within 15 % of the true name's (the quantity that sets the item's kcal, volume held fixed)
    A name is also "lenient" when it is exact.  Reported: exact, row, price (price includes exact and row).

INSTANCES: an instance is an item of the stored `vlm` end-to-end run.  A GT item is represented by one instance (kcal_e2e_plated.assign: the
largest-overlap item); accuracy is over those 223 GT rows (one prediction per GT item, missed = wrong).  Items that represent no GT row
(extras, absorbed fragments) are priced with their new name but not scored for accuracy.

RE-PRICING: the stored run is copied and every item gets the arm's name; mass and nutrition are recomputed from the stored volumes with
foodscan.main._price (the same call main.recompute uses; L1b, kcal fallback from the cache).  The result is scored with kcal_e2e_plated.load_arm / arm_values
(strict matching, scene-clustered bootstrap), so the numbers are comparable with docs/KCAL_E2E_BASELINE.md.
"""
from __future__ import annotations

import copy
import json
import os
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from eval import kcal_e2e_plated as KP


def is_dev(scene: str) -> bool:
    """DEV = the pilot (s9010xx) and scene number N % 4 in (0, 1); TEST = N % 4 in (2, 3), crowded only."""
    n = int(scene[1:])
    return scene.startswith("s9010") or n % 4 in (0, 1)


def norm_name(name: str) -> str:
    s = re.sub(r"[^a-z0-9 ]+", " ", str(name).lower().replace("_", " ").replace("-", " "))
    return " ".join(w[:-1] if w.endswith("s") and not w.endswith("ss") else w for w in s.split())


@lru_cache(maxsize=None)
def price_key(name: str, fallback: bool = False) -> dict:
    """Lookups of a name: FNDDS/table row (source string or None), kcal per gram, density (g/mL) as the pipeline would use them (L1b)."""
    from foodscan import matching
    from foodscan.density_table import estimate_mass
    from foodscan.nutrition import local_per100g
    matching.set_level("L1b")
    p = local_per100g(name)
    m = estimate_mass(name, None, 100.0, 30.0, 20.0)
    return {"row": p["source"] if p else None, "kcal_g": p["kcal"] / 100.0 if p else None, "rho": float(m["density_used_g_ml"])}


def rel_close(a, b, tol=0.15) -> bool:
    return a is not None and b is not None and abs(a - b) <= tol * max(abs(b), 1e-9)


def match_level(pred: str | None, true: str) -> dict:
    """{'exact','row','price'} booleans (nested: exact implies row implies price is NOT assumed; row/price include exact)."""
    if not pred:
        return {"exact": False, "row": False, "price": False}
    ex = norm_name(pred) == norm_name(true)
    pk, tk = price_key(pred), price_key(true)
    row = ex or (pk["row"] is not None and pk["row"] == tk["row"])
    price = row or (rel_close(pk["kcal_g"], tk["kcal_g"]) and rel_close(pk["rho"], tk["rho"]))
    return {"exact": ex, "row": bool(row), "price": bool(price)}


# ----------------------------------------------------------------- scenes
def read_list(data: Path) -> dict[str, Path]:
    out = {}
    for ln in (data / "list.txt").read_text().splitlines():
        if ln.strip():
            p = ln.split("\t")[1]
            q = data / "scans_root" / p.split("scratch/cpsc4900/cpsc4900_njl36/")[-1]
            out[Path(p).name] = q if q.exists() else Path(p)
    return out


def load_run(data: Path, scene: str, arm: str = "vlm") -> dict:
    return json.loads((data / "runs" / arm / "kcalgoal" / f"{scene}.json").read_text())


def load_ov(data: Path, scene: str, arm: str = "vlm"):
    f = data / "ov" / arm / "kcalgoal" / f"{scene}.json"
    return {tuple(map(int, k.split(","))): n for k, n in json.loads(f.read_text())["cnt"].items()} if f.exists() else None


def scene_rows(data: Path, scene: str, sd: Path) -> dict:
    """{'rows': {gid: {'item': item id or None, 'name': true name}}, 'items': [item ids], 'run': run json}."""
    j = load_run(data, scene)
    gt = json.loads((sd / "gt.json").read_text())
    truth, _ = KP.gt_rows(gt)
    rows = {g: {"item": None, "name": t["name"]} for g, t in truth.items()}
    if j.get("gt_match") and j.get("items"):
        row, _ = KP.assign(j, truth, load_ov(data, scene))
        for g, i in row.items():
            rows[g]["item"] = i
    return {"rows": rows, "items": [int(i["id"]) for i in j["items"]], "run": j}


# ----------------------------------------------------------------- pricing
def setup_pricing(cache: Path | None = None, endpoint: bool = False) -> None:
    """Fix the pipeline settings of the e2e run (L1b, kcal fallback auto) and point the fallback cache at `cache`."""
    from foodscan import main as M
    M.SETTINGS["matching"] = "L1b"
    M.SETTINGS["kcal_fallback"] = "auto"
    os.environ["NAMING_MODEL"] = "Qwen/Qwen3-VL-8B-Instruct"        # cache key model (the fallback LLM of the adopted pipeline)
    if cache:
        os.environ["KCAL_FALLBACK_CACHE"] = str(cache)
    if not endpoint:
        os.environ.pop("OPENAI_BASE_URL", None)


def reprice_run(run: dict, names: dict[int, str]) -> dict:
    """Copy of `run` with item names replaced (names: item id -> name; missing id keeps the stored name) and mass / nutrition recomputed from the stored volumes.
    The stored mass is mass(envelope rule at the pipeline volume) x r, r = learned volume / pipeline volume (run_meal.apply_learned scales mass and nutrients by r);
    r is recovered per item as stored mass / (mass re-priced under the STORED name), then applied to the new name's pricing.
    Names with no table row are priced by the kcal fallback (LLM cache / endpoint), not by the online FDC lookup the first-pass run_meal can make."""
    from foodscan import main as M
    out = copy.deepcopy(run)
    for it in out["items"]:
        nm = names.get(int(it["id"]))
        if nm is None or not str(nm).strip():
            continue
        if norm_name(nm) == norm_name(it["name"]):
            continue                          # unchanged name: the stored pricing stays (it may come from an FDC cache hit the offline path cannot redo)
        old = copy.deepcopy(it)
        old.pop("lookup_name", None)
        M._price(old)
        r = 1.0
        if it.get("mass_g") and old.get("mass_g"):
            r = float(it["mass_g"]) / float(old["mass_g"])
        it["name"] = str(nm).strip().lower()
        it.pop("lookup_name", None)
        it["name_source"] = "cropname"
        M._price(it)
        for k in ("mass_g", "kcal", "protein_g", "carb_g", "fat_g"):
            if it.get(k) is not None:
                it[k] = it[k] * r
    out["totals"], _ = M._totals(out["items"])
    return out


def write_arm(data: Path, root: Path, arm: str, names: dict[str, dict[int, str]], scenes: list[str]) -> None:
    """root/runs/<arm>/kcalgoal/<scene>.json = re-priced runs; root/ov/<arm> = the vlm overlaps (same masks)."""
    (root / "runs" / arm / "kcalgoal").mkdir(parents=True, exist_ok=True)
    (root / "ov" / arm / "kcalgoal").mkdir(parents=True, exist_ok=True)
    for s in scenes:
        run = load_run(data, s)
        new = reprice_run(run, names.get(s, {})) if names is not None else run
        (root / "runs" / arm / "kcalgoal" / f"{s}.json").write_text(json.dumps(new, default=float))
        ovf = data / "ov" / "vlm" / "kcalgoal" / f"{s}.json"
        if ovf.exists():
            (root / "ov" / arm / "kcalgoal" / f"{s}.json").write_text(ovf.read_text())


# ----------------------------------------------------------------- metrics
def name_records(arm_names: dict[str, dict[int, str]], rows_by_scene: dict[str, dict], scenes: list[str]) -> list[dict]:
    """One record per scored GT item: scene, gid, true name, predicted name (name of its representing instance; None = missed), match levels, scene-set recall."""
    recs = []
    for s in scenes:
        R = rows_by_scene[s]
        nm = arm_names.get(s, {})
        pred_set = {norm_name(v) for v in nm.values() if v}
        for g, r in R["rows"].items():
            p = nm.get(r["item"]) if r["item"] is not None else None
            lv = match_level(p, r["name"])
            recs.append({"scene": s, "gid": g, "true": r["name"], "pred": p, "item": r["item"], **lv, "in_set": norm_name(r["name"]) in pred_set})
    return recs


def acc_ci(recs: list[dict], field: str, B: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    v = np.array([float(r[field]) for r in recs])
    return KP.boot_stat(v, [r["scene"] for r in recs], B, seed, stat=np.mean)


def paired_acc_delta(a: list[dict], b: list[dict], field: str, B: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """Scene-clustered paired bootstrap of mean(a) - mean(b) over the same GT items (records aligned by (scene, gid))."""
    ka = {(r["scene"], r["gid"]): float(r[field]) for r in a}
    kb = {(r["scene"], r["gid"]): float(r[field]) for r in b}
    keys = sorted(set(ka) & set(kb))
    sc = np.array([k[0] for k in keys], object)
    x = np.array([ka[k] - kb[k] for k in keys])
    u = np.unique(sc)
    idx = [np.flatnonzero(sc == s) for s in u]
    rng = np.random.default_rng(seed)
    d = [x[np.concatenate([idx[i] for i in rng.integers(0, len(u), len(u))])].mean() for _ in range(B)]
    return float(x.mean()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def kcal_arm(root: Path, arm: str, data: Path, scenes: list[str], sd_of: dict[str, Path]) -> dict:
    """Per-scene total kcal APE, per-item kcal APE (strict matching of the e2e scorer) of an arm written by write_arm, over `scenes`."""
    recs = KP.load_arm(root, arm, "kcalgoal", {s: sd_of[s] for s in scenes})
    keep = {s: r for s, r in recs.items() if r["kcal_ok"]}
    v = KP.arm_values(keep, "")
    return {"scenes": v["scenes_k"], "tot_ape": v["tot_ape"], "tot_sgn": v["tot_sgn"], "items": v["items"]}


def fmt(t, nd=1, pct=False) -> str:
    k = 100 if pct else 1
    return f"{t[0] * k:.{nd}f} [{t[1] * k:.{nd}f}, {t[2] * k:.{nd}f}]"
