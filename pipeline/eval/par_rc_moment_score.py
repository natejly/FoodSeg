"""par_rc_moment_score: stage 3c of track PAR/recon (docs/RECON_MOMENT.md, notes A3.1 to A3.5): the SCORING of the per-cell run (pipeline/eval/par_rc_moment_run.py) against MAIN's item rows.

It reads the cell files (`cells/<celltag>/<scene>.json`, truth-free except the block `oracle_true`), MAIN's item rows (the only file with true volumes) and stage 2a's item table (`T3_mm`, `sd_top_med_mm`), builds
every arm of the declaration with the pure core (`par_rc_moment`: `cell_arms`, `rho_true`, `po_rho`, `loco_delta`, `delta_table`, `loco_kappa`, `kappa_table`, `apply_kappa`, `choose_pair`, `blend_volumes`) and
scores them with the scorer of stage 1 (`par_recon_extent`: `Items`, `Scorer`, `get_boot`, `gate3`, `parse_main_table`).  Nothing is re-implemented that either of them has.

    python par_rc_moment_score.py state --cells DIR                         (G1 and the code state of the cell files; no truth is opened)
    python par_rc_moment_score.py run --cells DIR --rows CSV --r2a CSV --doc MD --out DIR [--B 10000]
    python par_rc_moment_score.py g5 --a DIR --b DIR                        (byte comparison of a second, separate run; writes the G5 line into DIR/gates.json)

Units.  Cell files: metres, m^2, m^3 (mL where the key says so).  Inside this module arms are in m^3 until the arm table is made; the arm table, the scorer and every output are in mL.

READINGS (what the brief and the declaration leave open; the tables repeat them).
R1  Contexts.  C1 = gt masks, rung B (primary); C2 = sam masks, rung B; C3 = gt masks, rung NP.  The rows of a context are the cells that have a file, ordered by sensor (ip, v3b) and scene; one item per scene.
R2  Missing arms.  Stage 1's `Scorer.add` refuses a volume that is not finite, and `context_matrix` leaves an arm out of a context when any of its rows is missing; the same here: an arm with a non-finite value in
    any row of a context is not scored in that context and is listed (T0) with the number of rows without a value; an arm that is not finite in EVERY row (PF_lev and P_rho_f at rung NP) is "not defined" there.
    An arm over views needs MIN_VIEWS usable views (a view without an `error` key); `cell_arms` returns NaN below it.  All arms of a table are scored on the same rows, so every paired difference is paired.
R3  The chosen pair.  p*(category) = `choose_pair` over the admissible pairs on the PO_rho of the rows of the OTHER categories of C1 (unrepaired), the larger of the two sensors' medians, 0.3-point rule; the map
    {category: pair} is made once in C1 and applied in every context.  An arm name without a pair suffix is the arm at p* of the item's category.
R4  Folds.  Everything fitted is fitted once per held-out category on the other categories and not refitted inside a bootstrap resample (stage 1's Scorer makes its predictions once as well).  kappa: per context,
    sensor and pair `loco_kappa` of true / P_env|p.  delta: `loco_delta` of T3_mm - sd_top_med_mm of stage 2a's table per (sensor, rung, mask source) group, capture T0.  The repaired kappa of a held-out category c is
    fitted on the training items' repaired envelopes P_env + delta_c A with the delta of THAT fold (delta_c, fitted without c), so that no training envelope carries a constant fitted with c's truth.
R5  PO arms.  PO_rho|p = P_env|p x true volume / V_env(true shape; p) (`rho_true`, `po_rho`); PO_rho_d with the repaired P_env_d; the true shape's V_env is `oracle_true.stats[p].V_env`.
R6  PB075 = `blend_volumes(P_rho, carve, 0.75)` with the carve volume of MAIN's row (`carve|stock`, equal to `v_carve`); proved against MAIN's `blend|w0.75` from `plane|stock` and `carve|stock` (gate `blend_form`).
R7  Fusion arms.  PF0 = `fusion.PF0.ml`; PF1, PF_med, PF_maj = `v1_ml`; at rung B PF_lev|p = `fusion.PF_lev[p].v1_ml` and P_rho_f|p = P_env|p x v1_ml / `column.V_env_m3` (mL, because V1 x 1e-6 / V_env in m^3, times 1e6).  An absent key is a missing value.
R8  Sensitivity arms.  The run's `sens` blocks are pair a at cell sides 1.5 and 3 mm (the scan side is `scan.bmax_1.5` / `scan.bmax_3`, the statistic of pairs a and b); the sensitivity arms are therefore pair a, for every item,
    whatever its chosen pair; the nearest-facet arm is pair a too (`views[v].nearest.stats.a`).
R9  Words of a paired difference (score(arm) - score(reference), negative = the arm has the lower error): "better" if the 95 % interval is entirely below 0, "worse" if entirely above 0, "no difference" if it includes 0
    (the words of docs/S3D_EASY.md 0.6 and docs/RECON_EXTENT.md section 1: the interval excludes 0 on the improving or the wrong side, or includes 0).
R10 "Close to P_rho" (the declared expectation of PB075) is read as: the score differs from P_rho's by at most 1.0 point.  A range "x to y" is inside if x <= score <= y.
R11 Determinism.  No clock, no set order, no process id enters an output; the bootstrap draws are stage 1's (seed 20261206).  Two runs in two processes give identical files (gate G5).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
WT = HERE.parents[1]


def _sibling(name: str):
    """A module of this directory: the one already imported (pytest: `eval.<name>`), else loaded by path under its bare name."""
    for key in (f"eval.{name}", name):
        if key in sys.modules:
            return sys.modules[key]
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


M = _sibling("par_rc_moment")
X = _sibling("par_recon_extent")

NAN = float("nan")
ML = 1.0e6
SENSORS = tuple(X.SENSORS)
PAIRS = tuple(M.PAIRS)
CONTEXTS = (("C1", "gt", "B"), ("C2", "sam", "B"), ("C3", "gt", "NP"))
CTX_TEXT = {"C1": "C1 = gt masks, rung B (primary)", "C2": "C2 = sam masks (the chain's), rung B", "C3": "C3 = gt masks, rung NP (the v3b cell is a copy of the ip cell)"}
SCAN_KEY = {"a": "bmax_2", "b": "bmax_2", "c": "max_2", "d": "mean_2"}
SENS_SCAN = {"1.5": "bmax_1.5", "3": "bmax_3"}
SENS_KEYS = tuple(SENS_SCAN)
W_BLEND = 0.75
EXPECTED_CELLS = 276
LADDER = ("P_env", "P_envk", "P_rho0", "P_rho", "PO_rho", "P_ext", "P_ext3", "PB075")
LADDER_D = ("P_env_d", "P_envk_d", "P_rho_d", "PO_rho_d", "PB075_d", "P_ext_d")
ALL_PAIR_ARMS = LADDER + LADDER_D
FREE_ARMS = ("P_env", "P_rho0", "P_rho", "P_ext", "P_ext3", "PB075")                      # no truth anywhere in them (gate G4 i)
FUSION_FREE = ("PF0", "PF1", "PF_med", "PF_maj")
REF_ARMS = (("ref:plane", "plane|stock"), ("ref:BL", "blend|w0.75"), ("ref:carve", "carve|stock"), ("ref:S_raw", "S_raw"), ("ref:S_ext", "S_ext"), ("ref:S_fuse", "S_fuse"), ("ref:S_hid", "S_hid"),
            ("ref:O_ext", "O_ext"), ("ref:stock", "stock|stock"), ("ref:S_mid", "S_mid"))
REFS4 = ("ref:BL", "ref:plane", "ref:S_ext", "ref:S_fuse")
STEPS = (("P_rho", "P_rho0"), ("P_rho", "P_envk"), ("P_rho", "PO_rho"), ("P_ext", "ref:S_ext"), ("P_rho_d", "P_rho"), ("PO_rho_d", "PO_rho"), ("PB075", "ref:BL"), ("PB075_d", "ref:BL"),
         ("PF1", "PF0"), ("PF_med", "PF1"), ("PF_maj", "PF1"), ("PF_lev", "P_rho"), ("P_rho_f", "P_rho"))
LABEL = {"ref:plane": "plane closing", "ref:BL": "blend BL/w0.75", "ref:carve": "carve", "ref:S_raw": "S_raw", "ref:S_ext": "S_ext", "ref:S_fuse": "S_fuse", "ref:S_hid": "S_hid", "ref:O_ext": "O_ext",
         "ref:stock": "stock/stock", "ref:S_mid": "S_mid"}              # no '|' inside a markdown table cell
EXPECT_C1 = {"PO_rho": (4.0, 8.0), "P_rho": (6.0, 11.0), "P_rho0": (9.0, 16.0), "P_envk": (8.0, 12.0), "P_ext": (10.0, 16.0), "PB075": "close", "PO_rho_d": (3.0, 6.0), "P_rho_d": (5.0, 9.0)}
EXPECT_C3 = {"PO_rho": (2.0, 4.0)}
CLOSE_POINTS = 1.0
HOLDS_ARMS = ("P_rho", "P_ext", "PB075", "PF_lev", "P_rho_f", "P_rho_d", "PB075_d")
SENS_ARMS = ("P_rho@a:c1.5mm", "P_rho@a:c3mm", "PO_rho@a:c1.5mm", "PO_rho@a:c3mm", "P_rho@a:nearest")


# ------------------------------------------------------------------------------------------------------------------------------ small helpers
def num(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return NAN


def med(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(np.median(x)) if len(x) else NAN


def word(lo, hi) -> str:
    """R9."""
    if lo is None or hi is None or not (math.isfinite(lo) and math.isfinite(hi)):
        return "n/a"
    if hi < 0.0:
        return "better"
    if lo > 0.0:
        return "worse"
    return "no difference"


def inside(score: float, expect) -> str:
    """R10: 'inside' / 'outside' for a range (lo, hi); expect == 'close' needs the caller (see `inside_close`)."""
    if expect is None or not math.isfinite(score):
        return ""
    return "inside" if expect[0] <= score <= expect[1] else "outside"


def inside_close(score: float, ref_score: float) -> str:
    if not (math.isfinite(score) and math.isfinite(ref_score)):
        return ""
    return "inside" if abs(score - ref_score) <= CLOSE_POINTS else "outside"


def nested(d, *keys):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def ctx_group(sensor: str, rung: str, masks: str) -> str:
    return f"{sensor}|{rung}|{masks}"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


# ------------------------------------------------------------------------------------------------------------------------------ cell files
def cell_paths(cells_dir) -> list:
    d = Path(cells_dir)
    out = []
    for sub in sorted(p for p in d.iterdir() if p.is_dir() and not p.name.startswith("_")):
        out += sorted(sub.glob("*.json"))
    return out


def cell_hash(cell: dict) -> str:
    """sha256 of the canonical JSON of a cell with its `clock` removed (the only key that differs between runs)."""
    return sha256_bytes(canonical({k: v for k, v in cell.items() if k != "clock"}))


def digest_of(hashes) -> str:
    return sha256_bytes("\n".join(sorted(hashes)).encode())


def cell_key(cell: dict) -> tuple:
    c = cell["cell"]
    return (str(c["scene"]), str(c["sensor"]), str(c["masks"]), str(c["rung"]))


def load_cells(cells_dir) -> tuple:
    """({(scene, sensor, masks, rung): cell}, [per-file hash], [paths]); a key found twice raises."""
    cells, hashes, paths = {}, [], cell_paths(cells_dir)
    for p in paths:
        cell = json.loads(p.read_text())
        k = cell_key(cell)
        if k in cells:
            raise ValueError(f"two cell files for {k}")
        cells[k] = cell
        hashes.append(cell_hash(cell))
    return cells, hashes, paths


def usable(cell: dict) -> list:
    """The usable views: no `error` key."""
    return [(k, v) for k, v in sorted((cell.get("views") or {}).items()) if isinstance(v, dict) and "error" not in v]


def vblock(v: dict, variant: str, pair: str, sens=None) -> dict:
    b = v.get(variant)
    if not isinstance(b, dict):
        return {}
    s = nested(b, "stats", pair) if sens is None else nested(b, "sens", sens)
    return s if isinstance(s, dict) else {}


def view_arrays(cell: dict, pair: str, lev: str = "largest", sens=None) -> dict:
    """Arrays over the usable views for `cell_arms`: vol = V(M_v) (m^3), venv0 = V_env of the raw mesh, venv, h99, L, W of the levelled mesh (variant `lev`), all of the operator pair `pair`."""
    keys = ("vol", "venv0", "venv", "h99", "L", "W")
    acc = {k: [] for k in keys}
    for _, v in usable(cell):
        r, l = vblock(v, "raw", pair, sens), vblock(v, lev, pair, sens)
        acc["vol"].append(num(v.get("vol_m3")))
        acc["venv0"].append(num(r.get("V_env")))
        acc["venv"].append(num(l.get("V_env")))
        acc["h99"].append(num(l.get("h99")))
        acc["L"].append(num(l.get("L")))
        acc["W"].append(num(l.get("W")))
    return {k: np.array(a, float) for k, a in acc.items()}


def scan_block(cell: dict, pair: str, sens=None) -> dict:
    return (cell.get("scan") or {}).get(SCAN_KEY[pair] if sens is None else SENS_SCAN[sens]) or {}


def pair_arms(cell: dict, pair: str, carve_m3=None, delta_m=None, sens=None, lev: str = "largest") -> dict:
    """The arms of one cell and one operator pair by the core's `cell_arms` (m^3), no truth: P_env, P_rho0, P_rho, P_ext, P_ext3, PB075, and with `delta_m` the repaired ones."""
    scan = scan_block(cell, pair, sens)
    if not scan:
        return {}
    carve = None if carve_m3 is None or not math.isfinite(carve_m3) else float(carve_m3)
    d = None if delta_m is None else float(delta_m)
    return M.cell_arms(scan, view_arrays(cell, pair, lev, sens), carve, W_BLEND, M.MIN_VIEWS, d)


def oracle_env(cell: dict, pair: str, sens=None):
    """The true shape's envelope of an operator pair (the only truth-bearing block of a cell file) as the core's Envelope."""
    s = nested(cell, "oracle_true", "stats", pair) if sens is None else nested(cell, "oracle_true", "sens", sens)
    if not isinstance(s, dict):
        return M.Envelope(NAN, NAN, NAN, NAN, NAN, 0, 0)
    nc, ne = num(s.get("n_cells")), num(s.get("n_empty"))
    return M.Envelope(num(s.get("A")), num(s.get("V_env")), num(s.get("h99")), num(s.get("L")), num(s.get("W")), int(nc) if math.isfinite(nc) else 0, int(ne) if math.isfinite(ne) else 0)


def fusion_arms(cell: dict) -> dict:
    """R7: PF0, PF1, PF_med, PF_maj (mL) and, at rung B, PF_lev|p and P_rho_f|p for p in a, b (P_rho_f = P_env|p x v1_ml / V_env of the fused set's columns, mL)."""
    f = cell.get("fusion") or {}
    out = {"PF0": num(nested(f, "PF0", "ml"))}
    for k in ("PF1", "PF_med", "PF_maj"):
        out[k] = num(nested(f, k, "v1_ml"))
    for p in ("a", "b"):
        blk = nested(f, "PF_lev", p)
        v1 = num(blk.get("v1_ml")) if isinstance(blk, dict) else NAN
        col = num(nested(blk, "column", "V_env_m3")) if isinstance(blk, dict) else NAN
        venv = num(scan_block(cell, p).get("V_env"))
        out[f"PF_lev@{p}"] = v1
        out[f"P_rho_f@{p}"] = venv * v1 / col if (math.isfinite(v1) and math.isfinite(col) and col > 0.0 and math.isfinite(venv)) else NAN
    return out


# ------------------------------------------------------------------------------------------------------------------------------ gates that need no truth
def gate_state(cells: dict, expected: int = EXPECTED_CELLS) -> dict:
    """G1 (identity.ok in every cell, the largest difference, leak.ok) and the code state (the blob triples of the cell files)."""
    n_ok = n_leak = 0
    worst = 0.0
    bad_id, bad_leak, blobs, dirty = [], [], {}, []
    for k in sorted(cells):
        c = cells[k]
        tag = f"{c['cell']['celltag']}/{k[0]}"
        ident = c.get("identity") or {}
        diff = ident.get("diff_ml")
        if ident.get("ok") is True:
            n_ok += 1
        else:
            bad_id.append(tag)
        if isinstance(diff, dict):
            for v in diff.values():
                worst = max(worst, abs(num(v))) if v is not None else worst
        leak = nested(c, "receipts", "leak", "ok")
        if leak is True:
            n_leak += 1
        else:
            bad_leak.append(tag)
        b = nested(c, "receipts", "code", "blobs") or {}
        blobs.setdefault(json.dumps(b, sort_keys=True), []).append(tag)
        d = nested(c, "receipts", "code", "dirty")
        if d:
            dirty.append(tag)
    ordered = sorted(blobs.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    return dict(n_cells=len(cells), expected=expected, identity_ok=n_ok, identity_not_ok=bad_id, identity_largest_abs_diff_ml=worst,
                leak_ok=n_leak, leak_not_ok=bad_leak, passed_g1=bool(n_ok == len(cells) and n_leak == len(cells) and len(cells) > 0),
                blob_sets=[dict(blobs=json.loads(k), n_cells=len(v), cells=(v if len(v) <= 14 else v[:14] + ["..."])) for k, v in ordered],
                code_state_single=bool(len(blobs) == 1), n_dirty=len(dirty), dirty_cells=dirty[:14])


# ------------------------------------------------------------------------------------------------------------------------------ MAIN's rows and stage 2a's table
class Rows:
    """MAIN's item rows (the file with the truth column).  `items` = stage 1's `Items`; `info` = per cell the keys of MAIN's rows; `true` = true volume per cell (mL), kept apart so that a probe can replace it."""

    def __init__(self, rows: list):
        self.items = X.Items(rows)
        self.info = {}
        self.env = {}
        for r in rows:
            key = (r["scene"], r["sensor"], r["masks"], r["rung"])
            self.info.setdefault(key, {c: r.get(c, "") for c in ("scene", "gt_id", "item_id", "category", "object", "sensor", "masks", "rung", "celltag")})
            if r["arm"] == "plane|stock":
                self.env[key] = dict(v_env=num(r.get("v_env")), hidden_ml=num(r.get("hidden_ml")))
        self.truth = {k: m["true"] for k, m in self.items.meta.items()}

    def meta(self, key) -> dict:
        return self.items.meta[key]

    def arm_ml(self, arm: str, key) -> float:
        return self.items.vol.get(key + (arm,), NAN)


def read_csv_rows(path) -> list:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def load_r2a(path, capture: str = "T0") -> dict:
    """Stage 2a's item table as arrays: category, group (sensor|rung|masks), T3_mm, sd_top_med_mm, and the keys; only the rows of `capture` when the column exists."""
    rows = read_csv_rows(path)
    if rows and "capture" in rows[0]:
        rows = [r for r in rows if r["capture"] == capture]
    key = [(r["scene"], r["sensor"], r["masks"], r["rung"]) for r in rows]
    if len(set(key)) != len(key):
        raise ValueError("r2a items: a (scene, sensor, masks, rung) twice")
    return dict(key=key, cat=np.array([r["category"] for r in rows], dtype=str), group=np.array([ctx_group(r["sensor"], r["rung"], r["masks"]) for r in rows], dtype=str),
                t3=np.array([num(r["T3_mm"]) for r in rows], float), sd=np.array([num(r["sd_top_med_mm"]) for r in rows], float))


# ------------------------------------------------------------------------------------------------------------------------------ contexts
class Ctx:
    """The rows of one context: the cells that have a file, sensor then scene; arrays of the keys, the category, the group and the scan side (truth-free)."""

    def __init__(self, name: str, masks: str, rung: str, cells: dict, rows: Rows):
        self.name, self.masks, self.rung = name, masks, rung
        self.keys = [(sc, s, masks, rung) for s in SENSORS for sc in sorted(k[0] for k in cells if k[1:] == (s, masks, rung))]
        for k in self.keys:
            if k not in rows.items.meta:
                raise ValueError(f"cell {k} has no row of MAIN")
        self.cells = [cells[k] for k in self.keys]
        self.scene = np.array([k[0] for k in self.keys], dtype=str)
        self.sensor = np.array([k[1] for k in self.keys], dtype=str)
        self.cat = np.array([rows.meta(k)["category"] for k in self.keys], dtype=str)
        self.group = np.array([ctx_group(k[1], rung, masks) for k in self.keys], dtype=str)
        carve = [rows.arm_ml("carve|stock", k) for k in self.keys]
        self.carve_m3 = np.array([c / ML if math.isfinite(c) else rows.meta(k)["v_carve"] / ML for c, k in zip(carve, self.keys)], float)
        self.scan_V = {p: np.array([num(scan_block(c, p).get("V_env")) for c in self.cells], float) for p in PAIRS}
        self.scan_A = {p: np.array([num(scan_block(c, p).get("A")) for c in self.cells], float) for p in PAIRS}
        self.n_views = np.array([len(usable(c)) for c in self.cells], int)

    def true(self, truth: dict) -> np.ndarray:
        return np.array([truth[k] for k in self.keys], float)


def make_contexts(cells: dict, rows: Rows) -> dict:
    return {n: Ctx(n, m, r, cells, rows) for n, m, r in CONTEXTS}


def read_oracle(ctxs: dict) -> dict:
    """The true shape's envelopes: {context: {pair: [Envelope per row]}} and the sensitivity ones {context: {key: [Envelope]}} (the only read of `oracle_true`)."""
    out = {}
    for n, ctx in ctxs.items():
        out[n] = {p: [oracle_env(c, p) for c in ctx.cells] for p in PAIRS}
        out[n]["sens"] = {k: [oracle_env(c, "a", k) for c in ctx.cells] for k in SENS_KEYS}
    return out


def venv_array(envs) -> np.ndarray:
    return np.array([e.V_env for e in envs], float)


# ------------------------------------------------------------------------------------------------------------------------------ the constants fitted leave-one-category-out
def fold_constants(ctxs: dict, oracle: dict, truth: dict, r2a: dict) -> dict:
    """R3, R4: the pair map (from the unrepaired PO_rho of C1), delta per (category, group), kappa and the repaired kappa per context, pair and (category, sensor).  The held-out category's own
    truth (true volumes, T3_mm, sd_top_med_mm) is never read for its own constants (`choose_pair`, `loco_kappa`, `loco_delta` mask it)."""
    c1 = ctxs["C1"]
    true1 = c1.true(truth)
    po = {p: c1.scan_V[p] * true1 / venv_array(oracle["C1"][p]) for p in M.ADMISSIBLE_PAIRS}
    pairmap, po_scores = {}, {}
    for c in sorted(set(c1.cat.tolist())):
        p, sc = M.choose_pair(po, true1, c1.cat, c1.sensor, c)
        if p is None:
            raise ValueError(f"no finite PO_rho score for the pair choice of category {c}")
        pairmap[c], po_scores[c] = p, sc
    delta = M.delta_table(r2a["t3"], r2a["sd"], r2a["cat"], r2a["group"])
    kappa, kappa_d = {}, {}
    for name, ctx in ctxs.items():
        tr = ctx.true(truth) / ML                                                     # m^3: kappa = true volume / V_env(P) is dimensionless
        kappa[name], kappa_d[name] = {}, {}
        for p in PAIRS:
            V, A = ctx.scan_V[p], ctx.scan_A[p]
            kappa[name][p] = M.kappa_table(tr, V, ctx.cat, ctx.sensor)
            kd = {}
            for c in sorted(set(ctx.cat.tolist())):
                d_row = np.array([delta.get((c, g), NAN) for g in ctx.group], float)
                for s, k in M.loco_kappa(tr, M.repair_venv(V, A, d_row), ctx.cat, ctx.sensor, c).items():
                    kd[(c, s)] = k
            kappa_d[name][p] = kd
    return dict(pairmap=pairmap, po_scores=po_scores, delta=delta, kappa=kappa, kappa_d=kappa_d)


# ------------------------------------------------------------------------------------------------------------------------------ the arm table
def compose(ctxs: dict, consts: dict, truth: dict, oracle: dict, rows: Rows) -> dict:
    """Every arm of every context in mL: {context: {arm: array over the rows}}.  Names: `<arm>@<pair>` at a fixed pair, `<arm>` at p*(category), PF*, sensitivity arms, `ref:*` (MAIN's rows)."""
    out = {}
    for name, ctx in ctxs.items():
        n = len(ctx.keys)
        tr_ml = ctx.true(truth)
        arms, per = {}, {}
        for p in PAIRS:
            acc = {k: np.full(n, NAN) for k in ("P_env", "P_rho0", "P_rho", "P_ext", "P_ext3", "PB075", "P_env_d", "P_rho_d", "PB075_d", "P_ext_d")}
            for i, cell in enumerate(ctx.cells):
                d = consts["delta"].get((str(ctx.cat[i]), str(ctx.group[i])), NAN)
                a = pair_arms(cell, p, ctx.carve_m3[i], d)
                for k in acc:
                    acc[k][i] = a.get(k, NAN)
            rho_t = np.array([M.rho_true(t / ML, e) for t, e in zip(tr_ml, oracle[name][p])], float)
            q = dict(acc)
            q["PO_rho"] = np.array([M.po_rho(v, r) for v, r in zip(acc["P_env"], rho_t)], float)
            q["PO_rho_d"] = np.array([M.po_rho(v, r) for v, r in zip(acc["P_env_d"], rho_t)], float)
            q["P_envk"] = M.apply_kappa(acc["P_env"], ctx.cat, ctx.sensor, consts["kappa"][name][p])
            q["P_envk_d"] = M.apply_kappa(acc["P_env_d"], ctx.cat, ctx.sensor, consts["kappa_d"][name][p])
            per[p] = q
            for k in ALL_PAIR_ARMS:
                arms[f"{k}@{p}"] = q[k] * ML
        pidx = np.array([PAIRS.index(consts["pairmap"][str(c)]) for c in ctx.cat], int)
        for k in ALL_PAIR_ARMS:
            arms[k] = np.stack([per[p][k] for p in PAIRS])[pidx, np.arange(n)] * ML
        fus = [fusion_arms(c) for c in ctx.cells]
        for k in FUSION_FREE + ("PF_lev@a", "PF_lev@b", "P_rho_f@a", "P_rho_f@b"):
            arms[k] = np.array([f.get(k, NAN) for f in fus], float)
        for k in ("PF_lev", "P_rho_f"):
            arms[k] = np.stack([arms[f"{k}@{p}"] for p in ("a", "b")])[np.array([("a", "b").index(consts["pairmap"][str(c)]) for c in ctx.cat], int), np.arange(n)]
        for key in SENS_KEYS:
            sv = np.full(n, NAN)
            prho = np.full(n, NAN)
            for i, cell in enumerate(ctx.cells):
                a = pair_arms(cell, "a", None, None, sens=key)
                prho[i], sv[i] = a.get("P_rho", NAN), a.get("P_env", NAN)
            rho_t = np.array([M.rho_true(t / ML, e) for t, e in zip(tr_ml, oracle[name]["sens"][key])], float)
            arms[f"P_rho@a:c{key}mm"] = prho * ML
            arms[f"PO_rho@a:c{key}mm"] = np.array([M.po_rho(v, r) for v, r in zip(sv, rho_t)], float) * ML
        arms["P_rho@a:nearest"] =np.array([pair_arms(c, "a", None, None, lev="nearest").get("P_rho", NAN) for c in ctx.cells], float) * ML
        for ref, src in REF_ARMS:
            vals = np.array([rows.arm_ml(src, k) for k in ctx.keys], float)
            if np.isfinite(vals).any():                                                # an arm of MAIN's rows with a gap is listed as missing in T0 (R2); one with no row at all is not listed
                arms[ref] = vals
        out[name] = arms
    return out


# ------------------------------------------------------------------------------------------------------------------------------ scoring
def score_context(ctx: Ctx, arms: dict, true_ml: np.ndarray, B: int) -> dict:
    """Stage 1's Scorer on the rows of a context: summaries of every complete arm, paired differences of every arm against the four references and the step pairs (R2)."""
    sc = X.Scorer(ctx.sensor, ctx.cat, true_ml, B)
    present, missing, undefined = [], {}, []
    for k, v in arms.items():
        fin = np.isfinite(v)
        if fin.all():
            sc.add(k, v)
            present.append(k)
        elif not fin.any():
            undefined.append(k)
        else:
            missing[k] = int((~fin).sum())
    S = {k: sc.summary(k) for k in present}
    D = {}
    refs = [r for r in REFS4 if r in sc.vols]
    for k in present:
        for r in refs:
            if r != k:
                D[(k, r)] = sc.delta(k, r)
    for a, b in STEPS:
        if a in sc.vols and b in sc.vols:
            D[(a, b)] = sc.delta(a, b)
    return dict(S=S, D=D, present=present, missing=missing, undefined=undefined, scorer=sc)


# ------------------------------------------------------------------------------------------------------------------------------ the gates that need truth
def gate_blend_form(rows: Rows, tol_ml: float = 1.0e-6) -> dict:
    """R6: `blend_volumes` of MAIN's plane|stock and carve|stock volumes equals MAIN's blend|w0.75 on every row."""
    worst, n = 0.0, 0
    for key in sorted(rows.items.meta):
        pl, ca, bl = (rows.arm_ml(a, key) for a in ("plane|stock", "carve|stock", "blend|w0.75"))
        if not all(math.isfinite(v) for v in (pl, ca, bl)):
            continue
        mine = float(M.blend_volumes(pl / ML, ca / ML, W_BLEND)) * ML
        worst, n = max(worst, abs(mine - bl)), n + 1
    return dict(gate="blend form: blend_volumes(plane|stock, carve|stock, 0.75) = blend|w0.75", n_rows=n, max_abs_diff_ml=worst, tol_ml=tol_ml, passed=bool(n > 0 and worst <= tol_ml))


def gate_g3(rows: Rows, scenes: list, doc_text: str, B: int) -> dict:
    """G3 by the route of stage 1's gate3 (table 3.3 of docs/S3D_EASY.md against the reference lines scored from MAIN's rows); the q2 half of gate3 is not run (empty q2 rows)."""
    g = X.gate3(rows.items, None, [], doc_text, SimpleNamespace(scene=list(scenes)), B)
    t = g["table_3_3"]
    return dict(gate="3 the reference arms of MAIN's rows reproduce table 3.3 of docs/S3D_EASY.md", rows_compared=t["rows_compared"], rows_not_computed=t["rows_not_computed"], point_values_compared=t["point_values_compared"],
                point_values_mismatching=t["point_values_mismatching"], interval_values_compared=t["interval_values_compared"], interval_values_mismatching=t["interval_values_mismatching"],
                passed=bool(t["point_values_mismatching"] == 0 and t["rows_compared"] > 0), mismatching_rows=[d["label"] for d in g["detail"] if not d["point_ok"] or not d["interval_ok"]])


def fixed_free_arms(arms_by_ctx: dict) -> dict:
    """The arms gate G4 (i) says cannot depend on the truth: P_env, P_rho0, P_rho, P_ext, P_ext3, PB075 at every fixed pair, the fusion arms, the sensitivity P_rho arms."""
    names = [f"{k}@{p}" for p in PAIRS for k in FREE_ARMS] + list(FUSION_FREE) + ["PF_lev@a", "PF_lev@b", "P_rho_f@a", "P_rho_f@b", "P_rho@a:c1.5mm", "P_rho@a:c3mm", "P_rho@a:nearest"]
    return {(c, k): a[k] for c, a in arms_by_ctx.items() for k in names if k in a}


def noise_truth(truth: dict, seed: int = 20261206) -> dict:
    rng = np.random.default_rng(seed)
    return {k: float(rng.uniform(5.0, 500.0)) for k in sorted(truth)}


def gate_g4_i(ctxs, cells_oracle, rows, r2a, arms_by_ctx, seed: int = 20261206) -> dict:
    """G4 (i): the true volumes (and stage 2a's columns) replaced by seeded noise leave every fixed-pair arm that is not PO, kappa-fitted or repaired, and every fusion arm, bit for bit unchanged;
    the probe has teeth: the PO, kappa and repaired arms did change."""
    nt = noise_truth(rows.truth, seed)
    rng = np.random.default_rng(seed + 1)
    r2 = dict(r2a, t3=rng.uniform(-2.0, 5.0, len(r2a["t3"])), sd=rng.uniform(-3.0, 3.0, len(r2a["sd"])))
    consts = fold_constants(ctxs, cells_oracle, nt, r2)
    other = compose(ctxs, consts, nt, cells_oracle, rows)
    a, b = fixed_free_arms(arms_by_ctx), fixed_free_arms(other)
    changed = [f"{k[0]}:{k[1]}" for k in a if a[k].tobytes() != b[k].tobytes()]
    teeth = {k: bool(not np.array_equal(arms_by_ctx["C1"][k], other["C1"][k], equal_nan=True)) for k in ("PO_rho", "P_envk", "P_rho_d", "PO_rho_d", "P_envk_d")}
    return dict(gate="4 (i) noise in place of the truth leaves every non-PO, non-kappa, non-repaired arm unchanged to the last bit", n_arms_compared=len(a), n_unchanged=len(a) - len(changed), changed=changed,
                teeth_arms_changed_in_C1=teeth, passed=bool(len(a) > 0 and not changed and all(teeth.values())))


def gate_g4_ii(ctxs, oracle, truth, r2a, base: dict) -> dict:
    """G4 (ii): for every category in turn its truth (true volumes, T3_mm, sd_top_med_mm) is replaced by planted garbage (two plants); its own kappa (all pairs, both forms, all contexts), delta and chosen pair do
    not move; the constants of other categories do (the probe sees the planted effect)."""
    cats = sorted(set(ctxs["C1"].cat.tolist()))
    own_moved, seen_k, seen_d, seen_p = [], 0, 0, 0
    for c in cats:
        for fac, dt3, dsd in ((3.0, 7.0, -5.0), (1.0 / 3.0, -4.0, 6.0)):
            tr = dict(truth)
            for ctx in ctxs.values():
                for k, cc in zip(ctx.keys, ctx.cat):
                    if cc == c:
                        tr[k] = truth[k] * fac
            m = r2a["cat"] == c
            r2 = dict(r2a, t3=np.where(m, r2a["t3"] + dt3, r2a["t3"]), sd=np.where(m, r2a["sd"] + dsd, r2a["sd"]))
            new = fold_constants(ctxs, oracle, tr, r2)
            if new["pairmap"][c] != base["pairmap"][c]:
                own_moved.append(f"pair:{c}")
            for g in sorted({g for (cc, g) in base["delta"] if cc == c}):
                a, b = base["delta"][(c, g)], new["delta"][(c, g)]
                if not (a == b or (math.isnan(a) and math.isnan(b))):
                    own_moved.append(f"delta:{c}:{g}")
            for form in ("kappa", "kappa_d"):
                for ctx in ctxs:
                    for p in PAIRS:
                        for key in sorted(k for k in base[form][ctx][p] if k[0] == c):
                            a, b = base[form][ctx][p][key], new[form][ctx][p][key]
                            if not (a == b or (math.isnan(a) and math.isnan(b))):
                                own_moved.append(f"{form}:{ctx}:{p}:{key}")
            seen_p += sum(1 for k in cats if k != c and new["pairmap"][k] != base["pairmap"][k])
            seen_d += sum(1 for (cc, g), v in base["delta"].items() if cc != c and new["delta"][(cc, g)] != v and not (math.isnan(v) and math.isnan(new["delta"][(cc, g)])))
            seen_k += sum(1 for form in ("kappa", "kappa_d") for ctx in ctxs for p in PAIRS for key, v in base[form][ctx][p].items() if key[0] != c and new[form][ctx][p][key] != v)
    return dict(gate="4 (ii) replacing a category's truth leaves its own kappa, delta and chosen pair unchanged", n_categories=len(cats), n_plants=2 * len(cats), own_constants_moved=own_moved,
                other_kappa_moved=seen_k, other_delta_moved=seen_d, other_pairs_moved=seen_p, passed=bool(not own_moved and seen_k > 0 and seen_d > 0))


# ------------------------------------------------------------------------------------------------------------------------------ records and formatting
class Rec:
    """Every number of the tables in long form (cells.csv)."""
    COLS = ("table", "context", "arm", "statistic", "sensor", "value", "lo", "hi", "ref", "word", "note")

    def __init__(self):
        self.rows = []

    def put(self, table, ctx, arm, stat, value, sensor="", lo=None, hi=None, ref="", wd="", note=""):
        self.rows.append(dict(table=table, context=ctx, arm=arm, statistic=stat, sensor=sensor, value=value, lo=lo, hi=hi, ref=ref, word=wd, note=note))
        return value


def f1(x, nd=1):
    return X.f1(x, nd)


def f2(x):
    return X.f1(x, 2)


def dump_scores(rec: Rec, ctx: str, res: dict):
    """Every summary and paired difference of a context into the long form."""
    for k in res["present"]:
        s = res["S"][k]
        for sn in SENSORS:
            rec.put("score", ctx, k, "n", s[f"n_{sn}"], sn)
            rec.put("score", ctx, k, "median_ape_pct", s[f"median_{sn}"], sn, s[f"lo_{sn}"], s[f"hi_{sn}"])
            rec.put("score", ctx, k, "signed_median_pct", s[f"signed_{sn}"], sn)
            rec.put("score", ctx, k, "p90_ape_pct", s[f"p90_{sn}"], sn)
        rec.put("score", ctx, k, "score_pct", s["score"], "", s["score_lo"], s["score_hi"])
    for (k, r), (d, lo, hi) in sorted(res["D"].items()):
        rec.put("paired", ctx, k, "score_difference_points", d, "", lo, hi, ref=r, wd=word(lo, hi))


def md_diff(res: dict, k: str, r: str) -> str:
    d = res["D"].get((k, r))
    if d is None:
        return "-"
    return f"{X.fci(*d)} {word(d[1], d[2])}"


LADDER_HEADER = ["arm", "n ip / v3b", "median ip [95 %]", "median v3b [95 %]", "score [95 %]", "signed ip / v3b", "minus blend [95 %]", "minus plane closing [95 %]", "minus S_ext [95 %]", "minus S_fuse [95 %]"]


def md_arm_row(res: dict, k: str, label: str, extra=()) -> list:
    if k not in res["S"]:
        why = f"not scored: {res['missing'][k]} rows without a value" if k in res["missing"] else "not defined in this context"
        return [label] + [why] + ["-"] * (len(LADDER_HEADER) - 2) + list(extra)
    s = res["S"][k]
    return ([label, f"{s['n_ip']} / {s['n_v3b']}", X.fci(s["median_ip"], s["lo_ip"], s["hi_ip"]), X.fci(s["median_v3b"], s["lo_v3b"], s["hi_v3b"]), X.fci(s["score"], s["score_lo"], s["score_hi"]),
             f"{f1(s['signed_ip'])} / {f1(s['signed_v3b'])}"] + [md_diff(res, k, r) for r in REFS4] + list(extra))


def arm_label(k: str) -> str:
    return LABEL.get(k, k)


def md_ladder(ctx: str, res: dict, expect: dict | None) -> str:
    refs = [k for k, _ in REF_ARMS if k in res["S"]]
    rows = []
    for k in refs + list(LADDER) + list(LADDER_D):
        extra = []
        if expect is not None:
            e = expect.get(k)
            if e is None:
                extra = ["", ""]
            elif e == "close":
                extra = ["close to P_rho (within 1.0 point)", inside_close(res["S"][k]["score"], res["S"]["P_rho"]["score"]) if k in res["S"] and "P_rho" in res["S"] else ""]
            else:
                extra = [f"{f1(e[0])} to {f1(e[1])}", inside(res["S"][k]["score"], e) if k in res["S"] else ""]
        rows.append(md_arm_row(res, k, arm_label(k), extra))
    head = LADDER_HEADER + (["declared", "inside / outside"] if expect is not None else [])
    return X.md_table(head, rows)


def md_steps(res: dict, steps=STEPS, keep=None) -> str:
    rows = []
    for a, b in steps:
        if keep is not None and (a, b) not in keep:
            continue
        d = res["D"].get((a, b))
        if d is None:
            rows.append([f"{arm_label(a)} minus {arm_label(b)}", "-", "not both arms scored in this context"])
        else:
            rows.append([f"{arm_label(a)} minus {arm_label(b)}", f"{X.fci(*d)}", word(d[1], d[2])])
    return X.md_table(["step pair (score difference, points)", "difference [95 %]", "word"], rows)


# ------------------------------------------------------------------------------------------------------------------------------ tables T0 to T9
def expected_keys(scenes) -> list:
    out = []
    for sc in sorted(scenes):
        for s in SENSORS:
            out += [(sc, s, "gt", "B"), (sc, s, "gt", "NP"), (sc, s, "sam", "B")]
    return out


def spread(vals):
    v = np.array([x for x in vals if math.isfinite(x)], float)
    return (float(np.median(v)), float(v.min()), float(v.max())) if len(v) else (NAN, NAN, NAN)


def md_t0(rec: Rec, st: dict, ctxs: dict, results: dict, consts: dict, cells: dict, missing_cells: list, B: int) -> str:
    L = ["### T0 receipts", ""]
    nv = np.array([len(usable(c)) for c in cells.values()], int)
    below = sorted(f"{c['cell']['celltag']}/{k[0]}" for k, c in cells.items() if len(usable(c)) < M.MIN_VIEWS)
    secs = [num(nested(c, "clock", "seconds", "total")) for c in cells.values()]
    ver = nested(next(iter(cells.values())), "receipts", "versions") if cells else {}
    facts = [("cell files found", f"{rec.put('T0', '', '', 'cells_found', st['n_cells'])} of {st['expected']} expected"),
             ("cells expected and not found", f"{rec.put('T0', '', '', 'cells_missing', len(missing_cells))}" + (": " + ", ".join(f"{k[1]}/{k[2]}/{k[3]}/{k[0]}" for k in missing_cells) if missing_cells else "")),
             ("items (rows) per context, ip / v3b", "; ".join(f"{n}: {int((c.sensor == 'ip').sum())} / {int((c.sensor == 'v3b').sum())} in {len(set(c.cat.tolist()))} categories" for n, c in ctxs.items())),
             ("usable views, all cells (a view without an `error` key)", f"{rec.put('T0', '', '', 'usable_views_total', int(nv.sum()))}; per cell min {int(nv.min())}, median {f1(float(np.median(nv)))}, max {int(nv.max())}"),
             ("cells below the view minimum (MIN_VIEWS = 3)", f"{rec.put('T0', '', '', 'cells_below_min_views', len(below))}" + (": " + ", ".join(below) if below else "")),
             ("identity.ok (S_raw, S_ext, S_fuse against MAIN's committed rows within 1e-6 mL)", f"{rec.put('T0', '', '', 'identity_ok', st['identity_ok'])} of {st['n_cells']}"),
             ("largest identity difference, mL", f"{rec.put('T0', '', '', 'identity_largest_abs_diff_ml', st['identity_largest_abs_diff_ml']):.3e}"),
             ("leak flags (receipts.leak.ok)", f"{rec.put('T0', '', '', 'leak_ok', st['leak_ok'])} of {st['n_cells']} ok"),
             ("code blob sets (receipts.code.blobs: git blob hashes of the three code files the run loaded)", "; ".join(f"{b['n_cells']} cells: " + ", ".join(f"{k}={v[:12]}" for k, v in sorted(b["blobs"].items())) for b in st["blob_sets"])),
             ("cell files whose receipts.code.dirty is not empty (the code files had uncommitted changes when the cell was written)", f"{rec.put('T0', '', '', 'cells_with_dirty_code', st['n_dirty'])}"),
             ("seconds of the run (sum of clock.seconds.total over the cell files; median per cell)", f"{rec.put('T0', '', '', 'run_seconds_sum', float(np.nansum(secs))):.0f}; {f1(med(secs))}"),
             ("libraries of the run", ", ".join(f"{k} {v}" for k, v in sorted((ver or {}).items()))),
             ("bootstrap", f"{B} resamples over categories, seed {X.SEED} (stage 1's Boot); fitted constants (kappa, delta, p*) are fitted once per held-out category and NOT refitted inside a resample (R4)")]
    L.append(X.md_table(["receipt", "value"], [[a, b] for a, b in facts]))
    L += ["", "Arms without a value (R2: stage 1's Scorer refuses a non-finite volume, so an arm with a missing row is not scored in that context; an arm that is empty in every row is not defined there):", ""]
    rows = []
    for n in ctxs:
        res = results[n]
        rows.append([n, rec.put("T0", n, "", "arms_scored", len(res["present"])), ", ".join(f"{k} ({v} rows)" for k, v in sorted(res["missing"].items())) or "none", ", ".join(sorted(res["undefined"])) or "none"])
    L.append(X.md_table(["context", "arms scored", "arms with missing rows", "arms not defined (empty in every row)"], rows))
    L += ["", "delta table (A3.1; mm; `loco_delta` of T3_mm - sd_top_med_mm of stage 2a, capture T0; median and range over the held-out categories, per sensor, rung and mask source):", ""]
    groups = sorted({g for (_, g) in consts["delta"]})
    rows = []
    for g in groups:
        vals = [v * 1e3 for (c, gg), v in consts["delta"].items() if gg == g]
        m_, lo, hi = spread(vals)
        rows.append([g.replace("|", " / "), len(vals), f"{rec.put('T0', g, 'delta', 'median_mm', m_):.2f}", f"{rec.put('T0', g, 'delta', 'min_mm', lo):.2f}", f"{rec.put('T0', g, 'delta', 'max_mm', hi):.2f}"])
    L.append(X.md_table(["group (sensor / rung / mask source)", "held-out categories", "median mm", "min mm", "max mm"], rows))
    L += ["", "kappa table (dimensionless; `loco_kappa`: median over the items of the other categories of true volume / P_env|p, per context and sensor; kappa_d on the repaired envelope of the fold; pairs a and b; median and range over the held-out categories):", ""]
    rows = []
    for n in ctxs:
        for s in SENSORS:
            for p in M.ADMISSIBLE_PAIRS:
                k1 = spread([v for (c, ss), v in consts["kappa"][n][p].items() if ss == s])
                k2 = spread([v for (c, ss), v in consts["kappa_d"][n][p].items() if ss == s])
                rows.append([n, s, p] + [f"{rec.put('T0', n, f'kappa@{p}', stat, val, s):.3f}" for stat, val in zip(("median", "min", "max"), k1)] + [f"{rec.put('T0', n, f'kappa_d@{p}', stat, val, s):.3f}" for stat, val in zip(("median", "min", "max"), k2)])
    L.append(X.md_table(["context", "sensor", "pair", "kappa median", "min", "max", "kappa_d median", "min", "max"], rows))
    return "\n".join(L)


def md_t1(rec: Rec, res: dict, consts: dict, ctx: Ctx) -> str:
    L = ["### T1 operator choice (C1: gt masks, rung B, all items of both sensors; PO_rho and P_rho at every FIXED pair)", ""]
    rows = []
    for p in PAIRS:
        r = [p, M.PAIR_NAME[p], "yes" if p in M.ADMISSIBLE_PAIRS else "no"]
        for k in ("PO_rho", "P_rho"):
            s = res["S"].get(f"{k}@{p}")
            r += ["-", "-", "-"] if s is None else [f1(s["median_ip"]), f1(s["median_v3b"]), X.fci(s["score"], s["score_lo"], s["score_hi"])]
        rows.append(r)
    L.append(X.md_table(["pair", "operator", "admissible", "PO_rho median ip", "median v3b", "PO_rho score [95 %]", "P_rho median ip", "median v3b", "P_rho score [95 %]"], rows))
    ch = consts["pairmap"]
    n_a = rec.put("T1", "C1", "p*", "n_categories_chose_a", sum(1 for v in ch.values() if v == "a"))
    n_b = rec.put("T1", "C1", "p*", "n_categories_chose_b", sum(1 for v in ch.values() if v == "b"))
    L += ["", f"Held-out categories that chose pair a: {n_a}; pair b: {n_b} (of {len(ch)}; `choose_pair`, admissible pairs {', '.join(M.ADMISSIBLE_PAIRS)}, 0.3-point rule, PO_rho of the other categories, gt masks, rung B, score = the larger of the two sensors' medians).", ""]
    s = res["S"].get("PO_rho")
    if s is not None:
        L.append(f"PO_rho at the chosen pairs (C1): median ip {f1(s['median_ip'])}, median v3b {f1(s['median_v3b'])}, score {X.fci(s['score'], s['score_lo'], s['score_hi'])}.")
        L.append("")
    rows = []
    for c in sorted(ch):
        sc = consts["po_scores"][c]
        rows.append([c, int(np.sum(ctx.cat == c) // max(1, len(SENSORS))), ch[c]] + [f"{rec.put('T1', 'C1', c, f'po_score_other_categories@{p}', sc.get(p, NAN)):.2f}" for p in M.ADMISSIBLE_PAIRS])
    L.append(X.md_table(["held-out category", "items per sensor", "chosen pair"] + [f"PO_rho score of the other categories, pair {p}" for p in M.ADMISSIBLE_PAIRS], rows))
    return "\n".join(L)


def md_levelling(rec: Rec, ctx: Ctx, arms: dict, true: np.ndarray, tilt, tilt_cols) -> str:
    """T5 (C1): per category the angle removed by LEV (`largest.angle_deg`), the share of views without a resting facet (`largest.level.levelled` false), P_rho against P_rho0 (median APE, both sensors pooled)."""
    L = ["### T5 levelling (C1: gt masks, rung B; operator pair p* of the category; views = the usable views of the category's cells, both sensors)", ""]
    ape = lambda k: 100.0 * np.abs(arms[k] - true) / true
    a0, a1 = ape("P_rho0"), ape("P_rho")
    rows = []
    for c in sorted(set(ctx.cat.tolist())):
        idx = [i for i in range(len(ctx.keys)) if ctx.cat[i] == c]
        angles, nolev, nviews = [], 0, 0
        for i in idx:
            for _, v in usable(ctx.cells[i]):
                b = v.get("largest") or {}
                angles.append(num(b.get("angle_deg")))
                nviews += 1
                nolev += 0 if nested(b, "level", "levelled") is True else 1
        r = [c, len(idx), nviews, f"{rec.put('T5', 'C1', c, 'median_angle_removed_deg', med(angles)):.1f}", f"{rec.put('T5', 'C1', c, 'share_views_without_resting_facet', nolev / max(1, nviews)):.2f}",
             f"{rec.put('T5', 'C1', c, 'median_ape_P_rho0_pct', med(a0[idx])):.1f}", f"{rec.put('T5', 'C1', c, 'median_ape_P_rho_pct', med(a1[idx])):.1f}"]
        if tilt_cols:
            tr = tilt.get(c, {}) if tilt else {}
            r += [tr.get(col, "-") for col in tilt_cols]
        rows.append(r)
    head = ["category", "rows", "views", "median angle removed by LEV, deg", "share of views without a resting facet", "P_rho0 median APE, %", "P_rho median APE, %"]
    L.append(X.md_table(head + [f"MAIN tilt table: {c}" for c in (tilt_cols or [])], rows))
    if not tilt_cols:
        L += ["", "MAIN's tilt table (results/s3dfit/ceil/by_category.csv at the branch worktree-state-of-work-and-fixes) is not shown: see the status file."]
    return "\n".join(L)


def md_ratios(rec: Rec, ctxs: dict, arms_by_ctx: dict, consts: dict, oracle: dict, rows: Rows) -> str:
    """T6: rho_true by category; SAM's levelled ratio over rho_true; the pipeline's implied ratio (plane closing / MAIN's raw envelope v_env) over rho_true; V_env(scan) / V_env(true) before and after the repair."""
    c1 = ctxs["C1"]
    n = len(c1.keys)
    pidx = [consts["pairmap"][str(c)] for c in c1.cat]
    rho_t, rho_s, implied = np.full(n, NAN), np.full(n, NAN), np.full(n, NAN)
    for i, (k, cell) in enumerate(zip(c1.keys, c1.cells)):
        p = pidx[i]
        rho_t[i] = M.rho_true(rows.truth[k] / ML, oracle["C1"][p][i])
        rho_s[i] = med([num(vblock(v, "largest", p).get("rho")) for _, v in usable(cell)])
        env = rows.env.get(k, {}).get("v_env", NAN)
        implied[i] = rows.meta(k)["v_plane"] / env if math.isfinite(env) and env > 0 else NAN
    L = ["### T6 ratios", "", "T6a per category (C1: gt masks, rung B; pair p* of the category; per sensor the median over the category's items; rho_true = true volume / V_env(true shape; p*); SAM levelled ratio = the median over views of `largest.stats[p*].rho`; implied ratio = plane closing volume / `v_env` of MAIN's plane|stock row)", ""]
    out = []
    names = ("rho_true", "sam_levelled_ratio_over_rho_true", "pipeline_implied_ratio", "implied_ratio_over_rho_true")
    arrs = (rho_t, rho_s / rho_t, implied, implied / rho_t)
    for c in sorted(set(c1.cat.tolist())):
        r = [c, int(np.sum(c1.cat == c) // len(SENSORS))]
        for nm, arr in zip(names, arrs):
            for s in SENSORS:
                r.append(f"{rec.put('T6a', 'C1', c, nm, med(arr[(c1.cat == c) & (c1.sensor == s)]), s):.3f}")
        out.append(r)
    head = ["category", "items per sensor"] + [f"{lab} {s}" for lab in ("rho_true", "SAM levelled / rho_true", "implied ratio", "implied / rho_true") for s in SENSORS]
    L.append(X.md_table(head, out))
    L += ["", "T6b V_env(scan) / V_env(true shape) at the pair p* of the category, median over the rows of a context and sensor, before the repair (P_env) and after it (P_env_d, A3.1):", ""]
    rows_ = []
    for name, ctx in ctxs.items():
        arms = arms_by_ctx[name]
        oenv = np.array([oracle[name][consts["pairmap"][str(c)]][i].V_env for i, c in enumerate(ctx.cat)], float) * ML
        for s in SENSORS:
            m = ctx.sensor == s
            b = med((arms["P_env"] / oenv)[m])
            a = med((arms["P_env_d"] / oenv)[m])
            rows_.append([name, ctx.rung, ctx.masks, s, int(m.sum()), f"{rec.put('T6b', name, 'P_env', 'median_ratio_to_true_shape', b, s):.3f}", f"{rec.put('T6b', name, 'P_env_d', 'median_ratio_to_true_shape', a, s):.3f}"])
    L.append(X.md_table(["context", "rung", "mask source", "sensor", "rows", "V_env(scan) / V_env(true), before", "after the repair"], rows_))
    return "\n".join(L)


def md_fusion(rec: Rec, name: str, ctx: Ctx, res: dict, arms: dict) -> str:
    L = [f"### T7 fusion, {CTX_TEXT[name]}", "", "PF0 = MAIN's S_fuse recomputed (raw voxel count); PF1 = the same fused set with V1; PF_med, PF_maj = median and majority rules, V1; PF_lev, P_rho_f at rung B only (pair p* of the category). P_rho is shown as the comparison arm.", ""]
    rows = [md_arm_row(res, k, arm_label(k)) for k in ("PF0", "PF1", "PF_med", "PF_maj", "PF_lev", "P_rho_f", "P_rho")]
    L.append(X.md_table(LADDER_HEADER, rows))
    L += ["", "Step pairs (score difference, points; paired on the same rows):", "", md_steps(res, keep={("PF1", "PF0"), ("PF_med", "PF1"), ("PF_maj", "PF1"), ("PF_lev", "P_rho"), ("P_rho_f", "P_rho")})]
    if "PF0" in arms and "PF1" in arms and np.isfinite(arms["PF0"]).all() and np.isfinite(arms["PF1"]).all():
        ch = 100.0 * (arms["PF1"] / arms["PF0"] - 1.0)
        pooled = rec.put("T7", name, "PF1/PF0", "median_change_pct_pooled", med(ch))
        per = [rec.put("T7", name, "PF1/PF0", "median_change_pct", med(ch[ctx.sensor == s]), s) for s in SENSORS]
        exp = "; declared: 6 to 9 % below, i.e. -9 to -6: " + inside(pooled, (-9.0, -6.0)) if name == "C1" else ""
        L += ["", f"Median over the rows of 100 x (PF1 / PF0 - 1): pooled {f1(pooled)} %, ip {f1(per[0])} %, v3b {f1(per[1])} %{exp}."]
    return "\n".join(L)


def md_sensitivity(name: str, res: dict) -> str:
    L = [f"### T8 sensitivity, {CTX_TEXT[name]}", "", "Labelled sensitivity lines; none replaces the primary arm. `@p` = fixed operator pair p for every item; `@a:c1.5mm`, `@a:c3mm` = pair a with cells of 1.5 and 3 mm (R8); `@a:nearest` = pair a, the resting facet nearest to the down direction instead of the largest.", ""]
    ks = list(SENS_ARMS) + [f"{k}@{p}" for p in M.ADMISSIBLE_PAIRS for k in ALL_PAIR_ARMS] + [f"{k}@{p}" for p in ("c", "d") for k in ("P_rho", "PO_rho")] + [f"{k}@{p}" for p in M.ADMISSIBLE_PAIRS for k in ("PF_lev", "P_rho_f")]
    L.append(X.md_table(LADDER_HEADER, [md_arm_row(res, k, k) for k in ks]))
    return "\n".join(L)


def t9_booleans(results: dict) -> dict:
    """The rules, as booleans only: (i) the score of PO_rho in C1 is below 7.0; (ii) per arm and context: score at most plane closing's, paired difference to the blend not worse, both."""
    out = {}
    s = results["C1"]["S"].get("PO_rho")
    out["PO_rho_below_7"] = None if s is None else bool(s["score"] < 7.0)
    for arm in HOLDS_ARMS:
        for ctx in ("C1", "C2"):
            res = results[ctx]
            if arm not in res["S"] or "ref:plane" not in res["S"]:
                out[f"{arm}|{ctx}"] = None
                continue
            at_most = bool(res["S"][arm]["score"] <= res["S"]["ref:plane"]["score"])
            d = res["D"].get((arm, "ref:BL"))
            not_worse = None if d is None else bool(word(d[1], d[2]) != "worse")
            out[f"{arm}|{ctx}"] = dict(score_at_most_plane=at_most, difference_to_blend_not_worse=not_worse, holds=bool(at_most and not_worse))
    return out


def md_t9(rec: Rec, results: dict) -> str:
    b = t9_booleans(results)
    L = ["### T9 the rules (booleans only; n/a = the arm is not scored in that context)", "", f"(i) the score of PO_rho in C1 is below 7.0: {b['PO_rho_below_7']}", ""]
    rows = []
    for arm in HOLDS_ARMS:
        r = [arm]
        for ctx in ("C1", "C2"):
            v = b[f"{arm}|{ctx}"]
            if v is None:
                r += ["n/a", "n/a", "n/a"]
            else:
                r += [rec.put("T9", ctx, arm, "score_at_most_plane", v["score_at_most_plane"]), rec.put("T9", ctx, arm, "difference_to_blend_not_worse", v["difference_to_blend_not_worse"]), rec.put("T9", ctx, arm, "holds", v["holds"])]
        rows.append(r)
    L.append(X.md_table(["arm", "C1 score <= plane closing", "C1 difference to blend not worse", "C1 holds", "C2 score <= plane closing", "C2 difference to blend not worse", "C2 holds"], rows))
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------------------------------ tables.md
def md_conventions(B: int) -> str:
    return "\n".join([
        "### How to read the tables", "",
        f"- Units: volumes in mL, errors in percent of the true volume, scores in percent (the larger of the two sensors' medians of the absolute percentage error), differences in percentage points; ip = iphone_v2, v3b = lidar_v3b.",
        f"- Intervals: 95 % percentile intervals of a bootstrap over categories ({B} resamples, seed {X.SEED}, stage 1's `Boot`; the same draws for every arm of a context). Constants fitted leave-one-category-out (kappa, delta, p*) are fitted once and not refitted inside a resample (R4).",
        "- A paired difference is score(arm) minus score(reference) on the same rows and the same draws; negative = the arm has the lower error. Words (R9): better = the interval is entirely below 0; worse = entirely above 0; no difference = it includes 0.",
        "- Contexts: " + "; ".join(CTX_TEXT[n] for n, _, _ in CONTEXTS) + ". One item per scene; both sensors are scored on the same scenes. Rows of a context = the cells that have a file.",
        "- An arm name without a pair suffix is the arm at p*(category of the item) (R3); `@a`..`@d` = a fixed operator pair (a TOP-BMAX, b VIS-BMAX, c VIS-MAX, d VIS-MEAN; a and b are the admissible pairs); `_d` = repaired by delta (A3.1); `ref:` arms are MAIN's rows unchanged.",
        "- Arm definitions: P_env = V_env of the scan; P_envk = kappa x P_env; P_rho0 = P_env x median over views of rho (mesh as SAM 3D rotates it); P_rho = P_env x median over views of rho (levelled, largest resting facet); PO_rho = P_env x true volume / V_env(true shape); P_ext, P_ext3 = median over views of the extent-matched volumes (D5); PB075 = log-blend of P_rho (weight 0.75) with the carve volume; PF* = fusion variants (D7).",
        "- Missing arms (R2) and the views rule are in T0.", ""])


def build_tables_md(rec, st, ctxs, results, consts, cells, missing_cells, arms_by_ctx, oracle, rows, truth, B, tilt=None, tilt_cols=None) -> str:
    L = [f"<!-- generated by pipeline/eval/par_rc_moment_score.py; B = {B}, seed {X.SEED}; every number below comes from the cell files of the run, MAIN's item rows (commit 505ec6de) and stage 2a's item table; every number is also in cells.csv -->", ""]
    if missing_cells:
        L += [f"**Cells expected and not found ({len(missing_cells)}), left out of every table:** " + ", ".join(f"{k[1]}/{k[2]}/{k[3]}/{k[0]}" for k in missing_cells), ""]
    L += [md_conventions(B), md_t0(rec, st, ctxs, results, consts, cells, missing_cells, B), "", md_t1(rec, results["C1"], consts, ctxs["C1"]), ""]
    ladder_steps = {s for s in STEPS if not s[0].startswith(("PF", "P_rho_f"))}
    for name, tab, expect in (("C1", "T2", EXPECT_C1), ("C2", "T3", None), ("C3", "T4", EXPECT_C3)):
        res = results[name]
        dump_scores(rec, name, res)
        note = "declared expectations and inside / outside (R10) in the last two columns" if expect is not None else "declared expectations are for C1 (and PO_rho 2 to 4 at C3); none shown"
        L += [f"### {tab} the ladder, {CTX_TEXT[name]} ({note})", "", md_ladder(name, res, expect), "", f"{tab} step pairs ({name}; score difference, points):", "", md_steps(res, keep=ladder_steps), ""]
    L += [md_levelling(rec, ctxs["C1"], arms_by_ctx["C1"], ctxs["C1"].true(truth), tilt, tilt_cols), "", md_ratios(rec, ctxs, arms_by_ctx, consts, oracle, rows), ""]
    for name in ("C1", "C2", "C3"):
        L += [md_fusion(rec, name, ctxs[name], results[name], arms_by_ctx[name]), ""]
    for name in ("C1", "C2", "C3"):
        L += [md_sensitivity(name, results[name]), ""]
    L += [md_t9(rec, results), ""]
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------------------------------ csv files
ITEM_FIELDS = ("scene", "gt_id", "item_id", "category", "object", "sensor", "masks", "rung", "celltag", "context", "arm", "volume_ml", "true_vol_ml", "pair", "n_views")
VIEW_FIELDS = ("celltag", "scene", "sensor", "masks", "rung", "view", "variant", "pair", "rho", "V_env_m3", "A_m2", "h99_m", "L_m", "W_m", "m", "angle_deg", "levelled", "reused", "reason", "vol_m3")
LOCO_FIELDS = ("context", "category", "sensor", "quantity", "pair", "value", "unit")


def arm_pair(name: str, chosen: str) -> str:
    if "@" in name:
        return name.split("@", 1)[1][0]
    return chosen if (name in ALL_PAIR_ARMS or name in ("PF_lev", "P_rho_f")) else ""


def items_rows(ctxs: dict, arms_by_ctx: dict, rows: Rows, consts: dict, truth: dict) -> list:
    out = []
    for name, ctx in ctxs.items():
        arms = arms_by_ctx[name]
        for i, k in enumerate(ctx.keys):
            chosen = consts["pairmap"][str(ctx.cat[i])]
            for arm in arms:
                out.append(dict(rows.info[k], context=name, arm=arm, volume_ml=float(arms[arm][i]), true_vol_ml=float(truth[k]), pair=arm_pair(arm, chosen), n_views=int(ctx.n_views[i])))
    return out


def views_rows(cells: dict) -> list:
    out = []
    for k in sorted(cells):
        cell = cells[k]
        tag = cell["cell"]["celltag"]
        for vid, v in usable(cell):
            for variant, pairs in (("raw", PAIRS), ("largest", PAIRS), ("nearest", ("a",))):
                b = v.get(variant)
                if not isinstance(b, dict):
                    continue
                lev = b.get("level") or {}
                for p in pairs:
                    s = vblock(v, variant, p)
                    if not s:
                        continue
                    out.append(dict(celltag=tag, scene=k[0], sensor=k[1], masks=k[2], rung=k[3], view=vid, variant=variant, pair=p, rho=num(s.get("rho")), V_env_m3=num(s.get("V_env")), A_m2=num(s.get("A")),
                                    h99_m=num(s.get("h99")), L_m=num(s.get("L")), W_m=num(s.get("W")), m=num(s.get("m")), angle_deg=num(b.get("angle_deg")), levelled=lev.get("levelled", ""),
                                    reused=b.get("reused", ""), reason=lev.get("reason", ""), vol_m3=num(v.get("vol_m3"))))
    return out


def loco_rows(ctxs: dict, consts: dict) -> list:
    out = []
    for name, ctx in ctxs.items():
        for form, unit in (("kappa", "ratio"), ("kappa_d", "ratio")):
            for p in PAIRS:
                for (c, s), v in sorted(consts[form][name][p].items()):
                    out.append(dict(context=name, category=c, sensor=s, quantity=form, pair=p, value=v, unit=unit))
        for s in SENSORS:
            g = ctx_group(s, ctx.rung, ctx.masks)
            for (c, gg), v in sorted(consts["delta"].items()):
                if gg == g:
                    out.append(dict(context=name, category=c, sensor=s, quantity="delta", pair="", value=v * 1e3, unit="mm"))
    for c, p in sorted(consts["pairmap"].items()):
        out.append(dict(context="C1", category=c, sensor="", quantity="chosen_pair", pair=p, value="", unit=""))
        for q, v in sorted(consts["po_scores"][c].items()):
            out.append(dict(context="C1", category=c, sensor="", quantity="po_rho_score_other_categories", pair=q, value=v, unit="percent"))
    return out


def _g(v, sig=10):
    if isinstance(v, (float, np.floating)):
        return "" if not math.isfinite(v) else f"{float(v):.{sig}g}"
    if isinstance(v, (bool, np.bool_)):
        return str(bool(v))
    return v


def write_csv_g(path, rows, cols, sig: int = 10):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([_g(r.get(c, ""), sig) for c in cols])


# ------------------------------------------------------------------------------------------------------------------------------ consistency checks (no gate; reported in gates.json)
def consistency_checks(cells: dict, rows: Rows, r2a: dict, ctxs: dict) -> dict:
    worst_rho, n_rho = 0.0, 0
    for c in cells.values():
        for _, v in usable(c):
            vol = num(v.get("vol_m3"))
            for variant in ("raw", "largest"):
                for p in PAIRS:
                    s = vblock(v, variant, p)
                    r, ve = num(s.get("rho")), num(s.get("V_env"))
                    if math.isfinite(r) and math.isfinite(ve) and ve > 0 and math.isfinite(vol):
                        worst_rho, n_rho = max(worst_rho, abs(r / (vol / ve) - 1.0)), n_rho + 1
    rel = lambda a, b: abs(a / b - 1.0) if (math.isfinite(a) and math.isfinite(b) and b != 0) else NAN
    plane = [rel(rows.arm_ml("plane|stock", k), rows.meta(k)["v_plane"]) for k in rows.items.meta]
    carve = [rel(rows.arm_ml("carve|stock", k), rows.meta(k)["v_carve"]) for k in rows.items.meta]
    tag_bad = [k for ctx in ctxs.values() for k, c in zip(ctx.keys, ctx.cells) if rows.info[k]["celltag"] != c["cell"]["celltag"]]
    keys_r2a = set(r2a["key"])
    no_r2a = sorted({f"{k[1]}/{k[2]}/{k[3]}/{k[0]}" for ctx in ctxs.values() for k in ctx.keys if k not in keys_r2a})
    cat_bad = [k for k, c in zip(r2a["key"], r2a["cat"]) if k in rows.items.meta and rows.meta(k)["category"] != c]
    return dict(rho_recorded_vs_vol_over_venv_max_rel=worst_rho, n_rho_compared=n_rho, plane_vs_v_plane_max_rel=float(np.nanmax(plane)) if plane else NAN, carve_vs_v_carve_max_rel=float(np.nanmax(carve)) if carve else NAN,
                celltag_mismatches=len(tag_bad), cells_without_r2a_row=no_r2a, r2a_category_mismatches=len(cat_bad))


# ------------------------------------------------------------------------------------------------------------------------------ the run
def git_out(*args) -> str:
    try:
        return subprocess.run(["git", *args], cwd=WT, capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception:                                                                   # noqa: BLE001
        return ""


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, sort_keys=True, default=float) + "\n")


def load_tilt(path, cols):
    if not path or not Path(path).exists():
        return None, None
    rr = read_csv_rows(path)
    cols = cols or [c for c in rr[0] if c != "category"][:4]
    return {r["category"]: {c: r[c] for c in cols} for r in rr}, cols


def run_all(cells_dir, rows_csv, r2a_csv, doc_path, out_dir, B: int = X.B_DEFAULT, tilt_csv=None, tilt_cols=None, skip_g4: bool = False) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    gates = {}
    cells, hashes, paths = load_cells(cells_dir)
    st = gate_state(cells)
    gates["G1"] = dict(passed=st["passed_g1"], identity_ok=st["identity_ok"], n_cells=st["n_cells"], identity_largest_abs_diff_ml=st["identity_largest_abs_diff_ml"], leak_ok=st["leak_ok"],
                       identity_not_ok=st["identity_not_ok"], leak_not_ok=st["leak_not_ok"])
    gates["code_state"] = dict(passed=bool(st["code_state_single"]), blob_sets=st["blob_sets"], n_cells_with_dirty_code=st["n_dirty"], dirty_cells=st["dirty_cells"])

    def stop(msg):
        gates["all_pass"] = False
        gates["stopped"] = msg
        write_json(out / "gates.json", gates)
        print("A GATE FAILED:", msg, file=sys.stderr)
        return 2

    if not st["passed_g1"]:
        return stop("G1: identity or leak flag not ok in some cell")
    if not st["code_state_single"]:
        return stop("code state: the cell files carry more than one set of code blobs")
    rows = Rows(read_csv_rows(rows_csv))
    r2a = load_r2a(r2a_csv)
    doc_text = Path(doc_path).read_text()
    scenes = sorted({k[0] for k in rows.items.meta if k[2:] == ("gt", "B")})
    st["expected"] = len(expected_keys(scenes))                                       # 46 DEV scenes x (gt: 4 cells, sam: 2 cells) = 276 in the real run
    missing_cells = [k for k in expected_keys(scenes) if k not in cells]
    gates["blend_form"] = gate_blend_form(rows)
    gates["G3"] = gate_g3(rows, scenes, doc_text, B)
    if not (gates["blend_form"]["passed"] and gates["G3"]["passed"]):
        return stop("blend form or G3 (table 3.3) failed")
    ctxs = make_contexts(cells, rows)
    oracle = read_oracle(ctxs)
    truth = dict(rows.truth)
    consts = fold_constants(ctxs, oracle, truth, r2a)
    arms_by_ctx = compose(ctxs, consts, truth, oracle, rows)
    gates["checks"] = consistency_checks(cells, rows, r2a, ctxs)
    results = {n: score_context(ctxs[n], arms_by_ctx[n], ctxs[n].true(truth), B) for n in ctxs}
    if not skip_g4:
        gates["G4"] = dict(i=gate_g4_i(ctxs, oracle, rows, r2a, arms_by_ctx), ii=gate_g4_ii(ctxs, oracle, truth, r2a, consts))
        gates["G4"]["passed"] = bool(gates["G4"]["i"]["passed"] and gates["G4"]["ii"]["passed"])
        if not gates["G4"]["passed"]:
            return stop("G4: a leak probe failed")
    rec = Rec()
    tilt, tcols = load_tilt(tilt_csv, tilt_cols)
    md = build_tables_md(rec, st, ctxs, results, consts, cells, missing_cells, arms_by_ctx, oracle, rows, truth, B, tilt, tcols)
    gates["T9"] = t9_booleans(results)
    X.write_csv(out / "items.csv", items_rows(ctxs, arms_by_ctx, rows, consts, truth), ITEM_FIELDS)
    write_csv_g(out / "views.csv", views_rows(cells), VIEW_FIELDS)
    write_csv_g(out / "loco.csv", loco_rows(ctxs, consts), LOCO_FIELDS, 17)
    X.write_csv(out / "cells.csv", rec.rows, Rec.COLS)
    (out / "tables.md").write_text(md)
    gates["all_pass"] = bool(all(g.get("passed", True) for g in gates.values() if isinstance(g, dict)))
    write_json(out / "gates.json", gates)
    write_json(out / "inputs.json", dict(
        rows_file=dict(path=str(rows_csv), sha256=X.sha256_file(rows_csv)), r2a_items=dict(path=str(r2a_csv), sha256=X.sha256_file(r2a_csv)), doc_S3D_EASY_md=dict(path=str(doc_path), sha256=X.sha256_file(doc_path)),
        n_cell_files=len(paths), cell_files_digest_sha256=digest_of(hashes), cell_files_digest_note="sha256 of the sorted per-file sha256 values joined by newlines; a per-file value is the sha256 of the canonical JSON (sorted keys, compact) of the cell with its `clock` removed",
        code_blobs=st["blob_sets"], module_blob=git_out("hash-object", str(Path(__file__).resolve())), commit_head=git_out("rev-parse", "HEAD"), B=B, seed=X.SEED, numpy=np.__version__, python=sys.version.split()[0]))
    print("done; all_pass =", gates["all_pass"], flush=True)
    return 0 if gates["all_pass"] else 2


G5_FILES = ("items.csv", "views.csv", "loco.csv", "cells.csv", "tables.md")


def gate_g5(dir_a, dir_b) -> dict:
    same = {f: bool((Path(dir_a) / f).exists() and (Path(dir_b) / f).exists() and (Path(dir_a) / f).read_bytes() == (Path(dir_b) / f).read_bytes()) for f in G5_FILES}
    sha = {f: X.sha256_file(Path(dir_a) / f) for f in G5_FILES if (Path(dir_a) / f).exists()}
    return dict(gate="5 a second complete run (a separate process, a second directory) gives byte-identical files", files=same, sha256_first_run=sha, passed=bool(all(same.values())))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("state")
    s.add_argument("--cells", required=True)
    r = sub.add_parser("run")
    r.add_argument("--cells", required=True)
    r.add_argument("--rows", required=True)
    r.add_argument("--r2a", required=True)
    r.add_argument("--doc", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--B", type=int, default=X.B_DEFAULT)
    r.add_argument("--tilt", default=None)
    r.add_argument("--tilt-cols", default=None)
    r.add_argument("--skip-g4", action="store_true")
    g = sub.add_parser("g5")
    g.add_argument("--a", required=True)
    g.add_argument("--b", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "state":
        cells, hashes, paths = load_cells(a.cells)
        st = gate_state(cells)
        print(json.dumps(st, indent=1, sort_keys=True, default=float))
        return 0 if (st["passed_g1"] and st["code_state_single"]) else 2
    if a.cmd == "run":
        return run_all(a.cells, a.rows, a.r2a, a.doc, a.out, a.B, a.tilt, a.tilt_cols.split(",") if a.tilt_cols else None, a.skip_g4)
    g5 = gate_g5(a.a, a.b)
    gj = json.loads((Path(a.a) / "gates.json").read_text())
    gj["G5"] = g5
    gj["all_pass"] = bool(all(v.get("passed", True) for v in gj.values() if isinstance(v, dict)))
    write_json(Path(a.a) / "gates.json", gj)
    print("G5 passed:", g5["passed"], g5["files"])
    return 0 if g5["passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
