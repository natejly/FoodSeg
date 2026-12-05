"""PAR/kcal stage K0a: where the shipped (frozen) mass and kcal rule stands at the TRUE volume and the TRUE name (docs/KCAL_STAGE.md, sections 0 and 1).

Measurement only, nothing is chosen or tuned. Truth: the sheet weight, the closed-mesh volume and the sheet kcal of the pool objects
(results/poolwide/v2/pool_v2_index.jsonl). Mass and kcal come from the frozen functions themselves (foodscan.main._price, with the settings that
frozen_run._reprice uses); nothing of the rule is re-implemented here.

TEST DISCIPLINE (declaration 0.3, amendment A1). The loader `load_universe` removes, before anything is computed, written or printed,
  (1) every pool object whose raw category is one of the 11 TEST categories (exact match; names in results/par_kcal/inputs/test_raw_categories.json),
  (2) every pool mesh whose split in results/poolwide/v2/SPLIT_v2.json (key meshes, NOT the split field of the index file) is not train or val
      (the 135 held-out meshes), and every object without a mesh entry.
It prints how many objects it removed and nothing else about them. A leak check raises if a remaining category is a spelling variant of a TEST name.

Importable for stage K1 (leave-one-family-out scoring): load_universe, make_objects, price_true_volume, price_object, apply_lines, line_F, line_K,
point_stats, boot_cell, anova_split, family_map, MEASURES.

Run (from the worktree): run_py.sh mod par_kcal_truth run  [--out DIR] [--boot B]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results" / "par_kcal"
INPUTS = RES / "inputs"
OUT_DIR = RES / "k0a"
POOL_INDEX = ROOT / "results" / "poolwide" / "v2" / "pool_v2_index.jsonl"
SPLIT_V2 = ROOT / "results" / "poolwide" / "v2" / "SPLIT_v2.json"
GUARD_JSON = INPUTS / "test_raw_categories.json"
EASY_DEV_TSV = INPUTS / "easy_objects_dev.tsv"
KCAL_CACHE_UNUSED = Path("/home/nate/data/foodseg_par/kcal/k0a/kcal_fallback_cache_unused.json")   # never created: no cached LLM answer can enter
SEED = 20261205
B_BOOT = 10000
KEEP_SPLITS = ("train", "val")

FROZEN_HASHES = {   # docs/FROZEN_CONFIG.md (MAIN's branch), the frozen configuration's data files
    "data/density/bulk_density.csv": "908c013285e04829cafcba65acdcf4d8b17474514a0031260a6d871713dc0a37",
    "data/density/bulk_density_fao.csv": "cf37bafc65b24723fe27770b6d0dad9fd5c7e91ab43a50c28fc27b3ff272eadf",
    "data/nutrition_local.csv": "5172b615f8b43eceffa94abd96c684d5d9ee84348ce2f8710d847ac43d0fe1d0",
    "data/fndds/fndds_2019_2020_per100g.csv": "e3678051abcf02ae856ef2dd17b5581dc0ecf3b51e2ded6a97a719ad08c1fe93",
}
FROZEN_FINGERPRINT = "ff8cacd5195d8d8f68f8b6895e1df376b73291b1c6601a23a4d19969acb3dbdb"
FOOD_GROUPS = {"1": "milk and milk products", "2": "meat, poultry, fish", "3": "eggs", "4": "legumes, nuts, seeds", "5": "grain products",
               "6": "fruits", "7": "vegetables", "8": "fats, oils, dressings", "9": "sugars, sweets, beverages", "NA": "no food code"}


# =========================================================== TEST guard and loader ==========================================================
def _sing_word(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith(("oes", "ches", "shes", "sses")):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us")):
        return w[:-1]
    return w


def norm_cat(s: str) -> str:
    """Spelling-insensitive form of a category name, used only by the leak check."""
    s = str(s).lower().replace("_", " ").replace("-", " ")
    return " ".join(_sing_word(w) for w in s.split())


class Guard:
    def __init__(self, raw, friendly):
        self.raw = frozenset(raw)
        self.friendly = tuple(friendly)
        self.norms = frozenset(norm_cat(x) for x in list(raw) + list(friendly))

    def leaks(self, categories):
        """Categories that are not TEST by exact name but read like a TEST name (a spelling variant): the loader refuses them."""
        return sorted(c for c in set(categories) if c not in self.raw and norm_cat(c) in self.norms)


def load_guard(path: Path = GUARD_JSON) -> Guard:
    g = json.loads(Path(path).read_text())
    return Guard(g["test_raw"], g["test_friendly"])


def _read_easy(path):
    """Raw categories of the EASY-DEV categories and ids of MAIN's EASY-DEV objects that are train or val pool meshes (columns raw_category, object, pool_split only)."""
    cats, ids = set(), set()
    if path and Path(path).exists():
        with open(path, newline="") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                cats.add(r["raw_category"])
                if r.get("pool_split") in KEEP_SPLITS:
                    ids.add(r["object"])
    return cats, ids


_KEEP = ("id", "category", "name", "mass_g", "volume_ml", "kcal", "protein_g", "fat_g", "carb_g", "fndds_code", "density_g_ml", "mass_suspect", "status", "source")


def family_map(categories, groups) -> dict:
    """category -> unit label. A merge group of declared families gets the label of its categories that are present in the universe, joined with '+'
    (sorted); a category outside every group is its own family. TEST categories are never present, so they never appear in a label."""
    present = set(categories)
    lab = {}
    for g in groups:
        rem = sorted(c for c in g if c in present)
        for c in rem:
            lab[c] = "+".join(rem)
    for c in present:
        lab.setdefault(c, c)
    return lab


def load_universe(pool_path=POOL_INDEX, split_path=SPLIT_V2, guard_path=GUARD_JSON, easy_path=EASY_DEV_TSV, verbose: bool = True) -> dict:
    """The development universe: pool objects of mesh split train or val (by SPLIT_v2.json meshes) whose raw category is not a TEST category.
    Removal happens while reading, record by record; only `_KEEP` fields of kept records are returned. Prints the number removed, nothing else."""
    guard = load_guard(guard_path)
    sp = json.loads(Path(split_path).read_text())
    mesh = {m["id"]: m for m in sp["meshes"]}
    kept, removed, n_read = [], Counter(), 0
    with open(pool_path) as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            n_read += 1
            m = mesh.get(r.get("id"))
            if m is None:
                removed["no_mesh_entry"] += 1
                continue
            if m.get("split") not in KEEP_SPLITS:
                removed["heldout_mesh" if m.get("split") == "test" else "unknown_split"] += 1
                continue
            if any(c in guard.raw for c in (r.get("category"), m.get("category"), m.get("new_category"))):
                removed["test_category"] += 1
                continue
            d = {k: r.get(k) for k in _KEEP}
            d["mesh_split"] = m["split"]
            kept.append(d)
    leaks = guard.leaks(o["category"] for o in kept)
    if leaks:
        raise RuntimeError(f"TEST guard: {len(leaks)} remaining categories read like TEST names (spelling variants): {leaks}")
    n_removed = sum(removed.values())
    if verbose:
        print(f"loader: removed {n_removed} of {n_read} pool objects before any computation; {len(kept)} kept")
    cats = {o["category"] for o in kept}
    easy_cats, easy_ids = _read_easy(easy_path)
    return {"objects": kept, "family_of": family_map(cats, sp["families"]), "easy_cat_raw": easy_cats, "easy_obj_ids": easy_ids,
            "counts": {"pool_records": n_read, "removed_total": n_removed, "removed_heldout_mesh": removed["heldout_mesh"],
                       "removed_test_category": removed["test_category"], "removed_no_mesh_entry": removed["no_mesh_entry"],
                       "removed_unknown_split": removed["unknown_split"], "kept": len(kept)}}


# ============================================================== objects and the frozen pricing ==========================================
def _fnum(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


def _truthy(v) -> bool:
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "yes", "y")
    return bool(v)


def _group_digit(code) -> str:
    try:
        return str(int(float(code)))[:1] if code not in (None, "") else "NA"
    except (TypeError, ValueError):
        return "NA"


def make_objects(u: dict) -> list[dict]:
    """Normalised object dicts (truth side) of the universe, sorted by id."""
    objs = []
    for r in sorted(u["objects"], key=lambda r: str(r["id"])):
        mass, vol = _fnum(r.get("mass_g")), _fnum(r.get("volume_ml"))
        name = (r.get("name") or str(r["category"]).replace("_", " ")).strip()
        code = r.get("fndds_code")
        o = dict(id=r["id"], category=r["category"], name=name, family=u["family_of"][r["category"]], mesh_split=r["mesh_split"], source=r.get("source"),
                 status=r.get("status"), mass_suspect=int(_truthy(r.get("mass_suspect"))), fndds_code=(str(int(float(code))) if code not in (None, "") else None),
                 food_group=_group_digit(code), mass_g=mass, volume_ml=vol, kcal=_fnum(r.get("kcal")), protein_g=_fnum(r.get("protein_g")),
                 fat_g=_fnum(r.get("fat_g")), carb_g=_fnum(r.get("carb_g")), d_pool=_fnum(r.get("density_g_ml")))
        o["has_truth"] = bool(math.isfinite(mass) and math.isfinite(vol) and mass > 0 and vol > 0)
        o["easy_dev_cat"] = int(r["category"] in u["easy_cat_raw"])
        o["easy_dev_obj"] = int(r["id"] in u["easy_obj_ids"])
        o["g_easy"] = "easy_obj" if o["easy_dev_obj"] else ("easy_cat_other" if o["easy_dev_cat"] else "rest")
        objs.append(o)
    return objs


_FROZEN: dict = {}


def _frozen() -> dict:
    """Import the frozen modules once, with the LLM endpoint switched off (no OPENAI_BASE_URL, no cache that could hold an LLM answer)."""
    if not _FROZEN:
        os.environ.pop("OPENAI_BASE_URL", None)
        os.environ.pop("OPENAI_API_KEY", None)
        os.environ["KCAL_FALLBACK_CACHE"] = str(KCAL_CACHE_UNUSED)
        assert not KCAL_CACHE_UNUSED.exists()
        from foodscan import density_table as DT, main as M, matching, nutrition as N
        from foodscan.volume import carved_mass_volume
        _FROZEN.update(M=M, matching=matching, DT=DT, N=N, carved=carved_mass_volume)
    return _FROZEN


def _nutr_table(src: str | None) -> str:
    src = src or ""
    if src.startswith("local:"):
        return "local"
    if src.startswith("offline FNDDS"):
        return "fndds"
    if src.startswith("composite of"):
        return "composite"
    if src == "generic_fallback":
        return "generic"
    return "other" if src else "none"


def price_true_volume(name: str, volume_ml: float) -> dict:
    """The shipped mass and kcal rule at a given (true) volume and name, by the frozen call. Mirrors frozen_run._reprice: kind = infer_kind(name),
    mass_volume_ml = carved_mass_volume(volume, kind), then foodscan.main._price(item) (matching level = main.SETTINGS['matching'], no GPT, no crops,
    kcal fallback on with no endpoint: an unpriced name gets the flagged generic median). The direct calls that _price makes are repeated beside it for
    gate GK1 (identity) and for the provenance fields (match method of the density row, nutrition row)."""
    fz = _frozen()
    M, DT, N, matching = fz["M"], fz["DT"], fz["N"], fz["matching"]
    matching.set_level(M.SETTINGS["matching"])
    kind, kind_src = DT.infer_kind(name, None)
    mv = float(fz["carved"](float(volume_ml), kind))
    it = {"name": name, "volume_envelope_ml": float(volume_ml), "mass_volume_ml": mv, "footprint_cm2": None, "height_mm": None, "warnings": []}
    M._price(it)                                                                   # THE frozen call
    direct = DT.estimate_mass(name, None, mv, None, None)                          # the call _price makes
    table = DT.default_table()
    row, method, mconf = table.match(name, kind)
    rule = DT.RULE_BY_KIND[kind]
    if rule == "bulk":
        origin = "row" if row is not None else ("kind_median" if method == "kind" else "global_median")
    elif row is not None and row.material:
        origin = "row_material"
    elif str(direct["density_source"]).startswith("median material density"):
        origin = "kind_median_material"
    else:
        origin = "assumed_1.0"
    per100 = N.local_per100g(name) if name != "food" else N.generic_per100g()
    if per100 is None and it.get("nutrition_per_100g"):
        per100 = dict(it["nutrition_per_100g"], source=it.get("nutrition_source"), matched=None)
    prov = (it.get("nutrition_provenance") or {}).get("kind", "none")
    nf = N.fndds_per100g(name)
    code = (per100 or {}).get("food_code")
    out = dict(kind=kind, kind_source=kind_src, mass_volume_ml=mv, mass_rule=direct["mass_rule"], density_used=float(direct["density_used_g_ml"]),
               density_kind=direct["density_kind"], density_source=direct["density_source"], density_conf=float(direct["density_conf"]),
               match_method=method, match_conf=float(mconf), row_food=row.food if row is not None else "", row_kind=row.kind if row is not None else "",
               row_bulk=row.bulk if row is not None else None, row_material=row.material if row is not None else None, density_origin=origin,
               mass_ship=float(it["mass_g"]), nutr_prov=prov, nutr_table=_nutr_table(it.get("nutrition_source")), nutr_source=it.get("nutrition_source") or "",
               nutr_matched=(per100 or {}).get("matched") or "", nutr_food_code=str(code) if code else "", nutr_group=_group_digit(code) if code else "NA",
               fndds_name_code=str(nf["food_code"]) if nf and nf.get("food_code") else "",
               nutr_kcal100=_fnum((per100 or {}).get("kcal")) if per100 else None, nutr_protein100=_fnum((per100 or {}).get("protein_g")) if per100 else None,
               nutr_carb100=_fnum((per100 or {}).get("carb_g")) if per100 else None, nutr_fat100=_fnum((per100 or {}).get("fat_g")) if per100 else None,
               kcal_ship=_fnum(it["kcal"]) if it.get("kcal") is not None else None)
    out["gk1_dmass"] = abs(it["mass_g"] - direct["mass_g"])
    out["gk1_kind_equal"] = bool(it.get("kind") == kind)
    out["gk1_dkcal"] = (abs(it["kcal"] - per100["kcal"] * it["mass_g"] / 100.0) if (it.get("kcal") is not None and per100) else 0.0)
    return out


def own_fndds(code) -> dict:
    """The FNDDS row of the object's own food code (truth side, for K2): description and kcal per 100 g."""
    if not code:
        return {"own_fndds_desc": "", "own_fndds_kcal100": None}
    r = _frozen()["N"].fndds_by_code(code)
    return {"own_fndds_desc": (r or {}).get("matched", ""), "own_fndds_kcal100": _fnum(r["kcal"]) if r else None}


def price_object(o: dict) -> dict:
    p = price_true_volume(o["name"], o["volume_ml"])
    p.update(own_fndds(o["fndds_code"]))
    return p


# ===================================================================== reference lines F and K ==========================================
def line_F(cats, d, susp):
    """F: mean true density of the OTHER non-suspect objects of the same (raw) category; None for a category with no other such object."""
    by: dict = {}
    for i, (c, dd, s) in enumerate(zip(cats, d, susp)):
        if not s:
            by.setdefault(c, []).append((i, dd))
    out = []
    for i, c in enumerate(cats):
        oth = [x for j, x in by.get(c, []) if j != i]
        out.append(sum(oth) / len(oth) if oth else None)
    return out


def line_K(fams, d, susp):
    """K: one constant per object = median over the OTHER families of the family geometric-mean true density (non-suspect objects only; leave-one-family-out)."""
    lnd: dict = {}
    for f, dd, s in zip(fams, d, susp):
        if not s:
            lnd.setdefault(f, []).append(math.log(dd))
    gm = {f: math.exp(sum(v) / len(v)) for f, v in lnd.items()}
    out = []
    for f in fams:
        oth = [g for k, g in gm.items() if k != f]
        out.append(float(np.median(oth)) if oth else None)
    return out


def apply_lines(objs: list[dict]) -> None:
    """Adds d_true, F_density, K_density (in place) to objects that have truth."""
    for o in objs:
        o["d_true"] = o["mass_g"] / o["volume_ml"]
    F = line_F([o["category"] for o in objs], [o["d_true"] for o in objs], [o["mass_suspect"] for o in objs])
    K = line_K([o["family"] for o in objs], [o["d_true"] for o in objs], [o["mass_suspect"] for o in objs])
    for o, f, k in zip(objs, F, K):
        o["F_density"], o["K_density"] = f, k


# ========================================================================= statistics ===================================================
def point_stats(ape, signed) -> dict:
    ape, signed = np.asarray(ape, float), np.asarray(signed, float)
    return {"median_ape": float(np.median(ape)), "mean_ape": float(np.mean(ape)), "p90_ape": float(np.percentile(ape, 90)),
            "median_signed": float(np.median(signed))}


def _factorize(labels):
    u, inv = np.unique(np.asarray([str(x) for x in labels], dtype=object), return_inverse=True)
    return inv, len(u)


def _wquantile(xs, cum, q):
    """q-quantile (numpy 'linear' rule) of the expanded sample whose multiplicities are given by the cumulative counts `cum` (B, n) over the sorted values `xs`."""
    N = cum[:, -1]
    pos = q * (N - 1)
    lo = np.floor(pos).astype(np.int64)
    hi = np.minimum(lo + 1, N - 1)
    frac = pos - lo

    def at(r):
        return xs[(cum >= (r + 1)[:, None]).argmax(axis=1)]

    return at(lo) + frac * (at(hi) - at(lo))


def stats_from_counts(ape, signed, inv, counts) -> dict:
    """The four statistics for every row of `counts` (B, F) = how often each family is drawn; `inv` maps objects to families."""
    W = counts[:, inv]
    N = W.sum(axis=1)
    out = {"mean_ape": (W @ ape) / N}
    for x, items in ((ape, (("median_ape", 0.5), ("p90_ape", 0.9))), (signed, (("median_signed", 0.5),))):
        order = np.argsort(x, kind="stable")
        xs, cum = x[order], np.cumsum(W[:, order], axis=1)
        for name, q in items:
            out[name] = _wquantile(xs, cum, q)
    return out


def _draw_counts(F: int, B: int, seed: int):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, F, size=(B, F))
    counts = np.zeros((B, F), dtype=np.int32)
    np.add.at(counts, (np.arange(B)[:, None], idx), 1)
    return counts


def boot_cell(ape, signed, fam, B: int = B_BOOT, seed: int = SEED) -> dict:
    """95 % percentile intervals of the four statistics, resampling whole families (B resamples, numpy.random.default_rng(seed), fresh per cell)."""
    ape, signed = np.asarray(ape, float), np.asarray(signed, float)
    inv, F = _factorize(fam)
    st = stats_from_counts(ape, signed, inv, _draw_counts(F, B, seed))
    return {k: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) for k, v in st.items()}


def _anova(n, S, Q, C):
    """One-way random-effects (method of moments) from per-group sufficient statistics (n, sum, sum of squares); C (B, G) = multiplicity of each group."""
    with np.errstate(divide="ignore", invalid="ignore"):
        N, k, T = C @ n, C.sum(axis=1), C @ S
        ssw = C @ (Q - S * S / n)
        ssb = C @ (S * S / n) - T * T / N
        n0 = (N - (C @ (n * n)) / N) / (k - 1)
        msb, msw = ssb / (k - 1), ssw / (N - k)
        s2b = np.maximum(0.0, (msb - msw) / n0)
        return {"mean": T / N, "s2_between": s2b, "s2_within": msw, "icc": s2b / (s2b + msw), "naive_between_share": ssb / (ssb + ssw)}


def anova_split(y, group, fam, B: int = B_BOOT, seed: int = SEED) -> dict:
    """Between / within split of y (e.g. the log mass error) by the one-way random-effects estimate; `group` = the ANOVA unit of each observation (family or
    category), `fam` = its bootstrap cluster (family; a group must lie inside one family). Intervals: percentile bootstrap over whole families."""
    y = np.asarray(y, float)
    ginv = _factorize(group)[0]
    G = int(ginv.max()) + 1
    n = np.bincount(ginv, minlength=G).astype(float)
    S = np.bincount(ginv, weights=y, minlength=G)
    Q = np.bincount(ginv, weights=y * y, minlength=G)
    finv, F = _factorize(fam)
    gfam = np.zeros(G, dtype=int)
    for gi, fi in zip(ginv, finv):
        gfam[gi] = fi
    point = {k: float(v[0]) for k, v in _anova(n, S, Q, np.ones((1, G))).items()}
    boot = _anova(n, S, Q, _draw_counts(F, B, seed)[:, gfam].astype(float))
    def _pct(v, q):
        v = v[np.isfinite(v)]
        return float(np.percentile(v, q)) if len(v) else float("nan")

    ci = {k: (_pct(v, 2.5), _pct(v, 97.5)) for k, v in boot.items()}
    point.update(n=int(len(y)), groups=int(G), families=int(F))
    return {"point": point, "ci": ci}


# ============================================================================== cells ====================================================
MEASURES = {   # name: (prediction column, truth column, extra non-empty columns required, description)
    "mass_S": ("mass_ship", "mass_g", [], "shipped rule: mass at true volume and true name"),
    "mass_S_onF": ("mass_ship", "mass_g", ["F_mass"], "shipped rule on the objects where line F is defined"),
    "mass_F": ("F_mass", "mass_g", [], "line F: mean density of the other objects of the category"),
    "mass_K": ("K_mass", "mass_g", [], "line K: one constant density (median of the other families)"),
    "kcal100_S": ("nutr_kcal100", "kcal100_own", [], "shipped kcal per 100 g for the true name"),
    "kcal_S": ("kcal_ship", "kcal", [], "kcal at true volume (shipped mass x shipped kcal per 100 g)"),
    "kcal_truemass": ("kcal_truemass", "kcal", [], "kcal at the true mass with the shipped kcal per 100 g (the lookup alone)"),
}
ALL_MEASURES = ["mass_S", "mass_S_onF", "mass_F", "mass_K", "kcal100_S", "kcal_S", "kcal_truemass"]
GROUP_MEASURES = ["mass_S", "kcal100_S", "kcal_S"]


def _select(rows, flt, line):
    sel = []
    for r in rows:
        if line == "primary" and r["mass_suspect"]:
            continue
        if flt.get("col") is not None and str(r[flt["col"]]) not in flt["vals"]:
            continue
        if any(r[c] is None for c in flt.get("require", [])):
            continue
        sel.append(r)
    return sel


def make_cell(rows, table, label, flt, line, mname, B):
    pc, tc, req, _ = MEASURES[mname]
    f2 = dict(flt)
    f2["require"] = list(flt.get("require", [])) + list(req)
    pr, tr, fam, ns = [], [], [], 0
    for r in _select(rows, f2, line):
        p, t = r[pc], r[tc]
        if p is None or t is None or not t > 0:
            continue
        pr.append(p)
        tr.append(t)
        fam.append(r["family"])
        ns += r["mass_suspect"]
    if not pr:
        return None
    pr, tr = np.array(pr, float), np.array(tr, float)
    ape, sg = 100 * np.abs(pr / tr - 1), 100 * (pr / tr - 1)
    ci = boot_cell(ape, sg, fam, B)
    return {"id": f"{table}|{label}|{line}|{mname}", "table": table, "label": label, "line": line, "measure": mname, "filter": f2,
            "n": len(pr), "n_fam": len(set(fam)), "n_suspect_in_cell": ns, "point": point_stats(ape, sg), "ci": {k: list(v) for k, v in ci.items()}}


def table_specs(rows):
    specs = [("all", "all objects", {"col": None})]
    for k in sorted({r["kind"] for r in rows}):
        specs.append(("kind", k, {"col": "kind", "vals": [k]}))
    for g in sorted({r["food_group"] for r in rows}):
        specs.append(("food_group", f"{g} {FOOD_GROUPS.get(g, '')}".strip(), {"col": "food_group", "vals": [g]}))
    names = {"exact": "exact", "synonym": "synonym", "contain": "contain", "fuzzy": "fuzzy", "kind": "kind median", "global": "global median"}
    for m in names:
        if any(r["match_method"] == m for r in rows):
            specs.append(("match_method", names[m], {"col": "match_method", "vals": [m]}))
    specs.append(("easy", "EASY-DEV categories (every pool object in them)", {"col": "g_easy", "vals": ["easy_obj", "easy_cat_other"]}))
    specs.append(("easy", "of these: MAIN's EASY-DEV objects (by id)", {"col": "g_easy", "vals": ["easy_obj"]}))
    specs.append(("easy", "all other categories", {"col": "g_easy", "vals": ["rest"]}))
    for t in ("local", "fndds", "composite", "generic", "other", "none"):
        if any(r["nutr_table"] == t for r in rows):
            specs.append(("nutr_table", t, {"col": "nutr_table", "vals": [t]}))
    return specs


def build_cells(rows, B):
    cells = []
    for table, label, flt in table_specs(rows):
        for mname in (ALL_MEASURES if table == "all" else GROUP_MEASURES):
            for line in ("primary", "with_suspect"):
                c = make_cell(rows, table, label, flt, line, mname, B)
                if c:
                    cells.append(c)
    return cells


def build_variance(rows, B):
    out = {}
    for line in ("primary", "with_suspect"):
        for var, col in (("mass_lnratio", "mass log error ln(shipped / true)"), ("ln_d_true", "ln true density")):
            sel = [r for r in rows if (line == "with_suspect" or not r["mass_suspect"]) and r[var] is not None]
            for level in ("family", "category"):
                res = anova_split([r[var] for r in sel], [r[level] for r in sel], [r["family"] for r in sel], B)
                res["variable"], res["line"], res["level"], res["description"] = var, line, level, col
                out[f"{line}|{var}|{level}"] = res
    return out


# ======================================================================== rows and per-family ============================================
def _ape(p, t):
    return None if (p is None or t is None or not t > 0) else 100.0 * abs(p / t - 1.0)


def _sg(p, t):
    return None if (p is None or t is None or not t > 0) else 100.0 * (p / t - 1.0)


def _ln(p, t):
    return math.log(p / t) if (p is not None and t is not None and p > 0 and t > 0) else None


def row_dict(o: dict) -> dict:
    m, V = o["mass_g"], o["volume_ml"]
    r = {k: o[k] for k in ("id", "category", "name", "family", "mesh_split", "easy_dev_cat", "easy_dev_obj", "g_easy", "source", "status", "mass_suspect",
                           "fndds_code", "food_group", "mass_g", "volume_ml", "d_true", "kcal", "protein_g", "fat_g", "carb_g")}
    r["d_pool"] = o["d_pool"]
    r["kcal100_own"] = 100.0 * o["kcal"] / m if math.isfinite(o["kcal"]) else None
    r["own_fndds_desc"], r["own_fndds_kcal100"] = o["own_fndds_desc"], o["own_fndds_kcal100"]
    for k in ("kind", "kind_source", "mass_volume_ml", "mass_rule", "density_used", "density_kind", "density_source", "density_conf", "match_method", "match_conf",
              "row_food", "row_kind", "row_bulk", "row_material", "density_origin", "mass_ship"):
        r[k] = o[k]
    r["d_eff"] = o["mass_ship"] / V
    r["mass_ape"], r["mass_signed"], r["mass_lnratio"] = _ape(o["mass_ship"], m), _sg(o["mass_ship"], m), _ln(o["mass_ship"], m)
    for k in ("nutr_prov", "nutr_table", "nutr_source", "nutr_matched", "nutr_food_code", "nutr_group", "fndds_name_code", "nutr_kcal100", "nutr_protein100",
              "nutr_carb100", "nutr_fat100"):
        r[k] = o[k]
    r["kcal100_ape"], r["kcal100_signed"], r["kcal100_lnratio"] = _ape(o["nutr_kcal100"], r["kcal100_own"]), _sg(o["nutr_kcal100"], r["kcal100_own"]), _ln(o["nutr_kcal100"], r["kcal100_own"])
    kc = o["kcal"] if math.isfinite(o["kcal"]) else None
    r["kcal_ship"] = o["kcal_ship"]
    r["kcal_ape"], r["kcal_signed"] = _ape(o["kcal_ship"], kc), _sg(o["kcal_ship"], kc)
    r["kcal_truemass"] = m * o["nutr_kcal100"] / 100.0 if o["nutr_kcal100"] is not None else None
    r["kcal_truemass_ape"] = _ape(r["kcal_truemass"], kc)
    for ln_, dk in (("F", o["F_density"]), ("K", o["K_density"])):
        r[f"{ln_}_density"] = dk
        r[f"{ln_}_mass"] = dk * V if dk is not None else None
        r[f"{ln_}_ape"], r[f"{ln_}_signed"] = _ape(r[f"{ln_}_mass"], m), _sg(r[f"{ln_}_mass"], m)
    r["ln_d_true"] = math.log(o["d_true"])
    return r


def per_family(rows) -> list[dict]:
    out = []
    for f in sorted({r["family"] for r in rows}):
        allr = [r for r in rows if r["family"] == f]
        rs = [r for r in allr if not r["mass_suspect"]]
        row = {"family": f, "n": len(rs), "n_suspect": len(allr) - len(rs), "categories": ";".join(sorted({r["category"] for r in allr})),
               "kinds": ";".join(sorted({r["kind"] for r in rs})), "density_rows_used": "", "d_true_gmean": "", "d_eff_gmean": "", "bias_pct": "",
               "within_sd_ln_d": "", "mass_median_ape": "", "kcal100_bias_pct": "", "nutr_tables": ";".join(sorted({r["nutr_table"] for r in rs}))}
        if rs:
            used = sorted({f"{r['row_food'] or r['density_origin']} ({r['density_used']:.3f})" for r in rs})
            lnd = [r["ln_d_true"] for r in rs]
            row["density_rows_used"] = "; ".join(used)
            row["d_true_gmean"] = f"{math.exp(sum(lnd) / len(lnd)):.3f}"
            row["d_eff_gmean"] = f"{math.exp(sum(math.log(r['d_eff']) for r in rs) / len(rs)):.3f}"
            row["bias_pct"] = f"{100 * (math.exp(sum(r['mass_lnratio'] for r in rs) / len(rs)) - 1):.1f}"
            row["within_sd_ln_d"] = f"{float(np.std(lnd, ddof=1)):.3f}" if len(rs) > 1 else ""
            row["mass_median_ape"] = f"{float(np.median([r['mass_ape'] for r in rs])):.1f}"
            kl = [r["kcal100_lnratio"] for r in rs if r["kcal100_lnratio"] is not None]
            row["kcal100_bias_pct"] = f"{100 * (math.exp(sum(kl) / len(kl)) - 1):.1f}" if kl else ""
        out.append(row)
    return out


# ===================================================================== rendering ========================================================
def _fmt(v, d=1):
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return ""
    s = f"{v:.{d}f}"
    return s[1:] if s.startswith("-") and float(s) == 0.0 else s          # never print "-0.0"


HDR = "| subset | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |\n|---|---|---|---|---|---|---|"


def _cell_line(label, c):
    p, ci = c["point"], c["ci"]

    def one(k):
        return f"{_fmt(p[k])} [{_fmt(ci[k][0])}, {_fmt(ci[k][1])}]"

    nf = f"{c['n_fam']}†" if c["n_fam"] < 5 else str(c["n_fam"])
    return f"| {label} | {c['n']} | {nf} | {one('median_ape')} | {one('mean_ape')} | {one('p90_ape')} | {one('median_signed')} |"


def render(cells, var, fam_rows, gates) -> str:
    cnt = gates["counts"]
    L = ["# Stage K0a tables: the shipped rule at the true volume and the true name", "",
         "Generated by `pipeline/eval/par_kcal_truth.py` (run `run_py.sh mod par_kcal_truth run`); every number below comes from `rows.csv` of this folder.",
         "APE = 100 |predicted / true - 1| (percent); signed = 100 (predicted / true - 1). Intervals: 95 % percentile bootstrap over whole families, "
         f"{gates['bootstrap']['B']} resamples, `numpy.random.default_rng({SEED})` (fresh generator per cell). † = fewer than 5 families in the cell (the interval is not meaningful).", "",
         f"Universe: pool meshes of split train or val outside the 11 TEST categories: {cnt['kept']} objects kept ({cnt['removed_total']} of {cnt['pool_records']} "
         f"pool objects removed by the loader); {cnt['with_truth']} have a weight and a volume; {cnt['mass_suspect_with_truth']} of them are `mass_suspect` and are "
         f"left out of the primary lines. Primary line: n = {cnt['primary']} objects in {cnt['families_primary']} families "
         f"({cnt['categories_primary']} categories). The pool keeps densities of 0.25 to 1.3 g/mL only (declaration 0.3). Single objects at true volume: no scene, "
         "plate or bowl is involved.", ""]
    by = {}
    for c in cells:
        by.setdefault((c["table"], c["measure"]), []).append(c)
    title = {"all": "T1 All objects", "kind": "T2 By shipped kind", "food_group": "T3 By FNDDS food group (first digit of the object's own food code)",
             "match_method": "T4 By the way the density row was matched", "easy": "T5 EASY-DEV categories against the rest",
             "nutr_table": "T6 By the source of the shipped kcal per 100 g"}
    for table in ("all", "kind", "food_group", "match_method", "easy", "nutr_table"):
        measures = [m for (t, m) in by if t == table]
        if not measures:
            continue
        if table == "all":
            L += [f"## {title[table]}", "", HDR]
            for line in ("primary", "with_suspect"):
                for mname in ALL_MEASURES:
                    for c in by.get(("all", mname), []):
                        if c["line"] == line:
                            L.append(_cell_line(f"{MEASURES[mname][3]} ({'primary' if line == 'primary' else 'with suspect'})", c))
            L.append("")
            continue
        for mname in GROUP_MEASURES:
            cs = by.get((table, mname), [])
            if not cs:
                continue
            L += [f"## {title[table]}: {MEASURES[mname][3]}", "", HDR]
            prim = {c["label"]: c for c in cs if c["line"] == "primary"}
            wsus = {c["label"]: c for c in cs if c["line"] == "with_suspect"}
            for lab in dict.fromkeys(c["label"] for c in cs):
                if lab in prim:
                    L.append(_cell_line(lab, prim[lab]))
                if lab in wsus and (lab not in prim or wsus[lab]["n"] != prim[lab]["n"]):
                    L.append(_cell_line(f"{lab} (with suspect)", wsus[lab]))
            L.append("")
    # variance split
    L += ["## T7 Between-family and within-family variance (one-way random-effects estimate, method of moments)", "",
          "Variables: the log mass error ln(shipped / true) at true volume (= ln(effective density / true density)) and ln(true density). Unit = family (the independence "
          "unit) and, as a second line, the raw category. `naive` = SS between / SS total, which two or three objects per group inflate.", "",
          "| line | variable | unit | n obj | groups | mean | var between | var within | between share (ICC) [95% CI] | naive between share | sd between | sd within |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for key, v in var.items():
        p, ci = v["point"], v["ci"]
        sdb, sdw = math.sqrt(p["s2_between"]), math.sqrt(p["s2_within"])
        L.append(f"| {v['line']} | {v['variable']} | {v['level']} | {p['n']} | {p['groups']} | {_fmt(p['mean'], 4)} | {_fmt(p['s2_between'], 4)} | {_fmt(p['s2_within'], 4)} | "
                 f"{_fmt(100 * p['icc'])} [{_fmt(100 * ci['icc'][0])}, {_fmt(100 * ci['icc'][1])}] | {_fmt(100 * p['naive_between_share'])} | {_fmt(sdb, 3)} | {_fmt(sdw, 3)} |")
    L += ["", "Shares are in percent. sd = square root of the variance, in log units (0.100 = about 10 %).", ""]
    # families
    ok = [r for r in fam_rows if r["bias_pct"] != ""]
    pos = sorted(ok, key=lambda r: -float(r["bias_pct"]))[:10]
    neg = sorted(ok, key=lambda r: float(r["bias_pct"]))[:10]
    for ttl, lst in (("T8a Ten families with the largest positive bias (shipped density too high)", pos), ("T8b Ten families with the largest negative bias (shipped density too low)", neg)):
        L += [f"## {ttl}", "", "| family | n | kind(s) | density row used (value) | true density gmean | bias % | within-family sd of ln d | kcal/100 g bias % |", "|---|---|---|---|---|---|---|---|"]
        for r in lst:
            L.append(f"| {r['family']} | {r['n']} | {r['kinds']} | {r['density_rows_used']} | {r['d_true_gmean']} | {r['bias_pct']} | {r['within_sd_ln_d']} | {r['kcal100_bias_pct']} |")
        L.append("")
    L += [f"All {len(fam_rows)} families are in `per_family.csv`.", ""]
    return "\n".join(L)


# ========================================================================= run =========================================================
def _sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _write_rows(rows, path):
    cols = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow(["" if r[c] is None or (isinstance(r[c], float) and not math.isfinite(r[c])) else r[c] for c in cols])


def run(out: Path = OUT_DIR, B: int = B_BOOT) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    u = load_universe()
    objs = make_objects(u)
    truth = [o for o in objs if o["has_truth"]]
    apply_lines(truth)
    for o in truth:
        o.update(price_object(o))
    rows = [row_dict(o) for o in truth]
    _write_rows(rows, out / "rows.csv")
    fz = _frozen()
    M, DT = fz["M"], fz["DT"]
    prim = [r for r in rows if not r["mass_suspect"]]
    cnt = dict(u["counts"], with_truth=len(rows), no_truth=len(objs) - len(rows), mass_suspect_with_truth=sum(r["mass_suspect"] for r in rows), primary=len(prim),
               categories_primary=len({r["category"] for r in prim}), families_primary=len({r["family"] for r in prim}),
               categories_all=len({r["category"] for r in rows}), families_all=len({r["family"] for r in rows}),
               names_without_density_row=sum(r["match_method"] in ("kind", "global") for r in rows), names_density_kind_median=sum(r["match_method"] == "kind" for r in rows),
               names_density_global_median=sum(r["match_method"] == "global" for r in rows),
               names_without_nutrition_row=sum(r["nutr_table"] in ("generic", "none") for r in rows), names_generic_median_kcal=sum(r["nutr_table"] == "generic" for r in rows),
               names_nutrition_none=sum(r["nutr_table"] == "none" for r in rows), nutrition_from_llm_or_gpt=sum(r["nutr_prov"] in ("llm_ingredients", "gpt") for r in rows),
               nutr_local=sum(r["nutr_table"] == "local" for r in rows), nutr_fndds=sum(r["nutr_table"] == "fndds" for r in rows),
               nutr_composite=sum(r["nutr_table"] == "composite" for r in rows), single_object_family_primary=sum(1 for f in {r["family"] for r in prim} if sum(r["family"] == f for r in prim) == 1),
               status_counts=dict(Counter(str(r["status"]) for r in rows)), source_counts=dict(Counter(str(r["source"]) for r in rows)),
               easy_dev_cat_objects=sum(r["easy_dev_cat"] for r in rows), easy_dev_cat_categories=len({r["category"] for r in rows if r["easy_dev_cat"]}),
               easy_dev_obj_objects=sum(r["easy_dev_obj"] for r in rows), easy_dev_obj_categories=len({r["category"] for r in rows if r["easy_dev_obj"]}),
               kind_counts=dict(Counter(r["kind"] for r in rows)), match_counts=dict(Counter(r["match_method"] for r in rows)),
               mass_ape_le_10_primary=sum(1 for r in prim if r["mass_ape"] <= 10), mass_ape_le_20_primary=sum(1 for r in prim if r["mass_ape"] <= 20),
               kcal100_ape_gt_10_primary=sum(1 for r in prim if r["kcal100_ape"] is not None and r["kcal100_ape"] > 10),
               kcal100_ape_valid_primary=sum(1 for r in prim if r["kcal100_ape"] is not None),
               own_code_found=sum(r["own_fndds_kcal100"] is not None for r in rows),
               own_kcal100_within_1pct_of_own_code_kcal100=sum(1 for r in rows if r["own_fndds_kcal100"] and r["kcal100_own"] is not None and abs(r["kcal100_own"] / r["own_fndds_kcal100"] - 1) < 0.01),
               pool_density_max_rel_diff=max(abs(r["d_pool"] / r["d_true"] - 1) for r in rows if r["d_pool"] == r["d_pool"]))
    hash_checks = []
    for rel, exp in FROZEN_HASHES.items():
        p = ROOT / rel
        got = _sha(p) if p.exists() else None
        hash_checks.append({"path": rel, "resolved": str(p.resolve()), "expected_sha256": exp, "actual_sha256": got, "match": got == exp})
    fp = {"expected": FROZEN_FINGERPRINT}
    try:
        from synth_learn.rm_features import pipeline_fingerprint
        fp["actual"] = pipeline_fingerprint()
        fp["match"] = fp["actual"] == FROZEN_FINGERPRINT
    except Exception as e:                                        # noqa: BLE001
        fp["error"] = repr(e)[:200]
    max_dm, max_dk = max(o["gk1_dmass"] for o in truth), max(o["gk1_dkcal"] for o in truth)
    hand = price_true_volume("apple", 100.0)
    direct = DT.estimate_mass("apple", None, float(fz["carved"](100.0, hand["kind"])), None, None)
    gates = {"gate": "GK1 (identity)",
             "GK1_statement": ("Mass and kcal are computed by calling foodscan.main._price on an item dict built as frozen_run._reprice builds it (kind = infer_kind(name), "
                               "mass_volume_ml = carved_mass_volume(true volume, kind), matching level = main.SETTINGS['matching'], no GPT, kcal fallback on with no LLM "
                               "endpoint). Beside it the direct calls of _price are repeated (estimate_mass, local_per100g); the two agree for every object. "
                               "The stored-result part of GK1 (a stored frozen run reproduced to 1e-6 g) belongs to K0b and is not tested here."),
             "GK1": {"n_checked": len(truth), "max_abs_mass_diff_g": max_dm, "max_abs_kcal_diff": max_dk, "kind_equal_all": all(o["gk1_kind_equal"] for o in truth),
                     "handmade_item": {"name": "apple", "volume_ml": 100.0, "mass_g": hand["mass_ship"], "direct_estimate_mass_g": direct["mass_g"]},
                     "pass": bool(max_dm == 0.0 and max_dk <= 1e-9 and all(o["gk1_kind_equal"] for o in truth) and hand["mass_ship"] == direct["mass_g"])},
             "settings": {"matching": M.SETTINGS["matching"], "kcal_fallback": M.SETTINGS["kcal_fallback"], "gpt_assist": M.SETTINGS["gpt_assist"],
                          "OPENAI_BASE_URL_set": "OPENAI_BASE_URL" in os.environ, "KCAL_FALLBACK_CACHE": os.environ.get("KCAL_FALLBACK_CACHE"),
                          "KCAL_FALLBACK_CACHE_exists": KCAL_CACHE_UNUSED.exists(), "shipped_kcal_fallback_cache_exists": (ROOT / "data/density/kcal_fallback_cache.json").exists(),
                          "carve_rule": "carved_mass_volume(V, kind) = V x ENVELOPE_RATIO['single'] for kind single, else V; footprint and height are None (no thin-layer rule)"},
             "hash_checks": hash_checks, "hash_checks_all_match": all(h["match"] for h in hash_checks), "fingerprint": fp, "counts": cnt,
             "bootstrap": {"B": B, "seed": SEED, "unit": "family", "interval": "95 % percentile"},
             "inputs_sha256": {str(p.relative_to(ROOT)): _sha(p) for p in (POOL_INDEX, SPLIT_V2, GUARD_JSON, EASY_DEV_TSV)}, "code_sha256": _sha(__file__),
             "wider_universe": "not built (amendment A1)"}
    cells = build_cells(rows, B)
    var = build_variance(rows, B)
    fam_rows = per_family(rows)
    with open(out / "per_family.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(fam_rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(fam_rows)
    (out / "tables.json").write_text(json.dumps({"seed": SEED, "B": B, "cells": cells, "variance_split": var, "measures": {k: list(v) for k, v in MEASURES.items()}}, indent=1) + "\n")
    (out / "tables.md").write_text(render(cells, var, fam_rows, gates))
    (out / "gates.json").write_text(json.dumps(gates, indent=1, default=str) + "\n")
    print(f"K0a: {len(rows)} objects priced ({len(prim)} primary), {len(cells)} cells, GK1 pass={gates['GK1']['pass']}, hashes match={gates['hash_checks_all_match']}")
    return gates


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", nargs="?", default="run", choices=["run"])
    ap.add_argument("--out", default=str(OUT_DIR))
    ap.add_argument("--boot", type=int, default=B_BOOT)
    a = ap.parse_args(argv)
    run(Path(a.out), a.boot)


if __name__ == "__main__":
    sys.exit(main())
