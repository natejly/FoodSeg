"""Tables for the SAM 3D x carve fusion on the plated synthetic scenes v3 (val+test, 142 items) / v4 (175 items). numpy only, runs locally on pulled rows.

    python -m eval.s3dfuse_synth_report --rows OUT_DIR --out REPORT_DIR --rule median --tol 0 --deep inf [--fallback r2|r3] [--no-boot]
    python -m eval.s3dfuse_synth_report --rows OUT_DIR --out REPORT_DIR --sweep           # v3 only: median APE of every (rule, tol, deep); for selection, never v4

OUT_DIR holds v3/ and v4/ with the per-item JSON of eval.s3dfuse_synth. Item set and GT flags: results/error_budget/synth/items.csv (gt = solid GT, shipped definition).
Rungs (eval.synthstack_report): R2 shell model, R3 = R2 + gated amodal add, R4 = R3 with topping-kind items replaced by the sauce thin layer a_obs x 0.8189 cm.
Fused (replaces the amodal-fill rung) = ivr["<rule>:<tol>_<deep>"] (the fused carve volume through item_volume_result); items without it (gate off, no SAM mesh, no row)
take --fallback (r2: the shell-only carve / plane-closing estimate; r3: the amodal-filled R3). R4' = fused with the same sauce replacement.
Bootstrap: paired, over SCENES (10000, seed 0), sam3d_fuse.stats.boot_delta (median APE difference, negative = first better).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from sam3d_fuse.stats import ape, boot_delta, signed  # noqa: E402

ROOT = HERE.parents[1]
ITEMS = ROOT / "results/error_budget/synth/items.csv"
STORED = ROOT / "results/error_budget/synth_stack/rows"
RULES = ("median", "vote")
TOLS = (-1.0, 0.0, 1.0, 2.0)          # = sam3d_fuse.analyze.TOLS / DEEPS (copied so the report needs no trimesh)
DEEPS = (None, 12.0, 20.0)


def ckey(tol, deep) -> str:
    return f"t{float(tol):g}_d{'inf' if deep in (None, 'inf') else format(float(deep), 'g')}"


def load_items() -> dict:
    return {(r["scene"], int(r["id"])): r for r in csv.DictReader(open(ITEMS))}


def load_rows(rows: Path, ds: str) -> dict:
    out = {}
    for p in sorted((rows / ds).glob("*.json")):
        if p.name.endswith(".error.json"):
            continue
        r = json.loads(p.read_text())
        if "error" not in r:
            out[(r["scene"], int(r["id"]))] = r
    return out


def build(rows: Path, ds: str, rule: str, combo: str, fallback: str, items: dict) -> tuple[dict, list]:
    """Per-item arrays of dataset ds (items.csv order); returns (columns, missing keys)."""
    R = load_rows(rows, ds)
    cols = {k: [] for k in ("scene", "id", "name", "source", "kind", "stacked", "soft", "leaf", "topping", "unb", "hid", "gt", "n_sam", "oracle",
                            "carve_used", "R2", "R3", "R4", "F", "R4p", "shell_only", "oracle_fused", "harmonic", "sam_full", "check_err", "src_fused")}
    miss = []
    for k, it in items.items():
        if it["ds"] != ds:
            continue
        r = R.get(k)
        if r is None:
            miss.append(k)
            continue
        s = r["stored"]
        iv = r.get("ivr") or {}
        key = f"{rule}:{combo}"
        fused = iv.get(key)
        src = "fused"
        if fused is None:
            fused, src = (s["r3"] if fallback == "r3" else s["r2"]), f"fallback_{fallback}"
        top = bool(r.get("topping")) and s.get("layer") is not None
        cols["scene"].append(k[0]); cols["id"].append(k[1]); cols["name"].append(it["name"]); cols["source"].append(it["source"])
        cols["kind"].append(r.get("kind")); cols["stacked"].append(it["stacked"] == "True"); cols["soft"].append(it["soft"] == "True")
        cols["leaf"].append(it["leaf"] == "True"); cols["topping"].append(bool(r.get("topping")))
        cols["unb"].append(float(it["under_nbr_frac"])); cols["hid"].append(float(it["thick_hid_frac"])); cols["gt"].append(float(it["gt"]))
        cols["n_sam"].append(int(r.get("n_sam") or 0)); cols["oracle"].append(bool(r.get("oracle_used"))); cols["carve_used"].append(bool(r.get("carve_used")))
        cols["R2"].append(s["r2"]); cols["R3"].append(s["r3"]); cols["R4"].append(s["r4"]); cols["F"].append(fused)
        cols["R4p"].append(s["layer"] if top else fused)
        cols["shell_only"].append(iv.get("shell_only", np.nan)); cols["harmonic"].append(iv.get("harmonic", np.nan))
        cols["sam_full"].append(iv.get("sam_full", np.nan))
        cols["oracle_fused"].append(iv.get(f"oracle:{combo}", np.nan)); cols["src_fused"].append(src)
        cm, sm = r.get("check_model_ml"), s.get("ship_model_ml")
        cols["check_err"].append(np.nan if cm is None or sm is None else abs(cm / sm - 1) * 100)
    d = {k: np.array(v) for k, v in cols.items()}
    return d, miss


def stat_cells(est, gt) -> list[str]:
    a, s = ape(est, gt), signed(est, gt)
    return [f"{np.median(a):.1f}", f"{np.median(s):+.1f}", f"{np.mean(s):+.1f}", f"{np.mean(a):.1f}", f"{np.percentile(a, 90):.1f}",
            f"{100 * np.mean(a < 5):.0f} / {100 * np.mean(a < 10):.0f} / {100 * np.mean(a < 20):.0f}"]


def dcell(a, b, gt, groups, boot) -> str:
    if not boot:
        return f"{np.median(ape(a, gt)) - np.median(ape(b, gt)):+.1f}"
    d, lo, hi = boot_delta(a, b, gt, groups)
    return f"{d:+.1f} [{lo:+.1f}, {hi:+.1f}]"


def md(rows_) -> list[str]:
    return ["| " + " | ".join(r) + " |" for r in rows_]


def tables(d: dict, miss: list, name: str, boot: bool) -> list[str]:
    gt, sc = d["gt"], d["scene"]
    L = [f"## {name}: n = {len(gt)} items ({len(np.unique(sc))} scenes), missing rows {len(miss)}", "",
         f"fused values taken from the variant: {int((d['src_fused'] == 'fused').sum())}; fallback: {int((d['src_fused'] != 'fused').sum())} "
         f"(gate off {int((~d['carve_used']).sum())}, no SAM mesh {int(((d['n_sam'] == 0) & d['carve_used']).sum())}); oracle available for {int(d['oracle'].sum())} items.", ""]
    hdr = ["rung", "n", "median APE", "median signed", "mean signed (bias)", "mean APE", "p90", "< 5 / 10 / 20 %"]
    rungs = [("R2 shell model", "R2"), ("R3 + amodal add (stored)", "R3"), ("fused (replaces R3)", "F"), ("R4 + sauce (stored)", "R4"), ("R4' fused + sauce", "R4p")]
    L += md([hdr, ["---"] * len(hdr)] + [[n, str(len(gt))] + stat_cells(d[k], gt) for n, k in rungs]) + [""]
    pairs = [("fused vs R3", "F", "R3"), ("fused vs R2", "F", "R2"), ("R4' vs R4", "R4p", "R4"), ("R4' vs R3", "R4p", "R3")]
    L += ["Paired scene-bootstrap change in median APE (pp, negative = first better), 95 % CI:", ""]
    L += md([["comparison", "delta [CI]", "items worse / better (> 0.5 pp)"], ["---"] * 3] +
            [[n, dcell(d[a], d[b], gt, sc, boot), f"{int((ape(d[a], gt) > ape(d[b], gt) + 0.5).sum())} / {int((ape(d[a], gt) < ape(d[b], gt) - 0.5).sum())}"] for n, a, b in pairs]) + [""]
    leaf = d["leaf"]
    subsets = [("all", np.ones(len(gt), bool)), ("isolated", ~d["stacked"]), ("stacked", d["stacked"]), ("rigid (nv3d)", ~d["soft"]), ("soft", d["soft"]),
               ("leafy greens", leaf), ("draped (>= 50 % of column is a neighbour)", ~leaf & (d["unb"] >= 0.5)),
               ("buried (>= 25 % of solid hidden)", ~leaf & (d["unb"] < 0.5) & (d["hid"] >= 0.25)),
               ("rest (neither draped nor buried)", ~leaf & (d["unb"] < 0.5) & (d["hid"] < 0.25))]
    subsets += [(f"kind {k}", d["kind"] == k) for k in sorted(set(d["kind"].tolist()))]
    subsets += [("with SAM mesh", d["n_sam"] > 0), ("with SAM mesh and stacked", (d["n_sam"] > 0) & d["stacked"])]
    hdr = ["subset", "n", "median APE R2", "R3", "fused", "R4", "R4'", "signed R3", "signed fused", "fused - R3 [CI]", "fused - R2 [CI]"]
    rr = [hdr, ["---"] * len(hdr)]
    for n, m in subsets:
        if m.sum() < 3:
            continue
        med = lambda k: f"{np.median(ape(d[k][m], gt[m])):.1f}"  # noqa: E731
        sg = lambda k: f"{np.median(signed(d[k][m], gt[m])):+.1f}"  # noqa: E731
        rr.append([n, str(int(m.sum())), med("R2"), med("R3"), med("F"), med("R4"), med("R4p"), sg("R3"), sg("F"),
                   dcell(d["F"][m], d["R3"][m], gt[m], sc[m], boot and m.sum() >= 8), dcell(d["F"][m], d["R2"][m], gt[m], sc[m], boot and m.sum() >= 8)])
    L += ["Per subset (median APE %, signed median %, deltas in pp):", ""] + md(rr) + [""]
    return L


def hidden_table(rowsd: dict, name: str, combo: str) -> list[str]:
    """Hidden (unobservable-zone) volume error as % of V_GT on items with an oracle: shell-only (U kept whole), SAM prior registered on the carve, SAM prior with the
    oracle registration; plus the total-volume signed errors of shell-only / fused (median over views) / oracle fusion."""
    z = {k: [] for k in ("gt_unobs", "shell", "sam", "sam_orac", "tot_shell", "tot_fused", "tot_oracle", "tot_harm")}
    for r in rowsd.values():
        if not r.get("oracle_used") or not r.get("views") or "oracle" not in r or r.get("gt_ml") in (None, 0):
            continue
        dg = [v["diag"] for v in r["views"] if "diag" in v]
        if not dg:
            continue
        g = r["gt_ml"]
        u_ml = r["unobs_frac"] * r["n_surv"] * r["vox_mm"] ** 3 * 1e-3
        gtu = dg[0]["zones_full"]["gt_unobs"]
        z["gt_unobs"].append(gtu * 100)
        z["shell"].append((u_ml / g - gtu) * 100)
        z["sam"].append(float(np.mean([x["zones_full"]["unobs"] for x in dg])) * 100)
        z["sam_orac"].append(float(np.mean([x["zones_orac"]["unobs"] for x in dg])) * 100)
        iv = r["ivr"]
        z["tot_shell"].append((iv["shell_only"] / g - 1) * 100)
        z["tot_fused"].append((iv.get(f"median:{combo}", np.nan) / g - 1) * 100)
        z["tot_oracle"].append((iv.get(f"oracle:{combo}", np.nan) / g - 1) * 100)
        z["tot_harm"].append((iv["harmonic"] / g - 1) * 100)
    if not z["gt_unobs"]:
        return [f"## Hidden region, {name}: no items with an oracle", ""]
    a = {k: np.array(v) for k, v in z.items()}
    f = lambda x: f"{np.nanmedian(x):+.1f} (|.| {np.nanmedian(np.abs(x)):.1f})"  # noqa: E731
    L = [f"## Hidden-region comparison, {name}: {len(a['gt_unobs'])} items with oracle (% of V_GT, median over items; (|.|) median absolute)", "",
         f"GT volume inside the unobservable zone U: median {np.median(a['gt_unobs']):.1f} % of V_GT.", ""]
    L += md([["estimator", "error in U zone", "total volume error"], ["---"] * 3,
             ["shell-only (carve keeps all of U)", f(a["shell"]), f(a["tot_shell"])],
             ["fused, SAM prior registered on the carve (median over views)", f(a["sam"]), f(a["tot_fused"])],
             ["SAM prior with oracle registration (zone error only)", f(a["sam_orac"]), "n/a"],
             ["oracle fusion (GT mesh as prior)", "~0 by construction", f(a["tot_oracle"])],
             ["harmonic closure (no object prior)", "n/a", f(a["tot_harm"])]]) + [""]
    return L


def sweep(rows: Path, items: dict, fallback: str) -> list[str]:
    """v3 only: median APE of the fused estimate for each (rule, tol, deep); selection must use dev data, never v4."""
    out = ["## Sweep on v3 val+test (median APE %, signed median %, delta vs R3 pp); R3 and R2 for reference", ""]
    hdr = ["rule", "tol mm", "deep mm", "median APE", "median signed", "mean APE", "fused - R3"]
    rr = [hdr, ["---"] * len(hdr)]
    d0, _ = build(rows, "v3", "median", ckey(0, None), fallback, items)
    gt = d0["gt"]
    rr.append(["R3 (stored)", "", "", f"{np.median(ape(d0['R3'], gt)):.1f}", f"{np.median(signed(d0['R3'], gt)):+.1f}", f"{np.mean(ape(d0['R3'], gt)):.1f}", ""])
    rr.append(["R2 (stored)", "", "", f"{np.median(ape(d0['R2'], gt)):.1f}", f"{np.median(signed(d0['R2'], gt)):+.1f}", f"{np.mean(ape(d0['R2'], gt)):.1f}", ""])
    for rule in RULES:
        for t in TOLS:
            for dp in DEEPS:
                d, _ = build(rows, "v3", rule, ckey(t, dp), fallback, items)
                rr.append([rule, f"{t:g}", "inf" if dp is None else f"{dp:g}", f"{np.median(ape(d['F'], gt)):.1f}", f"{np.median(signed(d['F'], gt)):+.1f}",
                           f"{np.mean(ape(d['F'], gt)):.1f}", f"{np.median(ape(d['F'], gt)) - np.median(ape(d['R3'], gt)):+.1f}"])
    return out + md(rr) + [""]


def write_csv(path: Path, d: dict) -> None:
    keys = list(d)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(keys)
        for i in range(len(d["gt"])):
            w.writerow([d[k][i] for k in keys])


def sanity(d: dict, ds: str) -> list[str]:
    L = []
    p = STORED / f"refine_{ds}.json"
    if p.exists():
        S = {(r["scene"], r["id"]): r for r in json.loads(p.read_text())["rows"]}
        diffs = []
        for sc_, i_, r2 in zip(d["scene"], d["id"], d["R2"]):
            r = S.get((sc_, int(i_)))
            if r is not None:
                diffs.append(abs(r2 - (r["ship_model_ml"] if r["ship_model_ml"] is not None else r["ship_auto_ml"])))
        L.append(f"R2 vs results/error_budget/synth_stack/rows/refine_{ds}.json: max |diff| {max(diffs):.4f} mL over {len(diffs)} items")
    ce = d["check_err"][np.isfinite(d["check_err"])]
    if len(ce):
        L.append(f"recomputed carve shell-model volume vs stored ship_model_ml: max rel diff {ce.max():.4f} %, n = {len(ce)}")
    return L


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rule", default="median", choices=RULES)
    ap.add_argument("--tol", type=float, default=0.0)
    ap.add_argument("--deep", default="inf", help="inf | 12 | 20 ...")
    ap.add_argument("--fallback", default="r2", choices=["r2", "r3"])
    ap.add_argument("--no-boot", action="store_true")
    ap.add_argument("--sweep", action="store_true", help="v3 only: table of all (rule, tol, deep); no other output")
    ap.add_argument("--ds", nargs="*", default=["v3", "v4"])
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    items = load_items()
    if a.sweep:
        (a.out / "sweep_v3.md").write_text("\n".join(sweep(a.rows, items, a.fallback)))
        print((a.out / "sweep_v3.md").read_text())
        return
    combo = ckey(a.tol, a.deep)
    L = [f"# SAM 3D x carve fusion on synth v3 / v4 (generated by eval/s3dfuse_synth_report.py)", "",
         f"config: rule {a.rule}, tol {a.tol:g} mm, deep {a.deep}, fallback {a.fallback}; bootstrap over scenes, 10000, seed 0", ""]
    for ds in a.ds:
        d, miss = build(a.rows, ds, a.rule, combo, a.fallback, items)
        if not len(d["gt"]):
            L += [f"## {ds}: no rows", ""]
            continue
        write_csv(a.out / f"items_{ds}.csv", d)
        name = {"v3": "v3 val+test", "v4": "v4"}[ds]
        L += tables(d, miss, name, not a.no_boot)
        L += hidden_table(load_rows(a.rows, ds), name, combo)
        L += ["Sanity: " + "; ".join(sanity(d, ds)), ""]
    (a.out / "tables.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
