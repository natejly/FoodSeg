"""docs/BENCH_BEST_ARM.md: the benchmark sheet of the best volume arm T2(C1) next to the shipped configuration R0 and the blend C1.

Every number of the sheet is written by this generator from COMMITTED files (stage 2's chain rows, stage 4's tables, the first sealed test's published rows).  Nothing is fitted, selected or decided; no
arm and no parameter is added.  The arms come from the committed module `eval.fullplates_thin` (imported, unchanged: its loaders `load_k` / `load_prior`, `make_cell`, `plate_frame_k`, `compare_arm`) and from
stage 2's `item_arms`; the strict error is `eval.size_policy.ape`; the intervals are the first scorer's routines `eval.frozen_score.boot1` / `boot2` (scenes as clusters, B = 10 000,
`np.random.default_rng(0)` afresh in every call).

The identity checks of the declaration (section 0 of the document) run FIRST; if one fails the generator prints which and exits with status 2 before any table is computed:
  (i)   R0 on the first sealed set under the iPhone model equals the sealed value of frozen configuration 1 (19.6 %, 1209 items, 285 plates) and its per-item and per-plate values equal the first scorer's
        published rows; the same for the second sensor model and for the validation plates;
  (ii)  R0 / C2 / C1 / T2(C1) on the 695 items and on the validation plates equal stage 4's committed values (`results/fullplates/thin/`), and on the 514 held-out items those of its held-out step;
  (iii) the module `pipeline/eval/fullplates_thin.py` and the prior table have the sha256 that `docs/FULL_PLATES_THIN.md` registers.

    PYTHONPATH=pipeline:. python3 pipeline/tools/bench_best_arm.py            # B = 10000, writes results/bench_best_arm/ and the blocks of docs/BENCH_BEST_ARM.md
    PYTHONPATH=pipeline:. python3 pipeline/tools/bench_best_arm.py --identity-only
    PYTHONPATH=pipeline:. python3 pipeline/tools/bench_best_arm.py --B 200 --no-doc --out /tmp/bench_try   # a quick try
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
for _p in (REPO / "pipeline", REPO):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from eval import frozen_score as FS          # noqa: E402  the first scorer's bootstrap (boot1, boot2) and B
from eval import fullplates_chain as FC      # noqa: E402  stage 2: item_arms, read_published, r0_statistics, band_of, PRINTED
from eval import fullplates_thin as TH       # noqa: E402  stage 4: the arm T2(C1) (unchanged)
from eval import size_policy as SP           # noqa: E402  the strict error
from eval import size_policy_study as SS     # noqa: E402  band labels

OUT = REPO / "results/bench_best_arm"
DOC = REPO / "docs/BENCH_BEST_ARM.md"
THIN_DOC = REPO / "docs/FULL_PLATES_THIN.md"
THIN = REPO / "results/fullplates/thin"
B_DEFAULT = FS.B_DEFAULT                     # 10 000

ARMS = ("R0", "C1", "T2_C1")                 # the arms of the sheet
CONTEXT_ARMS = ("C2", "CV")                  # for context only
ALL_ARMS = ARMS + CONTEXT_ARMS
ARM_NAME = {"R0": "R0 (shipped gate)", "C1": "C1 (blend)", "T2_C1": "T2(C1) (blend with thin-sheet cap)", "C2": "C2 (plane closing)", "CV": "CV (carving)"}
SENSOR_NAME = {"ip": "iPhone LiDAR model (iphone_v2)", "v3b": "second sensor model (lidar_v3b, nominal)"}

SOURCES = (
    "results/fullplates/stage2/rows_chain.csv.gz", "results/fullplates/stage2/rows_chain_nonrow.csv.gz", "results/fullplates/stage2/identity2.json",
    "results/fullplates/stage2/tv_rows_s1_main.csv", "results/fullplates/stage2/tv_rows_s1_v3b.csv", "results/fullplates/stage2/tv_rows_val.csv", "results/frozen2/hold_families.txt",
    "results/fullplates/thin/prior_table.csv", "results/fullplates/thin/rows_thin.csv.gz", "results/fullplates/thin/cells4.csv", "results/fullplates/thin/plates4_K_val.csv",
    "results/fullplates/thin/hold4_cells.csv", "results/fullplates/thin/hold4_plates.csv", "results/fullplates/thin/hold4_affected.csv",
    "results/confirm/main/rows_items.csv", "results/confirm/main/rows_scenes.csv", "results/confirm/main/summary.json",
    "results/confirm/v3b_nom/rows_items.csv", "results/confirm/v3b_nom/rows_scenes.csv", "results/confirm/v3b_nom/summary.json",
    "results/frozen/val/rows_items.csv", "results/frozen/val/rows_scenes.csv", "results/frozen/val/summary.json",
    "pipeline/eval/fullplates_thin.py", "pipeline/eval/fullplates_chain.py", "pipeline/eval/fullplates_blend.py", "pipeline/eval/frozen_score.py",
    "pipeline/eval/size_policy.py", "pipeline/eval/size_policy_study.py", "pipeline/eval/szp_meta.py", "pipeline/eval/thinprior.py",
    "docs/FULL_PLATES_THIN.md",
)
REQUIRED_BLOCKS = ("bench_sources", "bench_identity", "bench_headline", "bench_parts", "bench_context", "bench_paired", "bench_plates", "bench_s2")
TOL_ABS = 1e-9          # statistics: the identity of two derivations of the same number (percent units)
TOL_REL_ROW = 1e-9      # per-row volumes of the arms against stage 4's rows


class BenchError(SystemExit):
    """A failed identity check or a missing input: the generator stops (status 2) with the message."""

    def __init__(self, msg: str):
        super().__init__(f"bench_best_arm: STOP: {msg}")


# ------------------------------------------------------------------------------------------------------------------------------ files, hashes, git
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args: str, check: bool = True) -> str:
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise BenchError(f"git {' '.join(args)} failed: {r.stderr.strip()[:200]}")
    return r.stdout.strip()


def source_record(rel: str) -> dict:
    """path, sha256, last commit and whether the working-tree file equals the committed one; a file that is not committed is an error (the generator reads committed files only)."""
    p = REPO / rel
    if not p.exists():
        raise BenchError(f"the source file {rel} does not exist")
    if subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=REPO, capture_output=True).returncode != 0:
        raise BenchError(f"the source file {rel} is not committed")
    return {"path": rel, "sha256": sha256_file(p), "commit": git("log", "-1", "--format=%h", "--", rel), "clean": git("status", "--porcelain", "--", rel) == ""}


def source_records(paths=SOURCES) -> list:
    recs = [source_record(r) for r in paths]
    dirty = [r["path"] for r in recs if not r["clean"]]
    if dirty:
        raise BenchError(f"source file(s) differ from the committed version: {dirty}")
    return recs


def registered_hashes(doc: Path = THIN_DOC) -> dict:
    """The sha256 that docs/FULL_PLATES_THIN.md registers for the module and for the prior table (every mention must agree)."""
    text = Path(doc).read_text()
    mod = set(re.findall(r"`pipeline/eval/fullplates_thin\.py` sha256 ([0-9a-f]{64})", text)) | set(re.findall(r"git head [0-9a-f]{12}, module sha256 ([0-9a-f]{64})", text))
    tab = set(re.findall(r"Frozen table: sha256 ([0-9a-f]{64})", text)) | set(re.findall(r"`prior_table\.csv` sha256 ([0-9a-f]{64})", text))
    if len(mod) != 1 or len(tab) != 1:
        raise BenchError(f"{doc.name} registers {len(mod)} module hash(es) and {len(tab)} table hash(es); exactly one of each is needed")
    return {"module": mod.pop(), "table": tab.pop()}


# ------------------------------------------------------------------------------------------------------------------------------ populations
def load_inputs():
    """The frozen prior table and the chain rows with the HOLD items kept, through the committed module's own loaders."""
    prior = TH.load_prior(REPO / "results/fullplates/thin/prior_table.csv")
    chain = TH.load_k(REPO / "results/fullplates/stage2", REPO, keep_hold=True)
    return prior, chain


def make_pop(key: str, label: str, sensor: str, root: str, part: str, src: pd.DataFrame, nonrow, prior, with_plates: bool) -> dict:
    cell = TH.make_cell(key, "K", "sealed", sensor, src, prior)
    arms = {a: np.asarray(cell.outs[a], float) for a in ("R0", "C2", "C1", "T2_C1")}
    arms["CV"] = np.asarray(FC.item_arms(cell.src, arms=("CV",))["CV"], float)
    f = cell.frame
    pop = {"key": key, "label": label, "sensor": sensor, "root": root, "part": part, "cell": cell, "arms": arms, "frame": f,
           "vt": f["vt"].to_numpy(float), "found": f["found"].to_numpy(bool), "scene": f["scene"].astype(str).to_numpy(object), "affected": np.asarray(cell.aff["T2_C1"], bool), "pf": None}
    if with_plates:
        pop["pf"], _, _ = TH.plate_frame_k(cell, nonrow, prior)
    return pop


def build_pops(chain, prior) -> dict:
    """P1 (first sealed set: all 1209 items, and its two parts FIT = outside the 11 held-out families and HOLD = the held-out families) under both sensor models; P2 (validation plates)."""
    pops = {}
    for sensor, root in (("ip", "main"), ("v3b", "v3b_nom")):
        parts = {"all": chain.sealed_all, "fit": chain.fit, "hold": chain.hold}
        non = chain.nonrow_sealed[chain.nonrow_sealed["root"] == root].reset_index(drop=True)
        for part, df in parts.items():
            src = df[df["root"] == root].reset_index(drop=True)
            pops[f"P1_{sensor}_{part}"] = make_pop(f"P1_{sensor}_{part}", f"first sealed set, {part}", sensor, root, part, src, non, prior, with_plates=(part == "all"))
    pops["P2_val"] = make_pop("P2_val", "validation plates", "ip", "val", "all", chain.val.reset_index(drop=True), chain.nonrow_val.reset_index(drop=True), prior, with_plates=True)
    return pops


# ------------------------------------------------------------------------------------------------------------------------------ statistics
def item_stats(v, vt, found, scene, B: int) -> dict:
    """Per item, strict (a missed item has volume 0 and counts 100): median with the scene-clustered 95 % interval (the first scorer's boot1), mean, 75th and 90th percentile, the signed median of the
    found items, the shares within 10 and 20 %, the pooled absolute error over the items (sum |V - V_true| / sum V_true, percent)."""
    v, vt, found = np.asarray(v, float), np.asarray(vt, float), np.asarray(found, bool)
    ape = SP.ape(v, vt)
    med, lo, hi = FS.boot1(ape, np.asarray(scene, object), np.median, B)
    sg = SP.signed(v[found], vt[found])
    return {"plates": int(len(set(np.asarray(scene).tolist()))), "items": int(len(ape)), "found": int(found.sum()), "missed": int((~found).sum()), "median": float(med), "lo": float(lo), "hi": float(hi),
            "mean": float(ape.mean()), "mean_cap100": float(np.minimum(ape, 100.0).mean()), "p75": float(np.percentile(ape, 75)), "p90": float(np.percentile(ape, 90)),
            "signed_median_found": float(np.median(sg)) if len(sg) else float("nan"), "le10": float((ape <= 10.0).mean()), "le20": float((ape <= 20.0).mean()),
            "pooled_abs_item": float(100.0 * np.abs(v - vt).sum() / vt.sum())}


def plate_stats(pf: pd.DataFrame, arm: str, B: int) -> dict:
    """Per plate, stage 2's definition (every kept chain item of the plate, extras included, against the plate's true total): median of 100 |sum V / sum V_true - 1| with the interval over plates, mean,
    signed median, and the pooled absolute error (sum over plates of |plate total - true total| over the sum of the true totals, percent)."""
    ape = pf[f"{arm}_ape"].to_numpy(float)
    med, lo, hi = FS.boot1(ape, pf["scene"].astype(str).to_numpy(object), np.median, B)
    v, vt = pf[f"{arm}_v"].to_numpy(float), pf["vt_sum"].to_numpy(float)
    return {"plates": int(len(ape)), "plate_median": float(med), "plate_lo": float(lo), "plate_hi": float(hi), "plate_mean": float(ape.mean()), "plate_p90": float(np.percentile(ape, 90)),
            "plate_signed_median": float(np.median(pf[f"{arm}_signed"])), "pooled_abs_plate": float(100.0 * np.abs(v - vt).sum() / vt.sum())}


def paired_stats(a, b, vt, scene, B: int) -> dict:
    """Arm `a` minus reference `b` on the same items: difference of the medians of the strict error with the scene-clustered interval and p (the first scorer's boot2), the median of the item-wise
    differences with its interval, and the shares of items improved (error lower), worse (higher) and equal."""
    ea, eb = SP.ape(np.asarray(a, float), vt), SP.ape(np.asarray(b, float), vt)
    sc = np.asarray(scene, object)
    d = FS.boot2(ea, eb, sc, np.median, B)
    m, mlo, mhi = FS.boot1(ea - eb, sc, np.median, B)
    return {"items": int(len(ea)), "plates": int(d["n_scenes"]), "diff": float(d["point"]), "lo": float(d["lo"]), "hi": float(d["hi"]), "p": float(d["p"]), "median_item_diff": float(m), "mid_lo": float(mlo),
            "mid_hi": float(mhi), "improved": float(np.mean(ea < eb)), "worse": float(np.mean(ea > eb)), "equal": float(np.mean(ea == eb))}


def paired_plate_stats(pf: pd.DataFrame, arm: str, ref: str, B: int) -> dict:
    d = FS.boot2(pf[f"{arm}_ape"].to_numpy(float), pf[f"{ref}_ape"].to_numpy(float), pf["scene"].astype(str).to_numpy(object), np.median, B)
    return {"plates": int(d["n"]), "diff": float(d["point"]), "lo": float(d["lo"]), "hi": float(d["hi"]), "p": float(d["p"])}


def compute_tables(pops: dict, B: int, log=print) -> dict:
    res = {"B": int(B), "pops": {}}
    for key, p in pops.items():
        t0 = time.time()
        r = {"label": p["label"], "sensor": p["sensor"], "root": p["root"], "part": p["part"], "plates": int(len(set(p["scene"].tolist()))), "items": int(len(p["vt"])), "found": int(p["found"].sum()),
             "affected_by_cap": int(p["affected"].sum()), "arms": {}, "paired": {}, "plate": {}, "plate_paired": {}}
        for a in ALL_ARMS:
            r["arms"][a] = item_stats(p["arms"][a], p["vt"], p["found"], p["scene"], B)
        for a, ref in (("T2_C1", "R0"), ("C1", "R0"), ("T2_C1", "C1")):
            r["paired"][f"{a}_vs_{ref}"] = paired_stats(p["arms"][a], p["arms"][ref], p["vt"], p["scene"], B)
        if p["pf"] is not None:
            for a in ("R0", "C2", "C1", "T2_C1"):
                r["plate"][a] = plate_stats(p["pf"], a, B)
            for a, ref in (("T2_C1", "R0"), ("C1", "R0"), ("T2_C1", "C1")):
                r["plate_paired"][f"{a}_vs_{ref}"] = paired_plate_stats(p["pf"], a, ref, B)
        res["pops"][key] = r
        log(f"  {key}: {round(time.time() - t0, 1)} s")
    return res


# ------------------------------------------------------------------------------------------------------------------------------ strata (no intervals: point values, counts)
def strata_rows(pop: dict, by: str) -> list:
    f, vt = pop["frame"], pop["vt"]
    key = np.asarray(FC.band_of(vt)).astype(str) if by == "band" else f["family"].astype(str).to_numpy()
    out = []
    order = list(SS.BAND_LABELS) if by == "band" else sorted(set(key))
    for k in order:
        m = key == k
        if not m.any():
            continue
        row = {"population": pop["key"], by: k, "items": int(m.sum()), "found": int(pop["found"][m].sum()), "affected_by_cap": int(pop["affected"][m].sum())}
        for a in ALL_ARMS:
            e = SP.ape(pop["arms"][a][m], vt[m])
            row[f"median_{a}"], row[f"mean_{a}"], row[f"le10_{a}"] = float(np.median(e)), float(e.mean()), float((e <= 10.0).mean())
        row["median_diff_T2_C1_minus_R0"] = row["median_T2_C1"] - row["median_R0"]
        out.append(row)
    return out


# ------------------------------------------------------------------------------------------------------------------------------ identity checks
def _add(checks: list, cid: str, claim: str, ok, **detail):
    checks.append({"id": cid, "claim": claim, "ok": bool(ok), **detail})


def _close(a, b, tol=TOL_ABS) -> bool:
    return bool(np.isfinite(a) and np.isfinite(b) and abs(float(a) - float(b)) <= tol)


def _max_abs(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.max(np.abs(a - b))) if len(a) else 0.0


def check_hashes(checks: list) -> None:
    reg = registered_hashes()
    mod = sha256_file(REPO / "pipeline/eval/fullplates_thin.py")
    tab = sha256_file(REPO / "results/fullplates/thin/prior_table.csv")
    _add(checks, "iii.module", "pipeline/eval/fullplates_thin.py has the sha256 that docs/FULL_PLATES_THIN.md registers", mod == reg["module"], registered=reg["module"], found=mod)
    _add(checks, "iii.table", "the prior table has the sha256 that docs/FULL_PLATES_THIN.md registers and the module's constant TABLE_SHA256", tab == reg["table"] == TH.TABLE_SHA256, registered=reg["table"],
         found=tab, module_constant=TH.TABLE_SHA256)


def check_counts(checks: list, chain, pops: dict) -> None:
    s = chain.summary
    ok = (s["fit_items"] == {"main": 695, "v3b_nom": 695} and s["hold_items"] == {"main": 514, "v3b_nom": 514} and s["val_items"] == 381 and s["val_plates"] == 95 and len(s["hold_families"]) == 11
          and all(pops[f"P1_{x}_all"]["frame"].shape[0] == 1209 and len(set(pops[f"P1_{x}_all"]["scene"].tolist())) == 285 for x in ("ip", "v3b")))
    _add(checks, "iv.counts", "the populations have the declared sizes: 285 plates and 1209 items (695 outside + 514 inside the 11 held-out families) per sensor model; 95 validation plates with 381 items", ok,
         fit_items=s["fit_items"], hold_items=s["hold_items"], val_items=s["val_items"], val_plates=s["val_plates"], hold_families=len(s["hold_families"]))
    for x in ("ip", "v3b"):
        whole, fit, hold = (pops[f"P1_{x}_{k}"] for k in ("all", "fit", "hold"))
        ka, kf, kh = (_keys(p) for p in (whole, fit, hold))
        same = True
        for arm in ("R0", "C2", "C1", "CV", "T2_C1"):
            w = _keyed(whole, arm)
            parts = pd.concat([_keyed(fit, arm), _keyed(hold, arm)])
            same = same and bool(parts.index.is_unique and set(parts.index) == set(w.index) and np.array_equal(parts.reindex(w.index).to_numpy(), w.to_numpy()))
        _add(checks, f"iv.partition_{x}", f"the two parts partition the first sealed set under the {x} model (disjoint, 695 + 514 = 1209) and every arm's volumes on the parts are those on the whole", len(kf) + len(kh) == len(ka) and not (kf & kh) and (kf | kh) == ka and same,
             fit=len(kf), hold=len(kh), whole=len(ka))


def _keys(pop: dict) -> set:
    s = pop["cell"].src
    return set(zip(s["scene"].astype(str), s["gid"].astype(int)))


def _keyed(pop: dict, arm: str) -> pd.Series:
    s = pop["cell"].src
    return pd.Series(pop["arms"][arm], index=pd.MultiIndex.from_arrays([s["scene"].astype(str), s["gid"].astype(int)]))


def check_published(checks: list, pop: dict, pub_rel: str, tag: str, B: int) -> None:
    """(i): R0 of the population equals the first scorer's published rows (per item, per plate) and its sealed summary (point values and, with the same bootstrap, the intervals)."""
    pub_dir = REPO / pub_rel
    it, sc = FC.read_published(pub_dir)
    summ = json.load(open(pub_dir / "summary.json"))["absolute"]["FROZEN1"]
    f = pop["frame"]
    ape = SP.ape(pop["arms"]["R0"], pop["vt"])
    mine = pd.DataFrame({"scene": f["scene"].astype(str).to_numpy(), "vt": pop["vt"], "ape": ape, "v": pop["arms"]["R0"], "found": pop["found"]})
    mine["gid"] = pop["cell"].src["gid"].astype(int).to_numpy()
    j = mine.merge(it[["scene", "gid", "ape", "V_hat", "found"]].rename(columns={"ape": "ape_pub", "found": "found_pub"}), on=["scene", "gid"], how="outer", indicator=True)
    keys_ok = bool((j["_merge"] == "both").all()) and not mine.duplicated(["scene", "gid"]).any()
    d_ape = _max_abs(j["ape"], j["ape_pub"]) if keys_ok else float("inf")
    found_ok = bool(keys_ok and (j["found"].astype(int).to_numpy() == j["found_pub"].astype(int).to_numpy()).all())
    fnd = j[j["found"].fillna(False).astype(bool)] if keys_ok else j.iloc[:0]
    rel_v = float(np.max(np.abs(fnd["v"].to_numpy(float) - fnd["V_hat"].to_numpy(float)) / np.maximum(np.abs(fnd["v"].to_numpy(float)), 1e-12))) if keys_ok and len(fnd) else float("inf")
    _add(checks, f"i.items_{tag}", f"R0 per item equals the first scorer's published rows ({pub_rel}): same {len(it)} items, same found flags, strict error equal to {TOL_ABS}, volumes of found items equal (relative 1e-9)",
         keys_ok and found_ok and d_ape <= TOL_ABS and rel_v <= 1e-9, items=int(len(mine)), published_items=int(len(it)), max_abs_diff_ape=d_ape, max_rel_diff_volume=rel_v)
    pf = pop["pf"]
    pj = pf.set_index("scene")["R0_ape"]
    ps = sc.set_index("scene")["tot_v_ape"]
    same_plates = bool(set(pj.index) == set(ps.index))
    d_plate = _max_abs(pj.reindex(ps.index), ps) if same_plates else float("inf")
    _add(checks, f"i.plates_{tag}", f"R0 per plate total equals the first scorer's published tot_v_ape ({pub_rel}): {len(ps)} plates, absolute difference at most {TOL_ABS}", same_plates and d_plate <= TOL_ABS, plates=int(len(pj)),
         published_plates=int(len(ps)), max_abs_diff=d_plate)
    st = item_stats(pop["arms"]["R0"], pop["vt"], pop["found"], pop["scene"], B_DEFAULT)      # the sealed intervals are B = 10 000 whatever B the tables use
    pl = plate_stats(pf, "R0", B_DEFAULT)
    sg = summ["median_signed_found"][0]
    ok = (st["items"] == summ["n_items"] and st["plates"] == summ["n_scenes"] and _close(st["median"], summ["median_ape"][0]) and _close(st["lo"], summ["median_ape"][1]) and _close(st["hi"], summ["median_ape"][2])
          and _close(st["le10"], summ["share_ape_le_10"]) and _close(st["mean_cap100"], summ["mean_ape_cap100"]) and _close(st["p90"], summ["p90_ape"]) and _close(st["signed_median_found"], sg)
          and _close(pl["plate_median"], summ["per_scan_volume_ape"][0]) and _close(pl["plate_lo"], summ["per_scan_volume_ape"][1]) and _close(pl["plate_hi"], summ["per_scan_volume_ape"][2]))
    _add(checks, f"i.sealed_{tag}", f"R0 on {st['items']} items and {st['plates']} plates equals the sealed value of frozen configuration 1 ({pub_rel}/summary.json): median and its interval, share within 10 %, mean (cap 100), 90th percentile, "
         "signed median of found items, median plate-total error and its interval, to 1e-9 (the intervals come from the same bootstrap, B = 10 000)", ok,
         median=st["median"], sealed_median=summ["median_ape"][0], interval=[st["lo"], st["hi"]], sealed_interval=summ["median_ape"][1:], le10=st["le10"], sealed_le10=summ["share_ape_le_10"],
         mean_cap100=st["mean_cap100"], sealed_mean_cap100=summ["mean_ape_cap100"], p90=st["p90"], sealed_p90=summ["p90_ape"], signed_median_found=st["signed_median_found"], sealed_signed=sg,
         plate_median=pl["plate_median"], sealed_plate_median=summ["per_scan_volume_ape"][0], plate_interval=[pl["plate_lo"], pl["plate_hi"]], sealed_plate_interval=summ["per_scan_volume_ape"][1:])
    printed = {**FC.PRINTED_EXTRA.get(pop["root"], {}), **FC.PRINTED.get(pop["root"], {})}
    if printed:
        pr = {"median_ape": st["median"], "median_signed": st["signed_median_found"], "plate_total_median": pl["plate_median"], "missed_pct": 100.0 * st["missed"] / st["items"], "share_le_10_pct": 100.0 * st["le10"],
              "p90_ape": st["p90"]}
        _add(checks, f"i.printed_{tag}", "the values the documents print for this set (stage 2's PRINTED tables: median, signed median, plate-total median, missed share, share within 10 %, 90th percentile) are the rounded values of this R0",
             all(FC.printed_ok(pr[k], v, nd) for k, (v, nd) in printed.items()), **{k: [pr[k], v] for k, (v, nd) in printed.items()})


def _cmp_cols(row: pd.Series, got: dict, cols) -> tuple:
    bad = {c: (float(row[c]), float(got[c])) for c in cols if not (_close(row[c], got[c]) or (pd.isna(row[c]) and not np.isfinite(got[c])))}
    return (not bad), bad


STAT_COLS = ("n", "n_found", "n_affected", "med_x", "med_t", "mean_x", "mean_t", "p90_x", "p90_t", "signed_x", "signed_t", "aff_med_x", "aff_med_t", "aff_mean_x", "aff_mean_t", "aff_diff", "n_worse10")


def check_stage4_cells(checks: list, pops: dict, cells: pd.DataFrame, cell_of: dict, cid: str, tag: str) -> None:
    """(ii): T2(C1) and T2(C2) against their bases C1 and C2 on a cell: the module's own `compare_arm` on this run's volumes equals the committed row of `cells` (cells4.csv or hold4_cells.csv)."""
    bad_all, n = {}, 0
    for pkey, clab in cell_of.items():
        p = pops[pkey]
        for arm, base in (("T2_C1", "C1"), ("T2_C2", "C2")):
            row = cells[(cells["arm"] == arm) & (cells["cell"] == clab)]
            if len(row) != 1:
                bad_all[f"{pkey}/{arm}"] = "no or several committed rows"
                continue
            tarm = p["cell"].outs[arm]
            got = TH.compare_arm(p["vt"], p["found"], p["cell"].outs[base], tarm)
            ok, bad = _cmp_cols(row.iloc[0], got, STAT_COLS)
            n += 1
            if not ok:
                bad_all[f"{pkey}/{arm}"] = bad
    _add(checks, cid, f"C1, C2, T2(C1), T2(C2) on {', '.join(cell_of.values())}: n, found, affected, median / mean / 90th percentile / signed median of base and arm and the statistics on the affected items equal the committed rows ({tag})",
         not bad_all and n == 2 * len(cell_of), compared_rows=n, mismatches=bad_all)


def check_rows_thin(checks: list, pops: dict) -> None:
    rt = pd.read_csv(REPO / "results/fullplates/thin/rows_thin.csv.gz", dtype={"scene": str, "family": str}, low_memory=False)
    worst, bad = 0.0, {}
    for pkey, clab in (("P1_ip_fit", "K/ip"), ("P1_v3b_fit", "K/v3b"), ("P2_val", "K/val")):
        p, d = pops[pkey], rt[rt["cell"] == clab].reset_index(drop=True)
        same = (len(d) == len(p["frame"])) and (d["scene"].to_numpy() == p["frame"]["scene"].to_numpy()).all() and np.allclose(d["vt"].to_numpy(float), p["vt"], rtol=1e-12, atol=0) and (d["true_name"].fillna("").to_numpy() == p["frame"]["true_name"].to_numpy()).all()
        if not same:
            bad[clab] = "rows differ in number or order"
            continue
        for col, arm in (("R0", "R0"), ("C2", "C2"), ("C1", "C1"), ("T2_C1", "T2_C1")):
            mine = p["cell"].outs[arm]
            rel = float(np.max(np.abs(mine - d[col].to_numpy(float)) / np.maximum(np.abs(mine), 1e-12)))
            worst = max(worst, rel)
            if rel > TOL_REL_ROW:
                bad[f"{clab}/{col}"] = rel
        if not (p["cell"].aff["T2_C1"] == d["aff_T2_C1"].astype(bool).to_numpy()).all():
            bad[f"{clab}/aff_T2_C1"] = "affected flags differ"
    _add(checks, "ii.rows_thin", "R0, C2, C1 and T2(C1) per item on the 695 items of each sensor model and on the 381 validation items equal stage 4's committed rows (rows_thin.csv.gz), relative difference at most 1e-9, same affected flags",
         not bad, max_rel_diff=worst, mismatches=bad)


def check_val_plates(checks: list, pops: dict) -> None:
    pv = pd.read_csv(REPO / "results/fullplates/thin/plates4_K_val.csv")
    pv = pv[(pv["group"] == "all") & (pv["cell"] == "K/val")].set_index("arm")
    pf = pops["P2_val"]["pf"]
    bad = {}
    for arm in ("R0", "C2", "C1", "T2_C1"):
        ape, sg = pf[f"{arm}_ape"].to_numpy(float), pf[f"{arm}_signed"].to_numpy(float)
        got = {"n_plates": len(ape), "median_ape": float(np.median(ape)), "median_signed": float(np.median(sg)), "mean_ape": float(np.mean(ape))}
        for c, g in got.items():
            if not _close(pv.loc[arm, c], g):
                bad[f"{arm}/{c}"] = (float(pv.loc[arm, c]), g)
    _add(checks, "ii.val_plates", "the plate totals of the 95 validation plates (R0, C2, C1, T2(C1)): number, median, signed median and mean equal stage 4's committed table (plates4_K_val.csv)", not bad, mismatches=bad)


def check_hold_plates(checks: list, pops: dict) -> None:
    hp = pd.read_csv(REPO / "results/fullplates/thin/hold4_plates.csv", dtype={"scene": str})
    bad, n = {}, 0
    for pkey, clab in (("P1_ip_all", "K/ip"), ("P1_v3b_all", "K/v3b")):
        pf = pops[pkey]["pf"].set_index("scene")
        for arm in ("R0", "C2", "C1", "T2_C1"):
            d = hp[(hp["cell"] == clab) & (hp["arm"] == arm)].set_index("scene")
            n += 1
            if set(d.index) != set(pf.index):
                bad[f"{clab}/{arm}"] = "different plates"
                continue
            for c, mine in (("vt_sum", pf["vt_sum"]), ("v", pf[f"{arm}_v"]), ("ape", pf[f"{arm}_ape"])):
                if _max_abs(d[c].reindex(pf.index), mine) > TOL_ABS:
                    bad[f"{clab}/{arm}/{c}"] = _max_abs(d[c].reindex(pf.index), mine)
    _add(checks, "ii.hold_plates", "the plate totals of all 285 plates of the first sealed set (R0, C2, C1, T2(C1), both sensor models): true total, estimated total and error equal the committed held-out step (hold4_plates.csv)", not bad and n == 8,
         compared_blocks=n, mismatches=bad)


def check_hold_affected(checks: list, pops: dict) -> None:
    ha = pd.read_csv(REPO / "results/fullplates/thin/hold4_affected.csv", dtype={"scene": str})
    bad = {}
    for pkey, clab in (("P1_ip_hold", "K/ip"), ("P1_v3b_hold", "K/v3b")):
        p = pops[pkey]
        d = ha[(ha["arm"] == "T2_C1") & (ha["cell"] == clab)].sort_values(["scene", "vt"]).reset_index(drop=True)
        m = p["affected"]
        f = p["frame"][m].assign(ape_x=SP.ape(p["arms"]["C1"][m], p["vt"][m]), ape_t=SP.ape(p["arms"]["T2_C1"][m], p["vt"][m])).sort_values(["scene", "vt"]).reset_index(drop=True)
        if len(d) != len(f) or (d["scene"].to_numpy() != f["scene"].to_numpy()).any() or (d["name"].fillna("").to_numpy() != f["name"].to_numpy()).any() or _max_abs(d["ape_x"], f["ape_x"]) > TOL_ABS or _max_abs(d["ape_t"], f["ape_t"]) > TOL_ABS:
            bad[clab] = {"committed": int(len(d)), "mine": int(len(f))}
    _add(checks, "ii.hold_affected", "the held-out items that T2(C1) changes (same plates, names, errors before and after) equal the committed list (hold4_affected.csv)", not bad, mismatches=bad)


def identity_checks(chain, prior, pops: dict, B: int) -> list:
    checks: list = []
    check_hashes(checks)
    check_counts(checks, chain, pops)
    for key, pub, tag in (("P1_ip_all", "results/confirm/main", "ip"), ("P1_v3b_all", "results/confirm/v3b_nom", "v3b"), ("P2_val", "results/frozen/val", "val")):
        check_published(checks, pops[key], pub, tag, B)
    cells4 = pd.read_csv(THIN / "cells4.csv")
    check_stage4_cells(checks, pops, cells4, {"P1_ip_fit": "K/ip", "P1_v3b_fit": "K/v3b", "P2_val": "K/val"}, "ii.cells_fit", "the 695 items and the validation plates (cells4.csv)")
    check_rows_thin(checks, pops)
    check_val_plates(checks, pops)
    check_stage4_cells(checks, pops, pd.read_csv(THIN / "hold4_cells.csv"), {"P1_ip_hold": "K/ip", "P1_v3b_hold": "K/v3b"}, "ii.cells_hold", "the 514 held-out items (hold4_cells.csv)")
    check_hold_plates(checks, pops)
    check_hold_affected(checks, pops)
    return checks


def require_identity(checks: list) -> None:
    failed = [c for c in checks if not c["ok"]]
    if failed:
        raise BenchError("identity check(s) failed, nothing is computed: " + "; ".join(f"{c['id']}: {c['claim'][:90]}" for c in failed))


# ------------------------------------------------------------------------------------------------------------------------------ the planner's expectations (a) to (f), judged mechanically
def expectations(res: dict) -> list:
    ip, v3b, val = res["pops"]["P1_ip_all"], res["pops"]["P1_v3b_all"], res["pops"]["P2_val"]
    out = []
    a_ip, a_v3b = ip["arms"]["T2_C1"]["median"], v3b["arms"]["T2_C1"]["median"]
    out.append({"id": "a", "text": "T2(C1) on all 1209 items: median error 14.3 to 15.6 % (iPhone model) and 16.8 to 18.3 % (second sensor model)", "values": {"T2(C1) median, iPhone model": a_ip, "T2(C1) median, second sensor model": a_v3b},
                "held": bool(14.3 <= a_ip <= 15.6 and 16.8 <= a_v3b <= 18.3)})
    d = ip["paired"]["T2_C1_vs_R0"]
    out.append({"id": "b", "text": "paired difference T2(C1) minus R0 on all 1209 items, iPhone model: between -6.0 and -3.5 points, scene-clustered interval excluding 0", "values": {"difference of medians": d["diff"], "interval low": d["lo"], "interval high": d["hi"]},
                "held": bool(-6.0 <= d["diff"] <= -3.5 and (d["hi"] < 0 or d["lo"] > 0))})
    r_le, t_le = 100 * ip["arms"]["R0"]["le10"], 100 * ip["arms"]["T2_C1"]["le10"]
    out.append({"id": "c", "text": "share of items within 10 % (iPhone model, 1209 items): R0 at the sealed 29.8 %, T2(C1) between 33 and 40 %", "values": {"R0 within 10 %": r_le, "T2(C1) within 10 %": t_le}, "held": bool(abs(r_le - 29.8) <= 0.05 + 1e-9 and 33.0 <= t_le <= 40.0)})
    r_pl, t_pl = ip["plate"]["R0"]["plate_median"], ip["plate"]["T2_C1"]["plate_median"]
    out.append({"id": "d", "text": "error of the plate's total volume, first sealed set, iPhone model: R0 at the sealed 14.1 %, T2(C1) between 9.0 and 12.5 %", "values": {"R0 plate-total median": r_pl, "T2(C1) plate-total median": t_pl},
                "held": bool(abs(r_pl - 14.1) <= 0.05 + 1e-9 and 9.0 <= t_pl <= 12.5),
                "reading": ((f"the arm's value, {t_pl:.2f} %, lies below the declared range of 9.0 to 12.5 %: the plate total improved more than the planner expected" if t_pl < 9.0
                             else f"the arm's value, {t_pl:.2f} %, lies above the declared range of 9.0 to 12.5 %") if not (9.0 <= t_pl <= 12.5) else "")})
    r_m, t_m = ip["arms"]["R0"]["mean"], ip["arms"]["T2_C1"]["mean"]
    fall_strict, fall_cap = r_m - t_m, ip["arms"]["R0"]["mean_cap100"] - ip["arms"]["T2_C1"]["mean_cap100"]
    h_strict, h_cap = bool(fall_strict >= 8.0), bool(fall_cap >= 8.0)
    out.append({"id": "e", "text": "mean error per item on all 1209 items, iPhone model: T2(C1) at least 8 points below R0", "values": {"R0 mean": r_m, "T2(C1) mean": t_m, "fall": fall_strict, "R0 mean capped at 100": ip["arms"]["R0"]["mean_cap100"], "T2(C1) mean capped at 100": ip["arms"]["T2_C1"]["mean_cap100"]},
                "held": h_strict if h_strict == h_cap else None,
                "verdict": (f"not decidable as declared: it {'holds' if h_strict else 'fails'} with the mean of stages 2 and 4 (uncapped; the planner derived the expectation from those tables), a fall of {fall_strict:.2f} points, "
                            f"and {'holds' if h_cap else 'fails'} with the first scorer's mean capped at 100, a fall of {fall_cap:.2f} points") if h_strict != h_cap else ""})
    c1, t2 = val["arms"]["C1"], val["arms"]["T2_C1"]
    same = bool(val["affected_by_cap"] == 0 and c1["median"] == t2["median"] and val["plate"]["C1"]["plate_median"] == val["plate"]["T2_C1"]["plate_median"])
    out.append({"id": "f", "text": "on the validation plates the cap changes no item, so T2(C1) equals C1 there (7.8 % per item, 5.3 % per plate total)",
                "values": {"items changed by the cap": val["affected_by_cap"], "C1 median per item": c1["median"], "T2(C1) median per item": t2["median"], "C1 plate-total median": val["plate"]["C1"]["plate_median"], "T2(C1) plate-total median": val["plate"]["T2_C1"]["plate_median"]},
                "held": bool(same and round(c1["median"], 1) == 7.8 and round(val["plate"]["C1"]["plate_median"], 1) == 5.3)})
    return out


# ------------------------------------------------------------------------------------------------------------------------------ markdown blocks
def _f(x, nd=1) -> str:
    return "n/a" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{nd}f}"


def _pc(x, nd=1) -> str:
    return "n/a" if x is None or not np.isfinite(x) else f"{100.0 * x:.{nd}f}"


ERROR_TEXT = ("Error: strict, 100 |V / V_true - 1| per item (V = the arm's volume, a missed item has volume 0 and counts 100 %). Interval: 95 % percentile bootstrap, plates (scenes) as clusters, B = 10 000, "
              "the first scorer's routine and seed (`np.random.default_rng(0)` afresh in every call, so every interval uses the same draws).")


def table_items(res: dict, key: str, arms=ALL_ARMS) -> str:
    r = res["pops"][key]
    lines = ["| Arm | Plates | Items (found / missed) | Median error, % [95 % interval] | Mean, % | 75th percentile, % | 90th percentile, % | Signed median, % (found items) | Within 10 % | Within 20 % |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for a in arms:
        s = r["arms"][a]
        lines.append(f"| {ARM_NAME[a]} | {s['plates']} | {s['items']} ({s['found']} / {s['missed']}) | {_f(s['median'])} [{_f(s['lo'])}, {_f(s['hi'])}] | {_f(s['mean'])} | {_f(s['p75'])} | {_f(s['p90'])} | "
                     f"{_f(s['signed_median_found'])} | {_pc(s['le10'])} % | {_pc(s['le20'])} % |")
    return "\n".join(lines)


def caption(res: dict, key: str, text: str) -> str:
    r = res["pops"][key]
    return f"**{text}** ({r['plates']} plates, {r['items']} items; the cap changes {r['affected_by_cap']} of them). Label: DEVELOPMENT (descriptive, not the confirmatory test). {ERROR_TEXT}"


POP_TEXT = {"P1_ip_all": "Population 1, the first sealed set, all scored items, iPhone LiDAR model", "P1_v3b_all": "Population 1, the first sealed set, all scored items, second sensor model (nominal)",
            "P2_val": "Population 2, the validation plates, iPhone LiDAR model", "P1_ip_fit": "Population 1, part outside the 11 held-out families, iPhone LiDAR model",
            "P1_ip_hold": "Population 1, part inside the 11 held-out families, iPhone LiDAR model", "P1_v3b_fit": "Population 1, part outside the 11 held-out families, second sensor model",
            "P1_v3b_hold": "Population 1, part inside the 11 held-out families, second sensor model"}


def block_headline(res: dict) -> str:
    out = ["Automatic chain: the chain's own masks and names, low-ring capture (T2). Arms: R0 = the shipped gate, C1 = the blend (0.75 plane closing, 0.25 carving, in log volume), T2(C1) = the blend with the thin-sheet cap, "
           "class S2 (stage 4). Rows of the three tables below are the populations 1 and 2 of the declaration.", ""]
    for key in ("P1_ip_all", "P1_v3b_all", "P2_val"):
        out += [caption(res, key, POP_TEXT[key]), "", table_items(res, key, ARMS), ""]
    return "\n".join(out).rstrip()


def block_parts(res: dict) -> str:
    out = []
    for key in ("P1_ip_fit", "P1_ip_hold", "P1_v3b_fit", "P1_v3b_hold"):
        out += [caption(res, key, POP_TEXT[key]), "", table_items(res, key, ARMS), ""]
    return "\n".join(out).rstrip()


def block_context(res: dict) -> str:
    out = ["The two arms below are context only (C2 = plane closing, CV = carving); the blend C1 is built from them.", ""]
    for key in ("P1_ip_all", "P1_v3b_all", "P2_val"):
        out += [caption(res, key, POP_TEXT[key] + ", context arms"), "", table_items(res, key, ("R0",) + CONTEXT_ARMS), ""]
    return "\n".join(out).rstrip()


def block_paired(res: dict) -> str:
    out = ["Paired on the same items (the arm minus the reference): the difference of the two medians of the strict error with its scene-clustered 95 % interval and p (the first scorer's `boot2`), the median of the item-wise "
           "differences with its interval, and the shares of items whose error is lower (improved), higher (worse) or equal. Negative differences favour the first arm.", "",
           "| Population | Comparison | Items | Plates | Difference of medians, points [95 % interval] | Median of item differences, points [95 % interval] | Improved | Worse | Equal |", "|---|---|---|---|---|---|---|---|---|"]
    for key in ("P1_ip_all", "P1_v3b_all", "P1_ip_fit", "P1_ip_hold", "P1_v3b_fit", "P1_v3b_hold", "P2_val"):
        for cmp_ in ("T2_C1_vs_R0", "C1_vs_R0", "T2_C1_vs_C1"):
            s = res["pops"][key]["paired"][cmp_]
            a, ref = cmp_.split("_vs_")
            out.append(f"| {POP_TEXT[key]} | {ARM_NAME[a].split(' (')[0]} minus {ARM_NAME[ref].split(' (')[0]} | {s['items']} | {s['plates']} | {_f(s['diff'])} [{_f(s['lo'])}, {_f(s['hi'])}] | "
                       f"{_f(s['median_item_diff'])} [{_f(s['mid_lo'])}, {_f(s['mid_hi'])}] | {_pc(s['improved'])} % | {_pc(s['worse'])} % | {_pc(s['equal'])} % |")
    return "\n".join(out)


def block_plates(res: dict) -> str:
    out = ["Per plate: the error of the plate's total volume, 100 |sum V / sum V_true - 1| over all kept chain items of the plate (extras included, a missed item adds 0) against the plate's true total, as stage 2 defined it on the "
           "validation plates; the interval resamples plates. The pooled absolute error is the sum over plates of |estimated total - true total| over the sum of the true totals. The plates of the first sealed set hold items "
           "of both parts (inside and outside the held-out families), so a plate total exists for the whole set only.", "",
           "| Population | Arm | Plates | Median plate-total error, % [95 % interval] | Mean, % | 90th percentile, % | Signed median, % | Pooled absolute error, % |", "|---|---|---|---|---|---|---|---|"]
    for key in ("P1_ip_all", "P1_v3b_all", "P2_val"):
        for a in ("R0", "C2", "C1", "T2_C1"):
            s = res["pops"][key]["plate"][a]
            out.append(f"| {POP_TEXT[key]} | {ARM_NAME[a]} | {s['plates']} | {_f(s['plate_median'])} [{_f(s['plate_lo'])}, {_f(s['plate_hi'])}] | {_f(s['plate_mean'])} | {_f(s['plate_p90'])} | {_f(s['plate_signed_median'])} | {_f(s['pooled_abs_plate'])} |")
    out += ["", "Paired differences of the plate-total error (the arm minus the reference, difference of medians over plates):", "", "| Population | Comparison | Plates | Difference, points [95 % interval] |", "|---|---|---|---|"]
    for key in ("P1_ip_all", "P1_v3b_all", "P2_val"):
        for cmp_ in ("T2_C1_vs_R0", "C1_vs_R0", "T2_C1_vs_C1"):
            s = res["pops"][key]["plate_paired"][cmp_]
            a, ref = cmp_.split("_vs_")
            out.append(f"| {POP_TEXT[key]} | {ARM_NAME[a].split(' (')[0]} minus {ARM_NAME[ref].split(' (')[0]} | {s['plates']} | {_f(s['diff'])} [{_f(s['lo'])}, {_f(s['hi'])}] |")
    return "\n".join(out)


def block_identity(checks: list) -> str:
    out = ["| Check | What is compared | Result |", "|---|---|---|"]
    for c in checks:
        out.append(f"| {c['id']} | {c['claim']} | {'passed' if c['ok'] else 'FAILED'} |")
    return "\n".join(out)


def block_sources(recs: list) -> str:
    out = ["| File | Last commit | sha256 (first 16 characters) |", "|---|---|---|"]
    for r in recs:
        out.append(f"| `{r['path']}` | {r['commit']} | {r['sha256'][:16]} |")
    return "\n".join(out)


def block_s2(prior) -> str:
    names = prior.names_in("S2")
    return ("The cap of T2 applies only to items whose chain name is in class S2 of the frozen prior table (stage 4): " + ", ".join(f"\"{n}\"" for n in names) + f" ({len(names)} names). "
            "For such an item whose size is that of one piece the volume is at most its footprint times the typical thickness of the sheet; every other item keeps the blend's volume.")


def block_expect(exps: list) -> str:
    out = ["| Expectation | Statement | Values | Verdict |", "|---|---|---|---|"]
    for e in exps:
        vals = ", ".join(f"{k} {_f(v, 2) if isinstance(v, float) else v}" for k, v in e["values"].items())
        verdict = e.get("verdict") or (("held" if e["held"] else "failed") + (("; " + e["reading"]) if e.get("reading") else ""))
        out.append(f"| ({e['id']}) | {e['text']} | {vals} | {verdict} |")
    return "\n".join(out)


def block_strata(rows: list, by: str, pops=("P1_ip_all",), only_changed: bool = False) -> str:
    out = [f"| Population | {by.capitalize()} | Items | Cap changes | Median R0, % | Median C1, % | Median T2(C1), % | T2(C1) minus R0, points |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["population"] in pops and (not only_changed or r["affected_by_cap"] > 0):
            out.append(f"| {POP_TEXT[r['population']]} | {r[by]} | {r['items']} | {r['affected_by_cap']} | {_f(r['median_R0'])} | {_f(r['median_C1'])} | {_f(r['median_T2_C1'])} | {_f(r['median_diff_T2_C1_minus_R0'])} |")
    return "\n".join(out)


def splice(doc: str, name: str, content: str) -> str:
    start, end = f"<!-- block: {name} -->", f"<!-- end: {name} -->"
    if doc.count(start) != 1 or doc.count(end) != 1:
        raise BenchError(f"the document needs exactly one '{start}' and one '{end}' marker")
    i, j = doc.index(start), doc.index(end)
    if j < i:
        raise BenchError(f"the markers of block {name} are in the wrong order")
    return doc[: i + len(start)] + "\n" + content.strip("\n") + "\n" + doc[j:]


# ------------------------------------------------------------------------------------------------------------------------------ outputs
def _jsonable(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def flat_rows(res: dict) -> tuple:
    head, paired, plates = [], [], []
    for key, r in res["pops"].items():
        for a, s in r["arms"].items():
            head.append({"population": key, "sensor": r["sensor"], "part": r["part"], "arm": a, **s, "affected_by_cap": r["affected_by_cap"] if a == "T2_C1" else 0})
        for c, s in r["paired"].items():
            paired.append({"population": key, "comparison": c, **s})
        for a, s in r["plate"].items():
            plates.append({"population": key, "arm": a, **s})
        for c, s in r["plate_paired"].items():
            paired.append({"population": key, "comparison": "plates:" + c, **{k: v for k, v in s.items()}})
    return pd.DataFrame(head), pd.DataFrame(paired), pd.DataFrame(plates)


def item_rows(pops: dict) -> pd.DataFrame:
    parts = []
    for key in ("P1_ip_all", "P1_v3b_all", "P2_val"):
        p = pops[key]
        f = p["frame"]
        parts.append(pd.DataFrame({"population": key, "scene": f["scene"].to_numpy(), "family": f["family"].to_numpy(), "name": f["name"].to_numpy(), "true_name": f["true_name"].to_numpy(), "vt": p["vt"],
                                   "found": p["found"].astype(int), **{a: p["arms"][a] for a in ALL_ARMS}, "cap_changes_item": p["affected"].astype(int)}))
    return pd.concat(parts, ignore_index=True)


def run(B: int, out: Path, doc_path: Path | None, identity_only: bool = False, log=print) -> dict:
    t0 = time.time()
    recs = source_records()
    prior, chain = load_inputs()
    pops = build_pops(chain, prior)
    log(f"populations built ({round(time.time() - t0, 1)} s); identity checks (B = {B})")
    checks = identity_checks(chain, prior, pops, B)
    for c in checks:
        log(f"  [{'ok' if c['ok'] else 'FAILED'}] {c['id']}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "identity.json").write_text(json.dumps({"B": B, "checks": checks}, indent=1, default=_jsonable))
    require_identity(checks)
    if identity_only:
        return {"checks": checks}
    log("tables")
    res = compute_tables(pops, B, log)
    exps = expectations(res)
    strata = {by: [r for p in pops if p in ("P1_ip_all", "P1_v3b_all", "P2_val") for r in strata_rows(pops[p], by)] for by in ("band", "family")}
    head, paired, plates = flat_rows(res)
    head.to_csv(out / "headline.csv", index=False)
    paired.to_csv(out / "paired.csv", index=False)
    plates.to_csv(out / "plates.csv", index=False)
    pd.DataFrame(strata["band"]).to_csv(out / "bands.csv", index=False)
    pd.DataFrame(strata["family"]).to_csv(out / "families.csv", index=False)
    item_rows(pops).to_csv(out / "items_best_arm.csv.gz", index=False)
    pd.concat([pops[k]["pf"].assign(population=k) for k in ("P1_ip_all", "P1_v3b_all", "P2_val")], ignore_index=True)[["population", "scene", "vt_sum"] + [f"{a}_{s}" for a in ("R0", "C2", "C1", "T2_C1") for s in ("v", "ape", "signed")]].to_csv(out / "plates_per_plate.csv", index=False)
    code = {"generator_sha256": sha256_file(Path(__file__)), "git_head": git("rev-parse", "--short=12", "HEAD")}
    bench = {"B": B, "code": code, "sources": recs, "checks": checks, "tables": res, "expectations": exps, "label": "development, descriptive; simulated scans only"}
    (out / "bench.json").write_text(json.dumps(bench, indent=1, default=_jsonable))
    if doc_path is not None:
        text = Path(doc_path).read_text()
        missing = [b for b in REQUIRED_BLOCKS if f"<!-- block: {b} -->" not in text]
        if missing:
            raise BenchError(f"the document lacks the block(s) {missing}")
        blocks = {"bench_s2": block_s2(prior), "bench_sources": block_sources(recs), "bench_identity": block_identity(checks), "bench_headline": block_headline(res), "bench_parts": block_parts(res), "bench_context": block_context(res),
                  "bench_paired": block_paired(res), "bench_plates": block_plates(res), "bench_expect": block_expect(exps),
                  "bench_bands": block_strata(strata["band"], "band", ("P1_ip_all", "P1_v3b_all", "P2_val")), "bench_families": block_strata(strata["family"], "family", ("P1_ip_all", "P1_v3b_all"), only_changed=True)}
        for name, content in blocks.items():
            if f"<!-- block: {name} -->" in text:
                text = splice(text, name, content)
        Path(doc_path).write_text(text)
    log(f"done in {round(time.time() - t0, 1)} s")
    return bench


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--B", type=int, default=B_DEFAULT)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--doc", type=Path, default=DOC)
    ap.add_argument("--no-doc", action="store_true")
    ap.add_argument("--identity-only", action="store_true")
    a = ap.parse_args(argv)
    run(a.B, a.out, None if a.no_doc else a.doc, a.identity_only)
    return 0


if __name__ == "__main__":
    sys.exit(main())
