"""PAR/kcal stage K10a: `par_kcal_lines`, the batch pricing command for MAIN's sealed evaluation: three descriptive lines of this track, one fixed interface.

The lines (labels as MAIN uses them; none of them changes the shipped pipeline):
  v1   version 1 as frozen (par_kcal_price.price_modes, mode dsh, table of results/par_kcal/frozen/): a name has a row only by equality of the normalised strings.
  v2   version 2 as frozen (par_kcal_v2.price_modes_v2, mode dsh, steps (a) and (b), table of results/par_kcal/v2/): equals the shipped rule for items whose category has
       no version-2 row.  The alias map of step (b) is used only when --aliases is given.
  loo  measured category density, leave-one-object-out: the item is priced by the recipe of version 2 with a table built by the FROZEN par_kcal_v2.build_table_v2 from all
       pool objects except the item's own object.  A new object of a known category, not a new family; not a frozen version.

Commands (python pipeline/eval/par_kcal_lines.py ... or python -m eval.par_kcal_lines ..., PYTHONPATH = checkout root and root/pipeline, or none: the module adds them):
  price --line v1|v2|loo --in items.csv --out priced.csv [--aliases aliases.csv] [--pack PACK.json]
        in: row_id, name, volume_ml, object_id (object_id only for loo)   out: row_id, mass_g, kcal, kcal_lo, kcal_hi, rule
  pack --dry --out PATH           the 243 allowed pool objects (the pool is read only through par_kcal_v2.read_pool_v2; the 102 ids of results/par_kcal/heldout2/ids_102.json
                                  are a forbidden list, checked before the pool is opened): the full table and one table per left-out object, as ONE compact json with its sha256 beside it
  pack --real --out PATH          the same for all 345 pool objects; REFUSES (status 2, nothing read) unless the one-time reading has happened: see `pack_real`.  Never run by the
                                  worker who wrote this file.
  self-test [--pack PACK.json] [--record]   prices the committed input with every line and compares the sha256 of the outputs with the committed constants

Exit status: 0 done, 1 a gate or the self-test differs, 2 a refusal (the reason is printed; nothing was written).

About `open3d`.  The frozen module pipeline/foodscan/volume.py imports the package `open3d` at module level without using it on the pricing path (the mass rule that this command calls
is arithmetic).  When the package is NOT installed, this file puts an empty stand-in module named `open3d` into sys.modules before it imports anything frozen, so that the import
succeeds; any use of the stand-in other than the module machinery's own probes of `__xxx__` names raises an error that says "par_kcal_lines: open3d placeholder; the pricing path must not use
open3d".  With the package installed nothing is replaced.  The environment variable PAR_KCAL_LINES_FORCE_PLACEHOLDER=1 installs the stand-in even when the package exists (used only by
gate 8 and a test: the output bytes must not depend on the package).  No frozen file is edited.
"""
from __future__ import annotations

import os
import sys
import types

O3D_MESSAGE = "par_kcal_lines: open3d placeholder; the pricing path must not use open3d"
FORCE_PLACEHOLDER_ENV = "PAR_KCAL_LINES_FORCE_PLACEHOLDER"


class _Open3dPlaceholder(types.ModuleType):
    """Empty stand-in for the package `open3d`: every attribute that is not a module-machinery name (`__xxx__`) fails loudly."""

    def __getattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(f"module 'open3d' has no attribute {name!r} ({O3D_MESSAGE})")
        raise RuntimeError(f"{O3D_MESSAGE} (the attribute {name!r} was asked for)")


def install_open3d_placeholder(force=None) -> bool:
    """Puts the stand-in into sys.modules when `import open3d` fails (or, with force=True or PAR_KCAL_LINES_FORCE_PLACEHOLDER=1, always) and returns True; returns False and changes
    nothing when the real package imports."""
    if force is None:
        force = os.environ.get(FORCE_PLACEHOLDER_ENV) == "1"
    if not force:
        try:
            import open3d  # noqa: F401
            return False
        except Exception:                                    # not installed, or an installation whose libraries do not load
            pass
    for k in [k for k in sys.modules if k == "open3d" or k.startswith("open3d.")]:
        del sys.modules[k]
    sys.modules["open3d"] = _Open3dPlaceholder("open3d")
    return True


O3D_PLACEHOLDER_ACTIVE = install_open3d_placeholder()      # BEFORE the first frozen import below

import argparse  # noqa: E402
import csv  # noqa: E402
import dataclasses  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

_ROOT = Path(__file__).resolve().parents[2]
for _p in (_ROOT / "pipeline", _ROOT):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))

from eval import par_kcal_heldout as H  # noqa: E402
from eval import par_kcal_price as P  # noqa: E402
from eval import par_kcal_truth as T  # noqa: E402
from eval import par_kcal_v2 as V  # noqa: E402

ROOT = V.ROOT
LINES_DIR = ROOT / "results" / "par_kcal" / "lines"
SELFTEST_IN = LINES_DIR / "selftest_in.csv"
SELFTEST_ALIASES = LINES_DIR / "selftest_aliases.csv"
SELFTEST_HASHES = LINES_DIR / "selftest_hashes.json"
DEFAULT_REAL_PACK = LINES_DIR / "pack_345.json"
HELDOUT2_DIR = ROOT / "results" / "par_kcal" / "heldout2"
IDS_102_JSON = HELDOUT2_DIR / "ids_102.json"
IDS_102_SHA256 = "3fabaf7d02d92a3bde2a318a4531a4c1679b1fdd8c7decb761f7a4c9886c9361"   # sha256 of the FILE ids_102.json (the same constant as IDS_SHA256 of par_kcal_heldout2)
GO_TXT = HELDOUT2_DIR / "GO.txt"
RUN_JSON = HELDOUT2_DIR / "run.json"
LOO_DIR = HELDOUT2_DIR / "loo"

LINES = ("v1", "v2", "loo")
IN_COLS = ("row_id", "name", "volume_ml", "object_id")
OUT_COLS = ("row_id", "mass_g", "kcal", "kcal_lo", "kcal_hi", "rule")
PACK_FORMAT = "par_kcal_lines pack, version 1"
SELFTEST_FORMAT = "par_kcal_lines selftest hashes, version 1"
RECIPE_TEXT = ("par_kcal_v2.build_table_v2(objects, exclude_ids=(object_id,)) with its default population flag mass_ok; the table without an object that is not in the training "
               "population (flagged cat_density, or without a sheet weight or volume) is the full table")
TABLE_KEYS = ("rows", "t2", "s2", "n_objects", "n_categories")
TOL_LOO = 1e-9                                           # scaled tolerance of the consistency gate of the real pack


class LinesError(Exception):
    """A refusal: the reason is printed and the exit status is 2; nothing was written."""


class GateFailure(Exception):
    """A gate of this command differs: the exit status is 1."""


# ================================================================ small helpers =====================================================================
def _num(x) -> str:
    """Fixed number format of every output: 12 significant digits (the text does not depend on last-bit differences of the math library); None and non-finite numbers are empty."""
    if x is None:
        return ""
    x = float(x)
    if not math.isfinite(x):
        return ""
    s = format(x, ".12g")
    return "0" if s in ("0", "-0") else s


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _read_csv(path) -> tuple:
    """(field names, rows as dicts) of a csv file read as bytes (a leading byte order mark is dropped)."""
    text = Path(path).read_bytes().decode("utf-8-sig")
    rd = csv.DictReader(io.StringIO(text, newline=""))
    return list(rd.fieldnames or []), list(rd)


def _scaled(a, b) -> float:
    return abs(a - b) / max(1.0, abs(a), abs(b))


_VOL_RE = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?\Z", re.ASCII)


def parse_volume(text):
    """The volume in mL, or None for an empty text, a text that is not a plain decimal number, a non-finite number or a number that is not positive."""
    t = (text or "").strip()
    if not _VOL_RE.match(t):
        return None
    v = float(t)
    return v if (math.isfinite(v) and v > 0.0) else None


# ================================================================ the input =========================================================================
def read_items(path, line) -> list:
    """Items of an input csv in file order: dicts row_id, name, volume_text, object_id.  Columns row_id, name and volume_ml are required, object_id too for loo (a missing column would
    silently price every item with the full table).  An empty or repeated row_id is refused."""
    fields, rows = _read_csv(path)
    need = ["row_id", "name", "volume_ml"] + (["object_id"] if line == "loo" else [])
    missing = [c for c in need if c not in fields]
    if missing:
        raise LinesError(f"{path}: missing column(s) {missing}; the input columns are {list(IN_COLS)} (object_id is needed by --line loo only)")
    items, seen, dup = [], set(), []
    for i, r in enumerate(rows, start=1):
        rid = r.get("row_id") or ""
        if not rid.strip():
            raise LinesError(f"{path}: row {i} has an empty row_id")
        if rid in seen:
            dup.append(rid)
        seen.add(rid)
        items.append({"row_id": rid, "name": r.get("name") or "", "volume_text": r.get("volume_ml") or "", "object_id": (r.get("object_id") or "").strip()})
    if dup:
        raise LinesError(f"{path}: row_id is not unique (first repeated: {sorted(set(dup))[:5]})")
    return items


# ================================================================ the pack ==========================================================================
def sidecar_path(p) -> Path:
    return Path(str(p) + ".sha256")


def expand_rows(full_rows: dict, entry: dict) -> dict:
    """The rows of the table without one object: the full table's rows, minus entry['drop'], with the fields of entry['rows'] written over them (a key that the full table does
    not hold is taken as a complete row)."""
    rows = {k: dict(v) for k, v in full_rows.items()}
    for k in entry.get("drop", ()):
        del rows[k]
    for k, fields in entry.get("rows", {}).items():
        if k in rows:
            rows[k].update(fields)
        else:
            rows[k] = dict(fields)
    return rows


def expand_table(full: dict, entry: dict) -> dict:
    """The five TABLE_KEYS of the table without one object from the full table and the entry of the pack (an empty entry is the full table)."""
    out = {k: entry.get(k, full[k]) for k in TABLE_KEYS if k != "rows"}
    out["rows"] = expand_rows(full["rows"], entry)
    return out


def table_entry(full: dict, t: dict) -> dict:
    """The compact entry of a table `t` (the TABLE_KEYS of a build_table_v2 result) against the full table: scalar fields that differ, the rows that were dropped, and for rows that
    differ only the fields that differ.  Equality is exact."""
    entry = {k: t[k] for k in TABLE_KEYS if k != "rows" and t[k] != full[k]}
    drop = sorted(k for k in full["rows"] if k not in t["rows"])
    changed = {}
    for k, r in t["rows"].items():
        base = full["rows"].get(k)
        if base is None:
            changed[k] = dict(r)
        else:
            d = {f: v for f, v in r.items() if f not in base or base[f] != v}
            if d:
                changed[k] = d
    if drop:
        entry["drop"] = drop
    if changed:
        entry["rows"] = changed
    return entry


def _table_keys_of(t: dict) -> dict:
    return {k: t[k] for k in TABLE_KEYS}


def pack_text(pack: dict) -> str:
    """The pack as written: sorted keys, no spaces, one line, ascii, a final newline (floats by repr, which round-trips)."""
    return json.dumps(pack, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n"


def build_pack(objects, all_ids, kind: str, frozen_info: dict, extra: dict | None = None) -> tuple:
    """The pack of `objects` (object dicts with truth, as `assemble_objects` returns them) for the ids `all_ids` (every id that may be named as object_id; ids without truth are not in
    `objects` and have the full table).  The tables are built by the FROZEN par_kcal_v2.build_table_v2 and every compact entry is PROVED equal to the table it stands for: expanded
    from the entry in memory and again from the json text that is returned.  Returns (pack dict, text, proof dict)."""
    all_ids = sorted(str(i) for i in all_ids)
    by_id = {str(o["id"]): o for o in objects}
    stray = sorted(set(by_id) - set(all_ids))
    if stray:
        raise ValueError(f"{len(stray)} object(s) are not among the ids of the pack (first: {stray[0]})")
    full_t = V.build_table_v2(objects)
    for r in full_t["rows"].values():
        if any(ch in str(r["name"]) for ch in "|\n\r"):
            raise ValueError(f"the row name {r['name']!r} holds a character that the rule text of the output reserves")
    full = _table_keys_of(full_t)
    train = set(full_t["object_ids"])
    direct, without = {}, {}
    for oid in all_ids:
        if oid in by_id:
            t = _table_keys_of(V.build_table_v2(objects, exclude_ids=[oid]))
            direct[oid] = t
            entry = table_entry(full, t)
            if oid not in train and entry:
                raise AssertionError(f"{oid} is not in the training population but removing it changes the table")
        else:
            direct[oid], entry = full, {}
        if expand_table(full, entry) != direct[oid]:
            raise AssertionError(f"the compact entry of {oid} does not expand to its table")
        without[oid] = entry
    pack = {"format": PACK_FORMAT, "kind": kind, "recipe": RECIPE_TEXT, "population_flag": "mass_ok", "frozen": dict(frozen_info), "n_objects": len(all_ids), "object_ids": all_ids,
            "object_ids_sha256": V.ids_sha256(all_ids), "train_object_ids": list(full_t["object_ids"]), "no_truth_ids": sorted(set(all_ids) - set(by_id)), "full": full, "without": without}
    if extra:
        pack["extra"] = extra
    text = pack_text(pack)
    back = json.loads(text)
    for oid in all_ids:
        if expand_table(back["full"], back["without"][oid]) != direct[oid]:
            raise AssertionError(f"the pack text does not give back the table without {oid}")
    sizes = [len(json.dumps(e, separators=(",", ":"))) for e in without.values()]
    proof = {"tables_proved_equal": len(all_ids), "entries_empty": sum(1 for e in without.values() if not e), "rows_in_full_table": len(full["rows"]),
             "rows_changed_total": sum(len(e.get("rows", {})) for e in without.values()), "rows_dropped_total": sum(len(e.get("drop", [])) for e in without.values()),
             "largest_entry_bytes": max(sizes) if sizes else 0, "bytes": len(text.encode("utf-8"))}
    return pack, text, proof


def write_pack(path, text: str) -> str:
    """Writes the pack text and, beside it, `<path>.sha256` ('<sha256>  <file name>'); returns the sha256."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    raw = text.encode("utf-8")
    sha = _sha256_bytes(raw)
    p.write_bytes(raw)
    sidecar_path(p).write_bytes(f"{sha}  {p.name}\n".encode("utf-8"))
    return sha


class Pack:
    """A pack read back: the full table's rows and, per left-out object, the rows of its table (expanded once, on demand)."""

    def __init__(self, data: dict, sha256: str, path=None):
        self.data, self.sha256, self.path = data, sha256, path
        self._cache: dict = {}

    @property
    def ids(self) -> frozenset:
        return frozenset(self.data["without"])

    def rows_for(self, object_id: str) -> tuple:
        """(rows, tag) for an object id: '' gives the full table (tag 'full'); an id that the pack does not hold raises KeyError."""
        if not object_id:
            return self.data["full"]["rows"], "full"
        if object_id not in self._cache:
            self._cache[object_id] = expand_rows(self.data["full"]["rows"], self.data["without"][object_id])
        return self._cache[object_id], f"without:{object_id}"


def load_pack(path) -> Pack:
    """Reads a pack; it must have its `<path>.sha256` beside it and the sha256 must match the file."""
    p = Path(path)
    if not p.is_file():
        raise LinesError(f"the pack {p} does not exist (the pack of all 345 pool objects is made after the one-time reading: see the README)")
    side = sidecar_path(p)
    if not side.is_file():
        raise LinesError(f"{side} is missing: a pack is used only together with its sha256 file")
    parts = side.read_text().split()
    raw = p.read_bytes()
    sha = _sha256_bytes(raw)
    if not parts or parts[0] != sha:
        raise LinesError(f"the pack {p} does not match its sha256 file")
    try:
        data = json.loads(raw.decode("utf-8"))
    except ValueError as e:
        raise LinesError(f"the pack {p} is not valid json: {e}") from e
    if not isinstance(data, dict) or data.get("format") != PACK_FORMAT:
        raise LinesError(f"{p} is not a pack of this command (format {data.get('format')!r} instead of {PACK_FORMAT!r})" if isinstance(data, dict) else f"{p} is not a pack")
    for k in ("full", "without", "object_ids"):
        if k not in data:
            raise LinesError(f"the pack {p} has no field {k!r}")
    if set(data["without"]) != set(data["object_ids"]):
        raise LinesError(f"the pack {p}: the ids of its tables differ from its list of object ids")
    return Pack(data, sha, str(p))


# ================================================================ pricing ===========================================================================
class Frozen:
    """The validated frozen inputs of one line: version 1's tables and half-widths for v1, version 2's half-widths (and, for v2, its table) for v2 and loo."""

    def __init__(self, line: str):
        self.line = line
        self.fz = H.validate_freeze()
        self.v2 = None
        if line == "v1":
            self.table = json.loads(H.TABLE_JSON.read_text())
            self.hw = json.loads(H.HALFWIDTHS_JSON.read_text())
        else:
            self.v2 = V.verify_v2()
            self.table = P.load_table(V.V2_TABLE_JSON, V.V2_TABLE_SHA) if line == "v2" else None
            self.hw = json.loads(V.V2_HALFWIDTHS_JSON.read_text())


def frozen_hashes(fz, v2: dict) -> dict:
    """What a pack records about the frozen recipe it was built with: the sha256 of FREEZE.json, of FREEZE_V2.json and of par_kcal_v2.py (the module that holds `build_table_v2`)."""
    return {"FREEZE.json_sha256": fz.sha256, "FREEZE_V2.json_sha256": v2["freeze_file_sha256"], "par_kcal_v2.py_sha256": H.sha256_file(Path(V.__file__))}


def hermetic() -> dict:
    """No LLM endpoint and no cached LLM answer can reach the kcal fallback: the effect of the frozen batch command's `par_kcal_rows.hermetic(None)` without importing that module (it imports
    pandas, which nothing else on this path needs).  OPENAI_BASE_URL and OPENAI_API_KEY are removed and KCAL_FALLBACK_CACHE points to the path that par_kcal_truth keeps for it, which must not
    exist (the frozen batch command ends with another path that does not exist either: the result does not depend on the name)."""
    os.environ.pop("OPENAI_BASE_URL", None)
    os.environ.pop("OPENAI_API_KEY", None)
    p = Path(T.KCAL_CACHE_UNUSED)
    if p.exists():
        raise LinesError(f"{p} exists: the kcal fallback cache path must not exist (nothing cached, nothing written)")
    os.environ["KCAL_FALLBACK_CACHE"] = str(p)
    return {"OPENAI_BASE_URL_set": False, "KCAL_FALLBACK_CACHE": str(p)}


def _rule(res: dict, step: str, rowname) -> str:
    if res["density_source"] == "row":
        return f"row:{rowname}|step:{step}|n:{res['row_n']}"
    return "shipped rule"


def _blank(rule: str) -> dict:
    return {"mass": None, "kcal": None, "kcal_lo": None, "kcal_hi": None, "rule": rule}


def price_items(items, line: str, aliases=None, pack: Pack | None = None, frozen: Frozen | None = None) -> list:
    """The priced rows (raw numbers and the rule text) of `items` for a line, in input order.  mass = the frozen function in mode dsh at the given volume; kcal = that mass with the shipped
    lookup E0 (kcal_e0 of the frozen function); kcal_lo and kcal_hi = [kcal exp(-h), kcal exp(h)] with h = the frozen 80 % half-width of quantity kcal_e0 for the density source that
    priced the row (stage residual at the true volume: density and kcal-per-100-g spread, no volume error).  An empty name or an unusable volume gives an empty row (rule `invalid name`
    or `invalid volume`).  For loo every non-empty object_id must be in the pack (LinesError otherwise, nothing is priced) and selects the table without that object."""
    if line not in LINES:
        raise LinesError(f"unknown line {line!r}; the lines are {LINES}")
    if line == "loo":
        if pack is None:
            raise LinesError("--line loo needs a pack")
        unknown = sorted({it["object_id"] for it in items if it["object_id"]} - pack.ids)
        if unknown:
            raise LinesError(f"{len(unknown)} object_id(s) are not in the pack {pack.path or ''} (first: {unknown[:10]}); the loo line never falls back to the full table for an id it does not hold")
    if line == "v1" and aliases:
        raise LinesError("version 1 resolves a name by exact match only: an alias file can be given for v2 and loo only")
    frozen = frozen or Frozen(line)
    if line == "loo" and pack.data.get("frozen") != frozen_hashes(frozen.fz, frozen.v2):
        raise LinesError(f"the pack {pack.path or ''} was built under other frozen files: FREEZE.json, FREEZE_V2.json or par_kcal_v2.py differ from the ones recorded in the pack")
    try:
        V._alias_map(aliases)                                                   # a conflicting alias is refused before anything is priced
    except ValueError as e:
        raise LinesError(str(e)) from e
    hermetic()                                                                  # no LLM endpoint, no cached answer can reach the kcal fallback (as in the frozen batch command)
    out, tables = [], {}
    with H.heldout_guards_lifted(frozen.fz):
        for i, it in enumerate(items, start=1):
            name = it["name"]
            if not name.strip():
                out.append(_blank("invalid name"))
                continue
            vol = parse_volume(it["volume_text"])
            if vol is None:
                out.append(_blank("invalid volume"))
                continue
            tag = ""
            try:
                if line == "v1":
                    res = P.price_modes(name, vol, frozen.table)["dsh"]
                    step = "a" if res["density_source"] == "row" else ""
                    rowname = frozen.table["rows"][res["key"]]["name"] if step else None
                else:
                    if line == "v2":
                        table = frozen.table
                    else:
                        if it["object_id"] not in tables:
                            rows, tag_ = pack.rows_for(it["object_id"])
                            tables[it["object_id"]] = ({"rows": rows, "version": f"loo {tag_}"}, tag_)
                        table, tag = tables[it["object_id"]]
                    res = V.price_modes_v2(name, vol, table, aliases)["dsh"]
                    step, rowname = res["resolve_step"] or "", res["row_name"]
                kcal = res["kcal_e0"]
                lo = hi = None
                if kcal is not None:
                    lo, hi = P.range_for(kcal, P.half_width_of(frozen.hw, "kcal_e0", res["density_source"]))
            except (ValueError, TypeError) as e:
                raise LinesError(f"row {i} (row_id {it['row_id']!r}, name {name!r}, volume_ml {it['volume_text']!r}): {e}") from e
            rule = _rule(res, step, rowname) + (f"|table:{tag}" if line == "loo" else "")
            out.append({"mass": res["mass_g"], "kcal": kcal, "kcal_lo": lo, "kcal_hi": hi, "rule": rule})
    return out


def render_priced(items, priced) -> bytes:
    """The output csv: the columns OUT_COLS, rows in input order, numbers by `_num`, '\\n' line ends, utf-8."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(OUT_COLS)
    for it, p in zip(items, priced):
        w.writerow([it["row_id"], _num(p["mass"]), _num(p["kcal"]), _num(p["kcal_lo"]), _num(p["kcal_hi"]), p["rule"]])
    return buf.getvalue().encode("utf-8")


def price_bytes(line, items, aliases=None, pack=None, frozen=None) -> bytes:
    return render_priced(items, price_items(items, line, aliases, pack, frozen))


def summarize(priced) -> dict:
    c = Counter()
    for p in priced:
        r = p["rule"]
        c["invalid" if r.startswith("invalid") else ("shipped rule" if r.startswith("shipped rule") else "row step " + r.split("|step:")[1][0])] += 1
    return dict(sorted(c.items()))


def cmd_price(line, in_path, out_path, aliases_path=None, pack_path=None) -> dict:
    items = read_items(in_path, line)
    aliases = V.read_alias_pairs(aliases_path) if aliases_path else None
    pack = None
    if line == "loo":
        pack = load_pack(pack_path or DEFAULT_REAL_PACK)
    priced = price_items(items, line, aliases, pack)
    raw = render_priced(items, priced)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(raw)
    return {"line": line, "rows": len(items), "by_rule": summarize(priced), "sha256": _sha256_bytes(raw), "out": str(out_path), "pack_sha256": pack.sha256 if pack else None}


# ================================================================ reading the pool: the packs =======================================================
@dataclasses.dataclass
class Ctx:
    """Every path and constant of the pack step (tests use temporary ones; the defaults are the real files)."""
    pool_path: Path = T.POOL_INDEX
    split_path: Path = T.SPLIT_V2
    heldout_path: Path = H.HELDOUT_IDS
    resid_csv: Path = V.V2_RESID_CSV
    ids102_path: Path = IDS_102_JSON
    ids102_sha256: str | None = IDS_102_SHA256
    ids102_count: int | None = 102
    allowed_sha256: str | None = V.ALLOWED_SHA256
    expected_counts: dict | None = dataclasses.field(default_factory=lambda: dict(V.EXPECTED_COUNTS))
    go_path: Path = GO_TXT
    run_json_path: Path = RUN_JSON
    loo_dir: Path = LOO_DIR


def read_ids_102(ctx: Ctx) -> list:
    """The ids (nothing else) of the 102 held-out objects; the file must be the one of amendment A5 (sha256 of the file)."""
    p = Path(ctx.ids102_path)
    raw = p.read_bytes()
    if ctx.ids102_sha256 is not None and _sha256_bytes(raw) != ctx.ids102_sha256:
        raise LinesError(f"{p}: the sha256 of the id list differs from the one fixed in the scorer (IDS_SHA256): it is not the list of amendment A5")
    ids = [str(o["id"]) for o in json.loads(raw.decode("utf-8"))["objects"]]
    if len(set(ids)) != len(ids):
        raise LinesError(f"{p}: duplicate ids")
    if ctx.ids102_count is not None and len(ids) != ctx.ids102_count:
        raise LinesError(f"{p}: {len(ids)} ids, expected {ctx.ids102_count}")
    return sorted(ids)


def origin_of_allowed(ctx: Ctx, forbidden) -> dict:
    """{id: origin} of the 243 allowed objects from the frozen residual file (columns id and origin), checked against the expected counts, the hard-coded sha256 of the allow-list and the
    ids of heldout_ids.json; the forbidden ids (the 102) must not be among them or among the ids of heldout_ids.json: PermissionError BEFORE any pool access."""
    fields, rows = _read_csv(ctx.resid_csv)
    if "id" not in fields or "origin" not in fields:
        raise LinesError(f"{ctx.resid_csv}: needs the columns id and origin")
    origin = {}
    for r in rows:
        if r["id"] in origin:
            raise LinesError(f"{ctx.resid_csv}: id {r['id']} twice")
        origin[r["id"]] = r["origin"]
    cnt = Counter(origin.values())
    if ctx.expected_counts is not None and dict(cnt) != dict(ctx.expected_counts):
        raise LinesError(f"the allow-list has {dict(cnt)}, expected {dict(ctx.expected_counts)}")
    if ctx.allowed_sha256 is not None and V.ids_sha256(origin) != ctx.allowed_sha256:
        raise LinesError("the allow-list differs from the hard-coded sha256")
    held = H.load_heldout_ids(ctx.heldout_path)
    held_ids = {str(e["id"]) for g in ("G1", "G2", "G3") for e in held[g]}
    if held_ids != {i for i, o in origin.items() if o != "development"}:
        raise LinesError("the ids of heldout_ids.json differ from the held-out origins of the residual file")
    bad = sorted((set(origin) | held_ids) & set(forbidden))
    if bad:
        raise PermissionError(f"{len(bad)} requested pool id(s) are on the forbidden list (first: {bad[0]}): nothing was read")
    return origin


def assemble_objects(origin: dict, ctx: Ctx) -> tuple:
    """The objects of `origin` (id -> origin label) through the allow-list reader of version 2 (`par_kcal_v2.read_pool_v2`, allow-list = exactly these ids) and the helpers of the frozen
    stages (par_kcal_heldout.build_objects: ONE family map over the categories present), with the fields that `par_kcal_v2.assemble_union` adds.  Returns (objects with truth, ids
    without a sheet weight or volume)."""
    allowed = frozenset(origin)
    recs = V.read_pool_v2(sorted(allowed), allowed, ctx.pool_path)
    if {r["id"] for r in recs} != set(allowed):
        raise AssertionError("the reader returned a different set of records than the ids asked for")
    flags = {r["id"]: V.parse_flags(r.pop("audit_flags")) for r in recs}
    objs, no_truth = H.build_objects(recs, split_path=ctx.split_path, group_of=origin)
    for o in objs:
        fl = flags[o["id"]]
        o["origin"] = origin[o["id"]]
        o["audit_flags"] = ";".join(sorted(fl))
        o["flag_cat_density"] = int("cat_density" in fl)
        o["flag_atwater"] = int("atwater" in fl)
        o["flag_fill"] = int("fill" in fl)
        o["mass_ok"] = int("cat_density" not in fl)
        o["primary_v1"] = int(not o["mass_suspect"])
    return objs, sorted(str(r["id"]) for r in no_truth)


def _frozen_info() -> tuple:
    fz = H.validate_freeze()
    return fz, frozen_hashes(fz, V.verify_v2())


def _check_ledger(want) -> list:
    got = sorted(V.requested_ids())
    if got != sorted(want):
        raise AssertionError(f"the ledger of the reader holds {len(got)} ids, expected {len(want)}")
    return got


def pack_dry(ctx: Ctx, out_path) -> dict:
    """The dry pack of the 243 allowed objects.  The 102 ids are a forbidden list checked before the pool is opened; afterwards the ledger of the reader must hold exactly the 243 ids."""
    forbidden = read_ids_102(ctx)
    _, finfo = _frozen_info()
    origin = origin_of_allowed(ctx, forbidden)
    V.reset_requests()
    objs, no_truth = assemble_objects(origin, ctx)
    ledger = _check_ledger(origin)
    if set(ledger) & set(forbidden):
        raise AssertionError("the ledger of the reader holds an id of the 102")
    pack, text, proof = build_pack(objs, list(origin), "dry", finfo, extra={"note": "dry pack: the 243 objects of version 2's universe (the 102 held-out objects are not in it)"})
    sha = write_pack(out_path, text)
    return {"kind": "dry", "n_ids": len(origin), "n_objects_with_truth": len(objs), "no_truth": no_truth, "sha256": sha, "ledger_ids": ledger, "forbidden_in_ledger": 0, "proof": proof,
            "out": str(out_path), "bytes": proof["bytes"], "pack": pack}


def _real_refusals(ctx: Ctx, out_path, loo_file: str, id_col: str, mass_col: str) -> list:
    """Every reason why the real pack must not be made now (nothing is read from the pool here)."""
    why = []
    go = Path(ctx.go_path)
    if not go.is_file():
        why.append(f"{go} does not exist (the one-time reading of the 102 objects has not been released)")
    elif not go.read_text(errors="replace").strip():
        why.append(f"{go} is empty")
    rj = Path(ctx.run_json_path)
    if not rj.is_file():
        why.append(f"{rj} does not exist (the scorer's real run has not happened)")
    else:
        try:
            mode = json.loads(rj.read_text()).get("mode")
        except (ValueError, AttributeError):
            mode = None
        if mode != "real":
            why.append(f"{rj} does not say mode real (it says {mode!r})")
    ld = Path(ctx.loo_dir)
    ep = ld / loo_file
    if not ld.is_dir():
        why.append(f"{ld} does not exist (the real output of the leave-one-out endpoint is missing)")
    elif not ep.is_file():
        why.append(f"{ep} does not exist (the leave-one-out endpoint's object file; the exact name is in the status file of K9a3: pass --loo-file)")
    else:
        fields = _read_csv(ep)[0]
        miss = [c for c in (id_col, mass_col) if c not in fields]
        if miss:
            why.append(f"{ep} has no column(s) {miss} (columns: {fields}); pass --loo-id-col and --loo-mass-col")
    if Path(out_path).exists() or sidecar_path(out_path).exists():
        why.append(f"{out_path} (or its sha256 file) already exists: a pack is never overwritten")
    return why


def check_endpoint(pack: Pack, objs, ids102, endpoint_csv, id_col: str, mass_col: str, tol: float = TOL_LOO) -> dict:
    """Consistency gate of the real pack: every object of the 102 that has truth and a value in the endpoint's object file, priced through the loo line at its pool name and mesh volume,
    equals that value within `tol` (scaled by max(1, |a|, |b|)).  Fails when nothing could be compared."""
    fields, rows = _read_csv(endpoint_csv)
    theirs = {r[id_col]: r[mass_col] for r in rows}
    by_id = {str(o["id"]): o for o in objs}
    ids = [i for i in sorted(ids102) if i in by_id]
    items = [{"row_id": i, "name": by_id[i]["name"], "volume_text": repr(float(by_id[i]["volume_ml"])), "object_id": i} for i in ids]
    priced = price_items(items, "loo", None, pack)
    compared, worst, worst_id, bad, missing = 0, 0.0, None, [], []
    for it, p in zip(items, priced):
        raw = theirs.get(it["row_id"])
        if raw in (None, ""):
            missing.append(it["row_id"])
            continue
        a, b = float(p["mass"]), float(raw)
        d = _scaled(a, b)
        compared += 1
        if d > worst:
            worst, worst_id = d, it["row_id"]
        if not d <= tol:
            bad.append(it["row_id"])
    res = {"objects_with_truth": len(ids), "compared": compared, "missing_in_endpoint_file": len(missing), "largest_scaled_difference": worst, "at": worst_id, "tolerance": tol,
           "differing": bad, "pass": bool(compared > 0 and not bad)}
    return res


def pack_real(ctx: Ctx, out_path, loo_file: str = "objects.csv", id_col: str = "id", mass_col: str = "mass_L") -> dict:
    """The real pack: all 345 pool objects (the 243 of version 2's universe and the 102).  REFUSES (LinesError, nothing read from the pool) unless ALL of these hold: GO.txt exists and is
    not empty; run.json says mode real; the directory of the real leave-one-out endpoint holds its object file with the id and mass columns; the id list is the one of A5; the freeze
    files are valid; the output does not exist.  After writing the pack (and its sha256 file) it prices the 102 objects through the loo line and compares with the endpoint's object
    file (`check_endpoint`); a failed gate renames the pack to `<out>.failed` and removes its sha256 file, so that no `price` can use it, and raises GateFailure."""
    why = _real_refusals(ctx, out_path, loo_file, id_col, mass_col)
    if why:
        raise LinesError("the real pack is refused: " + "; ".join(why))
    ids102 = read_ids_102(ctx)
    _, finfo = _frozen_info()
    origin = origin_of_allowed(ctx, forbidden=())
    clash = sorted(set(origin) & set(ids102))
    if clash:
        raise LinesError(f"{len(clash)} id(s) of the 102 are also in the 243 (first: {clash[0]})")
    origin.update({i: "H2" for i in ids102})
    V.reset_requests()
    objs, no_truth = assemble_objects(origin, ctx)
    ledger = _check_ledger(origin)
    pack, text, proof = build_pack(objs, list(origin), "real", finfo, extra={"note": "real pack: the 243 objects of version 2's universe and the 102 held-out objects; fitted on every pool object except the one left out"})
    sha = write_pack(out_path, text)
    try:
        gate = check_endpoint(load_pack(out_path), objs, ids102, Path(ctx.loo_dir) / loo_file, id_col, mass_col)
    except (ValueError, KeyError, LinesError) as e:                              # an unreadable endpoint file is a failed gate too: the pack must not stay usable
        gate = {"pass": False, "error": f"{type(e).__name__}: {e}"}
    rep = {"kind": "real", "n_ids": len(origin), "n_objects_with_truth": len(objs), "no_truth": no_truth, "sha256": sha, "ledger_ids": len(ledger), "proof": proof, "out": str(out_path),
           "bytes": proof["bytes"], "consistency_gate": gate}
    if not gate["pass"]:
        Path(out_path).rename(str(out_path) + ".failed")
        sidecar_path(out_path).unlink()
        raise GateFailure(f"the consistency gate against the leave-one-out endpoint failed: {json.dumps(gate)}; the pack was renamed to {out_path}.failed")
    return rep


# ================================================================ self-test =========================================================================
@dataclasses.dataclass
class SelfPaths:
    inp: Path = SELFTEST_IN
    aliases: Path = SELFTEST_ALIASES
    hashes: Path = SELFTEST_HASHES


def selftest_outputs(paths: SelfPaths, pack: Pack | None) -> dict:
    """The output bytes of every line on the self-test input (v2 and loo with the example alias file)."""
    out = {}
    aliases = V.read_alias_pairs(paths.aliases)
    out["v1"] = price_bytes("v1", read_items(paths.inp, "v1"))
    out["v2"] = price_bytes("v2", read_items(paths.inp, "v2"), aliases)
    if pack is not None:
        out["loo"] = price_bytes("loo", read_items(paths.inp, "loo"), aliases, pack)
    return out


def run_selftest(pack_path=None, record: bool = False, paths: SelfPaths | None = None) -> dict:
    """Compares the sha256 of the outputs on the committed input with the committed constants.  v1 and v2 always; loo only with a pack whose sha256 has an entry in the hash file (without
    an entry it is reported as not checked).  With `record`, entries that are absent are ADDED (an existing entry is never changed: a difference stays a failure).  Returns the report."""
    paths = paths or SelfPaths()
    pack = load_pack(pack_path) if pack_path else None
    hashes = json.loads(Path(paths.hashes).read_text()) if Path(paths.hashes).is_file() else {"format": SELFTEST_FORMAT, "lines": {}, "loo": {}}
    in_sha, al_sha = _sha256_bytes(Path(paths.inp).read_bytes()), _sha256_bytes(Path(paths.aliases).read_bytes())
    rep = {"input_sha256": in_sha, "aliases_sha256": al_sha, "lines": {}, "ok": True, "recorded": []}
    for key, now in (("input", in_sha), ("aliases", al_sha)):
        if key in hashes and hashes[key]["sha256"] != now:
            rep["ok"] = False
            rep[f"{key}_file"] = "DIFFERS from the committed sha256"
        elif key not in hashes and record:
            hashes[key] = {"file": Path(paths.inp if key == "input" else paths.aliases).name, "sha256": now}
            rep["recorded"].append(key)
    outs = selftest_outputs(paths, pack)
    for line, raw in outs.items():
        sha = _sha256_bytes(raw)
        want = hashes["lines"].get(line) if line != "loo" else (hashes["loo"].get(pack.sha256) or {}).get("output_sha256")
        r = {"sha256": sha, "committed": want, "rows": raw.count(b"\n") - 1}
        if want is None:
            if record:
                r["status"] = "recorded"
                if line == "loo":
                    hashes["loo"][pack.sha256] = {"pack": pack.data.get("kind"), "output_sha256": sha}
                else:
                    hashes["lines"][line] = sha
                rep["recorded"].append(line)
            elif line == "loo":
                r["status"] = "no committed hash for this pack: not checked (self-test --record --pack ... adds it)"
            else:
                r["status"] = "NO COMMITTED HASH"
                rep["ok"] = False
        elif want == sha:
            r["status"] = "ok"
        else:
            r["status"] = "DIFFERS"
            rep["ok"] = False
        rep["lines"][line] = r
    if record and rep["recorded"] and rep["ok"]:
        hashes["format"] = SELFTEST_FORMAT
        Path(paths.hashes).write_bytes((json.dumps(hashes, indent=1, sort_keys=True) + "\n").encode("utf-8"))
    return rep


# ================================================================ command line ======================================================================
def environment_line() -> str:
    """One line for stderr: the interpreter, numpy and whether the stand-in for open3d is installed (the output bytes do not depend on any of them)."""
    import numpy as np
    return (f"par_kcal_lines: python {sys.version.split()[0]}, numpy {np.__version__}, open3d stand-in {'INSTALLED (the pricing path does not use the package)' if O3D_PLACEHOLDER_ACTIVE else 'not installed'}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="PAR/kcal batch pricing for MAIN's sealed evaluation: the lines v1, v2 and loo (par_kcal_lines)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("price", help="price a csv of items with one line")
    p.add_argument("--line", required=True, choices=list(LINES))
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--aliases", default=None, help="csv with the columns alias,row_name (v2 and loo only)")
    p.add_argument("--pack", default=None, help=f"pack of the loo line (default {DEFAULT_REAL_PACK.relative_to(ROOT)})")
    k = sub.add_parser("pack", help="build the pack of leave-one-object-out tables")
    g = k.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry", action="store_true", help="the 243 allowed objects")
    g.add_argument("--real", action="store_true", help="all 345 pool objects; refuses unless the one-time reading has happened")
    k.add_argument("--out", required=True)
    k.add_argument("--loo-file", default="objects.csv", help="real: the endpoint's object file in results/par_kcal/heldout2/loo/ (K9a3's design: objects.csv)")
    k.add_argument("--loo-id-col", default="id")
    k.add_argument("--loo-mass-col", default="mass_L", help="real: the column of the leave-one-out mass (K9a3's design: mass_L)")
    s = sub.add_parser("self-test", help="price the committed input and compare the sha256 of the outputs with the committed constants")
    s.add_argument("--pack", default=None)
    s.add_argument("--record", action="store_true", help="add the entries that are absent from the hash file (never changes an existing one)")
    a = ap.parse_args(argv)
    try:
        print(environment_line(), file=sys.stderr)
        if a.cmd == "price":
            r = cmd_price(a.line, a.inp, a.out, a.aliases, a.pack)
            print(f"priced {r['rows']} rows with line {r['line']}: {r['by_rule']}; sha256 of the output {r['sha256']}; written to {r['out']}")
            return 0
        if a.cmd == "pack":
            if a.dry:
                r = pack_dry(Ctx(), a.out)
                print(f"dry pack: {r['n_ids']} ids, {r['n_objects_with_truth']} objects with truth, {r['bytes']} bytes, sha256 {r['sha256']}; every compact entry proved equal to its table "
                      f"({r['proof']['tables_proved_equal']} tables); reader ledger: {len(r['ledger_ids'])} ids, none of the 102; written to {r['out']}")
                return 0
            r = pack_real(Ctx(), a.out, a.loo_file, a.loo_id_col, a.loo_mass_col)
            print(f"real pack: {r['n_ids']} ids, {r['n_objects_with_truth']} objects with truth, {r['bytes']} bytes, sha256 {r['sha256']}; consistency gate: {json.dumps(r['consistency_gate'])}; written to {r['out']}")
            return 0
        r = run_selftest(a.pack, a.record)
        for line, v in r["lines"].items():
            print(f"self-test {line}: {v['status']} (sha256 {v['sha256']}, {v['rows']} rows)")
        if r["recorded"]:
            print(f"recorded: {r['recorded']}")
        print("self-test " + ("OK" if r["ok"] else "FAILED"))
        return 0 if r["ok"] else 1
    except GateFailure as e:
        print(f"GATE FAILED: {e}", file=sys.stderr)
        return 1
    except (LinesError, H.FreezeError, PermissionError, ValueError, KeyError, OSError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
