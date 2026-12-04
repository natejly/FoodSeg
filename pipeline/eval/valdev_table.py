"""Tables of the VAL DEV run (track MAIN/valdev; docs/VAL_DEV_TABLE.md): the frozen scorer's own numbers (summary.json, imported statistics only) next to the numbers the scorer does not produce
(per-item MASS error from the per-item calorie inputs, splits by recipe / mesh origin / family, automatic versus family M per arm, the 21-scene DEV table beside the validation table).  CPU, local, no GT.

    python -m eval.valdev_table tables --rows DIR --kcal kcal_inputs.csv --dev DIR_DEV --out OUT [--famm famm_val.json] [--boot 10000]

Statistics are the frozen scorer's, IMPORTED (eval.frozen_score.boot1 / boot2): scene-clustered percentile bootstrap, B = 10 000, np.random.default_rng(0) afresh per statistic; differences are arm of the claim
minus comparator; negative APE = better; paired by (scene, item).  Nothing is adjusted and nothing is labelled: this is a DEVELOPMENT set.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import frozen_score as FS

MAIN_ARMS = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8")
DIAG_ARMS = ("GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")
NAN3 = (float("nan"),) * 3


def _arr(rows: list[dict], field: str) -> np.ndarray:
    return np.array([float(r[field]) if r.get(field) not in ("", None) else np.nan for r in rows])


def _sorted(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda r: (r["scene"], int(r["gid"])))


def by_arm(items: list[dict]) -> dict[str, list[dict]]:
    arms = sorted({r["arm"] for r in items})
    out = {a: _sorted([r for r in items if r["arm"] == a]) for a in arms}
    keys = {a: [(r["scene"], r["gid"]) for r in v] for a, v in out.items()}
    ref = keys[arms[0]]
    for a in arms:
        if keys[a] != ref:
            raise SystemExit(f"FATAL: arm {a} does not hold the same (scene, item) rows as {arms[0]}")
    return out


def item_stats(rows: list[dict], B: int) -> dict:
    """Item-level quantities of one arm on a set of item rows (scene-clustered): the same definitions as eval.frozen_score.absolute (missed items count as APE 100, RNRI 0; the signed error over found items)."""
    ape, sgn, found = _arr(rows, "ape"), _arr(rows, "signed"), _arr(rows, "found")
    ex, pr = _arr(rows, "exact"), _arr(rows, "price")
    sc = np.array([r["scene"] for r in rows], object)
    fm = found > 0
    out = {"n_items": int(len(rows)), "n_scenes": int(len(set(sc.tolist())))}
    if not len(rows):
        return out
    out["median_ape"] = FS.boot1(ape, sc, np.median, B)
    out["median_signed_found"] = FS.boot1(sgn[fm], sc[fm], np.median, B) if fm.any() else NAN3
    out["rnri_exact"] = FS.boot1(ex, sc, np.mean, B)
    out["rnri_price"] = FS.boot1(pr, sc, np.mean, B)
    out["name_acc_found_price"] = FS.boot1(pr[fm], sc[fm], np.mean, B) if fm.any() else NAN3
    out["missed_share"] = float(1 - fm.mean())
    return out


def paired_item(a_rows: list[dict], b_rows: list[dict], B: int) -> dict:
    """a - b on the same item rows: median APE (points) and RNRI price / exact (rate)."""
    sc = np.array([r["scene"] for r in a_rows], object)
    if not len(a_rows):
        return {}
    return {"median_ape": FS.boot2(_arr(a_rows, "ape"), _arr(b_rows, "ape"), sc, np.median, B), "rnri_price": FS.boot2(_arr(a_rows, "price"), _arr(b_rows, "price"), sc, np.mean, B),
            "rnri_exact": FS.boot2(_arr(a_rows, "exact"), _arr(b_rows, "exact"), sc, np.mean, B)}


def scene_stats(scenes: list[dict], B: int) -> dict:
    """Per-plate kcal APE / signed (the kcal population: kcal_ok and no mass-suspect item) and per-scan volume APE of one arm on a set of scene rows."""
    pop = [r for r in scenes if int(float(r["kcal_pop"])) == 1 and r.get("tot_k_ape") not in ("", None)]
    out = {"n_scenes": len(scenes), "n_scenes_kcal_pop": len(pop)}
    if pop:
        sc = np.array([r["scene"] for r in pop], object)
        out["per_plate_kcal_ape"] = FS.boot1(_arr(pop, "tot_k_ape"), sc, np.median, B)
        out["per_plate_kcal_signed"] = FS.boot1(_arr(pop, "tot_k_sgn"), sc, np.median, B)
    if scenes:
        out["per_scan_volume_ape"] = FS.boot1(_arr(scenes, "tot_v_ape"), np.array([r["scene"] for r in scenes], object), np.median, B)
    return out


# ------------------------------------------------------------------------------------------------------------------------------ A5 shortlist recall (from kcal_inputs.csv)
def shortlist_recall(kcal: list[dict], B: int, label: str = "auto") -> dict:
    """The SigLIP 2 top-10 shortlist of A5 against the truth, per capture (the shortlist is a property of the instance and the capture, not of the arm; the scored rows of SEG on the stock scans and of FROZEN1 on the
    T2 scans carry it): share of scored GT items whose true name is in the top 10 (exact level / price level), share where it is the top candidate, and, next to it, the share the arm's final name is right.
    Scene-clustered intervals."""
    out: dict = {}
    for cap, arm in (("T0", "SEG"), ("T2", "FROZEN1")):
        rows = sorted([r for r in kcal if r["label"] == label and r["role"] == "scored" and r["arm"] == arm and r["cap"] == cap and r.get("a5_shortlist")], key=lambda r: (r["scene"], int(r["gid"])))
        if not rows:
            continue
        sc = np.array([r["scene"] for r in rows], object)
        f = lambda fld: np.array([float(r[fld]) if r.get(fld) not in ("", None) else 0.0 for r in rows])                 # noqa: E731
        top1 = lambda fld: np.array([1.0 if r.get(fld) not in ("", None) and float(r[fld]) == 1.0 else 0.0 for r in rows])   # noqa: E731
        out[cap] = {"arm": arm, "n_items": len(rows), "n_scenes": int(len(set(sc.tolist()))),
                    "in_top10_exact": FS.boot1(f("a5_in_shortlist_exact"), sc, np.mean, B), "in_top10_price": FS.boot1(f("a5_in_shortlist_price"), sc, np.mean, B),
                    "top1_exact": FS.boot1(top1("a5_rank_exact"), sc, np.mean, B), "top1_price": FS.boot1(top1("a5_rank_price"), sc, np.mean, B),
                    "final_exact": FS.boot1(f("exact"), sc, np.mean, B), "final_price": FS.boot1(f("price"), sc, np.mean, B)}
    return out


def shortlist_md(sets: dict[str, dict]) -> str:
    L = ["| set | capture (arm) | items | true name in the top 10: exact % | price % | true name is the top candidate: exact % | price % | the arm's final name right: exact % | price % |", "|---|---|---|---|---|---|---|---|---|"]
    for tag, res in sets.items():
        for cap, x in res.items():
            L.append(f"| {tag} | {cap} ({x['arm']}) | {x['n_items']} | {_f(x['in_top10_exact'], 1, True)} | {_f(x['in_top10_price'], 1, True)} | {_f(x['top1_exact'], 1, True)} | {_f(x['top1_price'], 1, True)} | "
                     f"{_f(x['final_exact'], 1, True)} | {_f(x['final_price'], 1, True)} |")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------------------------------ mass error (per item, from kcal_inputs.csv)
def mass_rows(kcal: list[dict], label: str = "auto") -> dict[str, list[dict]]:
    """Scored rows of the calorie-input table by arm, sorted by (scene, gid)."""
    sel = [r for r in kcal if r["label"] == label and r["role"] == "scored"]
    return by_arm(sel)


def mass_stats(rows_by_arm: dict[str, list[dict]], B: int, exclude_suspect: bool = True) -> dict:
    """Per-item mass error: median APE (missed item = 100) and median signed error over found items, for the items whose scene has a complete truth (kcal_ok) and, by default, whose true mass is not flagged
    mass_suspect; the population is chosen once from the first arm's rows and applied to every arm (paired).  Plus the paired difference of the median APE against BASE."""
    arms = list(rows_by_arm)
    ref = rows_by_arm[arms[0]]
    keep = np.array([int(float(r["kcal_ok"])) == 1 and (not exclude_suspect or int(float(r["mass_suspect"])) == 0) and r.get("mass_ape") not in ("", None) for r in ref])
    out = {"population": "kcal_ok scenes" + (", true mass not mass_suspect" if exclude_suspect else ""), "n_items": int(keep.sum()), "arms": {}}
    sub = {a: [r for r, k in zip(v, keep) if k] for a, v in rows_by_arm.items()}
    for a, rs in sub.items():
        ape, sgn, found = _arr(rs, "mass_ape"), _arr(rs, "mass_signed"), _arr(rs, "found")
        sc = np.array([r["scene"] for r in rs], object)
        fm = found > 0
        out["arms"][a] = {"n_items": int(len(rs)), "n_scenes": int(len(set(sc.tolist()))), "median_mass_ape": FS.boot1(ape, sc, np.median, B), "median_mass_signed_found": FS.boot1(sgn[fm], sc[fm], np.median, B) if fm.any() else NAN3,
                          "median_kcal_ape": FS.boot1(_arr(rs, "kcal_ape"), sc, np.median, B)}
    if "BASE" in sub:
        sc = np.array([r["scene"] for r in sub["BASE"]], object)
        for a in sub:
            if a != "BASE":
                out["arms"][a]["paired_vs_BASE_median_mass_ape"] = FS.boot2(_arr(sub[a], "mass_ape"), _arr(sub["BASE"], "mass_ape"), sc, np.median, B)
    return out


def plate_mass_stats(scene_rows: list[dict], B: int, label: str = "auto") -> dict:
    """Per-plate MASS error (the plate analogue of the scorer's per-plate kcal error): |sum of the predicted mass of every kept item - sum of the true mass| / the true mass, on the kcal population (truth complete,
    no mass-suspect item); from kcal_scenes.csv.  Median APE and median signed error per arm, scene-clustered, and the paired difference of the median APE against BASE."""
    rows = [r for r in scene_rows if r["label"] == label and int(float(r["kcal_pop"])) == 1 and r.get("true_mass_g") not in ("", None)]
    arms = sorted({r["arm"] for r in rows})
    out: dict = {"arms": {}}
    vec = {}
    for a in arms:
        rs = sorted([r for r in rows if r["arm"] == a], key=lambda r: r["scene"])
        pm, tm = _arr(rs, "pred_mass_g_all"), _arr(rs, "true_mass_g")
        vec[a] = (100 * np.abs(pm / tm - 1), 100 * (pm / tm - 1), np.array([r["scene"] for r in rs], object))
        out["arms"][a] = {"n_scenes": len(rs), "median_plate_mass_ape": FS.boot1(vec[a][0], vec[a][2], np.median, B), "median_plate_mass_signed": FS.boot1(vec[a][1], vec[a][2], np.median, B)}
    if "BASE" in vec:
        for a in arms:
            if a != "BASE" and len(vec[a][0]) == len(vec["BASE"][0]):
                out["arms"][a]["paired_vs_BASE_median_plate_mass_ape"] = FS.boot2(vec[a][0], vec["BASE"][0], vec["BASE"][2], np.median, B)
    return out


def cross_check_kcal(kcal: list[dict], items: list[dict], label: str = "auto") -> dict:
    """The scored rows of the calorie-input table against the scorer's own item rows (rows_items.csv): volume APE / signed error, kcal APE (k_ape), name levels, found flag, names, true and predicted kcal and the true
    volume must agree row by row (the collector computes its columns separately from the scorer's)."""
    ref = {(r["arm"], r["scene"], r["gid"]): r for r in items}
    pairs = (("vol_ape", "ape"), ("vol_signed", "signed"), ("kcal_ape", "k_ape"), ("exact", "exact"), ("price", "price"), ("found", "found"), ("pred_name", "pred_name"), ("true_kcal", "true_kcal"),
             ("pred_kcal", "pred_kcal"), ("true_name", "true_name"), ("true_volume_ml", "V_g"))

    def close(a, b):
        if a in ("", None) and b in ("", None):
            return True
        if a in ("", None) or b in ("", None):
            return False
        try:
            return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(b)))
        except ValueError:
            return a == b

    bad: dict = {}
    n = 0
    for r in kcal:
        if r["label"] != label or r["role"] != "scored":
            continue
        s = ref.get((r["arm"], r["scene"], r["gid"]))
        n += 1
        if s is None:
            bad["row_not_in_scorer_rows"] = bad.get("row_not_in_scorer_rows", 0) + 1
            continue
        for a, b in pairs:
            va = s[b] if (a == "pred_kcal" and r["found"] in ("0", 0)) else r[a]            # the scorer writes 0.0 for a missed item's predicted kcal, the collector leaves it blank
            if not close(va, s[b]):
                bad[a] = bad.get(a, 0) + 1
    return {"rows_checked": n, "rows_in_scorer_rows": len(items), "mismatches": bad, "ok": n > 0 and not bad}


# ------------------------------------------------------------------------------------------------------------------------------ splits
def split_values(rows: list[dict], field: str) -> list[str]:
    return sorted({str(r.get(field)) for r in rows})


def splits(items_by_arm: dict[str, list[dict]], scenes_by_arm: dict[str, list[dict]], fields: tuple[str, ...], arms: tuple[str, ...], B: int) -> dict:
    """For every split field and value: item-level statistics of every arm and the paired difference against BASE.  The subset is chosen once from BASE's rows (the rows of every arm are aligned).  A split
    by `recipe` also gets the scene-level statistics (a scene has one recipe)."""
    base = items_by_arm["BASE"]
    out: dict = {}
    for fld in fields:
        out[fld] = {}
        for v in split_values(base, fld):
            mask = [str(r.get(fld)) == v for r in base]
            sub = {a: [r for r, m in zip(items_by_arm[a], mask) if m] for a in arms if a in items_by_arm}
            cell = {"n_items": int(sum(mask)), "arms": {a: item_stats(rs, B) for a, rs in sub.items()}, "paired_vs_BASE": {a: paired_item(sub[a], sub["BASE"], B) for a in sub if a != "BASE"}}
            if fld == "recipe":
                scs = {r["scene"] for r in sub["BASE"]}
                cell["scene_level"] = {a: scene_stats([r for r in scenes_by_arm[a] if r["scene"] in scs], B) for a in arms if a in scenes_by_arm}
            out[fld][v] = cell
    return out


# ------------------------------------------------------------------------------------------------------------------------------ formatting
def _f(t, nd=1, pct=False):
    if t is None or any(x != x for x in t):
        return "n/a"
    k = 100.0 if pct else 1.0
    return f"{k * t[0]:.{nd}f} [{k * t[1]:.{nd}f}, {k * t[2]:.{nd}f}]"


def _d(d, nd=1, pct=False):
    if not d or d.get("point") != d.get("point"):
        return "n/a"
    k = 100.0 if pct else 1.0
    return f"{k * d['point']:+.{nd}f} [{k * d['lo']:+.{nd}f}, {k * d['hi']:+.{nd}f}]"


def arms_md(S: dict, mass: dict | None, arms: tuple[str, ...], title: str, plate: dict | None = None) -> str:
    L = [f"### {title}", "", "| arm | scenes | items | median APE % | median signed % (found) | RNRI exact % | RNRI price % | name acc found exact % | name acc found price % | per-plate kcal APE % | per-plate kcal signed % | item mass APE % | item mass signed % (found) | per-plate mass APE % | per-plate mass signed % | extras / scene | crashed |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in arms:
        x = S["absolute"].get(a)
        if not x:
            continue
        ma = (mass or {}).get("arms", {}).get(a, {})
        pa = ((plate or {}).get("arms", {}) or {}).get(a, {})
        L.append(f"| {a} | {x['n_scenes']} | {x['n_items']} | {_f(x['median_ape'])} | {_f(x['median_signed_found'])} | {_f(x['rnri_exact'], 1, True)} | {_f(x['rnri_price'], 1, True)} | {_f(x['name_acc_found_exact'], 1, True)} | "
                 f"{_f(x['name_acc_found_price'], 1, True)} | {_f(x['per_plate_kcal_ape'])} | {_f(x['per_plate_kcal_signed'])} | {_f(ma.get('median_mass_ape'))} | {_f(ma.get('median_mass_signed_found'))} | {_f(pa.get('median_plate_mass_ape'))} | {_f(pa.get('median_plate_mass_signed'))} | {x['extras_per_scene']:.2f} | {x['crashed_scenes']} |")
    return "\n".join(L) + "\n"


def paired_md(S: dict, mass: dict | None, title: str, plate: dict | None = None) -> str:
    L = [f"### {title}", "", "| arm | median APE (points) | median signed (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) | item mass APE (points) | per-plate mass APE (points) |", "|---|---|---|---|---|---|---|---|"]
    for arm, cid in (("CAP", "C2"), ("SEG", "C3"), ("FROZEN1", "C1"), ("NAM8", "C9")):
        c = S["contrasts"].get(cid)
        if not c:
            continue
        ma = ((mass or {}).get("arms", {}).get(arm, {}) or {}).get("paired_vs_BASE_median_mass_ape")
        pm = (((plate or {}).get("arms", {}) or {}).get(arm, {}) or {}).get("paired_vs_BASE_median_plate_mass_ape")
        L.append(f"| {arm} | {_d(c['median_ape'])} | {_d(c['median_signed_all'])} | {_d(c['rnri_exact'], 1, True)} | {_d(c['rnri_price'], 1, True)} | {_d(c['per_plate_kcal_ape'])} | {_d(ma)} | {_d(pm)} |")
    return "\n".join(L) + "\n"


LABELS = {"family_fresh": {"True": "fresh family", "False": "seen family", "": "(not flagged)", "None": "(not flagged)"},
          "mesh_in_old_pool": {"True": "mesh from the old 51-mesh pool", "False": "new mesh (not in the old pool)", "": "(not flagged)", "None": "(not flagged)"}}


def splits_md(sp: dict, arms: tuple[str, ...]) -> str:
    L = []
    for fld, vals0 in sp.items():
        vals = {LABELS.get(fld, {}).get(v, v or "(none)"): c for v, c in vals0.items()}
        L += [f"### by {fld}", "", "| " + fld + " | items | arm | median APE % | median signed % (found) | RNRI exact % | RNRI price % | paired vs BASE: APE (points) | paired vs BASE: RNRI price (pp) |", "|---|---|---|---|---|---|---|---|---|"]
        for v, cell in vals.items():
            for a in arms:
                x = cell["arms"].get(a)
                if not x or not x.get("n_items"):
                    continue
                pv = cell["paired_vs_BASE"].get(a, {})
                L.append(f"| {v} | {x['n_items']} ({x['n_scenes']} scenes) | {a} | {_f(x['median_ape'])} | {_f(x['median_signed_found'])} | {_f(x['rnri_exact'], 1, True)} | {_f(x['rnri_price'], 1, True)} | "
                         f"{_d(pv.get('median_ape')) if pv else ''} | {_d(pv.get('rnri_price'), 1, True) if pv else ''} |")
        L.append("")
        if fld == "recipe":
            L += ["### by recipe: scene-level (per-plate kcal on the kcal population, per-scan volume)", "", "| recipe | arm | scenes (kcal pop) | per-plate kcal APE % | per-plate kcal signed % | per-scan volume APE % |", "|---|---|---|---|---|---|"]
            for v, cell in vals.items():
                for a in arms:
                    s = cell.get("scene_level", {}).get(a)
                    if s:
                        L.append(f"| {v} | {a} | {s['n_scenes']} ({s['n_scenes_kcal_pop']}) | {_f(s.get('per_plate_kcal_ape'))} | {_f(s.get('per_plate_kcal_signed'))} | {_f(s.get('per_scan_volume_ape'))} |")
            L.append("")
    return "\n".join(L) + "\n"


def dev_vs_val_md(dev: dict, val: dict, arms: tuple[str, ...]) -> str:
    L = ["| arm | set | scenes | items | median APE % | median signed % | RNRI exact % | RNRI price % | per-plate kcal APE % | per-plate kcal signed % |", "|---|---|---|---|---|---|---|---|---|---|"]
    for a in arms:
        for tag, S in (("DEV (21)", dev), ("VAL (95)", val)):
            x = S["absolute"].get(a)
            if x:
                L.append(f"| {a} | {tag} | {x['n_scenes']} | {x['n_items']} | {_f(x['median_ape'])} | {_f(x['median_signed_found'])} | {_f(x['rnri_exact'], 1, True)} | {_f(x['rnri_price'], 1, True)} | {_f(x['per_plate_kcal_ape'])} | {_f(x['per_plate_kcal_signed'])} |")
    L += ["", "Paired differences against BASE (arm minus BASE; negative APE = better; RNRI in percentage points):", "",
          "| contrast | set | median APE (points) | median signed (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |", "|---|---|---|---|---|---|---|"]
    for cid, name in (("C2", "CAP - BASE"), ("C3", "SEG - BASE"), ("C1", "FROZEN1 - BASE"), ("C9", "NAM8 - BASE"), ("C5", "FROZEN1 - SEG"), ("C4", "FROZEN1 - CAP"), ("C7", "FROZEN1 - NAM8")):
        for tag, S in (("DEV (21)", dev), ("VAL (95)", val)):
            c = S["contrasts"].get(cid)
            if c:
                L.append(f"| {name} | {tag} | {_d(c['median_ape'])} | {_d(c['median_signed_all'])} | {_d(c['rnri_exact'], 1, True)} | {_d(c['rnri_price'], 1, True)} | {_d(c['per_plate_kcal_ape'])} |")
    return "\n".join(L) + "\n"


def famm_md(F: dict, arms: tuple[str, ...] = ("BASE", "CAP", "SEG", "FROZEN1")) -> str:
    L = ["| arm | order | median APE % | median signed % | per-plate kcal APE % | per-plate kcal signed % | RNRI price % | M minus automatic: APE (points) | signed (points) | per-plate kcal APE (points) | refinement decision flips |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in arms:
        for tag, key in (("automatic", a), ("M (masks first)", a + "_M")):
            x = F["absolute"].get(key)
            if not x:
                continue
            p = F["paired_m_minus_auto"].get(a, {}) if key.endswith("_M") else {}
            fl = F.get("decisions", {}).get(a, {})
            L.append(f"| {a} | {tag} | {_f(x['median_ape'])} | {_f(x['median_signed_found'])} | {_f(x['per_plate_kcal_ape'])} | {_f(x['per_plate_kcal_signed'])} | {100 * x['rnri_price'][0]:.1f} | "
                     f"{_d(p.get('median_ape')) if p else ''} | {_d(p.get('median_signed_all')) if p else ''} | {_d(p.get('per_plate_kcal_ape')) if p else ''} | {(str(fl.get('n_flip')) + ' of ' + str(fl.get('n_scenes'))) if (p and fl) else ''} |")
    return "\n".join(L) + "\n"


def join_scene_fields(items: list[dict], scenes: list[dict], table: Path, fields: tuple[str, ...] = ("layout", "stratum")) -> None:
    """Add scene-level design fields (docs/VAL_CAPTURE.md scene_table.tsv: layout crowded / sparse, stratum mixed / duplicates / lookalike / sparse) to the item and scene rows IN PLACE; a scene missing from the
    table is an error."""
    import csv
    tab = {r["scene"]: r for r in csv.DictReader(open(table), delimiter="\t")}
    for rows in (items, scenes):
        for r in rows:
            if r["scene"] not in tab:
                raise SystemExit(f"FATAL: scene {r['scene']} is not in the scene table {table}")
            for f in fields:
                r[f] = tab[r["scene"]][f]


# ------------------------------------------------------------------------------------------------------------------------------ main
def build(rows_dir: Path, kcal_csv: Path | None, dev_dir: Path | None, famm_json: Path | None, B: int, scene_table: Path | None = None, dev_kcal_csv: Path | None = None) -> tuple[dict, str]:
    items, scenes = FS.read_csv(rows_dir / "rows_items.csv"), FS.read_csv(rows_dir / "rows_scenes.csv")
    split_fields = ("recipe", "mesh_in_old_pool", "family_fresh", "family")
    if scene_table is not None:
        join_scene_fields(items, scenes, scene_table)
        split_fields = ("recipe", "stratum", "layout", "mesh_in_old_pool", "family_fresh", "family")
    S = json.loads((rows_dir / "summary.json").read_text())
    ib = by_arm(items)
    sb = {a: sorted([r for r in scenes if r["arm"] == a], key=lambda r: r["scene"]) for a in ib}
    res: dict = {"B": B}
    mass = mass_all = plate = None
    if kcal_csv is not None and Path(kcal_csv).exists():
        kc = FS.read_csv(kcal_csv)
        mb = mass_rows(kc)
        res["kcal_inputs_vs_scorer_rows"] = cross_check_kcal(kc, items)
        res["shortlist_recall"] = {"VAL (95 scenes)": shortlist_recall(kc, B)}
        if dev_kcal_csv is not None and Path(dev_kcal_csv).exists():
            res["shortlist_recall"]["DEV (21 scenes)"] = shortlist_recall(FS.read_csv(dev_kcal_csv), B)
        mass, mass_all = mass_stats(mb, B, True), mass_stats(mb, B, False)
        res["mass"], res["mass_incl_suspect"] = mass, mass_all
        sf = Path(kcal_csv).with_name("kcal_scenes.csv")
        if sf.exists():
            plate = plate_mass_stats(FS.read_csv(sf), B)
            res["plate_mass"] = plate
    arms_present = tuple(a for a in (*MAIN_ARMS, *DIAG_ARMS) if a in ib)
    res["splits"] = splits(ib, sb, split_fields, tuple(a for a in MAIN_ARMS if a in ib), B)
    md = [arms_md(S, mass, tuple(a for a in MAIN_ARMS if a in ib), plate=plate, title=f"Arms: the five automatic arms (generator sensor iphone_v2; {S['absolute']['BASE']['n_scenes']} scenes, {S['absolute']['BASE']['n_items']} items)"),
          arms_md(S, mass, tuple(a for a in DIAG_ARMS if a in ib), "Diagnostic rows (GT masks, oracle names): not automatic arms", plate), paired_md(S, mass, "Paired differences against BASE (scene-clustered 95 % CI)", plate)]
    if mass:
        md.append(f"Mass error population: {mass['population']}; {mass['n_items']} items (the same items for every arm; a missed item counts APE 100).  With the mass-suspect items included: " +
                  "; ".join(f"{a} {_f(v['median_mass_ape'])}" for a, v in mass_all["arms"].items() if a in MAIN_ARMS) + f" ({mass_all['n_items']} items).\n")
    if "kcal_inputs_vs_scorer_rows" in res:
        c = res["kcal_inputs_vs_scorer_rows"]
        md.append(f"Consistency check: the {c['rows_checked']} scored rows of kcal_inputs.csv agree with the scorer's rows_items.csv in every compared column (volume APE and signed error, kcal APE, name levels, found flag, names, true and predicted kcal, true volume): {'OK' if c['ok'] else 'MISMATCH ' + str(c['mismatches'])}.\n")
    if res.get("shortlist_recall"):
        md.append("### The SigLIP 2 shortlist of A5 (top 10 of the 2404-name vocabulary) against the truth\n\n" + shortlist_md(res["shortlist_recall"]))
    md.append(splits_md(res["splits"], tuple(a for a in MAIN_ARMS if a in ib)))
    if dev_dir is not None and (Path(dev_dir) / "summary.json").exists():
        D = json.loads((Path(dev_dir) / "summary.json").read_text())
        md.append("### The 21-scene DEV table next to the 95-scene validation table (same arms, same scorer)\n\n" + dev_vs_val_md(D, S, arms_present))
    if famm_json is not None and Path(famm_json).exists():
        F = json.loads(Path(famm_json).read_text())
        res["famm"] = {"n_scenes": F.get("n_scenes"), "n_items": F.get("n_items")}
        md.append("### Automatic order against family M (masks first), same 95 scenes\n\n" + famm_md(F))
    return res, "\n".join(md)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["tables"])
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--kcal", type=Path, default=None)
    ap.add_argument("--dev", type=Path, default=None)
    ap.add_argument("--famm", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=FS.B_DEFAULT)
    ap.add_argument("--scene-table", type=Path, default=None, help="results/valcap/scene_table.tsv: adds the splits by layout and stratum")
    ap.add_argument("--dev-kcal", type=Path, default=None, help="results/frozen/dev/kcal_inputs.csv: the DEV line of the shortlist-recall table")
    a = ap.parse_args(argv)
    res, md = build(a.rows, a.kcal, a.dev, a.famm, a.boot, a.scene_table, a.dev_kcal)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "tables.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "tables.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
