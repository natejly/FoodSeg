#!/usr/bin/env python3
"""thinprior: the thin-sheet prior table of full-plates stage 4A (track MAIN/fullplates; docs/FULL_PLATES_THIN.md section 0.2 and the planner's amendment A1).

WHAT IT IS.  A table, by food NAME, of whether the food is a thin sheet with air under it, and of its thickness, the height a piece reaches and its length, taken from two language models
(J1 = gpt-6-luna, J2 = gpt-6.2-sol, the judges registered for docs/NAMER2.md) that are given the name and nothing else.  Nothing in it comes from this project's data: no volume, no
scene, no image, no path, no number and no food of the project is in a request.  The prompt (PROMPT, equal byte for byte to the text between the code fences of 0.2) and the class rule
(first_failure, geometric means) are frozen by the declaration; this file only carries them out.

    python3 -m eval.thinprior names   [--out results/fullplates/thin/names.csv]       the distinct names with their source(s); reads ONLY the name columns
    python3 -m eval.thinprior ask     [--dry-run]                                     both models, every name; cache + ledger of this stage only; caps (below)
    python3 -m eval.thinprior export  [--out results/fullplates/thin/prior_answers.jsonl]   the raw answers from the cache: the committed record
    python3 -m eval.thinprior table   [--check]                                       prior_table.csv + prior_meta.json from names.csv and prior_answers.jsonl ONLY;
                                                                                      --check rebuilds the table and compares its sha256 (nothing is written)
    python3 -m eval.thinprior spend                                                   the project total from the ledgers found, and this stage's ledger
    prior_for(name)                                                                   the same frozen procedure for a NEW name: frozen table, then the cache, then a live call

(run from the repository root with PYTHONPATH=pipeline:.)

THE REQUEST.  One request per (name, model): the user message is PROMPT with {name} replaced by the name as written (surrounding white space stripped, nothing else), a JSON-object
response format, reasoning effort low, store false.  No instructions, no tools, no schema, no metadata.  TEMPERATURE: none is sent, because both models refuse the parameter (HTTP 400
"Unsupported parameter: 'temperature' is not supported with this model", committed in results/namejudge/api_probe.txt for gpt-6-luna and gpt-6.2-sol): the lowest temperature the model
accepts is its fixed default, and the reasoning effort is the variance control (as for the judges of the naming study).

THE REPEAT.  An answer that is not a JSON object with a boolean `sheet` (after stripping one markdown code fence) is repeated ONCE as a request of its own (the backend name differs, so the
cache key differs and the repeat really goes out); if the repeat cannot be parsed either the name counts as `sheet` false with the flag `unparsable`.

THE CLASS (0.2 as amended by A1).  A name is in S when BOTH models answer `sheet` true and `air_under` true, both give the three numeric fields (typical thickness, piece_max_dimension_mm,
piece_max_height_mm: finite numbers above 0), both typical thicknesses are at most 8 mm (inclusive), the two typical thicknesses differ by less than a factor of 2 (exclusive), and, by A1,
BOTH models give a `confidence` of at least 0.8 (inclusive; a missing or non-numeric confidence counts as 0).  t, H, L = the geometric means of the two typical thicknesses, of the two
heights and of the two lengths.  The class without the confidence condition (the rule as 0.2 wrote it) is the column `in_S_any` with its own t, H, L (the read-out variant T_any).

MONEY.  Cache and ledger: /home/nate/data/foodseg_main/thinprior/llm_cache/ (never the naming study's).  Before every batch the stage's ledger and the project total (all ledgers found under
/home/nate/data/foodseg_main) are read; the stage stops at 2.00 USD and the project at 70 USD (the owner's hard cap is 75), by an estimate of the batch (the measured mean per call of the
model times 1.5; before any measurement the worst case of the output limit); the client also stops a single call that would take the stage ledger to 2.00 USD.

KEY.  Read at run time, only when a request has to be sent, from the key file by name_judge.load_key (the environment is ignored), held in memory; never printed, logged, cached or written;
exception text goes through name_judge.scrub.  The tests use a fake key and a fake HTTP opener (no network).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import http.client
import io
import json
import math
import re
import sys
import threading
import time
import urllib.error
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from eval import name_judge as NJ  # noqa: E402  (load_key, scrub: the project's key policy, one copy; load_judges: the registration of J1 and J2)
from tools import kcalpath_llm as L  # noqa: E402  (OpenAIResponsesBackend, LLMClient with request cache and ledger, cost_usd, ledger_total)

REPO = HERE.parents[2]
THIN = REPO / "results" / "fullplates" / "thin"
NAMES_CSV = THIN / "names.csv"
ANSWERS_JSONL = THIN / "prior_answers.jsonl"
TABLE_CSV = THIN / "prior_table.csv"
META_JSON = THIN / "prior_meta.json"
DOC = REPO / "docs" / "FULL_PLATES_THIN.md"
DATA_ROOT = Path("/home/nate/data/foodseg_main")
CACHE_DIR = DATA_ROOT / "thinprior" / "llm_cache"            # THIS stage's own request cache and ledger (never the naming study's)
LEDGER_GLOBS = ("*/llm_cache/ledger.jsonl", "*/*/llm_cache/ledger.jsonl")      # under DATA_ROOT: every ledger of the project that spent on the key

# ------------------------------------------------------------------------------------------------------------------ names
TRUTH_SOURCE = ("results/fullplates/stage3/rows_slim3.csv.gz", "name")
CHAIN_SOURCES = tuple((f"results/fullplates/stage2/tv_rows_{s}.csv", "item_name") for s in ("val", "s1_main", "s1_v3b"))
SOURCE_ORDER = ("truth", "chain")

# ------------------------------------------------------------------------------------------------------------------ the declared procedure
JUDGES = {"J1": "gpt-6-luna", "J2": "gpt-6.2-sol"}           # docs/NAMER2.md 0.6; checked against results/namejudge/judges.json by check_registration
EFFORT = "low"                                                # the judges' reasoning effort
TEMPERATURE = None                                            # not sent: both models refuse the parameter (see the module docstring)
TEMPERATURE_NOTE = ("not sent: both models refuse the parameter (HTTP 400 'Unsupported parameter: temperature', results/namejudge/api_probe.txt); "
                    "the variance control is the reasoning effort, low")
RESPONSE_FORMAT = {"type": "json_object"}                     # "JSON answer": the API-level JSON mode, which adds nothing to the prompt
MAX_OUTPUT_TOKENS = 6000                                      # reasoning tokens count against it
THICKNESS_MAX_MM = 8.0                                        # 0.2: both typical thicknesses at most this (inclusive)
RATIO_BELOW = 2.0                                             # 0.2: the two typical thicknesses differ by less than this factor (exclusive)
CONFIDENCE_MIN = 0.8                                          # amendment A1: both models' confidence at least this (inclusive)
NUMERIC = ("thk_typ", "dim_mm", "height_mm")                  # the three numeric fields of 0.2

STAGE_CAP_USD = 2.00                                          # 0.2: spending cap of the stage
PROJECT_STOP_USD = 70.0                                       # the planner's stop (the owner's hard cap is 75 USD)
SAFETY = 1.5
MIN_MEASURED = 10                                             # calls of a model in the ledger before its measured mean replaces the worst case
BATCH_NAMES = 8
WORKERS = 4
BREAKER_MIN = 5                                               # a batch of at least this many calls that ALL fail stops the run
HARD_STATUSES = (400, 401, 403, 404, 422)                     # a refused model id, a gated or permission error, a refused parameter: stop at once, never work around
OFFLINE_KEY = "offline-no-key"

PROMPT = """You are a food scientist. Answer with one JSON object and nothing else.

Food label: "{name}"
The label was given to one segmented food item lying on a dinner plate. It may be generic.

Fields:
"sheet": true only if the edible material of this food is, by its nature and in practically every serving, a thin sheet or a thin-walled shell of roughly uniform thickness, much thinner than it is long and wide. false if it is commonly a chunk, a stick, a filled or stuffed item, a slice thicker than about 8 mm, a spread, a liquid or a granular food, or if the label is too generic to tell.
"air_under": true only if "sheet" is true and a single piece is usually curved, cupped, wavy or ring-shaped, so that when it lies on a plate a clearly visible amount of air sits under it or inside its outline. false if a piece lies flat on the plate.
"thickness_mm": {"low": number, "typical": number, "high": number}: the thickness of the food material itself of one piece, in millimetres (not the height the piece reaches above the plate). null if "sheet" is false.
"piece_max_dimension_mm": the largest length a single piece commonly has, in millimetres. null if "sheet" is false.
"piece_max_height_mm": the greatest height above the plate that a single piece lying on a plate commonly reaches, its curvature included, in millimetres. null if "sheet" is false.
"confidence": a number from 0 to 1: how sure you are that "sheet" is right for an item carrying this label."""
assert PROMPT.count("{name}") == 1


def render_prompt(name: str) -> str:
    """The prompt with {name} replaced by the name as written (the caller has stripped surrounding white space).  str.format is not usable: the prompt holds JSON braces."""
    return PROMPT.replace("{name}", name, 1)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path) -> str:
    return sha256_bytes(Path(path).read_bytes())


PROMPT_SHA256 = sha256_bytes(PROMPT.encode("utf-8"))


# ------------------------------------------------------------------------------------------------------------------ the names stage
def read_column(path, column: str) -> tuple[list[str], int]:
    """The surrounding-white-space-stripped values of ONE column of a csv file (gzip when the name ends in .gz) and the number of empty cells.  The header must hold `column` exactly
    once.  Every other cell of a row is dropped unread: nothing of any other column is converted, parsed or kept."""
    path = Path(path)
    f = gzip.open(path, "rt", encoding="utf-8-sig", newline="") if path.suffix == ".gz" else open(path, encoding="utf-8-sig", newline="")
    values, empty = [], 0
    with f:
        rd = csv.reader(f)
        try:
            header = next(rd)
        except StopIteration:
            raise ValueError(f"{path}: the file is empty") from None
        hits = [i for i, h in enumerate(header) if h.strip() == column]
        if len(hits) != 1:
            raise ValueError(f"{path}: the header has {len(hits)} column(s) named {column!r}")
        idx = hits[0]
        for row in rd:
            v = row[idx].strip() if len(row) > idx else ""
            if v:
                values.append(v)
            else:
                empty += 1
    return values, empty


def collect_names(root=REPO, truth=TRUTH_SOURCE, chain=CHAIN_SOURCES) -> tuple[list[dict], dict]:
    """(rows, stats): rows = [{"name", "sources"}] sorted by name, sources = the sources the name occurs in, joined by '|' in the order truth, chain.  A name is used as written:
    nothing is normalised except the stripping of surrounding white space.  stats = per file the cells read, the empty cells and the distinct names, and the counts per source set."""
    root = Path(root)
    where: dict[str, set] = {}
    files = {}
    for src, (rel, col) in [("truth", truth)] + [("chain", c) for c in chain]:
        values, empty = read_column(root / rel, col)
        for v in values:
            where.setdefault(v, set()).add(src)
        files[rel] = dict(column=col, source=src, rows=len(values) + empty, empty=empty, distinct=len(set(values)))
    rows = [dict(name=n, sources="|".join(s for s in SOURCE_ORDER if s in srcs)) for n, srcs in sorted(where.items())]
    by = Counter(r["sources"] for r in rows)
    return rows, dict(files=files, n_names=len(rows), by_sources=dict(sorted(by.items())))


def write_names(path, rows: list[dict]) -> bytes:
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["name", "sources"])
    for r in rows:
        w.writerow([r["name"], r["sources"]])
    data = buf.getvalue().encode("utf-8")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(data)
    return data


def read_names(path=NAMES_CSV) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != ["name", "sources"]:
            raise ValueError(f"{path}: the header must be name,sources, found {rd.fieldnames}")
        rows = [dict(name=r["name"], sources=r["sources"]) for r in rd]
    if len({r["name"] for r in rows}) != len(rows):
        raise ValueError(f"{path}: a name occurs twice")
    return rows


# ------------------------------------------------------------------------------------------------------------------ parsing one answer
_FENCE = re.compile(r"\A```[A-Za-z0-9_-]*[ \t]*\r?\n(.*?)\r?\n?```\Z", re.S)


def _json_object(raw):
    """The JSON object in an answer: the text itself or the text inside ONE markdown code fence; None for anything else (prose around it, an array, a scalar, invalid JSON)."""
    if not isinstance(raw, str):
        return None
    t = raw.strip()
    m = _FENCE.match(t)
    if m:
        t = m.group(1).strip()
    try:
        obj = json.loads(t)
    except (ValueError, RecursionError):
        return None
    return obj if isinstance(obj, dict) else None


def _num(x):
    """A finite JSON number as a float; None for booleans, strings, null, NaN and the infinities."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    try:
        x = float(x)
    except OverflowError:
        return None
    return x if math.isfinite(x) else None


def _pos(x) -> bool:
    return x is not None and x > 0


def parse_answer(raw):
    """The fields of one raw answer, or None when it cannot be parsed: not a JSON object, or `sheet` is not a JSON boolean.  Every other field is read as far as it is usable
    (a number where a finite number stands, else None; `air_under` a boolean or None); whether the fields suffice is the class rule's business, not a parse failure."""
    obj = _json_object(raw)
    if obj is None or not isinstance(obj.get("sheet"), bool):
        return None
    thk = obj.get("thickness_mm")
    thk = thk if isinstance(thk, dict) else {}
    ai = obj.get("air_under")
    return dict(sheet=obj["sheet"], air_under=ai if isinstance(ai, bool) else None, thk_low=_num(thk.get("low")), thk_typ=_num(thk.get("typical")), thk_high=_num(thk.get("high")),
                dim_mm=_num(obj.get("piece_max_dimension_mm")), height_mm=_num(obj.get("piece_max_height_mm")), confidence=_num(obj.get("confidence")))


UNPARSABLE = dict(sheet=False, air_under=None, thk_low=None, thk_typ=None, thk_high=None, dim_mm=None, height_mm=None, confidence=None)


def resolve(raws: list[str]) -> dict:
    """The answer that counts for one (name, model) from its raw answers in the order of the attempts, by the frozen repeat rule: the first answer when it parses (flag `ok`); else the
    repeat when that parses (`repeat`); else `sheet` false (`unparsable`).  An inconsistent record (a repeat although the first answer parsed, a first answer that does not parse and no
    repeat, a third attempt) is an error: the table is built only from complete records."""
    first = parse_answer(raws[0]) if raws else None
    if first is not None:
        if len(raws) != 1:
            raise ValueError("a repeat exists although the first answer parsed")
        return dict(first, parse="ok")
    if len(raws) < 2:
        raise ValueError("the first answer cannot be parsed and there is no repeat: the procedure has not finished for this answer")
    if len(raws) > 2:
        raise ValueError("more than one repeat")
    second = parse_answer(raws[1])
    if second is not None:
        return dict(second, parse="repeat")
    return dict(UNPARSABLE, parse="unparsable")


# ------------------------------------------------------------------------------------------------------------------ the class rule
def first_failure(a: dict, b: dict, with_confidence: bool) -> str:
    """The first condition of the class that fails for the resolved answers a (J1) and b (J2), '' when the name is in the class; with_confidence adds amendment A1's condition.
    Order: a model unparsable, `sheet` not true, `air_under` not true, a numeric field missing, a typical thickness above 8 mm, the two typical thicknesses 2 or more apart in ratio,
    a confidence below 0.8.  The models that fail a per-model condition are named in brackets."""
    pair = (("j1", a), ("j2", b))
    checks = (("unparsable", lambda x: x["parse"] == "unparsable"),
              ("sheet_false", lambda x: x["sheet"] is not True),
              ("air_under_not_true", lambda x: x["air_under"] is not True),
              ("numeric_missing", lambda x: not all(_pos(x[f]) for f in NUMERIC)),
              ("thickness_over_8mm", lambda x: x["thk_typ"] > THICKNESS_MAX_MM))
    for code, bad in checks:
        who = ",".join(t for t, x in pair if bad(x))
        if who:
            return f"{code}({who})"
    lo, hi = sorted((a["thk_typ"], b["thk_typ"]))
    if not hi < RATIO_BELOW * lo:
        return "thickness_ratio_ge_2"
    if with_confidence:
        who = ",".join(t for t, x in pair if (x["confidence"] if x["confidence"] is not None else 0.0) < CONFIDENCE_MIN)
        if who:
            return f"confidence_below_0.8({who})"
    return ""


def gmean2(x: float, y: float) -> float:
    return math.sqrt(x * y)


def class_numbers(a: dict, b: dict) -> tuple[float, float, float]:
    """t, H, L of a name in the class: the geometric means of the two typical thicknesses, of the two heights and of the two lengths."""
    return gmean2(a["thk_typ"], b["thk_typ"]), gmean2(a["height_mm"], b["height_mm"]), gmean2(a["dim_mm"], b["dim_mm"])


MODEL_FIELDS = ("sheet", "air_under", "thk_low", "thk_typ", "thk_high", "dim_mm", "height_mm", "confidence", "parse")
COLUMNS = (["name", "sources"] + [f"{t}_{f}" for t in ("j1", "j2") for f in MODEL_FIELDS]
           + ["in_S", "t_mm", "H_mm", "L_mm", "reason", "in_S_any", "t_any_mm", "H_any_mm", "L_any_mm", "reason_any"])


def build_row(name: str, sources: str, answers: dict) -> dict:
    """One row of the table from the resolved answers {"J1": ..., "J2": ...}."""
    a, b = answers["J1"], answers["J2"]
    row = dict(name=name, sources=sources)
    for t, x in (("j1", a), ("j2", b)):
        for f in MODEL_FIELDS:
            row[f"{t}_{f}"] = x[f]
    why_any, why_s = first_failure(a, b, False), first_failure(a, b, True)
    row.update(in_S=not why_s, reason=why_s, in_S_any=not why_any, reason_any=why_any, t_mm=None, H_mm=None, L_mm=None, t_any_mm=None, H_any_mm=None, L_any_mm=None)
    if not why_any:
        row["t_any_mm"], row["H_any_mm"], row["L_any_mm"] = class_numbers(a, b)
    if not why_s:
        row["t_mm"], row["H_mm"], row["L_mm"] = class_numbers(a, b)
    return row


def cell(v) -> str:
    """A table cell as text: booleans true / false, None empty, numbers with 9 significant digits."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return format(v, ".9g")
    return str(v)


def table_bytes(rows: list[dict]) -> bytes:
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow([cell(r[c]) for c in COLUMNS])
    return buf.getvalue().encode("utf-8")


def build_table(names_rows: list[dict], answers: dict) -> list[dict]:
    """The table: a PURE function of the name list and of the raw answers {(name, judge): {attempt: raw}}.  Every name needs a complete record of both judges; an answer of a name
    that is not in the list is an error."""
    listed = {r["name"] for r in names_rows}
    extra = sorted({n for n, _ in answers} - listed)
    if extra:
        raise ValueError(f"answers of {len(extra)} name(s) that are not in the name list, e.g. {extra[:3]!r}")
    rows = []
    for r in sorted(names_rows, key=lambda r: r["name"]):
        per = {}
        for j in JUDGES:
            got = answers.get((r["name"], j))
            if not got:
                raise ValueError(f"no answer of {j} for the name {r['name']!r}")
            if sorted(got) != list(range(1, len(got) + 1)):
                raise ValueError(f"the attempts of {j} for {r['name']!r} are not 1..n: {sorted(got)}")
            per[j] = resolve([got[k] for k in sorted(got)])
        rows.append(build_row(r["name"], r["sources"], per))
    return rows


def _bool(s: str):
    return {"true": True, "false": False, "": None}[s]


def load_table(path=TABLE_CSV) -> dict[str, dict]:
    """{name: row} of a committed table with the types restored (booleans, floats, None for empty cells)."""
    out = {}
    with open(path, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != COLUMNS:
            raise ValueError(f"{path}: the columns are not those of this module")
        for r in rd:
            row = dict(r)
            for c in COLUMNS:
                if c in ("name", "sources", "reason", "reason_any") or c.endswith("_parse"):
                    continue
                row[c] = _bool(r[c]) if (c in ("in_S", "in_S_any") or c.endswith(("_sheet", "_air_under"))) else (None if r[c] == "" else float(r[c]))
            out[row["name"]] = row
    return out


# ------------------------------------------------------------------------------------------------------------------ answers file
def write_jsonl(path, records: list[dict]) -> bytes:
    data = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in records).encode("utf-8")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(data)
    return data


def read_answers(path=ANSWERS_JSONL) -> dict:
    """{(name, judge): {attempt: raw}} of the committed answers file (records name, judge, model, attempt, raw; nothing else is accepted)."""
    out: dict = {}
    with open(path, encoding="utf-8", newline="") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            r = json.loads(line)
            if set(r) != {"name", "judge", "model", "attempt", "raw"}:
                raise ValueError(f"{path}, line {n}: the fields are {sorted(r)}, not name, judge, model, attempt, raw")
            if r["judge"] not in JUDGES or r["model"] != JUDGES[r["judge"]]:
                raise ValueError(f"{path}, line {n}: judge {r['judge']!r} / model {r['model']!r} is not J1 / J2 of this stage")
            slot = out.setdefault((r["name"], r["judge"]), {})
            if r["attempt"] in slot:
                raise ValueError(f"{path}, line {n}: attempt {r['attempt']} of {r['judge']} for {r['name']!r} occurs twice")
            slot[r["attempt"]] = r["raw"]
    return out


# ------------------------------------------------------------------------------------------------------------------ ledgers and caps
def find_ledgers(root=DATA_ROOT) -> list[Path]:
    root = Path(root)
    found = set()
    for pat in LEDGER_GLOBS:
        found.update(root.glob(pat))
    return sorted(found)


def _ledger_lines(path) -> tuple[int, float]:
    n, usd = 0, 0.0
    try:
        text = Path(path).read_text()
    except OSError:
        return 0, 0.0
    for line in text.splitlines():
        if line.strip():
            try:
                usd += float(json.loads(line).get("usd", 0.0))
                n += 1
            except (ValueError, TypeError, AttributeError):
                pass
    return n, usd


def project_report(root=DATA_ROOT, extra=()) -> dict:
    """The project total from the ledgers found under `root` (and `extra`): {"ledgers": [(path relative to root, calls, usd)], "total_usd"}."""
    root = Path(root)
    paths = {p.resolve(): p for p in find_ledgers(root)}
    for p in extra:
        paths.setdefault(Path(p).resolve(), Path(p))
    rows = []
    for rp, p in sorted(paths.items()):
        n, usd = _ledger_lines(p)
        try:
            shown = str(p.relative_to(root))
        except ValueError:
            shown = str(p)
        rows.append((shown, n, usd))
    return dict(ledgers=rows, total_usd=sum(r[2] for r in rows))


def project_lines(rep: dict) -> str:
    lines = [f"  {name}: {n} calls, {usd:.6f} USD" for name, n, usd in rep["ledgers"]]
    return "project total from the ledgers found:\n" + "\n".join(lines) + f"\n  TOTAL {rep['total_usd']:.6f} USD (the project stops at {PROJECT_STOP_USD:.0f} USD; the owner's hard cap is 75 USD)"


def budget(stage_total: float, project_total: float, estimates, stage_cap: float = STAGE_CAP_USD, project_cap: float = PROJECT_STOP_USD) -> int:
    """How many of the next calls (their estimates in USD, in order) may be sent: the largest k such that stage_total + sum(estimates[:k]) stays BELOW the stage cap and
    project_total + sum(estimates[:k]) stays BELOW the project stop; 0 when not even the first call fits."""
    k, spent = 0, 0.0
    for e in estimates:
        spent += e
        if stage_total + spent < stage_cap and project_total + spent < project_cap:
            k += 1
        else:
            break
    return k


# ------------------------------------------------------------------------------------------------------------------ the client
class ApiError(RuntimeError):
    """An API failure after the backend's retries; the text is already scrubbed of the key.  `status` is the HTTP status when the text names one."""

    def __init__(self, text: str):
        super().__init__(text)
        m = re.match(r"(?:\w+: )?HTTP (\d{3})\b", text)
        self.status = int(m.group(1)) if m else None


class BudgetStop(RuntimeError):
    """A cap would be passed: nothing is sent."""


class ModelMismatch(RuntimeError):
    """The API answered with a model id that does not start with the requested one."""


TRANSIENT = (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, ValueError)


class ThinBackend(L.OpenAIResponsesBackend):
    """kcalpath_llm's Responses-API backend for one request per (name, model): the whole prompt is the one user message, no instructions, no tools, no schema, no temperature, no
    reasoning blobs, a JSON-object response format, store false; exception text scrubbed of the key.  The backend `name` is part of the cache key: attempt 1 and the one repeat are
    different names, so the repeat is a request of its own and is never served from the cache entry of the answer it repeats."""
    NAME = "openai-responses-thinprior-v1"

    def __init__(self, model: str, effort: str = EFFORT, api_key: str | None = None, opener=None, timeout: float = 300.0, attempt: int = 1):
        if not api_key:                                   # the base class would fall back to the environment: never
            raise SystemExit("thinprior: no key given (the environment is ignored on purpose)")
        super().__init__(model, effort=effort, api_key=api_key, timeout=timeout, opener=opener, structured=False)
        self.attempt = attempt
        self.name = self.NAME if attempt == 1 else f"{self.NAME}-repeat{attempt - 1}"

    def metadata(self) -> dict:
        return dict(backend=self.name, model=self.model, effort=self.effort, temperature=TEMPERATURE_NOTE, store=False, response_format=RESPONSE_FORMAT["type"], attempt=self.attempt)

    def build_request(self, system, tools, messages, schema, max_tokens) -> dict:
        req = super().build_request(system, tools, messages, None, max_tokens)       # model, input, max_output_tokens, store, reasoning
        req.pop("include", None)
        if not system:
            req.pop("instructions", None)
        req["text"] = {"format": dict(RESPONSE_FORMAT)}
        if TEMPERATURE is not None:
            req["temperature"] = TEMPERATURE
        return req

    def complete(self, req: dict) -> dict:
        err = None
        for attempt in range(4):
            try:
                return super().complete(req)
            except TRANSIENT as e:                                   # transient network trouble (HTTP statuses are handled, with backoff, by the base class)
                err = e
                if attempt < 3:
                    time.sleep(2 ** attempt * 2)
            except Exception as e:                                   # noqa: BLE001
                raise ApiError(NJ.scrub(f"{type(e).__name__}: {e}", self.api_key)) from None
        raise ApiError(NJ.scrub(f"{type(err).__name__}: {err}", self.api_key)) from None


def check_registration() -> None:
    """J1 and J2 of this stage are the judges registered in results/namejudge/judges.json (the roles J1 and J2 of docs/NAMER2.md), with the same models and the same effort."""
    roles = NJ.load_judges()
    for role, model in JUDGES.items():
        info = roles.get(role) or {}
        if info.get("model") != model or info.get("effort") != EFFORT:
            raise RuntimeError(f"role {role} of judges.json is {info.get('model')} / {info.get('effort')}, this stage's judge is {model} / {EFFORT}")


class Asker:
    """The frozen asking procedure for one (name, judge): attempt 1, and ONE repeat when its answer cannot be parsed.  A cache hit needs no key and no network; a request that has to
    be sent first passes the caps (stage and project) and reads the key.  `ledger_root` is where the project's ledgers are searched; tests point it at a temporary world."""

    def __init__(self, *, cache_dir=CACHE_DIR, ledger_root=DATA_ROOT, opener=None, key: str | None = None, stage_cap: float = STAGE_CAP_USD, project_cap: float = PROJECT_STOP_USD):
        self.cache_dir, self.ledger_root = Path(cache_dir), Path(ledger_root)
        self.opener, self.key, self.stage_cap, self.project_cap = opener, key, stage_cap, project_cap
        self._clients: dict = {}
        self._lock = threading.Lock()

    # ---- ledgers
    @property
    def ledger_path(self) -> Path:
        return self.cache_dir / "ledger.jsonl"

    def stage_total(self) -> float:
        return L.ledger_total(self.ledger_path)

    def project_total(self) -> float:
        return project_report(self.ledger_root, extra=[self.ledger_path])["total_usd"]

    def per_call_usd(self, judge: str) -> float:
        """The estimate of one call of `judge`: the measured mean of its calls in this stage's ledger times 1.5 once there are MIN_MEASURED of them, before that the worst case
        (the whole prompt as input and the output limit used up)."""
        model = JUDGES[judge]
        usd = []
        try:
            lines = self.ledger_path.read_text().splitlines()
        except OSError:
            lines = []
        for line in lines:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if str(r.get("model") or "").startswith(model) and str(r.get("tag") or "").startswith("thin:"):
                usd.append(float(r.get("usd", 0.0)))
        if len(usd) >= MIN_MEASURED:
            return SAFETY * sum(usd) / len(usd)
        return L.cost_usd(model, dict(input_tokens=len(PROMPT) / 3.2 + 40, output_tokens=MAX_OUTPUT_TOKENS, cache_read_input_tokens=0, cache_creation_input_tokens=0))

    # ---- clients
    def _client(self, judge: str, attempt: int, live: bool):
        k = (judge, attempt, live)
        with self._lock:
            if k not in self._clients:
                if live:
                    key = self.key if self.key is not None else NJ.load_key()      # read here, only when a request has to be sent
                    be = ThinBackend(JUDGES[judge], api_key=key, opener=self.opener, attempt=attempt)
                    self._clients[k] = L.LLMClient(be, cache_dir=self.cache_dir, max_usd=self.stage_cap)
                else:
                    be = ThinBackend(JUDGES[judge], api_key=OFFLINE_KEY, attempt=attempt)
                    self._clients[k] = L.LLMClient(be, cache_dir=self.cache_dir, offline=True, max_usd=self.stage_cap)
            return self._clients[k]

    def _chat(self, judge: str, attempt: int, prompt: str) -> dict:
        tag = f"thin:{judge}:a{attempt}"
        msgs = [{"role": "user", "content": prompt}]
        try:
            return self._client(judge, attempt, False).chat("", [], msgs, None, MAX_OUTPUT_TOKENS, tag=tag)           # a cache hit: no key, no network
        except L.CacheMiss:
            pass
        if budget(self.stage_total(), self.project_total(), [self.per_call_usd(judge)], self.stage_cap, self.project_cap) < 1:
            raise BudgetStop("a call could take the stage or the project past its cap: nothing sent")
        try:
            resp = self._client(judge, attempt, True).chat("", [], msgs, None, MAX_OUTPUT_TOKENS, tag=tag)
        except L.BudgetExceeded as e:
            raise BudgetStop(str(e)) from None
        if not str(resp.get("model") or "").startswith(JUDGES[judge]):
            raise ModelMismatch(f"asked {JUDGES[judge]}, the API answered with model {resp.get('model')!r}")
        return resp

    # ---- the frozen procedure
    def ask_one(self, name: str, judge: str) -> dict:
        """Attempt 1 and, only when its answer cannot be parsed, the one repeat.  {"raws": [...], "live": real calls made, "returned": model ids, "stop_reasons": [...]}."""
        prompt = render_prompt(name)
        out = dict(raws=[], live=0, returned=[], stop_reasons=[])
        for attempt in (1, 2):
            resp = self._chat(judge, attempt, prompt)
            raw = L._text_of(resp["content"])
            out["raws"].append(raw)
            out["live"] += 0 if resp.get("cached") else 1
            out["returned"].append(resp.get("model"))
            out["stop_reasons"].append(resp.get("stop_reason"))
            if parse_answer(raw) is not None:
                break
        return out

    def peek(self, name: str, judge: str):
        """The raw answers already in the cache for (name, judge) ([first] or [first, repeat]), or None while the procedure has not finished for the pair.  No key, no network."""
        prompt, raws = render_prompt(name), []
        for attempt in (1, 2):
            try:
                resp = self._client(judge, attempt, False).chat("", [], [{"role": "user", "content": prompt}], None, MAX_OUTPUT_TOKENS, tag=f"thin:{judge}:a{attempt}")
            except L.CacheMiss:
                return None
            raws.append(L._text_of(resp["content"]))
            if parse_answer(raws[-1]) is not None:
                break
        return raws

    def responses(self, name: str, judge: str) -> list[dict]:
        """The cached responses of (name, judge) in the order of the attempts (for the facts of the run: returned model ids, stop reasons)."""
        prompt, out = render_prompt(name), []
        for attempt in (1, 2):
            resp = self._client(judge, attempt, False).chat("", [], [{"role": "user", "content": prompt}], None, MAX_OUTPUT_TOKENS, tag=f"thin:{judge}:a{attempt}")
            out.append(resp)
            if parse_answer(L._text_of(resp["content"])) is not None:
                break
        return out

    def pending(self, names: list[str]) -> list[tuple[str, str]]:
        return [(n, j) for n in names for j in JUDGES if self.peek(n, j) is None]

    def run(self, names: list[str], *, batch_names: int = BATCH_NAMES, workers: int = WORKERS, log=print) -> dict:
        """Ask every (name, judge) that has no complete answer in the cache.  The first batch is ONE name (both judges) so that a refused model is found before anything is spent;
        before EVERY batch the stage ledger and the project total are read and the batch is trimmed to what the caps allow.  Stops at once on a refused model id, a gated or permission
        error or a refused parameter (HARD_STATUSES), on a model id that is not the one asked, and when every call of a batch of BREAKER_MIN or more fails.  The summary says why it ended."""
        todo = self.pending(names)
        s = dict(pending=len(todo), batches=0, live=0, answered=0, repeats=0, failures=[], stopped=None, returned=Counter(), stop_reasons=Counter())
        first = True
        while todo and not s["stopped"]:
            batch = todo[:len(JUDGES) if first else batch_names * len(JUDGES)]
            stage, proj = self.stage_total(), self.project_total()
            k = budget(stage, proj, [self.per_call_usd(j) for _, j in batch], self.stage_cap, self.project_cap)
            if k < len(batch):
                s["stopped"] = f"budget: stage ledger {stage:.4f} of {self.stage_cap:.2f} USD, project {proj:.4f} of {self.project_cap:.0f} USD; {k} of {len(batch)} calls fit"
                batch = batch[:k]
            todo = todo[len(batch):]
            if not batch:
                break
            s["batches"] += 1
            bad = 0
            with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
                futs = [(n, j, ex.submit(self.ask_one, n, j)) for n, j in batch]
                for n, j, fu in futs:
                    try:
                        out = fu.result()
                    except (ApiError, BudgetStop, ModelMismatch) as e:
                        bad += 1
                        s["failures"].append(dict(judge=j, error=NJ.scrub(f"{type(e).__name__}: {e}")[:300], status=getattr(e, "status", None)))
                        if isinstance(e, ApiError) and e.status in HARD_STATUSES:
                            s["stopped"] = f"API error {e.status} on {JUDGES[j]}: stopped, nothing is worked around"
                        elif isinstance(e, ModelMismatch):
                            s["stopped"] = f"model mismatch: {e}"
                        elif isinstance(e, BudgetStop):
                            s["stopped"] = f"budget: {e}"
                        continue
                    s["answered"] += 1
                    s["live"] += out["live"]
                    s["repeats"] += len(out["raws"]) - 1
                    s["returned"].update(m for m in out["returned"] if m)
                    s["stop_reasons"].update(r for r in out["stop_reasons"] if r)
            if bad == len(batch) and len(batch) >= BREAKER_MIN and not s["stopped"]:
                s["stopped"] = f"every one of the {len(batch)} calls of a batch failed: stopped"
            if first and bad and not s["stopped"]:
                s["stopped"] = "a call of the first batch failed: stopped before anything more is spent"
            first = False
            log(f"[thinprior] batch {s['batches']}: {len(batch)} calls, {bad} failed; answered {s['answered']} of {s['pending']}; live calls {s['live']}; repeats {s['repeats']}; "
                f"stage ledger {self.stage_total():.4f} USD, project {self.project_total():.4f} USD")
        s["unfinished"] = s["pending"] - s["answered"] - len(s["failures"])
        return s


def export_answers(names: list[str], asker: Asker) -> list[dict]:
    """The raw answers of the cache as records (name, judge, model, attempt, raw), sorted by name, judge, attempt.  A pair without a finished record raises."""
    recs = []
    for n in sorted(names):
        for j in JUDGES:
            raws = asker.peek(n, j)
            if raws is None:
                raise ValueError(f"no finished record of {j} for the name {n!r} in the cache")
            recs.extend(dict(name=n, judge=j, model=JUDGES[j], attempt=i + 1, raw=raw) for i, raw in enumerate(raws))
    return recs


def prior_for(name: str, *, table: dict | None = None, asker: Asker | None = None) -> dict:
    """The prior of ONE name by the frozen procedure: the committed table when the name is in it (no call), else this stage's cache (no key, no network), else a live call to both
    models (key read now; stage and project caps apply).  Returns the table row (typed as load_table gives it) plus `origin` = table | cache | live.  A name is used as written; only
    surrounding white space is stripped."""
    name = name.strip()
    if not name:
        raise ValueError("an empty name")
    table = load_table() if table is None else table
    if name in table:
        return dict(table[name], origin="table")
    asker = asker or Asker()
    per, live = {}, 0
    for j in JUDGES:
        out = asker.ask_one(name, j)
        live += out["live"]
        per[j] = resolve(out["raws"])
    return dict(build_row(name, "new", per), origin="live" if live else "cache")


# ------------------------------------------------------------------------------------------------------------------ meta
def run_facts(asker: Asker, names: list[str]) -> dict:
    """What the cache and the ledger of this stage say about the run: the model ids as the API returned them, the stop reasons, the cost, the dates of the first and last call."""
    returned = {j: Counter() for j in JUDGES}
    stops = Counter()
    for n in names:
        for j in JUDGES:
            for resp in asker.responses(n, j):
                returned[j][resp.get("model")] += 1
                stops[resp.get("stop_reason")] += 1
    rows = []
    try:
        for line in asker.ledger_path.read_text().splitlines():
            if line.strip():
                rows.append(json.loads(line))
    except OSError:
        pass
    ts = sorted(r["ts"] for r in rows if r.get("ts"))
    summ = L.ledger_summary(asker.ledger_path)
    return dict(models_returned={j: dict(sorted(c.items())) for j, c in returned.items()}, stop_reasons=dict(sorted(stops.items(), key=lambda kv: str(kv[0]))),
                cost_usd=round(summ["usd"], 6), real_calls=summ["calls"], by_model=summ["by_model"], first_call_utc=ts[0] if ts else None, last_call_utc=ts[-1] if ts else None)


def table_counts(rows: list[dict]) -> dict:
    """Counts of the table (all of them recomputable from the table itself)."""
    c = dict(names=len(rows), by_sources=dict(sorted(Counter(r["sources"] for r in rows).items())),
             in_S=sum(r["in_S"] for r in rows), in_S_any=sum(r["in_S_any"] for r in rows), in_S_any_not_S=sum(1 for r in rows if r["in_S_any"] and not r["in_S"]),
             in_S_by_sources=dict(sorted(Counter(r["sources"] for r in rows if r["in_S"]).items())),
             sheet_disagree=sum(1 for r in rows if r["j1_sheet"] != r["j2_sheet"]), air_under_disagree=sum(1 for r in rows if r["j1_air_under"] != r["j2_air_under"]),
             both_sheet_true=sum(1 for r in rows if r["j1_sheet"] and r["j2_sheet"]))
    for t in ("j1", "j2"):
        c[f"{t}_sheet_true"] = sum(1 for r in rows if r[f"{t}_sheet"])
        c[f"{t}_air_under_true"] = sum(1 for r in rows if r[f"{t}_air_under"])
        c[f"{t}_parse"] = dict(sorted(Counter(r[f"{t}_parse"] for r in rows).items()))
    return c


def build_meta(rows: list[dict], *, table_sha: str, answers_sha: str, names_sha: str, facts: dict, now=None) -> dict:
    now = now or datetime.now().astimezone()
    return dict(
        stage="MAIN/fullplates stage 4A: the thin-sheet prior table by food name", document="docs/FULL_PLATES_THIN.md",
        declaration_sha256="2f288298df4f4683554ca50d44afa302a226de880ec09e73156b875325aa8a4c", amendment_a1_sha256="c2e9404cee8a9844081a633e6a1e6cedb152d0ff614227a14dd333a6427b5663",
        prompt_sha256=PROMPT_SHA256, judges={j: dict(requested=m, returned=facts["models_returned"][j]) for j, m in JUDGES.items()}, reasoning_effort=EFFORT, temperature=TEMPERATURE_NOTE,
        response_format=RESPONSE_FORMAT["type"], max_output_tokens=MAX_OUTPUT_TOKENS, store=False,
        class_rule=dict(thickness_typical_max_mm_inclusive=THICKNESS_MAX_MM, typical_ratio_below_exclusive=RATIO_BELOW, confidence_min_inclusive=CONFIDENCE_MIN,
                        numeric_fields="typical thickness, piece_max_dimension_mm, piece_max_height_mm: finite numbers above 0 in both models", numbers="t, H, L = geometric means of the two models"),
        counts=table_counts(rows), stop_reasons=facts["stop_reasons"],
        cost=dict(total_usd=facts["cost_usd"], real_calls=facts["real_calls"], by_model=facts["by_model"], stage_cap_usd=STAGE_CAP_USD, project_stop_usd=PROJECT_STOP_USD),
        dates=dict(first_call_utc=facts["first_call_utc"], last_call_utc=facts["last_call_utc"], table_built=now.isoformat(timespec="seconds")),
        table_sha256=table_sha, answers_sha256=answers_sha, names_sha256=names_sha, module_sha256=sha256_file(HERE))


# ------------------------------------------------------------------------------------------------------------------ commands
def cmd_names(a, log=print) -> int:
    rows, st = collect_names(a.root)
    data = write_names(a.out, rows)
    for rel, d in st["files"].items():
        log(f"{rel}: column {d['column']!r} ({d['source']}): {d['rows']} rows, {d['empty']} empty cells, {d['distinct']} distinct names")
    log(f"{st['n_names']} distinct names {st['by_sources']}; written to {a.out} (sha256 {sha256_bytes(data)})")
    return 0


def cmd_spend(a, log=print) -> int:
    rep = project_report(DATA_ROOT, extra=[CACHE_DIR / "ledger.jsonl"])
    log(project_lines(rep))
    log(f"this stage's ledger: {L.ledger_total(CACHE_DIR / 'ledger.jsonl'):.6f} of {STAGE_CAP_USD:.2f} USD")
    return 0


def cmd_ask(a, asker: Asker | None = None, log=print) -> int:
    names = [r["name"] for r in read_names(a.names)]
    check_registration()
    asker = asker or Asker()
    log(project_lines(project_report(asker.ledger_root, extra=[asker.ledger_path])))
    log(f"this stage's ledger: {asker.stage_total():.6f} of {asker.stage_cap:.2f} USD; judges {JUDGES}, effort {EFFORT}, temperature {TEMPERATURE_NOTE}")
    todo = asker.pending(names)
    worst = sum(asker.per_call_usd(j) for _, j in todo)
    log(f"{len(names)} names x {len(JUDGES)} judges = {len(names) * len(JUDGES)} pairs; {len(todo)} without a finished answer in the cache; estimate of the pending calls {worst:.4f} USD "
        f"(worst case of the output limit until {MIN_MEASURED} calls of a model are measured, then the measured mean x {SAFETY})")
    if a.dry_run:
        log("dry run: nothing sent, no key read")
        return 0
    if not todo:
        log("nothing to ask: every pair has a finished answer in the cache")
        return 0
    if budget(asker.stage_total(), asker.project_total(), [0.0], asker.stage_cap, asker.project_cap) < 1:
        log("STOPPED, budget: the stage ledger or the project total is already at its cap; nothing sent")
        return 3
    s = asker.run(names, batch_names=a.batch_names, workers=a.workers, log=log)
    log(f"done: answered {s['answered']} of {s['pending']} pending pairs in {s['batches']} batches; live calls {s['live']}; repeats {s['repeats']}; failures {len(s['failures'])}; "
        f"models returned {dict(s['returned'])}; stop reasons {dict(s['stop_reasons'])}; stage ledger {asker.stage_total():.4f} USD; project {asker.project_total():.4f} USD")
    for f in s["failures"][:10]:
        log(f"  failure: {f['judge']} {f['status']} {f['error']}")
    if s["stopped"]:
        log(f"STOPPED: {s['stopped']}")
        return 3 if s["stopped"].startswith("budget") else 4
    return 5 if s["failures"] or s["unfinished"] else 0


def cmd_export(a, asker: Asker | None = None, log=print) -> int:
    names = [r["name"] for r in read_names(a.names)]
    recs = export_answers(names, asker or Asker())
    data = write_jsonl(a.out, recs)
    log(f"{len(recs)} answers of {len(names)} names x {len(JUDGES)} judges written to {a.out} (sha256 {sha256_bytes(data)})")
    return 0


def cmd_table(a, asker: Asker | None = None, log=print) -> int:
    names, answers = read_names(a.names), read_answers(a.answers)
    rows = build_table(names, answers)
    data = table_bytes(rows)
    sha = sha256_bytes(data)
    out, meta_path = Path(a.out), Path(a.meta)
    if a.check:
        have = out.read_bytes() if out.exists() else None
        meta_sha = json.loads(meta_path.read_text()).get("table_sha256") if meta_path.exists() else None
        ok = have == data and meta_sha == sha
        log(f"{'OK' if ok else 'MISMATCH'}: the table rebuilt from {a.names} and {a.answers} has sha256 {sha}; committed table {sha256_bytes(have) if have is not None else 'absent'}; "
            f"recorded in the meta {meta_sha}")
        return 0 if ok else 1
    if out.exists() and out.read_bytes() != data and not a.force:
        log(f"REFUSED: {out} exists and differs from the rebuilt table; a frozen table is not overwritten (--force)")
        return 1
    facts = run_facts(asker or Asker(), [r["name"] for r in names])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    if meta_path.exists() and json.loads(meta_path.read_text()).get("table_sha256") == sha and not a.force:
        log(f"table written ({sha}); the meta already records this table and is left as it is")
        return 0
    meta = build_meta(rows, table_sha=sha, answers_sha=sha256_file(a.answers), names_sha=sha256_file(a.names), facts=facts)
    meta_path.write_text(json.dumps(meta, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    c = meta["counts"]
    log(f"table of {c['names']} names written to {out} (sha256 {sha}); in S {c['in_S']}, in S without the confidence condition {c['in_S_any']}; meta written to {meta_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("names", help="the distinct names of the truth and chain rows with their sources (name columns only)")
    p.add_argument("--root", type=Path, default=REPO)
    p.add_argument("--out", type=Path, default=NAMES_CSV)
    p.set_defaults(fn=cmd_names)
    p = sub.add_parser("spend", help="the project total from the ledgers found and this stage's ledger (no key)")
    p.set_defaults(fn=cmd_spend)
    p = sub.add_parser("ask", help="ask both models for every name without a finished answer in the cache")
    p.add_argument("--names", type=Path, default=NAMES_CSV)
    p.add_argument("--dry-run", action="store_true", help="print the plan and the project total; send nothing, read no key")
    p.add_argument("--batch-names", type=int, default=BATCH_NAMES)
    p.add_argument("--workers", type=int, default=WORKERS)
    p.set_defaults(fn=cmd_ask)
    p = sub.add_parser("export", help="the raw answers of the cache as the committed answers file")
    p.add_argument("--names", type=Path, default=NAMES_CSV)
    p.add_argument("--out", type=Path, default=ANSWERS_JSONL)
    p.set_defaults(fn=cmd_export)
    p = sub.add_parser("table", help="build the table and the meta from names.csv and the answers file; --check only rebuilds and compares")
    p.add_argument("--names", type=Path, default=NAMES_CSV)
    p.add_argument("--answers", type=Path, default=ANSWERS_JSONL)
    p.add_argument("--out", type=Path, default=TABLE_CSV)
    p.add_argument("--meta", type=Path, default=META_JSON)
    p.add_argument("--check", action="store_true")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_table)
    return ap


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    try:
        return a.fn(a)
    except SystemExit:
        raise
    except Exception as e:                                                      # noqa: BLE001  (never show a traceback that could carry a secret)
        print(f"ERROR {type(e).__name__}: {NJ.scrub(e)}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
