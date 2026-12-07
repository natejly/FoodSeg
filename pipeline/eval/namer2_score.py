#!/usr/bin/env python3
"""namer2_score: from the arms' output files to the tables, the selection and the HOLD scoring of track MAIN/namer2 (docs/NAMER2.md: section 0 is the declaration, section A1 its amendment).

    python3 -I pipeline/eval/namer2_score.py prepare --arms N1,N2,... --sets val dev sealed [train] [--collect-dir SET=PATH ...] [--published-dir SET=PATH ...] [--cache FILE] [--results DIR]
    python3 -I pipeline/eval/namer2_score.py score   --arms N1,N2,... --sets val dev sealed [train] --out results/namer2 [--no-judge] [--collect-dir ...] [--published-dir ...] [--cache FILE] [--B 10000]
    python3 -I pipeline/eval/namer2_score.py select  --out results/namer2
    python3 -I pipeline/eval/namer2_score.py pairs   --out results/namer2
    python3 -I pipeline/eval/namer2_score.py hold    --out results/namer2 [--no-judge] [--collect-dir ...] [--published-dir ...] [--cache FILE]

WHAT AN ARM IS HERE.  NM2/out/<arm>/<set>.jsonl (namer2_core.out_record; the LAST record per instance wins) holds one answer per pass-A instance.  A scored FROZEN1 row (namer2_price.load_set) is linked to its
instance by the collector's pixel link (a5_inst).  The row takes the arm's name by docs/NAMER2.md 0.2 (namer2_core.row_name, norm = cropname_core.norm_name): no record, or status none / bad / error ->
N0's name; the arm's name equals A5's choice at the exact level -> N0's name; otherwise the arm's name.  Added here: a name equal to N0's at the exact level IS N0's name (the row is not re-priced), so an arm that
never changes a name reproduces N0 to the last bit.  A row is `changed` when its new name differs from N0's at the exact level.  The name of a free arm (N3, X2) is its `choice`, and for a record that has none
(the API runner writes the free names only into `names`) its first name.  Only found rows with an instance link and a predicted item can be renamed; a missed GT item keeps "no name" under every arm.
    O1  perfect chooser over the pooled top-10 at the exact level (a list entry equal to the true name; no entry -> keeps N0), through the same row rule
    O1p the same at the price level (an exact entry first, else the first entry that match_level calls price-equivalent)
    O2  every found scored row priced under its TRUE name (namer2_price.true_name_kcal; no row rule: it is the oracle arm ORN_T2 of docs/NAMER2.md 0.4)
The oracles read NM2/data/<set>/instances.jsonl for the lists; they are never selectable.

COVERAGE.  An instance is covered by an arm when the arm's file holds a record for it (any status).  A row with nothing to name (missed item, no link) needs no record.  A PLATE is covered by an arm when all its
FIT scored rows are covered (FIT = not a HOLD row; HOLD exists on the sealed set only).  Every table of an arm is computed on the plates it covers; N0 is always compared on the SAME plates.

BOOTSTRAP.  95 % percentile intervals, B = 10 000, numpy default_rng(20261205) (namer2_core.SEED_BOOT) through name_judge.boot_idx; the cluster is a plate (set, scene); the draws are a function of the number of
plates only, so arms (and N0) with the same plate set get the SAME draws and every difference is paired.  Per-plate values come from namer2_price.plate_values (the scorer's own function), name levels from
cropname_core.match_level and, unless --no-judge, namer2_judge.levels (exact OR J1 ok AND J2 ok; a missing verdict is reported, never defaulted: exit status 3).

prepare   writes NM2/scored/<arm>_<set>_names.csv (set, scene, gid, inst, hold, kcal_pop, true_name, n0_name, a5_name, arm_name, status, new_name, changed, covered) for every scored row, FIT and HOLD, need_fallback.txt
          (new names of changed rows that price_row cannot price from the table or the cache, HOLD rows included, union over arms and sets), judge_pairs_fit.tsv (true<TAB>new name of FIT rows, unique, not
          exact) and, ONLY when <results>/selection.json exists, judge_pairs_hold.tsv; prints and writes coverage.json (FIT rows only).  The oracles are always prepared.
score     the FIT tables (docs/NAMER2.md 0.6): per-plate calorie APE per set and pooled with intervals, the paired difference to N0, the secondaries of 0.6 (signed median B2, mean APE B3, their paired differences B4), name levels with paired differences, counts, the 0.8 qualification as a PROPOSAL.
          Writes <out>/tables.md, tables.csv, tables.json.  REFUSES for a set unless <out>/identity/identity_<set>.json exists and checks (a), (b), (c) pass (check (c) is re-evaluated under amendment A1: a
          fallback-priced row passes at relative difference below 1e-12) and its collector table is the one the identity run read.  No HOLD row is priced, counted or printed.
select    docs/NAMER2.md 0.8 as a pure function of the per-plate values stored in <out>/tables.json (select_arms): <out>/selection.json.
pairs     DESCRIPTIVE, not part of the selection: reads <out>/tables.json and writes <out>/pairs.md and pairs.json: every paid arm against every open-only arm (paired difference of the median per-plate APE over the
          plates both cover, pooled and per set, the scorer's shared draws) and the cost of the paid arms per plate (USD of the arms' output files over the plates they cover; N4 with the N3 call it needs).
hold      REFUSES unless <out>/selection.json is tracked and unchanged against git HEAD; then scores the HOLD rows once (sealed set; plate values with hold="only") for the selected arm, N0 and the oracles:
          <out>/hold.md and hold.json, labelled "families not used for fitting".
Exit status: 0 done, 2 refused or a data problem (nothing written), 3 written but incomplete (judge verdicts missing, a set not available yet).
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
import numpy as np  # noqa: E402

from eval import cropname_core as CC  # noqa: E402
from eval import name_judge as NJ  # noqa: E402
from eval import namer2_core as K  # noqa: E402
from eval import namer2_data as D  # noqa: E402
from eval import namer2_judge as NJJ  # noqa: E402
from eval import namer2_price as P  # noqa: E402

REPO = HERE.parents[2]
RESULTS = REPO / "results" / "namer2"
B_DEFAULT = 10000
SELECTABLE = ("N1", "N2", "N3", "N4", "N5", "X1", "X2")
OPEN_ONLY = ("N1", "N5", "X1", "X2")
PAID = ("N2", "N3", "N4")
ORACLES = ("O1", "O1p", "O2")
ARM_ORDER = ("N0",) + ORACLES + SELECTABLE
ARM_DESC = {"N0": "FROZEN-1 as shipped (no change)", "O1": "oracle: perfect chooser over the top-10, exact level", "O1p": "oracle: perfect chooser over the top-10, price level",
            "O2": "oracle: every row priced under its true name", "N1": "open chooser Qwen3-VL-32B-FP8, top-10 + none", "N2": "paid chooser gpt-6.1-terra, top-10 + none",
            "N3": "paid free naming gpt-6.1-terra (first name)", "N4": "paid chooser over top-10 + N3's names", "N5": "open chooser over top-10 + X2's names",
            "X1": "open chooser, top-30 + none", "X2": "open free naming Qwen3-VL-32B-FP8 (first name)"}
SET_ORDER = ("val", "dev", "sealed", "train")
SET_LABEL = {"val": "V", "dev": "D", "sealed": "S-FIT", "train": "T"}
HOLD_LABEL = {"sealed": "S-HOLD"}
SET_TOL = 2.0                        # docs/NAMER2.md 0.8 (b): no set's difference of medians above +2.0 points
OPEN_TOL = 2.0                       # 0.8: an open-only arm within 2.0 points of the best arm's pooled median
LEVELS = ("exact", "price", "both")
LEVEL_TITLE = {"exact": "exact", "price": "price", "both": "both judges"}
EXIT_REFUSED, EXIT_INCOMPLETE = 2, 3


class DataError(ValueError):
    """A problem with the data or the arguments that the command line reports in one line (exit status 2); any other exception keeps its traceback."""


# ---------------------------------------------------------------------------------------------------------------------------------- paths, small helpers
def nm2() -> Path:
    """The local NAMER2 data root (namer2_core.NM2, read at call time); the environment variable NAMER2_NM2 overrides it (tests, another copy of the data)."""
    return Path(os.environ.get("NAMER2_NM2") or K.NM2)


def out_path(arm: str, sname: str) -> Path:
    return nm2() / "out" / arm / f"{sname}.jsonl"


def scored_dir() -> Path:
    return nm2() / "scored"


def default_collect_dir(sname: str) -> Path:
    """Where the collector's kcal_inputs.csv of a set is: results/frozen/<set> for val and dev (committed), NM2/collect/<set> for the others (docs/NAMER2.md layout)."""
    return D.KCAL_TABLES[sname].parent if sname in ("val", "dev") else nm2() / "collect" / sname


def _nn(x) -> str:
    return CC.norm_name(x) if x else ""


def _found(r: dict) -> bool:
    return str(r.get("found")) in ("1", "1.0", "True")


def _inst(r: dict) -> str:
    x = r.get("a5_inst")
    return str(int(float(x))) if x not in (None, "") else ""


def renamable(r: dict) -> bool:
    """A scored row an arm can rename: found, linked to an instance, with a predicted item to re-price."""
    return _found(r) and bool(_inst(r)) and P.has_item(r)


def key_str(k: tuple) -> str:
    return "|".join(str(x) for x in k)


def key_of(s: str) -> tuple:
    a, b = s.split("|", 1)
    return (a, b)


def _rank(s: str) -> int:
    return SET_ORDER.index(s) if s in SET_ORDER else len(SET_ORDER)


def _ci(t):
    return None if t is None else [float(x) for x in t]


def parse_arms(tokens, allow_n0: bool = True) -> list[str]:
    """Arm names from tokens that may hold commas ('N1,N2' or 'N1' 'N2'); unknown names are an error; order and duplicates as given (first occurrence)."""
    out = []
    for tok in tokens or []:
        for a in str(tok).replace(",", " ").split():
            if a == "N0" and not allow_n0:
                continue
            if a not in ARM_ORDER:
                raise DataError(f"unknown arm {a!r} (known: {', '.join(ARM_ORDER)})")
            if a not in out:
                out.append(a)
    return out


def parse_kv(items) -> dict[str, str]:
    out = {}
    for it in items or []:
        if "=" not in it:
            raise DataError(f"expected SET=PATH, got {it!r}")
        k, v = it.split("=", 1)
        out[k.strip()] = v.strip()
    return out


# ---------------------------------------------------------------------------------------------------------------------------------- tables of a set, arm records
@contextlib.contextmanager
def _known_set(sname: str):
    """namer2_price.load_set accepts the sets of namer2_core.SETS only; the train development set is added for the duration of the call (its tables come from --collect-dir / --published-dir)."""
    if sname in K.SETS:
        yield
        return
    old = K.SETS
    K.SETS = tuple(old) + (sname,)
    try:
        yield
    finally:
        K.SETS = old


def load_table(sname: str, collect_dir=None, published_dir=None) -> P.SetTables:
    """The collector tables of a set (FileNotFoundError when they are not there yet)."""
    if sname not in SET_ORDER:
        raise DataError(f"unknown set {sname!r} ({', '.join(SET_ORDER)})")
    cd = Path(collect_dir) if collect_dir else default_collect_dir(sname)
    if sname == "train" and not published_dir:
        raise FileNotFoundError("set train: the published scorer output is not known (give --published-dir train=PATH)")
    with _known_set(sname):
        return P.load_set(sname, cd, published_dir)


def read_arm(arm: str, sname: str) -> dict | None:
    """{(scene, inst): last record} of NM2/out/<arm>/<set>.jsonl; None when the file does not exist (the arm was not run on that set)."""
    p = out_path(arm, sname)
    if not p.exists():
        return None
    recs = {}
    for r in K.read_jsonl(p):
        if r.get("set") != sname or r.get("arm") != arm:
            raise DataError(f"{p}: a record of set {r.get('set')!r} / arm {r.get('arm')!r} in the file of set {sname!r} / arm {arm!r}")
        recs[(r["scene"], str(r["inst"]))] = r
    return recs


def read_lists(sname: str) -> dict | None:
    """{(scene, inst): list10} of NM2/data/<set>/instances.jsonl (the oracles' lists); None when the table is not there."""
    p = nm2() / "data" / sname / "instances.jsonl"
    if not p.exists():
        return None
    return {(r["scene"], str(r["inst"])): list(r["list10"]) for r in K.read_jsonl(p)}


def arm_name_of(arm: str, rec: dict | None) -> str | None:
    """The name an arm gave an instance: None unless the record's status is ok.  Chooser arms: `choice`.  Free arms: `choice` (the first free name) or, when the record has none, names[0]."""
    if not rec or rec.get("status") != "ok":
        return None
    nm = rec.get("choice")
    if not nm and K.ARMS[arm][0] == "free":
        names = rec.get("names") or []
        nm = names[0] if names else None
    return nm.strip() if isinstance(nm, str) and nm.strip() else None


def oracle_name(arm: str, row: dict, list10: list[str] | None) -> str | None:
    """The oracle chooser's name for a row (docs/NAMER2.md 0.4): O1 = a list entry equal to the true name at the exact level; O1p = that entry, else the first price-equivalent entry; O2 = the true name."""
    true = row["true_name"]
    if arm == "O2":
        return true
    nt = _nn(true)
    exact = next((e for e in list10 or [] if _nn(e) == nt), None)
    if exact is not None or arm == "O1":
        return exact
    return next((e for e in list10 or [] if CC.match_level(e, true)["price"]), None)


class MissingFallback(RuntimeError):
    """Some changed row's new name has neither a table row nor a cached fallback answer (it must go to the cluster's namer2_fallback job first)."""

    def __init__(self, names):
        self.names = sorted(set(names))
        super().__init__(f"{len(self.names)} name(s) cannot be priced (no table row, no cached fallback answer): {', '.join(self.names[:12])}{' ...' if len(self.names) > 12 else ''}")


class World:
    """The tables of the sets in play with memoised arm records, instance lists and prices."""

    def __init__(self, tables: dict[str, P.SetTables], cache: Path):
        self.t, self.cache = tables, Path(cache)
        self.lists = {s: read_lists(s) for s in tables}
        self._recs, self._price, self._needs = {}, {}, set()

    def records(self, arm: str, sname: str) -> dict | None:
        if (arm, sname) not in self._recs:
            self._recs[(arm, sname)] = read_arm(arm, sname)
        return self._recs[(arm, sname)]

    def kcal(self, sname: str, scene: str, gid: int, name: str) -> tuple[float | None, bool]:
        """(kcal, needs_fallback) of a scored row re-priced under `name` (namer2_price.price_item, memoised).  Whether a name needs the fallback depends on the name and the cache only, so once a name
        is known to need it every further row with that name answers (None, True) without being priced again (an unpriceable name costs about a second per call)."""
        k = (sname, scene, gid, name)
        if k not in self._price:
            if name in self._needs:
                return None, True
            res = P.price_item(self.t[sname].scored[(scene, gid)], name)
            if res["needs_fallback"]:
                self._needs.add(name)
            self._price[k] = (res["kcal"], bool(res["needs_fallback"]))
        return self._price[k]


def name_rows(world: World, arm: str, sname: str, which: str = "all") -> list[dict]:
    """Every scored row of the set (which = all | fit | hold; HOLD only exists on the sealed set) with the name it takes under `arm` (see the module docstring).  Keys: the columns of the names CSV plus
    found, renamable.  A row with nothing to name has covered = 1."""
    t = world.t[sname]
    recs = None if arm in ORACLES or arm == "N0" else world.records(arm, sname)
    lists = world.lists.get(sname)
    out = []
    for (scene, gid) in sorted(t.scored):
        r = t.scored[(scene, gid)]
        hold = int(r["hold"])
        if (which == "fit" and hold) or (which == "hold" and not hold):
            continue
        n0, a5 = r.get("pred_name") or "", r.get("a5_name") or ""
        row = {"set": sname, "scene": scene, "gid": gid, "inst": _inst(r), "hold": hold, "kcal_pop": r.get("kcal_pop", ""), "true_name": r["true_name"], "n0_name": n0, "a5_name": a5, "arm_name": "",
               "status": "", "new_name": n0, "changed": 0, "covered": 1, "found": int(_found(r)), "renamable": int(renamable(r))}
        if arm != "N0" and row["renamable"]:
            inst = row["inst"]
            if arm in ORACLES:
                li = None if lists is None else lists.get((scene, inst))
                covered, status = (1, "oracle") if (arm == "O2" or li is not None) else (0, "")
                nm = oracle_name(arm, r, li) if covered else None
            else:
                rec = (recs or {}).get((scene, inst))
                covered, status, nm = int(rec is not None), (rec["status"] if rec else ""), arm_name_of(arm, rec)
            new = nm if arm == "O2" else K.row_name(n0, a5, nm, norm=CC.norm_name)
            if not new or _nn(new) == _nn(n0):
                new = n0
            row.update(arm_name=nm or "", status=status, covered=covered, new_name=new, changed=int(_nn(new) != _nn(n0)))
        out.append(row)
    return out


def covered_plates(rows: list[dict]) -> set[str]:
    """The plates (scenes) all of whose rows are covered."""
    return {r["scene"] for r in rows} - {r["scene"] for r in rows if not r["covered"]}


def kcal_map(world: World, sname: str, rows: list[dict], plates: set | None = None) -> dict:
    """{(scene, gid): kcal or None} of the changed rows (on `plates` when given), re-priced under their new names.  MissingFallback when a name needs the cluster's fallback."""
    out, miss = {}, set()
    for r in rows:
        if not r["changed"] or (plates is not None and r["scene"] not in plates):
            continue
        kcal, needs = world.kcal(sname, r["scene"], r["gid"], r["new_name"])
        if needs:
            miss.add(r["new_name"])
        else:
            out[(r["scene"], r["gid"])] = kcal
    if miss:
        raise MissingFallback(miss)
    return out


def item_levels(rows: list[dict], judge: bool) -> tuple[list[dict], list | None]:
    """Per row {exact, price, both}: match_level of the new name against the true name (a missed item is wrong at every level) and, with `judge`, the level both judges accept (namer2_judge.levels;
    `both` None when it is not asked for or when verdicts are missing).  Second value: the (true, name) pairs without a verdict when namer2_judge raised MissingVerdicts, else None."""
    lv, preds = [], []
    for r in rows:
        pred = r["new_name"] if r["found"] and r["new_name"] else None
        m = CC.match_level(pred, r["true_name"]) if pred else {"exact": False, "price": False}
        lv.append({"exact": int(m["exact"]), "price": int(m["price"]), "both": None})
        preds.append(pred)
    missing = None
    if judge and rows:
        try:
            res = NJJ.levels([{"true": r["true_name"], "pred": p, "exact": l["exact"]} for r, p, l in zip(rows, preds, lv)])
            for l, x in zip(lv, res):
                l["both"] = int(x["both_ok"])
        except NJJ.MissingVerdicts as e:
            missing = list(e.pairs)
    return lv, missing


# ---------------------------------------------------------------------------------------------------------------------------------- statistics
class Boot:
    """The shared scene-clustered bootstrap: the draws are numpy default_rng(seed).integers(0, n, size=(B, n)) (name_judge.boot_idx), a function of the number of clusters only, cached; so everything
    computed on the same plate set uses the same draws.  Every method returns None for an empty input."""

    def __init__(self, B: int = B_DEFAULT, seed: int = K.SEED_BOOT):
        self.B, self.seed, self._idx = int(B), int(seed), {}

    def idx(self, n: int) -> np.ndarray:
        if n not in self._idx:
            self._idx[n] = NJ.boot_idx(n, self.B, self.seed)
        return self._idx[n]

    def median(self, v) -> tuple | None:
        v = np.asarray(v, float)
        return NJ.median_ci(v, self.idx(len(v))) if len(v) else None

    def diff(self, a, b) -> tuple | None:
        """median(a) - median(b) over the same plates, both resampled together: (point, 2.5 %, 97.5 %)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        if not len(a):
            return None
        ix = self.idx(len(a))
        d = np.median(a[ix], axis=1) - np.median(b[ix], axis=1)
        return float(np.median(a) - np.median(b)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))

    def mean(self, v) -> tuple | None:
        """mean(v) with its interval over the same draws (point, 2.5 %, 97.5 %): the secondary 'mean APE' of docs/NAMER2.md 0.6."""
        v = np.asarray(v, float)
        if not len(v):
            return None
        m = v[self.idx(len(v))].mean(axis=1)
        return float(v.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))

    def mean_diff(self, a, b) -> tuple | None:
        """mean(a) - mean(b) over the same plates, both resampled together: (point, 2.5 %, 97.5 %)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        if not len(a):
            return None
        ix = self.idx(len(a))
        d = a[ix].mean(axis=1) - b[ix].mean(axis=1)
        return float(a.mean() - b.mean()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))

    def ratio(self, k, n) -> tuple | None:
        """sum(k) / sum(n) over clusters (k, n per cluster)."""
        n = np.asarray(n, float)
        return NJ.ratio_ci(np.asarray(k, float), n, self.idx(len(n))) if len(n) and n.sum() else None


def qualify(arm_vals: dict, n0_vals: dict, boot: Boot) -> dict:
    """docs/NAMER2.md 0.8 for one arm on the plates it covers.  arm_vals / n0_vals: {(set, scene): per-plate value}; N0 must hold every plate of the arm.  (a) the paired difference of the pooled medians
    (arm minus N0, same plates, plates resampled together) has its 95 % interval entirely below 0; (b) the same difference of medians at its point value on every single set is at most +2.0."""
    keys = sorted(arm_vals, key=lambda k: (_rank(k[0]), k[1]))
    if not keys:
        return {"n_plates": 0, "qualifies": False, "pooled_upper_below_0": False, "sets_within_tol": False, "reason": "no covered plate"}
    missing = [k for k in keys if k not in n0_vals]
    if missing:
        raise DataError(f"plates without an N0 value: {missing[:5]}")
    a, b = np.array([arm_vals[k] for k in keys]), np.array([n0_vals[k] for k in keys])
    pooled = boot.diff(a, b)
    per_set = {}
    for s in sorted({k[0] for k in keys}, key=_rank):
        ks = [k for k in keys if k[0] == s]
        aa, bb = np.array([arm_vals[k] for k in ks]), np.array([n0_vals[k] for k in ks])
        per_set[s] = {"n": len(ks), "arm_median": float(np.median(aa)), "n0_median": float(np.median(bb)), "diff": float(np.median(aa) - np.median(bb)), "ci": _ci(boot.diff(aa, bb))}
    worst = max(v["diff"] for v in per_set.values())
    upper_ok, sets_ok = bool(pooled[2] < 0), bool(worst <= SET_TOL)
    return {"n_plates": len(keys), "arm_median": float(np.median(a)), "n0_median": float(np.median(b)), "pooled_diff": _ci(pooled), "pooled_upper_below_0": upper_ok, "per_set": per_set,
            "worst_set_diff": float(worst), "sets_within_tol": sets_ok, "qualifies": upper_ok and sets_ok}


# ---------------------------------------------------------------------------------------------------------------------------------- the tables of a scope (FIT or HOLD)
def _levels_scope(boot: Boot, keys: list, lv_a: dict, lv_0: dict) -> dict:
    """Name levels of one arm and of N0 over the item keys (set, scene, gid), cluster = plate: percent with intervals and the paired difference (arm minus N0) per level."""
    plates = sorted({k[:2] for k in keys}, key=lambda p: (_rank(p[0]), p[1]))
    pix = {p: i for i, p in enumerate(plates)}
    n = np.zeros(len(plates))
    for k in keys:
        n[pix[k[:2]]] += 1
    out = {"items": len(keys), "plates": len(plates)}
    for lvl in LEVELS:
        if any(lv_a[k][lvl] is None or lv_0[k][lvl] is None for k in keys):
            out[lvl] = out["n0_" + lvl] = out["d_" + lvl] = None
            continue
        ka, k0 = np.zeros(len(plates)), np.zeros(len(plates))
        for k in keys:
            ka[pix[k[:2]]] += lv_a[k][lvl]
            k0[pix[k[:2]]] += lv_0[k][lvl]
        out[lvl], out["n0_" + lvl], out["d_" + lvl] = _ci(boot.ratio(ka, n)), _ci(boot.ratio(k0, n)), _ci(boot.ratio(ka - k0, n))
    return out


def compute(world: World, arms: list[str], sets: list[str], which: str = "fit", judge: bool = True, boot: Boot | None = None) -> dict:
    """The numbers of every table for N0 and `arms` on `sets`.  which = fit: the FIT rows, plate value with the HOLD rows dropped; which = hold: the HOLD rows only (plate value hold='only').  Raises
    MissingFallback (after all arms were tried) when some changed row's name cannot be priced.  Judge verdicts that are missing leave the judged level None and are listed under meta.missing_pairs."""
    boot = boot or Boot()
    pm = "drop" if which == "fit" else "only"
    arms = [a for a in ARM_ORDER if a in set(arms) | {"N0"}]
    n0_rows = {s: name_rows(world, "N0", s, which) for s in sets}
    n0_vals = {s: P.plate_values(world.t[s], None, pm) for s in sets}
    n0_sgn = {s: P.plate_values(world.t[s], None, pm, signed=True) for s in sets}        # the signed secondary of docs/NAMER2.md 0.6 (percent of the true plate total, positive = over-estimated)
    fit_plates = {s: sorted({r["scene"] for r in n0_rows[s]}) for s in sets}
    items0 = [r for s in sets for r in n0_rows[s]]
    lv0, miss0 = item_levels(items0, judge)
    n0_lv = {(r["set"], r["scene"], r["gid"]): l for r, l in zip(items0, lv0)}
    R = {"meta": {"which": which, "B": boot.B, "seed": boot.seed, "sets": list(sets), "judge": bool(judge), "arms": [], "missing_pairs": {}, "missing_fallback": []},
         "sets": {s: {"plates": len(fit_plates[s]), "kcal_pop_plates": len(n0_vals[s]), "items": len(n0_rows[s])} for s in sets}, "arms": {}}
    if miss0:
        R["meta"]["missing_pairs"]["N0"] = [list(p) for p in miss0]
    missing_names = set()
    for arm in arms:
        rows = n0_rows if arm == "N0" else {s: name_rows(world, arm, s, which) for s in sets}
        cov = {s: covered_plates(rows[s]) for s in sets}
        try:
            kmaps = {s: ({} if arm == "N0" else kcal_map(world, s, rows[s], cov[s])) for s in sets}
        except MissingFallback as e:
            missing_names.update(e.names)
            continue
        vals = {s: {sc: v for sc, v in P.plate_values(world.t[s], kmaps[s], pm).items() if sc in cov[s]} for s in sets}
        sgn = {s: {sc: v for sc, v in P.plate_values(world.t[s], kmaps[s], pm, signed=True).items() if sc in cov[s]} for s in sets}
        covered_rows = [r for s in sets for r in rows[s] if r["covered"]]
        if arm == "N0":
            lv = {k: l for k, l in n0_lv.items()}
        else:
            lvs, miss = item_levels(covered_rows, judge)
            lv = {(r["set"], r["scene"], r["gid"]): l for r, l in zip(covered_rows, lvs)}
            if miss:
                R["meta"]["missing_pairs"][arm] = [list(p) for p in miss]
        A = {"desc": ARM_DESC[arm], "oracle": arm in ORACLES, "selectable": arm in SELECTABLE, "open_only": arm in OPEN_ONLY, "paid": arm in PAID,
             "plate_values": {key_str((s, sc)): float(v) for s in sets for sc, v in sorted(vals[s].items())}, "scopes": {}}
        for scope in list(sets) + ["pooled"]:
            ss = list(sets) if scope == "pooled" else [scope]
            pk = sorted(((s, sc) for s in ss for sc in vals[s]), key=lambda k: (_rank(k[0]), k[1]))
            a = [vals[k[0]][k[1]] for k in pk]
            b = [n0_vals[k[0]][k[1]] for k in pk]
            sa = [sgn[k[0]][k[1]] for k in pk]
            sb = [n0_sgn[k[0]][k[1]] for k in pk]
            ik = [(r["set"], r["scene"], r["gid"]) for s in ss for r in rows[s] if r["scene"] in cov[s]]
            A["scopes"][scope] = {"plates": len(pk), "ape": _ci(boot.median(a)), "ape_n0": _ci(boot.median(b)), "ape_diff": _ci(boot.diff(a, b)),
                                  "signed": _ci(boot.median(sa)), "signed_n0": _ci(boot.median(sb)), "signed_diff": _ci(boot.diff(sa, sb)),
                                  "mean_ape": _ci(boot.mean(a)), "mean_ape_n0": _ci(boot.mean(b)), "mean_ape_diff": _ci(boot.mean_diff(a, b)),
                                  "levels": _levels_scope(boot, ik, lv, n0_lv) if ik else None}
        A["covered"] = {s: {"fit_plates": len(fit_plates[s]), "covered_plates": len(cov[s]), "kcal_pop_plates": len(n0_vals[s]), "kcal_pop_covered": len(vals[s])} for s in sets}
        A["counts"] = _counts(arm, rows, cov, lv, n0_lv, sets)
        if arm in SELECTABLE and which == "fit":
            A["qualification"] = qualify({key_of(k): v for k, v in A["plate_values"].items()}, {(s, sc): float(v) for s in sets for sc, v in n0_vals[s].items()}, boot)
        R["arms"][arm] = A
        R["meta"]["arms"].append(arm)
    R["meta"]["missing_fallback"] = sorted(missing_names)
    if missing_names:
        raise MissingFallback(missing_names)
    return R


def _counts(arm: str, rows: dict, cov: dict, lv: dict, n0_lv: dict, sets: list[str]) -> dict:
    c = Counter()
    for s in sets:
        for r in rows[s]:
            if not r["renamable"]:
                continue
            c["rows_to_name"] += 1
            if not r["covered"]:
                continue
            c["rows_covered"] += 1
            c["status_" + (r["status"] or "-")] += 1
            if r["status"] == "ok" and r["arm_name"] and _nn(r["arm_name"]) == _nn(r["a5_name"]):
                c["agrees_with_a5"] += 1
            if r["changed"]:
                c["changed"] += 1
                k = (r["set"], r["scene"], r["gid"])
                for lvl in ("price", "exact"):
                    w, n = n0_lv[k][lvl], lv[k][lvl]
                    c[f"{lvl}_wrong_to_right"] += int(not w and n)
                    c[f"{lvl}_right_to_wrong"] += int(w and not n)
    return dict(c)


def stream_totals(arm: str, sets: list[str]) -> dict:
    """Records, prompt tokens, completion tokens and USD of the arm's output files of `sets` (last record per instance; all records, FIT and HOLD alike: a cost, not a score)."""
    t = {"records": 0, "pt": 0, "ct": 0, "usd": 0.0, "files": 0}
    for s in sets:
        recs = read_arm(arm, s) if arm in K.ARMS else None
        if recs is None:
            continue
        t["files"] += 1
        for r in recs.values():
            t["records"] += 1
            t["pt"] += int(r.get("pt") or 0)
            t["ct"] += int(r.get("ct") or 0)
            t["usd"] += float(r.get("usd") or 0.0)
    return t


# ---------------------------------------------------------------------------------------------------------------------------------- the selection (docs/NAMER2.md 0.8), a pure function
def select_arms(values: dict, meta: dict | None = None, selectable=SELECTABLE) -> dict:
    """docs/NAMER2.md 0.8 on stored per-plate values.  values = {arm: {"set|scene": per-plate FIT APE}} with the key 'N0' for every FIT plate and one entry per scored selectable arm (on the plates it
    covers).  meta may give B and seed (default 10 000, 20261205).  Nothing else is read.
      qualify   upper end of the pooled paired interval < 0 and no set's difference of medians above +2.0 (qualify)
      best arm  lowest pooled median among the qualifying arms on the plates covered by ALL of them
      open-only arms are N1, N5, X1, X2: when the best open-only arm qualifies and its median on those plates is within 2.0 points of the best arm's (inclusive), it is SELECTED and the best qualifying paid arm
                is reported as 'what a paid model would add'; otherwise the best arm is reported for the planner (decision best_reported_for_planner, selected null); nothing qualifies: N0 stays."""
    meta = meta or {}
    boot = Boot(meta.get("B", B_DEFAULT), meta.get("seed", K.SEED_BOOT))
    if "N0" not in values:
        raise DataError("values must hold N0's per-plate values")
    to_t = lambda d: {key_of(k): float(v) for k, v in d.items()}      # noqa: E731
    n0 = to_t(values["N0"])
    scored = [a for a in selectable if a in values and values[a]]
    not_scored = [a for a in selectable if a not in scored]
    vals = {a: to_t(values[a]) for a in scored}
    arms = {}
    for a in scored:
        q = qualify(vals[a], n0, boot)
        q.update(open_only=a in OPEN_ONLY, paid=a in PAID)
        arms[a] = q
    qual = [a for a in scored if arms[a]["qualifies"]]
    sel = {"rule": "docs/NAMER2.md 0.8", "B": boot.B, "seed": boot.seed, "selectable_scored": scored, "selectable_not_scored": not_scored, "arms": arms, "qualifying": qual, "common_plates": None,
           "medians_on_common_plates": {}, "best_arm": None, "best_open_arm": None, "best_paid_arm": None, "paid_adds": None, "decision": None, "selected": None, "planner_choice": None, "text": ""}
    comparing = (f"{len(scored)} selectable arm(s) scored ({', '.join(scored) or 'none'}), compared with N0 without correction for multiplicity"
                 f"{'; not scored: ' + ', '.join(not_scored) if not_scored else ''}; 'qualifies' is a development decision, not a confirmation.")
    if not qual:
        sel.update(decision="n0_stays", selected="N0", text=f"No selectable arm qualifies: N0 stays. {comparing}")
        return sel
    common = sorted(set.intersection(*[set(vals[a]) for a in qual]), key=lambda k: (_rank(k[0]), k[1]))
    sel["common_plates"] = len(common)
    if not common:
        best = min(qual, key=lambda a: arms[a]["arm_median"])
        sel.update(best_arm=best, decision="best_reported_for_planner", text=f"{', '.join(qual)} qualify but no plate is covered by all of them, so the arms cannot be ranked on common plates; "
                                                                           f"lowest median on its own plates: {best}. The planner decides with the owner. {comparing}")
        return sel
    med = {a: float(np.median([vals[a][k] for k in common])) for a in qual}
    sel["medians_on_common_plates"] = {"N0": float(np.median([n0[k] for k in common])), **med}
    best = min(qual, key=lambda a: (med[a], selectable.index(a)))
    open_q = [a for a in qual if a in OPEN_ONLY]
    paid_q = [a for a in qual if a in PAID]
    best_open = min(open_q, key=lambda a: (med[a], selectable.index(a))) if open_q else None
    best_paid = min(paid_q, key=lambda a: (med[a], selectable.index(a))) if paid_q else None
    sel.update(best_arm=best, best_open_arm=best_open, best_paid_arm=best_paid)
    plates_txt = f"{len(common)} plates covered by all of {', '.join(qual)}"
    if best_open is not None and med[best_open] - med[best] <= OPEN_TOL:
        sel.update(decision="open_only_selected", selected=best_open)
        # what a paid model would add: the best qualifying paid arm against the selected arm on the plates both cover; with no qualifying paid arm the lowest-median scored paid arm is shown
        # for information (qualifies false)
        paid = best_paid or min((a for a in scored if a in PAID), key=lambda a: (arms[a]["arm_median"], selectable.index(a)), default=None)
        if paid is not None:
            ks = sorted(set(vals[paid]) & set(vals[best_open]), key=lambda k: (_rank(k[0]), k[1]))
            d = boot.diff([vals[paid][k] for k in ks], [vals[best_open][k] for k in ks]) if ks else None
            sel["paid_adds"] = {"arm": paid, "qualifies": paid in qual, "versus": best_open, "plates": len(ks), "median_paid": float(np.median([vals[paid][k] for k in ks])) if ks else None,
                                "median_open": float(np.median([vals[best_open][k] for k in ks])) if ks else None, "diff_paid_minus_open": _ci(d)}
            add = (f" What a paid model would add: {paid} ({'qualifies' if paid in qual else 'does not qualify'}) against {best_open} on the {len(ks)} plates both cover: "
                   + (f"median {sel['paid_adds']['median_paid']:.2f} against {sel['paid_adds']['median_open']:.2f} (paid minus open {d[0]:+.2f} [{d[1]:+.2f}, {d[2]:+.2f}])." if ks else "no common plate."))
        else:
            add = " No paid arm was scored, so there is nothing to report for a paid model."
        why = "it is the best arm" if best_open == best else f"it is within {OPEN_TOL:.1f} points of the best arm {best} ({med[best_open]:.2f} against {med[best]:.2f})"
        sel["text"] = f"Open-only arm {best_open} is selected for FROZEN-2: it qualifies and {why}, on {plates_txt}.{add} {comparing}"
    else:
        sel.update(decision="best_reported_for_planner")
        reason = (f"the best open-only arm {best_open} ({med[best_open]:.2f}) is more than {OPEN_TOL:.1f} points above the best arm" if best_open else "no open-only arm qualifies")
        sel["text"] = (f"Best arm {best} (pooled median {med[best]:.2f} on {plates_txt}; N0 {sel['medians_on_common_plates']['N0']:.2f}) is reported for the planner: {reason}. "
                       f"The planner decides with the owner (planner_choice in this file, committed before hold is run). {comparing}")
    return sel


# ---------------------------------------------------------------------------------------------------------------------------------- gates: identity files, the committed selection
def c_passes_a1(c: dict) -> bool:
    """Check (c) of a stored identity file under amendment A1 of docs/NAMER2.md: a row priced from the cached fallback passes at relative difference below 1e-12 (the rule first written was equality).  A file
    whose status says PASS passes; one that says FAIL passes when every failing row is a fallback-priced row below that tolerance (the first stored dev file)."""
    if c.get("status") == "PASS":
        return True
    fails = c.get("failing") or []
    return bool(fails) and len(fails) == c.get("failing_rows", len(fails)) and all(
        f.get("provenance") == "llm_ingredients" and f.get("rel_diff") is not None and f["rel_diff"] < P.TOL_FALLBACK for f in fails)


def identity_gate(out_dir, sname: str, table: P.SetTables | None = None) -> list[str]:
    """[] when <out>/identity/identity_<set>.json exists, every one of (a), (b), (c) passes (c under A1) and, when `table` is given, the identity run read the same kcal_inputs.csv; else the reasons."""
    p = Path(out_dir) / "identity" / f"identity_{sname}.json"
    if not p.exists():
        return [f"no identity file {p} (python3 -I pipeline/eval/namer2_price.py identity --sets {sname} --out {p.parent})"]
    try:
        d = json.loads(p.read_text())
    except ValueError as e:
        return [f"{p} is not valid JSON ({e})"]
    if d.get("error"):
        return [f"{p} records an error: {d['error']}"]
    why = []
    if d.get("set") != sname:
        why.append(f"{p} is the identity file of set {d.get('set')!r}")
    for k in "ab":
        st = (d.get(k) or {}).get("status")
        if st != "PASS":
            why.append(f"identity check ({k}) of set {sname} is {st}")
    if not c_passes_a1(d.get("c") or {}):
        why.append(f"identity check (c) of set {sname} fails under the A1 rule (fallback rows at relative 1e-12)")
    if table is not None:
        want = ((d.get("tables") or {}).get("kcal_inputs") or {}).get("sha256_16")
        have = P._sha(table.paths["kcal_inputs"])
        if want != have:
            why.append(f"the identity file of set {sname} was computed on another kcal_inputs.csv (sha256 {want}, now {have}): run the identity check again")
    return why


def selection_committed(path) -> tuple[bool, str]:
    """True when `path` is tracked in git and equal to HEAD (git ls-files --error-unmatch, git diff --quiet HEAD -- file); else (False, reason)."""
    p = Path(path).resolve()
    if not p.exists():
        return False, f"{p} does not exist (run select first)"

    def git(*args):
        return subprocess.run(["git", "-C", str(p.parent), *args], capture_output=True, text=True)

    try:
        if git("ls-files", "--error-unmatch", "--", p.name).returncode != 0:
            return False, f"{p} is not tracked in git: commit it before the HOLD rows are scored"
        if git("diff", "--quiet", "HEAD", "--", p.name).returncode != 0:
            return False, f"{p} differs from git HEAD (or HEAD does not hold it): commit it unchanged before the HOLD rows are scored"
    except FileNotFoundError:
        return False, "git is not available"
    return True, "committed and unchanged"


def hold_arm(sel: dict) -> tuple[str | None, str]:
    """(arm to score on the HOLD rows or None, why) from a committed selection.json."""
    s = sel.get("selected")
    if s in SELECTABLE:
        return s, "the selected arm"
    if s == "N0" or sel.get("decision") == "n0_stays":
        return None, "N0 stays: only N0 and the oracles are scored"
    if sel.get("planner_choice") in SELECTABLE:
        return sel["planner_choice"], "the planner's choice recorded in selection.json"
    raise DataError('the selection reports the best arm for the planner and records no choice: add "planner_choice": "<arm>" to selection.json and commit it')


# ---------------------------------------------------------------------------------------------------------------------------------- descriptive pairs (not part of the selection)
def pairs_report(T: dict, boot: Boot) -> dict:
    """Descriptive paired comparisons on the stored FIT per-plate values of a tables.json (docs/NAMER2.md 0.8 names 'what a paid model would add'; the selection itself is select_arms and does not read this):
    every scored paid arm against every scored open-only arm, paired difference of the median per-plate APE (paid minus open, plates both cover, plates resampled together) pooled and per set; the best open-only
    and the best paid arm by pooled median on their own plates; and the cost of the arms (USD and tokens of the arms' output files per instance for every scored arm of K.ARMS, N4 with the N3 call it needs; USD per plate for the paid arms only, whose files
    hold FIT instances only, over the plates with FIT rows that they cover: the open arms' files also hold the HOLD instances, so no per-plate figure is made for them)."""
    arms, sets = T["arms"], list(T["meta"]["sets"])
    vals = {a: {key_of(k): float(v) for k, v in A["plate_values"].items()} for a, A in arms.items() if a in SELECTABLE and A.get("plate_values")}
    med = {a: float(np.median(list(v.values()))) for a, v in vals.items()}
    order = lambda grp: sorted((a for a in grp if a in vals), key=lambda a: (med[a], SELECTABLE.index(a)))      # noqa: E731
    best_open, best_paid = (order(OPEN_ONLY) or [None])[0], (order(PAID) or [None])[0]
    rows = []
    for p in order(PAID):
        for o in order(OPEN_ONLY):
            ks = sorted(set(vals[p]) & set(vals[o]), key=lambda k: (_rank(k[0]), k[1]))
            sc = {}
            for scope in sets + ["pooled"]:
                kk = [k for k in ks if scope == "pooled" or k[0] == scope]
                a_, b_ = [vals[p][k] for k in kk], [vals[o][k] for k in kk]
                sc[scope] = {"plates": len(kk), "median_paid": float(np.median(a_)), "median_open": float(np.median(b_)), "diff_paid_minus_open": _ci(boot.diff(a_, b_))} if kk else None
            rows.append({"paid": p, "open": o, "plates": len(ks), "scopes": sc})
    cost = {}
    for a, A in arms.items():
        if a not in K.ARMS or "stream" not in A or "covered" not in A:
            continue
        plates = sum(A["covered"][s]["covered_plates"] for s in sets if s in A["covered"])
        st = A["stream"]
        usd = float(st.get("usd") or 0.0)
        also = K.FREE_OF.get(a) if a in PAID else None
        if also in arms:
            usd += float(arms[also]["stream"].get("usd") or 0.0)
        recs = int(st.get("records") or 0)
        cost[a] = {"plates": plates, "records": recs, "usd": usd, "usd_per_instance": (usd / recs) if recs else None, "usd_per_plate": (usd / plates) if (plates and a in PAID) else None,
                   "includes_arm": also if also in arms else None, "prompt_tokens_per_instance": (st["pt"] / recs) if recs else None, "completion_tokens_per_instance": (st["ct"] / recs) if recs else None}
    return {"rule": "descriptive only: docs/NAMER2.md 0.8 is applied by select", "B": boot.B, "seed": boot.seed, "sets": sets, "median_pooled_own_plates": med, "best_open_only_arm": best_open,
            "best_paid_arm": best_paid, "pairs": rows, "cost": cost}


def pairs_md(R: dict) -> str:
    lab = {s: SET_LABEL.get(s, s) for s in R["sets"]}
    L = ["# NAMER2: paid against open arms (descriptive; not part of the selection)", "",
         f"Made by `pipeline/eval/namer2_score.py pairs` from the stored per-plate FIT values of tables.json; B = {R['B']}, seed {R['seed']}, the shared draws of the scorer (differences are paired, plates resampled together). "
         "Paid minus open per-plate calorie APE (percentage points; negative = the paid arm has the lower error), medians over the plates both arms cover.", "",
         f"Best open-only arm by pooled median: {R['best_open_only_arm']}; best paid arm: {R['best_paid_arm']} (medians on their own plates: "
         + ", ".join(f"{a} {v:.2f}" for a, v in sorted(R["median_pooled_own_plates"].items())) + ").", ""]
    hdr = ["paid", "open", "plates"] + [f"{lab[s]}: paid median, open median, diff [interval] (n)" for s in R["sets"]] + ["pooled: paid median, open median, diff [interval] (n)"]
    rows = []
    for r in R["pairs"]:
        cells = []
        for scope in R["sets"] + ["pooled"]:
            x = r["scopes"][scope]
            cells.append("n/a" if not x else f"{x['median_paid']:.1f}, {x['median_open']:.1f}, {f_diff(x['diff_paid_minus_open'])} (n {x['plates']})")
        rows.append([r["paid"], r["open"], r["plates"]] + cells)
    L += [NJ.md_table(hdr, rows), "", "## Cost (from the arms' output files of the FIT sets)", ""]
    crow = [[a, c["records"], f"{c['usd']:.4f}" + (f" (with {c['includes_arm']})" if c["includes_arm"] else ""), "n/a" if c["usd_per_instance"] is None else f"{c['usd_per_instance']:.5f}",
             "n/a" if c["usd_per_plate"] is None else f"{c['usd_per_plate']:.5f} ({c['plates']} FIT plates)",
             "n/a" if c["prompt_tokens_per_instance"] is None else f"{c['prompt_tokens_per_instance']:.0f}", "n/a" if c["completion_tokens_per_instance"] is None else f"{c['completion_tokens_per_instance']:.0f}"]
            for a, c in sorted(R["cost"].items(), key=lambda kv: SELECTABLE.index(kv[0]) if kv[0] in SELECTABLE else 99)]
    L += [NJ.md_table(["arm", "instances in the arm's files", "USD", "USD per instance", "USD per plate (paid arms: FIT instances only)", "prompt tokens per instance", "completion tokens per instance"], crow), "",
          "Open arms cost no USD (Qwen3-VL-32B-FP8 on the cluster's GPU: see the job record in docs/NAMER2.md section 2) and their files hold the HOLD instances too (1781 instances in all); the paid arms are "
          "gpt-6.1-terra at the prices of docs/NAMER2.md 0.9 and were run on the FIT instances only (1142).", ""]
    return "\n".join(L)


# ---------------------------------------------------------------------------------------------------------------------------------- rendering
def f_ape(t, nd: int = 1) -> str:
    return "n/a" if t is None else NJ.ci_str(t, nd, 1.0)


def f_diff(t, nd: int = 1) -> str:
    return "n/a" if t is None else NJ.ci_str(t, nd, 1.0, signed=True)


def f_pct(t, nd: int = 1) -> str:
    return "n/a" if t is None else NJ.ci_str(t, nd, 100.0)


def f_pp(t, nd: int = 1) -> str:
    return "n/a" if t is None else NJ.ci_str(t, nd, 100.0, signed=True)


def render(R: dict, mode: str = "fit", note_extra: list[str] | None = None) -> tuple[str, list[dict]]:
    """(markdown, csv rows) of the tables of compute()'s result; mode fit | hold."""
    M, sets = R["meta"], R["meta"]["sets"]
    lab = {s: (SET_LABEL[s] if mode == "fit" else HOLD_LABEL.get(s, s)) for s in sets}
    arms = [a for a in ARM_ORDER if a in R["arms"]]
    csv_rows: list[dict] = []

    def add(table, scope, arm, metric, n, value=None, lo=None, hi=None, **extra):
        csv_rows.append({"table": table, "scope": scope, "arm": arm, "metric": metric, "n": n, "value": value, "lo": lo, "hi": hi, **extra})

    show_pooled = len(sets) > 1
    scopes = list(sets) + (["pooled"] if show_pooled else [])
    sc_name = {**lab, "pooled": "pooled"}
    zero_stream = {"files": 0, "records": 0, "pt": 0, "ct": 0, "usd": 0.0}
    kind = "FIT rows" if mode == "fit" else "HOLD rows (families not used for fitting)"
    L = [f"# NAMER2: {'FIT' if mode == 'fit' else 'HOLD'} tables" + ("" if mode == "fit" else " (families not used for fitting)"), "",
         (f"Made by `pipeline/eval/namer2_score.py {'score' if mode == 'fit' else 'hold'}` from the arms' output files and the collector tables of the sets (docs/NAMER2.md 0.2, 0.6, 0.8). "
          + ("Development numbers: the spent sealed set is development data. The HOLD rows are not scored, counted or printed here; they are scored once, after the selection is committed (`hold`)."
             if mode == "fit" else "Scored once, after selection.json was committed unchanged; N0, the oracles and the selected arm. These rows were never used for a choice.")), "",
         f"Intervals: 95 % percentile bootstrap, B = {M['B']}, numpy default_rng({M['seed']}), cluster = a plate (set, scene), the same draws for every arm with the same plate set, so every difference is paired. "
         f"Plates: the kcal-population plates with {kind}; a plate is covered by an arm when all its scored rows have an answer, and each arm is compared with N0 on the plates it covers. "
         "A plate value is the scorer's per-plate calorie APE (percent) of the rows in play; the HOLD rows are dropped from both totals in the FIT value and are the only rows in the HOLD value.", ""]
    ident = M.get("identity") or {}
    L += ["| set | plates with rows | kcal-population plates | scored items | identity checks (a, b, c) | kcal_inputs.csv (sha256, 16 hex) |", "|---|---|---|---|---|---|"]
    for s in sets:
        i = ident.get(s)
        L.append(f"| {lab[s]} | {R['sets'][s]['plates']} | {R['sets'][s]['kcal_pop_plates']} | {R['sets'][s]['items']} | "
                 + (f"{i['a']}, {i['b']}, {i['c']} (c under amendment A1: {'PASS' if i['c_under_A1'] else 'FAIL'}) | {i['kcal_inputs_sha256_16']} |" if i else "n/a | n/a |"))
    if mode == "fit" and "train" not in sets:
        L += ["", "T (train development set): not yet (its frozen table does not exist; every T column of this document is absent)."]
    if M.get("arms_not_available"):
        L += ["", f"Arms without an output file for these sets (NOT scored): {', '.join(M['arms_not_available'])}."]
    if note_extra:
        L += [""] + note_extra
    L += ["", "How a row takes an arm's name (docs/NAMER2.md 0.2): no answer for its instance (no record, none, bad, error) -> N0's name; the arm's name equals A5's choice at the exact level -> N0's name; "
          "the arm's name equals N0's at the exact level -> N0's name (never re-priced); otherwise the arm's name, priced by the pipeline's own code on the row's own volume. O1 / O1p choose from the "
          "pooled top-10 with the truth known (exact / price level, same row rule); O2 prices every row under its true name.", "",
          "| arm | what it is |", "|---|---|"] + [f"| {a} | {R['arms'][a]['desc']}{' (never selectable)' if R['arms'][a]['oracle'] else ''} |" for a in arms]
    # A
    L += ["", "## A. Per-plate calorie APE (percent), median with its interval", "", NJ.md_table(["arm"] + [lab[s] for s in sets] + (["pooled"] if show_pooled else []), [
        [a] + [(f"{f_ape(R['arms'][a]['scopes'][sc]['ape'])} (n {R['arms'][a]['scopes'][sc]['plates']})" if R["arms"][a]["scopes"][sc]["plates"] else "n/a") for sc in scopes] for a in arms])]
    for a in arms:
        for sc in scopes:
            x = R["arms"][a]["scopes"][sc]
            t = x["ape"]
            add("A_plate_ape", sc_name[sc], a, "median_ape_pct", x["plates"], *(t if t else (None, None, None)))
    # B
    L += ["", "## B. Paired difference to N0 (percentage points of per-plate APE; arm minus N0, medians over the same plates; negative is better)", "",
          NJ.md_table(["arm"] + [f"{lab[s]}: diff [interval] (n)" for s in sets] + (["pooled: N0 median -> arm median", "pooled: diff [interval] (n)"] if show_pooled else []), [
              [a] + [(f"{f_diff(R['arms'][a]['scopes'][s]['ape_diff'])} (n {R['arms'][a]['scopes'][s]['plates']})" if R["arms"][a]["scopes"][s]["plates"] else "n/a") for s in sets]
              + ([(f"{R['arms'][a]['scopes']['pooled']['ape_n0'][0]:.1f} -> {R['arms'][a]['scopes']['pooled']['ape'][0]:.1f}" if R["arms"][a]["scopes"]["pooled"]["plates"] else "n/a"),
                  (f"{f_diff(R['arms'][a]['scopes']['pooled']['ape_diff'])} (n {R['arms'][a]['scopes']['pooled']['plates']})" if R["arms"][a]["scopes"]["pooled"]["plates"] else "n/a")] if show_pooled else [])
              for a in arms if a != "N0"])]
    for a in arms:
        if a == "N0":
            continue
        for sc in scopes:
            x = R["arms"][a]["scopes"][sc]
            t = x["ape_diff"]
            add("B_diff_to_n0", sc_name[sc], a, "median_diff_pts", x["plates"], *(t if t else (None, None, None)), n0_median=(x["ape_n0"][0] if x["ape_n0"] else None))
    # B2-B4: the two secondaries declared in docs/NAMER2.md 0.6 (the primary is the median APE of A and B)
    def sec(a, sc, key, fmt):
        x = R["arms"][a]["scopes"][sc]
        return f"{fmt(x[key])} (n {x['plates']})" if x["plates"] and x.get(key) else "n/a"
    hdr = ["arm"] + [lab[s] for s in sets] + (["pooled"] if show_pooled else [])
    L += ["", "## B2. Secondary (docs/NAMER2.md 0.6): signed per-plate calorie error (percent of the true plate total, positive = the plate total is over-estimated), median with its interval", "",
          NJ.md_table(hdr, [[a] + [sec(a, sc, "signed", f_diff) for sc in scopes] for a in arms])]
    L += ["", "## B3. Secondary (docs/NAMER2.md 0.6): mean per-plate calorie APE (percent), with its interval", "",
          NJ.md_table(hdr, [[a] + [sec(a, sc, "mean_ape", f_ape) for sc in scopes] for a in arms])]
    L += ["", "## B4. Paired differences to N0 of the two secondaries (arm minus N0 over the same plates, plates resampled together; percentage points)", "", "Signed median:", "",
          NJ.md_table(hdr, [[a] + [sec(a, sc, "signed_diff", f_diff) for sc in scopes] for a in arms if a != "N0"]), "", "Mean APE:", "",
          NJ.md_table(hdr, [[a] + [sec(a, sc, "mean_ape_diff", f_diff) for sc in scopes] for a in arms if a != "N0"])]
    for a in arms:
        for sc in scopes:
            x = R["arms"][a]["scopes"][sc]
            for tbl, key, metric in (("B2_signed_median", "signed", "median_signed_pct"), ("B3_mean_ape", "mean_ape", "mean_ape_pct"), ("B4_signed_diff", "signed_diff", "median_signed_diff_pts"),
                                     ("B4_mean_ape_diff", "mean_ape_diff", "mean_ape_diff_pts")):
                if a == "N0" and key.endswith("diff"):
                    continue
                t = x.get(key)
                add(tbl, sc_name[sc], a, metric, x["plates"], *(t if t else (None, None, None)))
    # C
    judged = M["judge"]
    L += ["", "## C. Name levels on the scored items of the covered plates (percent of items; a missed item is wrong at every level)", "",
          "exact and price: `cropname_core.match_level` of the row's name against the true name (the scorer's registered levels). both judges: exact OR (J1 ok AND J2 ok), "
          "`namer2_judge.levels` on the committed verdicts" + ("." if judged else "; NOT computed here (--no-judge)."), ""]
    if M["missing_pairs"]:
        L += ["**Judge verdicts missing**: " + ", ".join(f"{a}: {len(p)} pair(s)" for a, p in sorted(M["missing_pairs"].items())) + "; the judged level of those arms is n/a. "
              "Judge them first (`python3 -I pipeline/eval/namer2_judge.py judge --names <NM2>/scored/judge_pairs_" + ("fit" if mode == "fit" else "hold") + ".tsv --max-usd X`), then score again.", ""]
    lvls = LEVELS if judged else ("exact", "price")
    for sc in scopes:
        rows = []
        for a in arms:
            x = R["arms"][a]["scopes"][sc]["levels"]
            rows.append([a, (str(x["items"]) if x else "0")] + [(f_pct(x[lv]) if x else "n/a") for lv in lvls])
            for lv in lvls:
                t = x[lv] if x else None
                add("C_levels", sc_name[sc], a, f"{lv}_pct", x["items"] if x else 0, *([100 * v for v in t] if t else (None, None, None)))
        L += [f"### {sc_name[sc]}", "", NJ.md_table(["arm", "items"] + [LEVEL_TITLE[lv] for lv in lvls], rows), ""]
    L += ["## C2. Paired difference to N0 in name levels (percentage points; arm minus N0 over the same items, cluster = plate)", ""]
    for sc in scopes:
        rows = []
        for a in arms:
            if a == "N0":
                continue
            x = R["arms"][a]["scopes"][sc]["levels"]
            rows.append([a, (str(x["items"]) if x else "0")] + [(f_pp(x["d_" + lv]) if x else "n/a") for lv in lvls])
            for lv in lvls:
                t = x["d_" + lv] if x else None
                add("C2_levels_diff", sc_name[sc], a, f"{lv}_diff_pp", x["items"] if x else 0, *([100 * v for v in t] if t else (None, None, None)))
        L += [f"### {sc_name[sc]}", "", NJ.md_table(["arm", "items"] + [LEVEL_TITLE[lv] for lv in lvls], rows), ""]
    # D
    cnt = lambda a, k: R["arms"][a]["counts"].get(k, 0)      # noqa: E731
    L += ["## D. Counts (rows with an instance to name; plates; the arms' own output files)", "",
          NJ.md_table(["arm", "rows to name", "rows covered", "plates covered / with rows", "kcal plates covered / all", "ok", "none", "bad", "error", "agrees with A5", "changed vs N0"], [
              [a, cnt(a, "rows_to_name"), cnt(a, "rows_covered"), f"{sum(R['arms'][a]['covered'][s]['covered_plates'] for s in sets)} / {sum(R['sets'][s]['plates'] for s in sets)}",
               f"{sum(R['arms'][a]['covered'][s]['kcal_pop_covered'] for s in sets)} / {sum(R['sets'][s]['kcal_pop_plates'] for s in sets)}", cnt(a, "status_ok"), cnt(a, "status_none"),
               cnt(a, "status_bad"), cnt(a, "status_error"), cnt(a, "agrees_with_a5"), cnt(a, "changed")] for a in arms if a != "N0"]), "",
          "Changed rows by the level of the name (N0's name against the arm's name):", "",
          NJ.md_table(["arm", "changed", "price: wrong -> right", "price: right -> wrong", "exact: wrong -> right", "exact: right -> wrong"], [
              [a, cnt(a, "changed"), cnt(a, "price_wrong_to_right"), cnt(a, "price_right_to_wrong"), cnt(a, "exact_wrong_to_right"), cnt(a, "exact_right_to_wrong")] for a in arms if a != "N0"]), "",
          "Tokens and spend, from the arms' output files of these sets (last record per instance; every record of the file, FIT and HOLD instances alike):", "",
          NJ.md_table(["arm", "files", "records", "prompt tokens", "completion tokens", "USD"], [
              [a, st["files"], st["records"], st["pt"], st["ct"], f"{st['usd']:.4f}"] for a in arms if a in K.ARMS for st in [R["arms"][a].get("stream") or zero_stream]]), ""]
    for a in arms:
        if a == "N0":
            continue
        for k, v in sorted(R["arms"][a]["counts"].items()):
            add("D_counts", "all", a, k, v, v)
        for k, v in (R["arms"][a].get("stream") or {}).items():
            add("D_stream", "all", a, k, v, v)
    # E
    if mode == "fit":
        L += ["## E. Qualification of docs/NAMER2.md 0.8: a PROPOSAL until `select` is run (it is applied there, to the stored per-plate values, and written to selection.json)", "",
              "An arm qualifies when (a) the upper end of its pooled paired interval is below 0 and (b) its difference of medians to N0 is at most +2.0 on every single set. Oracles are never selectable. "
              "Seven selectable arms are compared with N0 without correction: a development decision, not a confirmation.", "",
              NJ.md_table(["arm", "kind", "plates", "N0 median", "arm median", "pooled diff [interval]", "(a) upper < 0", "worst set diff", "(b) sets within +2.0", "qualifies (proposal)"], [
                  [a, "open-only" if a in OPEN_ONLY else "paid", q["n_plates"], f"{q['n0_median']:.1f}" if q["n_plates"] else "n/a", f"{q['arm_median']:.1f}" if q["n_plates"] else "n/a",
                   f_diff(q["pooled_diff"]) if q["n_plates"] else "n/a", "yes" if q["pooled_upper_below_0"] else "no", f"{q['worst_set_diff']:+.1f}" if q["n_plates"] else "n/a",
                   "yes" if q["sets_within_tol"] else "no", "**yes**" if q["qualifies"] else "no"] for a in arms if a in SELECTABLE for q in [R["arms"][a]["qualification"]]]), ""]
        for a in arms:
            if a in SELECTABLE:
                q = R["arms"][a]["qualification"]
                add("E_qualification", "pooled", a, "qualifies_proposal", q["n_plates"], int(q["qualifies"]))
                add("E_qualification", "pooled", a, "pooled_diff_pts", q["n_plates"], *(q["pooled_diff"] if q.get("pooled_diff") else (None, None, None)))
                add("E_qualification", "pooled", a, "worst_set_diff_pts", q["n_plates"], q.get("worst_set_diff"))
    return "\n".join(L).rstrip() + "\n", csv_rows


def write_csv(path: Path, rows: list[dict]) -> None:
    cols = ["table", "scope", "arm", "metric", "n", "value", "lo", "hi"]
    cols += sorted({k for r in rows for k in r} - set(cols))
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------------------------------------------------------------------------- commands
NAMES_COLS = ["set", "scene", "gid", "inst", "hold", "kcal_pop", "true_name", "n0_name", "a5_name", "arm_name", "status", "new_name", "changed", "covered"]


def _write_names_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=NAMES_COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def _write_pairs(path: Path, pairs: set) -> None:
    path.write_text("".join(f"{t}\t{n}\n" for t, n in sorted(pairs)))


def _load_world(sets, a) -> tuple[World | None, dict, list]:
    """(world, tables, problems): the tables of every requested set that exists; a set whose collector tables are not there yet is a problem (named), not an exception."""
    cd, pd = parse_kv(a.collect_dir), parse_kv(a.published_dir)
    tables, problems = {}, []
    for s in sets:
        try:
            tables[s] = load_table(s, cd.get(s), pd.get(s))
        except FileNotFoundError as e:
            problems.append(f"{s}: {e}")
    cache = Path(a.cache) if a.cache else P.ALL_CACHE
    P.setup_pricing(cache)
    return (World(tables, cache) if tables else None), tables, problems


def cmd_prepare(a) -> int:
    arms = parse_arms(a.arms, allow_n0=False)
    arms += [o for o in ORACLES if o not in arms]
    sets = list(a.sets)
    world, tables, problems = _load_world(sets, a)
    if world is None:
        print("REFUSED: no collector tables found.\n  " + "\n  ".join(problems))
        return EXIT_REFUSED
    sd = scored_dir()
    sd.mkdir(parents=True, exist_ok=True)
    need, fit_pairs, hold_pairs, cov_rows = set(), set(), set(), []
    for arm in arms:
        for s in tables:
            if arm not in ORACLES and not out_path(arm, s).exists():
                cov_rows.append({"arm": arm, "set": s, "file": False})
                continue
            rows = name_rows(world, arm, s, "all")
            _write_names_csv(sd / f"{arm}_{s}_names.csv", rows)
            for r in rows:
                if r["changed"] and world.kcal(s, r["scene"], r["gid"], r["new_name"])[1]:
                    need.add(r["new_name"])
                if r["found"] and r["new_name"] and _nn(r["new_name"]) != _nn(r["true_name"]):
                    (hold_pairs if r["hold"] else fit_pairs).add((r["true_name"], r["new_name"]))
            fit = [r for r in rows if not r["hold"]]
            cov = covered_plates(fit)
            kp = set(P.plate_values(tables[s], None, "drop"))
            st = Counter(r["status"] for r in fit if r["renamable"] and r["covered"])
            cov_rows.append({"arm": arm, "set": s, "file": True, "records": len(world.records(arm, s) or {}) if arm not in ORACLES else None,
                             "rows_to_name": sum(r["renamable"] for r in fit), "rows_covered": sum(1 for r in fit if r["renamable"] and r["covered"]),
                             "plates": len({r["scene"] for r in fit}), "plates_covered": len(cov), "kcal_plates": len(kp), "kcal_plates_covered": len(kp & cov),
                             "ok": st["ok"], "none": st["none"], "bad": st["bad"], "error": st["error"], "changed": sum(r["changed"] for r in fit)})
    (sd / "need_fallback.txt").write_text("".join(f"{n}\n" for n in sorted(need)))
    _write_pairs(sd / "judge_pairs_fit.tsv", fit_pairs)
    wrote_hold = (Path(a.results) / "selection.json").exists()
    if wrote_hold:
        _write_pairs(sd / "judge_pairs_hold.tsv", hold_pairs)
    (sd / "coverage.json").write_text(json.dumps(cov_rows, indent=1))
    print("coverage (FIT rows; rows to name = found rows with an instance link; a plate is covered when all its FIT rows have an answer):")
    print("  arm   set     records  rows covered/to name  plates covered/with rows  kcal plates covered/all  ok none bad error  changed")
    for c in cov_rows:
        if not c["file"]:
            print(f"  {c['arm']:<5} {c['set']:<7} no output file")
            continue
        print(f"  {c['arm']:<5} {c['set']:<7} {str(c['records'] if c['records'] is not None else '-'):>7}  {c['rows_covered']:>5}/{c['rows_to_name']:<5}          "
              f"{c['plates_covered']:>4}/{c['plates']:<4}                  {c['kcal_plates_covered']:>3}/{c['kcal_plates']:<3}                 "
              f"{c['ok']:>3} {c['none']:>4} {c['bad']:>3} {c['error']:>5}  {c['changed']:>7}")
    print(f"{len(need)} name(s) need the fallback -> {sd / 'need_fallback.txt'}  (cluster: namer2_fallback.py, then namer2_price.py merge-caches)")
    print(f"{len(fit_pairs)} FIT pair(s) -> {sd / 'judge_pairs_fit.tsv'}  (namer2_judge.py missing / judge --names ...)")
    print(f"HOLD pairs: {'written to ' + str(sd / 'judge_pairs_hold.tsv') if wrote_hold else 'not written (no selection.json yet)'}")
    for p in problems:
        print("SKIPPED (tables not there yet):", p)
    return EXIT_INCOMPLETE if problems else 0


def _gate(sets, tables, out_dir) -> list[str]:
    problems = []
    for s in sets:
        problems += [f"{s}: {x}" for x in identity_gate(out_dir, s, tables.get(s))]
    return problems


def _available(arms, sets) -> tuple[list[str], list[str]]:
    have = [x for x in arms if x in ORACLES or x == "N0" or any(out_path(x, s).exists() for s in sets)]
    return have, [x for x in arms if x not in have]


def _finish(R: dict) -> None:
    """Attach the tokens and spend of each arm's output files (a cost, read from the files, not a score)."""
    for a in R["arms"]:
        R["arms"][a]["stream"] = stream_totals(a, R["meta"]["sets"]) if a in K.ARMS else {"files": 0, "records": 0, "pt": 0, "ct": 0, "usd": 0.0}


def identity_summary(out_dir, sname: str) -> dict:
    """What the identity file of a set says (for the tables' provenance)."""
    d = json.loads((Path(out_dir) / "identity" / f"identity_{sname}.json").read_text())
    return {"status": d.get("status"), "a": d["a"]["status"], "b": d["b"]["status"], "c": d["c"]["status"], "c_under_A1": c_passes_a1(d["c"]), "kcal_inputs_sha256_16": d["tables"]["kcal_inputs"]["sha256_16"],
            "python": d["c"].get("python")}


def cmd_score(a) -> int:
    out = Path(a.out)
    sets, arms = list(a.sets), parse_arms(a.arms)
    world, tables, problems = _load_world(sets, a)
    problems += _gate(sets, tables, out)
    if problems or len(tables) != len(sets):
        print("REFUSED: the FIT tables need, for every requested set, its collector tables and an identity file with every check PASS:\n  " + "\n  ".join(problems))
        return EXIT_REFUSED
    have, absent = _available(arms, sets)
    have += [o for o in ORACLES if o not in have]                  # the oracles are always reported
    for x in absent:
        print(f"arm {x}: no output file for any requested set yet: not scored")
    boot = Boot(a.B)
    try:
        R = compute(world, have, sets, "fit", judge=not a.no_judge, boot=boot)
    except MissingFallback as e:
        print(f"REFUSED: {e}\n  run `namer2_score.py prepare` (names in need_fallback.txt), the cluster's namer2_fallback job and `namer2_price.py merge-caches`, then score again.")
        return EXIT_REFUSED
    _finish(R)
    R["meta"].update(arms_requested=arms, arms_not_available=absent, identity={s: identity_summary(out, s) for s in sets})
    md, rows = render(R, "fit")
    out.mkdir(parents=True, exist_ok=True)
    (out / "tables.md").write_text(md)
    write_csv(out / "tables.csv", rows)
    (out / "tables.json").write_text(json.dumps(R, indent=1))
    print(f"wrote {out / 'tables.md'}, tables.csv, tables.json  (arms: {', '.join(R['meta']['arms'])}; B = {boot.B})")
    for arm in R["meta"]["arms"]:
        s = R["arms"][arm]["scopes"]["pooled"]
        if s["plates"]:
            print(f"  {arm:<4} pooled median APE {s['ape'][0]:.2f} (n {s['plates']})" + (f", diff to N0 {s['ape_diff'][0]:+.2f} [{s['ape_diff'][1]:+.2f}, {s['ape_diff'][2]:+.2f}]" if arm != "N0" else ""))
    if R["meta"]["missing_pairs"]:
        n = len({tuple(p) for ps in R["meta"]["missing_pairs"].values() for p in ps})
        print(f"JUDGE VERDICTS MISSING: {n} (true, name) pair(s) for arms {sorted(R['meta']['missing_pairs'])}: the judged level is n/a for them. "
              f"Run `python3 -I pipeline/eval/namer2_judge.py judge --names {scored_dir() / 'judge_pairs_fit.tsv'} --max-usd X` (after `namer2_score.py prepare`), then score again.")
        return EXIT_INCOMPLETE
    return 0


def cmd_select(a) -> int:
    out = Path(a.out)
    tp = out / "tables.json"
    if not tp.exists():
        print(f"REFUSED: {tp} not found (run score first)")
        return EXIT_REFUSED
    T = json.loads(tp.read_text())
    if T["meta"].get("which") != "fit":
        print(f"REFUSED: {tp} is not a FIT table file")
        return EXIT_REFUSED
    values = {arm: A["plate_values"] for arm, A in T["arms"].items() if arm == "N0" or arm in SELECTABLE}
    sel = select_arms(values, {"B": T["meta"]["B"], "seed": T["meta"]["seed"]})
    sel["tables_json"] = {"file": tp.name, "sha256_16": P._sha(tp)}
    (out / "selection.json").write_text(json.dumps(sel, indent=1))
    print(f"decision: {sel['decision']}; selected: {sel['selected']}; best arm: {sel['best_arm']}; qualifying: {sel['qualifying']}")
    print(sel["text"])
    print(f"wrote {out / 'selection.json'} (commit it unchanged BEFORE running hold)")
    return 0


def cmd_pairs(a) -> int:
    out = Path(a.out)
    tp = out / "tables.json"
    if not tp.exists():
        print(f"REFUSED: {tp} does not exist (run score first)")
        return EXIT_REFUSED
    T = json.loads(tp.read_text())
    R = pairs_report(T, Boot(T["meta"]["B"], T["meta"]["seed"]))
    R["tables_json"] = {"file": tp.name, "sha256_16": P._sha(tp)}
    (out / "pairs.json").write_text(json.dumps(R, indent=1))
    (out / "pairs.md").write_text(pairs_md(R))
    print(f"wrote {out / 'pairs.md'}, pairs.json (best open-only arm {R['best_open_only_arm']}, best paid arm {R['best_paid_arm']}, {len(R['pairs'])} pairs)")
    return 0


def cmd_hold(a) -> int:
    out = Path(a.out)
    ok, why = selection_committed(out / "selection.json")
    if not ok:
        print(f"REFUSED: the HOLD rows are scored only after the selection is committed: {why}")
        return EXIT_REFUSED
    sel = json.loads((out / "selection.json").read_text())
    try:
        arm, arm_why = hold_arm(sel)
    except DataError as e:
        print(f"REFUSED: {e}")
        return EXIT_REFUSED
    sets = ["sealed"]
    world, tables, problems = _load_world(sets, a)
    problems += _gate(sets, tables, out)
    if problems or not tables:
        print("REFUSED: the HOLD rows need the sealed set's collector tables and an identity file with every check PASS:\n  " + "\n  ".join(problems))
        return EXIT_REFUSED
    arms = (["N0"] + list(ORACLES) + ([arm] if arm else []))
    have, absent = _available(arms, sets)
    for x in absent:
        print(f"arm {x}: no output file for the sealed set: not scored")
    boot = Boot(a.B)
    try:
        R = compute(world, have, sets, "hold", judge=not a.no_judge, boot=boot)
    except MissingFallback as e:
        print(f"REFUSED: {e}")
        return EXIT_REFUSED
    _finish(R)
    R["meta"].update(selection={"arm": arm, "why": arm_why, "decision": sel.get("decision"), "selected": sel.get("selected")}, arms_not_available=absent, identity={s: identity_summary(out, s) for s in sets})
    md, rows = render(R, "hold", [f"Selection (committed selection.json): {sel.get('decision')}; arm scored here: {arm or 'none (N0 stays)'} ({arm_why}).",
                                  "The judged level needs verdicts for the HOLD pairs: `judge_pairs_hold.tsv` from `prepare` after selection.json exists."])
    (out / "hold.md").write_text(md)
    (out / "hold.json").write_text(json.dumps(R, indent=1))
    write_csv(out / "hold.csv", rows)
    print(f"wrote {out / 'hold.md'}, hold.json (arms: {', '.join(R['meta']['arms'])})")
    if arm in absent:
        print(f"INCOMPLETE: the selected arm {arm} has no output file for the sealed set (run it on the HOLD instances first); N0 and the oracles were scored")
        return EXIT_INCOMPLETE
    if R["meta"]["missing_pairs"]:
        n = len({tuple(p) for ps in R["meta"]["missing_pairs"].values() for p in ps})
        print(f"JUDGE VERDICTS MISSING for the HOLD rows: {n} pair(s) for arms {sorted(R['meta']['missing_pairs'])}: judged level n/a. Run `namer2_judge.py judge --names {scored_dir() / 'judge_pairs_hold.tsv'} --max-usd X` after `prepare`.")
        return EXIT_INCOMPLETE
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, sets: bool = True):
        if sets:
            p.add_argument("--sets", nargs="+", default=["val", "dev", "sealed"], choices=list(SET_ORDER))
        p.add_argument("--collect-dir", nargs="+", action="extend", default=[], metavar="SET=PATH", help="directory with the collector's kcal_inputs.csv of a set (default results/frozen/<set> or NM2/collect/<set>)")
        p.add_argument("--published-dir", nargs="+", action="extend", default=[], metavar="SET=PATH", help="directory with the published rows_items.csv / rows_scenes.csv / summary.json of a set")
        p.add_argument("--cache", type=Path, default=None, help="merged kcal fallback cache (default NM2/caches/kcal_cache_all.json)")

    p = sub.add_parser("prepare", help="names per arm and set, need_fallback.txt, judge pair files, coverage")
    p.add_argument("--arms", nargs="+", required=True)
    p.add_argument("--results", type=Path, default=RESULTS, help="where selection.json lives (judge_pairs_hold.tsv is written only if it exists)")
    common(p)
    p = sub.add_parser("score", help="the FIT tables")
    p.add_argument("--arms", nargs="+", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--no-judge", action="store_true")
    p.add_argument("--B", type=int, default=B_DEFAULT)
    common(p)
    p = sub.add_parser("select", help="docs/NAMER2.md 0.8 on the stored per-plate values")
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("pairs", help="descriptive: paid against open arms and the cost per plate, from tables.json")
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("hold", help="the HOLD rows, once, after selection.json is committed")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--no-judge", action="store_true")
    p.add_argument("--B", type=int, default=B_DEFAULT)
    common(p, sets=False)
    return ap


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    try:
        return {"prepare": cmd_prepare, "score": cmd_score, "select": cmd_select, "pairs": cmd_pairs, "hold": cmd_hold}[a.cmd](a)
    except (DataError, FileNotFoundError) as e:
        print(f"ERROR {type(e).__name__}: {e}")
        return EXIT_REFUSED


if __name__ == "__main__":
    sys.exit(main())
