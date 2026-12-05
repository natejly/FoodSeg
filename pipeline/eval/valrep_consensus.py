"""VAL repeat captures: the pre-declared three-capture CONSENSUS tables (docs/VAL_REPEAT.md section 8).  NEW file; nothing sealed is edited; no cluster access (reads the committed result files).

The rule (8.1, binding; implemented literally).  The unit is a scored ground-truth item (scene, gid) of the frozen scorer's item rows.  The valid captures of a scene are the existing T2 capture
(capture 1, results/frozen/val; valid by construction for all 95 scenes) plus the repeats that passed the gates (capture 2 = rep2: val_plates_rep2_ok.txt, capture 3 = rep3: val_plates_rep3_ok.txt).
The consensus volume of an item is the MEDIAN of its `V_hat` over the valid captures of its scene (three: the middle value; two: their mean).  A capture that misses the item contributes
`V_hat` = 0 and a crashed scene 0 for all its items (the scorer's own rows): nothing is dropped.  Error = the scorer's APE, 100 |V_cons / V_g - 1| (signed: 100 (V_cons / V_g - 1)).  The same rule
gives the consensus mass of an item (median of `pred_mass_g`; the mass population is the scored rows of `kcal_pop` scenes) and the consensus per-plate kcal (median over the valid captures of
the predicted plate total `pred_kcal_all` = rows + absorbed fragments + extras, against `true_kcal`, `kcal_pop` plates).

Primary (8.2, 8.3): arm FROZEN1, automatic order, per-item volume APE, the scenes with three valid captures (`val_plates_3valid.txt`), the same items in both columns: the three-capture consensus
against the existing capture alone; statistic = median over items of the APE; contrast = consensus minus existing (negative = better) by `eval.frozen_score.boot2` (paired, scene-clustered,
B = 10 000, default_rng(0) afresh), single-column intervals by `boot1`, both imported UNCHANGED.  The 10 % question is answered in the words of 8.3.
Secondary (8.4, every one of them is computed, none is added): (a) the mean instead of the median; (b) the two-capture consensus (existing + rep2, existing + rep3: the mean of two) on the same
items, and the consensus of what exists (median of three, mean of two) on the 94 scenes of `val_plates_ge2valid.txt`; (c) the same for per-item mass and per-plate kcal; (d) the same for arm CAP
and for the family-M versions (masks first) of both arms, separate rows; (e) descriptive: each capture's own median APE on the three-capture scenes, the correlation of the signed per-item
volume errors between the captures, the spread of `V_hat` across the captures per item (the between-capture standard deviation, as % of the true volume).

    python -m eval.valrep_consensus --existing results/frozen/val --rep2 results/valrep/pipe/rep2 --rep3 results/valrep/pipe/rep3 --rep2-m results/valrep/pipe/rep2_m \
        --rep3-m results/valrep/pipe/rep3_m --lists results/valrep --out results/valrep/consensus [--boot 10000]      (run from pipeline/ with PYTHONPATH=..:. or from the root with PYTHONPATH=pipeline:.)

Outputs: consensus.md (the tables), consensus.json (every number), consensus_items.csv (per family, arm and scored GT item), consensus_scenes.csv (per family, arm and plate).
The script ASSERTS (and records in consensus.json "checks"): the list counts (92 / 366, 94 / 377, 93 / 371, 93 / 372, 95 / 381), the lists' consistency, a row for every listed scene in every
capture it is valid in (and none elsewhere), the truth (V_g, true mass, true kcal) identical across captures, arms and families per item, the scorer's `ape` / `signed` equal to the
recomputation from `V_hat` and `V_g` (1e-6) in every capture, the collector's rows equal to the scorer's, the collector's mass APE and per-plate kcal APE equal to the recomputation, and `kcal_pop`
identical across captures and arms.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from eval import frozen_score as FS
from eval.frozen_score import boot1, boot2          # the scorer's own scene-clustered bootstrap, imported unchanged (8.2)

ARMS = ("FROZEN1", "CAP")                           # FROZEN1 first: the primary arm (8.2)
FAMILIES = ("auto", "M")                            # automatic stage order / masks first (family M, docs/FAMILY_M.md)
CAPTURES = (1, 2, 3)                                # 1 = the existing T2 capture, 2 = rep2, 3 = rep3
METRICS = ("vol", "mass", "kcal")                   # per-item volume APE, per-item mass APE (kcal_pop items), per-plate kcal APE (kcal_pop plates)
LIMIT = 10.0                                        # 8.3
TOL = 1e-6                                          # the checks' tolerance (volume / mass / kcal columns)
B_DEFAULT = FS.B_DEFAULT                            # 10 000

# the lists and their item / scene counts (docs/VAL_REPEAT.md sections 3 and 8; the hand-off's "counts to assert")
LIST_FILES = {"3valid": "val_plates_3valid.txt", "ge2valid": "val_plates_ge2valid.txt", "rep2_ok": "val_plates_rep2_ok.txt", "rep3_ok": "val_plates_rep3_ok.txt"}
EXPECTED_COUNTS = {"3valid": (92, 366), "ge2valid": (94, 377), "rep2_ok": (93, 371), "rep3_ok": (93, 372), "all": (95, 381)}      # name -> (scenes, scored GT items)

# the consensus variants: name -> (scene set, captures used (None = every valid capture of the scene), statistic over the captures); every one is compared with the existing capture alone
VARIANTS = {
    "med3": ("S3", (1, 2, 3), "median"),            # 8.1 / 8.2: the pre-declared consensus (the primary comparison for FROZEN1, automatic order, volume)
    "mean3": ("S3", (1, 2, 3), "mean"),             # 8.4 (a)
    "mean12": ("S3", (1, 2), "mean"),               # 8.4 (b): existing + rep2
    "mean13": ("S3", (1, 3), "mean"),               # 8.4 (b): existing + rep3
    "ge2": ("S2", None, "median"),                  # 8.4 (b): every valid capture (median of three, mean of two) on the 94 scenes
}
SET_LABEL = {"S3": "the scenes with three valid captures (val_plates_3valid.txt)", "S2": "the scenes with at least two valid captures (val_plates_ge2valid.txt)"}
VARIANT_LABEL = {"med3": "consensus: median of three (existing, rep2, rep3)", "mean3": "(a) mean of three", "mean12": "(b) mean of two: existing + rep2", "mean13": "(b) mean of two: existing + rep3",
                 "ge2": "(b) all valid captures (median of three, mean of two), 94 scenes"}
ROW_LABEL = {("auto", "FROZEN1"): "FROZEN1, automatic order", ("auto", "CAP"): "CAP, automatic order", ("M", "FROZEN1"): "FROZEN1, masks first (family M)", ("M", "CAP"): "CAP, masks first (family M)"}
METRIC_LABEL = {"vol": "per-item volume APE (%)", "mass": "per-item mass APE (%), items of kcal_pop plates", "kcal": "per-plate kcal APE (%), kcal_pop plates (one cluster per plate)"}


# ------------------------------------------------------------------------------------------------------------------------------ reading
def read_csv(path) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _num(x):
    return None if x in ("", None) else float(x)


def _gid(r) -> int:
    return int(float(r["gid"]))


def collector_arm(arm: str, family: str) -> str:
    """The arm's name in the collector's tables (eval.valdev_kcal): family-M arms carry the suffix _M there; the scorer's rows (rows_items.csv) name them CAP / FROZEN1 in every root."""
    return arm if family == "auto" else f"{arm}_M"


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def parse_capture(family: str, items: list[dict], scenes: list[dict], kin: list[dict], ksc: list[dict]) -> dict:
    """The rows of ONE capture and family -> {arm: table}.  table["vol"][(scene, gid)]: the scorer's row (V_g, V_hat, ape, signed, found); ["mass"][(scene, gid)]: the collector's scored row (true
    mass / kcal, predicted mass (0 for a missed item), mass_ape, kcal_pop, volume columns for the cross-check); ["plate"][scene]: the collector's plate row; ["status"][scene]: the scorer's status."""
    out = {}
    for arm in ARMS:
        carm = collector_arm(arm, family)
        vol, status, mass, plate = {}, {}, {}, {}
        for r in items:
            if r["arm"] != arm:
                continue
            k = (r["scene"], _gid(r))
            if k in vol:
                raise ValueError(f"duplicate scorer item row: arm {arm} {k}")
            vol[k] = {"V_g": float(r["V_g"]), "V_hat": float(r["V_hat"]), "ape": float(r["ape"]), "signed": float(r["signed"]), "found": int(float(r["found"]))}
        for r in scenes:
            if r["arm"] == arm:
                status[r["scene"]] = r["status"]
        for r in kin:
            if r["arm"] != carm or r["role"] != "scored":
                continue
            k = (r["scene"], _gid(r))
            if k in mass:
                raise ValueError(f"duplicate collector item row: arm {carm} {k}")
            mass[k] = {"found": int(float(r["found"])), "pop": int(float(r["kcal_pop"])), "true_mass": _num(r["true_mass_g"]), "true_kcal": _num(r["true_kcal"]), "pred_mass": _num(r["pred_mass_g"]) or 0.0,
                       "mass_ape": _num(r["mass_ape"]), "V_g": _num(r["true_volume_ml"]), "V_pred": _num(r["pred_volume_ml"]), "vol_ape": _num(r["vol_ape"])}
        for r in ksc:
            if r["arm"] != carm:
                continue
            if r["scene"] in plate:
                raise ValueError(f"duplicate collector scene row: arm {carm} {r['scene']}")
            plate[r["scene"]] = {"pop": int(float(r["kcal_pop"])), "true": _num(r["true_kcal"]), "pred": _num(r["pred_kcal_all"]), "ape": _num(r["tot_k_ape"]), "status": r["status"]}
        out[arm] = {"vol": vol, "status": status, "mass": mass, "plate": plate}
    return out


def capture_files(kind: str, root, family: str) -> dict[str, list[Path]]:
    """Where the four tables (+ the crash rows) of a capture are.  'existing' = results/frozen/val of MAIN/valdev (scorer rows: root, family M under famm/m_rows; collector tables: one merged
    kcal_inputs.csv / kcal_scenes.csv with the arms CAP FROZEN1 CAP_M FROZEN1_M, or kcal_main/ and kcal_m/); 'repeat' = a vrs_fetch.sh root (score_rows/, kcal/)."""
    root = Path(root)
    if kind == "existing":
        sub = root if family == "auto" else root / "famm" / "m_rows"
        kd = "kcal_main" if family == "auto" else "kcal_m"
        return {"items": [sub / "rows_items.csv"], "scenes": [sub / "rows_scenes.csv"], "crash": [sub / "crash_rows.csv"],
                "kin": [p for p in (root / "kcal_inputs.csv", root / kd / "kcal_inputs.csv") if p.exists()], "ksc": [p for p in (root / "kcal_scenes.csv", root / kd / "kcal_scenes.csv") if p.exists()]}
    return {"items": [root / "score_rows" / "rows_items.csv"], "scenes": [root / "score_rows" / "rows_scenes.csv"], "crash": [root / "score_rows" / "crash_rows.csv"],
            "kin": [root / "kcal" / "kcal_inputs.csv"], "ksc": [root / "kcal" / "kcal_scenes.csv"]}


def read_lists(d) -> dict[str, list[str]]:
    out = {}
    for k, fn in LIST_FILES.items():
        out[k] = [ln.split()[0] for ln in (Path(d) / fn).read_text().splitlines() if ln.strip()]
        if len(set(out[k])) != len(out[k]):
            raise ValueError(f"duplicate scene in {fn}")
    return out


def load_all(existing, rep2, rep3, rep2_m, rep3_m):
    """-> (caps {(family, arm): {capture: table}}, crash accounting, inputs {path: sha256})."""
    roots = {("auto", 1): ("existing", existing), ("auto", 2): ("repeat", rep2), ("auto", 3): ("repeat", rep3),
             ("M", 1): ("existing", existing), ("M", 2): ("repeat", rep2_m), ("M", 3): ("repeat", rep3_m)}
    caps = {(f, a): {} for f in FAMILIES for a in ARMS}
    crash, inputs = {}, {}
    for (fam, c), (kind, root) in roots.items():
        files = capture_files(kind, root, fam)
        data = {}
        for name, paths in files.items():
            if not paths:
                raise FileNotFoundError(f"no {name} table for capture {c} family {fam} under {root}")
            data[name] = []
            for p in paths:
                if not p.exists():
                    raise FileNotFoundError(p)
                data[name] += read_csv(p)
                inputs[str(p)] = sha256(p)
        tabs = parse_capture(fam, data["items"], data["scenes"], data["kin"], data["ksc"])
        n_crash = Counter(r["arm"] for r in data["crash"])
        for arm in ARMS:
            caps[(fam, arm)][c] = tabs[arm]
            st = Counter(tabs[arm]["status"].values())
            kst = Counter(v["status"] for v in tabs[arm]["plate"].values())
            crash[f"{fam}/{arm}/capture{c}"] = {"scenes": len(tabs[arm]["status"]), "scorer_status": dict(st), "crash_rows": int(n_crash.get(arm, 0)), "collector_run_status": dict(kst),
                                              "items": len(tabs[arm]["vol"]), "items_missed": sum(1 for r in tabs[arm]["vol"].values() if not r["found"])}
    return caps, crash, inputs


# ------------------------------------------------------------------------------------------------------------------------------ the rule
def valid_captures(lists: dict[str, list[str]], scenes) -> dict[str, tuple[int, ...]]:
    """The valid captures of every scene (8.1): the existing capture always, a repeat when its list names the scene."""
    r2, r3 = set(lists["rep2_ok"]), set(lists["rep3_ok"])
    return {s: (1,) + ((2,) if s in r2 else ()) + ((3,) if s in r3 else ()) for s in scenes}


def ape_of(est, truth):
    """The scorer's per-item APE (eval.kcal_e2e_plated.arm_values): 100 |est / truth - 1|."""
    return 100.0 * np.abs(np.asarray(est, float) / np.asarray(truth, float) - 1.0)


def signed_of(est, truth):
    return 100.0 * (np.asarray(est, float) / np.asarray(truth, float) - 1.0)


def consensus_values(pred: np.ndarray, caps, how: str) -> np.ndarray:
    """pred (n, 3): the value of each capture per unit, NaN where the capture is NOT valid for the unit's scene.  A miss is a 0.0, never a NaN: it counts (8.1).  caps = the captures used (numbers
    1..3) or None (every valid capture); how 'median' (three: the middle value, two: their mean) or 'mean'."""
    cols = list(range(3)) if caps is None else [c - 1 for c in caps]
    sub = pred[:, cols]
    if caps is not None and np.isnan(sub).any():
        raise ValueError(f"a capture of {caps} is not valid for a unit of the set")
    if np.isnan(sub).all(axis=1).any():
        raise ValueError("a unit without any valid capture")
    return np.nanmedian(sub, axis=1) if how == "median" else np.nanmean(sub, axis=1)


def ten_percent_reading(point: float, hi: float, limit: float = LIMIT) -> str:
    """8.3, the declared words: yes = the point estimate AND the upper limit of its interval are below 10.0 %; below in the point estimate only; no."""
    if point < limit and hi < limit:
        return "yes"
    if point < limit:
        return "below in the point estimate only"
    return "no"


def build_pop(metric: str, tabs: dict, valid: dict, scene_set) -> dict:
    """The units of one metric on one scene set, aligned: keys (scene, gid) for volume and mass, scene for kcal; labels = the scene of every unit (the bootstrap clusters); truth; pred (n, 3) with
    NaN for a capture that is not valid for the unit's scene.  Volume: every scored GT item; mass: the scored items of kcal_pop plates; kcal: the kcal_pop plates."""
    t1 = tabs[1]
    if metric == "vol":
        keys = sorted(k for k in t1["vol"] if k[0] in scene_set)
        truth = [t1["vol"][k]["V_g"] for k in keys]

        def get(c, k):
            return tabs[c]["vol"][k]["V_hat"]
    elif metric == "mass":
        keys = sorted(k for k, r in t1["mass"].items() if k[0] in scene_set and r["pop"] == 1)
        truth = [t1["mass"][k]["true_mass"] for k in keys]

        def get(c, k):
            return tabs[c]["mass"][k]["pred_mass"]
    elif metric == "kcal":
        keys = sorted(s for s, r in t1["plate"].items() if s in scene_set and r["pop"] == 1)
        truth = [t1["plate"][s]["true"] for s in keys]

        def get(c, k):
            return tabs[c]["plate"][k]["pred"]
    else:
        raise ValueError(metric)
    scene_of = [(k[0] if isinstance(k, tuple) else k) for k in keys]
    pred = np.full((len(keys), 3), np.nan)
    found = np.full((len(keys), 3), -1, int)
    for i, (k, sc) in enumerate(zip(keys, scene_of)):
        for c in valid[sc]:
            pred[i, c - 1] = get(c, k)
            if metric == "vol":
                found[i, c - 1] = tabs[c]["vol"][k]["found"]
    return {"metric": metric, "keys": keys, "labels": np.array(scene_of, object), "truth": np.array(truth, float), "pred": pred, "found": found}


# ------------------------------------------------------------------------------------------------------------------------------ statistics
def summarize(vals, labels, B: int) -> dict:
    """boot1 of the median (the scorer's, unchanged): point and 95 % scene-clustered interval."""
    p, lo, hi = boot1(vals, labels, np.median, B)
    return {"point": p, "lo": lo, "hi": hi}


def contrast(a, b, labels, B: int) -> dict:
    """a = the error of the consensus, b = the error of the existing capture, the SAME units in the same order.  Paired difference of medians by the scorer's boot2 (unchanged), the median of
    the item differences and the shares of units improved (a < b), worse (a > b) and tied (equal: e.g. the existing capture IS the middle value)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.shape != b.shape:
        raise ValueError("the two columns must hold the same units")
    d = boot2(a, b, labels, np.median, B)
    diff = a - b
    return {"n": d["n"], "n_scenes": d["n_scenes"], "point": d["point"], "lo": d["lo"], "hi": d["hi"], "p": d["p"], "item_diff_median": float(np.median(diff)),
            "improved": float(np.mean(diff < 0)), "worse": float(np.mean(diff > 0)), "tied": float(np.mean(diff == 0)),
            "n_improved": int((diff < 0).sum()), "n_worse": int((diff > 0).sum()), "n_tied": int((diff == 0).sum())}


def _ranks(x: np.ndarray) -> np.ndarray:
    order = np.argsort(x, kind="mergesort")
    sx = x[order]
    r = np.empty(len(x))
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and sx[j + 1] == sx[i]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return r


def correlations(pop: dict) -> dict:
    """8.4 (e): Pearson correlation of the signed per-item volume errors between the captures (items with three valid captures); Spearman (average ranks) beside it, exploratory."""
    s = [signed_of(pop["pred"][:, c], pop["truth"]) for c in range(3)]
    out = {}
    for i, j in ((0, 1), (0, 2), (1, 2)):
        out[f"{i + 1}-{j + 1}"] = {"pearson": float(np.corrcoef(s[i], s[j])[0, 1]), "spearman": float(np.corrcoef(_ranks(s[i]), _ranks(s[j]))[0, 1]), "n": int(len(s[i]))}
    return out


def spread(pop: dict) -> dict:
    """8.4 (e): the spread of V_hat across the three captures per item.  Between-capture SD of an item's volume = the sample standard deviation (ddof 1) of its three V_hat, as % of the true volume
    (= the SD of its signed error); summarised by its median over items and its pooled RMS (sqrt of the mean variance); the median range (max - min) as % of V_g; the absolute SD in ml.
    'all_items' counts a miss as V_hat = 0 (8.1); 'found_in_all_three' (exploratory) keeps the items every capture found."""
    P, T = pop["pred"], pop["truth"]
    sd = P.std(axis=1, ddof=1)
    rel = 100.0 * sd / T
    rng = 100.0 * (P.max(axis=1) - P.min(axis=1)) / T
    allf = (pop["found"] == 1).all(axis=1)

    def summ(mask):
        if not mask.any():
            return {"n": 0}
        r = rel[mask]
        v2 = np.sort(r ** 2)[::-1]
        top = max(1, int(math.ceil(0.05 * len(r))))
        return {"n": int(mask.sum()), "sd_pct_median": float(np.median(r)), "sd_pct_rms": float(np.sqrt(np.mean(r ** 2))), "sd_pct_mean": float(np.mean(r)),
                "range_pct_median": float(np.median(rng[mask])), "sd_ml_median": float(np.median(sd[mask])), "sd_ml_rms": float(np.sqrt(np.mean(sd[mask] ** 2))),
                # exploratory (added after the first run had been read; nothing pre-declared changed): the tail of the per-item SD, which decides which summary a real-session sizing needs
                "sd_pct_quantiles": {**{f"p{q}": float(np.percentile(r, q)) for q in (50, 75, 90, 95)}, "max": float(r.max())},
                "n_sd_pct_over": {str(t): int((r > t).sum()) for t in (10, 20, 30, 50)},
                "top5pct_variance_share": (float(v2[:top].sum() / v2.sum()) if v2.sum() > 0 else float("nan"))}
    return {"all_items": summ(np.ones(len(T), bool)), "found_in_all_three": summ(allf)}


def analyse_metric(metric: str, tabs: dict, valid: dict, sets: dict, B: int) -> dict:
    pops = {s: build_pop(metric, tabs, valid, sets[s]) for s in sets}
    cache = {}

    def base(sname):                                 # the existing capture alone on the units of a set: errors and their interval
        if sname not in cache:
            p = pops[sname]
            e = ape_of(p["pred"][:, 0], p["truth"])
            cache[sname] = {"ape": e, "boot": summarize(e, p["labels"], B), "signed": signed_of(p["pred"][:, 0], p["truth"])}
        return cache[sname]

    p3 = pops["S3"]
    out = {"n": {s: {"units": len(p["keys"]), "scenes": len(set(p["labels"].tolist()))} for s, p in pops.items()}, "single_S3": {}, "variants": {}}
    for c in CAPTURES:                               # each capture alone on the three-capture scenes (8.4 e)
        e = base("S3")["ape"] if c == 1 else ape_of(p3["pred"][:, c - 1], p3["truth"])
        sg = base("S3")["signed"] if c == 1 else signed_of(p3["pred"][:, c - 1], p3["truth"])
        ent = {"ape": base("S3")["boot"] if c == 1 else summarize(e, p3["labels"], B), "signed_median": float(np.median(sg)), "signed_mean": float(np.mean(sg))}
        if metric == "vol":
            ent["signed"] = summarize(sg, p3["labels"], B)
            ent["n_missed"] = int((p3["found"][:, c - 1] == 0).sum())
        out["single_S3"][str(c)] = ent
    for name, (sname, used, how) in VARIANTS.items():
        p = pops[sname]
        cons = consensus_values(p["pred"], used, how)
        a, b = ape_of(cons, p["truth"]), base(sname)["ape"]
        sa, sb = signed_of(cons, p["truth"]), base(sname)["signed"]
        ent = {"set": sname, "captures": (list(used) if used else "all valid"), "statistic": how, **contrast(a, b, p["labels"], B), "base": base(sname)["boot"], "cons": summarize(a, p["labels"], B),
               "base_signed_median": float(np.median(sb)), "cons_signed_median": float(np.median(sa)), "base_signed_mean": float(np.mean(sb)), "cons_signed_mean": float(np.mean(sa))}
        ent["paired"] = {k: ent[k] for k in ("point", "lo", "hi", "p")}
        if metric == "vol":
            ent["cons_signed"] = summarize(sa, p["labels"], B) if name == "med3" else None
            ent["n_consensus_zero"] = int((cons == 0).sum())
            if name == "med3":
                ent["reading"] = ten_percent_reading(ent["cons"]["point"], ent["cons"]["hi"])
                ent["single_already_below_10"] = bool(ent["base"]["point"] < LIMIT)
        out["variants"][name] = ent
    if metric == "vol":
        out["correlation_S3"] = correlations(p3)
        out["spread_S3"] = spread(p3)
    return out


def analyse(caps: dict, lists: dict, B: int = B_DEFAULT, log=print) -> dict:
    scenes_all = sorted({k[0] for k in caps[("auto", "FROZEN1")][1]["vol"]})
    valid = valid_captures(lists, scenes_all)
    sets = {"S3": set(lists["3valid"]), "S2": set(lists["ge2valid"])}
    rows = {}
    for fam in FAMILIES:
        for arm in ARMS:
            r = {}
            for metric in METRICS:
                r[metric] = analyse_metric(metric, caps[(fam, arm)], valid, sets, B)
                m = r[metric]["variants"]["med3"]
                log(f"{fam}/{arm} {metric}: n {m['n']} ({m['n_scenes']} scenes)  existing {m['base']['point']:.3f}  consensus {m['cons']['point']:.3f} [{m['cons']['lo']:.3f}, {m['cons']['hi']:.3f}]  "
                    f"diff {m['point']:+.3f} [{m['lo']:+.3f}, {m['hi']:+.3f}]")
            rows[f"{fam}/{arm}"] = r
    return {"B": B, "scenes_all": len(scenes_all), "rows": rows, "valid_captures": {s: list(v) for s, v in valid.items()}}


# ------------------------------------------------------------------------------------------------------------------------------ checks
class Checks:
    def __init__(self):
        self.items: list[dict] = []

    def ok(self, name: str, cond, detail: str = "") -> None:
        self.items.append({"name": name, "ok": bool(cond), "detail": detail})
        if not cond:
            raise AssertionError(f"CHECK FAILED: {name} {detail}")


def _close(a, b, tol=TOL) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(b))


def _same(a, b, tol=1e-9) -> bool:
    """Equal truth values (None = absent in both; else relative 1e-9: the three captures of a scene write the same gt.json numbers)."""
    return (a is None and b is None) or (a is not None and b is not None and abs(a - b) <= tol * max(1.0, abs(b)))


def run_checks(caps: dict, lists: dict, expected: dict | None = EXPECTED_COUNTS) -> list[dict]:
    ck = Checks()
    ref = caps[("auto", "FROZEN1")]
    scenes_all = {k[0] for k in ref[1]["vol"]}
    n_items_of = lambda sc: sum(1 for k in ref[1]["vol"] if k[0] in sc)          # noqa: E731
    if expected is not None:
        counts = {n: (len(lists[n]), n_items_of(set(lists[n]))) for n in LIST_FILES}
        counts["all"] = (len(scenes_all), n_items_of(scenes_all))
        for n, want in expected.items():
            ck.ok(f"count {n}: scenes / scored GT items", counts[n] == tuple(want), f"got {counts[n]} want {tuple(want)}")
    L = {n: set(v) for n, v in lists.items()}
    ck.ok("3valid = rep2_ok and rep3_ok", L["3valid"] == L["rep2_ok"] & L["rep3_ok"])
    ck.ok("ge2valid = rep2_ok or rep3_ok", L["ge2valid"] == L["rep2_ok"] | L["rep3_ok"])
    ck.ok("every list names only scenes of the existing capture", all(v <= scenes_all for v in L.values()))
    for (fam, arm), tabs in caps.items():
        tag = f"{fam}/{arm}"
        ck.ok(f"{tag}: the existing capture has rows for every scene and the same units in every table", {k[0] for k in tabs[1]["vol"]} == scenes_all and set(tabs[1]["vol"]) == set(ref[1]["vol"]))
        for c in (2, 3):
            want = L[f"rep{c}_ok"]
            ck.ok(f"{tag} capture {c}: rows for exactly the scenes of val_plates_rep{c}_ok.txt", {k[0] for k in tabs[c]["vol"]} == want and set(tabs[c]["status"]) == want and set(tabs[c]["plate"]) == want)
            ck.ok(f"{tag} capture {c}: the same scored GT items as the existing capture in those scenes", set(tabs[c]["vol"]) == {k for k in ref[1]["vol"] if k[0] in want})
        for c, t in tabs.items():
            ck.ok(f"{tag} capture {c}: the collector's rows cover the scorer's items and plates", set(t["mass"]) == set(t["vol"]) and set(t["plate"]) == {k[0] for k in t["vol"]})
            bad = [k for k, r in t["vol"].items() if not (abs(ape_of(r["V_hat"], r["V_g"]) - r["ape"]) <= TOL and abs(signed_of(r["V_hat"], r["V_g"]) - r["signed"]) <= TOL)]
            ck.ok(f"{tag} capture {c}: the scorer's ape / signed equal the recomputation from V_hat and V_g (1e-6)", not bad, f"{len(bad)} rows, e.g. {bad[:2]}")
            bad = [k for k, r in t["vol"].items() if not r["found"] and (r["V_hat"] != 0.0 or r["ape"] != 100.0)]
            ck.ok(f"{tag} capture {c}: a missed item has V_hat 0 and ape 100", not bad, f"{bad[:2]}")
            bad = [k for k, r in t["mass"].items() if r["found"] != t["vol"][k]["found"] or (r["found"] and not _close(r["V_pred"], t["vol"][k]["V_hat"])) or not _close(r["V_g"], t["vol"][k]["V_g"])
                   or not _close(r["vol_ape"], t["vol"][k]["ape"])]
            ck.ok(f"{tag} capture {c}: the collector's volume columns equal the scorer's rows", not bad, f"{len(bad)} rows, e.g. {bad[:2]}")
            bad = [k for k, r in t["mass"].items() if r["pop"] == 1 and not (r["mass_ape"] is not None and r["true_mass"] and abs(ape_of(r["pred_mass"], r["true_mass"]) - r["mass_ape"]) <= TOL)]
            ck.ok(f"{tag} capture {c}: the collector's mass_ape equals the recomputation on the mass population (1e-6)", not bad, f"{len(bad)} rows, e.g. {bad[:2]}")
            bad = [s for s, r in t["plate"].items() if r["pop"] == 1 and not (r["ape"] is not None and r["true"] and abs(ape_of(r["pred"], r["true"]) - r["ape"]) <= TOL)]
            ck.ok(f"{tag} capture {c}: the scorer's tot_k_ape equals 100 |pred_kcal_all / true_kcal - 1| on the kcal_pop plates (1e-6)", not bad, f"{bad[:3]}")
            bad = [k for k, r in t["mass"].items() if r["pop"] != t["plate"][k[0]]["pop"]]
            ck.ok(f"{tag} capture {c}: item and plate kcal_pop flags agree", not bad)
            # truth identical in every capture, arm and family (the reference: automatic order, FROZEN1, existing capture)
            bad = [k for k, r in t["vol"].items() if not _close(r["V_g"], ref[1]["vol"][k]["V_g"], 1e-9)]
            ck.ok(f"{tag} capture {c}: V_g equals the existing capture's per item", not bad, f"{bad[:2]}")
            bad = [k for k, r in t["mass"].items() if not (_same(r["true_mass"], ref[1]["mass"][k]["true_mass"]) and _same(r["true_kcal"], ref[1]["mass"][k]["true_kcal"]) and r["pop"] == ref[1]["mass"][k]["pop"])]
            ck.ok(f"{tag} capture {c}: true mass, true kcal and kcal_pop equal the existing capture's per item", not bad, f"{bad[:2]}")
            bad = [s for s, r in t["plate"].items() if not (_same(r["true"], ref[1]["plate"][s]["true"]) and r["pop"] == ref[1]["plate"][s]["pop"])]
            ck.ok(f"{tag} capture {c}: true plate kcal and kcal_pop equal the existing capture's per plate", not bad, f"{bad[:3]}")
    return ck.items


# ------------------------------------------------------------------------------------------------------------------------------ outputs
def _cons1(vals: list[float], how: str) -> float:
    return float(np.median(vals)) if how == "median" else float(np.mean(vals))


def _blank(x):
    return "" if x is None else x


def item_rows(fam: str, arm: str, tabs: dict, valid: dict, s3: set) -> list[dict]:
    rows = []
    for k in sorted(tabs[1]["vol"]):
        sc, gid = k
        vc = valid[sc]
        vg = tabs[1]["vol"][k]["V_g"]
        r = {"family": fam, "arm": arm, "scene": sc, "gid": gid, "V_g": vg, "valid_caps": "+".join(map(str, vc)), "n_valid": len(vc), "in_3valid": int(sc in s3)}
        mr = tabs[1]["mass"][k]
        r["mass_pop"], r["true_mass_g"] = mr["pop"], _blank(mr["true_mass"])
        v = {c: tabs[c]["vol"][k]["V_hat"] for c in vc}
        m = {c: tabs[c]["mass"][k]["pred_mass"] for c in vc}
        for c in CAPTURES:
            r[f"V_hat_{c}"] = v.get(c, "")
            r[f"found_{c}"] = tabs[c]["vol"][k]["found"] if c in v else ""
            r[f"ape_{c}"] = float(ape_of(v[c], vg)) if c in v else ""
            r[f"signed_{c}"] = float(signed_of(v[c], vg)) if c in v else ""
            r[f"M_hat_{c}"] = m.get(c, "") if mr["pop"] == 1 else ""
            r[f"mass_ape_{c}"] = float(ape_of(m[c], mr["true_mass"])) if (c in m and mr["pop"] == 1) else ""
        variants = {"med": (vc, "median"), "mean": (vc, "mean")}
        if sc in s3:
            variants.update({"mean12": ((1, 2), "mean"), "mean13": ((1, 3), "mean")})
        for nm, (cs, how) in variants.items():
            vv = _cons1([v[c] for c in cs], how)
            r[f"V_{nm}"], r[f"ape_{nm}"] = vv, float(ape_of(vv, vg))
            if nm == "med" or nm == "mean":
                r[f"signed_{nm}"] = float(signed_of(vv, vg))
            if mr["pop"] == 1:
                mm = _cons1([m[c] for c in cs], how)
                r[f"M_{nm}"], r[f"mass_ape_{nm}"] = mm, float(ape_of(mm, mr["true_mass"]))
        if len(vc) == 3:
            r["V_sd_pct"] = float(100.0 * np.std([v[c] for c in vc], ddof=1) / vg)
        rows.append(r)
    return rows


def scene_rows(fam: str, arm: str, tabs: dict, valid: dict, s3: set) -> list[dict]:
    rows = []
    for sc in sorted(tabs[1]["plate"]):
        vc = valid[sc]
        p1 = tabs[1]["plate"][sc]
        tr = p1["true"]
        r = {"family": fam, "arm": arm, "scene": sc, "kcal_pop": p1["pop"], "true_kcal": _blank(tr), "valid_caps": "+".join(map(str, vc)), "n_valid": len(vc), "in_3valid": int(sc in s3)}
        k = {c: tabs[c]["plate"][sc]["pred"] for c in vc}
        pop = p1["pop"] == 1
        for c in CAPTURES:
            r[f"K_hat_{c}"] = _blank(k.get(c, ""))
            r[f"kape_{c}"] = float(ape_of(k[c], tr)) if (c in k and pop) else ""
        variants = {"med": (vc, "median"), "mean": (vc, "mean")}
        if sc in s3:
            variants.update({"mean12": ((1, 2), "mean"), "mean13": ((1, 3), "mean")})
        for nm, (cs, how) in variants.items():
            kk = _cons1([k[c] for c in cs], how)
            r[f"K_{nm}"], r[f"kape_{nm}"] = kk, (float(ape_of(kk, tr)) if pop else "")
        rows.append(r)
    return rows


ITEM_COLS = ["family", "arm", "scene", "gid", "V_g", "valid_caps", "n_valid", "in_3valid", "V_hat_1", "V_hat_2", "V_hat_3", "found_1", "found_2", "found_3", "ape_1", "ape_2", "ape_3",
             "signed_1", "signed_2", "signed_3", "V_med", "V_mean", "V_mean12", "V_mean13", "ape_med", "ape_mean", "ape_mean12", "ape_mean13", "signed_med", "signed_mean", "V_sd_pct",
             "mass_pop", "true_mass_g", "M_hat_1", "M_hat_2", "M_hat_3", "mass_ape_1", "mass_ape_2", "mass_ape_3", "M_med", "M_mean", "M_mean12", "M_mean13",
             "mass_ape_med", "mass_ape_mean", "mass_ape_mean12", "mass_ape_mean13"]
SCENE_COLS = ["family", "arm", "scene", "kcal_pop", "true_kcal", "valid_caps", "n_valid", "in_3valid", "K_hat_1", "K_hat_2", "K_hat_3", "kape_1", "kape_2", "kape_3",
              "K_med", "K_mean", "K_mean12", "K_mean13", "kape_med", "kape_mean", "kape_mean12", "kape_mean13"]


def _write_csv(path: Path, cols: list[str], rows: list[dict]) -> None:
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="raise")          # a key that is not a declared column is an error
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols} if not (set(r) - set(cols)) else r)


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not math.isfinite(float(o)) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def f2(x, nd=2) -> str:
    return "n/a" if x is None or not math.isfinite(x) else f"{x:.{nd}f}"


def ci(d: dict, nd=2) -> str:
    return f"{f2(d['point'], nd)} [{f2(d['lo'], nd)}, {f2(d['hi'], nd)}]"


def sci(d: dict, nd=2) -> str:
    return f"{d['point']:+.{nd}f} [{d['lo']:+.{nd}f}, {d['hi']:+.{nd}f}]"


def pct(x) -> str:
    return f"{100 * x:.1f}"


def md_table(head: list[str], rows: list[list]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def reading_sentence(m: dict) -> str:
    cons, base = m["cons"], m["base"]
    words = {"yes": "**yes**: the three-capture consensus median APE ({p} %) is below 10.0 % and the upper limit of its scene-clustered 95 % interval ({h} %) is below 10.0 % too",
             "below in the point estimate only": "**below in the point estimate only**: the three-capture consensus median APE ({p} %) is below 10.0 % but the upper limit of its scene-clustered 95 % interval ({h} %) is not",
             "no": "**no**: the three-capture consensus median APE ({p} %) is not below 10.0 % (upper limit of its scene-clustered 95 % interval {h} %)"}[m["reading"]]
    s = words.format(p=f2(cons["point"]), h=f2(cons["hi"])) + "."
    if m["single_already_below_10"]:
        s += (f" The single capture is already below 10 % on these items ({f2(base['point'])} %), so the answer is the paired contrast: consensus minus existing {sci(m['paired'])} percentage points, p = {m['p']:.4f}.")
    return s


def render_md(res: dict, meta: dict, checks: list[dict], crash: dict) -> str:
    R = res["rows"]
    out = []
    w = out.append
    w("# VAL repeat: three-capture consensus tables (docs/VAL_REPEAT.md section 8, pre-declared)\n")
    w(f"Produced by `python -m eval.valrep_consensus` (B = {res['B']}; scene-clustered percentile bootstrap, `eval.frozen_score.boot1` / `boot2` imported unchanged: `default_rng(0)` afresh per call, scenes resampled with all "
      "their items, both columns of a contrast jointly, 2.5 / 97.5 percentiles). Development data (the 95 validation plate scenes, not sealed): nothing here is a test result. Simulated scans only (docs/VAL_REPEAT.md 1.2, 1.3: the "
      "repeats share the scene, the device and the person's scan-wide habits by design). Errors are APE in percent; a missed item or a crashed scene contributes 0 to the consensus (8.1); nothing is dropped.\n")
    w(f"Captures: 1 = the existing T2 capture (`results/frozen/val`, scored by MAIN/valdev), 2 = rep2, 3 = rep3. S3 = the scenes with three valid captures: {meta['n']['S3_scenes']} scenes, {meta['n']['S3_items']} scored GT items; "
      f"S2 = at least two: {meta['n']['S2_scenes']} scenes, {meta['n']['S2_items']} items; mass population (kcal_pop plates) on S3: {R['auto/FROZEN1']['mass']['n']['S3']['units']} items; per-plate kcal population on S3: "
      f"{R['auto/FROZEN1']['kcal']['n']['S3']['units']} plates. {len(checks)} consistency checks passed (section 8).\n")
    # ---- primary
    m = R["auto/FROZEN1"]["vol"]["variants"]["med3"]
    w("## 1. Primary comparison (8.2, 8.3): FROZEN1, automatic order, per-item volume APE, scenes with three valid captures\n")
    w(f"{m['n']} items of {m['n_scenes']} scenes, the same items in both columns. Statistic: median over items of the APE; contrast = consensus minus existing capture alone (negative = the consensus is better).\n")
    w(md_table(["", "median APE, % [95 % scene-clustered interval]"], [["existing capture alone (capture 1)", ci(m["base"])], ["three-capture consensus (median of three)", ci(m["cons"])],
                                                                     ["difference, consensus minus existing (`boot2`)", f"{sci(m['paired'])}, p = {m['p']:.4f}"]]))
    w("")
    w(f"Median of the item differences (consensus APE minus existing APE): {m['item_diff_median']:+.3f}. Items improved {m['n_improved']} ({pct(m['improved'])} %), worse {m['n_worse']} ({pct(m['worse'])} %), "
      f"tied {m['n_tied']} ({pct(m['tied'])} %; tied = the consensus value equals the existing capture's, e.g. when the existing capture is the middle one). Median signed error: existing "
      f"{m['base_signed_median']:+.2f} %, consensus {m['cons_signed_median']:+.2f} % (consensus interval [{f2(m['cons_signed']['lo'])}, {f2(m['cons_signed']['hi'])}]).\n")
    w("**The question (8.3): does the median per-item volume error of the frozen configuration go below 10 %?** Answer, in the declared words: " + reading_sentence(m) + "\n")
    # ---- volume, four rows
    w("## 2. Volume, the four rows (FROZEN1 and CAP, automatic order and masks first), the scenes with three valid captures\n")
    w("### 2.1 Each capture alone, and the consensus (median APE, % [95 % interval]; the same items in every column)\n")
    rows = []
    for (fam, arm), lab in ROW_LABEL.items():
        v = R[f"{fam}/{arm}"]["vol"]
        s = v["single_S3"]
        rows.append([lab, ci(s["1"]["ape"]), ci(s["2"]["ape"]), ci(s["3"]["ape"]), ci(v["variants"]["med3"]["cons"])])
    w(md_table(["row", "capture 1 (existing)", "capture 2 (rep2)", "capture 3 (rep3)", "consensus (median of three)"], rows))
    w("\nMedian signed per-item error, % (100 (V_hat / V_g - 1); a miss counts as -100):\n")
    rows = []
    for (fam, arm), lab in ROW_LABEL.items():
        v = R[f"{fam}/{arm}"]["vol"]
        s = v["single_S3"]
        rows.append([lab] + [f"{s[c]['signed_median']:+.2f}" for c in "123"] + [f"{v['variants']['med3']['cons_signed_median']:+.2f}"] + [str(s[c]["n_missed"]) for c in "123"] + [str(v["variants"]["med3"]["n_consensus_zero"])])
    w(md_table(["row", "capture 1", "capture 2", "capture 3", "consensus", "misses cap 1", "misses cap 2", "misses cap 3", "consensus = 0"], rows))
    w("")
    w("### 2.2 The 10 % reading (8.3 words) applied to every row (only the first row is the pre-declared question; the others are the secondary rows of 8.4 d)\n")
    rows = []
    for (fam, arm), lab in ROW_LABEL.items():
        mm = R[f"{fam}/{arm}"]["vol"]["variants"]["med3"]
        rows.append([lab, ci(mm["base"]), ci(mm["cons"]), f"{sci(mm['paired'])}, p = {mm['p']:.4f}", mm["reading"]])
    w(md_table(["row", "existing alone", "consensus", "difference [95 % interval]", "reading"], rows))
    w("")
    for metric, sec in (("vol", "2.3"), ("mass", "3"), ("kcal", "4")):
        if metric == "vol":
            w(f"### 2.3 Volume: the secondary comparisons (8.4 a, b, d), each against the existing capture alone on the same units\n")
        elif metric == "mass":
            w("## 3. Per-item mass (8.4 c): scored items of kcal_pop plates, consensus mass = median of `pred_mass_g`\n")
        else:
            w("## 4. Per-plate kcal (8.4 c): kcal_pop plates, consensus plate total = median over the valid captures of `pred_kcal_all`\n")
        w(f"{METRIC_LABEL[metric]}. Median over units of the APE; difference = consensus minus existing (negative = better); secondary rows, intervals are unadjusted.\n")
        rows = []
        for (fam, arm), lab in ROW_LABEL.items():
            for name in VARIANTS:
                mm = R[f"{fam}/{arm}"][metric]["variants"][name]
                rows.append([lab, VARIANT_LABEL[name], f"{mm['n']} / {mm['n_scenes']}", ci(mm["base"]), ci(mm["cons"]), f"{sci(mm['paired'])}", f"{mm['p']:.4f}",
                             f"{pct(mm['improved'])} / {pct(mm['worse'])} / {pct(mm['tied'])}", f"{mm['base_signed_median']:+.1f} / {mm['cons_signed_median']:+.1f}"])
        w(md_table(["row", "consensus", "units / scenes", "existing alone", "consensus", "difference [95 % interval]", "p", "improved / worse / tied, %", "median signed, existing / consensus"], rows))
        w("")
        if metric != "vol":
            rows = []
            for (fam, arm), lab in ROW_LABEL.items():
                s = R[f"{fam}/{arm}"][metric]["single_S3"]
                rows.append([lab, ci(s["1"]["ape"]), ci(s["2"]["ape"]), ci(s["3"]["ape"])])
            w("Each capture alone on the same units (median APE, % [interval]):\n")
            w(md_table(["row", "capture 1", "capture 2", "capture 3"], rows))
            w("")
    # ---- descriptive
    w("## 5. Descriptive (8.4 e): errors and volumes across the three captures of the same item (S3)\n")
    w("Correlation of the signed per-item volume errors between captures (Pearson r; n items):\n")
    rows = []
    for (fam, arm), lab in ROW_LABEL.items():
        c = R[f"{fam}/{arm}"]["vol"]["correlation_S3"]
        rows.append([lab] + [f"{c[k]['pearson']:.3f}" for k in ("1-2", "1-3", "2-3")] + [str(c["1-2"]["n"])])
    w(md_table(["row", "r(1,2)", "r(1,3)", "r(2,3)", "n"], rows))
    w("\nBetween-capture spread of an item's volume: the sample SD (ddof 1) of its three `V_hat`, as % of the true volume (= the SD of its signed error); median over items, pooled RMS (sqrt of the mean variance), "
      "median range (max - min) in %, and the median absolute SD in ml. A miss counts as V_hat = 0.\n")
    rows = []
    for (fam, arm), lab in ROW_LABEL.items():
        s = R[f"{fam}/{arm}"]["vol"]["spread_S3"]["all_items"]
        rows.append([lab, s["n"], f2(s["sd_pct_median"]), f2(s["sd_pct_rms"]), f2(s["range_pct_median"]), f2(s["sd_ml_median"])])
    w(md_table(["row", "items", "SD, % of V_g: median", "SD, % of V_g: pooled RMS", "range, % of V_g: median", "SD, ml: median"], rows))
    w("")
    # ---- crash accounting
    w("## 6. Crash accounting\n")
    rows = []
    for k in sorted(crash):
        c = crash[k]
        rows.append([k, c["scenes"], ", ".join(f"{a} {b}" for a, b in sorted(c["scorer_status"].items())), c["crash_rows"], ", ".join(f"{a} {b}" for a, b in sorted(c["collector_run_status"].items())), f"{c['items_missed']} of {c['items']}"])
    w(md_table(["root / arm / capture", "scenes", "scorer status", "crash rows", "run status (collector)", "items missed"], rows))
    w("\nA crash row would count as in 8.1 (all its items missed, V_hat = 0). 'partial' = a run with an item that has no kcal (not a crash).\n")
    # ---- exploratory
    w("## 7. Exploratory (not pre-declared)\n")
    ex = res.get("exploratory", {})
    rows = []
    for (fam, arm), lab in ROW_LABEL.items():
        v = R[f"{fam}/{arm}"]["vol"]
        sp = v["spread_S3"]["found_in_all_three"]
        co = v["correlation_S3"]
        rows.append([lab, f"{v['single_S3']['1']['signed_mean']:+.2f} / {v['variants']['med3']['cons_signed_mean']:+.2f}", f"{co['1-2']['spearman']:.3f} / {co['1-3']['spearman']:.3f} / {co['2-3']['spearman']:.3f}",
                     sp["n"], f2(sp.get("sd_pct_median")), f2(sp.get("sd_pct_rms")), f2(ex.get("existing_all_95", {}).get(f"{fam}/{arm}", {}).get("point")) if ex else "n/a"])
    w(md_table(["row", "mean signed error, existing / consensus", "Spearman r (1,2) / (1,3) / (2,3)", "items found in all 3", "their SD %V_g: median", "their SD %V_g: RMS", "existing capture, all 95 scenes: median APE"], rows))
    w("\nThe tail of the between-capture SD of an item (% of V_g; all S3 items, a miss counts as V_hat = 0). This block was added after the first run had been read; no pre-declared number changed.\n")
    rows = []
    for (fam, arm), lab in ROW_LABEL.items():
        s = R[f"{fam}/{arm}"]["vol"]["spread_S3"]["all_items"]
        q, o = s["sd_pct_quantiles"], s["n_sd_pct_over"]
        rows.append([lab, f2(q["p50"]), f2(q["p75"]), f2(q["p90"]), f2(q["p95"]), f2(q["max"]), f"{o['10']} / {o['20']} / {o['30']} / {o['50']}", pct(s["top5pct_variance_share"])])
    w(md_table(["row", "p50", "p75", "p90", "p95", "max", "items with SD over 10 / 20 / 30 / 50 %", "share of the total variance from the top 5 % of items, %"], rows))
    w("\n## 8. Checks that passed (asserted before any table was written)\n")
    for c in checks:
        w(f"* {c['name']}")
    w("\n## Reading limits (fixed in 8.4)\n")
    w("The repeats share the scene, the device and the person's scan-wide habits by design (1.2, 1.3), so a gain measured here is the one the modelled independent sources (pose drift, per-frame sensor noise, "
      "hand-held path, exposure) allow; it says nothing about error sources the simulator does not contain; a consensus cannot remove an error that all captures share. All secondary rows are unadjusted descriptions; "
      "only the primary comparison of section 1 answers the pre-declared question.")
    return "\n".join(out) + "\n"


def exploratory(caps: dict, B: int) -> dict:
    """Not pre-declared, short: the existing capture's median APE on all its scenes (the number of docs/VAL_DEV_TABLE.md), to map this document onto that one."""
    out = {"existing_all_95": {}}
    for (fam, arm), tabs in caps.items():
        e = ape_of([r["V_hat"] for r in (tabs[1]["vol"][k] for k in sorted(tabs[1]["vol"]))], [tabs[1]["vol"][k]["V_g"] for k in sorted(tabs[1]["vol"])])
        out["existing_all_95"][f"{fam}/{arm}"] = {"point": float(np.median(e)), "n": int(len(e))}
    return out


def run(existing, rep2, rep3, rep2_m, rep3_m, lists_dir, out_dir, B: int = B_DEFAULT, expected: dict | None = EXPECTED_COUNTS, log=print) -> dict:
    caps, crash, inputs = load_all(existing, rep2, rep3, rep2_m, rep3_m)
    lists = read_lists(lists_dir)
    log("loaded: " + ", ".join(f"{k[0]}/{k[1]} caps {sorted(v)}" for k, v in caps.items()))
    checks = run_checks(caps, lists, expected)
    log(f"{len(checks)} checks passed")
    res = analyse(caps, lists, B, log)
    res["exploratory"] = exploratory(caps, B)
    ref = caps[("auto", "FROZEN1")]
    s3, s2 = set(lists["3valid"]), set(lists["ge2valid"])
    meta = {"n": {"S3_scenes": len(s3), "S3_items": sum(1 for k in ref[1]["vol"] if k[0] in s3), "S2_scenes": len(s2), "S2_items": sum(1 for k in ref[1]["vol"] if k[0] in s2)}}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    valid = valid_captures(lists, sorted({k[0] for k in ref[1]["vol"]}))
    items, scn = [], []
    for fam in FAMILIES:
        for arm in ARMS:
            items += item_rows(fam, arm, caps[(fam, arm)], valid, s3)
            scn += scene_rows(fam, arm, caps[(fam, arm)], valid, s3)
    _write_csv(out / "consensus_items.csv", ITEM_COLS, items)
    _write_csv(out / "consensus_scenes.csv", SCENE_COLS, scn)
    doc = {"rule": "docs/VAL_REPEAT.md section 8 (commits 7e1114ca, 52175e2c)", "B": B, "bootstrap": "eval.frozen_score.boot1 / boot2, unchanged (default_rng(0) afresh per call, scene-clustered)", "meta": meta, "checks": checks, "crash_accounting": crash,
           "lists": {k: len(v) for k, v in lists.items()}, "inputs_sha256": inputs, "results": res}
    (out / "consensus.json").write_text(json.dumps(_clean(doc), indent=1, allow_nan=False) + "\n")
    (out / "consensus.md").write_text(render_md(res, meta, checks, crash))
    log(f"wrote {out}/consensus.{{md,json}}, consensus_items.csv ({len(items)} rows), consensus_scenes.csv ({len(scn)} rows)")
    return doc


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--existing", required=True, help="results/frozen/val (or a copy with the same layout): capture 1")
    ap.add_argument("--rep2", required=True)
    ap.add_argument("--rep3", required=True)
    ap.add_argument("--rep2-m", required=True)
    ap.add_argument("--rep3-m", required=True)
    ap.add_argument("--lists", required=True, help="results/valrep (val_plates_*.txt)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=B_DEFAULT)
    a = ap.parse_args(argv)
    run(a.existing, a.rep2, a.rep3, a.rep2_m, a.rep3_m, a.lists, a.out, a.boot)


if __name__ == "__main__":
    main(sys.argv[1:])
