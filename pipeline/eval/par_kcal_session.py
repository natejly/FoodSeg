"""PAR/kcal stage K8: the read-out tool of the weighed real capture session (docs/KCAL_SESSION.md; the definitions are section 1 of that document).

It prices the volumes of a volume-arm table with this track's frozen re-pricing function and reads them against the weighed masses:
  S  = the shipped rule fed with the volume through the carve convention (mode `s` of par_kcal_price),
  F1 = the frozen function of docs/KCAL_STAGE.md section 4 (mode `dsh`, results/par_kcal/frozen/table.json, checked against FREEZE.json before use),
  F2 = optional second version: `--version2` = version 2 AS FROZEN (results/par_kcal/v2/, freeze commit c0c9754d0bbbba63eee680f52e3b3df6e7d42d12; read only after par_kcal_v2.verify_v2 has passed,
       otherwise the run stops; priced by par_kcal_v2.price_v2 under the steps in force: (a) equality of the normalised names, (b) the alias map built from the sheet; its ranges use the
       version-2 half-widths and, at E3, the version-2 residuals convolved with the development volume errors of version 1), or any table of the same schema through
       --table2 / --halfwidths2 / --resid2 (the two ways exclude each other).
Read-outs: D (the density stage alone, at the displacement volume and the true name), M (mass of each volume arm, true name and the chain's own name),
K (kcal), R (share of weighed masses inside the 80 % ranges).  Statistics: per cell and line the median of |e_i| and the mean of e_i with 95 % percentile
intervals from a bootstrap that resamples plates (10 000, seed 20261203, a fresh generator per cell), paired lines against the chain's own value and against S.
No verdict is attached to any line.

Two commands (from the worktree, through the wrapper run_py.sh mod par_kcal_session ...):
  readout --three-volumes three_volumes.csv --items items.csv [--per-item per_item_all.csv | --fetch DIR] [--arm LABEL=COLUMN ...] [--arm-file support_items.csv] [--table2 P --halfwidths2 P [--resid2 P]]
          [--version2] [--f2-status exploratory|registered] [--primary-order masks-first] [--item-table] [--rehearsal] --out DIR
  price   --arms arms.csv --truth truth.csv [--table2 P --halfwidths2 P [--resid2 P]] [--version2] [--f2-status ..] [--primary-order masks-first] [--item-table] [--rehearsal] --out DIR
`readout` is the adapter (MAIN's session outputs -> the two generic tables, written to DIR as arms_generic.csv and truth_generic.csv) followed by the core that `price` runs.

Generic input.  Arm table, one row per (stage order, scan, item, arm, name kind): order, scan, item, arm, volume_ml, name_kind (true | chain), name; optional mode (guided | free,
default guided), gate_estimator, chain_name, chain_mass_g, chain_kcal (the chain's own values of the matched item, repeated on every row of that scan and item).  Truth table, one
row per item: item, plate, food_name, mass_g, volume_ml; optional name_aliases, shape_class, kcal_per_100g, valid_mass, valid_volume (1 / 0; without them a value is valid when it is
positive and finite).  A row without a positive finite volume is counted, not priced; a name without a row of the table is priced by the shipped rule and says so; a name without a
nutrition row gives no kcal (or the shipped generic row, flagged) and is counted.  Names of TEST categories are priced: the one guard that refuses them is lifted the way the
held-out scorer lifts it (par_kcal_heldout.heldout_guards_lifted, after FREEZE.json has been validated) and restored on exit, also after an exception.

Outputs (--out): arm_items.csv item_errors.csv cells.csv paired.csv density_items.csv ranges.csv range_items.csv tables.md run.json (+ arms_generic.csv, truth_generic.csv from
`readout`).  Everything but run.json is deterministic: sorted rows, 12 significant digits, two runs are byte-identical.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import json
import math
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from eval import par_kcal_e100 as E100
from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_truth as T

ROOT = T.ROOT
V2_ROOT = None                      # the checkout whose results/par_kcal/v2 `--version2` reads (None = this one); the tests point it at a scratch copy to show the refusal
TOOL_FILE = Path(__file__).resolve()
VERSION = "par_kcal_session v1 (stage K8)"
SEED, B_BOOT = 20261203, 10000
FRONT = ("S", "F1", "F2")
ORDERS_MAIN = (("automatic", "root"), ("masks-first", "root_m"))           # MAIN's realsession_driver.ORDERS: order -> folder of the fetched run files
ARM_OF_MODE = {"guided": "FROZEN1", "free": "SEG"}                          # MAIN's realsession_threevol.ARM_OF_MODE: the frozen pipeline's arm of a scan mode
DEFAULT_ARMS = (("gate", "stock_ml", "shipped gate (stock_ml)"), ("e1", "plane_ml", "E1 plane closing (plane_ml)"), ("e2", "carve_ml", "E2 forced carve (carve_ml)"),
                ("e3", "e3_ml", "E3 blend w = 0.75 (e3_ml)"), ("e4", "e4_ml", "E4 blend w = 0.5 (e4_ml)"))
A9_ARMS = tuple((f"e{k}s", f"e{k}s_ml", f"E{k}s (e{k}s_ml, A9)") for k in (1, 2, 3, 4))      # MAIN's A9 columns, priced when present (names assumed, see docs/KCAL_SESSION.md)
ARM_ORDER = [a[0] for a in DEFAULT_ARMS + A9_ARMS]


def arms_in(rows) -> list:
    """The arm labels of `rows`: the known arms in the order of the spec (gate, E1 to E4, then E1s to E4s), unknown labels after them, sorted."""
    have = {r["arm"] for r in rows}
    return [a for a in ARM_ORDER if a in have] + sorted(have - set(ARM_ORDER))


NOT_A_RESULT = "not a result: circular"
REHEARSAL_TITLE = "rehearsal, development data, two scans of one meal"
ARM_REQUIRED = ("order", "scan", "item", "arm", "volume_ml", "name_kind", "name")
ARM_OPTIONAL = ("mode", "gate_estimator", "chain_name", "chain_mass_g", "chain_kcal")
TRUTH_REQUIRED = ("item", "plate", "food_name", "mass_g", "volume_ml")
TRUTH_COLS = ["item", "plate", "food_name", "name_aliases", "shape_class", "mass_g", "volume_ml", "kcal_per_100g", "valid_mass", "valid_volume"]
# the limits of MAIN's sheet validator (pipeline/eval/realsession_sheet.py LIMITS) that decide validity
LIM = {"mass_g": (1.0, 2000.0), "reading_g": (1.0, 3000.0), "holder_blank_g": (0.0, 200.0), "water_temp_c": (5.0, 35.0), "kcal_per_100g": (0.0, 900.0),
       "min_volume_ml": 20.0, "spread_abs_ml": 1.0, "spread_rel": 0.02, "mass_drift_pct": 3.0}

fnum = H.fnum
sha256_file = H.sha256_file


def _v2():
    """Version 2's module (amendment A4, freeze commit c0c9754d0bbbba63eee680f52e3b3df6e7d42d12), imported only when a run asks for it: a run without --version2 loads what it always loaded."""
    from eval import par_kcal_v2 as V
    return V


class SessionError(RuntimeError):
    """An input of the tool is missing or malformed (the run stops, nothing is written)."""


# ======================================================================== small helpers ==============================================================
def num(x):
    """float of a cell, or None when blank, not a number or not finite."""
    if x is None or isinstance(x, bool):
        return None
    if isinstance(x, (int, float, np.integer, np.floating)):
        v = float(x)
    else:
        s = str(x).strip()
        if s == "" or s.lower() in ("none", "nan", "na", "n/a"):
            return None
        try:
            v = float(s)
        except ValueError:
            return None
    return v if math.isfinite(v) else None


def truthy(x, default=False) -> bool:
    s = str(x).strip().lower() if x is not None else ""
    return default if s == "" else s in ("true", "1", "yes", "y", "t")


def pct(v, ref):
    return None if (v is None or ref is None or ref <= 0) else 100.0 * (v - ref) / ref


def fm(x, d=1, sign=False) -> str:
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return ""
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    return s.lstrip("+-") if float(s) == 0.0 else s


def fci(lo, hi, d=1, sign=False) -> str:
    return "" if lo is None or hi is None else f"[{fm(lo, d, sign)}, {fm(hi, d, sign)}]"


def read_csv_rows(path, required=(), what="file"):
    """(header, rows) of a csv whose `#` lines are skipped (the rule of MAIN's sheet reader); cells are stripped strings."""
    p = Path(path)
    if not p.is_file():
        raise SessionError(f"{what} {p} not found")
    lines = [ln for ln in p.read_text(encoding="utf-8-sig").splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        raise SessionError(f"{what} {p} is empty")
    rd = csv.DictReader(lines)
    head = [h.strip() for h in (rd.fieldnames or [])]
    missing = [c for c in required if c not in head]
    if missing:
        raise SessionError(f"{what} {p}: missing column(s) {missing}")
    return head, [{k.strip(): (v or "").strip() for k, v in r.items() if k is not None} for r in rd]


# ======================================================================== guard, function versions ====================================================
@contextlib.contextmanager
def test_names_priceable(check_pipeline: bool = True):
    """FREEZE.json is validated first (every sha256 of its 17 files equals the file on disk; FreezeError otherwise), then, unless `check_pipeline` is False, the frozen
    pipeline's fingerprint and data files (H.verify_pipeline); only then the one guard that refuses TEST category names is lifted, exactly as the held-out scorer lifts it
    (H.heldout_guards_lifted), and it is restored on exit, also when an exception leaves the block.  Yields {"freeze": ValidatedFreeze, "pipeline": check or None}."""
    fz = H.validate_freeze()
    pipe = H.verify_pipeline(fz.record) if check_pipeline else None
    with H.heldout_guards_lifted(fz):
        yield {"freeze": fz, "pipeline": pipe}


def check_table(table: dict, label: str) -> None:
    rows = table.get("rows") if isinstance(table, dict) else None
    if not isinstance(rows, dict):
        raise SessionError(f"{label}: the table has no `rows` object (schema of results/par_kcal/frozen/table.json)")
    for key, row in rows.items():
        for f in ("n", "d_row", "d_shrunk"):
            v = num(row.get(f)) if isinstance(row, dict) else None
            if v is None or v <= 0:
                raise SessionError(f"{label}: row {key!r} has no positive number in `{f}`")
        if not row.get("category"):
            raise SessionError(f"{label}: row {key!r} has no `category`")


def check_halfwidths(hw: dict, label: str) -> None:
    w = hw.get("half_widths") if isinstance(hw, dict) else None
    if not isinstance(w, dict):
        raise SessionError(f"{label}: no `half_widths` object (schema of results/par_kcal/frozen/halfwidths.json)")
    for k in ("mass|row", "mass|shipped rule"):
        if not isinstance(w.get(k), dict) or "h" not in w[k] or "residual_column" not in w[k]:
            raise SessionError(f"{label}: half_widths has no usable entry {k!r} (needs `h` and `residual_column`)")


class Fn:
    """One version of the re-pricing function: a table (rows), its half-widths and, for the convolved ranges, its residual columns (a dict column -> array)."""

    def __init__(self, label, table_path, hw_path, resid_path=None, version2=None):
        self.label, self.table_path, self.hw_path, self.resid_path = label, Path(table_path), Path(hw_path), (Path(resid_path) if resid_path else None)
        self.version2 = version2                       # None: rows are found by `resolve_row` (version 1's rule); else the record of the verified, frozen version 2 (`frozen_version2`)
        self.table = json.loads(self.table_path.read_text())
        self.hw = json.loads(self.hw_path.read_text())
        check_table(self.table, label)
        check_halfwidths(self.hw, label)
        if self.resid_path:
            self.resid = _v2().load_resid_v2(self.resid_path) if version2 else H.load_resid(self.resid_path)     # version 2 keeps its own population rule for the residual columns
        else:
            self.resid = None
        self.table_sha256, self.hw_sha256 = sha256_file(self.table_path), sha256_file(self.hw_path)
        self.resid_sha256 = sha256_file(self.resid_path) if self.resid_path else None

    @classmethod
    def frozen_version2(cls, root=None) -> "Fn":
        """F2 = version 2 AS FROZEN: `par_kcal_v2.verify_v2` compares every file listed in results/par_kcal/v2/FREEZE_V2.json with the disk (the module, six version-1 modules, FREEZE.json, the volume
        errors, table, half-widths, residuals) and the steps in force with the module's; ONLY WHEN IT PASSES are table.json, halfwidths.json and resid_true_volume.csv of that folder read; otherwise
        SessionError (the run stops).  `root` is the checkout (default: this one; a test points it at a scratch copy)."""
        V = _v2()
        root = Path(root) if root else ROOT
        try:
            ver = V.verify_v2(root=root)
        except H.FreezeError as e:
            raise SessionError(f"version 2 is not verified, the run stops and results/par_kcal/v2 is not read: {e}") from e
        d = root / "results" / "par_kcal" / "v2"
        try:
            P.load_table(d / "table.json", d / "table.sha256.txt")                       # the table against its own recorded hash: a second statement of the same file
        except (ValueError, OSError, KeyError, IndexError) as e:
            raise SessionError(f"version 2: results/par_kcal/v2/table.json does not equal table.sha256.txt: {e}") from e
        rec = json.loads((d / "FREEZE_V2.json").read_text())
        info = {"freeze_file": "results/par_kcal/v2/FREEZE_V2.json", "freeze_file_sha256": ver["freeze_file_sha256"], "files_verified": ver["files"], "steps_in_force": list(ver["steps_in_force"]),
                "version_1_freeze_commit": (rec.get("version_1") or {}).get("freeze_commit"), "clock_of_freeze_file": (rec.get("clock") or {}).get("local")}
        return cls("F2", d / "table.json", d / "halfwidths.json", d / "resid_true_volume.csv", version2=info)

    def resolve(self, name, aliases=None, alias_map=None):
        """(row | None, step | None) of this function for `name`: version 1's rule for a function without `version2` (equality of the normalised names; step 'a'); for version 2 the frozen steps in
        force, (a) equality of the normalised names and (b) `alias_map` (alias -> food name of the sheet, used only when that food name is itself a key of the table), with the guard of A4 item 6."""
        if self.version2:
            return _v2().resolve_row(name, self.table, alias_map)
        row = resolve_row(name, self.table, aliases)
        return row, ("a" if row is not None else None)

    def conv_h(self, volerr, sensor, source, masks) -> float:
        """Convolved half-width of the blend (arm C1) and this function's residuals at true volume (mass): version 2 through `par_kcal_v2.conv_h_v2`, any other through `par_kcal_heldout.conv_h`."""
        f = _v2().conv_h_v2 if self.version2 else H.conv_h
        return f(self.hw, self.resid, volerr, sensor, "mass", source, "C1", masks)

    def describe(self) -> dict:
        d = {"label": self.label, "table": str(self.table_path), "table_sha256": self.table_sha256, "table_version": self.table.get("version"),
             "table_rows": len(self.table["rows"]), "halfwidths": str(self.hw_path), "halfwidths_sha256": self.hw_sha256,
             "residuals": str(self.resid_path) if self.resid_path else None, "residuals_sha256": self.resid_sha256}
        if self.version2:
            d["version2"] = self.version2
        return d


def load_f1(freeze) -> Fn:
    """F1 = the frozen files; their sha256 must equal the ones FREEZE.json lists (validate_freeze has checked the disk against it; this is the explicit statement for the files used)."""
    files = freeze.record["files"]
    for p in (H.TABLE_JSON, H.HALFWIDTHS_JSON, H.RESID_CSV):
        rel = str(p.relative_to(ROOT))
        if files.get(rel) != sha256_file(p):
            raise SessionError(f"F1: {rel} does not equal the sha256 listed in FREEZE.json")
    return Fn("F1", H.TABLE_JSON, H.HALFWIDTHS_JSON, H.RESID_CSV)


def resolve_row(name: str, table: dict, aliases=None):
    """The row of `table` that prices `name`, or None.  VERSION 1's RULE: equality of the normalised names (`foodscan.density_table.norm`), no synonym, no fuzzy match, no alias.
    `aliases` (the sheet's accepted names of the true name) is accepted and ignored here: it is the hook for a later version's resolution, the only place that has to change."""
    return table["rows"].get(P.norm_name(name))


def _fres(mass, v, src, n, cat, l0) -> dict:
    return {"mass_g": mass, "density_g_ml": mass / v, "source": src, "row_n": n, "row_category": cat, "kcal_e0": None if l0["kcal"] is None else mass * l0["kcal"] / 100.0}


def sheet_alias_map(truth: dict) -> tuple:
    """The alias map of step (b) of version 2, built from the sheet: every alias in `name_aliases` of a FOOD item of the sheet -> that item's `food_name`.  Step (b) (par_kcal_v2.resolve_row)
    uses a pair only when the normalised food name is itself a key of the table, i.e. when that food name resolves to a row by step (a); an alias whose food has no row therefore reaches no row.
    Left out: an alias with an empty normalised form, an alias that normalises to its own item's food name (step (a) covers it), and an alias to which two items give DIFFERENT food names
    (ambiguous).  Returns ({alias: food_name}, info)."""
    owners: dict = {}                                                  # normalised alias -> set of normalised food names that claim it
    for _, t in sorted(truth.items()):
        nf = P.norm_name(t["food_name"]) if t["food_name"] else ""
        for a in t["aliases"]:
            na_ = P.norm_name(a)
            if na_ and nf and na_ != nf:
                owners.setdefault(na_, set()).add(nf)
    out, ambiguous, empty = {}, set(), set()
    for _, t in sorted(truth.items()):
        nf = P.norm_name(t["food_name"]) if t["food_name"] else ""
        for a in t["aliases"]:
            na_ = P.norm_name(a)
            if not na_ or not nf:
                empty.add(a)
            elif na_ == nf:
                continue
            elif len(owners[na_]) > 1:
                ambiguous.add(a)
            else:
                out[a] = t["food_name"]
    return out, {"aliases_in_map": len(out), "aliases_left_out_ambiguous": sorted(ambiguous), "aliases_left_out_empty_after_normalising": sorted(empty)}


def price_one(name: str, volume_ml: float, fns, aliases=None, alias_map=None) -> dict:
    """S and every function of `fns` for one name and volume.  A version-1-like function: the arithmetic of par_kcal_price.price_modes (mass = volume x d_shrunk of the resolved row, else the shipped
    mass of the one frozen S call; kcal = mass x the E0 value per 100 g of the name), with the row taken from `resolve_row` (`aliases`: the hook of version 1's rule, which ignores it).  The version-2
    function (`fn.version2`): `par_kcal_v2.price_v2` with `alias_map` (`sheet_alias_map`), mode dsh; its result also carries `resolve_step` ('a', 'b' or None) and `row_name`.
    Must run inside `test_names_priceable` for a TEST name."""
    v = P._volume(volume_ml)
    E100.check_name(name)
    s = P._shipped(name, v)
    l0 = P._lookup(name, "E0")
    shipped = float(s["mass_ship"])
    out = {"name": name, "volume_ml": v, "shipped_kind": s["kind"], "shipped_mass_g": shipped, "kcal100_e0": l0["kcal"], "kcal100_e0_source": P._src(l0),
           "nutrition_table": l0["table"], "f": {"S": _fres(shipped, v, "shipped rule", None, None, l0)}}
    for fn in fns:
        if fn.version2:
            r2 = _v2().price_v2(name, v, fn.table, aliases=alias_map, mode="dsh")
            out["f"][fn.label] = {"mass_g": r2["mass_g"], "density_g_ml": r2["density_g_ml"], "source": r2["density_source"], "row_n": r2["row_n"], "row_category": r2["row_category"],
                                  "kcal_e0": r2["kcal_e0"], "resolve_step": r2["resolve_step"], "row_name": r2["row_name"]}
            continue
        row = resolve_row(name, fn.table, aliases)
        out["f"][fn.label] = dict(out["f"]["S"]) if row is None else _fres(v * row["d_shrunk"], v, "row", row["n"], row["category"], l0)
    return out


# ======================================================================== bootstrap ==================================================================
_COUNTS: dict = {}


def _plate_counts(G: int, B: int, seed: int):
    """B x G matrix: how often each plate is drawn in each resample; the draws are numpy.random.default_rng(seed).integers(0, G, size=(B, G)), the registered bootstrap's draws
    (a fresh generator per call; a pure function of its arguments, so it is cached)."""
    key = (G, B, seed)
    if key not in _COUNTS:
        d = np.random.default_rng(seed).integers(0, G, size=(B, G))
        c = np.zeros((B, G))
        for g in range(G):
            c[:, g] = (d == g).sum(axis=1)
        _COUNTS[key] = c
    return _COUNTS[key]


def boot_values(v, plate_idx, G, stat, B, seed):
    """The statistic (mean | median) of each of the B resamples of plates; the median follows numpy.median on the expanded sample."""
    W = _plate_counts(G, B, seed)[:, plate_idx]
    if stat == "mean":
        return (W @ v) / W.sum(axis=1)
    o = np.argsort(v, kind="stable")
    vs, C = v[o], np.cumsum(W[:, o], axis=1)
    N = C[:, -1]
    k_lo = (C > np.floor((N - 1) / 2)[:, None]).argmax(axis=1)
    k_hi = (C > np.floor(N / 2)[:, None]).argmax(axis=1)
    return 0.5 * (vs[k_lo] + vs[k_hi])


def _interval(v, plates, stat, B, seed):
    """95 % percentile interval of `stat` over B resamples of whole plates; (None, None) with fewer than two plates."""
    ids = sorted(set(plates))
    if len(ids) < 2:
        return None, None
    idx = np.array([ids.index(p) for p in plates])
    s = boot_values(np.asarray(v, float), idx, len(ids), stat, B, seed)
    return float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))


def stat_line(vals: dict, plate_of: dict, B=B_BOOT, seed=SEED) -> dict:
    """{item: e_i} -> n, plates, median of |e_i| and mean of e_i, each with its interval."""
    items = sorted(vals)
    out = {"n_items": len(items), "n_plates": len({plate_of[i] for i in items}), "median_abs": None, "median_abs_lo": None, "median_abs_hi": None,
           "mean_signed": None, "mean_signed_lo": None, "mean_signed_hi": None}
    if not items:
        return out
    v, pl = np.array([vals[i] for i in items], float), [plate_of[i] for i in items]
    out["median_abs"], out["mean_signed"] = float(np.median(np.abs(v))), float(np.mean(v))
    out["median_abs_lo"], out["median_abs_hi"] = _interval(np.abs(v), pl, "median", B, seed)
    out["mean_signed_lo"], out["mean_signed_hi"] = _interval(v, pl, "mean", B, seed)
    return out


def paired_line(a: dict, b: dict, plate_of: dict, B=B_BOOT, seed=SEED) -> dict:
    """Mean over the items that have both of |e_i(a)| - |e_i(b)| (negative: a is closer to the weighed value than b) with its interval."""
    items = sorted(set(a) & set(b))
    out = {"n_items": len(items), "n_plates": len({plate_of[i] for i in items}), "mean_diff": None, "mean_diff_lo": None, "mean_diff_hi": None}
    if items:
        d = np.array([abs(a[i]) - abs(b[i]) for i in items], float)
        out["mean_diff"] = float(np.mean(d))
        out["mean_diff_lo"], out["mean_diff_hi"] = _interval(d, [plate_of[i] for i in items], "mean", B, seed)
    return out


def share_line(vals: dict, plate_of: dict, B=B_BOOT, seed=SEED) -> dict:
    """{item: share of its rows inside the range} -> n, plates, mean share with its interval."""
    items = sorted(vals)
    out = {"n_items": len(items), "n_plates": len({plate_of[i] for i in items}), "share": None, "share_lo": None, "share_hi": None}
    if items:
        v = np.array([vals[i] for i in items], float)
        out["share"] = float(np.mean(v))
        out["share_lo"], out["share_hi"] = _interval(v, [plate_of[i] for i in items], "mean", B, seed)
    return out


def mean_by_item(rows, field) -> dict:
    acc = defaultdict(list)
    for r in rows:
        if r.get(field) is not None:
            acc[r["item"]].append(r[field])
    return {k: float(np.mean(v)) for k, v in sorted(acc.items())}


# ======================================================================== generic tables =============================================================
def read_arm_table(path) -> list:
    head, rows = read_csv_rows(path, ARM_REQUIRED, "arm table")
    out, seen = [], set()
    for k, r in enumerate(rows, start=2):
        if r["name_kind"] not in ("true", "chain"):
            raise SessionError(f"arm table row {k}: name_kind must be `true` or `chain`, got {r['name_kind']!r}")
        r = dict(r, mode=r.get("mode") or "guided")
        key = (r["order"], r["mode"], r["scan"], r["item"], r["arm"], r["name_kind"])
        if key in seen:
            raise SessionError(f"arm table row {k}: duplicate row {key}")
        seen.add(key)
        out.append(r)
    return out


def read_truth_table(path) -> dict:
    head, rows = read_csv_rows(path, TRUTH_REQUIRED, "truth table")
    truth = {}
    for k, r in enumerate(rows, start=2):
        item = r["item"]
        if item in truth:
            raise SessionError(f"truth table row {k}: duplicate item {item!r}")
        mass, vol, k100 = num(r["mass_g"]), num(r["volume_ml"]), num(r.get("kcal_per_100g"))
        vm = (truthy(r.get("valid_mass"), True) if "valid_mass" in head else True) and mass is not None and mass > 0
        vv = (truthy(r.get("valid_volume"), True) if "valid_volume" in head else True) and vol is not None and vol > 0
        truth[item] = {"item": item, "plate": r["plate"], "food_name": r["food_name"], "aliases": [a.strip() for a in r.get("name_aliases", "").split(";") if a.strip()],
                       "shape_class": r.get("shape_class", ""), "mass_true_g": mass, "valid_mass": bool(vm), "volume_true_ml": vol, "valid_volume": bool(vv),
                       "kcal100_true": k100, "kcal_true": (mass * k100 / 100.0 if vm and k100 is not None else None)}
    return truth


# ======================================================================== the adapter (MAIN's session outputs) ========================================
def water_density_g_ml(temp_c: float) -> float:
    """Density of air-free water (g/mL), CIPM-2001 / Tanaka et al. (2001): the formula of MAIN's realsession_sheet.water_density_g_ml."""
    a1, a2, a3, a4, a5 = -3.983035, 301.797, 522528.9, 69.34881, 999.974950
    return a5 * (1.0 - ((temp_c + a1) ** 2 * (temp_c + a2)) / (a3 * (temp_c + a4))) / 1000.0


def _sheet_num(cell, lim, field, where, issues):
    """MAIN's parse_number: None for a blank cell; an unusable or out-of-range cell is recorded as an issue and read as missing."""
    if cell is None or cell == "":
        return None
    try:
        v = float(cell)
    except ValueError:
        issues.append(f"{where}: {field} is not a number: {cell!r}")
        return None
    if not math.isfinite(v) or (lim is not None and not lim[0] <= v <= lim[1]):
        issues.append(f"{where}: {field} {cell!r} outside {lim}")
        return None
    return v


def read_sheet(path):
    """The weighed truth of MAIN's items sheet (data/real_session/sheet_template.csv): (truth dict of the FOOD items, other items (calibration), issues).  The formulas are those of
    MAIN's realsession_sheet.validate_items: displacement volume = mean of (reading - holder blank) / water density at the sheet's temperature, valid when the three readings and
    the temperature exist, every reading is above the blank, the readings agree within max(1 mL, 2 % of the mean) and the mean is at least 20 mL; mass truth = mean of mass before and
    after, valid when both exist and differ by at most 3 %; kcal truth = mass truth x kcal_per_100g / 100."""
    head, rows = read_csv_rows(path, ("plate_id", "item_id", "kind", "food_name", "mass_before_g", "mass_after_g", "disp_1_g", "disp_2_g", "disp_3_g", "water_temp_c"), "items sheet")
    # (`kind` is required: only food items enter the truth table, the calibration object and anything else is counted and left out)
    truth, other, issues = {}, [], []
    for k, r in enumerate(rows, start=2):
        iid, where = r.get("item_id", ""), f"items row {k} ({r.get('item_id', '?')})"
        if iid in truth or iid in other:
            raise SessionError(f"{where}: duplicate item id")
        if r.get("kind") != "food":
            other.append(iid)
            continue
        mb = _sheet_num(r.get("mass_before_g"), LIM["mass_g"], "mass_before_g", where, issues)
        ma = _sheet_num(r.get("mass_after_g"), LIM["mass_g"], "mass_after_g", where, issues)
        rd = [_sheet_num(r.get(f"disp_{j}_g"), LIM["reading_g"], f"disp_{j}_g", where, issues) for j in (1, 2, 3)]
        blank = _sheet_num(r.get("holder_blank_g"), LIM["holder_blank_g"], "holder_blank_g", where, issues)
        blank = 0.0 if blank is None else blank
        temp = _sheet_num(r.get("water_temp_c"), LIM["water_temp_c"], "water_temp_c", where, issues)
        k100 = _sheet_num(r.get("kcal_per_100g"), LIM["kcal_per_100g"], "kcal_per_100g", where, issues)
        vmean, vv = None, bool(all(x is not None for x in rd) and temp is not None)
        if vv:
            rho = water_density_g_ml(temp)
            vols = [(g - blank) / rho for g in rd]
            if any(x <= 0 for x in vols):
                vv = False
            else:
                vmean = sum(vols) / 3.0
                vv = (max(vols) - min(vols) <= max(LIM["spread_abs_ml"], LIM["spread_rel"] * vmean)) and vmean >= LIM["min_volume_ml"]
        mass, vm = None, False
        if mb is not None and ma is not None:
            mass = 0.5 * (mb + ma)
            vm = 100.0 * abs(ma - mb) / mb <= LIM["mass_drift_pct"]
        truth[iid] = {"item": iid, "plate": r.get("plate_id", ""), "food_name": r.get("food_name", ""), "aliases": [a.strip() for a in r.get("name_aliases", "").split(";") if a.strip()],
                      "shape_class": r.get("shape_class", ""), "mass_true_g": mass, "valid_mass": bool(vm), "volume_true_ml": vmean, "valid_volume": bool(vv),
                      "kcal100_true": k100, "kcal_true": (mass * k100 / 100.0 if mass is not None and k100 is not None else None)}
    return truth, other, issues


def read_per_item(path) -> dict:
    """MAIN's per_item_all.csv (written by `realsession_driver score` next to three_volumes.csv): {(order, arm, scan_folder, item_id): {name, mass_g, kcal}} of the frozen pipeline."""
    head, rows = read_csv_rows(path, ("scan_folder", "order", "pipeline", "arm", "item_id", "name", "mass_g", "kcal"), "per_item_all.csv")
    return {(r["order"], r["arm"], r["scan_folder"], str(r["item_id"])): {"name": r["name"], "mass_g": num(r["mass_g"]), "kcal": num(r["kcal"])}
            for r in rows if r["pipeline"].lower() == "frozen"}


def per_item_from_fetch(fetch) -> dict:
    """The same table read from the fetched run files (root/runs/<arm>/<set>/<scan>.json for the automatic order, root_m/... for masks-first; items[].id, name, mass_g, kcal): the form
    MAIN's driver reads them in, for a folder that has no per_item_all.csv (the rehearsal)."""
    out = {}
    for order, root in ORDERS_MAIN:
        for arm in sorted(set(ARM_OF_MODE.values())):
            for f in sorted((Path(fetch) / root).glob(f"runs/{arm}/*/*.json")):
                if f.name.endswith(".lift.json"):
                    continue
                for it in json.loads(f.read_text()).get("items") or []:
                    out[(order, arm, f.name[:-5], str(it.get("id")))] = {"name": str(it.get("name", "")), "mass_g": num(it.get("mass_g")), "kcal": num(it.get("kcal"))}
    return out


def read_arm_file(path):
    """A second csv with volume columns (for example A9's support_items.csv), joined to the three-volume rows on (order when the file has that column, scan_folder, item_id):
    returns (header, {(order or None, scan_folder, item_id): row}); a repeated key is an error (the file would need its order column)."""
    head, rows = read_csv_rows(path, ("scan_folder", "item_id"), "arm file")
    out = {}
    for k, r in enumerate(rows, start=2):
        key = ((r.get("order") or None) if "order" in head else None, r["scan_folder"], r["item_id"])
        if key in out:
            raise SessionError(f"arm file row {k}: key {key} appears twice (the file needs an `order` column to tell the stage orders apart)")
        out[key] = r
    return head, out


def build_tables(tv_rows, truth, per_item, arms, counts, extra_vol=None, extra_cols=frozenset(), join=None):
    """Adapter core: MAIN's three-volume rows -> the generic arm table.  A row enters when it has MAIN's own conditions (scan valid, status ok, identity ok, valid truth volume) and its
    item is a food item of the sheet; each arm whose volume is positive gives one row per name kind (the sheet's true name; the chain's own name when it has one).  An arm whose column is
    one of `extra_cols` is read from the arm file `extra_vol` (read_arm_file) instead of the three-volume row.  `join` (a dict with rows_used, rows_used_joined, keys_matched) receives how many
    of the used rows found their key in the arm file; it is not part of `counts` (so no printed table changes)."""
    out = []
    for r in tv_rows:
        counts["tv_rows_read"] += 1
        why = None
        if not truthy(r.get("scan_valid")):
            why = "scan_not_valid"
        elif r.get("status") != "ok":
            why = "status_not_ok"
        elif not truthy(r.get("identity_ok")):
            why = "identity_not_ok"
        elif not truthy(r.get("valid_volume")):
            why = "truth_volume_not_valid"
        elif r.get("item_id") not in truth:
            why = "item_not_a_food_item_of_the_sheet"
        if why:
            counts[f"tv_rows_dropped_{why}"] += 1
            continue
        counts["tv_rows_used"] += 1
        t = truth[r["item_id"]]
        chain = None
        if per_item is not None and r.get("pred_item_id") not in (None, ""):
            chain = per_item.get((r["order"], ARM_OF_MODE.get(r.get("mode"), "FROZEN1"), r["scan_folder"], str(r["pred_item_id"])))
            if chain is None:
                counts["tv_rows_without_chain_item_in_per_item_file"] += 1
            elif chain["name"] != r.get("pred_name"):
                counts["chain_name_differs_between_files"] += 1
        counts["tv_rows_with_chain_mass"] += int(chain is not None and chain["mass_g"] is not None)
        base = {"order": r["order"], "mode": r["mode"], "scan": r["scan_folder"], "item": r["item_id"], "gate_estimator": r.get("gate_estimator", ""),
                "chain_name": (chain or {}).get("name", r.get("pred_name", "")), "chain_mass_g": (chain or {}).get("mass_g"), "chain_kcal": (chain or {}).get("kcal")}
        er, has_vol = None, False
        if extra_cols:
            for ekey in ((r["order"], r["scan_folder"], r["item_id"]), (None, r["scan_folder"], r["item_id"])):
                if (extra_vol or {}).get(ekey) is not None:
                    er = extra_vol[ekey]
                    if join is not None:
                        join["keys_matched"].add(ekey)
                    break
            if join is not None:
                join["rows_used"] += 1
                join["rows_used_joined"] += int(er is not None)
        for label, col, _ in arms:
            if col in extra_cols:
                v = num(er.get(col)) if er is not None else None
            else:
                v = num(r.get(col))
            if v is None or v <= 0:
                counts[f"arm_volume_missing_{label}"] += 1
                continue
            has_vol = has_vol or col in extra_cols
            if t["food_name"]:
                out.append(dict(base, arm=label, volume_ml=v, name_kind="true", name=t["food_name"]))
            else:
                counts["arm_rows_without_true_name"] += 1
            if (r.get("pred_name") or "").strip():
                out.append(dict(base, arm=label, volume_ml=v, name_kind="chain", name=r["pred_name"].strip()))
            else:
                counts["arm_rows_without_chain_name"] += 1
        if join is not None and extra_cols and has_vol:
            join["rows_used_with_volume"] += 1
    return out


def sheet_cross_check(tv_rows, truth) -> dict:
    """The sheet's displacement volume (this tool's formula) against MAIN's own `vol_truth_ml` / `valid_volume` of three_volumes.csv, row by row."""
    n, worst, bad_valid = 0, 0.0, 0
    for r in tv_rows:
        t, v = truth.get(r.get("item_id")), num(r.get("vol_truth_ml"))
        if t is None:
            continue
        if truthy(r.get("valid_volume")) != t["valid_volume"]:
            bad_valid += 1
        if v is not None and t["volume_true_ml"]:
            n += 1
            worst = max(worst, abs(v - t["volume_true_ml"]) / v)
    return {"rows_compared": n, "largest_relative_difference": worst, "valid_volume_flag_differs_on_rows": bad_valid, "agree": bool(bad_valid == 0 and worst < 1e-6)}


# ======================================================================== pricing of the arm table ===================================================
def price_arm_rows(arm_rows, truth, fns, counts, alias_map=None) -> list:
    labels = ["S"] + [f.label for f in fns]
    out = []
    for r in sorted(arm_rows, key=lambda r: (r["order"], r["mode"], r["scan"], r["item"], r["arm"], r["name_kind"])):
        t = truth.get(r["item"])
        if t is None:
            counts["rows_item_not_in_truth"] += 1
            continue
        v = num(r["volume_ml"])
        if v is None or v <= 0:
            counts["rows_volume_missing_or_not_positive"] += 1
            continue
        name = (r["name"] or "").strip()
        if not name:
            counts["rows_no_name"] += 1
            continue
        p = price_one(name, v, fns, t["aliases"] if r["name_kind"] == "true" else None, alias_map)
        row = {"order": r["order"], "mode": r["mode"], "scan": r["scan"], "plate": t["plate"], "item": r["item"], "shape_class": t["shape_class"], "arm": r["arm"],
               "name_kind": r["name_kind"], "name": name, "volume_ml": v, "gate_estimator": r.get("gate_estimator", ""), "mass_true_g": t["mass_true_g"],
               "valid_mass": int(t["valid_mass"]), "kcal100_true": t["kcal100_true"], "kcal_true": t["kcal_true"] if t["valid_mass"] else None, "chain_name": r.get("chain_name", ""),
               "chain_mass_g": num(r.get("chain_mass_g")), "chain_kcal": num(r.get("chain_kcal")), "kcal100_e0": p["kcal100_e0"], "kcal100_e0_source": p["kcal100_e0_source"],
               "nutrition_table": p["nutrition_table"], "shipped_kind": p["shipped_kind"], "shipped_mass_g": p["shipped_mass_g"]}
        mt = t["mass_true_g"] if t["valid_mass"] else None
        for f in labels:
            x = p["f"][f]
            row.update({f"mass_g_{f}": x["mass_g"], f"density_g_ml_{f}": x["density_g_ml"], f"source_{f}": x["source"], f"row_n_{f}": x["row_n"], f"row_category_{f}": x["row_category"],
                        f"kcal_e0_{f}": x["kcal_e0"], f"err_mass_pct_{f}": pct(x["mass_g"], mt), f"err_kcal_pct_{f}": pct(x["kcal_e0"], row["kcal_true"])})
            if f != "S" and x["source"] == "shipped rule":
                counts[f"rows_{f}_name_without_row_priced_by_S_{r['name_kind']}"] += 1
            if "resolve_step" in x:                                                  # the version-2 function only: its columns and counts appear only with --version2
                row.update({f"resolve_step_{f}": x["resolve_step"], f"row_name_{f}": x["row_name"]})
                if x["resolve_step"]:
                    counts[f"rows_{f}_row_by_step_{x['resolve_step']}_{r['name_kind']}"] += 1
        row["err_mass_pct_chain"] = pct(row["chain_mass_g"], mt)
        row["err_kcal_pct_chain"] = pct(row["chain_kcal"], row["kcal_true"])
        counts["rows_priced"] += 1
        counts[f"rows_nutrition_{p['nutrition_table']}"] += 1
        counts["rows_truth_mass_not_valid"] += int(not t["valid_mass"])
        out.append(row)
    return out


def arm_item_columns(labels, step_labels=()) -> list:
    """The columns of arm_items.csv; a function in `step_labels` (version 2) has two more: the name-resolution step that gave its row and the row's name."""
    base = ["order", "mode", "scan", "plate", "item", "shape_class", "arm", "name_kind", "name", "volume_ml", "gate_estimator", "mass_true_g", "valid_mass", "kcal100_true", "kcal_true",
            "chain_name", "chain_mass_g", "chain_kcal", "kcal100_e0", "kcal100_e0_source", "nutrition_table", "shipped_kind", "shipped_mass_g"]
    per = ["mass_g", "density_g_ml", "source", "row_n", "row_category", "kcal_e0", "err_mass_pct", "err_kcal_pct"]
    return base + [f"{c}_{f}" for f in labels for c in (per + ["resolve_step", "row_name"] if f in step_labels else per)] + ["err_mass_pct_chain", "err_kcal_pct_chain"]


# ======================================================================== the read-outs ==============================================================
CELL_COLS = ["readout", "cell", "primary", "quantity", "arm", "name_kind", "function", "n_items", "n_plates", "median_abs", "median_abs_lo", "median_abs_hi", "mean_signed",
             "mean_signed_lo", "mean_signed_hi"]
PAIRED_COLS = ["readout", "cell", "primary", "quantity", "arm", "name_kind", "function", "reference", "n_items", "n_plates", "mean_diff", "mean_diff_lo", "mean_diff_hi"]
ITEM_ERR_COLS = ["readout", "cell", "quantity", "arm", "name_kind", "function", "item", "plate", "shape_class", "n_rows", "err_pct"]
RANGE_COLS = ["range", "cell", "function", "n_items", "n_plates", "share", "share_lo", "share_hi", "h_note"]
RANGE_ITEM_COLS = ["range", "cell", "function", "item", "plate", "n_rows", "mass_true_g", "mass_pred_g", "h", "lo", "hi", "inside_share"]


def cell_label(order, mode, primary_order) -> tuple:
    prim = order == primary_order and mode == "guided"
    return f"{mode} scans, stage order {order}" + (" [primary cell]" if prim else " [descriptive]"), prim


def cell_list(rows, primary_order) -> list:
    cells = sorted({(r["order"], r["mode"]) for r in rows}, key=lambda c: (not (c[0] == primary_order and c[1] == "guided"), c[1] != "guided", c[0]))
    return cells


def readouts_MK(rows, truth, funcs, B, seed, primary_order):
    """Cells, paired lines and item errors of M (mass) and K (kcal) for every stage order x scan mode, arm, name kind and function."""
    plate_of = {i: t["plate"] for i, t in truth.items()}
    shape_of = {i: t["shape_class"] for i, t in truth.items()}
    cells, paired, items = [], [], []
    arms = arms_in(rows)
    for (order, mode) in cell_list(rows, primary_order):
        label, prim = cell_label(order, mode, primary_order)
        crow = [r for r in rows if r["order"] == order and r["mode"] == mode]
        for ro, q in (("M", "mass"), ("K", "kcal")):
            fld = lambda f: f"err_{q}_pct_{f}"                                                                   # noqa: E731
            dedup = {}
            for r in crow:
                dedup.setdefault((r["scan"], r["item"]), r)
            ref = mean_by_item(list(dedup.values()), fld("chain"))
            base = {"readout": ro, "cell": label, "primary": int(prim), "quantity": q}
            cells.append({**base, "arm": "registered arm", "name_kind": "chain", "function": "chain", **stat_line(ref, plate_of, B, seed)})
            items += [{"readout": ro, "cell": label, "quantity": q, "arm": "registered arm", "name_kind": "chain", "function": "chain", "item": i, "plate": plate_of[i],
                       "shape_class": shape_of[i], "n_rows": sum(1 for r in dedup.values() if r["item"] == i and r[fld("chain")] is not None), "err_pct": e} for i, e in ref.items()]
            for arm in arms:
                for nk in ("true", "chain"):
                    lrows = [r for r in crow if r["arm"] == arm and r["name_kind"] == nk]
                    if not lrows:
                        continue
                    per_f = {f: mean_by_item(lrows, fld(f)) for f in funcs}
                    for f in funcs:
                        b = {**base, "arm": arm, "name_kind": nk, "function": f}
                        cells.append({**b, **stat_line(per_f[f], plate_of, B, seed)})
                        items += [{"readout": ro, "cell": label, "quantity": q, "arm": arm, "name_kind": nk, "function": f, "item": i, "plate": plate_of[i], "shape_class": shape_of[i],
                                   "n_rows": sum(1 for r in lrows if r["item"] == i and r[fld(f)] is not None), "err_pct": e} for i, e in per_f[f].items()]
                        both = [r for r in lrows if r[fld(f)] is not None and r[fld("chain")] is not None]
                        paired.append({**b, "reference": "chain", **paired_line(mean_by_item(both, fld(f)), mean_by_item(both, fld("chain")), plate_of, B, seed)})
                        for g in funcs:
                            if (f, g) in (("F1", "S"), ("F2", "S"), ("F2", "F1")):
                                bb = [r for r in lrows if r[fld(f)] is not None and r[fld(g)] is not None]
                                paired.append({**b, "reference": g, **paired_line(mean_by_item(bb, fld(f)), mean_by_item(bb, fld(g)), plate_of, B, seed)})
    return cells, paired, items


def d_items(truth, fns, circular, alias_map=None) -> list:
    """Read-out D, per item (priced at the displacement volume with the true name); with `circular` nothing is priced."""
    out = []
    for i, t in sorted(truth.items()):
        row = {"item": i, "plate": t["plate"], "food_name": t["food_name"], "shape_class": t["shape_class"], "volume_ml": t["volume_true_ml"], "mass_true_g": t["mass_true_g"],
               "valid_volume": int(t["valid_volume"]), "valid_mass": int(t["valid_mass"]), "in_summary": 0}
        if circular:
            row["status"] = NOT_A_RESULT
        elif not t["valid_volume"]:
            row["status"] = "displacement volume not valid"
        elif not t["valid_mass"]:
            row["status"] = "weighed mass not valid"
        elif not t["food_name"]:
            row["status"] = "no true name"
        else:
            p = price_one(t["food_name"], t["volume_true_ml"], fns, t["aliases"], alias_map)
            row.update(density_measured_g_ml=t["mass_true_g"] / t["volume_true_ml"], shipped_kind=p["shipped_kind"])
            for f, x in p["f"].items():
                row.update({f"density_g_ml_{f}": x["density_g_ml"], f"source_{f}": x["source"], f"row_n_{f}": x["row_n"], f"row_category_{f}": x["row_category"],
                            f"mass_g_{f}": x["mass_g"], f"err_mass_pct_{f}": pct(x["mass_g"], t["mass_true_g"])})
                if "resolve_step" in x:
                    row.update({f"resolve_step_{f}": x["resolve_step"], f"row_name_{f}": x["row_name"]})
            row["status"] = "pile: listed, not in the summary" if t["shape_class"] == "pile" else "ok"
            row["in_summary"] = int(t["shape_class"] != "pile")
        out.append(row)
    return out


def d_columns(labels, circular, step_labels=()) -> list:
    base = ["item", "plate", "food_name", "shape_class", "volume_ml", "mass_true_g", "valid_volume", "valid_mass", "in_summary", "status"]
    if circular:
        return base
    per = ("density_g_ml", "source", "row_n", "row_category", "mass_g", "err_mass_pct")
    return base + ["density_measured_g_ml", "shipped_kind"] + [f"{c}_{f}" for f in labels for c in (per + ("resolve_step", "row_name") if f in step_labels else per)]


def readout_D(drows, truth, funcs, B, seed):
    plate_of = {i: t["plate"] for i, t in truth.items()}
    use = [r for r in drows if r["in_summary"]]
    label = "D: all valid items, displacement volume, true name (piles left out)"
    cells, paired, items = [], [], []
    vals = {f: {r["item"]: r[f"err_mass_pct_{f}"] for r in use} for f in funcs}
    for f in funcs:
        cells.append({"readout": "D", "cell": label, "primary": 1, "quantity": "mass", "arm": "displacement volume", "name_kind": "true", "function": f, **stat_line(vals[f], plate_of, B, seed)})
        items += [{"readout": "D", "cell": label, "quantity": "mass", "arm": "displacement volume", "name_kind": "true", "function": f, "item": r["item"], "plate": r["plate"],
                   "shape_class": r["shape_class"], "n_rows": 1, "err_pct": r[f"err_mass_pct_{f}"]} for r in use]
    for f, g in (("F1", "S"), ("F2", "S"), ("F2", "F1")):
        if f in funcs and g in funcs:
            paired.append({"readout": "D", "cell": label, "primary": 1, "quantity": "mass", "arm": "displacement volume", "name_kind": "true", "function": f, "reference": g,
                           **paired_line(vals[f], vals[g], plate_of, B, seed)})
    return cells, paired, items


def half_widths_E3(fns, volerr, sensor, masks) -> dict:
    """Convolved half-widths of the blend (arm C1 of the frozen volume errors) with each function's residuals, for mass; {(function, source): h or None}."""
    out = {}
    for fn in fns:
        for source in ("row", "shipped rule"):
            col = fn.hw["half_widths"].get(f"mass|{source}", {}).get("residual_column")
            if fn.resid is None or col not in fn.resid:
                out[(fn.label, source)] = None
            elif ("C1", sensor, masks) not in volerr:
                raise SessionError(f"no frozen volume errors for arm C1, sensor {sensor!r}, masks {masks!r} (have {sorted(k[1:] for k in volerr if k[0] == 'C1')})")
            else:
                out[(fn.label, source)] = fn.conv_h(volerr, sensor, source, masks)
    return out


def readouts_R(rows, drows, truth, fns, B, seed, primary_order, sensor, masks, volerr):
    """R: share of weighed masses inside the 80 % range of each function, at the displacement volume (the density stage alone, true name; unit = item) and at E3 (true name; unit = item,
    its share over its rows of the cell) with the convolved half-width of the blend at the standard capture (arm C1, `sensor`, `masks` of the frozen volume errors)."""
    plate_of = {i: t["plate"] for i, t in truth.items()}
    summ, items = [], []
    hE3 = half_widths_E3(fns, volerr, sensor, masks)
    for fn in fns:
        use = [r for r in drows if r["in_summary"]]
        if use:
            vals, hs = {}, set()
            for r in use:
                h = P.half_width_of(fn.hw, "mass", r[f"source_{fn.label}"])
                lo, hi = P.range_for(r[f"mass_g_{fn.label}"], h)
                ins = float(lo <= r["mass_true_g"] <= hi)
                vals[r["item"]] = ins
                hs.add(h)
                items.append({"range": "D", "cell": "D", "function": fn.label, "item": r["item"], "plate": r["plate"], "n_rows": 1, "mass_true_g": r["mass_true_g"],
                              "mass_pred_g": r[f"mass_g_{fn.label}"], "h": h, "lo": lo, "hi": hi, "inside_share": ins})
            summ.append({"range": "D", "cell": "D: displacement volume, true name", "function": fn.label, **share_line(vals, plate_of, B, seed),
                         "h_note": "h = " + ", ".join(f"{x:.4f}" for x in sorted(hs)) + " (log scale, stage residuals only)"})
        for (order, mode) in cell_list(rows, primary_order):
            label, _ = cell_label(order, mode, primary_order)
            sel = [r for r in rows if r["order"] == order and r["mode"] == mode and r["arm"] == "e3" and r["name_kind"] == "true" and r["valid_mass"]]
            if not sel:
                continue
            acc, hs, missing = defaultdict(list), set(), False
            for r in sel:
                h = hE3[(fn.label, r[f"source_{fn.label}"])]
                if h is None:
                    missing = True
                    break
                lo, hi = P.range_for(r[f"mass_g_{fn.label}"], h)
                ins = float(lo <= r["mass_true_g"] <= hi)
                acc[r["item"]].append(ins)
                hs.add(h)
                items.append({"range": "E3", "cell": label, "function": fn.label, "item": r["item"], "plate": r["plate"], "n_rows": 1, "mass_true_g": r["mass_true_g"],
                              "mass_pred_g": r[f"mass_g_{fn.label}"], "h": h, "lo": lo, "hi": hi, "inside_share": ins})
            if missing:
                summ.append({"range": "E3", "cell": label, "function": fn.label, "n_items": 0, "n_plates": 0, "share": None, "share_lo": None, "share_hi": None,
                             "h_note": "not available: no residual file for this function (--resid2)"})
                continue
            vals = {i: float(np.mean(v)) for i, v in sorted(acc.items())}
            summ.append({"range": "E3", "cell": label, **{"function": fn.label}, **share_line(vals, plate_of, B, seed),
                         "h_note": f"convolved h = {', '.join(f'{x:.4f}' for x in sorted(hs))} (log; blend C1, sensor {sensor}, masks {masks})"})
    return summ, items, {f"{k[0]}|{k[1]}": v for k, v in hE3.items()}


def check_gate_equals_chain(rows) -> dict:
    """Identity check of the join and of S: S fed with the gate's volume and the chain's own name must give the chain's own mass where the gate chose the carve (the carve path of the frozen
    chain); where the gate chose plane closing the chain prices the raw envelope, so a difference there is expected."""
    sel = [r for r in rows if r["arm"] == "gate" and r["name_kind"] == "chain" and r["chain_mass_g"] is not None]
    out = {"rows": len(sel)}
    for key, rr in (("all", sel), ("gate_carve", [r for r in sel if r["gate_estimator"] == "carve"]), ("gate_plane_closing", [r for r in sel if r["gate_estimator"] == "plane closing"])):
        eq = sum(1 for r in rr if abs(r["mass_g_S"] - r["chain_mass_g"]) <= 1e-6 * max(1.0, abs(r["chain_mass_g"])))
        out[key] = {"rows": len(rr), "equal": eq}
    return out


# ======================================================================== tables.md ===================================================================
def _st(c, with_ci=True) -> tuple:
    return (f"{fm(c['median_abs'])} {fci(c['median_abs_lo'], c['median_abs_hi'])}".strip(), f"{fm(c['mean_signed'], 1, True)} {fci(c['mean_signed_lo'], c['mean_signed_hi'], 1, True)}".strip())


def _pd(p) -> str:
    return "" if p is None or p["mean_diff"] is None else f"{fm(p['mean_diff'], 1, True)} {fci(p['mean_diff_lo'], p['mean_diff_hi'], 1, True)}".strip()


def md_table(head, rows) -> list:
    return ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"] + ["| " + " | ".join("" if c is None else str(c) for c in r) + " |" for r in rows]


def render_md(ctx) -> str:
    title, labels, funcs = ctx["title"], ctx["labels"], ctx["funcs"]
    cells = {(c["readout"], c["cell"], c["quantity"], c["arm"], c["name_kind"], c["function"]): c for c in ctx["cells"]}
    paired = {(p["readout"], p["cell"], p["quantity"], p["arm"], p["name_kind"], p["function"], p["reference"]): p for p in ctx["paired"]}
    L = [f"# PAR/kcal session read-out ({title})", "",
         f"Tool {VERSION}; definitions: docs/KCAL_SESSION.md section 1. No verdict is attached to any line. Errors are signed, in percent of the weighed value; the unit is the item; "
         "intervals are 95 % percentile intervals of a bootstrap over plates (none with fewer than two plates). Paired lines: mean over items of |e(line)| - |e(reference)|, "
         "negative = closer to the weighed value than the reference.", ""]
    if ctx["rehearsal"]:
        L += [f"**{title}.** Development data: the reference volume is a weighed mass divided by a handbook density. Read-out D is circular here and carries no numbers.", ""]
    flb = lambda f: f"{f} (exploratory)" if (f == "F2" and ctx.get("f2_status", "exploratory") != "registered") else f                       # noqa: E731
    fv = ", ".join(f"{flb(f['label'])} = table {f['table_sha256'][:12]}" for f in ctx["fn_desc"])
    L += [f"Functions: S = shipped rule; {fv}; FREEZE.json sha256 {ctx['freeze_sha256'][:12]} (the commit the tool ran from is in run.json).", ""]
    for fd in ctx["fn_desc"]:
        if fd.get("version2"):
            v2 = fd["version2"]
            L += [f"{flb(fd['label'])} is version 2 as frozen (FREEZE_V2.json sha256 {v2['freeze_file_sha256'][:12]}; {v2['files_verified']} files verified before the folder was read): name resolution steps "
                  f"{', '.join(v2['steps_in_force'])} = (a) equality of the normalised names, (b) the aliases of the sheet (an alias reaches the row of its food name when that name has a row); "
                  "every other name is priced by S.", ""]
    L += [f"## Counts ({title})", ""] + md_table(["count", "value"], [[k, v] for k, v in sorted(ctx["counts"].items())]) + [""]
    for fd in ctx["fn_desc"]:
        flab = fd["label"]
        has, tot = ctx["counts"][f"items_true_name_has_row_{flab}"], ctx["counts"]["items_in_truth_table"]
        L += [f"Items whose true name has a row of {flb(flab)}: {has} of {tot}; every other item is priced by the shipped rule in each {flab} line (so that line equals S there).", ""]
    # ---- D
    L += [f"## D, the density stage alone ({title})", ""]
    if ctx["circular"]:
        L += [f"**{NOT_A_RESULT}** (the reference volume of these items is a weighed mass divided by a handbook density, so the density stage would be scored against itself). "
              "The items are listed in `density_items.csv` without predictions.", ""]
    else:
        dr = [r for r in ctx["d_rows"] if "mass_g_S" in r]
        L += md_table(["item", "food", "shape", "weighed g", "displ. mL", "measured density"] + [f"{f}: density (source)" for f in labels] + [f"{f} err %" for f in labels] + ["status"],
                      [[r["item"], r["food_name"], r["shape_class"], fm(r["mass_true_g"]), fm(r["volume_ml"]), fm(r["density_measured_g_ml"], 3)]
                       + [f"{fm(r['density_g_ml_' + f], 3)} ({'row n=' + str(r['row_n_' + f]) if r['source_' + f] == 'row' else 'shipped ' + str(r['shipped_kind'])})" for f in labels]
                       + [fm(r["err_mass_pct_" + f], 1, True) for f in labels] + [r["status"]] for r in dr]) + [""]
        L += [f"D summary ({title}; piles left out):", ""]
        lab = next((c["cell"] for c in ctx["cells"] if c["readout"] == "D"), None)
        rows_ = []
        for f in funcs:
            c = cells.get(("D", lab, "mass", "displacement volume", "true", f))
            if c:
                a, b = _st(c)
                rows_.append([flb(f), c["n_items"], c["n_plates"], a, b, _pd(paired.get(("D", lab, "mass", "displacement volume", "true", f, "S"))),
                              _pd(paired.get(("D", lab, "mass", "displacement volume", "true", f, "F1"))) if f == "F2" else ""])
        L += md_table(["function", "n items", "n plates", "median abs %", "mean signed %", "vs S", "vs F1"], rows_) + [""]
        shapes = sorted({r["shape_class"] for r in ctx["d_rows"] if r["in_summary"]})
        if shapes:
            L += [f"D by shape class ({title}; descriptive, points only):", ""]
            L += md_table(["shape class", "n"] + [f"median abs % {f}" for f in funcs],
                          [[s, sum(1 for r in ctx["d_rows"] if r["in_summary"] and r["shape_class"] == s)]
                           + [fm(float(np.median([abs(r["err_mass_pct_" + f]) for r in ctx["d_rows"] if r["in_summary"] and r["shape_class"] == s])), 1) for f in funcs] for s in shapes]) + [""]
    # ---- M, K
    notes = {"M": "M = mass of each volume arm priced by S, F1 (and F2) against the weighed mass; reference line = the chain's own mass of the registered arm.",
             "K": "K = kcal of the same lines (mass x the E0 value per 100 g of the name used) against weighed mass x the sheet's kcal per 100 g; only items that have that value. "
                  "With the true name both sides read the same table when the sheet holds the E0 value of that name, so K then repeats M (a check); with the chain's name K adds the effect of a wrong name."}
    for ro, q in (("M", "mass"), ("K", "kcal")):
        L += [notes[ro], ""]
        for (order, mode) in ctx["cell_order"]:
            lab, prim = cell_label(order, mode, ctx["primary_order"])
            L += [f"## {ro}, {q}: {lab} ({title})", ""]
            ref = cells.get((ro, lab, q, "registered arm", "chain", "chain"))
            body = []
            if ref is not None:
                if ref["n_items"] == 0:
                    body.append(["registered arm (the chain's own value)", "chain", "chain", 0, 0, "not available (no chain " + q + " in the inputs)", "", "", ""])
                else:
                    a, b = _st(ref)
                    body.append(["registered arm (the chain's own value)", "chain", "chain", ref["n_items"], ref["n_plates"], a, b, "", ""])
            for arm in ctx["arms"]:
                for nk in ("true", "chain"):
                    for f in funcs:
                        c = cells.get((ro, lab, q, arm, nk, f))
                        if c is None:
                            continue
                        a, b = _st(c)
                        body.append([arm, "true (check)" if (ro == "K" and nk == "true") else nk, flb(f), c["n_items"], c["n_plates"], a, b, _pd(paired.get((ro, lab, q, arm, nk, f, "chain"))),
                                     "" if f == "S" else _pd(paired.get((ro, lab, q, arm, nk, f, "S")))])
            L += md_table(["arm", "name", "function", "n items", "n plates", "median abs % [95 %]", "mean signed % [95 %]", "vs chain's own", "vs S"], body) + [""]
    # ---- per scan and item
    if ctx.get("item_table"):
        L += [f"## Per scan and item: signed mass error in % of the weighed mass, true name ({title})", ""]
        groups = {}
        for r in ctx["rows"]:
            groups.setdefault((r["order"], r["mode"], r["scan"], r["item"]), []).append(r)
        pos = {c: i for i, c in enumerate(ctx["cell_order"])}
        body = []
        for k in sorted(groups, key=lambda k: (pos[(k[0], k[1])], k[2], k[3])):
            rs = groups[k]
            tr = {r["arm"]: r for r in rs if r["name_kind"] == "true"}
            food = next((r["name"] for r in rs if r["name_kind"] == "true"), "")
            body.append([k[0], k[1], k[2], k[3], food, rs[0]["chain_name"], fm(rs[0]["err_mass_pct_chain"], 1, True)]
                        + [fm(tr[a][f"err_mass_pct_{f}"], 1, True) if a in tr else "" for a in ctx["arms"] for f in funcs])
        L += md_table(["stage order", "scan mode", "scan", "item", "food", "chain's name", "chain's own"] + [f"{a} {f}" for a in ctx["arms"] for f in funcs], body) + [""]
    # ---- R
    L += [f"## R, share of weighed masses inside the 80 % range ({title})", ""]
    if not ctx["ranges"]:
        L += ["no range line (no item)", ""]
    else:
        L += md_table(["range", "cell", "function", "n items", "n plates", "share inside % [95 %]", "half-width"],
                      [[r["range"], r["cell"], flb(r["function"]), r["n_items"], r["n_plates"],
                        ("" if r["share"] is None else f"{fm(100 * r['share'])} {fci(None if r['share_lo'] is None else 100 * r['share_lo'], None if r['share_hi'] is None else 100 * r['share_hi'])}".strip()),
                        r["h_note"]] for r in ctx["ranges"]]) + [""]
    # ---- checks and what is missing
    ch = ctx["checks"]
    L += [f"## Checks ({title})", ""]
    if ch.get("rows"):
        L += [f"- S on the gate volume with the chain's own name equals the chain's own mass: {ch['all']['equal']} of {ch['all']['rows']} rows "
              f"(gate chose the carve: {ch['gate_carve']['equal']} of {ch['gate_carve']['rows']}; gate chose plane closing: {ch['gate_plane_closing']['equal']} of {ch['gate_plane_closing']['rows']}, "
              "a difference is expected there: the chain prices the raw envelope)."]
    else:
        L += ["- S on the gate volume against the chain's own mass: not available (no chain mass in the inputs)."]
    if ctx.get("sheet_check"):
        sc = ctx["sheet_check"]
        L += [f"- The sheet's displacement volume (this tool) against MAIN's `vol_truth_ml`: {sc['rows_compared']} rows, largest relative difference {sc['largest_relative_difference']:.3g}, "
              f"valid-volume flag differs on {sc['valid_volume_flag_differs_on_rows']} rows."]
    L += ["", f"## Not available ({title})", ""] + ([f"- {x}" for x in ctx["not_available"]] or ["- nothing"]) + [""]
    return "\n".join(L)


# ======================================================================== the run =====================================================================
def git_info() -> dict:
    def run(args):
        try:
            r = subprocess.run(["git"] + args, cwd=str(ROOT), capture_output=True, text=True, timeout=60)
            return r.stdout.strip() if r.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            return None
    rel = str(TOOL_FILE.relative_to(ROOT))
    dirty = run(["status", "--porcelain", "--", rel, "results/par_kcal/frozen", "results/par_kcal/v2"])
    return {"commit": run(["rev-parse", "HEAD"]), "tool_or_frozen_files_differ_from_commit": None if dirty is None else bool(dirty), "tool_sha256": sha256_file(TOOL_FILE),
            "tool_commit": run(["log", "-1", "--format=%H", "--", rel]), "version2_freeze_file_commit": run(["log", "-1", "--format=%H", "--", "results/par_kcal/v2/FREEZE_V2.json"])}


def write_outputs(out: Path, ctx: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    labels, step_labels = ctx["labels"], ctx.get("step_labels", ())
    H.write_csv(out / "arm_items.csv", ctx["rows"], arm_item_columns(labels, step_labels))
    H.write_csv(out / "item_errors.csv", ctx["item_errors"], ITEM_ERR_COLS)
    H.write_csv(out / "cells.csv", ctx["cells"], CELL_COLS)
    H.write_csv(out / "paired.csv", ctx["paired"], PAIRED_COLS)
    H.write_csv(out / "density_items.csv", ctx["d_rows"], d_columns(labels, ctx["circular"], step_labels), notice=NOT_A_RESULT + " (the reference volume is a weighed mass divided by a handbook density)" if ctx["circular"] else None)
    H.write_csv(out / "ranges.csv", ctx["ranges"], RANGE_COLS)
    H.write_csv(out / "range_items.csv", ctx["range_items"], RANGE_ITEM_COLS)
    (out / "tables.md").write_text(render_md(ctx))


def analyse(arm_rows, truth, fns, *, primary_order="masks-first", rehearsal=False, title=None, boot=B_BOOT, seed=SEED, sensor="ip", masks="gt", pipeline_check=True, extra_counts=None,
            not_available=None, sheet_check=None, item_table=False, f2_status="exploratory") -> dict:
    """The core: prices the arm table and computes every read-out.  Everything is done inside `test_names_priceable`; the guard is back in place when this returns."""
    counts = Counter(extra_counts or {})
    na = list(not_available or [])
    labels = ["S"] + [f.label for f in fns]
    step_labels = [f.label for f in fns if f.version2]
    alias_map, alias_info = sheet_alias_map(truth) if step_labels else ({}, {})              # the alias map of step (b) of version 2, built from the sheet
    with test_names_priceable(pipeline_check) as g:
        rows = price_arm_rows(arm_rows, truth, fns, counts, alias_map)
        drows = d_items(truth, fns, rehearsal, alias_map)
    counts["items_in_truth_table"] = len(truth)
    counts["plates_in_truth_table"] = len({t["plate"] for t in truth.values()})
    counts["items_valid_volume"] = sum(1 for t in truth.values() if t["valid_volume"])
    counts["items_valid_mass"] = sum(1 for t in truth.values() if t["valid_mass"])
    counts["items_with_kcal_per_100g"] = sum(1 for t in truth.values() if t["kcal_true"] is not None)
    info = {}
    for f in fns:
        have = sorted(i for i, t in truth.items() if t["food_name"] and f.resolve(t["food_name"], t["aliases"], alias_map)[0] is not None)
        counts[f"items_true_name_has_row_{f.label}"] = len(have)
        info[f"items_true_name_without_row_{f.label}"] = sorted(set(truth) - set(have))
    if step_labels:
        info["alias_map_from_sheet"], info["alias_map_notes"] = alias_map, alias_info
    counts["rows_kcal_lines_possible"] = sum(1 for r in rows if r["err_kcal_pct_S"] is not None)
    counts["rows_no_kcal_from_the_lookup"] = sum(1 for r in rows if r["kcal100_e0"] is None)
    if not any(r["chain_mass_g"] is not None for r in rows):
        na.append("the chain's own mass and kcal of the registered arm (reference lines of M and K): no chain mass in the inputs (readout needs --per-item per_item_all.csv or --fetch DIR)")
    if not any(r["name_kind"] == "chain" for r in rows):
        na.append("lines with the chain's own name: no chain name in the inputs")
    if len(fns) < 2:
        na.append("F2: not given (--table2 / --halfwidths2); no F2 line is printed")
    if any(t["kcal_true"] is None for t in truth.values()):
        na.append(f"kcal lines: {sum(1 for t in truth.values() if t['kcal_true'] is None)} of {len(truth)} items have no kcal_per_100g (or no valid weighed mass) and have no kcal line")
    funcs = labels
    cells, paired, items = readouts_MK(rows, truth, funcs, boot, seed, primary_order)
    if rehearsal:
        dcells = dpaired = ditems = []
    else:
        dcells, dpaired, ditems = readout_D(drows, truth, funcs, boot, seed)
    volerr = H.load_volerr()
    ranges, range_items, range_h = readouts_R(rows, drows, truth, fns, boot, seed, primary_order, sensor, masks, volerr)
    for f in fns:
        if f.resid is None:
            na.append(f"R at E3 for {f.label}: no residual file for this function (--resid2); the line says so")
    return {"rows": rows, "d_rows": drows, "cells": dcells + cells, "paired": dpaired + paired, "item_errors": ditems + items, "ranges": ranges, "range_items": range_items,
            "range_half_widths": range_h, "counts": dict(counts), "not_available": na, "labels": labels, "funcs": funcs, "arms": arms_in(rows), "cell_order": cell_list(rows, primary_order),
            "checks": check_gate_equals_chain(rows),
            "primary_order": primary_order, "rehearsal": rehearsal, "circular": rehearsal, "title": title or (REHEARSAL_TITLE if rehearsal else "weighed session"),
            "fn_desc": [f.describe() for f in fns], "freeze_sha256": g["freeze"].sha256, "pipeline_check": g["pipeline"], "git": git_info(), "sheet_check": sheet_check,
            "item_table": bool(item_table or rehearsal), "f2_status": f2_status, "info": info, "step_labels": step_labels, "run_extra": {},
            "boot": boot, "seed": seed, "range_sensor": sensor, "range_masks": masks}


def finish(out: Path, ctx: dict, inputs: dict, argv) -> None:
    write_outputs(out, ctx)
    run = {"tool": VERSION, "command": argv, "f2_status": ctx["f2_status"], "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "inputs": inputs, "freeze_json_sha256": ctx["freeze_sha256"],
           "functions": ctx["fn_desc"], "git": ctx["git"], "pipeline_check": ("skipped" if ctx["pipeline_check"] is None else {"all_match": ctx["pipeline_check"]["all_match"],
                                                                                                                              "fingerprint": ctx["pipeline_check"]["fingerprint"]["actual"]}),
           "primary_cell": f"guided scans, stage order {ctx['primary_order']}", "bootstrap": {"B": ctx["boot"], "seed": ctx["seed"], "unit": "plate", "interval": "95 % percentile"},
           "range_convolution": {"arm": "C1", "sensor": ctx["range_sensor"], "masks": ctx["range_masks"], "half_widths": ctx["range_half_widths"]}, "rehearsal": ctx["rehearsal"],
           "counts": ctx["counts"], "info": ctx["info"], "checks": ctx["checks"], "sheet_check": ctx["sheet_check"], "not_available": ctx["not_available"]}
    run.update(ctx.get("run_extra") or {})                                          # the arm-file join (with --arm-file) and the version-2 record (with --version2): run.json only
    (out / "run.json").write_text(H.jdump(run))


def load_functions(args, freeze) -> list:
    fns = [load_f1(freeze)]
    if getattr(args, "version2", False):
        if args.table2 or args.halfwidths2 or args.resid2:
            raise SessionError("--version2 reads the frozen version 2 (results/par_kcal/v2/); it cannot be combined with --table2, --halfwidths2 or --resid2")
        fns.append(Fn.frozen_version2(V2_ROOT))                                      # verify_v2 first; the folder is read only when it passes
        return fns
    if bool(args.table2) != bool(args.halfwidths2):
        raise SessionError("--table2 and --halfwidths2 go together")
    if args.table2:
        fns.append(Fn("F2", args.table2, args.halfwidths2, args.resid2))
    elif args.resid2:
        raise SessionError("--resid2 needs --table2 and --halfwidths2")
    return fns


def inputs_of(args, extra: dict) -> dict:
    d = dict(extra)
    for k in ("table2", "halfwidths2", "resid2"):
        if getattr(args, k, None):
            d[k] = args.__dict__[k]
    return {k: {"path": str(v), "sha256": sha256_file(v)} for k, v in d.items() if v}


def run_common(args, arm_rows, truth, extra_counts, na, sheet_check, inputs_extra, argv, run_extra=None) -> int:
    with test_names_priceable(not args.no_pipeline_check) as g:                       # F1 is loaded only after FREEZE.json has been validated
        fns = load_functions(args, g["freeze"])
    ctx = analyse(arm_rows, truth, fns, primary_order=args.primary_order, rehearsal=args.rehearsal, title=args.title, boot=args.boot, seed=args.seed, sensor=args.range_sensor,
                  masks=args.range_masks, pipeline_check=not args.no_pipeline_check, extra_counts=extra_counts, not_available=na, sheet_check=sheet_check, item_table=args.item_table, f2_status=args.f2_status)
    inputs = inputs_of(args, inputs_extra)
    inputs["F1 table (frozen)"] = {"path": str(H.TABLE_JSON), "sha256": ctx["fn_desc"][0]["table_sha256"]}
    ctx["run_extra"] = dict(run_extra or {})
    for f in fns:
        if f.version2:
            inputs["F2 table (version 2, frozen)"] = {"path": str(f.table_path), "sha256": f.table_sha256}
            inputs["F2 FREEZE_V2.json"] = {"path": str(f.table_path.parent / "FREEZE_V2.json"), "sha256": f.version2["freeze_file_sha256"]}
            ctx["run_extra"]["version2"] = {**f.version2, "freeze_file_last_commit_by_git": ctx["git"].get("version2_freeze_file_commit"), "name_resolution": "steps (a) and (b); step (c) was removed by the rule of docs/KCAL_STAGE.md 8.4"}
    finish(Path(args.out), ctx, inputs, argv)
    return 0


def cmd_price(args, argv) -> int:
    arm_rows, truth = read_arm_table(args.arms), read_truth_table(args.truth)
    return run_common(args, arm_rows, truth, {}, [], None, {"arms": args.arms, "truth": args.truth}, argv)


def cmd_readout(args, argv) -> int:
    head, tv = read_csv_rows(args.three_volumes, ("order", "scan_folder", "plate_id", "mode", "scan_valid", "item_id", "food_name", "shape_class", "vol_truth_ml", "valid_volume", "pred_name",
                                                  "pred_item_id", "status", "identity_ok"), "three_volumes.csv")
    arms, na = [], []
    extra_head, extra_vol = (read_arm_file(args.arm_file) if args.arm_file else ([], {}))
    extra_cols = frozenset(c for c in extra_head if c not in head and c not in ("scan_folder", "item_id", "order"))
    wanted = {a[0]: a for a in DEFAULT_ARMS + tuple(a for a in A9_ARMS if a[1] in head or a[1] in extra_cols)}
    for spec in args.arm:
        if "=" not in spec:
            raise SessionError(f"--arm needs LABEL=COLUMN, got {spec!r}")
        lab, col = spec.split("=", 1)
        wanted[lab] = (lab, col, f"{lab} ({col})")
    for lab, (l, col, text) in wanted.items():
        if col in head or col in extra_cols:
            arms.append((l, col, text))
        else:
            na.append(f"arm {l}: column {col} is not in {args.three_volumes}" + (f" or {args.arm_file}" if args.arm_file else ""))
    truth, other, issues = read_sheet(args.items)
    per_item = read_per_item(args.per_item) if args.per_item else (per_item_from_fetch(args.fetch) if args.fetch else None)
    counts = Counter()
    counts["sheet_issues"] = len(issues)
    counts["sheet_items_not_food"] = len(other)
    join = {"rows_used": 0, "rows_used_joined": 0, "rows_used_with_volume": 0, "keys_matched": set()}
    arm_rows = build_tables(tv, truth, per_item, arms, counts, extra_vol, extra_cols, join)
    run_extra = {}
    if args.arm_file:
        priced = sorted({col for _, col, _ in arms if col in extra_cols})                      # the arm columns that are read from the file: e1s_ml to e4s_ml, and any --arm LABEL=COLUMN
        run_extra["arm_file"] = {"path": str(args.arm_file), "file_rows": len(extra_vol), "file_columns": list(extra_head), "arm_columns_priced_from_the_file": priced,
                                 "three_volume_rows_used": join["rows_used"], "three_volume_rows_used_that_found_their_key": join["rows_used_joined"],
                                 "three_volume_rows_used_with_a_volume": join["rows_used_with_volume"], "file_rows_matched_by_a_used_row": len(join["keys_matched"]),
                                 "key": "(order when the file has that column, scan_folder, item_id)",
                                 "joins_on_zero_rows": bool(priced) and join["rows_used_with_volume"] == 0}                       # no used row gets a volume from the file
        fname, msg = Path(args.arm_file).name, None
        if not priced:
            msg = (f"arm file {fname}: it has no volume column to price (the arms e1s to e4s read the columns e1s_ml to e4s_ml, any other column is read through --arm LABEL=COLUMN; "
                   f"the file's columns: {', '.join(extra_head[:12])}{' ...' if len(extra_head) > 12 else ''}); nothing is read from it")
        elif join["rows_used_joined"] == 0:
            first = next(iter(sorted(extra_vol, key=lambda k: tuple("" if x is None else x for x in k))), None)
            msg = (f"arm file {fname}: it joins on 0 of the {join['rows_used']} used rows of three_volumes.csv (key: order when the file has that column, scan_folder, item_id; the file has "
                   f"{len(extra_vol)} rows, first key {first}): the columns {', '.join(priced)} give no line. The usual cause is that the scan folder or the item id differs between the "
                   "two files (the item id carries the plate id, P01a against P02a)")
        elif join["rows_used_with_volume"] == 0:                                    # keys found, every volume empty (a plate without a measured plate floor): the same empty result
            msg = (f"arm file {fname}: it joins on 0 rows with a volume: {join['rows_used_joined']} of the {join['rows_used']} used rows of three_volumes.csv find their key in the file ({len(extra_vol)} rows), "
                   f"but their columns {', '.join(priced)} hold no positive volume, so no line is printed (for example a scan whose plate has no measured plate floor)")
        if msg:
            na.append(msg)
            print(f"par_kcal_session: WARNING: {msg}", file=sys.stderr)
    sc = sheet_cross_check(tv, truth)
    if not sc["agree"]:
        na.append(f"WARNING: the sheet's displacement volume differs from MAIN's three_volumes.csv ({sc}): is this the sheet that was scored?")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cols = list(ARM_REQUIRED) + [c for c in ARM_OPTIONAL if c != "mode"] + ["mode"]
    H.write_csv(out / "arms_generic.csv", sorted(arm_rows, key=lambda r: (r["order"], r["mode"], r["scan"], r["item"], r["arm"], r["name_kind"])), cols)
    H.write_csv(out / "truth_generic.csv", [{"item": i, "plate": t["plate"], "food_name": t["food_name"], "name_aliases": ";".join(t["aliases"]), "shape_class": t["shape_class"], "mass_g": t["mass_true_g"],
                                             "volume_ml": t["volume_true_ml"], "kcal_per_100g": t["kcal100_true"], "valid_mass": int(t["valid_mass"]), "valid_volume": int(t["valid_volume"])}
                                            for i, t in sorted(truth.items())], TRUTH_COLS)
    arm_rows, truth = read_arm_table(out / "arms_generic.csv"), read_truth_table(out / "truth_generic.csv")      # the generic tables ARE the interface: the core reads what it wrote (12 digits)
    extra = {"three_volumes": args.three_volumes, "items sheet": args.items, "per_item_all": args.per_item, "arm file": args.arm_file}
    if args.fetch:
        for order, root in ORDERS_MAIN:
            for arm in sorted(set(ARM_OF_MODE.values())):
                for f in sorted((Path(args.fetch) / root).glob(f"runs/{arm}/*/*.json")):
                    extra[f"run file {order}/{arm}/{f.name}"] = f
    return run_common(args, arm_rows, truth, counts, na, sc, extra, argv, run_extra)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--table2", help="version 2 table (same schema as results/par_kcal/frozen/table.json)")
        p.add_argument("--halfwidths2", help="version 2 half-widths (same schema as halfwidths.json)")
        p.add_argument("--resid2", help="version 2 residual file (same schema as resid_true_volume.csv); without it R at E3 has no F2 line")
        p.add_argument("--version2", action="store_true",
                       help="F2 = version 2 as frozen (results/par_kcal/v2/, freeze commit c0c9754d): read only after par_kcal_v2.verify_v2 has passed (the run stops otherwise); excludes --table2, --halfwidths2, --resid2")
        p.add_argument("--primary-order", default="masks-first", help="stage order of the primary cell (guided scans); default masks-first (amendment A3)")
        p.add_argument("--range-sensor", default="ip")
        p.add_argument("--range-masks", default="gt")
        p.add_argument("--boot", type=int, default=B_BOOT)
        p.add_argument("--seed", type=int, default=SEED)
        p.add_argument("--rehearsal", action="store_true", help="development data: title of the rehearsal, read-out D prints 'not a result: circular'")
        p.add_argument("--title")
        p.add_argument("--f2-status", choices=("exploratory", "registered"), default="exploratory",
                       help="F2 lines are labelled exploratory unless its freeze commit was logged in COORDINATION.md before the first scan (then pass `registered`)")
        p.add_argument("--item-table", action="store_true", help="add the table of signed mass errors per scan and item (always on with --rehearsal; long for a full session)")
        p.add_argument("--no-pipeline-check", action="store_true", help="skip the fingerprint check of the frozen pipeline (recorded in run.json)")
        p.add_argument("--out", required=True)

    r = sub.add_parser("readout", help="MAIN's session outputs -> generic tables -> read-outs")
    r.add_argument("--three-volumes", required=True)
    r.add_argument("--items", required=True)
    r.add_argument("--per-item", help="per_item_all.csv of the driver's output folder (chain's own name, mass, kcal)")
    r.add_argument("--fetch", help="fetched run folder (root/runs/..., root_m/runs/...) when there is no per_item_all.csv")
    r.add_argument("--arm", action="append", default=[], help="extra volume arm LABEL=COLUMN of three_volumes.csv or of --arm-file (repeatable)")
    r.add_argument("--arm-file", help="a second csv with volume columns, e.g. A9's support_items.csv (e1s_ml to e4s_ml): joined on scan_folder, item_id (and order when it has that column)")
    common(r)
    p = sub.add_parser("price", help="price a generic arm table against a generic truth table")
    p.add_argument("--arms", required=True)
    p.add_argument("--truth", required=True)
    common(p)
    a = ap.parse_args(argv)
    try:
        return cmd_readout(a, argv) if a.cmd == "readout" else cmd_price(a, argv)
    except (SessionError, H.FreezeError) as e:
        print(f"par_kcal_session: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
