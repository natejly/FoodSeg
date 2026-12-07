"""bench_best_arm_g: sections 5 (repeat captures) and 6 (true masks) of docs/BENCH_BEST_ARM.md.  Reads only committed files; the arms are the committed module's (pipeline/eval/fullplates_thin.py, unchanged).

    PYTHONPATH=pipeline:. python3 pipeline/tools/bench_best_arm_g.py [--B 10000] [--out results/bench_best_arm] [--doc docs/BENCH_BEST_ARM.md] [--no-doc] [--identity-only]

True masks (G): stage 3's rows (results/fullplates/stage3/rows_slim3.csv.gz) through the module's own loader (`TH.load_g`, HOLD rows kept) and `TH.make_cell(..., "G", ...)`: every scored item is present with its true
name.  Repeat captures under the chain's masks (K): the committed three-volume rows of stage 2 for the two repeats of the validation plates (results/fullplates/stage2r/) joined to the first scorer's published rows of
the repeats (results/valrep/pipe/rep{2,3}/score_rows/) by the committed `FC.join_root`, unchanged, then `FC.prepare_frame`, `TH.attach_names`, `TH.make_cell(..., "K", ...)` and `TH.plate_frame_k`.  The statistics are
the functions of pipeline/tools/bench_best_arm.py (`item_stats`, `plate_stats`, `paired_stats`).  Identity checks first (the generator stops if one fails): the G cells equal stage 4's committed cells (cells4.csv,
hold4_cells.csv) and per-plate totals (hold4_plates.csv); the repeats' R0 equals the first scorer's published rows per item and per plate.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from tools import bench_best_arm as BB

REPO, OUT, DOC, THIN = BB.REPO, BB.OUT, BB.DOC, BB.THIN
TH, FC, SP = BB.TH, BB.FC, BB.SP
FB = TH.FB
ARMS = ("R0", "C1", "T2_C1")
PAIRS = (("T2_C1", "R0"), ("C1", "R0"), ("T2_C1", "C1"))
NAME = BB.ARM_NAME
SOURCES_G = ("results/fullplates/stage3/rows_slim3.csv.gz", "results/fullplates/thin/cells4.csv", "results/fullplates/thin/hold4_cells.csv", "results/fullplates/thin/hold4_plates.csv",
             "results/fullplates/stage2r/tv_rows_valrep2.csv", "results/fullplates/stage2r/tv_rows_valrep3.csv", "results/valrep/pipe/rep2/score_rows/rows_items.csv", "results/valrep/pipe/rep2/score_rows/rows_scenes.csv",
             "results/valrep/pipe/rep3/score_rows/rows_items.csv", "results/valrep/pipe/rep3/score_rows/rows_scenes.csv", "results/bench_best_arm/bench.json", "pipeline/tools/bench_best_arm.py")
# key, label, sensor, how ("all" = FIT and HOLD rows of the cell tag, "unit" = stage 1's unit), tag
G_SETS = (("G_A_ip", "first sealed set, iPhone model", "ip", "all", "A_T2_ip"), ("G_A_v3b", "first sealed set, second sensor model", "v3b", "all", "A_T2_v3b"),
          ("G_C_val", "validation plates", "ip", "unit", "C_T2_ip"), ("G_C_R2", "validation plates, repeat capture 2", "ip", "unit", "C_R2_ip"), ("G_C_R3", "validation plates, repeat capture 3", "ip", "unit", "C_R3_ip"),
          ("G_B_ip", "older development set B, iPhone model", "ip", "unit", "B_T2_ip"), ("G_B_v3b", "older development set B, second sensor model", "v3b", "unit", "B_T2_v3b"),
          ("G_D_T2", "older development set D, low-ring capture", "ip", "unit", "D_T2_ip"), ("G_D_T0", "older development set D, standard capture", "ip", "unit", "D_T0_ip"))
K_REPS = (("K_R2", "validation plates, repeat capture 2", "2"), ("K_R3", "validation plates, repeat capture 3", "3"))
SEC5 = ("K_val", "K_R2", "K_R3", "G_C_val", "G_C_R2", "G_C_R3")
SEC6 = ("G_A_ip", "G_A_v3b", "G_C_val", "G_B_ip", "G_B_v3b", "G_D_T2", "G_D_T0")
LABEL = {**{k: l for k, l, *_ in G_SETS}, **{k: l for k, l, _ in K_REPS}, "K_val": "validation plates, original capture (section 2)"}
INTRO5 = ("The validation plates were captured three times: the original capture and two repeats of the same plates (the committed rows call them valrep2 and valrep3). This section gives T2(C1) next to R0 and C1 on the "
          "repeats, with the chain's own masks and names (K) and with the true masks and names (G). K on a repeat is built from the committed three-volume rows of stage 2 for the repeat and the first scorer's "
          "published rows of the repeat by the committed module's own join (`eval.fullplates_chain.join_root`, unchanged) and then the committed arms; its identity checks are at the end of the block. The original "
          "capture's K row is copied from section 2 for comparison. Label: DEVELOPMENT, descriptive, simulated scans. Error: strict per item and the plate-total error of section 2.")
INTRO6 = ("True masks and true names (stage 1 of the full plates): every scored item of a plate is present, none is missed and none is extra, so these rows are the ceiling of what better masks could bring. "
          "Arms and definitions of error are those of section 2 (the arm names the declaration gives). The sets are the committed stage-1 rows by their cell tags: the first sealed set (FIT and HOLD rows of the cell, "
          "as the held-out step read them), the validation plates, and the older development sets B and D; a set the rows lack would be printed as 'no rows'. Every set has been looked at before: DEVELOPMENT. "
          "Intervals: 95 % percentile bootstrap with plates as clusters (the first scorer's routine and seed). The second table is the cost of the automatic masks, from this section's G rows and the K rows of "
          "sections 2 and 5; the true-mask set of the first sealed set holds fewer items than the chain's set where the stage-1 rows lack an item (the item counts are printed).")


def fmt(x, nd: int = 1) -> str:
    return "nan" if x is None or not np.isfinite(x) else f"{x:.{nd}f}"


def iv(m, lo, hi) -> str:
    return f"{fmt(m)} [{fmt(lo)}, {fmt(hi)}]"


def who(r: dict) -> str:
    return ("true masks: " if r.get("kind") == "G" else "chain's masks: ") + r["label"]


# ------------------------------------------------------------------------------------------------------------------------------ populations
def plate_frame_g(f: pd.DataFrame, outs: dict) -> pd.DataFrame:
    pf = None
    for a in ARMS:
        t = FB.plate_totals(f["scene"], outs[a], f["vt"])
        if pf is None:
            pf = pd.DataFrame({"scene": t["scene"], "vt_sum": t["vt_sum"]})
        pf[f"{a}_v"], pf[f"{a}_ape"], pf[f"{a}_signed"] = t["v_sum"], t["ape"], t["signed"]
    return pf


def make_pop(key: str, label: str, kind: str, cell, pf: pd.DataFrame) -> dict:
    f = cell.frame
    return {"key": key, "label": label, "kind": kind, "cell": cell, "frame": f, "vt": f["vt"].to_numpy(float), "found": f["found"].to_numpy(bool), "scene": f["scene"].astype(str).to_numpy(object),
            "arms": {a: np.asarray(cell.outs[a], float) for a in ARMS}, "affected": np.asarray(cell.aff["T2_C1"], bool), "pf": pf}


def build_g(rows, prior) -> tuple:
    pops, missing = {}, []
    for key, label, sensor, how, tag in G_SETS:
        if how == "all":
            parts = [rows.df[rows.df["celltag"] == tag]] + ([rows.hold[rows.hold["celltag"] == tag]] if rows.hold is not None else [])
            src = pd.concat(parts, ignore_index=True)
        else:
            src = rows.units.get(tag)
        if src is None or not len(src):
            missing.append(key)
            continue
        c = TH.make_cell(key, "G", "sealed", sensor, src, prior)
        pops[key] = make_pop(key, label, "G", c, plate_frame_g(c.frame, c.outs))
    return pops, missing


def _no_derive(missing):
    raise ValueError("an item of the repeat has no stage-1 row; nothing is derived here")


def build_k_repeat(rows, prior, key: str, label: str, rep: str) -> tuple:
    root = f"valrep{rep}"
    tv = pd.read_csv(REPO / f"results/fullplates/stage2r/tv_rows_{root}.csv", low_memory=False, dtype={"scene": str})
    items, scenes = FC.read_published(REPO / f"results/valrep/pipe/rep{rep}/score_rows")
    rr, nonrow, facts = FC.join_root(root, tv, items, rows.units[f"C_R{rep}_ip"], derive=_no_derive)
    lut = {(root, str(s), int(c)): n for s, c, n in zip(tv["scene"], tv["chain_item_id"], tv["item_name"])}
    frame = TH.attach_names(FC.prepare_frame(rr, "VAL"), lut)
    cell = TH.make_cell(f"K/{root}", "K", "val", "ip", frame, prior)
    pf, _, _ = TH.plate_frame_k(cell, nonrow, prior)
    facts = {k: v for k, v in facts.items() if k in ("scored_items", "found", "missed", "hold_items", "plates", "chain_rows", "chain_rows_that_are_rows", "nonrow_chain_rows", "items_without_a_stage1_row")}
    facts["items_whose_chain_row_failed_the_stage2_identity_test"] = int((rr["id_pass"].fillna(0) != 1).sum())
    return make_pop(key, label, "K", cell, pf), facts, items, scenes


# ------------------------------------------------------------------------------------------------------------------------------ identity checks
def check_rep(checks: list, p: dict, rep: str, items: pd.DataFrame, scenes: pd.DataFrame, facts: dict, g: dict | None) -> None:
    f = p["frame"]
    mine = pd.DataFrame({"scene": f["scene"].astype(str).to_numpy(), "ape": SP.ape(p["arms"]["R0"], p["vt"]), "v": p["arms"]["R0"], "found": p["found"], "gid": p["cell"].src["gid"].astype(int).to_numpy()})
    j = mine.merge(items[["scene", "gid", "ape", "V_hat", "found"]].rename(columns={"ape": "ape_pub", "found": "found_pub"}), on=["scene", "gid"], how="outer", indicator=True)
    keys_ok = bool((j["_merge"] == "both").all()) and not mine.duplicated(["scene", "gid"]).any()
    d_ape = BB._max_abs(j["ape"], j["ape_pub"]) if keys_ok else float("inf")
    found_ok = bool(keys_ok and (j["found"].astype(int).to_numpy() == j["found_pub"].astype(int).to_numpy()).all())
    fnd = j[j["found"].fillna(False).astype(bool)] if keys_ok else j.iloc[:0]
    rel_v = float(np.max(np.abs(fnd["v"].to_numpy(float) - fnd["V_hat"].to_numpy(float)) / np.maximum(np.abs(fnd["v"].to_numpy(float)), 1e-12))) if keys_ok and len(fnd) else float("inf")
    BB._add(checks, f"r.items_rep{rep}", f"R0 per item on repeat {rep} equals the first scorer's published rows (results/valrep/pipe/rep{rep}/score_rows): same {len(items)} items, same found flags, strict error equal to "
            f"{BB.TOL_ABS}, volumes of found items equal (relative 1e-9)", keys_ok and found_ok and d_ape <= BB.TOL_ABS and rel_v <= 1e-9, items=int(len(mine)), published_items=int(len(items)), max_abs_diff_ape=d_ape,
            max_rel_diff_volume=rel_v)
    pj, ps = p["pf"].set_index("scene")["R0_ape"], scenes.set_index("scene")["tot_v_ape"]
    same = bool(set(pj.index) == set(ps.index))
    d_plate = BB._max_abs(pj.reindex(ps.index), ps) if same else float("inf")
    BB._add(checks, f"r.plates_rep{rep}", f"R0 per plate total on repeat {rep} equals the first scorer's published tot_v_ape: {len(ps)} plates, absolute difference at most {BB.TOL_ABS}", same and d_plate <= BB.TOL_ABS,
            plates=int(len(pj)), published_plates=int(len(ps)), max_abs_diff=d_plate)
    ok = (facts["scored_items"] == facts["found"] == len(items) and facts["missed"] == 0 and facts["hold_items"] == 0 and facts["items_without_a_stage1_row"] == [] and facts["plates"] == len(ps)
          and facts["chain_rows"] == facts["chain_rows_that_are_rows"] + facts["nonrow_chain_rows"])
    BB._add(checks, f"r.join_rep{rep}", f"the join of the chain rows of repeat {rep} to the published rows is complete: every published item found and has a stage-1 row, no item of a HOLD family, every chain row is a row or a non-row item", ok, **facts)
    if g is not None:
        kk = set(zip(mine["scene"], mine["gid"]))
        gg = set(zip(g["cell"].src["scene"].astype(str), g["cell"].src["item_id"].astype(int)))
        BB._add(checks, f"r.same_items_rep{rep}", f"the true-mask rows and the chain rows of repeat {rep} hold the same items", kk == gg and len(kk) == len(mine), chain=len(kk), true_masks=len(gg))


def identity_checks_g(rows, prior, gpops: dict, krep: dict) -> list:
    checks: list = []
    cells4, hold4 = pd.read_csv(THIN / "cells4.csv"), pd.read_csv(THIN / "hold4_cells.csv")
    fit = {}
    for lab in ("ip", "v3b", "val", "D_T0", "D_T2"):
        role, sen, unit = TH.G_CELLS[lab]
        c = TH.make_cell(f"G/{lab}", "G", role, sen, rows.units[unit], prior)
        fit[f"G/{lab}"] = {"cell": c, "vt": c.frame["vt"].to_numpy(float), "found": c.frame["found"].to_numpy(bool)}
    BB.check_stage4_cells(checks, fit, cells4, {k: k for k in fit}, "g.cells_fit", "true masks: stage 4's cells4.csv")
    hold = {}
    for k, tag in TH.G_HOLD_CELLS.items():
        c = TH.make_cell(f"G/{k}", "G", "sealed", k, rows.hold[rows.hold["celltag"] == tag].reset_index(drop=True), prior)
        hold[f"G/{k}"] = {"cell": c, "vt": c.frame["vt"].to_numpy(float), "found": c.frame["found"].to_numpy(bool)}
    BB.check_stage4_cells(checks, hold, hold4, {k: k for k in hold}, "g.cells_hold", "true masks, held-out families: stage 4's hold4_cells.csv")
    hp = pd.read_csv(THIN / "hold4_plates.csv", dtype={"scene": str})
    bad, n = {}, 0
    for key, clab in (("G_A_ip", "G/ip"), ("G_A_v3b", "G/v3b")):
        pf = gpops[key]["pf"].set_index("scene")
        for arm in ARMS:
            d = hp[(hp["cell"] == clab) & (hp["arm"] == arm)].set_index("scene")
            n += 1
            if set(d.index) != set(pf.index):
                bad[f"{clab}/{arm}"] = "different plates"
                continue
            for c, mine in (("vt_sum", pf["vt_sum"]), ("v", pf[f"{arm}_v"]), ("ape", pf[f"{arm}_ape"])):
                if BB._max_abs(d[c].reindex(pf.index), mine) > BB.TOL_ABS:
                    bad[f"{clab}/{arm}/{c}"] = BB._max_abs(d[c].reindex(pf.index), mine)
    BB._add(checks, "g.hold_plates", "the plate totals of the first sealed set under true masks (R0, C1, T2(C1), both sensor models, FIT and HOLD rows): true total, estimated total and error equal the committed held-out step (hold4_plates.csv)",
            not bad and n == 6, compared_blocks=n, mismatches=bad)
    for rep, (p, facts, items, scenes) in krep.items():
        check_rep(checks, p, rep, items, scenes, facts, gpops.get(f"G_C_R{rep}"))
    return checks


# ------------------------------------------------------------------------------------------------------------------------------ tables and blocks
def compute(pops: dict, B: int, log=print) -> dict:
    res = {"B": int(B), "pops": {}}
    for key, p in pops.items():
        t0 = time.time()
        r = {"label": p["label"], "kind": p["kind"], "plates": int(len(set(p["scene"].tolist()))), "items": int(len(p["vt"])), "found": int(p["found"].sum()), "affected_by_cap": int(p["affected"].sum()),
             "arms": {a: BB.item_stats(p["arms"][a], p["vt"], p["found"], p["scene"], B) for a in ARMS}, "paired": {}, "plate": {a: BB.plate_stats(p["pf"], a, B) for a in ARMS}, "plate_paired": {}}
        for a, ref in PAIRS:
            r["paired"][f"{a}_vs_{ref}"] = BB.paired_stats(p["arms"][a], p["arms"][ref], p["vt"], p["scene"], B)
            r["plate_paired"][f"{a}_vs_{ref}"] = BB.paired_plate_stats(p["pf"], a, ref, B)
        res["pops"][key] = r
        log(f"  {key}: {round(time.time() - t0, 1)} s")
    return res


def table_pops(res: dict, keys, missing=()) -> str:
    out = ["| Population | Plates | Items | Arm | Median error per item, % [95 % interval] | Mean, % | Within 10 % | Median error of the plate total, % [95 % interval] |", "|---|---|---|---|---|---|---|---|"]
    for k in keys:
        r = res["pops"].get(k)
        if r is None:
            out.append(f"| {LABEL[k]} | no rows | | | | | | |")
            continue
        for i, a in enumerate(ARMS):
            s, p = r["arms"][a], r["plate"][a]
            out.append(f"| {who(r) if i == 0 else ''} | {r['plates'] if i == 0 else ''} | {r['items'] if i == 0 else ''} | {NAME[a]} | {iv(s['median'], s['lo'], s['hi'])} | {fmt(s['mean'])} | {fmt(100 * s['le10'])} % | "
                       f"{iv(p['plate_median'], p['plate_lo'], p['plate_hi'])} |")
    return "\n".join(out)


def table_paired(res: dict, keys) -> str:
    out = ["| Population | T2(C1) minus R0, points [95 % interval] | C1 minus R0 | T2(C1) minus C1 | Plate total: T2(C1) minus R0 | Items the cap changes |", "|---|---|---|---|---|---|"]
    for k in keys:
        r = res["pops"].get(k)
        if r is None:
            out.append(f"| {LABEL[k]} | no rows | | | | |")
            continue
        d = r["paired"]
        out.append(f"| {who(r)} | " + " | ".join(iv(d[c]["diff"], d[c]["lo"], d[c]["hi"]) for c in ("T2_C1_vs_R0", "C1_vs_R0", "T2_C1_vs_C1")) + f" | {iv(r['plate_paired']['T2_C1_vs_R0']['diff'], r['plate_paired']['T2_C1_vs_R0']['lo'], r['plate_paired']['T2_C1_vs_R0']['hi'])} | {r['affected_by_cap']} of {r['items']} |")
    return "\n".join(out)


def table_cost(res: dict, k_res: dict, pairs) -> str:
    out = ["| Set | Items, true masks / chain's masks | R0 median error, %, true masks / chain's | C1 | T2(C1) |", "|---|---|---|---|---|"]
    for g, k, label in pairs:
        rg, rk = res["pops"].get(g), k_res.get(k)
        if rg is None or rk is None:
            out.append(f"| {label} | no rows | | | |")
            continue
        out.append(f"| {label} | {rg['items']} / {rk['items']} | " + " | ".join(f"{fmt(rg['arms'][a]['median'])} / {fmt(rk['arms'][a]['median'])}" for a in ARMS) + " |")
    return "\n".join(out)


def block_rep(res: dict, checks: list, kfacts: dict) -> str:
    notes = "; ".join(f"repeat {rep}: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in f.items() if k != "items_without_a_stage1_row") for rep, f in kfacts.items())
    return "\n\n".join([table_pops(res, SEC5), table_paired(res, SEC5), f"Join facts of the chain rows on the repeats (from `FC.join_root`): {notes}.",
                        "Identity checks of the repeats (the generator stops if one fails):\n\n" + BB.block_identity([c for c in checks if c["id"].startswith("r.")])])


def block_g(res: dict, k_res: dict, checks: list, missing: list) -> str:
    cost = (("G_A_ip", "P1_ip_all", "first sealed set, iPhone model"), ("G_A_v3b", "P1_v3b_all", "first sealed set, second sensor model"), ("G_C_val", "P2_val", "validation plates"),
            ("G_C_R2", "K_R2", "validation plates, repeat capture 2"), ("G_C_R3", "K_R3", "validation plates, repeat capture 3"))
    nr = f"\n\nNo rows for: {', '.join(LABEL[k] for k in missing)}." if missing else ""
    return "\n\n".join([table_pops(res, SEC6), table_paired(res, SEC6) + nr, "Cost of the automatic masks (median error per item, %; true masks / chain's masks):\n\n" + table_cost(res, k_res, cost),
                        "Identity checks of the true-mask rows (the generator stops if one fails):\n\n" + BB.block_identity([c for c in checks if c["id"].startswith("g.")])])


def ensure_block(doc: str, heading: str, name: str, intro: str) -> str:
    if f"<!-- block: {name} -->" in doc:
        return doc
    i = doc.index(heading)
    marker = "Not yet written in this version."
    j = doc.index(marker, i)
    if j - i > len(heading) + 6:
        raise BB.BenchError(f"the section {heading!r} is not the placeholder")
    return doc[:j] + intro + f"\n\n<!-- block: {name} -->\n<!-- end: {name} -->" + doc[j + len(marker):]


def run(B: int, out: Path, doc_path: Path | None, identity_only: bool = False, log=print) -> dict:
    t0 = time.time()
    recs = BB.source_records(SOURCES_G)
    prior = TH.load_prior(REPO / "results/fullplates/thin/prior_table.csv")
    rows = TH.load_g(REPO, keep_hold=True)
    gpops, missing = build_g(rows, prior)
    krep, kpops = {}, {}
    for key, label, rep in K_REPS:
        p, facts, items, scenes = build_k_repeat(rows, prior, key, label, rep)
        krep[rep], kpops[key] = (p, facts, items, scenes), p
    log(f"populations built ({round(time.time() - t0, 1)} s): G {sorted(gpops)}, no rows {missing}; K {sorted(kpops)}")
    checks = identity_checks_g(rows, prior, gpops, krep)
    for c in checks:
        log(f"  [{'ok' if c['ok'] else 'FAILED'}] {c['id']}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "identity_g.json").write_text(json.dumps({"B": B, "checks": checks}, indent=1, default=BB._jsonable))
    BB.require_identity(checks)
    if identity_only:
        return {"checks": checks}
    res = compute({**gpops, **kpops}, B, log)
    bench = json.loads((OUT / "bench.json").read_text())["tables"]["pops"]
    k_res = {"P1_ip_all": bench["P1_ip_all"], "P1_v3b_all": bench["P1_v3b_all"], "P2_val": bench["P2_val"], "K_R2": res["pops"]["K_R2"], "K_R3": res["pops"]["K_R3"]}
    res["pops"]["K_val"] = {**bench["P2_val"], "label": LABEL["K_val"], "kind": "K"}
    flat, paired, plates = [], [], []
    for key, r in res["pops"].items():
        flat += [{"population": key, "kind": r["kind"] if "kind" in r else "K", "arm": a, **s, "affected_by_cap": r["affected_by_cap"] if a == "T2_C1" else 0} for a, s in r["arms"].items()]
        paired += [{"population": key, "comparison": c, **s} for c, s in r["paired"].items()] + [{"population": key, "comparison": "plates:" + c, **s} for c, s in r["plate_paired"].items()]
        plates += [{"population": key, "arm": a, **s} for a, s in r["plate"].items()]
    pd.DataFrame(flat).to_csv(out / "g_headline.csv", index=False)
    pd.DataFrame(paired).to_csv(out / "g_paired.csv", index=False)
    pd.DataFrame(plates).to_csv(out / "g_plates.csv", index=False)
    code = {"generator_sha256": BB.sha256_file(Path(__file__)), "git_head": BB.git("rev-parse", "--short=12", "HEAD")}
    (out / "bench_g.json").write_text(json.dumps({"B": B, "code": code, "sources": recs, "checks": checks, "tables": res, "no_rows": missing, "label": "development, descriptive; simulated scans only"}, indent=1, default=BB._jsonable))
    if doc_path is not None:
        text = Path(doc_path).read_text()
        text = ensure_block(text, "## 5. Repeat captures", "bench_rep", INTRO5)
        text = ensure_block(text, "## 6. True masks (ceiling for the masks)", "bench_g", INTRO6)
        text = BB.splice(text, "bench_rep", block_rep(res, checks, {rep: v[1] for rep, v in krep.items()}))
        text = BB.splice(text, "bench_g", block_g(res, k_res, checks, missing))
        Path(doc_path).write_text(text)
    log(f"done in {round(time.time() - t0, 1)} s")
    return {"checks": checks, "tables": res}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--B", type=int, default=BB.B_DEFAULT)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--doc", type=Path, default=DOC)
    ap.add_argument("--no-doc", action="store_true")
    ap.add_argument("--identity-only", action="store_true")
    a = ap.parse_args(argv)
    run(a.B, a.out, None if a.no_doc else a.doc, a.identity_only)
    return 0


if __name__ == "__main__":
    sys.exit(main())
