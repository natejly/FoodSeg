"""S18 of the CONFIRM-2 pre-registration: the parallel session's two calorie lines on the volume of R0 and of T2(C1).

THE SPECIFICATION is the item "S18, the parallel session's two calorie lines" of section 5 of the pre-registration draft (CONFIRM2_PREREG_V2.md, quoted word for word in
docs/S18_REHEARSAL.md 0.2).  This module is that item as code and nothing else: nothing is tuned, the gates are code that stops the run, and every choice the item leaves
open is a numbered entry of OPEN_CHOICES (written into every record, so that the planner can list them instead of finding them).

What it does, in this order (two commands, so that no number is read before the gates have passed):

  gates     the frozen files (pack, id table, export) by hash; every object id of a found item joins exactly against the id table; `self-test` of the export prints OK;
            the two counts on the kind (planner's addition: (i) stored kind differs from the kind of the name, (ii) stored mass volume over reported volume is 1.28 for a
            name that is not single or 1.0 for one that is); the two commands `price --line v2` and `price --line loo --pack ...` on the volume of R0 and of T2(C1);
            the wiring identity (found items, rule `shipped rule`, gate path carve, kind not topping, fed `v_stock`: the line's mass equals the chain's own mass to 1e-6
            relative; evaluated a second time with the further condition that the kind behind the stored mass volume is the kind of the name, and RECORDED, the gate that
            stops the run is the one as written); every priced `loo` row's rule ends with the row's own object id left out.  Only the gate results are printed.
  readouts  refuses unless `gates` has passed on exactly these files; then the read-outs (i) items, (ii) plates, (iii) four cells and strata, (iv) calories per gram,
            (v) the tally of the rule column, and the counts of the rows the command does not price, by the first scorer's `boot1` and `boot2` (scenes as clusters, B = 10 000).

Inputs (csv; one root per call):
  items   one row per KEPT chain item of arm FROZEN1 (rows and kept items that are no row): root, scene, item, is_row (1 = the row item of a scored ground-truth item),
          gid, name (the chain's final name, given to the command as it is), kind, gate_path (carve or plane), object_id (rows: the `asset_id` of the scored item),
          vol_R0 (= v_stock), vol_T2C1 (the volume under T2(C1)), mass_volume_ml (the chain's stored mass volume), mass_g and kcal (the chain's own; empty = absent),
          kcal_K_T2C1 (path K under T2(C1); path K under R0 is the chain's own kcal), true_mass_g, true_kcal, mass_suspect (rows).
  plates  one row per scored plate: root, scene, T (the sum of true calories over ALL scored items of the plate, missed ones included), kcal_pop (M10's population flag).
  ids     the id table of the parallel session (object_id, category, split, stratum, loo_has_own_category_row).
The export of the parallel session's code is called by path in a clean interpreter (python -I, empty environment); nothing of it is imported here.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

try:
    from eval import frozen_score as FS                  # the first scorer's bootstrap: boot1, boot2 (no bootstrap of its own, 3.5 of the draft)
except ImportError:                                      # pragma: no cover - started as a script from elsewhere
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from eval import frozen_score as FS

# ------------------------------------------------------------------------------------------------------------------ what is frozen
PAR_COMMIT = "f005ee1e83021d3da461ba381d86057d3d578a92"
PACK_REL = "results/par_kcal/lines/pack_345.json"
PACK_SHA256 = "99c50487d2fe8e0d4485bfa09d1e1ab54a224fb7d5895def3f85cca99a6878eb"
IDTABLE_SHA256 = "b09c5970af791844005d4fdd45c86ca8550d2793bc836ab03ec592e182cc5dce"
NOTE_SHA256 = "56a0586c05d42a2643f05643817c043f50b99c441bcfc3e26801c5549492c0cc"
V2_TABLE_REL = "results/par_kcal/v2/table.json"
EXPORT_FILES = ("pipeline/eval/par_kcal_lines.py", "pipeline/eval/par_kcal_v2.py", "pipeline/eval/par_kcal_price.py", "pipeline/eval/par_kcal_truth.py",
                "pipeline/eval/par_kcal_e100.py", PACK_REL, V2_TABLE_REL)
LINES = ("v2", "loo")
VOLUMES = ("R0", "T2C1")
VOL_COL = {"R0": "vol_R0", "T2C1": "vol_T2C1"}
B_DEFAULT = 10000                                        # 3.5 of the draft
WIRING_RTOL = 1e-6                                       # the gate of the item
CPG_RTOL = 1e-9                                          # open choice 6, decided by the planner on 2026-12-07: "differ" = more than 1e-9 relative (the item names no tolerance)
KIND_RTOL = 1e-6                                         # the planner's count (ii), "to 1e-6"
SINGLE_RATIO = 1.28                                      # volume.ENVELOPE_RATIO["single"], the factor of the carve convention
CELLS = ("carve|row", "carve|shipped rule", "plane|row", "plane|shipped rule", "not priced")
STRATUM_ORDER = ("test_in_v2_33", "test_heldout_102", "dev_210")
BUCKETS = ("row of the true category", "row of another category", "shipped rule", "not priced")
CLEAN_ENV = {"PATH": "/usr/bin:/bin", "HOME": "/tmp"}

ITEM_STR = ("root", "scene", "name", "kind", "gate_path", "object_id")
ITEM_NUM = ("item", "is_row", "gid", "vol_R0", "vol_T2C1", "mass_volume_ml", "mass_g", "kcal", "kcal_K_T2C1", "true_mass_g", "true_kcal", "mass_suspect")
PLATE_STR = ("root", "scene")
PLATE_NUM = ("T", "kcal_pop")
PRICED_COLS = ["row_id", "mass_g", "kcal", "kcal_lo", "kcal_hi", "rule"]

OPEN_CHOICES = (
    (1, "Population of the item read-outs: 'found items that carry both' = true mass and true calories both finite and above 0 (an error is undefined at 0, as in stage 5), not flagged mass_suspect; the plate flag kcal_pop is NOT required for items."),
    (2, "An absent value of the chain (mass or calories empty or not finite) counts 0 (M10: 'kcal None counts 0'); path K under R0 is the chain's own calories."),
    (3, "A priced row whose line calories are empty (the lookup has no value) takes calories 0 in every read-out and is counted (n_priced_no_kcal); the specification names only invalid name and invalid volume as rows that count 0."),
    (4, "Plate read-outs in cells and strata: the line is applied to the found items of the cell only, every other kept item keeps its value of path K; the population is the kcal_pop plates with at least one found item in the cell; 'all' is the whole kcal_pop population."),
    (5, "A fifth bucket 'not priced' (rows without a rule of a table row or the shipped rule) lies beside the four cells so that the item counts add up."),
    (6, "(iv): calories per gram differ where |c_line - c_chain| > 1e-9 max(|c_line|, |c_chain|); items without a chain mass above 0, a chain calorie value or a priced row are neither 'differ' nor 'agree'; the paired comparison on the agreeing items is the line's calorie error minus (a) the chain's own and (b) path K, as in (i). The tolerance 1e-9 relative is the planner's decision of 2026-12-07 (the first version of this script had 1e-6)."),
    (7, "(v): the tally covers all found items (not only the read-out population), per line and volume; the row's category is the `category` of the row in the table the line used (the version-2 table for v2, the pack's full table for loo), compared exactly with the `category` of the item's object in the id table. Rows are identified by the `name` field that the rule prints (`melons` is the name of the table key `melon`); the first attempt of the rehearsal, which keyed them by the table key, stopped on the first plural name."),
    (8, "The wiring identity is evaluated on each line's own run fed with v_stock; `shipped rule|table:...` of loo counts as rule `shipped rule`; the difference is measured relative to the chain's own mass, inclusive at 1e-6; a non-finite chain mass in the population fails; a population of 0 items stops the run (the identity could not be evaluated)."),
    (9, "'Kind not topping' and 'gate path carve' are the item's stored kind and stored gate path (the chain's)."),
    (10, "Bootstrap: B = 10 000, statistic np.median, clusters = scenes (a plate is a scene), a = the line, b = the comparator (point = median(line) - median(comparator)); in a cell or a stratum the scenes drawn are those that hold at least one item of it."),
    (11, "The id-join gate covers found items only (kept items that are no row have no object id and are never given to the lines)."),
    (12, "`price --line v2` is run without --aliases (the commands of the item have none)."),
    (13, "`loo` is run on a root only if every object id of its found items is in the id table (one unknown id makes the command refuse the whole call)."),
    (14, "The chain's own plate value is the sum of the chain's calories over ALL kept items of the plate (M10, the published per-plate value); a missed item adds 0 to the plate's sum and its calories to T."),
    (15, "In the plate read-out a found item that the command does not price takes calories 0 (the item's rule: count as calories 0)."),
    (16, "The planner's second evaluation of the wiring identity (with the kind behind the stored mass volume equal to the kind of the name) is recorded beside the gate as written; the gate that stops the run is the one as written."),
    (17, "(iv) and (v) in the cells and strata: the counts of calories-per-gram differences and agreements are given for all items, per cell and per stratum; the tally of the rule column is given for all found items and per stratum (the cells are defined by the rule, so the tally is not split by cell)."),
)


class GateError(RuntimeError):
    """A gate of the specification (or a refusal of an input) stopped the run.  No number of S18 has been read."""


# ------------------------------------------------------------------------------------------------------------------ small helpers
def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def module_sha256() -> str:
    return sha256_file(Path(__file__).resolve())


def nz(x) -> np.ndarray:
    """Float array with an absent or non-finite value as 0 (open choice 2)."""
    a = np.asarray(x, float)
    return np.where(np.isfinite(a), a, 0.0)


def ape(est, truth) -> np.ndarray:
    """Absolute percentage error 100 |est / truth - 1| (truth above 0 by construction of the population)."""
    est, truth = np.asarray(est, float), np.asarray(truth, float)
    return 100.0 * np.abs(est / truth - 1.0)


def rel_diff(a, b) -> np.ndarray:
    """|a - b| / |b| (relative to b, the chain's own value); b = 0 gives 0 where a = 0 and inf otherwise; a value that is not finite gives inf."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.abs(a - b) / np.abs(b)
    r = np.where(b == 0, np.where(a == 0, 0.0, np.inf), r)
    return np.where(np.isfinite(a) & np.isfinite(b), r, np.inf)


def _strs(s: pd.Series) -> pd.Series:
    return s.replace({"": np.nan})


def _nums(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.replace({"": np.nan}), errors="raise")


# ------------------------------------------------------------------------------------------------------------------ reading the inputs
def read_items(path) -> pd.DataFrame:
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    miss = [c for c in ITEM_STR + ITEM_NUM if c not in raw.columns]
    if miss:
        raise GateError(f"items table: columns missing: {miss}")
    df = pd.DataFrame(index=raw.index)
    for c in ITEM_STR:
        df[c] = _strs(raw[c])
    for c in ITEM_NUM:
        df[c] = _nums(raw[c])
    return check_items(df)


def check_items(df: pd.DataFrame) -> pd.DataFrame:
    if df.duplicated(["root", "scene", "item"]).any():
        raise GateError("items table: (root, scene, item) is not unique")
    if not set(df["is_row"].dropna().astype(int)) <= {0, 1} or df["is_row"].isna().any():
        raise GateError("items table: is_row must be 0 or 1")
    f = df[df["is_row"] == 1]
    bad = ~f["gate_path"].isin(["carve", "plane"])
    if bad.any():
        raise GateError(f"items table: gate_path of a found item is neither carve nor plane ({int(bad.sum())} items)")
    if f["mass_suspect"].isna().any():
        raise GateError("items table: mass_suspect missing on a found item")
    return df.reset_index(drop=True)


def read_plates(path) -> pd.DataFrame:
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    miss = [c for c in PLATE_STR + PLATE_NUM if c not in raw.columns]
    if miss:
        raise GateError(f"plates table: columns missing: {miss}")
    df = pd.DataFrame(index=raw.index)
    for c in PLATE_STR:
        df[c] = _strs(raw[c])
    for c in PLATE_NUM:
        df[c] = _nums(raw[c])
    if df.duplicated(["root", "scene"]).any():
        raise GateError("plates table: (root, scene) is not unique")
    return df


def read_id_table(path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    miss = [c for c in ("object_id", "category", "stratum") if c not in df.columns]
    if miss:
        raise GateError(f"id table: columns missing: {miss}")
    if df["object_id"].duplicated().any():
        raise GateError("id table: an object id occurs twice (the join would not be exact)")
    return df


def found_rows(items: pd.DataFrame) -> pd.DataFrame:
    """The found items (is_row = 1), in table order, with `_pos` (position in the items table) and the `row_id` given to the command."""
    m = (items["is_row"] == 1).to_numpy()
    f = items[m].copy()
    f["_pos"] = np.flatnonzero(m)
    f = f.reset_index(drop=True)
    f["row_id"] = [f"{r}|{s}|{int(i)}" for r, s, i in zip(f["root"], f["scene"], f["item"])]
    return f


# ------------------------------------------------------------------------------------------------------------------ gate: the ids
def id_join_report(found: pd.DataFrame, idt: pd.DataFrame) -> dict:
    oid = found["object_id"]
    empty = oid.isna() | (oid.astype(str).str.strip() == "")
    unknown = ~empty & ~oid.isin(set(idt["object_id"]))
    return {"n_found": int(len(found)), "n_empty": int(empty.sum()), "n_unknown": int(unknown.sum()),
            "unknown_ids": sorted(set(oid[unknown].astype(str)))[:20], "n_distinct_ids": int(oid[~empty].nunique())}


def join_ids(found: pd.DataFrame, idt: pd.DataFrame) -> pd.DataFrame:
    """Gate (before the run): every object id of a found item joins exactly (one row of the id table); adds `category` and `stratum`, JOINED ON THE OBJECT ID."""
    rep = id_join_report(found, idt)
    if rep["n_empty"] or rep["n_unknown"]:
        raise GateError(f"object ids do not join exactly against the id table: {rep['n_empty']} empty, {rep['n_unknown']} unknown (first: {rep['unknown_ids'][:5]})")
    out = found.merge(idt[["object_id", "category", "stratum"]], on="object_id", how="left", validate="many_to_one")
    if len(out) != len(found) or out["stratum"].isna().any():
        raise GateError("id join changed the number of rows")
    return out


# ------------------------------------------------------------------------------------------------------------------ gate: what is frozen
def _git_blob_id(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def verify_frozen(par_root, id_table_path, repo=None, commit: str = PAR_COMMIT) -> dict:
    """The pack and the id table by sha256 (a wrong pack stops the run); the export marker; and, where a repository is given, the git blob id of the key files of the export."""
    par_root = Path(par_root)
    rec = {}
    pack = par_root / PACK_REL
    if not pack.exists():
        raise GateError(f"the pack is not in the export: {pack}")
    rec["pack_sha256"] = sha256_file(pack)
    if rec["pack_sha256"] != PACK_SHA256:
        raise GateError(f"wrong pack: sha256 {rec['pack_sha256']} is not {PACK_SHA256}")
    side = (pack.parent / (pack.name + ".sha256")).read_text().split()[0]
    if side != PACK_SHA256:
        raise GateError("the .sha256 file beside the pack does not hold the frozen hash")
    rec["id_table_sha256"] = sha256_file(id_table_path)
    if rec["id_table_sha256"] != IDTABLE_SHA256:
        raise GateError(f"wrong id table: sha256 {rec['id_table_sha256']} is not {IDTABLE_SHA256}")
    marker = par_root / "EXPORT_COMMIT.txt"
    if not marker.exists() or commit not in marker.read_text():
        raise GateError("the export does not carry the marker of the frozen commit (EXPORT_COMMIT.txt)")
    rec["export_commit"] = commit
    rec["blob_check"] = "not checked (no repository given)"
    if repo is not None:
        bad = []
        for rel in EXPORT_FILES:
            want = subprocess.run(["git", "-C", str(repo), "rev-parse", f"{commit}:{rel}"], capture_output=True, text=True)
            if want.returncode != 0:
                raise GateError(f"git cannot find {rel} at {commit}: {want.stderr.strip()[:200]}")
            if _git_blob_id((par_root / rel).read_bytes()) != want.stdout.strip():
                bad.append(rel)
        if bad:
            raise GateError(f"files of the export differ from the frozen commit: {bad}")
        rec["blob_check"] = f"{len(EXPORT_FILES)} files equal to the blobs of {commit}"
    return rec


def _lines_script(par_root) -> Path:
    return Path(par_root) / "pipeline/eval/par_kcal_lines.py"


def make_price_fn(par_root, python: str = sys.executable):
    """The command `price --line L --in IN --out OUT [--pack PACK]` of the export, in a clean interpreter (python -I, empty environment).  The line v2 gets no --aliases."""
    par_root = Path(par_root)

    def price(line: str, in_csv, out_csv) -> dict:
        cmd = [python, "-I", str(_lines_script(par_root)), "price", "--line", line, "--in", str(in_csv), "--out", str(out_csv)]
        if line == "loo":
            cmd += ["--pack", str(par_root / PACK_REL)]
        p = subprocess.run(cmd, env=CLEAN_ENV, capture_output=True, text=True)
        if p.returncode != 0:
            raise GateError(f"`price --line {line}` exited with status {p.returncode}: {p.stderr.strip()[:300]}")
        return {"cmd_line": line, "stdout": p.stdout.strip()[-400:], "returncode": p.returncode}
    return price


def make_selftest_fn(par_root, python: str = sys.executable):
    par_root = Path(par_root)

    def selftest() -> dict:
        cmd = [python, "-I", str(_lines_script(par_root)), "self-test", "--pack", str(par_root / PACK_REL)]
        p = subprocess.run(cmd, env=CLEAN_ENV, capture_output=True, text=True)
        out = p.stdout.strip().splitlines()
        if p.returncode != 0 or not out or out[-1].strip() != "self-test OK":
            raise GateError(f"self-test of the deployment does not print OK (status {p.returncode}): {p.stdout.strip()[-300:]} {p.stderr.strip()[-200:]}")
        return {"returncode": 0, "last_line": out[-1].strip(), "lines": out, "stderr": p.stderr.strip()[-300:]}
    return selftest


_KINDS_SNIPPET = (
    "import sys, json\n"
    "sys.path[:0] = [sys.argv[1] + '/pipeline']\n"
    "from foodscan import density_table as DT\n"
    "names = json.load(sys.stdin)\n"
    "json.dump([DT.infer_kind(n, None)[0] for n in names], sys.stdout)\n"
)


def make_kinds_fn(par_root, python: str = sys.executable):
    """name -> the kind that follows from the name alone: `DT.infer_kind(name, None)` of the export (what `par_kcal_truth.price_true_volume` does), run in the export's clean interpreter."""
    par_root = Path(par_root)

    def kinds(names) -> list:
        names = ["" if (n is None or (isinstance(n, float) and math.isnan(n))) else str(n) for n in names]
        uniq = sorted(set(names))
        p = subprocess.run([python, "-I", "-c", _KINDS_SNIPPET, str(par_root)], input=json.dumps(uniq), env=CLEAN_ENV, capture_output=True, text=True)
        if p.returncode != 0:
            raise GateError(f"the kind function of the export failed: {p.stderr.strip()[-300:]}")
        m = dict(zip(uniq, json.loads(p.stdout)))
        return [m[n] for n in names]
    return kinds


# ------------------------------------------------------------------------------------------------------------------ the command's input and output
def fmt_volume(x) -> str:
    """The volume as text for the command: the number as it is (python repr round-trips); a missing or non-finite value as an empty cell (the command's rule `invalid volume`)."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return ""
    return repr(v) if math.isfinite(v) else ""


def write_line_input(found: pd.DataFrame, volume: str, path) -> None:
    """row_id, name (the chain's name AS GIVEN), volume_ml (the reported volume of the arm: v_stock for R0, the T2(C1) volume; never the mass volume), object_id."""
    col = VOL_COL[volume]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["row_id", "name", "volume_ml", "object_id"])
        for rid, name, v, oid in zip(found["row_id"], found["name"], found[col], found["object_id"]):
            w.writerow([rid, "" if pd.isna(name) else str(name), fmt_volume(v), "" if pd.isna(oid) else str(oid)])


_RULE_ROW = re.compile(r"^row:(?P<row>.+?)\|step:[a-z]\|n:\d+(?:\|table:.*)?$")
_RULE_SHIPPED = re.compile(r"^shipped rule(?:\|table:.*)?$")


def classify_rule(rule: str) -> tuple[str, str | None]:
    """(status, row name): status is `row`, `shipped rule`, `invalid name` or `invalid volume`; any other form of the rule column stops the run."""
    if rule == "invalid name":
        return "invalid name", None
    if rule == "invalid volume":
        return "invalid volume", None
    m = _RULE_ROW.match(rule)
    if m:
        return "row", m.group("row")
    if _RULE_SHIPPED.match(rule):
        return "shipped rule", None
    raise GateError(f"unknown form of the rule column: {rule!r}")


def read_priced(path, expected_ids) -> pd.DataFrame:
    raw = pd.read_csv(path, dtype={"row_id": str, "rule": str}, keep_default_na=True)
    if list(raw.columns) != PRICED_COLS:
        raise GateError(f"priced file {path}: columns {list(raw.columns)} are not {PRICED_COLS}")
    if list(raw["row_id"]) != list(expected_ids):
        raise GateError(f"priced file {path}: the row ids are not the ids that were given, in the same order")
    return raw


def priced_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """Aligned with the found items: status, row name, `mass`/`kcal` as the read-outs use them (a row the command does not price counts as mass 0 and calories 0), and the raw values."""
    cl = [classify_rule(r) for r in raw["rule"]]
    status = np.array([c[0] for c in cl], object)
    priced = np.isin(status, ["row", "shipped rule"])
    mass, kcal = pd.to_numeric(raw["mass_g"]).to_numpy(float), pd.to_numeric(raw["kcal"]).to_numpy(float)
    if (priced & ~np.isfinite(mass)).any():
        raise GateError("a priced row has no mass")
    return pd.DataFrame({"row_id": raw["row_id"].to_numpy(), "rule": raw["rule"].to_numpy(), "status": status, "row_name": np.array([c[1] for c in cl], object),
                         "priced": priced, "mass_raw": np.where(priced, mass, np.nan), "kcal_raw": np.where(priced, kcal, np.nan),
                         "mass": np.where(priced, mass, 0.0), "kcal": np.where(priced & np.isfinite(kcal), kcal, 0.0),
                         "kcal_missing": priced & ~np.isfinite(kcal)})


def unpriced_counts(runs: dict) -> pd.DataFrame:
    rows = []
    for (line, vol), pr in runs.items():
        rows.append({"line": line, "volume": vol, "n_found": int(len(pr)), "n_invalid_name": int((pr["status"] == "invalid name").sum()),
                     "n_invalid_volume": int((pr["status"] == "invalid volume").sum()), "n_row": int((pr["status"] == "row").sum()),
                     "n_shipped_rule": int((pr["status"] == "shipped rule").sum()), "n_priced_no_kcal": int(pr["kcal_missing"].sum())})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------------ gate: the wiring identity
def wiring_identity(found: pd.DataFrame, priced_r0: pd.DataFrame, kind_consistent=None, rtol: float = WIRING_RTOL) -> dict:
    """On the found items with rule `shipped rule`, gate path carve and kind not topping, the line fed with v_stock must give the chain's own mass to `rtol` relative.
    `kind_consistent` (a boolean array) adds the planner's further condition for the second evaluation."""
    pop = (priced_r0["status"].to_numpy() == "shipped rule") & (found["gate_path"].to_numpy() == "carve") & (found["kind"].to_numpy(object) != "topping")
    if kind_consistent is not None:
        pop = pop & np.asarray(kind_consistent, bool)
    r = rel_diff(priced_r0["mass_raw"].to_numpy(float), found["mass_g"].to_numpy(float))
    bad = pop & ~(r <= rtol)
    ids = found["row_id"].to_numpy(object)
    return {"n_population": int(pop.sum()), "n_fail": int(bad.sum()), "max_rel_diff": (float(np.max(r[pop])) if pop.any() else 0.0),
            "ok": bool(pop.any() and not bad.any()), "failing_row_ids": [str(x) for x in ids[bad][:50]], "rtol": rtol}


def kind_diagnostics(found: pd.DataFrame, name_kinds) -> dict:
    """The planner's two counts over the found carve-path items (no truth needed): (i) the stored kind differs from the kind of the final name; (ii) stored mass volume over reported
    volume is 1.28 while the kind of the name is not single, or 1.0 while it is single (to 1e-6).  Also the mask of the second evaluation: stored kind = kind of the name and the
    ratio is that of that kind."""
    nk = np.asarray(name_kinds, object)
    carve = found["gate_path"].to_numpy() == "carve"
    stored = found["kind"].to_numpy(object)
    vol, mv = found["vol_R0"].to_numpy(float), found["mass_volume_ml"].to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = mv / vol
    is128 = np.isfinite(ratio) & (np.abs(ratio / SINGLE_RATIO - 1.0) <= KIND_RTOL)
    is1 = np.isfinite(ratio) & (np.abs(ratio - 1.0) <= KIND_RTOL)
    single = nk == "single"
    differs = carve & (stored != nk)
    ratio_bad = carve & ((is128 & ~single) | (is1 & single))
    consistent = (stored == nk) & ((is128 & single) | (is1 & ~single))
    ids = found["row_id"].to_numpy(object)
    ex = np.flatnonzero(differs | ratio_bad)[:20]
    return {"n_found": int(len(found)), "n_carve_found": int(carve.sum()), "n_kind_differs": int(differs.sum()), "n_ratio_mismatch": int(ratio_bad.sum()),
            "examples": [{"row_id": str(ids[i]), "name": str(found["name"].iloc[i]), "stored_kind": str(stored[i]), "name_kind": str(nk[i]), "ratio": float(ratio[i])} for i in ex],
            "consistent_mask": consistent}


def excluded_by_kind(found: pd.DataFrame, priced_r0: pd.DataFrame, name_kinds, consistent) -> list:
    """Items of the gate's population that the second evaluation leaves out, with their kinds (reported to the planner)."""
    pop = (priced_r0["status"].to_numpy() == "shipped rule") & (found["gate_path"].to_numpy() == "carve") & (found["kind"].to_numpy(object) != "topping")
    out = []
    for i in np.flatnonzero(pop & ~np.asarray(consistent, bool)):
        out.append({"row_id": str(found["row_id"].iloc[i]), "name": str(found["name"].iloc[i]), "stored_kind": str(found["kind"].iloc[i]), "name_kind": str(name_kinds[i]),
                    "mass_volume_ml": float(found["mass_volume_ml"].iloc[i]), "v_stock": float(found["vol_R0"].iloc[i])})
    return out


def loo_suffix_check(found: pd.DataFrame, priced_loo: pd.DataFrame) -> dict:
    """Every priced `loo` row's rule ends with the row's own object id left out: `|table:without:<object_id>`.  Rows that are not priced are exempt."""
    priced = priced_loo["priced"].to_numpy(bool)
    ok = np.array([bool(p) and str(r).endswith("|table:without:" + str(o)) for p, r, o in zip(priced, priced_loo["rule"], found["object_id"])])
    bad = priced & ~ok
    ids = found["row_id"].to_numpy(object)
    return {"n_priced": int(priced.sum()), "n_fail": int(bad.sum()), "ok": bool(not bad.any()), "failing_row_ids": [str(x) for x in ids[bad][:50]]}


# ------------------------------------------------------------------------------------------------------------------ run: the gates
def _filter_root(df: pd.DataFrame, root) -> pd.DataFrame:
    if root is not None:
        return df[df["root"] == root].reset_index(drop=True)
    roots = sorted(set(df["root"].dropna()))
    if len(roots) != 1:
        raise GateError(f"the table holds {len(roots)} roots {roots}; name one with --root")
    return df


def run_gates(items_path, plates_path, ids_path, par_root, out_dir, *, root=None, lines=LINES, price_fn=None, kinds_fn=None, selftest_fn=None,
              wiring_variant: str = "as_written", verify: bool = True, repo=None, log=print) -> dict:
    """The gates of the item, in the order of the item.  Writes the command inputs and outputs and `gates.json`; prints only gate results.  Raises GateError when a gate fails
    (the record is written first)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rec = {"module_sha256": module_sha256(), "open_choices": [list(x) for x in OPEN_CHOICES], "lines": list(lines), "wiring_variant": wiring_variant,
           "items_sha256": sha256_file(items_path), "plates_sha256": sha256_file(plates_path), "ids_sha256": sha256_file(ids_path), "frozen_verified": bool(verify), "passed": False}
    if wiring_variant not in ("as_written", "kind_consistent"):
        raise GateError(f"unknown wiring variant {wiring_variant!r}")
    items = read_items(items_path)
    items = _filter_root(items, root)
    rec["root"] = str(items["root"].iloc[0]) if len(items) else None
    found = found_rows(items)
    idt = read_id_table(ids_path)
    # 1. before the run: what is frozen, the ids, the self-test
    if verify:
        rec["frozen"] = verify_frozen(par_root, ids_path, repo=repo)
    rep = id_join_report(found, idt)
    rec["id_join"] = rep
    log(f"id join: {rep['n_found']} found items, {rep['n_empty']} empty ids, {rep['n_unknown']} unknown ids, {rep['n_distinct_ids']} distinct ids")
    if rep["n_empty"] or rep["n_unknown"]:
        _write_json(out / "gates.json", rec)
        raise GateError(f"object ids do not join exactly against the id table: {rep['n_empty']} empty, {rep['n_unknown']} unknown (first: {rep['unknown_ids'][:5]})")
    found = join_ids(found, idt)
    if selftest_fn is None and verify:
        selftest_fn = make_selftest_fn(par_root)
    if selftest_fn is not None:
        rec["self_test"] = selftest_fn()
        log("self-test: " + rec["self_test"]["last_line"])
    # 2. the kind counts of the planner (no truth)
    if kinds_fn is None and verify:
        kinds_fn = make_kinds_fn(par_root)
    kd = None
    name_kinds = None
    if kinds_fn is not None:
        name_kinds = kinds_fn(list(found["name"]))
        kd = kind_diagnostics(found, name_kinds)
        rec["kind_counts"] = {k: v for k, v in kd.items() if k != "consistent_mask"}
        log(f"kind counts over {kd['n_carve_found']} found carve-path items: (i) stored kind differs from the kind of the name: {kd['n_kind_differs']}; (ii) mass volume / reported volume is 1.28 for a name that is not single or 1.0 for a single: {kd['n_ratio_mismatch']}")
    # 3. the two commands on the volume of R0 and of T2(C1)
    price_fn = price_fn or make_price_fn(par_root)
    runs = {}
    files = {}
    for line in lines:
        for vol in VOLUMES:
            inp, outp = out / f"in_{line}_{vol}.csv", out / f"priced_{line}_{vol}.csv"
            write_line_input(found, vol, inp)
            price_fn(line, inp, outp)
            runs[(line, vol)] = priced_frame(read_priced(outp, list(found["row_id"])))
            files[inp.name], files[outp.name] = sha256_file(inp), sha256_file(outp)
    rec["files"] = files
    rec["unpriced"] = unpriced_counts(runs).to_dict("records")
    # 4. after the run, before any number is read: the wiring identity, then the suffix of the loo rules
    rec["wiring"], ok = {}, True
    for line in lines:
        w = {"as_written": wiring_identity(found, runs[(line, "R0")])}
        if kd is not None:
            w["kind_consistent"] = wiring_identity(found, runs[(line, "R0")], kd["consistent_mask"])
            w["excluded_by_kind"] = excluded_by_kind(found, runs[(line, "R0")], name_kinds, kd["consistent_mask"])
        rec["wiring"][line] = w
        if wiring_variant not in w:
            raise GateError(f"wiring variant {wiring_variant!r} needs the kind function (kinds_fn)")
        gate = w[wiring_variant]
        label = "as written" if wiring_variant == "as_written" else wiring_variant
        log(f"wiring identity, line {line} ({label}): {gate['n_population']} items, {gate['n_fail']} fail, max relative difference {gate['max_rel_diff']:.3g}")
        if kd is not None and (kd["n_kind_differs"] or kd["n_ratio_mismatch"]):
            k2 = w["kind_consistent"]
            log(f"  second evaluation (kind behind the stored mass volume = kind of the name): {k2['n_population']} items, {k2['n_fail']} fail, max relative difference {k2['max_rel_diff']:.3g}; {len(w['excluded_by_kind'])} items excluded")
        ok = ok and gate["ok"]
    if "loo" in lines:
        rec["loo_suffix"] = loo_suffix_check(found, runs[("loo", "R0")])
        rec["loo_suffix_t2c1"] = loo_suffix_check(found, runs[("loo", "T2C1")])
        log(f"loo rule suffix: {rec['loo_suffix']['n_priced']} priced rows on the volume of R0, {rec['loo_suffix']['n_fail']} fail; {rec['loo_suffix_t2c1']['n_priced']} on T2(C1), {rec['loo_suffix_t2c1']['n_fail']} fail")
        ok = ok and rec["loo_suffix"]["ok"] and rec["loo_suffix_t2c1"]["ok"]
    rec["passed"] = bool(ok)
    _write_json(out / "gates.json", rec)
    if not ok:
        raise GateError("a gate failed (see gates.json); no read-out was computed")
    log("all gates passed")
    return rec


def _write_json(path, obj) -> None:
    Path(path).write_text(json.dumps(obj, indent=1, sort_keys=True, default=_json_default) + "\n", encoding="utf-8")


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


# ------------------------------------------------------------------------------------------------------------------ read-outs
def item_population(found: pd.DataFrame) -> np.ndarray:
    """The found items that carry both truths (mass and calories above 0) and are not flagged mass_suspect (open choice 1)."""
    tm, tk = found["true_mass_g"].to_numpy(float), found["true_kcal"].to_numpy(float)
    carry = np.isfinite(tm) & (tm > 0) & np.isfinite(tk) & (tk > 0)
    return carry & ~(found["mass_suspect"].to_numpy(float) > 0.5)


def cell_labels(found: pd.DataFrame, pr: pd.DataFrame) -> np.ndarray:
    """The four cells: the chain's gate path by the line's rule (table row or shipped rule); a row that is not priced is `not priced`."""
    out = []
    for gp, st in zip(found["gate_path"], pr["status"]):
        out.append(f"{gp}|row" if st == "row" else f"{gp}|shipped rule" if st == "shipped rule" else "not priced")
    return np.array(out, object)


def strata_present(found: pd.DataFrame) -> list:
    have = set(found["stratum"].dropna())
    return [s for s in STRATUM_ORDER if s in have] + sorted(have - set(STRATUM_ORDER))


def cpg_masks(found: pd.DataFrame, pr: pd.DataFrame) -> dict:
    """(iv): the found items whose calories per gram differ between the chain and the line (open choice 6) and those where they agree."""
    mc, kc = found["mass_g"].to_numpy(float), found["kcal"].to_numpy(float)
    ml, kl = pr["mass_raw"].to_numpy(float), pr["kcal_raw"].to_numpy(float)
    ok = np.isfinite(mc) & (mc > 0) & np.isfinite(kc) & pr["priced"].to_numpy(bool) & np.isfinite(ml) & (ml > 0) & np.isfinite(kl)
    with np.errstate(divide="ignore", invalid="ignore"):
        cc, cl = kc / mc, kl / ml
    diff = np.abs(cl - cc) > CPG_RTOL * np.maximum(np.abs(cc), np.abs(cl))
    return {"comparable": ok, "differ": ok & diff, "agree": ok & ~diff}


def _stat_rows(rows, base, qty, line_arr, comps, lab, B, cache, ckey):
    """boot1 of the line's error and of each comparator's, boot2 line minus comparator; comparators are cached when they do not depend on the line."""
    def b1(key, vals):
        k = (ckey, key) if ckey is not None else None
        if k is not None and k in cache:
            return cache[k]
        r = FS.boot1(vals, lab, np.median, B)
        if k is not None:
            cache[k] = r
        return r
    p, lo, hi = FS.boot1(line_arr, lab, np.median, B)
    rows.append({**base, "quantity": qty, "what": "line", "point": p, "lo": lo, "hi": hi, "p": np.nan})
    for name, arr in comps.items():
        p, lo, hi = b1(name, arr)
        rows.append({**base, "quantity": qty, "what": name, "point": p, "lo": lo, "hi": hi, "p": np.nan})
    for name, arr in comps.items():
        d = FS.boot2(line_arr, arr, lab, np.median, B)
        rows.append({**base, "quantity": qty, "what": f"diff_{name}", "point": d["point"], "lo": d["lo"], "hi": d["hi"], "p": d["p"]})


def readout_items(found: pd.DataFrame, runs: dict, B: int = B_DEFAULT, lines=LINES) -> pd.DataFrame:
    """(i) items, with (iii) the four cells and the strata and the agreeing items of (iv): the median absolute percentage error of the mass and of the calories of the line, of the chain's own
    values (a) and, for calories, of path K under the same volume arm (b); the paired differences line minus comparator by the difference of medians."""
    pop = item_population(found)
    scene = found["scene"].astype(str).to_numpy()
    tm, tk = found["true_mass_g"].to_numpy(float), found["true_kcal"].to_numpy(float)
    own_m, own_k = nz(found["mass_g"]), nz(found["kcal"])
    kv = {"R0": own_k, "T2C1": nz(found["kcal_K_T2C1"])}
    strata = found["stratum"].to_numpy(object)
    rows, cache = [], {}
    for line in lines:
        for vol in VOLUMES:
            pr = runs[(line, vol)]
            pm, pk = pr["mass"].to_numpy(float), pr["kcal"].to_numpy(float)
            subs = [("all", np.ones(len(found), bool))]
            cells = cell_labels(found, pr)
            subs += [(f"cell:{c}", cells == c) for c in CELLS]
            subs += [(f"stratum:{s}", strata == s) for s in strata_present(found)]
            subs += [("cpg:agree", cpg_masks(found, pr)["agree"])]
            for sname, smask in subs:
                m = pop & smask
                lab = scene[m]
                base = {"line": line, "volume": vol, "subset": sname, "n_items": int(m.sum()), "n_scenes": int(len(set(lab.tolist())))}
                free = sname == "all" or sname.startswith("stratum:")           # a subset that does not depend on the line: its comparators are computed once
                _stat_rows(rows, base, "mass", ape(pm[m], tm[m]), {"own": ape(own_m[m], tm[m])}, lab, B, cache, ("m", sname) if free else None)
                _stat_rows(rows, base, "kcal", ape(pk[m], tk[m]), {"own": ape(own_k[m], tk[m]), "K": ape(kv[vol][m], tk[m])}, lab, B, cache, ("k", sname, vol) if free else None)
    return pd.DataFrame(rows)


def readout_plates(items: pd.DataFrame, found: pd.DataFrame, plates: pd.DataFrame, runs: dict, B: int = B_DEFAULT, lines=LINES) -> pd.DataFrame:
    """(ii) the per-plate calorie error of M10 on the kcal_pop plates: a found item takes the line's calories (0 when the command does not price it), every other kept item keeps its value
    of path K under the same volume arm; paired with the chain's own value (path K under R0) and with path K.  In cells and strata see open choice 4."""
    scenes = plates["scene"].astype(str).to_numpy()
    idx = {s: i for i, s in enumerate(scenes)}
    try:
        kidx = np.array([idx[s] for s in items["scene"].astype(str)], int)
    except KeyError as e:
        raise GateError(f"a kept item lies on a plate that is not in the plates table: {e}")
    n = len(scenes)
    T = plates["T"].to_numpy(float)
    popm = (plates["kcal_pop"].to_numpy(float) == 1) & np.isfinite(T) & (T > 0)
    own_full = nz(items["kcal"])
    kfull = {"R0": own_full, "T2C1": nz(items["kcal_K_T2C1"])}
    pos = found["_pos"].to_numpy(int)
    fidx = kidx[pos]
    strata = found["stratum"].to_numpy(object)

    def pl_ape(vals):
        P = np.bincount(kidx, weights=vals, minlength=n)
        with np.errstate(divide="ignore", invalid="ignore"):
            return 100.0 * np.abs(P / T - 1.0)
    rows, cache = [], {}
    for line in lines:
        for vol in VOLUMES:
            pr = runs[(line, vol)]
            pk = pr["kcal"].to_numpy(float)
            cells = cell_labels(found, pr)
            subs = [("all", np.ones(len(found), bool))] + [(f"cell:{c}", cells == c) for c in CELLS] + [(f"stratum:{s}", strata == s) for s in strata_present(found)]
            for sname, apply in subs:
                v = kfull[vol].copy()
                v[pos[apply]] = pk[apply]
                has = np.ones(n, bool) if sname == "all" else np.bincount(fidx[apply], minlength=n) > 0
                m = popm & has
                lab = scenes[m]
                base = {"line": line, "volume": vol, "subset": sname, "n_items": int(apply.sum()), "n_scenes": int(m.sum())}
                free = sname == "all" or sname.startswith("stratum:")
                _stat_rows(rows, base, "plate_kcal", pl_ape(v)[m], {"own": pl_ape(own_full)[m], "K": pl_ape(kfull[vol])[m]}, lab, B, cache, ("p", sname, vol) if free else None)
    return pd.DataFrame(rows)


def subsets_of(found: pd.DataFrame, pr: pd.DataFrame) -> list:
    """All found items, the four cells (+ the not-priced bucket) of this line and volume, and the strata of the items' objects (joined on the object id)."""
    cells = cell_labels(found, pr)
    strata = found["stratum"].to_numpy(object)
    return [("all", np.ones(len(found), bool))] + [(f"cell:{c}", cells == c) for c in CELLS] + [(f"stratum:{s}", strata == s) for s in strata_present(found)]


def readout_cpg(found: pd.DataFrame, runs: dict, lines=LINES) -> pd.DataFrame:
    """(iv) the count of found items whose calories per gram differ between the chain and the line, with those that agree, for all items, in the cells and in the strata."""
    rows = []
    for line in lines:
        for vol in VOLUMES:
            pr = runs[(line, vol)]
            mk = cpg_masks(found, pr)
            for sname, smask in subsets_of(found, pr):
                rows.append({"line": line, "volume": vol, "subset": sname, "n_found": int(smask.sum()), "n_priced": int((smask & pr["priced"].to_numpy(bool)).sum()),
                             "n_comparable": int((smask & mk["comparable"]).sum()), "n_differ": int((smask & mk["differ"]).sum()), "n_agree": int((smask & mk["agree"]).sum())})
    return pd.DataFrame(rows)


def _names_to_categories(rows: dict, what: str) -> dict:
    """{the name the rule prints: category} of a table's rows; every row has a name and no name is used twice (otherwise the row of a rule would not be identified)."""
    out = {}
    for key, row in rows.items():
        name = row.get("name")
        if not isinstance(name, str) or not name:
            raise GateError(f"{what}: the row {key!r} has no name")
        if name in out:
            raise GateError(f"{what}: two rows are named {name!r}")
        out[name] = row["category"]
    return out


def load_row_categories(par_root, lines=LINES) -> dict:
    """{line: {row name: category}} from the table the line used: the version-2 table for v2, the pack's full table for loo.  Rows are identified by the `name` field, which is what the rule
    prints (`row:melons|...` for the table key `melon`), not by the table's key."""
    par_root = Path(par_root)
    out = {}
    if "v2" in lines:
        rows = json.loads((par_root / V2_TABLE_REL).read_text())["rows"]
        out["v2"] = _names_to_categories(rows, "the version-2 table")
    if "loo" in lines:
        rows = json.loads((par_root / PACK_REL).read_text())["full"]["rows"]
        out["loo"] = _names_to_categories(rows, "the pack's full table")
    return out


def rule_tally(found: pd.DataFrame, runs: dict, row_cat: dict, lines=LINES) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(v) the rule column against the true category (the id table's category of the item's object): row of the true category, row of another category, shipped rule (and not priced); for
    all found items and by the stratum of the item's object."""
    summ, det = [], {}
    strata_list = ["all"] + strata_present(found)
    for line in lines:
        for vol in VOLUMES:
            pr = runs[(line, vol)]
            counts = {s: dict.fromkeys(BUCKETS, 0) for s in strata_list}
            for st, rn, cat, stratum in zip(pr["status"], pr["row_name"], found["category"], found["stratum"]):
                if st == "row":
                    if rn not in row_cat[line]:
                        raise GateError(f"line {line}: the rule names a row that the table does not hold: {rn!r}")
                    b = BUCKETS[0] if row_cat[line][rn] == cat else BUCKETS[1]
                    det[(line, vol, rn, cat)] = det.get((line, vol, rn, cat), 0) + 1
                else:
                    b = BUCKETS[2] if st == "shipped rule" else BUCKETS[3]
                counts["all"][b] += 1
                counts[stratum][b] += 1
            for s in strata_list:
                summ += [{"line": line, "volume": vol, "stratum": s, "bucket": b, "n": counts[s][b]} for b in BUCKETS]
    detail = pd.DataFrame([{"line": k[0], "volume": k[1], "row": k[2], "true_category": k[3], "n": v} for k, v in sorted(det.items())], columns=["line", "volume", "row", "true_category", "n"])
    return pd.DataFrame(summ), detail


def subset_counts(found: pd.DataFrame, runs: dict, lines=LINES) -> pd.DataFrame:
    """The item counts of every cell and stratum: all found items and the read-out population."""
    pop = item_population(found)
    strata = found["stratum"].to_numpy(object)
    rows = []
    for line in lines:
        for vol in VOLUMES:
            cells = cell_labels(found, runs[(line, vol)])
            subs = [("all", np.ones(len(found), bool))] + [(f"cell:{c}", cells == c) for c in CELLS] + [(f"stratum:{s}", strata == s) for s in strata_present(found)]
            rows += [{"line": line, "volume": vol, "subset": s, "n_found": int(m.sum()), "n_readout_population": int((m & pop).sum())} for s, m in subs]
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------------ run: the read-outs
def run_readouts(out_dir, items_path, plates_path, ids_path, par_root, *, root=None, B: int = B_DEFAULT, require_verified: bool = True, row_categories=None, log=print) -> dict:
    """Refuses unless `gates` has passed on exactly these files and this code; then writes the read-out tables into out_dir."""
    out = Path(out_dir)
    gp = out / "gates.json"
    if not gp.exists():
        raise GateError("no gates.json: the gates have not been run")
    rec = json.loads(gp.read_text())
    if not rec.get("passed"):
        raise GateError("gates.json says the gates did not pass")
    if require_verified and not rec.get("frozen_verified"):
        raise GateError("the frozen files were not verified by the gates run")
    if rec["module_sha256"] != module_sha256():
        raise GateError("the gates were run by a different version of this script")
    for key, p in (("items_sha256", items_path), ("plates_sha256", plates_path), ("ids_sha256", ids_path)):
        if rec[key] != sha256_file(p):
            raise GateError(f"{key}: the file is not the one the gates saw")
    for name, sha in rec["files"].items():
        if sha256_file(out / name) != sha:
            raise GateError(f"{name} is not the file the gates saw")
    lines = tuple(rec["lines"])
    items = _filter_root(read_items(items_path), root)
    plates = _filter_root(read_plates(plates_path), root)
    found = join_ids(found_rows(items), read_id_table(ids_path))
    runs = {(line, vol): priced_frame(read_priced(out / f"priced_{line}_{vol}.csv", list(found["row_id"]))) for line in lines for vol in VOLUMES}
    written = {}

    def put(name, df):
        df.to_csv(out / name, index=False, float_format="%.12g")
        written[name] = sha256_file(out / name)
    put("readout_unpriced.csv", unpriced_counts(runs))
    put("readout_counts.csv", subset_counts(found, runs, lines))
    put("readout_cpg.csv", readout_cpg(found, runs, lines))
    tally, detail = rule_tally(found, runs, row_categories if row_categories is not None else load_row_categories(par_root, lines), lines)
    put("readout_tally.csv", tally)
    put("readout_tally_detail.csv", detail)
    put("readout_items.csv", readout_items(found, runs, B, lines))
    put("readout_plates.csv", readout_plates(items, found, plates, runs, B, lines))
    res = {"B": B, "module_sha256": module_sha256(), "written": written, "gates_sha256": sha256_file(gp), "open_choices": [list(x) for x in OPEN_CHOICES]}
    _write_json(out / "readouts.json", res)
    log("read-outs written: " + ", ".join(sorted(written)))
    return res


# ------------------------------------------------------------------------------------------------------------------ command line
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("gates", "readouts", "run"):
        p = sub.add_parser(name)
        p.add_argument("--items", type=Path, required=True)
        p.add_argument("--plates", type=Path, required=True)
        p.add_argument("--ids", type=Path, required=True)
        p.add_argument("--par-root", type=Path, required=True, help="the export of the parallel session's code at the frozen commit")
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--root", default=None)
        if name != "readouts":
            p.add_argument("--lines", default=",".join(LINES))
            p.add_argument("--repo", type=Path, default=None, help="repository for the blob check of the export (optional)")
            p.add_argument("--wiring-variant", default="as_written", choices=("as_written", "kind_consistent"), help="the gate that stops the run; as_written is the specification")
        if name != "gates":
            p.add_argument("--B", type=int, default=B_DEFAULT)
    a = ap.parse_args(argv)
    try:
        if a.cmd in ("gates", "run"):
            run_gates(a.items, a.plates, a.ids, a.par_root, a.out, root=a.root, lines=tuple(a.lines.split(",")), repo=a.repo, wiring_variant=a.wiring_variant)
        if a.cmd in ("readouts", "run"):
            run_readouts(a.out, a.items, a.plates, a.ids, a.par_root, root=a.root, B=a.B)
    except GateError as e:
        print(f"S18 STOPPED: {e}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
