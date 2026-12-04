"""Per-item calorie inputs of a frozen root (track MAIN/valdev; docs/VAL_DEV_TABLE.md section 3).  A NEW collector: it changes nothing in the runner or the scorer; it imports them.

What a later calorie analysis needs for EVERY arm (automatic arms, diagnostic rows GTM_* / ORN_*, family M): per scored ground-truth item the predicted volume, the volume the mass rule took, the density value
and kind, the kcal per gram, the predicted mass and kcal, the assigned name, the namer's shortlist with scores for the instance and whether the true name is in it, the matched GT item with its true volume, mass,
kcal and name, counts for foods that come in several pieces; and the predicted items that belong to no scored row (absorbed fragments and extras: their kcal is in the per-plate total).
The run JSONs already hold the volume (`volume_pipeline_ml`, `mass_volume_ml`), `density_g_per_ml`, `kind`, `mass_g`, `kcal`, the name and its source, `nutrition_source` / `nutrition_provenance`, the
name set and counts (`name_list`, `name_counts`), the A5 name per pass-A instance and the A1 assignment.  What they do NOT hold and this collector derives from saved intermediate files:
  * density kind (bulk / material), density source (table match level), mass rule: re-computed by the shipped `density_table.estimate_mass` from the saved name, kind, `mass_volume_ml`, footprint, height and CHECKED
    against the saved `mass_g` / `density_g_per_ml` (`derive_ok`);
  * the nutrition table row and its kcal per 100 g (`nutrition.local_per100g`), checked against kcal / mass;
  * the A5 SigLIP 2 shortlist (top-10 names with scores), A5's choice and the true-name rank: from `a5/<cap>/{retrieval,lists,names}.json`, attached to the pass-A instance that overlaps the GT item most (pixel IoU of the saved
    pass-A label masks `a/<cap>/<scene>/masks` with the per-frame GT masks, summed over the frames), per capture;
  * the matching of predicted items to GT items, fragments and extras: the scorer's own (`frozen_score.build_rows` is called UNCHANGED, `kcal_e2e_plated.assign` is wrapped to record what it returns).

    python -m eval.valdev_kcal collect --root ROOT --a5-root A5ROOT --meta META.json --out OUT --label auto|M [--rows SCORE_DIR] [--arms ...] [--no-candidates]
    python -m eval.valdev_kcal merge   --inputs DIR_AUTO DIR_M --out OUT                      concatenate the per-root tables (kcal_inputs.csv, kcal_scenes.csv) and keep the A5 tables of the automatic root

Needs the scan directories (GT) of the lists in ROOT/lists: cluster job.  ROOT is only read.  `--rows` = the scorer's own output directory of the same root: every recomputed item and scene row must equal it.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

from eval import cropname_core as CC
from eval import frozen_config as C
from eval import frozen_score as FS
from eval import kcal_e2e_plated as KP

SHORTLIST_K = 10
LINK_MIN_IOU = 0.30                                      # an instance counts as THE instance of a GT item when its pixel IoU with it is at least this (reported, not hidden: the IoU is a column)

ITEM_COLS = [
    "label", "arm", "cap", "scene", "role", "gid", "pred_item", "recipe", "family", "family_fresh", "mesh_in_old_pool", "mass_suspect", "volume_source", "kcal_ok", "kcal_pop", "any_mass_suspect",
    "true_name", "true_category", "true_asset", "true_volume_ml", "true_mass_g", "true_kcal", "true_density_g_ml", "true_kcal_per_g", "n_scored_gt", "n_gt_same_name",
    "found", "n_fragments", "pred_name", "pred_name_source", "pred_name_shipped", "pred_kind", "kind_source",
    "pred_volume_ml", "volume_envelope_ml", "mass_volume_ml", "footprint_cm2", "height_mm",
    "density_g_per_ml", "density_kind", "density_source", "density_conf", "mass_rule", "mass_confidence", "derive_ok",
    "pred_mass_g", "pred_kcal", "kcal_per_g_used", "nutrition_provenance", "nutrition_source", "nutrition_table_row", "kcal_per_100g_table",
    "vol_ape", "vol_signed", "mass_ape", "mass_signed", "kcal_ape", "kcal_signed", "exact", "price",
    "name_set_count", "a1_score", "n_pred_same_name", "n_pred_items",
    "a5_inst", "a5_iou", "a5_n_inst_on_gid", "a5_inst_is_pred_item", "a5_name", "a5_shortlist", "a5_in_shortlist_exact", "a5_in_shortlist_price", "a5_rank_exact", "a5_rank_price", "a5_chosen_rank",
    "namer8b_set", "namer8b_has_true_exact", "namer8b_has_true_price",
]
SCENE_COLS = ["label", "arm", "cap", "scene", "status", "failure_reason", "recipe", "kcal_ok", "any_mass_suspect", "kcal_pop", "n_scored_gt", "n_found", "n_kept_items", "n_fragments", "n_extras",
              "true_volume_ml", "true_mass_g", "true_kcal", "pred_volume_ml_all", "pred_mass_g_all", "pred_kcal_all", "pred_kcal_rows", "pred_kcal_fragments", "pred_kcal_extras", "missed_true_kcal",
              "tot_v_ape", "tot_v_sgn", "tot_k_ape", "tot_k_sgn"]
INST_COLS = ["cap", "scene", "inst", "n_pixels", "gt_best_gid", "gt_best_name", "iou", "purity", "a5_name", "a5_chosen_rank", "a5_shortlist", "true_in_shortlist_exact", "true_in_shortlist_price",
             "rank_exact", "rank_price"]
CAND_COLS = ["cap", "scene", "inst", "rank", "name", "score", "kcal_per_g_table", "density_g_ml_at_100ml", "kind", "carved_factor", "g_per_ml_carved", "is_true_exact", "is_true_price", "is_a5_choice", "gt_best_gid", "true_name"]


# ------------------------------------------------------------------------------------------------------------------------------ the scorer's matching, recorded
class Captured:
    """Context manager: records, for every (arm, scene) cell that `frozen_score.build_rows` matches, the normalised run `j` (volume_ml = the pipeline volume), the row item per GT id and the absorbed fragment
    items per GT id.  It wraps `kcal_e2e_plated.assign` (called by `scene_record` and by `build_rows` with the same arguments) and calls the original: nothing about the matching changes."""

    def __init__(self):
        self.cells: dict = {}

    def __enter__(self):
        self._orig = KP.assign

        def spy(j, truth, ov):
            row, frag = self._orig(j, truth, ov)
            self.cells[(j.get("arm"), j.get("scene"))] = {"j": j, "row": dict(row), "frag": {g: list(v) for g, v in frag.items()}}
            return row, frag

        KP.assign = spy
        return self

    def __exit__(self, *exc):
        KP.assign = self._orig
        return False


def score_with_capture(root: Path, arms: list[str], lists: dict, meta: dict, variant: str = "iphone_v2"):
    work = Path(tempfile.mkdtemp(prefix="valdev_ov_"))
    cap = Captured()
    try:
        with cap:
            items, scenes, crash = FS.build_rows(root, arms, lists, meta, work, log=lambda *a, **k: None, variant=variant)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return items, scenes, crash, cap.cells


def _csv_roundtrip(fields, rows) -> list[dict]:
    """The rows as the scorer's CSV would hold them (strings), for an exact comparison with the scorer's own files."""
    d = Path(tempfile.mkdtemp(prefix="valdev_rt_"))
    try:
        FS.write_csv(d / "x.csv", fields, rows)
        return FS.read_csv(d / "x.csv")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _same(a: str, b: str, rel: float = 1e-9) -> bool:
    if a == b:
        return True
    try:
        x, y = float(a), float(b)
    except ValueError:
        return False
    return abs(x - y) <= rel * max(abs(x), abs(y), 1e-12)


def compare_with_scorer(items: list[dict], scenes: list[dict], rows_dir: Path) -> dict:
    """Every recomputed item row / scene row against the scorer's own CSV of the same root (all fields; strings equal or floats equal to 1e-9)."""
    out = {}
    for tag, mine, fields, ref_f, key in (("items", items, FS.ITEM_FIELDS, "rows_items.csv", ("arm", "scene", "gid")), ("scenes", scenes, FS.SCENE_FIELDS, "rows_scenes.csv", ("arm", "scene"))):
        a = {tuple(r[k] for k in key): r for r in _csv_roundtrip(fields, mine)}
        ref = FS.read_csv(Path(rows_dir) / ref_f)
        b = {tuple(r[k] for k in key): r for r in ref}
        common = [f for f in fields if ref and f in ref[0]]                                      # an older scorer file may lack the newest columns: they are listed, not compared
        diff = [(k, f) for k in a if k in b for f in common if not _same(a[k][f], b[k][f])]
        out[tag] = {"mine": len(a), "scorer": len(b), "only_mine": len(set(a) - set(b)), "only_scorer": len(set(b) - set(a)), "field_differences": len(diff), "examples": [list(map(str, d)) for d in diff[:5]],
                    "columns_not_in_scorer_file": [f for f in fields if f not in common]}
    out["identical"] = all(v["only_mine"] == 0 and v["only_scorer"] == 0 and v["field_differences"] == 0 for v in out.values() if isinstance(v, dict))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ derived pricing fields
def set_matching_level() -> None:
    from foodscan import main as M
    from foodscan import matching
    matching.set_level(M.SETTINGS["matching"])


def derive_mass(it: dict) -> dict:
    """density kind / source / confidence and the mass rule of one saved item: the shipped `estimate_mass` on the saved name, kind, mass volume, footprint and height, accepted only when it reproduces the saved
    mass and density (`derive_ok` 1); two call styles are tried (run_meal's: saved kind; main._price's: kind from the lookup name).  {} when the item has no mass."""
    from foodscan.density_table import estimate_mass
    if it.get("mass_g") is None or it.get("mass_volume_ml") is None or not float(it.get("volume_envelope_ml") or 0) > 0:
        return {}
    first = None
    for kind, nm in ((it.get("kind"), it["name"]), (None, it.get("lookup_name") or it["name"])):
        m = estimate_mass(nm, kind, float(it["mass_volume_ml"]), it.get("footprint_cm2"), it.get("height_mm"))
        first = first or m
        if abs(m["mass_g"] - float(it["mass_g"])) <= 1e-9 * max(1.0, abs(float(it["mass_g"]))) and abs(m["density_used_g_ml"] - float(it["density_g_per_ml"])) <= 1e-9:
            return {"derive_ok": 1, "density_kind": m["density_kind"], "density_source": str(m["density_source"])[:60], "density_conf": m["density_conf"], "mass_rule": m["mass_rule"], "kind_source": m["kind_source"]}
    return {"derive_ok": 0, "density_kind": first["density_kind"], "density_source": str(first["density_source"])[:60], "density_conf": first["density_conf"], "mass_rule": first["mass_rule"], "kind_source": first["kind_source"]}


@lru_cache(maxsize=None)
def _nutrition_row(name: str) -> tuple:
    from foodscan.nutrition import generic_per100g, local_per100g
    try:
        per = generic_per100g() if name == "food" else local_per100g(name)
    except Exception:                                                                           # noqa: BLE001
        per = None
    return ((per or {}).get("matched"), (per or {}).get("kcal"))


def derive_nutrition(it: dict) -> dict:
    """The nutrition table row the name matched and its kcal per 100 g (the pipeline's `local_per100g` / `generic_per100g`), next to the kcal per gram actually used (kcal / mass)."""
    row, kcal = _nutrition_row(it.get("lookup_name") or it["name"])
    return {"nutrition_table_row": row, "kcal_per_100g_table": kcal}


def item_fields(it: dict) -> dict:
    """The predicted-item columns of one saved item."""
    mass, kcal = it.get("mass_g"), it.get("kcal")
    d = {"pred_item": int(it["id"]), "pred_name": it.get("name"), "pred_name_source": it.get("name_source"), "pred_name_shipped": it.get("name_shipped"), "pred_kind": it.get("kind"),
         "pred_volume_ml": it.get("volume_ml"), "volume_envelope_ml": it.get("volume_envelope_ml"), "mass_volume_ml": it.get("mass_volume_ml"), "footprint_cm2": it.get("footprint_cm2"), "height_mm": it.get("height_mm"),
         "density_g_per_ml": it.get("density_g_per_ml"), "mass_confidence": it.get("mass_confidence"), "pred_mass_g": mass, "pred_kcal": kcal,
         "kcal_per_g_used": (kcal / mass) if (kcal is not None and mass) else None,
         "nutrition_provenance": (it.get("nutrition_provenance") or {}).get("kind"), "nutrition_source": it.get("nutrition_source")}
    d.update(derive_mass(it))
    d.update(derive_nutrition(it))
    return d


# ------------------------------------------------------------------------------------------------------------------------------ A5 instances: pixel link to the GT items, shortlist statistics
def pass_a_overlap(masks_dir: Path, gt_masks_dir: Path, inst: dict[str, list[int]], gids: list[int]):
    """Pixel overlap of every pass-A instance (the union of its mask ids in the saved pass-A label PNGs) with every GT item id of the per-frame GT label PNGs, summed over the frames both have.
    The pass-A masks are at half the GT resolution (or any integer factor): they are expanded by pixel repetition.  -> (ov[(key, gid)], area_a[key], area_g[gid])."""
    from PIL import Image
    ov = {(k, g): 0 for k in inst for g in gids}
    area_a = {k: 0 for k in inst}
    area_g = {g: 0 for g in gids}
    for png in sorted(Path(masks_dir).glob("*.png")):
        gp = Path(gt_masks_dir) / png.name
        if not gp.exists():
            continue
        A, G = np.asarray(Image.open(png)), np.asarray(Image.open(gp))
        if A.shape != G.shape:
            if G.shape[0] % A.shape[0] == 0 and G.shape[1] % A.shape[1] == 0 and G.shape[0] // A.shape[0] == G.shape[1] // A.shape[1]:
                f = G.shape[0] // A.shape[0]
                A = A.repeat(f, 0).repeat(f, 1)
            else:
                A = np.asarray(Image.fromarray(A).resize((G.shape[1], G.shape[0]), Image.NEAREST))
        cg = np.bincount(G.ravel().astype(np.int64), minlength=256)
        for g in gids:
            area_g[g] += int(cg[g])
        for k, mids in inst.items():
            m = np.isin(A, mids)
            n = int(m.sum())
            area_a[k] += n
            if n:
                c = np.bincount(G[m].astype(np.int64), minlength=256)
                for g in gids:
                    ov[(k, g)] += int(c[g])
    return ov, area_a, area_g


def link_instances(ov: dict, area_a: dict, area_g: dict, scored: list[int]) -> tuple[dict, dict]:
    """-> (per instance: best GT id over all GT items, its IoU and the purity = overlap / instance area ; per scored GT id: the instance of the largest IoU, that IoU and the number of instances that put at
    least 20 % of their pixels on it).  Ties go to the smaller key."""
    def iou(k, g):
        u = area_a[k] + area_g[g] - ov[(k, g)]
        return ov[(k, g)] / u if u > 0 else 0.0

    gids = sorted(area_g)
    keys = sorted(area_a, key=lambda s: int(s))
    inst = {}
    for k in keys:
        best = max(gids, key=lambda g: (iou(k, g), -g)) if gids else None
        inst[k] = {"gid": best, "iou": iou(k, best) if best is not None else 0.0, "purity": (ov[(k, best)] / area_a[k]) if (best is not None and area_a[k] > 0) else 0.0, "n_pixels": area_a[k]}
    by_g = {}
    for g in scored:
        if not keys:
            by_g[g] = {"inst": None, "iou": 0.0, "n_inst": 0}
            continue
        k = max(keys, key=lambda s: (iou(s, g), -int(s)))
        if iou(k, g) <= 0:
            by_g[g] = {"inst": None, "iou": 0.0, "n_inst": 0}
            continue
        by_g[g] = {"inst": k, "iou": iou(k, g), "n_inst": sum(1 for s in keys if area_a[s] > 0 and ov[(s, g)] >= 0.2 * area_a[s])}
    return inst, by_g


def shortlist_stats(true_name: str | None, names: list[str], chosen: str | None, k: int = SHORTLIST_K) -> dict:
    """1-based rank of the true name in the shortlist at the exact level (normalised string equality) and at the price level (`cropname_core.match_level`: same table row or same kcal per g and density),
    rank of A5's choice; None when absent."""
    names = list(names)[:k]
    tn = C.norm_name(true_name) if true_name else None
    rank_exact = next((i + 1 for i, n in enumerate(names) if tn is not None and C.norm_name(n) == tn), None)
    rank_price = next((i + 1 for i, n in enumerate(names) if true_name and CC.match_level(n, true_name)["price"]), None)
    chosen_rank = next((i + 1 for i, n in enumerate(names) if chosen and C.norm_name(n) == C.norm_name(chosen)), None)
    return {"rank_exact": rank_exact, "rank_price": rank_price, "chosen_rank": chosen_rank, "in_exact": int(rank_exact is not None), "in_price": int(rank_price is not None)}


def compact(names: list[str], scores: list[float] | None = None) -> str:
    """'name:score|name:score|...' (scores to 4 digits), or 'name|name' without scores."""
    if scores is None:
        return "|".join(names)
    return "|".join(f"{n}:{s:.4f}" for n, s in zip(names, scores))


@lru_cache(maxsize=None)
def _candidate_pricing(name: str) -> tuple:
    from foodscan.density_table import estimate_mass
    from foodscan.nutrition import local_per100g
    from foodscan.volume import carved_mass_volume
    try:
        per = local_per100g(name)
    except Exception:                                                                           # noqa: BLE001
        per = None
    m = estimate_mass(name, None, 100.0, None, None)
    f = carved_mass_volume(100.0, m["kind"]) / 100.0
    return ((per["kcal"] / 100.0) if per else None, m["mass_g"] / 100.0, m["kind"], f, m["mass_g"] / 100.0 * f)


def candidate_pricing(name: str) -> dict:
    """What the pipeline would price a candidate name with: kcal per g of the nutrition table row (None when the table has none: the pipeline would then ask its LLM fallback), the mass per mL of the volume the
    mass rule takes (`mass_volume_ml`; `estimate_mass` at 100 mL, no footprint / height: the bulk and solid rules are linear in the volume), the kind, the factor `carved_mass_volume` applies for that kind
    (1.28 for 'single', else 1) and so the mass per mL of the carved pipeline volume `volume_pipeline_ml` (`g_per_ml_carved` = density_g_ml_at_100ml x carved_factor; plane-closed items keep their envelope)."""
    kg, rho, kind, f, gc = _candidate_pricing(name)
    return {"kcal_per_g_table": kg, "density_g_ml_at_100ml": rho, "kind": kind, "carved_factor": f, "g_per_ml_carved": gc}


def a5_scene(a5_root: Path, cap: str, scene: str, sd: Path, gt: dict, truth: dict, retr: dict, lists: dict, names: dict, candidates: bool = True):
    """The pass-A instances of one scan with their A5 shortlist, linked to the GT items.  -> (instance rows, {gid: info of the linked instance}, candidate rows)."""
    pa = Path(a5_root) / "a" / cap / scene / "pass_a.json"
    if not pa.exists():
        return [], {}, []
    rec = json.loads(pa.read_text())
    inst = {str(k): [int(x) for x in v] for k, v in rec["inst"].items()}
    gids = sorted(int(i["id"]) for i in gt["items"] if int(i["id"]) < 252)
    ov, area_a, area_g = pass_a_overlap(Path(a5_root) / "a" / cap / scene / "masks", Path(sd) / "gt" / "masks", inst, gids)
    links, by_g = link_instances(ov, area_a, area_g, sorted(truth))
    names_of = {int(i["id"]): i.get("name") for i in gt["items"]}
    sc_retr = (retr or {}).get(scene, {})
    sc_names = (names or {}).get(scene, {})
    inst_rows, cand_rows = [], []
    for k in sorted(inst, key=lambda s: int(s)):
        r = sc_retr.get(k) or {}
        top = (r.get("V1") or [])[:SHORTLIST_K]
        sco = (r.get("V1_scores") or [])[:SHORTLIST_K]
        chosen = sc_names.get(k)
        best = links[k]["gid"]
        tname = names_of.get(best) if (best in truth and links[k]["iou"] > 0) else None
        st = shortlist_stats(tname, top, chosen) if (tname and top) else {"rank_exact": None, "rank_price": None, "chosen_rank": shortlist_stats(None, top, chosen)["chosen_rank"], "in_exact": None, "in_price": None}
        inst_rows.append({"cap": cap, "scene": scene, "inst": k, "n_pixels": links[k]["n_pixels"], "gt_best_gid": best, "gt_best_name": names_of.get(best), "iou": round(links[k]["iou"], 4),
                          "purity": round(links[k]["purity"], 4), "a5_name": chosen, "a5_chosen_rank": st["chosen_rank"], "a5_shortlist": compact(top, sco), "true_in_shortlist_exact": st["in_exact"],
                          "true_in_shortlist_price": st["in_price"], "rank_exact": st["rank_exact"], "rank_price": st["rank_price"]})
        if candidates:
            for i, n in enumerate(top):
                cp = candidate_pricing(n)
                cand_rows.append({"cap": cap, "scene": scene, "inst": k, "rank": i + 1, "name": n, "score": sco[i] if i < len(sco) else None, **cp,
                                  "is_true_exact": int(tname is not None and C.norm_name(n) == C.norm_name(tname)), "is_true_price": int(bool(tname) and CC.match_level(n, tname)["price"]),
                                  "is_a5_choice": int(bool(chosen) and C.norm_name(n) == C.norm_name(chosen)), "gt_best_gid": best, "true_name": tname})
    info = {}
    for g, b in by_g.items():
        k = b["inst"]
        if k is None:
            continue
        r = sc_retr.get(k) or {}
        top = (r.get("V1") or [])[:SHORTLIST_K]
        sco = (r.get("V1_scores") or [])[:SHORTLIST_K]
        chosen = sc_names.get(k)
        st = shortlist_stats(truth[g]["name"], top, chosen) if top else {"rank_exact": None, "rank_price": None, "chosen_rank": None, "in_exact": None, "in_price": None}
        info[g] = {"a5_inst": k, "a5_iou": round(b["iou"], 4), "a5_n_inst_on_gid": b["n_inst"], "a5_name": chosen, "a5_shortlist": compact(top, sco) if top else None,
                   "a5_in_shortlist_exact": st["in_exact"], "a5_in_shortlist_price": st["in_price"], "a5_rank_exact": st["rank_exact"], "a5_rank_price": st["rank_price"], "a5_chosen_rank": st["chosen_rank"]}
    return inst_rows, info, cand_rows


# ------------------------------------------------------------------------------------------------------------------------------ rows of one (arm, scene) cell
def _norm(n) -> str | None:
    return C.norm_name(n) if n else None


def cell_rows(label: str, arm: str, cap: str, scene: str, gt: dict, meta: dict, cell: dict | None, a5info: dict, namer8b: list[str] | None, kcal_ok: bool, kcal_pop: bool, failure: str = "") -> tuple[list[dict], dict]:
    """Item rows (scored GT items, absorbed fragments, extras) and the scene row of one cell.  `cell` = what Captured recorded for it (None: the cell failed, every scored GT item is missed)."""
    truth, _ = KP.gt_rows(gt)
    gt_by = {int(i["id"]): i for i in gt["items"]}
    sm = (meta.get("scenes") or {}).get(scene, {})
    j = (cell or {}).get("j") or {}
    items = {int(i["id"]): i for i in (j.get("items") or [])} if cell else {}
    row_of, frag_of = ((cell or {}).get("row") or {}), ((cell or {}).get("frag") or {})
    used = set(row_of.values()) | {i for v in frag_of.values() for i in v}
    counts = {str(k): int(v) for k, v in (j.get("name_counts") or {}).items()}
    pred_names = [_norm(i.get("name")) for i in items.values()]
    n_same_gt = {g: sum(1 for h in truth if _norm(truth[h]["name"]) == _norm(truth[g]["name"])) for g in truth}
    rows: list[dict] = []

    def common(g: int | None):
        im = (meta.get("items") or {}).get(f"{scene}:{g}", {}) if g is not None else {}
        d = {"label": label, "arm": arm, "cap": cap, "scene": scene, "gid": g, "recipe": sm.get("recipe"), "family": im.get("family"), "family_fresh": im.get("family_fresh"), "mesh_in_old_pool": im.get("mesh_in_old_pool"),
             "mass_suspect": int(bool(im.get("mass_suspect", False))) if g is not None else None, "volume_source": sm.get("volume_source"), "kcal_ok": int(kcal_ok), "kcal_pop": int(kcal_pop),
             "any_mass_suspect": int(bool(sm.get("any_mass_suspect", False))), "n_scored_gt": len(truth), "n_pred_items": len(items), "namer8b_set": "|".join(namer8b) if namer8b is not None else None}
        if g is not None:
            t = truth[g]
            d.update({"true_name": t["name"], "true_category": gt_by[g].get("category"), "true_asset": gt_by[g].get("asset_id"), "true_volume_ml": t["v"], "true_mass_g": t["m"], "true_kcal": t["k"],
                      "true_density_g_ml": (t["m"] / t["v"]) if (t["m"] and t["v"]) else None, "true_kcal_per_g": (t["k"] / t["m"]) if (t["m"] and t["k"] is not None) else None, "n_gt_same_name": n_same_gt[g]})
            if namer8b is not None:
                d["namer8b_has_true_exact"] = int(any(_norm(n) == _norm(t["name"]) for n in namer8b))
                d["namer8b_has_true_price"] = int(any(CC.match_level(n, t["name"])["price"] for n in namer8b))
            d.update(a5info.get(g, {}))
        return d

    def pred_cols(it: dict, d: dict) -> None:
        d.update(item_fields(it))
        nm = _norm(it.get("name"))
        d["name_set_count"] = counts.get(nm) if nm else None
        a1 = (j.get("a1_assign") or {}).get(str(it["id"]))
        d["a1_score"] = a1[0][1] if (a1 and len(a1[0]) > 1) else None                           # A1's weight of the name it assigned to this item (frozen-chain arms)
        d["n_pred_same_name"] = sum(1 for n in pred_names if n == nm) if nm else None
        if d.get("a5_inst") is not None:
            d["a5_inst_is_pred_item"] = int(str(d["a5_inst"]) == str(it["id"]))

    sums = {"v": 0.0, "m": 0.0, "k": 0.0, "rows_k": 0.0, "frag_k": 0.0, "ext_k": 0.0, "n_frag": 0, "n_ext": 0, "n_found": 0, "missed_k": 0.0}
    for g in sorted(truth):
        t = truth[g]
        d = common(g)
        d["role"] = "scored"
        it = items.get(row_of[g]) if g in row_of else None
        d["found"] = int(it is not None)
        d["n_fragments"] = len(frag_of.get(g, []))
        if it is not None:
            pred_cols(it, d)
            sums["n_found"] += 1
            sums["rows_k"] += float(it.get("kcal") or 0.0)
        else:
            sums["missed_k"] += float(t["k"] or 0.0)
        v = float(it.get("volume_ml") or 0.0) if it else 0.0
        d["vol_ape"], d["vol_signed"] = 100 * abs(v / t["v"] - 1), 100 * (v / t["v"] - 1)
        if kcal_ok and t["m"] and t["k"]:
            m = float(it.get("mass_g") or 0.0) if it else 0.0
            k = float(it.get("kcal") or 0.0) if it else 0.0
            d["mass_ape"], d["mass_signed"] = 100 * abs(m / t["m"] - 1), 100 * (m / t["m"] - 1)
            d["kcal_ape"], d["kcal_signed"] = 100 * abs(k / t["k"] - 1), 100 * (k / t["k"] - 1)
        if it is not None:
            lv = CC.match_level(it.get("name"), t["name"])
            d["exact"], d["price"] = int(lv["exact"]), int(lv["price"])
        else:
            d["exact"], d["price"] = 0, 0
        rows.append(d)
        for i in frag_of.get(g, []):
            f = common(g)
            f["role"], f["found"] = "fragment", 1
            for kk in ("true_name", "true_category", "true_asset", "true_volume_ml", "true_mass_g", "true_kcal", "true_density_g_ml", "true_kcal_per_g"):
                f[kk] = None
            pred_cols(items[i], f)
            sums["n_frag"] += 1
            sums["frag_k"] += float(items[i].get("kcal") or 0.0)
            rows.append(f)
    for i in sorted(items):
        if i in used:
            continue
        e = common(None)
        e["role"], e["found"] = "extra", 1
        pred_cols(items[i], e)
        sums["n_ext"] += 1
        sums["ext_k"] += float(items[i].get("kcal") or 0.0)
        rows.append(e)
    tv = sum(t["v"] for t in truth.values())
    tm = sum(t["m"] for t in truth.values() if t["m"]) if kcal_ok else None
    tk = sum(t["k"] for t in truth.values() if t["k"] is not None) if kcal_ok else None
    scene_row = {"label": label, "arm": arm, "cap": cap, "scene": scene, "status": (j.get("status") if cell else "pipeline_failure"), "failure_reason": failure, "recipe": sm.get("recipe"), "kcal_ok": int(kcal_ok),
                 "any_mass_suspect": int(bool(sm.get("any_mass_suspect", False))), "kcal_pop": int(kcal_pop), "n_scored_gt": len(truth), "n_found": sums["n_found"], "n_kept_items": len(items), "n_fragments": sums["n_frag"],
                 "n_extras": sums["n_ext"], "true_volume_ml": tv, "true_mass_g": tm, "true_kcal": tk,
                 "pred_volume_ml_all": sum(float(i.get("volume_ml") or 0.0) for i in items.values()), "pred_mass_g_all": sum(float(i.get("mass_g") or 0.0) for i in items.values()),
                 "pred_kcal_all": sum(float(i.get("kcal") or 0.0) for i in items.values()), "pred_kcal_rows": sums["rows_k"], "pred_kcal_fragments": sums["frag_k"], "pred_kcal_extras": sums["ext_k"],
                 "missed_true_kcal": sums["missed_k"] if kcal_ok else None}
    return rows, scene_row


# ------------------------------------------------------------------------------------------------------------------------------ collect
def collect(root: Path, a5_root: Path, meta: dict, label: str, arms: list[str] | None = None, rows_dir: Path | None = None, candidates: bool = True, log=print) -> dict:
    root, a5_root = Path(root), Path(a5_root)
    lists = {c: FS.read_list(root / "lists" / f"{c}.txt") for c in ("T0", "T2")}
    want = arms or [*C.ARMS, *C.DIAG_ARMS]
    arms = [a for a in want if (root / "runs" / a).exists()]
    set_matching_level()
    items, scenes, crash, cells = score_with_capture(root, arms, lists, meta)
    log(f"rescored {len(items)} item rows, {len(scenes)} scene rows, {len(crash)} crash rows")
    check = {"scorer_rows_recomputed": {"items": len(items), "scenes": len(scenes), "crash": len(crash)}}
    if rows_dir is not None:
        check["against_scorer"] = compare_with_scorer(items, scenes, Path(rows_dir))
        log("recomputed rows identical to the scorer's:", check["against_scorer"]["identical"])
    scene_by = {(r["arm"], r["scene"]): r for r in scenes}
    crash_by = {(r["arm"], r["scene"]): r["failure_reason"] for r in crash}
    retr, lst, nm = {}, {}, {}
    for cap in ("T0", "T2"):
        rf = a5_root / "a5" / cap / "retrieval.json"
        retr[cap] = json.loads(rf.read_text())["res"] if rf.exists() else {}
        nm[cap] = json.loads((a5_root / "a5" / cap / "names.json").read_text()) if (a5_root / "a5" / cap / "names.json").exists() else {}
        lst[cap] = json.loads((a5_root / "a5" / cap / "lists.json").read_text()) if (a5_root / "a5" / cap / "lists.json").exists() else {}
    inst_rows, cand_rows, info = [], [], {}
    all_scenes = sorted(lists["T0"])
    for cap in ("T0", "T2"):
        for sc in all_scenes:
            sd = lists[cap][sc][1]
            gt = FS.load_gt(sd)
            truth, _ = KP.gt_rows(gt)
            ir, inf, cr = a5_scene(a5_root, cap, sc, sd, gt, truth, retr[cap], lst[cap], nm[cap], candidates)
            inst_rows += ir
            cand_rows += cr
            info[(cap, sc)] = inf
    out_items, out_scenes = [], []
    n_derive_bad = n_items_with_mass = 0
    for arm in arms:
        cap = C.ARM_SPEC[arm][0]
        for sc in all_scenes:
            sd = lists[cap][sc][1]
            gt = FS.load_gt(sd)
            _, kcal_ok = KP.gt_rows(gt)
            sr = scene_by[(arm, sc)]
            nf = a5_root / "names8b" / cap / f"{sc}.json"
            namer = json.loads(nf.read_text()).get("names", []) if nf.exists() else None
            rws, srow = cell_rows(label, arm if label == "auto" else f"{arm}_M", cap, sc, gt, meta, cells.get((arm, sc)), info.get((cap, sc), {}), namer, kcal_ok, bool(int(sr["kcal_pop"])), crash_by.get((arm, sc), ""))
            for k in ("tot_v_ape", "tot_v_sgn", "tot_k_ape", "tot_k_sgn"):
                srow[k] = sr.get(k)
            out_items += rws
            out_scenes.append(srow)
            for r in rws:
                if r.get("derive_ok") is not None:
                    n_items_with_mass += 1
                    n_derive_bad += int(r["derive_ok"] == 0)
    check.update({"label": label, "arms": arms, "n_item_rows": len(out_items), "n_scene_rows": len(out_scenes), "roles": {k: sum(1 for r in out_items if r["role"] == k) for k in ("scored", "fragment", "extra")},
                  "items_with_mass": n_items_with_mass, "derive_mass_mismatches": n_derive_bad, "n_instances": len(inst_rows), "n_candidates": len(cand_rows)})
    scored = [r for r in out_items if r["role"] == "scored"]
    check["a5_link"] = {"scored_rows": len(scored), "with_instance": sum(1 for r in scored if r.get("a5_inst") is not None), "iou_ge_0.3": sum(1 for r in scored if (r.get("a5_iou") or 0) >= LINK_MIN_IOU),
                        "instance_equals_pred_item": sum(1 for r in scored if r.get("a5_inst_is_pred_item") == 1), "with_shortlist": sum(1 for r in scored if r.get("a5_shortlist"))}
    return {"items": out_items, "scenes": out_scenes, "instances": inst_rows, "candidates": cand_rows, "check": check}


def write_outputs(res: dict, out: Path, write_a5: bool = True) -> None:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    FS.write_csv(out / "kcal_inputs.csv", ITEM_COLS, res["items"])
    FS.write_csv(out / "kcal_scenes.csv", SCENE_COLS, res["scenes"])
    if write_a5:
        FS.write_csv(out / "a5_instances.csv", INST_COLS, res["instances"])
        FS.write_csv(out / "a5_candidates.csv", CAND_COLS, res["candidates"])
    (out / "collect_check.json").write_text(json.dumps(res["check"], indent=1, default=float))


def merge(inputs: list[Path], out: Path) -> dict:
    """Concatenate the per-root tables (same columns, rows kept in the order of the inputs); the A5 tables are taken from the first input that has them."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    n = {}
    for name, cols in (("kcal_inputs.csv", ITEM_COLS), ("kcal_scenes.csv", SCENE_COLS)):
        rows = []
        for d in inputs:
            f = Path(d) / name
            if f.exists():
                rows += FS.read_csv(f)
        FS.write_csv(out / name, cols, rows)
        n[name] = len(rows)
    for name in ("a5_instances.csv", "a5_candidates.csv"):
        for d in inputs:
            if (Path(d) / name).exists():
                shutil.copy(Path(d) / name, out / name)
                break
    return n


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["collect", "merge"])
    ap.add_argument("--root", type=Path)
    ap.add_argument("--a5-root", type=Path)
    ap.add_argument("--meta", type=Path)
    ap.add_argument("--rows", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--label", default="auto", choices=["auto", "M"])
    ap.add_argument("--arms", default=None)
    ap.add_argument("--no-candidates", action="store_true")
    ap.add_argument("--inputs", type=Path, nargs="*")
    a = ap.parse_args(argv)
    if a.cmd == "merge":
        print(json.dumps(merge(a.inputs, a.out)))
        return
    meta = json.loads(a.meta.read_text()) if a.meta else {}
    res = collect(a.root, a.a5_root or a.root, meta, a.label, a.arms.split(",") if a.arms else None, a.rows, not a.no_candidates)
    write_outputs(res, a.out, write_a5=(a.label == "auto"))
    print(json.dumps(res["check"], indent=1, default=float))
    ag = res["check"].get("against_scorer")
    if ag is not None and not ag["identical"]:
        sys.exit(4)                                                                             # the recomputation differs from the scorer's rows: the tables are written, the job says so


if __name__ == "__main__":
    main()
