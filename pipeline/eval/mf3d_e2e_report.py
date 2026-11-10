"""Score the MF3D end-to-end runs (eval.mf3d_e2e_run output) against the sheet / mesh ground truth.

    python3 -m eval.mf3d_e2e_report RAW GT_ROOT XLSX --out results/metafood3d/e2e

RAW = RES/raw (names/, A/, B/ per variant), GT_ROOT = e2e_scans/orbit (only <key>/gt.json is read).
Writes per_object.csv (one row per object x variant x mode) and tables.md (the tables the README quotes).
Per-stage attribution, each column adds one error source on top of the previous:
    geometry   vol_env vs mesh_vol (watertight) / sheet Volume          (A: GT masks, B adds SAM 3 + lift)
    density    mass_pipe (envelope bulk density) vs mass_orc (= vol_env x true weight / true sheet volume)
    nutrition  kcal per gram = leave-one-out median of the object's category in the sheet (the FNDDS stand-in:
               FDC is unreachable from compute nodes and data/nutrition_local.csv has 21 foods)
    naming     predicted name -> sheet category by token overlap, kcal/g and the density lookup follow the name
Numpy only (no open3d), so it runs on the Mac.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np

STOP = {"new", "and", "with", "of", "the", "sliced", "cooked", "raw", "fresh", "whole", "bowl", "a", "in"}


# Scorer fix (a): the original matcher stems 'cookies'->'cooky' but 'cookie'->'cookie', and has no synonyms.
# stem() maps both singular and plural to one form; SYN maps FNDDS-level synonyms / hyponyms of a sheet category
# to its token (hamburger = Burger, donut = Doughnut, hot dog = Frankfurter_Sandwich, spaghetti is Pasta_mixed_dishes,
# dumpling = Gyoza, macaroni and cheese = Mac). Applied to the predicted name and the category alike, so it
# only ever merges names that a nutrition table files together; unrelated foods (cupcake vs muffin, tart vs pie) stay misses.
SYN = {"donut": "doughnut", "hamburger": "burger", "cheeseburger": "burger", "frank": "frankfurter", "hotdog": "frankfurter",
       "wiener": "frankfurter", "macaroni": "mac", "spaghetti": "pasta", "noodle": "pasta", "penne": "pasta",
       "fettuccine": "pasta", "linguine": "pasta", "dumpling": "gyoza", "potsticker": "gyoza", "yoghurt": "yogurt",
       "omelette": "omelet"}
PHRASES = {"hot dog": "frankfurter", "french fries": "french fry", "mac and cheese": "mac", "hash brown": "hashbrown"}
HEADS = ("cake", "burger", "sandwich", "bread")   # 'cheesecake' is a cake: a long token ending in a head adds the head


def stem(w: str) -> str:
    if w.endswith("ies"):
        return w[:-3] + "y"
    if w.endswith("ie") and len(w) > 3:
        return w[:-2] + "y"
    if w.endswith(("ches", "shes", "oes")):
        return w[:-2]
    return w[:-1] if w.endswith("s") and not w.endswith("ss") else w


def toks(s: str) -> set[str]:
    s = s.lower().replace("(bowl)", " ")
    for k, v in PHRASES.items():
        s = s.replace(k, v)
    out = set()
    for w in re.findall(r"[a-z]+", s):
        if w in STOP or len(w) < 3:
            continue
        w = stem(w)
        w = SYN.get(w, w)
        out.add(w)
        out.update(h for h in HEADS if len(w) > len(h) + 3 and w.endswith(h))
    return out


def toks_strict(s: str) -> set[str]:      # the original matcher, kept so the baseline numbers reproduce
    out = set()
    for w in re.findall(r"[a-z]+", s.lower().replace("(bowl)", " ")):
        if w in STOP or len(w) < 3:
            continue
        w = re.sub(r"(ies)$", "y", w) if w.endswith("ies") else re.sub(r"(es|s)$", "", w) if w.endswith(("ches", "shes", "oes")) else w.rstrip("s") if w.endswith("s") and not w.endswith("ss") else w
        out.add(w)
    return out


def base(cat: str) -> str:
    return re.sub(r"\(bowl\)", "", cat).strip().lower()


def ape(est, ref):
    return 100 * abs(est - ref) / ref if est is not None and ref and np.isfinite(est) and np.isfinite(ref) and ref > 0 else None


def load_sheet(xlsx: Path) -> list[dict]:
    import openpyxl
    rows = list(openpyxl.load_workbook(xlsx, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
    return [{"cat": str(r[0]).strip(), "inst": str(r[1]).strip().lower(), "w": float(r[3]), "kcal": float(r[4])}
            for r in rows[1:] if r[0] and all(isinstance(r[k], (int, float)) for k in (3, 4)) and r[3] > 0]


class Kcal:
    """Leave-one-out kcal/g by category (bowl and non-bowl pooled by base name)."""

    def __init__(self, sheet):
        self.rows = sheet
        self.glob = float(np.median([r["kcal"] / r["w"] for r in sheet]))
        self.cats = sorted({base(r["cat"]) for r in sheet})
        self.ctok = {c: toks(c) for c in self.cats}

    def per_g(self, cat: str | None, exclude: str | None = None) -> float:
        v = [r["kcal"] / r["w"] for r in self.rows if base(r["cat"]) == cat and r["inst"] != exclude]
        return float(np.median(v)) if v else self.glob

    def category_of(self, name: str) -> str | None:
        t = toks(name)
        best, bs = None, 0.0
        for c, ct in self.ctok.items():
            s = len(t & ct) / max(len(t | ct), 1)
            if s > bs:
                best, bs = c, s
        return best


def run_row(mode, variant, key, gt, raw, names, kc: Kcal) -> dict:
    row = {"key": key, "category": gt["category"], "food_type": gt["food_type"], "bowl": gt["bowl"], "variant": variant,
           "mode": mode, "weight_g": gt["weight_g"], "vol_sheet_ml": gt["vol_gt"], "mesh_vol_ml": gt["mesh_vol"],
           "kcal_gt": gt["kcal"], "error": raw.get("error", "")}
    res = raw.get("result")
    if not res or not res["items"]:
        row["error"] = row["error"] or "no items"
        return row
    # same rule as foodscan.run_meal.sam_miss: volume <= 0 (or envelope < 10 % of footprint x height) on every item is a
    # detection failure (the mask misses the object's top), never a 0 g answer
    items = [i for i in res["items"] if i["volume_envelope_ml"] > 0]
    if not items:
        row["error"] = row["error"] or "volume<=0"
        return row
    if not any(i["volume_envelope_ml"] >= 0.1 * i["footprint_cm2"] * i["height_mm"] / 10 for i in items):
        row["error"] = row["error"] or "implausible volume"
        return row
    top = max(items, key=lambda i: i["volume_envelope_ml"])
    vol = sum(i["volume_envelope_ml"] for i in items)
    vs = sum(i["volume_solid_est_ml"] for i in items)
    mass = sum(i.get("mass_g") or 0.0 for i in items)
    cat = base(gt["category"])
    pred_cat = kc.category_of(top["name"]) if mode == "B" else cat
    o_pg = kc.per_g(cat, gt["inst"].lower())
    mass_orc = vol * gt["weight_g"] / gt["vol_gt"]
    row.update(n_items=len(items), pred_name=top["name"], pred_names="|".join(i["name"] for i in items),
               vol_env_ml=vol, vol_solid_ml=vs, mass_pipe_g=mass, mass_orc_g=mass_orc, density_pipe=top.get("density_used_g_ml"),
               density_true=gt["weight_g"] / gt["vol_gt"], density_source=top.get("density_source"), kind=top.get("kind"),
               ape_vol_mesh=ape(vol, gt["mesh_vol"]), ape_vol_sheet=ape(vol, gt["vol_gt"]), ape_vols_sheet=ape(vs, gt["vol_gt"]),
               bias_vol_sheet=100 * (vol - gt["vol_gt"]) / gt["vol_gt"],
               ape_mass_pipe=ape(mass, gt["weight_g"]), ape_mass_orc=ape(mass_orc, gt["weight_g"]),
               ape_kcal_oraclename=ape(mass * o_pg, gt["kcal"]),
               ape_kcal_predname=ape(mass * kc.per_g(pred_cat, gt["inst"].lower()), gt["kcal"]),
               ape_kcal_orcmass=ape(mass_orc * o_pg, gt["kcal"]),          # perfect-ish geometry+density, category kcal/g
               ape_kcal_floor=ape(gt["weight_g"] * o_pg, gt["kcal"]))     # nutrition only: true weight x category kcal/g
    if mode == "B":
        pt, ct, ft = toks(top["name"]), toks(cat), toks(gt["food_type"])
        anyt = set().union(*[toks(i["name"]) for i in items])
        spt, sct, sft = toks_strict(top["name"]), toks_strict(cat), toks_strict(gt["food_type"])
        sany = set().union(*[toks_strict(i["name"]) for i in items])
        row.update(name_match=bool(spt & (sct | sft)), name_match_any=bool(sany & (sct | sft)),   # strict = baseline definition
                   name_match_syn=bool(pt & (ct | ft)), name_match_any_syn=bool(anyt & (ct | ft)),
                   name_empty=top["name"].strip().lower() in ("food", ""), name_exact=bool(spt == sct), pred_category=pred_cat or "", pred_cat_ok=pred_cat == cat,
                   vlm_names="|".join(names or []), mask_iou=raw.get("mask_iou_mean"), mask_iou_pooled=raw.get("mask_iou_pooled"))
    return row


def stat(rows, col):
    v = np.array([r[col] for r in rows if r.get(col) is not None and np.isfinite(r[col])], float)
    return (len(v), float(np.median(v)), float(v.mean())) if len(v) else (0, np.nan, np.nan)


def fmt(rows, cols) -> str:
    out = []
    for c in cols:
        n, med, mean = stat(rows, c)
        out.append(f"{med:.1f} / {mean:.1f}" if n else "-")
    return " | ".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("raw", type=Path)
    ap.add_argument("gt_root", type=Path)
    ap.add_argument("xlsx", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    kc = Kcal(load_sheet(args.xlsx))
    rows, nfail = [], {}
    for mode in ("A", "B"):
        for f in sorted((args.raw / mode).glob("*/*.json")):
            raw = json.loads(f.read_text())
            key, variant = raw["key"], raw["variant"]
            gt = json.loads((args.gt_root / key / "gt.json").read_text())
            nf = args.raw / "names" / variant / f"{key}.json"
            names = json.loads(nf.read_text()).get("names") if nf.exists() else None
            rows.append(run_row(mode, variant, key, gt, raw, names, kc))
    args.out.mkdir(parents=True, exist_ok=True)
    cols = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 999)
    with open(args.out / "per_object.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(rows)
    ok = [r for r in rows if not r["error"]]
    md = [f"runs: {len(rows)} ({len(ok)} ok); errors: " + str({k: sum(1 for r in rows if r['error'] == k) for k in {r['error'] for r in rows if r['error']}})]
    metrics = ["ape_vol_mesh", "ape_vol_sheet", "ape_vols_sheet", "ape_mass_orc", "ape_mass_pipe", "ape_kcal_oraclename",
               "ape_kcal_predname", "ape_kcal_floor"]
    head = "| group | n ok / runs | " + " | ".join(m[4:] for m in metrics) + " |\n|" + "---|" * (len(metrics) + 2)
    md += ["", "median / mean APE (%), n = objects with the metric defined (vol_mesh only watertight meshes)", "", head]
    for mode in ("A", "B"):
        for variant in ("orbit", "top1"):
            for bowl, bn in ((False, "non-bowl"), (True, "bowl"), (None, "all")):
                g = [r for r in rows if r["mode"] == mode and r["variant"] == variant and (bowl is None or r["bowl"] == bowl)]
                if not g:
                    continue
                go = [r for r in g if not r["error"]]
                md.append(f"| {mode} {variant} {bn} | {len(go)}/{len(g)} | {fmt(go, metrics)} |")
    md += ["", "B only: naming and masks (strict = baseline matcher; syn = stem fix + synonyms; empty = pipeline name was 'food'; "
           "non-empty = match rate among runs with a real name)", "",
           "| group | n ok | strict match | syn match | any prompt (syn) | exact | empty names | syn match, non-empty | mean mask IoU | pooled IoU |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for variant in ("orbit", "top1"):
        for bowl, bn in ((False, "non-bowl"), (True, "bowl"), (None, "all")):
            g = [r for r in ok if r["mode"] == "B" and r["variant"] == variant and (bowl is None or r["bowl"] == bowl)]
            if g:
                m = lambda c, g=g: 100 * np.mean([r[c] for r in g])  # noqa: E731
                ne = [r for r in g if not r["name_empty"]]
                md.append(f"| {variant} {bn} | {len(g)} | {m('name_match'):.0f}% | {m('name_match_syn'):.0f}% | {m('name_match_any_syn'):.0f}% | "
                          f"{m('name_exact'):.0f}% | {m('name_empty'):.0f}% | "
                          f"{100 * np.mean([r['name_match_syn'] for r in ne]) if ne else float('nan'):.0f}% (n={len(ne)}) | "
                          f"{stat(g, 'mask_iou')[2]:.2f} | {stat(g, 'mask_iou_pooled')[2]:.2f} |")
    md += ["", "failures (runs without a usable answer), B", "", "| variant | runs | ok | no items | volume<=0 | implausible volume | other error |", "|---|---|---|---|---|---|---|"]
    for variant in ("orbit", "top1"):
        g = [r for r in rows if r["mode"] == "B" and r["variant"] == variant]
        c = lambda e, g=g: sum(1 for r in g if r["error"] == e)  # noqa: E731
        md.append(f"| {variant} | {len(g)} | {sum(1 for r in g if not r['error'])} | {c('no items')} | {c('volume<=0')} | {c('implausible volume')} | "
                  f"{sum(1 for r in g if r['error'] not in ('', 'no items', 'volume<=0', 'implausible volume'))} |")
    (args.out / "tables.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
