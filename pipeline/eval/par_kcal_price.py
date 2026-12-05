"""PAR/kcal stage K3: the CANDIDATE re-pricing function and its ranges (docs/KCAL_STAGE.md section 3; amendment A2 item 3).  NOTHING IS FROZEN by this module.

The function.  Given a food NAME and a VOLUME in mL it returns the mass in grams and the kilocalories.  The volume is the REPORTED volume of whatever volume arm
produced it (carve, plane, blend, ...); the densities of the table are defined against the TRUE (mesh) volume: d = sheet weight / true volume.  The function
multiplies the reported volume by the density, so a volume error passes through one for one; the function does not correct it.  That interface is the point.

  mode "dsh" (primary): the shrunk measured row Dsh(S) of the table when the name has a row, else S.
  mode "d":             the unshrunk measured row D(S) (geometric mean of the true densities of the category) when the name has a row, else S.
  mode "s":             S for every name: the shipped mass rule fed with the given volume through the carve convention (par_kcal_truth.price_true_volume).
S is never re-implemented: every S value is `par_kcal_truth.price_true_volume` (the frozen `foodscan.main._price` call) and every kcal per 100 g is
`par_kcal_e100.lookup` (E0 = the shipped lookup, primary; E1 = FNDDS only, secondary).

A name is matched to a row ONLY by exact equality of the normalised strings: `foodscan.density_table.norm(name)` against the key of the row, which is the same
normalisation of the pool name of the category.  No synonym, no fuzzy matching, no contained word: a spelling that normalises differently has no row and is priced by S.

The table (`build_table`) holds one row per category of the primary objects given to it (the development universe of amendment A1, never a held-out mesh or a TEST
category): n, the geometric mean of the true densities d_row, the S density d_s, m = mean ln(true density / S density), the weight w = n t2 / (n t2 + s2) and
d_shrunk = d_s exp(w m); t2 and s2 are the between- and within-family variances of ln(true / S) (the one-way random-effects estimate of par_kcal_est).
`exclude_ids` removes objects BEFORE anything is fitted (rows and variance components): leave-own-object-out evaluation.

TEST DISCIPLINE.  `price` and `price_modes` refuse a TEST category name before any lookup (par_kcal_e100.check_name).  The module never reads a truth file: the
objects come from the caller (par_kcal_est.build_universe, the sanctioned loader).

Ranges (split-conformal, on the log scale): `halfwidth` = the ceil((n + 1) x level)-th smallest |r| of r = ln(predicted / true); a range for a value v is
[v exp(-h), v exp(h)].  `conv_halfwidth` combines the residuals of a volume stage L = ln(reported / true volume) with those of this stage R (independence assumed)
as the same quantile of |l + r| over all pairs.  `cv_coverage` is the coverage of the half-width taken from the OTHER families.

Command line (from the worktree, through the wrapper): run_py.sh mod par_kcal_price build | price --name N --volume V [--mode dsh|d|s|all] [--table PATH]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

from eval import par_kcal_e100 as E100
from eval import par_kcal_est as E
from eval import par_kcal_truth as T

ROOT = T.ROOT
CAND_DIR = ROOT / "results" / "par_kcal" / "frozen_candidate"
TABLE_JSON = CAND_DIR / "table.json"
TABLE_SHA = CAND_DIR / "table.sha256.txt"
VERSION = "par_kcal_price table v1 CANDIDATE (nothing in it is frozen; the freeze is a later dated section of docs/KCAL_STAGE.md)"
MODES = ("dsh", "d", "s")
LEVEL = 0.8
SEED, B_BOOT = T.SEED, T.B_BOOT
QUANTITIES = ("mass", "kcal_e0", "kcal_e1")
SOURCES = ("row", "shipped rule")
ROW_FIELDS = ("category", "name", "n", "d_row", "d_s", "m", "w", "d_shrunk")


# ================================================================ the table ======================================================================
def norm_name(name: str) -> str:
    """`foodscan.density_table.norm` (the frozen normaliser) of a name: lower case, '_' and '-' to spaces, brackets and punctuation removed, plural endings cut."""
    return T._frozen()["DT"].norm(str(name))


def build_table(primary_objects, exclude_ids=()) -> dict:
    """The Dsh(S) table from `primary_objects` (object dicts of par_kcal_est.build_universe with mass_suspect == 0), without the objects of `exclude_ids`.
    Returns a plain, JSON-serialisable dict: version, built_from, the ids that built it, the ids removed by `exclude_ids`, t2, s2 and `rows` (key = norm(pool name))."""
    ex = {str(i) for i in exclude_ids}
    ids = [str(o["id"]) for o in primary_objects]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate object ids")
    prim = [o for o in primary_objects if str(o["id"]) not in ex]
    if any(o.get("mass_suspect") for o in prim):
        raise ValueError("a mass_suspect object cannot build the table: primary objects only")
    fit = E.Fit(prim) if prim else None
    vc = fit.variance("S") if fit is not None else None
    rows: dict = {}
    for cat in (sorted(fit.by_cat) if fit is not None else []):
        lst = fit.by_cat[cat]
        n = len(lst)
        d_s = E.predict("S", fit, lst[0])
        m = sum(math.log(o["d_true"] / E.predict("S", fit, o)) for o in lst) / n
        w = E.shrink_weight(fit, "S", n)
        d_row = math.exp(sum(math.log(o["d_true"]) for o in lst) / n)
        key = norm_name(lst[0]["name"])
        if key in rows:
            raise ValueError(f"two categories normalise to the same key {key!r}")
        rows[key] = {"category": cat, "name": lst[0]["name"], "n": n, "d_row": d_row, "d_s": d_s, "m": m, "w": w, "d_shrunk": d_s * math.exp(w * m)}
    return {"version": VERSION, "estimator": "Dsh(S)",
            "key_rule": "foodscan.density_table.norm(pool name); a name matches a row only by exact equality of the normalised strings",
            "built_from": f"{len(prim)} primary objects, {len(rows)} categories", "n_objects": len(prim), "n_categories": len(rows),
            "excluded_ids": sorted(i for i in ids if i in ex), "object_ids": sorted(str(o["id"]) for o in prim),
            "t2": vc[0] if vc else None, "s2": vc[1] if vc else None, "rows": rows}


def table_sha256(table: dict) -> str:
    """sha256 of the table as `write_table` writes it."""
    return hashlib.sha256((json.dumps(table, indent=1) + "\n").encode()).hexdigest()


def write_table(table: dict, path: Path = TABLE_JSON, sha_path: Path = TABLE_SHA) -> str:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(table, indent=1) + "\n"
    Path(path).write_text(text)
    sha = hashlib.sha256(text.encode()).hexdigest()
    Path(sha_path).write_text(f"{sha}  {Path(path).name}\n")
    return sha


def load_table(path: Path = TABLE_JSON, sha_path: Path = TABLE_SHA, verify: bool = True) -> dict:
    """Reads a table written by `write_table`; with `verify` the sha256 of the file must equal the one in its .sha256.txt (the file is not edited by hand)."""
    text = Path(path).read_text()
    if verify:
        want = Path(sha_path).read_text().split()[0]
        if hashlib.sha256(text.encode()).hexdigest() != want:
            raise ValueError("the table file does not match its sha256 file")
    return json.loads(text)


# ================================================================ pricing ========================================================================
_SHIPPED: dict = {}
_LOOK: dict = {}


def _volume(volume_ml) -> float:
    v = float(volume_ml)
    if not (math.isfinite(v) and v > 0):
        raise ValueError(f"volume must be a positive finite number of mL, got {volume_ml!r}")
    return v


def _shipped(name: str, v: float) -> dict:
    k = (name, v)
    if k not in _SHIPPED:
        _SHIPPED[k] = T.price_true_volume(name, v)        # the frozen call (kind, carve convention, density row, mass)
    return _SHIPPED[k]


def _lookup(name: str, which: str) -> dict:
    k = (name, which)
    if k not in _LOOK:
        _LOOK[k] = E100.lookup(name, which)
    return _LOOK[k]


def _src(L: dict) -> str:
    return f"{L['table']}: {L['matched']}" + (f" ({L['food_code']})" if L.get("food_code") else "")


def price_modes(name: str, volume_ml: float, table: dict) -> dict:
    """{mode: result} for the three modes, sharing the one frozen S call and the two kcal lookups (see `price` for the fields)."""
    v = _volume(volume_ml)
    E100.check_name(name)                                  # TEST guard: before any lookup
    key = norm_name(name)
    row = table["rows"].get(key)
    s = _shipped(name, v)
    l0, l1 = _lookup(name, "E0"), _lookup(name, "E1")
    out = {}
    for mode in MODES:
        if mode == "s" or row is None:
            mass, src, rn, rc = float(s["mass_ship"]), "shipped rule", None, None
        else:
            mass, src, rn, rc = v * (row["d_shrunk"] if mode == "dsh" else row["d_row"]), "row", row["n"], row["category"]
        out[mode] = {"name": name, "key": key, "volume_ml": v, "mode": mode, "table_version": table.get("version"),
                     "density_g_ml": mass / v, "density_source": src, "row_n": rn, "row_category": rc, "mass_g": mass,
                     "shipped_kind": s["kind"], "shipped_mass_g": float(s["mass_ship"]),
                     "kcal100_e0": l0["kcal"], "kcal100_e0_source": _src(l0), "kcal100_e1": l1["kcal"], "kcal100_e1_source": _src(l1),
                     "kcal_e0": None if l0["kcal"] is None else mass * l0["kcal"] / 100.0,
                     "kcal_e1": None if l1["kcal"] is None else mass * l1["kcal"] / 100.0}
    return out


def price(name: str, volume_ml: float, table: dict, mode: str = "dsh") -> dict:
    """Mass and kcal of `volume_ml` mL (the REPORTED volume) of the food `name`.  Result fields: density_g_ml and density_source ('row' with row_n, or 'shipped rule'
    when the normalised name has no row, and in mode 's' always), mass_g = volume_ml x density (mode s: the frozen S mass itself), shipped_kind and shipped_mass_g
    (S, for reference), kcal100_e0 / kcal100_e1 with their sources (E0 primary, E1 secondary), kcal_e0 = mass_g x kcal100_e0 / 100, kcal_e1 likewise.  A name is matched
    to a row only by exact equality of the normalised strings.  Raises ValueError for a TEST category name, a bad mode or a volume that is not positive."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
    return price_modes(name, volume_ml, table)[mode]


# ================================================================ ranges =========================================================================
def conformal_index(n: int, level: float = LEVEL) -> int:
    """k = ceil((n + 1) x level) in exact rational arithmetic (the level is read as its decimal text: 0.8 is 4/5)."""
    return math.ceil((n + 1) * Fraction(str(level)))


def halfwidth_info(abs_resid, level: float = LEVEL) -> dict:
    """{h, n, k, level}: h = the k-th smallest of |r| (k = conformal_index); inf when k exceeds n (too few residuals for that level)."""
    a = np.abs(np.asarray(abs_resid, float))
    a = np.sort(a[np.isfinite(a)])
    n = int(a.size)
    k = conformal_index(n, level)
    return {"h": math.inf if k > n else float(a[k - 1]), "n": n, "k": int(k), "level": level}


def halfwidth(abs_resid, level: float = LEVEL) -> float:
    return halfwidth_info(abs_resid, level)["h"]


def range_for(v: float, h: float) -> tuple:
    """[v exp(-h), v exp(h)]: the range of a value v for a half-width h on the log scale."""
    return v * math.exp(-h), v * math.exp(h)


def conv_halfwidth(L, R, level: float = LEVEL) -> float:
    """Half-width of the combined error of a volume stage and this stage, independence assumed: the same quantile (the ceil((N + 1) x level)-th smallest) of |l + r|
    over all N = len(L) x len(R) pairs; L = ln(reported / true volume) of the items of a cell, R = the residuals of this stage.  With L = [0] it equals `halfwidth(|R|)`."""
    L, R = np.asarray(L, float), np.asarray(R, float)
    return halfwidth(np.abs(L[:, None] + R[None, :]).ravel(), level)


def cv_coverage(abs_resid, families, level: float = LEVEL, B: int = B_BOOT, seed: int = SEED) -> dict:
    """Coverage of the half-width without re-using an object for its own quantile: for each family the half-width comes from the residuals of the OTHER families and
    is applied to that family's objects.  Returns n, n_families, n_covered, share and the 95 % percentile interval of the share over B resamples of whole families
    (numpy default_rng(seed), the draws of T._draw_counts)."""
    a = np.asarray(abs_resid, float)
    inv, F = T._factorize(families)
    cov = np.zeros(len(a))
    for f in range(F):
        mine = inv == f
        h = halfwidth(a[~mine], level)
        cov[mine] = a[mine] <= h
    cov_f = np.bincount(inv, weights=cov, minlength=F)
    n_f = np.bincount(inv, minlength=F).astype(float)
    counts = T._draw_counts(F, B, seed)
    share = (counts @ cov_f) / (counts @ n_f)
    return {"n": int(len(a)), "n_families": int(F), "n_covered": int(cov.sum()), "share": float(cov.sum() / len(a)),
            "ci": [float(np.percentile(share, 2.5)), float(np.percentile(share, 97.5))], "level": level}


def half_width_of(hw: dict, quantity: str, source: str) -> float:
    """h of a halfwidths.json dict (results/par_kcal/k3/halfwidths.json) for quantity in mass / kcal_e0 / kcal_e1 and source in 'row' / 'shipped rule'."""
    return hw["half_widths"][f"{quantity}|{source}"]["h"]


def ranges_of(result: dict, hw: dict) -> dict:
    """The 80 % ranges of a `price` result at TRUE volume: mass, kcal_e0 and kcal_e1, each [v exp(-h), v exp(h)] with the h of the result's density source
    (this is the stage residual only; a reported volume carries its own error: combine it with `conv_halfwidth`)."""
    out = {}
    for q, field in (("mass", "mass_g"), ("kcal_e0", "kcal_e0"), ("kcal_e1", "kcal_e1")):
        h = half_width_of(hw, q, result["density_source"])
        out[q] = {"h": h, "value": result[field], "range": list(range_for(result[field], h))}
    return out


# ================================================================ command line ===================================================================
def cmd_build(args) -> int:
    u, objs = E.build_universe(verbose=False)
    prim = [o for o in objs if not o["mass_suspect"]]
    table = build_table(prim)
    sha = write_table(table, Path(args.out), Path(args.out).with_name("table.sha256.txt"))
    print(f"candidate table: {table['n_categories']} categories from {table['n_objects']} primary objects, t2 {table['t2']:.6f}, s2 {table['s2']:.6f}; "
          f"{args.out} sha256 {sha}")
    return 0


def cmd_price(args) -> int:
    table = load_table(Path(args.table), Path(args.table).with_name("table.sha256.txt"))
    try:
        res = price_modes(args.name, args.volume, table)
    except ValueError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(json.dumps(res if args.mode == "all" else res[args.mode], indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="write the CANDIDATE table (nothing is frozen) and its sha256")
    b.add_argument("--out", default=str(TABLE_JSON))
    p = sub.add_parser("price", help="price one name and volume")
    p.add_argument("--name", required=True)
    p.add_argument("--volume", type=float, required=True)
    p.add_argument("--mode", default="dsh", choices=list(MODES) + ["all"])
    p.add_argument("--table", default=str(TABLE_JSON))
    a = ap.parse_args(argv)
    return cmd_build(a) if a.cmd == "build" else cmd_price(a)


if __name__ == "__main__":
    raise SystemExit(main())
