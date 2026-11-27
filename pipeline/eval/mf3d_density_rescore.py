"""Re-score the MF3D end-to-end A/B runs with the CURRENT foodscan.density_table / nutrition code (no GPU, numpy only).

    python3 -m eval.mf3d_density_rescore [--out results/metafood3d/e2e/runs/density_20261109] [--check]

Volumes (volume_envelope_ml, footprint, height) and names come from the saved raw outputs; mass is recomputed with
`estimate_mass` (so table rows, kind rules and BULK_KIND_SCALE are the current ones), kcal with the bundled offline
FNDDS table: oracle name (sheet category) and predicted name (VLM -> SAM item names) -> `fndds_per100g`, plus the
sheet's own FNDDS code (`fndds_by_code`) as the "perfect mapping" bound.
--check: recompute with the code as committed and assert it reproduces per_object.csv mass_pipe_g (harness sanity).
Calibration (BULK_KIND_SCALE) is evaluated category-disjoint: leave-one-category-out, only held-out numbers are reported.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from foodscan import density_table as dt
from foodscan.nutrition import fndds_by_code, fndds_per100g

E2E = Path(__file__).resolve().parents[2] / "results" / "metafood3d" / "e2e"
GENERIC = {"food", "item", "dish", "meal"}


def ape(est, ref):
    return 100 * abs(est - ref) / ref if est is not None and ref and ref > 0 and np.isfinite(est) else None


def base(cat: str) -> str:
    return re.sub(r"\(bowl\)", "", cat).strip().lower()


def load_runs(modes=("A", "B"), variants=("orbit", "top1")) -> list[dict]:
    base_rows = {(r["key"], r["variant"], r["mode"]): r for r in csv.DictReader(open(E2E / "per_object.csv"))}
    runs = []
    for mode in modes:
        for variant in variants:
            for f in sorted((E2E / "raw" / mode / variant).glob("*.json")):
                raw = json.loads(f.read_text())
                b = base_rows[(raw["key"], variant, mode)]
                if b["bowl"] != "False" or b["error"] or not raw.get("result") or not raw["result"]["items"]:
                    continue
                gt = json.loads((E2E / "gt" / raw["key"] / "gt.json").read_text())
                items = [i for i in raw["result"]["items"] if i["volume_envelope_ml"] > 0] or raw["result"]["items"]
                runs.append(dict(key=raw["key"], mode=mode, variant=variant, category=gt["category"], cat=base(gt["category"]),
                                 gt=gt, items=items, base=b))
    return runs


@contextmanager
def scales(s: dict | None):
    old = dict(dt.BULK_KIND_SCALE)
    if s is not None:
        dt.BULK_KIND_SCALE.clear()
        dt.BULK_KIND_SCALE.update(s)
    try:
        yield
    finally:
        dt.BULK_KIND_SCALE.clear()
        dt.BULK_KIND_SCALE.update(old)


def item_mass(it: dict) -> dict:
    return dt.estimate_mass(it["name"], None, it["volume_envelope_ml"], it.get("footprint_cm2"), it.get("height_mm"))


def kcal_pg(name: str):
    if name.lower().strip() in GENERIC:
        return None
    m = fndds_per100g(name)
    return m["kcal"] / 100 if m else None


def score(run: dict) -> dict:
    gt, items = run["gt"], run["items"]
    ms = [item_mass(i) for i in items]
    mass = sum(m["mass_g"] for m in ms)
    top = max(range(len(items)), key=lambda k: items[k]["volume_envelope_ml"])
    o_name = run["cat"].replace("_", " ")
    o_pg = kcal_pg(o_name)
    code = fndds_by_code(gt["fndds"])
    pred_k = [kcal_pg(i["name"]) for i in items]
    kcal_pred = sum(m["mass_g"] * k for m, k in zip(ms, pred_k) if k is not None) if all(k is not None for k in pred_k) else None
    d_used = ms[top]["density_used_g_ml"]
    d_true = gt["weight_g"] / gt["vol_gt"]
    row = dict(key=run["key"], mode=run["mode"], variant=run["variant"], category=run["category"], cat=run["cat"], kind=ms[top]["kind"],
               pred_name=items[top]["name"], weight_g=gt["weight_g"], kcal_gt=gt["kcal"], mass_new=mass,
               mass_old=float(run["base"]["mass_pipe_g"]), d_used=d_used, d_true=d_true,
               ape_dens=ape(d_used, d_true), ape_dens_old=ape(float(run["base"]["density_pipe"]), d_true), kind_old=run["base"]["kind"], ape_mass_old=float(run["base"]["ape_mass_pipe"]), ape_mass_new=ape(mass, gt["weight_g"]),
               ape_kcal_oracle=ape(mass * o_pg, gt["kcal"]) if o_pg else None,
               ape_kcal_pred=ape(kcal_pred, gt["kcal"]) if kcal_pred is not None else None,
               ape_kcal_gtcode=ape(mass * code["kcal"] / 100, gt["kcal"]) if code else None,
               ape_kcal_floor=ape(gt["weight_g"] * o_pg, gt["kcal"]) if o_pg else None,
               ape_kcal_old_oracle=float(run["base"]["ape_kcal_oraclename"]) if run["base"]["ape_kcal_oraclename"] else None,
               ape_kcal_old_pred=float(run["base"]["ape_kcal_predname"]) if run["base"].get("ape_kcal_predname") else None)
    m_o = fndds_per100g(o_name)
    row["code_exact"] = bool(m_o and int(m_o["food_code"]) == int(gt["fndds"]))
    row["code_oracle_kcal_ok"] = bool(m_o and code and abs(m_o["kcal"] / code["kcal"] - 1) < 0.25)
    if run["mode"] == "B" and items[top]["name"].lower() not in GENERIC:
        m_p = fndds_per100g(items[top]["name"])
        row["code_pred_exact"] = bool(m_p and int(m_p["food_code"]) == int(gt["fndds"]))
        row["code_pred_kcal_ok"] = bool(m_p and code and abs(m_p["kcal"] / code["kcal"] - 1) < 0.25)
    return row


def stat(rows, col):
    v = np.array([r[col] for r in rows if r.get(col) is not None and np.isfinite(r[col])], float)
    return f"{np.median(v):.1f} / {v.mean():.1f} (n={len(v)})" if len(v) else "-"


def noise_flags(rows_a: list[dict]) -> set[str]:
    """Sheet-noise objects (same rule as mf3d_density_audit): d_true outside [0.2, 1.6] or >50 % off its category median (n>=3)."""
    cat = defaultdict(list)
    for r in rows_a:
        cat[r["cat"]].append(r["d_true"])
    return {r["key"] for r in rows_a if not 0.2 <= r["d_true"] <= 1.6
            or (len(cat[r["cat"]]) >= 3 and abs(r["d_true"] / np.median(cat[r["cat"]]) - 1) > 0.5)}


def fit_scales(rows_a: list[dict], noisy: set[str], kinds=("pile", "solid"), min_cats=6) -> dict:
    """Per-kind multiplier: median over categories of the category-median d_true / d_used (unscaled), noisy objects dropped."""
    out = {}
    for k in kinds:
        c = defaultdict(list)
        for r in rows_a:
            if r["kind"] == k and r["key"] not in noisy:
                c[r["cat"]].append(r["d_true"] / (r["d_used"] / dt.BULK_KIND_SCALE.get(k, 1.0)))
        if len(c) >= min_cats:
            out[k] = round(float(np.median([np.median(v) for v in c.values()])), 2)
    return out


def loco_cv(runs: list[dict], kinds=("pile", "solid")) -> tuple[list[dict], dict]:
    """Leave-one-category-out: scale fitted on A-orbit objects of all OTHER categories, applied to the held-out category's runs."""
    with scales({}):
        a_rows = [score(r) for r in runs if r["mode"] == "A" and r["variant"] == "orbit"]
    noisy = noise_flags(a_rows)
    cats = sorted({r["cat"] for r in runs})
    out = []
    for c in cats:
        sc = fit_scales([r for r in a_rows if r["cat"] != c], noisy, kinds)
        with scales(sc):
            out += [score(r) for r in runs if r["cat"] == c]
    with scales({}):
        full = fit_scales(a_rows, noisy, kinds)
    return out, full


def table(rows_by_label: dict[str, list[dict]], cols: list[str], title: str, noisy: set[str] | None = None) -> list[str]:
    md = [f"### {title}", "", "| run | n | " + " | ".join(cols) + " |", "|---|---|" + "---|" * len(cols)]
    for label, rows in rows_by_label.items():
        if noisy is not None:
            rows = [r for r in rows if r["key"] not in noisy]
        md.append(f"| {label} | {len(rows)} | " + " | ".join(stat(rows, c) for c in cols) + " |")
    return md + [""]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=E2E / "runs" / "density_20261109")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--kinds", default="solid", help="kinds to calibrate with BULK_KIND_SCALE (LOCO-CV)")
    a = ap.parse_args()
    runs = load_runs()
    if a.check:
        with scales({}):
            bad = [(r["key"], r["variant"], r["mode"]) for r in runs
                   if abs(sum(item_mass(i)["mass_g"] for i in r["items"]) - float(r["base"]["mass_pipe_g"])) > 1e-6 * max(1.0, float(r["base"]["mass_pipe_g"]))]
        print(f"reproduction check: {len(runs) - len(bad)}/{len(runs)} runs reproduce per_object.csv mass_pipe_g", bad[:5])
        return
    kinds = tuple(k for k in a.kinds.split(",") if k)
    a.out.mkdir(parents=True, exist_ok=True)
    with scales({}):
        nocal = [score(r) for r in runs]                      # current table/kind rules, no BULK_KIND_SCALE
    cv, full = loco_cv(runs, kinds)                           # held-out scale per category
    key = lambda r: (r["key"], r["variant"], r["mode"])  # noqa: E731
    a_orb = [r for r in nocal if r["mode"] == "A" and r["variant"] == "orbit"]
    noisy = noise_flags(a_orb)
    cols_m = ["ape_mass_old", "ape_mass_new"]
    groups = {f"{m} {v}": [r for r in rows if r["mode"] == m and r["variant"] == v]
              for rows in [nocal] for m in "AB" for v in ("orbit", "top1")}
    groups_cv = {f"{m} {v}": [r for r in cv if r["mode"] == m and r["variant"] == v] for m in "AB" for v in ("orbit", "top1")}
    md = [f"# MF3D density / kcal re-score ({len(runs)} runs, non-bowl, median / mean APE %)", "",
          f"Sheet-noise flagged objects (rule in mf3d_density_audit): {len(noisy)} of {len(a_orb)}. Calibrated kinds: {list(kinds)}; "
          f"scale fitted on all categories (the value shipped in density_table.BULK_KIND_SCALE if it is set there): {full}.", ""]
    md += table(groups, ["ape_mass_old", "ape_mass_new"], "Mass: baseline (per_object.csv) vs current code, NO calibration scale (bug fixes only; in-sample)")
    md += table(groups_cv, ["ape_mass_old", "ape_mass_new"], "Mass: baseline vs bug fixes + LOO-category scale (held-out for the scale)")
    md += table(groups_cv, ["ape_mass_old", "ape_mass_new"], "Same, sheet-noise objects dropped", noisy)
    ao = {"A orbit (oracle name): density APE, oracle volume": [r for r in nocal if r["mode"] == "A" and r["variant"] == "orbit"],
          "A orbit + held-out scale": groups_cv["A orbit"]}
    md += table(ao, ["ape_dens"], "Oracle-volume floor (true volume x chosen density = density APE)")
    md += table(ao, ["ape_dens"], "Oracle-volume floor, noise dropped", noisy)
    md += table(groups_cv, ["ape_kcal_old_oracle", "ape_kcal_oracle", "ape_kcal_gtcode", "ape_kcal_floor"],
                "kcal, oracle name: sheet-stand-in (old) vs real offline FNDDS by name; by the sheet's own FNDDS code; floor = true weight x FNDDS(name)")
    md += table({k: v for k, v in groups_cv.items() if k.startswith("B")}, ["ape_kcal_old_pred", "ape_kcal_pred"],
                "kcal, predicted names: stand-in (old) vs offline FNDDS (rows with a non-generic name only)")
    kd = {}
    for k in sorted({r["kind_old"] for r in a_orb}):
        kd[f"{k} (n={sum(r['kind_old'] == k for r in a_orb)})"] = [r for r in groups_cv["A orbit"] if r["kind_old"] == k]
    md += table(kd, ["ape_dens_old", "ape_dens"], "A orbit oracle-volume density APE by baseline kind: baseline vs fixes + held-out scale")
    # FNDDS code match
    one = {r["key"]: r for r in nocal if r["mode"] == "A" and r["variant"] == "orbit"}
    bo = [r for r in nocal if r["mode"] == "B" and r["variant"] == "orbit" and "code_pred_exact" in r]
    md += ["### FNDDS name -> code match (object level, non-bowl)", "",
           f"- oracle name (sheet category): exact food code {100*np.mean([r['code_exact'] for r in one.values()]):.0f} %, "
           f"kcal/100 g within 25 % of the sheet's code {100*np.mean([r['code_oracle_kcal_ok'] for r in one.values()]):.0f} % (n={len(one)})",
           f"- predicted name (B orbit, VLM+SAM item name, non-generic): exact code {100*np.mean([r['code_pred_exact'] for r in bo]):.0f} %, "
           f"kcal within 25 % {100*np.mean([r['code_pred_kcal_ok'] for r in bo]):.0f} % (n={len(bo)}); "
           f"{sum(r['mode']=='B' and r['variant']=='orbit' for r in nocal) - len(bo)} B-orbit runs had a generic name ('food') and get no kcal", ""]
    (a.out / "tables.md").write_text("\n".join(md) + "\n")
    cols = list(cv[0])
    with open(a.out / "per_object_after.csv", "w", newline="") as f:
        w = csv.DictWriter(f, sorted({k for r in cv for k in r}, key=lambda c: cols.index(c) if c in cols else 99))
        w.writeheader()
        w.writerows(cv)
    print("\n".join(md))


if __name__ == "__main__":
    main()
