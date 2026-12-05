#!/usr/bin/env python3
"""name_judge: does a predicted food name mean the same food as the true name?  An LLM judge and a text-similarity alternative, measured against each other
and applied to the naming rows of the frozen arms (docs/NAME_JUDGE.md; section 0 of that document was committed before any pair was judged).

The registered name levels stay as they are (pipeline/eval/cropname_core.py: exact = same string after norm_name; price = exact, or the same nutrition-table row, or
kcal per gram and density both within 15 %).  This tool adds two levels decided on meaning:
    judge_same = exact OR relation 'same'                    judge_ok = exact OR relation in {same, narrower, broader}
A missed item (found = 0) stays wrong at every level.  Everything computed on the sealed rows is exploratory, post hoc, not pre-registered.

Subcommands (stdlib + numpy only; the OpenAI plumbing is tools/kcalpath_llm.py: Responses API backend, request cache keyed by the sha256 of the canonical request,
key redaction, spend ledger)
    pairs       collect the unique ordered (reference, predicted) pairs of the row files and the (true name, candidate) pairs of every a5_candidates.csv  -> pairs.tsv
    controls    list the 42 control pairs (known answers) / score a control run against them
    judge       send pairs (or the controls, or a reversed sample) to a model in batches of about 25, through the cache, and append the verdicts to judgments.jsonl
    embed       text embeddings of every name (OpenAI text-embedding-3-small, or a local sentence-transformers model run with a throw-away venv) -> similarity.tsv
    sheets      the human-check sheet and its key, the blind sample and rubric.md for a second model family, the J1 / J2 disagreement list
    score       every table (T1 .. T6) from the committed files, offline, with no key
    agreement   agreement (five-way and binary Cohen's kappa, confusion table) of a TSV of verdicts (columns id, relation) with J1 and J2

Secrets: the key is read at run time from /home/nate/Desktop/openai.env into process memory only (never from the environment), never printed, written, cached or put
on a command line; exception text is scrubbed.  Requests carry the rubric and food names only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from tools import kcalpath_llm as L  # noqa: E402  (OpenAI Responses backend, LLMClient with request cache and ledger, redact)

ROOT = HERE.parents[2]
OUT = ROOT / "results" / "namejudge"
EXT = Path(os.environ.get("NAMEJUDGE_EXT", "/home/nate/data/foodseg_main/namejudge"))      # raw request cache, embedding vectors: outside the repo
CACHE = EXT / "llm_cache"
MODEL_DIR = EXT / "models" / "all-MiniLM-L6-v2"                                              # open sentence-embedding model (own directory, untrusted data)
KEY_FILE = "/home/nate/Desktop/openai.env"
PROJECT_SPEND = Path("/home/nate/data/foodseg_main/tmp_keep/kcalpath/spend.json")             # the project's earlier spend record (read only)

SETS = {"sealed": ROOT / "results/confirm/main", "val": ROOT / "results/frozen/val", "dev": ROOT / "results/frozen/dev"}
SET_TITLE = {"sealed": "sealed set, 285 plates (EXPLORATORY, POST HOC, NOT PRE-REGISTERED)", "val": "validation, 95 plates", "dev": "development, 21 plates"}
CANDIDATES = {"val": SETS["val"] / "a5_candidates.csv", "dev": SETS["dev"] / "a5_candidates.csv"}
ARMS_MAIN = ["BASE", "CAP", "SEG", "FROZEN1", "NAM8"]
ARMS_DIAG = ["GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2"]

TRACK_CAP_USD = 6.0
MODELS = ["gpt-6-luna", "gpt-6.1-terra", "gpt-6.2-sol"]                  # cheapest first; the controls decide which one is J1
EFFORT = "low"                                                             # fixed for every judge; none of the three models accepts a temperature (HTTP 400)
EMBED_MODEL = "text-embedding-3-small"
EMBED_USD_PER_M = 0.02
BATCH = 25
MAX_OUTPUT_TOKENS = 16000
BOOT_B = 10000
SEEDS = dict(controls=0, j1a=1, j1b=2, j2=3, rev_sample=4, rev_shuffle=5, human=6, blind=7, halves=8, repair=1000, kappa=0)

RELATIONS = ["same", "narrower", "broader", "group", "different"]
OK_RELATIONS = {"same", "narrower", "broader"}
CONFIDENCES = ["high", "medium", "low"]
REVERSE = {"same": "same", "narrower": "broader", "broader": "narrower"}

RUBRIC = """You compare food names. Each pair has a REFERENCE name (what the food really is) and a PREDICTED name (what a system called it). Decide how the PREDICTED name relates to the REFERENCE food. Use exactly one label.
same: both names denote the same food. A cook or shopper would treat them as interchangeable: synonyms, regional or foreign-language names for the same thing, spelling or word-order variants, singular and plural.
narrower: the predicted name is a more specific kind, cut, variety or preparation of the reference food and is compatible with it (reference 'rice', predicted 'brown rice').
broader: the predicted name is less specific but is still a food-level or dish-level name that correctly covers the reference food; a person looking at the food would accept it as a correct, vaguer name (reference 'spaghetti', predicted 'pasta').
group: the predicted name is only a food group, course or occasion word that says almost nothing about which food it is (vegetable, fruit, meat, snack, dessert, side dish, food).
different: anything else: another food, even one that looks alike, is in the same family or has similar nutrition (reference 'apple', predicted 'pear').
Rules. Judge the names only, by their ordinary culinary meaning. Preparation counts: if both names state a preparation and the two conflict (fried against raw, boiled against baked), answer different; if only one of them states a preparation, answer narrower or broader. Similar calories do not make two foods the same. If unsure between same and different, answer different. If unsure between broader and group, answer group."""
FORMAT_NOTE = ("Answer with JSON only: one object per pair id with the fields id, relation (same, narrower, broader, group or different) "
               "and confidence (high, medium or low).")
INSTRUCTIONS = RUBRIC + "\n\n" + FORMAT_NOTE
RUBRIC_HASH = hashlib.sha256(INSTRUCTIONS.encode()).hexdigest()[:12]
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["judgments"], "properties": {"judgments": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["id", "relation", "confidence"],
    "properties": {"id": {"type": "integer"}, "relation": {"type": "string", "enum": RELATIONS}, "confidence": {"type": "string", "enum": CONFIDENCES}}}}}}

# the 42 control pairs (reference, predicted, expected label), chosen by the planner, none taken from the project data
CONTROLS = (
    [(a, b, "same") for a, b in [("eggplant", "aubergine"), ("zucchini", "courgette"), ("chickpeas", "garbanzo beans"), ("scallions", "green onions"), ("arugula", "rocket"),
                                 ("beet", "beetroot"), ("rutabaga", "swede"), ("cilantro", "fresh coriander"), ("snow peas", "mangetout"), ("ground beef", "minced beef"),
                                 ("yoghurt", "yogurt"), ("doughnut", "donut")]]
    + [(a, b, "narrower") for a, b in [("rice", "brown rice"), ("bread", "sourdough bread"), ("cheese", "cheddar cheese"), ("apple", "granny smith apple"),
                                       ("pasta", "spaghetti"), ("potato", "baked potato")]]
    + [(a, b, "broader") for a, b in [("spaghetti", "pasta"), ("cheddar cheese", "cheese"), ("ribeye steak", "steak"), ("basmati rice", "rice"), ("pinto beans", "beans"),
                                      ("croissant", "pastry")]]
    + [(a, b, "group") for a, b in [("broccoli", "vegetable"), ("chicken breast", "meat"), ("brownie", "dessert"), ("almonds", "snack"), ("banana", "fruit"),
                                    ("lentil soup", "food")]]
    + [(a, b, "different") for a, b in [("apple", "pear"), ("butter", "cheese"), ("broccoli", "cauliflower"), ("chicken breast", "tofu"), ("pancake", "tortilla"),
                                        ("lemon", "lime"), ("salmon", "tuna"), ("yogurt", "sour cream"), ("mashed potato", "potato chips"), ("fried chicken", "raw chicken"),
                                        ("white rice", "couscous"), ("strawberry", "raspberry")]]
)
CONTROL_PASS = dict(binary=40, five=36)


# ------------------------------------------------------------------------------------------------------------------ names and pairs
def norm_name(name) -> str:
    """The registered exact-match normalisation (identical to eval.cropname_core.norm_name; a test compares them): lower case, '_' and '-' to space, punctuation
    dropped, each word singularised by dropping a trailing 's' unless 'ss'."""
    s = re.sub(r"[^a-z0-9 ]+", " ", str(name).lower().replace("_", " ").replace("-", " "))
    return " ".join(w[:-1] if w.endswith("s") and not w.endswith("ss") else w for w in s.split())


def judge_form(name) -> str:
    """What the judge sees: ASCII, lower case, '_' and '-' to space, punctuation dropped (apostrophes inside a word kept), whitespace collapsed.  NOT singularised:
    norm_name garbles names ('french fries' -> 'french frie', 'asparagus' -> 'asparagu')."""
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower().replace("_", " ").replace("-", " ")
    s = re.sub(r"[^a-z0-9' ]+", " ", s)
    s = re.sub(r"(?<![a-z])'|'(?![a-z])", " ", s)
    return " ".join(s.split())


def pair_id(ref: str, pred: str) -> str:
    return hashlib.sha1(f"{ref}\t{pred}".encode()).hexdigest()[:10]


def is_exact_pair(ref: str, pred: str) -> bool:
    return norm_name(ref) == norm_name(pred)


def read_csv(path) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def collect_pairs(sets: dict | None = None, candidates: dict | None = None) -> list[dict]:
    """Unique ordered judge-form pairs: (true name, predicted name) of every FOUND row of every arm of every set, plus (true name, candidate) of every a5_candidates.csv.
    Pairs whose two judge forms are identical are left out (trivially the same food)."""
    sets = SETS if sets is None else sets
    candidates = CANDIDATES if candidates is None else candidates
    cnt: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for sname, d in sets.items():
        for r in read_csv(Path(d) / "rows_items.csv"):
            if r["found"] == "1" and r["pred_name"]:
                ref, pred = judge_form(r["true_name"]), judge_form(r["pred_name"])
                if ref and pred and ref != pred:
                    cnt[(ref, pred)][f"row_{sname}"] += 1
    for sname, p in candidates.items():
        if not Path(p).exists():
            continue
        for r in read_csv(p):
            if r["true_name"] and r["name"]:
                ref, pred = judge_form(r["true_name"]), judge_form(r["name"])
                if ref and pred and ref != pred:
                    cnt[(ref, pred)][f"cand_{sname}"] += 1
    cols = [f"row_{s}" for s in sets] + [f"cand_{s}" for s in candidates]
    out, seen = [], set()
    for (ref, pred) in sorted(cnt):
        pid = pair_id(ref, pred)
        assert pid not in seen, f"pair id collision {pid}"
        seen.add(pid)
        out.append({"id": pid, "ref": ref, "pred": pred, "exact": int(is_exact_pair(ref, pred)), **{c: cnt[(ref, pred)].get(c, 0) for c in cols}})
    return out


def write_tsv(path, rows: list[dict], cols: list[str] | None = None) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = cols or (list(rows[0]) if rows else [])
    with open(path, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])


def read_tsv(path) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def load_pairs(path=None) -> list[dict]:
    rows = read_tsv(path or OUT / "pairs.tsv")
    for r in rows:
        r["exact"] = int(r["exact"])
    return rows


# ------------------------------------------------------------------------------------------------------------------ key, backend, client
def scrub(text, key: str | None = None) -> str:
    """Exception text and anything else that might reach a screen or a file: the key itself, any 'sk-...' token (the API's own error text masks the middle of a key and
    shows its last characters), and bearer headers."""
    t = str(text)
    if key:
        t = t.replace(key, "[KEY]")
    t = re.sub(r"sk-[A-Za-z0-9_\-\*\.]+", "[KEY]", t)
    return re.sub(r"(?i)bearer\s+\S+", "Bearer [KEY]", t)


class JudgeError(RuntimeError):
    pass


def load_key() -> str:
    """The key from the key file only (the environment is ignored on purpose: no other key may be used); held in memory, never printed."""
    k = L.find_openai_key(env={}, env_files=(KEY_FILE,))
    if not k:
        raise SystemExit(f"no OPENAI_API_KEY in {KEY_FILE} (the value is never printed)")
    return k


class JudgeBackend(L.OpenAIResponsesBackend):
    """kcalpath_llm's Responses API backend with a strict JSON schema, no reasoning blobs in the cache, no temperature (none of the three models accepts one) and
    exception text scrubbed of the key.  A distinct `name` keeps its requests apart in the request cache."""
    name = "openai-responses-namejudge-v1"

    def __init__(self, model: str, effort: str = EFFORT, api_key: str | None = None, opener=None, timeout: float = 300.0):
        super().__init__(model, effort=effort, api_key=api_key, timeout=timeout, opener=opener, structured=True)

    def metadata(self) -> dict:
        return dict(backend=self.name, model=self.model, effort=self.effort, temperature="not sent (not accepted by the model)", store=False, strict_schema=True)

    def build_request(self, system, tools, messages, schema, max_tokens) -> dict:
        req = super().build_request(system, tools, messages, schema, max_tokens)
        req.pop("include", None)
        req["text"] = {"format": {"type": "json_schema", "name": "judgments", "schema": schema, "strict": True}}
        return req

    def complete(self, req: dict) -> dict:
        err = None
        for attempt in range(4):
            try:
                return super().complete(req)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:       # transient network trouble (HTTP statuses are handled by the base class)
                err = e
                time.sleep(2 ** attempt * 2)
            except Exception as e:                                                    # noqa: BLE001
                raise JudgeError(scrub(f"{type(e).__name__}: {e}", self.api_key)) from None
        raise JudgeError(scrub(f"{type(err).__name__}: {err}", self.api_key)) from None


def make_client(model: str, effort: str = EFFORT, offline: bool = False, opener=None, key: str | None = None, cache_dir=None, max_usd: float = TRACK_CAP_USD):
    check = L.check_openai_model
    check(model)
    if offline:
        key = "offline-no-key"
    elif key is None:
        key = load_key()
    be = JudgeBackend(model, effort, api_key=key, opener=opener)
    return L.LLMClient(be, cache_dir=cache_dir or CACHE, offline=offline, max_usd=max_usd), be


def spend_now(cache_dir=None) -> float:
    return L.ledger_total(Path(cache_dir or CACHE) / "ledger.jsonl")


def write_spend(cache_dir=None, spend_path=None) -> dict:
    """spend.json next to the cache (same fields as the project's kcalpath record) plus the project total = the earlier record + this track."""
    cache_dir = Path(cache_dir or CACHE)
    summ = L.ledger_summary(cache_dir / "ledger.jsonl")
    try:
        before = float(json.loads(PROJECT_SPEND.read_text())["total_usd"])
    except (OSError, ValueError, KeyError):
        before = None
    by_run: dict[str, dict] = {}
    lp = cache_dir / "ledger.jsonl"
    for line in (lp.read_text().splitlines() if lp.exists() else []):
        if line.strip():
            r = json.loads(line)
            m = re.match(r"nj:([^:]+):", r.get("tag") or "")
            name = m.group(1) if m else ((r.get("tag") or "?").split(":")[0])
            d = by_run.setdefault(name, dict(calls=0, input_tokens=0, output_tokens=0, usd=0.0))
            d["calls"] += 1
            d["input_tokens"] += r.get("input_tokens", 0)
            d["output_tokens"] += r.get("output_tokens", 0)
            d["usd"] = round(d["usd"] + r.get("usd", 0.0), 6)
    rec = dict(track="MAIN/namejudge", total_usd=round(summ["usd"], 6), cap_usd=TRACK_CAP_USD, calls=summ["calls"], updated=L.now_iso(), by_model=summ["by_model"], by_run=by_run,
               project_before_usd=before, project_total_usd=(None if before is None else round(before + summ["usd"], 6)), project_cap_usd=75.0)
    p = Path(spend_path or (cache_dir.parent / "spend.json"))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec, indent=1))
    return rec


# ------------------------------------------------------------------------------------------------------------------ batching, parsing, cost
def make_batches(pairs: list[tuple[str, str]], seed: int, size: int = BATCH) -> list[list[tuple[str, str]]]:
    """Pairs shuffled with a fixed seed (numpy PCG64 permutation of the sorted list), cut into the fewest batches of at most `size`, sizes as equal as possible."""
    items = sorted(set(pairs))
    if not items:
        return []
    perm = np.random.default_rng(seed).permutation(len(items))
    items = [items[i] for i in perm]
    k = math.ceil(len(items) / size)
    base, extra = divmod(len(items), k)
    out, pos = [], 0
    for b in range(k):
        n = base + (1 if b < extra else 0)
        out.append(items[pos:pos + n])
        pos += n
    return out


def user_text(batch: list[tuple[str, str]]) -> str:
    lines = [json.dumps({"id": i + 1, "reference": r, "predicted": p}, ensure_ascii=False) for i, (r, p) in enumerate(batch)]
    return "Pairs:\n" + "\n".join(lines) + f"\nJudge each of the {len(batch)} pair ids once."


def parse_verdicts(text: str, k: int) -> tuple[dict[int, tuple[str, str]], list[str]]:
    """{id: (relation, confidence)} for the ids answered validly exactly once, and the list of problems.  Nothing is repaired."""
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return {}, ["not JSON"]
    arr = obj.get("judgments") if isinstance(obj, dict) else None
    if not isinstance(arr, list):
        return {}, ["no judgments list"]
    out: dict[int, tuple[str, str]] = {}
    bad, problems = set(), []
    for it in arr:
        if not isinstance(it, dict):
            problems.append("item is not an object")
            continue
        i, rel, conf = it.get("id"), it.get("relation"), it.get("confidence")
        if isinstance(i, bool) or not isinstance(i, int) or not 1 <= i <= k:
            problems.append(f"bad id {i!r}")
            continue
        if rel not in RELATIONS or conf not in CONFIDENCES:
            problems.append(f"bad value for id {i}")
            bad.add(i)
            continue
        if i in out or i in bad:
            problems.append(f"duplicate id {i}")
            bad.add(i)
            continue
        out[i] = (rel, conf)
    for i in bad:
        out.pop(i, None)
    return out, problems


def est_tokens_in(batch) -> float:
    return (len(INSTRUCTIONS) + len(user_text(batch))) / 3.2          # conservative: JSON text with short words runs at 3 to 3.5 characters per token


def measured_out_per_pair(model: str, cache_dir=None) -> float | None:
    """Mean output tokens (reasoning included) per pair from this track's own ledger (tags 'nj:<run>:b<i>:n<pairs>'), None before any measurement."""
    p = Path(cache_dir or CACHE) / "ledger.jsonl"
    if not p.exists():
        return None
    out = pairs = 0
    for line in p.read_text().splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        m = re.match(r"nj:[^:]+:b\d+:n(\d+)$", r.get("tag") or "")
        if m and (r.get("model") or "").startswith(model):
            out += r.get("output_tokens", 0)
            pairs += int(m.group(1))
    return out / pairs if pairs else None


def estimate_cost(model: str, batches: list[list], cache_dir=None, safety: float = 1.5) -> dict:
    """USD upper-ish estimate of sending `batches`: input tokens from the text length, output tokens per pair from this track's measured mean for the model (150 per
    pair before any measurement), times a safety factor."""
    per_pair = measured_out_per_pair(model, cache_dir)
    per_pair_used = 150.0 if per_pair is None else per_pair
    tin = sum(est_tokens_in(b) for b in batches)
    tout = sum(len(b) * per_pair_used + 30 for b in batches)
    usd = L.cost_usd(model, dict(input_tokens=tin, output_tokens=tout, cache_read_input_tokens=0, cache_creation_input_tokens=0)) * safety
    return dict(requests=len(batches), tokens_in=int(tin), tokens_out=int(tout), out_per_pair=per_pair_used, measured=per_pair is not None, usd=usd)


class BudgetStop(RuntimeError):
    pass


# ------------------------------------------------------------------------------------------------------------------ judgments store
JUDG = OUT / "judgments.jsonl"
JUDGES = OUT / "judges.json"


def load_judgments(path=None, rubric: str = RUBRIC_HASH) -> dict[str, dict[tuple[str, str], dict]]:
    """{run: {(ref, pred): record}} for the lines of the current rubric hash (lines of another hash are ignored)."""
    path = Path(path or JUDG)
    out: dict[str, dict] = defaultdict(dict)
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("rubric") == rubric:
                    out[r["run"]][(r["ref"], r["pred"])] = r
    return out


def append_judgments(recs: list[dict], path=None) -> None:
    path = Path(path or JUDG)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        for r in sorted(recs, key=lambda x: (x["run"], x["ref"], x["pred"])):
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=False) + "\n")


def load_judges() -> dict:
    return json.loads(JUDGES.read_text()) if JUDGES.exists() else {}


def set_role(role: str, info: dict) -> None:
    j = load_judges()
    j[role] = info
    JUDGES.parent.mkdir(parents=True, exist_ok=True)
    JUDGES.write_text(json.dumps(j, indent=1, sort_keys=True))


def run_verdicts(runs: dict, role: str, judges: dict | None = None) -> dict[tuple[str, str], str] | None:
    """{(ref, pred): relation} of the run behind a role (J1, J1b, J2, REV), None when the role is not assigned."""
    judges = load_judges() if judges is None else judges
    if role not in judges:
        return None
    return {k: v["relation"] for k, v in runs.get(judges[role]["run"], {}).items()}


# ------------------------------------------------------------------------------------------------------------------ the judge runner
def judge_pairs(pairs: list[tuple[str, str]], *, model: str, run: str, seed: int, effort: str = EFFORT, role: str | None = None, offline: bool = False, dry_run: bool = False,
                workers: int = 4, size: int = BATCH, opener=None, key: str | None = None, cache_dir=None, judgments_path=None, max_rounds: int = 2, log=print) -> dict:
    """Judge `pairs` (ordered (reference, predicted) in judge form) with `model`.  Pairs already judged under this run id are skipped.  Batches of about `size`, shuffled
    with `seed`, sent through the request cache.  Pairs the model leaves unanswered or answers invalidly are re-asked (up to `max_rounds` times, other shuffle) and, if
    still missing, reported (nothing is defaulted).  Before sending, the cost is estimated and the run stops when the track total would pass the cap."""
    done = load_judgments(judgments_path).get(run, {})
    todo = [p for p in sorted(set(pairs)) if p not in done]
    summary = dict(run=run, model=model, effort=effort, pairs=len(set(pairs)), already=len(set(pairs)) - len(todo), requests=0, cache_hits=0, calls=0, usd=0.0,
                   tokens_in=0, tokens_out=0, repairs=0, missing=0, models_returned=[])
    if not todo:
        return summary
    batches = make_batches(todo, seed, size)
    est = estimate_cost(model, batches, cache_dir)
    spent = spend_now(cache_dir)
    log(f"[{run}] {len(todo)} pairs in {len(batches)} requests to {model} (effort {effort}); estimate {est['usd']:.4f} USD "
        f"({'measured' if est['measured'] else 'default'} {est['out_per_pair']:.0f} output tokens per pair); track total so far {spent:.4f} of {TRACK_CAP_USD:.2f} USD")
    if dry_run:
        summary["estimate"] = est
        return summary
    if spent + est["usd"] > TRACK_CAP_USD:
        raise BudgetStop(f"the track total {spent:.4f} + estimate {est['usd']:.4f} USD would pass the cap of {TRACK_CAP_USD:.2f} USD: nothing sent")
    client, _ = make_client(model, effort, offline=offline, opener=opener, key=key, cache_dir=cache_dir)
    lock = threading.Lock()
    recs: list[dict] = []
    models_seen: set[str] = set()

    def send(b_idx: int, batch: list[tuple[str, str]], tag_run: str) -> tuple[int, list[tuple[str, str]], dict]:
        tag = f"nj:{tag_run}:b{b_idx}:n{len(batch)}"
        resp = client.chat(INSTRUCTIONS, [], [{"role": "user", "content": user_text(batch)}], SCHEMA, MAX_OUTPUT_TOKENS, tag=tag)
        return b_idx, batch, resp

    pending = todo
    for rnd in range(max_rounds + 1):
        bs = batches if rnd == 0 else make_batches(pending, SEEDS["repair"] + seed + rnd, size)
        failed: list[tuple[str, str]] = []
        with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
            futs = [ex.submit(send, i, b, run if rnd == 0 else f"{run}r{rnd}") for i, b in enumerate(bs)]
            for fu in futs:
                i, batch, resp = fu.result()
                got, problems = parse_verdicts(L._text_of(resp["content"]), len(batch))
                with lock:
                    summary["requests"] += 1
                    summary["cache_hits"] += 1 if resp.get("cached") else 0
                    if not resp.get("cached"):
                        summary["calls"] += 1
                        summary["usd"] += resp.get("cost_usd", 0.0)
                        summary["tokens_in"] += resp["usage"]["input_tokens"] + resp["usage"].get("cache_read_input_tokens", 0)
                        summary["tokens_out"] += resp["usage"]["output_tokens"]
                    models_seen.add(resp.get("model") or model)
                    for j, (rel, conf) in got.items():
                        ref, pred = batch[j - 1]
                        recs.append(dict(ref=ref, pred=pred, relation=rel, confidence=conf, model=resp.get("model") or model, req_model=model, rubric=RUBRIC_HASH, run=run))
                    failed += [batch[j - 1] for j in range(1, len(batch) + 1) if j not in got]
                if problems:
                    log(f"[{run}] batch {i} round {rnd}: {len(problems)} problem(s): {problems[:3]}")
        if not failed:
            pending = []
            break
        pending = sorted(set(failed))
        summary["repairs"] += len(pending)
        log(f"[{run}] round {rnd}: {len(pending)} pair(s) unanswered or invalid, asking again" if rnd < max_rounds else f"[{run}] {len(pending)} pair(s) still missing")
    summary["missing"] = len(pending)
    summary["models_returned"] = sorted(models_seen)
    append_judgments(recs, judgments_path)
    if role and not pending:
        set_role(role, dict(run=run, model=model, models_returned=summary["models_returned"], effort=effort, seed=seed, rubric=RUBRIC_HASH, pairs=summary["pairs"]))
    write_spend(cache_dir)
    log(f"[{run}] done: {summary['requests']} requests ({summary['calls']} calls, {summary['cache_hits']} cache hits), {summary['usd']:.4f} USD, "
        f"{summary['tokens_in']} in / {summary['tokens_out']} out tokens, {summary['missing']} missing; track total {spend_now(cache_dir):.4f} USD")
    return summary


# ------------------------------------------------------------------------------------------------------------------ controls
def control_pairs() -> list[tuple[str, str]]:
    return [(a, b) for a, b, _ in CONTROLS]


def score_controls(verdicts: dict[tuple[str, str], str]) -> dict:
    """Five-way and binary (same / narrower / broader against group / different) right counts of one control run; a control with no verdict counts as wrong."""
    five = binary = answered = 0
    misses = []
    for a, b, e in CONTROLS:
        v = verdicts.get((a, b))
        answered += v is not None
        five += v == e
        binary += v is not None and ((v in OK_RELATIONS) == (e in OK_RELATIONS))
        if v != e:
            misses.append((a, b, e, v))
    n = len(CONTROLS)
    return dict(n=n, answered=answered, five=five, binary=binary, passed=(answered == n and binary >= CONTROL_PASS["binary"] and five >= CONTROL_PASS["five"]), misses=misses)


# ------------------------------------------------------------------------------------------------------------------ statistics (numpy only)
def cohen_kappa(a: list, b: list) -> float:
    n = len(a)
    if n == 0:
        return float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / n ** 2
    return float("nan") if pe >= 1 else (po - pe) / (1 - pe)


def kappa_ci(a: list, b: list, B: int = 2000, seed: int = SEEDS["kappa"]) -> tuple[float, float, float]:
    """Cohen's kappa and a 95 % percentile bootstrap over pairs (the pairs are unique name pairs, not clustered by scene)."""
    aa, bb = np.array(a, object), np.array(b, object)
    rng = np.random.default_rng(seed)
    ks = []
    for _ in range(B):
        i = rng.integers(0, len(aa), len(aa))
        ks.append(cohen_kappa(aa[i].tolist(), bb[i].tolist()))
    return cohen_kappa(a, b), float(np.nanpercentile(ks, 2.5)), float(np.nanpercentile(ks, 97.5))


def confusion(a: list, b: list, labels: list) -> np.ndarray:
    ix = {l: i for i, l in enumerate(labels)}
    m = np.zeros((len(labels), len(labels)), int)
    for x, y in zip(a, b):
        m[ix[x], ix[y]] += 1
    return m


def roc_auc(scores, labels) -> float:
    """Area under the ROC curve = P(score of a random positive > score of a random negative) + half the ties (Mann-Whitney, average ranks)."""
    s, y = np.asarray(scores, float), np.asarray(labels, bool)
    n1, n0 = int(y.sum()), int((~y).sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    u, inv, cnt = np.unique(s, return_inverse=True, return_counts=True)
    start = np.cumsum(cnt) - cnt + 1
    rank = (start + (cnt - 1) / 2.0)[inv]
    return float((rank[y].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def prf(pred, truth) -> tuple[float, float, float]:
    p, t = np.asarray(pred, bool), np.asarray(truth, bool)
    tp, fp, fn = int((p & t).sum()), int((p & ~t).sum()), int((~p & t).sum())
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else float("nan")
    return prec, rec, f1


def best_f1_threshold(scores, labels) -> tuple[float, float]:
    """Threshold t (predict positive when score >= t, t one of the observed scores) with the best F1 on the given data; ties go to the larger t.  Returns (t, F1)."""
    s, y = np.asarray(scores, float), np.asarray(labels, bool)
    order = np.argsort(-s, kind="mergesort")
    ss, yy = s[order], y[order]
    tp, fp = np.cumsum(yy), np.cumsum(~yy)
    last = np.r_[ss[1:] != ss[:-1], True]                      # a threshold sits at the end of each run of equal scores
    P = int(y.sum())
    f1 = 2 * tp / np.maximum(tp + fp + P, 1)                   # 2 tp / (2 tp + fp + fn) with fn = P - tp
    f1 = np.where(last, f1, -1.0)
    k = int(np.argmax(f1))                                     # first maximum = largest threshold
    return float(ss[k]), float(f1[k])


def boot_idx(S: int, B: int = BOOT_B, seed: int = 0) -> np.ndarray:
    """Scene resamples, drawn exactly as the scorer's boot1 / boot2 draw them (np.random.default_rng(0) afresh, G scenes with replacement per replicate; one call
    of size (B, G) is the same stream as B calls of size G), so the intervals of the registered levels reproduce the published ones."""
    return np.random.default_rng(seed).integers(0, S, size=(B, S))


def ratio_ci(k: np.ndarray, n: np.ndarray, idx: np.ndarray) -> tuple[float, float, float]:
    """sum(k) / sum(n) over scenes with the scene-clustered percentile interval (k, n per scene)."""
    r = k[idx].sum(1) / n[idx].sum(1)
    return float(k.sum() / n.sum()), float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))


def median_ci(v: np.ndarray, idx: np.ndarray) -> tuple[float, float, float]:
    d = np.median(v[idx], axis=1)
    return float(np.median(v)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def pct(x: float, nd: int = 1) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:.{nd}f}"


def ci_str(t, nd: int = 1, scale: float = 100.0, signed: bool = False) -> str:
    f = (lambda x: f"{x * scale:+.{nd}f}") if signed else (lambda x: f"{x * scale:.{nd}f}")
    return f"{f(t[0])} [{f(t[1])}, {f(t[2])}]"


def md_table(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


# ------------------------------------------------------------------------------------------------------------------ embeddings
def embed_names_openai(names: list[str], *, cache_dir=None, opener=None, key: str | None = None, offline: bool = False, log=print) -> dict[str, list[float]]:
    """text-embedding-3-small vectors of `names` (judge form), in requests of 200 names through a request cache next to the chat cache; cost to the same ledger."""
    cache_dir = Path(cache_dir or CACHE)
    cache_dir.mkdir(parents=True, exist_ok=True)
    ecache = cache_dir.parent / "emb_cache"
    ecache.mkdir(parents=True, exist_ok=True)
    out: dict[str, list[float]] = {}
    names = sorted(set(names))
    for i in range(0, len(names), 200):
        chunk = names[i:i + 200]
        ck = L.sha(L.canon(["openai-embeddings", EMBED_MODEL, chunk]))
        f = ecache / f"{ck}.json"
        if f.exists():
            body = json.loads(f.read_text())
        else:
            if offline:
                raise L.CacheMiss(f"offline: no cached embeddings for request {ck[:12]}")
            spent = spend_now(cache_dir)
            est = sum(len(n) for n in chunk) / 3.0 * EMBED_USD_PER_M / 1e6
            if spent + est > TRACK_CAP_USD:
                raise BudgetStop("embedding request would pass the track cap")
            key = key or load_key()
            req = urllib.request.Request("https://api.openai.com/v1/embeddings", data=json.dumps({"model": EMBED_MODEL, "input": chunk, "encoding_format": "float"}).encode(),
                                         method="POST", headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
            body = None
            for attempt in range(5):
                try:
                    with (opener or urllib.request.urlopen)(req, timeout=300) as resp:
                        body = json.loads(resp.read().decode())
                    break
                except urllib.error.HTTPError as e:
                    detail = scrub(e.read().decode(errors="replace")[:300], key)
                    if e.code in (429, 500, 502, 503, 504) and attempt < 4:
                        time.sleep(2 ** attempt * 2)
                        continue
                    raise JudgeError(f"HTTP {e.code} from the embeddings API: {detail}") from None
                except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                    if attempt < 4:
                        time.sleep(2 ** attempt * 2)
                        continue
                    raise JudgeError(scrub(f"{type(e).__name__}: {e}", key)) from None
            tok = int((body.get("usage") or {}).get("prompt_tokens") or (body.get("usage") or {}).get("total_tokens") or 0)
            usd = tok * EMBED_USD_PER_M / 1e6
            f.write_text(json.dumps(L.redact(dict(model=body.get("model"), usage=body.get("usage"), data=body["data"], names=chunk)), ensure_ascii=False))
            with open(cache_dir / "ledger.jsonl", "a") as lf:
                lf.write(json.dumps(dict(ts=L.now_iso(), key=ck[:16], model=body.get("model") or EMBED_MODEL, tag=f"emb:{len(chunk)}", usd=usd, input_tokens=tok, output_tokens=0,
                                         cache_read_input_tokens=0, cache_creation_input_tokens=0)) + "\n")
            log(f"[embed] {len(chunk)} names, {tok} tokens, {usd:.6f} USD")
            write_spend(cache_dir)
        for nm, d in zip(chunk, sorted(body["data"], key=lambda x: x["index"])):
            out[nm] = d["embedding"]
    return out


def embed_names_local(names: list[str], model_dir=None) -> dict[str, list[float]]:
    """Vectors of a local sentence-transformers model on CPU.  The model directory is untrusted data: no remote code, no network (HF_HUB_OFFLINE), safetensors only.
    Needs sentence-transformers, so it runs under the throw-away venv's python (python -I name_judge.py embed --backend local)."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(str(model_dir or MODEL_DIR), device="cpu", trust_remote_code=False)
    names = sorted(set(names))
    v = m.encode(names, batch_size=64, normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True)
    return {n: [round(float(x), 6) for x in row] for n, row in zip(names, v)}


def vec_file(backend: str) -> Path:
    return EXT / f"emb_{backend}.json"


def store_vectors(backend: str, vecs: dict[str, list[float]], meta: dict) -> None:
    p = vec_file(backend)
    cur = json.loads(p.read_text()) if p.exists() else {"meta": meta, "vectors": {}}
    cur["meta"] = meta
    cur["vectors"].update(vecs)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cur))


def cosine_table(pairs: list[dict]) -> list[dict]:
    """id, ref, pred, exact and the cosine of the two names' vectors per available embedding backend."""
    vecs = {}
    for be in ("openai", "local"):
        if vec_file(be).exists():
            vecs[be] = {n: np.asarray(v, float) for n, v in json.loads(vec_file(be).read_text())["vectors"].items()}
    out = []
    for p in pairs:
        row = {"id": p["id"], "ref": p["ref"], "pred": p["pred"], "exact": p["exact"]}
        for be in ("openai", "local"):
            if be in vecs and p["ref"] in vecs[be] and p["pred"] in vecs[be]:
                a, b = vecs[be][p["ref"]], vecs[be][p["pred"]]
                row[f"cos_{be}"] = f"{float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b))):.6f}"
            else:
                row[f"cos_{be}"] = ""
        out.append(row)
    return out


def load_similarity(path=None) -> dict[str, dict[str, float]]:
    """{backend: {pair id: cosine}} from the committed similarity.tsv."""
    p = Path(path or OUT / "similarity.tsv")
    out: dict[str, dict[str, float]] = {"openai": {}, "local": {}}
    if p.exists():
        for r in read_tsv(p):
            for be in out:
                if r.get(f"cos_{be}"):
                    out[be][r["id"]] = float(r[f"cos_{be}"])
    return out


# ------------------------------------------------------------------------------------------------------------------ agreement
def verdict_maps(pairs: list[dict], runs: dict, judges: dict) -> dict[str, dict[str, dict]]:
    """{role: {pair id: record}} for J1, J1b, J2 and REV where assigned (REV records are keyed by the id of the ORIGINAL pair)."""
    by_pair = {(p["ref"], p["pred"]): p["id"] for p in pairs}
    out: dict[str, dict[str, dict]] = {}
    for role in ("J1", "J1b", "J2"):
        if role in judges:
            out[role] = {by_pair[k]: v for k, v in runs.get(judges[role]["run"], {}).items() if k in by_pair}
    if "REV" in judges:
        out["REV"] = {by_pair[(k[1], k[0])]: v for k, v in runs.get(judges["REV"]["run"], {}).items() if (k[1], k[0]) in by_pair}
    return out


def agreement_stats(a: list[str], b: list[str], B: int = 2000) -> dict:
    """Agreement of two lists of five-way labels: share, five-way and binary (same / narrower / broader against group / different) Cohen's kappa with bootstrap intervals,
    both confusion tables (rows = first rater)."""
    ba = ["ok" if x in OK_RELATIONS else "not" for x in a]
    bb = ["ok" if x in OK_RELATIONS else "not" for x in b]
    return dict(n=len(a), agree5=float(np.mean([x == y for x, y in zip(a, b)])) if a else float("nan"), agree2=float(np.mean([x == y for x, y in zip(ba, bb)])) if a else float("nan"),
                kappa5=kappa_ci(a, b, B), kappa2=kappa_ci(ba, bb, B), conf5=confusion(a, b, RELATIONS), conf2=confusion(ba, bb, ["ok", "not"]))


def fmt_agreement(name_a: str, name_b: str, st: dict) -> str:
    k5, k2 = st["kappa5"], st["kappa2"]
    L_ = [f"{name_a} against {name_b}: n = {st['n']} pairs; agree five-way {100 * st['agree5']:.1f} %, binary {100 * st['agree2']:.1f} %; "
          f"kappa five-way {k5[0]:.3f} [{k5[1]:.3f}, {k5[2]:.3f}], binary {k2[0]:.3f} [{k2[1]:.3f}, {k2[2]:.3f}] (95 % bootstrap over pairs)", "",
          f"five-way confusion (rows {name_a}, columns {name_b}):", "", md_table([""] + RELATIONS, [[RELATIONS[i]] + [int(x) for x in st["conf5"][i]] for i in range(5)]), "",
          f"binary confusion (rows {name_a}, columns {name_b}; ok = same, narrower or broader):", "", md_table(["", "ok", "not"], [[l, *[int(x) for x in st["conf2"][i]]] for i, l in enumerate(["ok", "not"])])]
    return "\n".join(L_)


def read_other_verdicts(path) -> dict[str, str]:
    """A TSV with the columns id and relation, or the owner's sheet (a .csv with the columns id and verdict; rows with an empty verdict are skipped)."""
    if str(path).endswith(".csv"):
        rows = read_csv(path)
        col = "verdict"
    else:
        rows = read_tsv(path)
        col = "relation"
    if not rows or "id" not in rows[0] or col not in rows[0]:
        raise SystemExit(f"{path}: needs a header with the columns id and {col}")
    out = {}
    for r in rows:
        rel = (r[col] or "").strip().lower()
        if not rel and col == "verdict":
            continue
        if rel not in RELATIONS:
            raise SystemExit(f"{path}: id {r['id']}: {col} {rel!r} is not one of {RELATIONS}")
        out[r["id"].strip()] = rel
    return out


def cmd_agreement(a) -> int:
    pairs = load_pairs()
    judges = load_judges()
    runs = load_judgments()
    maps = verdict_maps(pairs, runs, judges)
    other = read_other_verdicts(a.tsv)
    unknown = [i for i in other if i not in {p["id"] for p in pairs}]
    if unknown:
        raise SystemExit(f"{len(unknown)} id(s) are not in pairs.tsv, first: {unknown[:3]}")
    txt = []
    for role in ("J1", "J2"):
        if role not in maps:
            txt.append(f"{role}: not assigned")
            continue
        ids = [i for i in other if i in maps[role]]
        st = agreement_stats([maps[role][i]["relation"] for i in ids], [other[i] for i in ids])
        txt.append(fmt_agreement(role, "the other verdicts", st))
    print("\n\n".join(txt))
    return 0


# ------------------------------------------------------------------------------------------------------------------ rows and levels
LEVELS = ["exact", "price", "judge_same", "judge_ok"]
SENS_LEVELS = ["j2_same", "j2_ok", "both_ok"]
T6_LEVELS = ["exact_raw", "exact", "price", "judge_same", "judge_ok"]
LEVEL_TITLE = {"exact_raw": "exact, raw string (the shortlist file's flag)", "exact": "exact", "price": "price", "judge_same": "judge_same", "judge_ok": "judge_ok", "j2_same": "J2 same", "j2_ok": "J2 ok", "both_ok": "both judges ok"}
DOCS = {"sealed": [("docs/CONFIRM_RESULTS.md", None)], "val": [("docs/VAL_DEV_TABLE.md", "95")], "dev": [("docs/VAL_DEV_TABLE.md", "DEV (21)")]}


def _f(x) -> float:
    return float("nan") if x in ("", None, "None") else float(x)


def load_set_rows(name: str, sets: dict | None = None) -> dict[str, list[dict]]:
    """{arm: rows} of one set, typed, every arm sorted by (scene, gid) and checked to hold the same items."""
    d = Path((sets or SETS)[name])
    per: dict[str, list[dict]] = defaultdict(list)
    for r in read_csv(d / "rows_items.csv"):
        per[r["arm"]].append(dict(scene=r["scene"], gid=int(r["gid"]), true=r["true_name"], pred=r["pred_name"], found=int(r["found"]), exact=int(r["exact"]), price=int(r["price"]),
                                  V_g=_f(r["V_g"]), V_hat=_f(r["V_hat"]), true_kcal=_f(r["true_kcal"]), pred_kcal=_f(r["pred_kcal"])))
    keys = None
    for arm in per:
        per[arm].sort(key=lambda x: (x["scene"], x["gid"]))
        k = [(x["scene"], x["gid"]) for x in per[arm]]
        if keys is None:
            keys = k
        elif k != keys:
            raise SystemExit(f"{name}: arm {arm} does not hold the same scored items as the other arms")
    return dict(per)


def relation_of(row: dict, V: dict | None) -> str | None:
    """J relation of an item row: None for a missed item, 'same' for identical judge forms, else the verdict (KeyError names the missing pair)."""
    if not row["found"] or not row["pred"]:
        return None
    ref, pred = judge_form(row["true"]), judge_form(row["pred"])
    if not ref or ref == pred:
        return "same"
    if V is None:
        return None
    return V[(ref, pred)]


def item_levels(rows: list[dict], V1: dict, V2: dict | None = None) -> dict[str, np.ndarray]:
    """0/1 arrays over the rows: exact, price (from the scorer's rows), judge_same, judge_ok (J1) and, with a second judge, j2_same, j2_ok, both_ok.  Exact implies both
    judge levels; a missed item is 0 everywhere."""
    ex = np.array([r["exact"] for r in rows], float)
    out = {"exact": ex, "price": np.array([r["price"] for r in rows], float)}
    rel1 = [relation_of(r, V1) for r in rows]
    out["judge_same"] = np.array([float(e or (x == "same")) for e, x in zip(ex, rel1)])
    out["judge_ok"] = np.array([float(e or (x in OK_RELATIONS)) for e, x in zip(ex, rel1)])
    if V2 is not None:
        rel2 = [relation_of(r, V2) for r in rows]
        out["j2_same"] = np.array([float(e or (x == "same")) for e, x in zip(ex, rel2)])
        out["j2_ok"] = np.array([float(e or (x in OK_RELATIONS)) for e, x in zip(ex, rel2)])
        out["both_ok"] = np.array([float(e or (x in OK_RELATIONS and y in OK_RELATIONS)) for e, x, y in zip(ex, rel1, rel2)])
    return out


class SetLv:
    """One set with its arms' rows, level arrays and per-scene counts, on the scene resamples of the scorer."""

    def __init__(self, name: str, V1: dict, V2: dict | None, B: int = BOOT_B, sets: dict | None = None):
        self.name = name
        self.rows = load_set_rows(name, sets)
        self.arms = [a for a in ARMS_MAIN + ARMS_DIAG if a in self.rows]
        first = self.rows[self.arms[0]]
        self.scenes = sorted({r["scene"] for r in first})
        ix = {s: i for i, s in enumerate(self.scenes)}
        self.sid = np.array([ix[r["scene"]] for r in first])
        self.S = len(self.scenes)
        self.n_s = np.bincount(self.sid, minlength=self.S).astype(float)
        self.lv = {a: item_levels(self.rows[a], V1, V2) for a in self.arms}
        self.has_j2 = V2 is not None
        self.idx = boot_idx(self.S, B, 0)

    def k_s(self, arm: str, level: str) -> np.ndarray:
        return np.bincount(self.sid, weights=self.lv[arm][level], minlength=self.S)

    def rate(self, arm: str, level: str) -> tuple[float, float, float]:
        return ratio_ci(self.k_s(arm, level), self.n_s, self.idx)

    def diff(self, a: str, b: str, level: str) -> tuple[float, float, float]:
        return ratio_ci(self.k_s(a, level) - self.k_s(b, level), self.n_s, self.idx)

    def levels(self) -> list[str]:
        return LEVELS + (SENS_LEVELS if self.has_j2 else [])


def pair_stats_of(sl: SetLv, arm: str) -> Counter:
    return Counter((judge_form(r["true"]), judge_form(r["pred"])) for r in sl.rows[arm] if r["found"] and r["pred"])


# ------------------------------------------------------------------------------------------------------------------ T1, T2, T3
def table_t1(sls: dict[str, SetLv]) -> tuple[str, list[dict]]:
    csv_rows, md = [], ["## T1. Right name on the right item, per arm, four levels (items = every scored item, a missed item is wrong at every level)", "",
                        "Intervals: 95 % scene-clustered percentile bootstrap, B = 10 000, the scorer's resamples. exact and price are the registered levels (the scorer's rows); judge_same and "
                        "judge_ok are the J1 levels of this document (exact OR relation same; exact OR relation in same / narrower / broader). Sensitivity: J2's verdicts, and exact OR "
                        "(J1 ok AND J2 ok). The sealed-set rows are EXPLORATORY, POST HOC, NOT PRE-REGISTERED.", ""]
    for sname, sl in sls.items():
        n_items = int(sl.n_s.sum())
        md += [f"### {SET_TITLE[sname]}: {sl.S} scenes, {n_items} scored items per arm", ""]
        for title, lvls in (("J1 levels", LEVELS), ("sensitivity: second judge", SENS_LEVELS if sl.has_j2 else [])):
            if not lvls:
                continue
            rows = []
            for arm in sl.arms:
                cells = []
                for lv in lvls:
                    t = sl.rate(arm, lv)
                    cells.append(ci_str(t))
                    csv_rows.append(dict(set=sname, arm=arm, level=lv, pct=f"{100 * t[0]:.4f}", lo=f"{100 * t[1]:.4f}", hi=f"{100 * t[2]:.4f}", items=n_items, scenes=sl.S))
                rows.append([arm + (" (diagnostic)" if arm in ARMS_DIAG else "")] + cells)
            md += [f"{title} (percent of scored items)", "", md_table(["arm"] + [LEVEL_TITLE[l] for l in lvls], rows), ""]
    return "\n".join(md), csv_rows


CONTRASTS = [("FROZEN1", "BASE"), ("FROZEN1", "NAM8")]


def table_t2(sls: dict[str, SetLv]) -> tuple[str, list[dict]]:
    csv_rows, md = [], ["## T2. Differences in right-name accuracy, percentage points (first arm minus second; paired by item, scene-clustered 95 % interval, B = 10 000)", "",
                        "Sealed-set rows: EXPLORATORY, POST HOC, NOT PRE-REGISTERED (the registered contrasts are in docs/CONFIRM_RESULTS.md).", ""]
    for sname, sl in sls.items():
        rows = []
        for a, b in CONTRASTS:
            if a in sl.arms and b in sl.arms:
                cells = []
                for lv in sl.levels():
                    t = sl.diff(a, b, lv)
                    cells.append(ci_str(t, signed=True))
                    csv_rows.append(dict(set=sname, contrast=f"{a} - {b}", level=lv, diff_pp=f"{100 * t[0]:.4f}", lo=f"{100 * t[1]:.4f}", hi=f"{100 * t[2]:.4f}"))
                rows.append([f"{a} - {b}"] + cells)
        md += [f"### {SET_TITLE[sname]}", "", md_table(["contrast"] + [LEVEL_TITLE[l] for l in sl.levels()], rows), ""]
    return "\n".join(md), csv_rows


def table_t3(sls: dict[str, SetLv], V1: dict, conf1: dict, top: int = 25) -> tuple[str, list[dict]]:
    csv_rows, md = [], ["## T3. FROZEN1: price against judge_ok (J1)", "",
                        "Items = scored items of arm FROZEN1; judge_ok = exact OR relation in same / narrower / broader. Sealed-set rows: EXPLORATORY, POST HOC, NOT PRE-REGISTERED.", ""]
    for sname, sl in sls.items():
        arm = "FROZEN1"
        pr, ok = sl.lv[arm]["price"] > 0, sl.lv[arm]["judge_ok"] > 0
        n = len(pr)
        cells = {(p, o): int(((pr == p) & (ok == o)).sum()) for p in (True, False) for o in (True, False)}
        md += [f"### {SET_TITLE[sname]} ({n} items)", "",
               md_table(["", "judge_ok = 1", "judge_ok = 0", "total"],
                        [["price = 1", f"{cells[(True, True)]} ({pct(cells[(True, True)] / n)} %)", f"{cells[(True, False)]} ({pct(cells[(True, False)] / n)} %)", f"{cells[(True, True)] + cells[(True, False)]}"],
                         ["price = 0", f"{cells[(False, True)]} ({pct(cells[(False, True)] / n)} %)", f"{cells[(False, False)]} ({pct(cells[(False, False)] / n)} %)", f"{cells[(False, True)] + cells[(False, False)]}"],
                         ["total", f"{cells[(True, True)] + cells[(False, True)]}", f"{cells[(True, False)] + cells[(False, False)]}", f"{n}"]]), ""]
        for p, o, title in ((False, True, "accepted by the judge but priced wrong (price = 0, judge_ok = 1)"), (True, False, "priced right but judged a different food (price = 1, judge_ok = 0)")):
            cnt: Counter = Counter()
            for r, pp, oo in zip(sl.rows[arm], pr, ok):
                if bool(pp) == p and bool(oo) == o and r["found"] and r["pred"]:
                    cnt[(judge_form(r["true"]), judge_form(r["pred"]))] += 1
            ordered = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))
            tot = sum(cnt.values())
            rows = []
            for (ref, pred), c in ordered[:top]:
                rel = V1.get((ref, pred), "same" if ref == pred else "?")
                rows.append([ref, pred, c, rel, conf1.get((ref, pred), "")])
                csv_rows.append(dict(set=sname, cell=("accepted_priced_wrong" if o else "priced_right_different"), reference=ref, predicted=pred, items=c, relation=rel))
            md += [f"{title}: {tot} items in {len(cnt)} distinct pairs; top {min(top, len(cnt))} by count", "",
                   md_table(["reference", "predicted", "items", "J1 relation", "J1 confidence"], rows) if rows else "(none)", ""]
    return "\n".join(md), csv_rows


def _doc_cells(path: Path, arm: str, set_cell: str | None) -> list[list[str]]:
    out = []
    if path.exists():
        for line in path.read_text().splitlines():
            if line.startswith("|"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) > 4 and cells[0] == arm and (set_cell is None or (len(cells) > 1 and cells[1] == set_cell)):
                    out.append(cells)
    return out


def _cell_has(cells: list[str], s: str) -> bool:
    return any(c == s or c.startswith(s + " [") for c in cells)


def identity_checks(sls: dict[str, SetLv], lines: list[str]) -> bool:
    """The registered levels reproduced from the row files: exact and price per arm against the scorer's summary.json (point and interval) and against the numbers printed in
    docs/CONFIRM_RESULTS.md and docs/VAL_DEV_TABLE.md.  Returns False on any mismatch (the caller stops and reports)."""
    ok_all = True
    lines += ["## Identity check: the registered levels reproduced from the row files", "",
              "exact and price per arm recomputed from rows_items.csv (mean over scored items, scene-clustered bootstrap of the scorer's resamples) against the scorer's summary.json "
              "(point and interval) and against the numbers printed in the published tables of the documents. Tolerance 1e-9 on the point and 1e-6 on the interval ends.", ""]
    rows = []
    for sname, sl in sls.items():
        summ = json.loads((SETS[sname] / "summary.json").read_text())["absolute"]
        for arm in sl.arms:
            for lv, key in (("exact", "rnri_exact"), ("price", "rnri_price")):
                t = sl.rate(arm, lv)
                pub = summ.get(arm, {}).get(key)
                if pub is None:
                    rows.append([sname, arm, lv, ci_str(t), "(arm not in summary.json)", "-", "-"])
                    continue
                d_pt, d_ci = abs(t[0] - pub[0]), max(abs(t[1] - pub[1]), abs(t[2] - pub[2]))
                same_summary = d_pt < 1e-9 and d_ci < 1e-6
                docs_state = []
                for rel, set_cell in DOCS[sname]:
                    cands = _doc_cells(ROOT / rel, arm, set_cell)
                    if not cands:
                        docs_state.append("no row")
                        continue
                    s = f"{100 * t[0]:.1f}"
                    docs_state.append("match" if any(_cell_has(c, s) for c in cands) else "MISMATCH")
                good = same_summary and "MISMATCH" not in docs_state
                ok_all &= good
                rows.append([sname, arm, lv, ci_str(t), ci_str(pub), f"{d_pt:.1e} / {d_ci:.1e}", ("PASS" if good else "FAIL") + f" (doc: {', '.join(docs_state)})"])
    lines += [md_table(["set", "arm", "level", "recomputed %", "published (summary.json) %", "max |difference| point / interval", "result"], rows), ""]
    return ok_all


# ------------------------------------------------------------------------------------------------------------------ similarity as a classifier of the judge
def split_halves(ids: list[str], seed: int = SEEDS["halves"]) -> tuple[set[str], set[str]]:
    ids = sorted(ids)
    perm = np.random.default_rng(seed).permutation(len(ids))
    cut = math.ceil(len(ids) / 2)
    return {ids[i] for i in perm[:cut]}, {ids[i] for i in perm[cut:]}


def similarity_eval(pairs: list[dict], V1: dict, V2: dict | None, sim: dict, top: int = 25) -> dict:
    """Cosine similarity of the two names as a classifier of J1's judge_ok and judge_same on the non-exact pairs (exact pairs are decided by the exact rule; cosine 1.0 would make
    them trivially positive).  AUC on all of them; the threshold with the best F1 on half A, precision / recall / F1 on half B (and the halves swapped)."""
    P = [p for p in pairs if not p["exact"] and (p["ref"], p["pred"]) in V1]
    A, Bh = split_halves([p["id"] for p in P])
    pops = {"all pairs": P, "pairs seen in the row files": [p for p in P if sum(int(p[c]) for c in p if c.startswith("row_")) > 0],
            "shortlist-only pairs": [p for p in P if sum(int(p[c]) for c in p if c.startswith("row_")) == 0]}
    res = dict(n=len(P), nA=len(A), nB=len(Bh), rows=[], lists=[], backends={}, A=A, B=Bh)
    for be in ("openai", "local"):
        s = sim.get(be, {})
        if not P or any(p["id"] not in s for p in P):
            continue
        info = dict(thr={}, kappa={}, rows=[])
        for pop_name, pop in pops.items():
            for tname, tfun in (("judge_ok", lambda r: r in OK_RELATIONS), ("judge_same", lambda r: r == "same")):
                if not pop:
                    continue
                sc = np.array([s[p["id"]] for p in pop])
                y = np.array([tfun(V1[(p["ref"], p["pred"])]) for p in pop])
                inA = np.array([p["id"] in A for p in pop])
                row = dict(embedding=be, population=pop_name, target=tname, n=len(pop), positives=int(y.sum()), auc=roc_auc(sc, y))
                for tag, tr, te in (("", inA, ~inA), ("swapped", ~inA, inA)):
                    if y[tr].sum() == 0 or (~y[tr]).sum() == 0 or te.sum() == 0:
                        row.update({f"thr{tag}": float("nan"), f"prec{tag}": float("nan"), f"rec{tag}": float("nan"), f"f1{tag}": float("nan")})
                        continue
                    t, _ = best_f1_threshold(sc[tr], y[tr])
                    pr_, rc_, f1_ = prf(sc[te] >= t, y[te])
                    row.update({f"thr{tag}": t, f"prec{tag}": pr_, f"rec{tag}": rc_, f"f1{tag}": f1_})
                    if tag == "" and pop_name == "all pairs":
                        info["thr"][tname] = t
                info["rows"].append(row)
                res["rows"].append(row)
        if "judge_ok" in info["thr"]:
            t = info["thr"]["judge_ok"]
            inB = [p for p in P if p["id"] in Bh]
            j1b = ["ok" if V1[(p["ref"], p["pred"])] in OK_RELATIONS else "not" for p in inB]
            sb = ["ok" if s[p["id"]] >= t else "not" for p in inB]
            info["kappa"]["sim_vs_J1"] = cohen_kappa(j1b, sb)
            if V2 is not None and all((p["ref"], p["pred"]) in V2 for p in inB):
                j2b = ["ok" if V2[(p["ref"], p["pred"])] in OK_RELATIONS else "not" for p in inB]
                info["kappa"]["J2_vs_J1"] = cohen_kappa(j1b, j2b)
        order = sorted(P, key=lambda p: -s[p["id"]])
        diff = [p for p in order if V1[(p["ref"], p["pred"])] == "different"][:top]
        low = [p for p in reversed(order) if V1[(p["ref"], p["pred"])] in OK_RELATIONS][:top]
        res["lists"].append((be, "most similar pairs that J1 calls different", [(p["ref"], p["pred"], s[p["id"]], V1[(p["ref"], p["pred"])]) for p in diff]))
        res["lists"].append((be, "least similar pairs that J1 calls same, narrower or broader", [(p["ref"], p["pred"], s[p["id"]], V1[(p["ref"], p["pred"])]) for p in low]))
        res["backends"][be] = info
    return res


def sim_implied_levels(sl: SetLv, arm: str, sim_be: dict[str, float], thr: float) -> np.ndarray:
    """judge_ok as decided by similarity: exact OR cosine >= thr (pairs with identical judge forms are exact)."""
    out = []
    for r in sl.rows[arm]:
        if r["exact"]:
            out.append(1.0)
        elif not r["found"] or not r["pred"]:
            out.append(0.0)
        else:
            ref, pred = judge_form(r["true"]), judge_form(r["pred"])
            out.append(1.0 if ref == pred else float(sim_be[pair_id(ref, pred)] >= thr))
    return np.array(out)


def replace_rule(res: dict, sls: dict[str, SetLv], sim: dict) -> tuple[list[list], list[str]]:
    """The declared rule (docs/NAME_JUDGE.md 0.7): similarity could replace the judge only if (b) its binary kappa with J1 on half B is within 0.05 of the kappa between J2 and
    J1 on the same pairs, and (c) the judge_ok rate it implies for FROZEN1 and BASE is within 2.0 percentage points of J1's on each of the three sets."""
    rows, verdicts = [], []
    for be, info in res["backends"].items():
        t = info["thr"].get("judge_ok")
        k_sim, k_j2 = info["kappa"].get("sim_vs_J1"), info["kappa"].get("J2_vs_J1")
        b_ok = (k_sim is not None and k_j2 is not None and k_sim >= k_j2 - 0.05)
        worst, cells = 0.0, []
        for sname, sl in sls.items():
            for arm in ("FROZEN1", "BASE"):
                j = sl.lv[arm]["judge_ok"].mean()
                m = sim_implied_levels(sl, arm, sim[be], t).mean()
                worst = max(worst, abs(m - j))
                cells.append(f"{sname}/{arm}: sim {100 * m:.1f} vs J1 {100 * j:.1f}")
        c_ok = worst <= 0.02
        rows.append([be, f"{t:.4f}" if t is not None else "n/a", "n/a" if k_sim is None else f"{k_sim:.3f}", "n/a" if k_j2 is None else f"{k_j2:.3f}", "yes" if b_ok else "no",
                     f"{100 * worst:.1f}", "yes" if c_ok else "no", "; ".join(cells)])
        verdicts.append(f"{be}: {'MEETS' if (b_ok and c_ok) else 'DOES NOT MEET'} the declared replacement rule (kappa condition {'met' if b_ok else 'not met'}, metric condition {'met' if c_ok else 'not met'})")
    return rows, verdicts


def table_similarity(res: dict, sls: dict[str, SetLv], sim: dict) -> tuple[str, str, list[dict]]:
    md = ["### Similarity as a classifier of J1's verdicts", "",
          f"Population: the {res['n']} unique non-exact pairs with a J1 verdict (exact pairs are decided by the exact rule and left out). Halves: seeded random split, half A {res['nA']} pairs, "
          f"half B {res['nB']} pairs; the threshold (predict positive when cosine >= threshold) is the one with the best F1 on half A; precision, recall and F1 are on half B; the last three "
          "columns repeat it with the halves swapped.", ""]
    rows = []
    for r in res["rows"]:
        rows.append([r["embedding"], r["population"], r["target"], r["n"], r["positives"], f"{r['auc']:.3f}", f"{r['thr']:.3f}", f"{r['prec']:.3f}", f"{r['rec']:.3f}", f"{r['f1']:.3f}",
                     f"{r['thrswapped']:.3f}", f"{r['f1swapped']:.3f}"])
    md += [md_table(["embedding", "population", "target", "pairs", "positives", "ROC AUC", "threshold (A)", "precision (B)", "recall (B)", "F1 (B)", "threshold (B)", "F1 (A)"], rows), ""]
    rr, verdicts = replace_rule(res, sls, sim)
    md += ["Replacement rule (declared in section 0.7): similarity could replace the judge only if (b) its binary kappa with J1 on half B is at least the J2-J1 kappa on the same pairs minus 0.05 "
           "and (c) the judge_ok rate it implies (exact OR cosine >= threshold of half A) is within 2.0 percentage points of J1's for FROZEN1 and BASE on each of the three sets.", "",
           md_table(["embedding", "threshold (A, judge_ok)", "kappa sim vs J1 (B)", "kappa J2 vs J1 (B)", "(b) met", "worst |sim - J1| in the 6 cells, pp", "(c) met", "cells"], rr), ""]
    md += [f"**{v}**" for v in verdicts] + [""]
    lst = ["# Similarity: the extreme pairs", ""]
    for be, title, items in res["lists"]:
        lst += [f"## {be} embedding: the {len(items)} {title}", "", md_table(["reference", "predicted", "cosine", "J1 relation"], [[a, b, f"{c:.3f}", d] for a, b, c, d in items]), ""]
    csv_rows = [{k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in r.items()} for r in res["rows"]]
    return "\n".join(md), "\n".join(lst), csv_rows


# ------------------------------------------------------------------------------------------------------------------ T4 reliability
def flip_stats(Va: dict, Vb: dict) -> dict:
    keys = sorted(set(Va) & set(Vb))
    rel = sum(Va[k] != Vb[k] for k in keys)
    ok = sum((Va[k] in OK_RELATIONS) != (Vb[k] in OK_RELATIONS) for k in keys)
    same = sum((Va[k] == "same") != (Vb[k] == "same") for k in keys)
    return dict(n=len(keys), relation=rel, ok=ok, same=same)


def reversal_stats(V1: dict, Vrev: dict) -> dict:
    """Vrev: verdicts of REVERSED pairs ((ref, pred) = (original predicted, original reference)).  Violations: same must stay same, narrower must become broader, broader narrower."""
    conf = Counter()
    for (r2, p2), rel2 in Vrev.items():
        orig = V1.get((p2, r2))
        if orig is not None:
            conf[(orig, rel2)] += 1
    viol = {o: sum(c for (a, b), c in conf.items() if a == o and b != REVERSE[o]) for o in REVERSE}
    tot = {o: sum(c for (a, _), c in conf.items() if a == o) for o in RELATIONS}
    ok_flip = sum(c for (a, b), c in conf.items() if (a in OK_RELATIONS) != (b in OK_RELATIONS))
    return dict(conf=conf, violations=viol, totals=tot, n=sum(conf.values()), ok_flips=ok_flip)


def table_t4(pairs, runs, judges, sls, sim, log=print) -> tuple[str, str, list[dict], dict]:
    V1 = run_verdicts(runs, "J1", judges) or {}
    V2 = run_verdicts(runs, "J2", judges)
    V1b = run_verdicts(runs, "J1b", judges)
    Vrev = run_verdicts(runs, "REV", judges)
    conf1 = {k: v["confidence"] for k, v in runs.get(judges["J1"]["run"], {}).items()} if "J1" in judges else {}
    md = ["## T4. Reliability", "", "Sealed-set-derived rows are EXPLORATORY, POST HOC, NOT PRE-REGISTERED. All numbers below are reported as they came out; nothing was tuned. "
          "Sections: controls, verdict distributions, J1 repeated, J1 against J2, reversed pairs, similarity.", ""]
    md += ["### Controls (42 pairs with known answers; pass rule: at least 40 right binary AND at least 36 right five-way)", ""]
    rows, miss_lines = [], []
    for run in sorted(r for r in runs if r.startswith("ctl-")):
        v = {k: x["relation"] for k, x in runs[run].items()}
        sc = score_controls(v)
        model = next(iter(runs[run].values()))["model"]
        rows.append([run, model, f"{sc['binary']} / {sc['n']}", f"{sc['five']} / {sc['n']}", "PASS" if sc["passed"] else "FAIL"])
        miss_lines += [f"* {run}: {a} -> {b}: expected {e}, got {g}" for a, b, e, g in sc["misses"]]
    md += [md_table(["run", "model id returned", "binary right", "five-way right", "rule"], rows) if rows else "(no control run)", ""]
    if miss_lines:
        md += ["Control pairs not answered with the expected five-way label:", ""] + miss_lines + [""]
    P_all = [p for p in pairs if (p["ref"], p["pred"]) in V1]
    P_ne = [p for p in P_all if not p["exact"]]
    md += [f"### Verdicts over the {len(P_all)} judged pairs ({len(P_ne)} non-exact)", ""]
    rows = []
    for role, V in (("J1", V1), ("J1b (repeat)", V1b), ("J2", V2)):
        if V:
            c = Counter(V[(p["ref"], p["pred"])] for p in P_all if (p["ref"], p["pred"]) in V)
            n = sum(c.values())
            rows.append([role, n] + [f"{c[r]} ({pct(c[r] / n)} %)" for r in RELATIONS])
    md += [md_table(["judge", "pairs"] + RELATIONS, rows), ""]
    if conf1:
        cc = Counter(conf1[(p["ref"], p["pred"])] for p in P_all)
        md += ["J1 confidence: " + ", ".join(f"{c} {cc[c]} ({pct(cc[c] / len(P_all))} %)" for c in CONFIDENCES), ""]
    flips = None
    if V1b:
        flips = flip_stats(V1, V1b)
        ks = sorted(set(V1) & set(V1b))
        ag_rep = agreement_stats([V1[k] for k in ks], [V1b[k] for k in ks])
        md += ["### Repeat of J1 with a different shuffle (reliability 1)", "",
               f"Pairs judged in both runs: {flips['n']}. Relation flips: {flips['relation']} ({pct(flips['relation'] / flips['n'])} %); judge_ok flips (ok against not ok): {flips['ok']} "
               f"({pct(flips['ok'] / flips['n'])} %); same flips (same against not same): {flips['same']} ({pct(flips['same'] / flips['n'])} %). Kappa between the two runs: "
               f"five-way {ag_rep['kappa5'][0]:.3f} [{ag_rep['kappa5'][1]:.3f}, {ag_rep['kappa5'][2]:.3f}], binary {ag_rep['kappa2'][0]:.3f} [{ag_rep['kappa2'][1]:.3f}, {ag_rep['kappa2'][2]:.3f}].", ""]
        rows = []
        for sname, sl in sls.items():
            for arm in ("FROZEN1", "BASE"):
                a = sl.lv[arm]["judge_ok"].mean()
                b = item_levels(sl.rows[arm], V1b)["judge_ok"].mean()
                rows.append([sname, arm, f"{100 * a:.1f}", f"{100 * b:.1f}", f"{100 * (b - a):+.2f}"])
        md += ["Effect on the judge_ok rate (percent of scored items) of using the repeat run instead of J1:", "", md_table(["set", "arm", "J1 run", "J1 repeat", "difference, pp"], rows), ""]
    agree = None
    if V2:
        ids_ = [p for p in P_all if (p["ref"], p["pred"]) in V2]
        a_ = [V1[(p["ref"], p["pred"])] for p in ids_]
        b_ = [V2[(p["ref"], p["pred"])] for p in ids_]
        agree = agreement_stats(a_, b_)
        md += ["### J1 against J2 (reliability 2)", "", f"J1 = {judges['J1']['model']}, J2 = {judges['J2']['model']}, all {len(ids_)} pairs judged by both.", "", fmt_agreement("J1", "J2", agree), ""]
        rows_only = [p for p in ids_ if sum(int(p[c]) for c in p if c.startswith("row_")) > 0]
        if rows_only:
            ag2 = agreement_stats([V1[(p["ref"], p["pred"])] for p in rows_only], [V2[(p["ref"], p["pred"])] for p in rows_only])
            md += ["Restricted to the pairs that occur in the row files:", "", fmt_agreement("J1", "J2", ag2), ""]
        by_conf = []
        for c in CONFIDENCES:
            sel = [p for p in ids_ if conf1.get((p["ref"], p["pred"])) == c]
            if sel:
                ag = np.mean([(V1[(p["ref"], p["pred"])] in OK_RELATIONS) == (V2[(p["ref"], p["pred"])] in OK_RELATIONS) for p in sel])
                by_conf.append([c, len(sel), f"{100 * ag:.1f}"])
        md += ["J1-J2 binary agreement by J1's confidence:", "", md_table(["J1 confidence", "pairs", "binary agreement %"], by_conf), ""]
    rev = None
    if Vrev:
        rev = reversal_stats(V1, Vrev)
        md += ["### Reversed pairs (reliability 3)", "",
               f"{rev['n']} pairs, reference and predicted swapped, judged by J1's model. Required: same stays same, narrower becomes broader, broader becomes narrower.", "",
               md_table(["J1 on the original", "pairs", "violations", "rule"], [[o, rev["totals"][o], rev["violations"][o], f"{o} must give {REVERSE[o]}"] for o in REVERSE]), "",
               f"judge_ok flips under reversal (ok against not ok): {rev['ok_flips']} of {rev['n']}. Transitions (rows: original, columns: reversed):", "",
               md_table([""] + RELATIONS, [[a] + [rev["conf"].get((a, b), 0) for b in RELATIONS] for a in RELATIONS]), ""]
    simmd, simlist, simcsv = "", "", []
    sres = None
    if V1 and any(sim[b] for b in sim):
        sres = similarity_eval(pairs, V1, V2, sim)
        simmd, simlist, simcsv = table_similarity(sres, sls, sim)
        md += [simmd]
    return "\n".join(md), simlist, simcsv, dict(flips=flips, agree=agree, rev=rev, sim=sres)


# ------------------------------------------------------------------------------------------------------------------ T5 calorie what-ifs
def kcal_scene_data(sname: str, arm: str, sl: SetLv, sets: dict | None = None) -> dict:
    """Per-plate kcal inputs of one arm on the scorer's kcal population (kcal_pop = 1): true total, the published per-plate APE and signed error, the predicted kcal of the scored
    rows, and 'other' = the predicted kcal of absorbed fragments and extras, recovered from the published signed error (pk = tk (1 + signed / 100)); for val and dev it is checked
    against kcal_scenes.csv."""
    d = Path((sets or SETS)[sname])
    srows = {r["scene"]: r for r in read_csv(d / "rows_scenes.csv") if r["arm"] == arm}
    by_scene: dict[str, list[dict]] = defaultdict(list)
    for r in sl.rows[arm]:
        by_scene[r["scene"]].append(r)
    pop = [s for s in sl.scenes if s in srows and srows[s]["kcal_pop"] not in ("", "0") and srows[s]["tot_k_ape"] not in ("", None)]
    ext = {}
    kp = d / "kcal_scenes.csv"
    if kp.exists():
        for r in read_csv(kp):
            if r["label"] == "auto" and r["arm"] == arm:
                ext[r["scene"]] = r
    out = dict(scenes=pop, tk=[], pub_ape=[], pub_sgn=[], rows=[], other=[], other_check=[])
    for s in pop:
        rs = by_scene[s]
        tk = sum(r["true_kcal"] for r in rs)
        sgn = float(srows[s]["tot_k_sgn"])
        other = tk * (1 + sgn / 100.0) - sum(r["pred_kcal"] for r in rs)
        out["tk"].append(tk)
        out["pub_ape"].append(float(srows[s]["tot_k_ape"]))
        out["pub_sgn"].append(sgn)
        out["rows"].append(rs)
        out["other"].append(other)
        if s in ext and ext[s].get("pred_kcal_fragments") not in ("", None):
            out["other_check"].append(abs(other - (_f(ext[s]["pred_kcal_fragments"]) + _f(ext[s]["pred_kcal_extras"]))))
    for k in ("tk", "pub_ape", "pub_sgn", "other"):
        out[k] = np.array(out[k])
    return out


def whatif_ape(data: dict, select) -> tuple[np.ndarray, int, int]:
    """Per-plate APE (%) after re-pricing the items chosen by select(row) at the TRUE name's kcal per mL (predicted volume x true kcal / true volume); the other rows,
    fragments and extras stay as predicted.  Returns (APE per scene, items re-priced, found items in the population)."""
    ape, n_rep, n_found = [], 0, 0
    for tk, other, rs in zip(data["tk"], data["other"], data["rows"]):
        pk = other
        for r in rs:
            n_found += r["found"]
            if r["found"] and r["V_g"] > 0 and select(r):
                pk += r["V_hat"] * r["true_kcal"] / r["V_g"]
                n_rep += 1
            else:
                pk += r["pred_kcal"]
        ape.append(100.0 * abs(pk / tk - 1.0))
    return np.array(ape), n_rep, n_found


def table_t5(sls: dict[str, SetLv], V1: dict, lines_id: list[str]) -> tuple[str, list[dict], bool]:
    md = ["## T5. Calorie what-ifs: per-plate kcal APE (median and 95 % scene-clustered interval, B = 10 000) on the scorer's kcal population", "",
          "published = the scorer's per-plate value (reproduced from rows_scenes.csv; identity check below). The what-ifs re-price items at the TRUE name's kcal per mL (predicted volume x "
          "true kcal / true volume) and leave fragments, extras and every other item as predicted: W_ok = items with judge_ok = 1 and price = 0; W_same = items with judge_same = 1 "
          "and price = 0; W_all = every found item (the perfect-names figure). The sealed-set rows are EXPLORATORY, POST HOC, NOT PRE-REGISTERED.", ""]
    csv_rows, good = [], True
    lines_id += ["## Identity check: per-plate kcal APE (T5)", "",
                 "Median of the published per-plate kcal APE over the kcal population per arm against the scorer's summary.json (point and interval); and, for val and dev, the "
                 "fragment-plus-extras kcal recovered from the signed error against kcal_scenes.csv.", ""]
    id_rows = []
    for sname, sl in sls.items():
        summ = json.loads((SETS[sname] / "summary.json").read_text())["absolute"]
        rows = []
        for arm in [a for a in ARMS_MAIN if a in sl.arms]:
            data = kcal_scene_data(sname, arm, sl)
            G = len(data["scenes"])
            idx = boot_idx(G, BOOT_B, 0)
            pub = median_ci(data["pub_ape"], idx)
            ref = summ.get(arm, {}).get("per_plate_kcal_ape")
            if ref is not None:
                d_pt, d_ci = abs(pub[0] - ref[0]), max(abs(pub[1] - ref[1]), abs(pub[2] - ref[2]))
                ok = d_pt < 1e-9 and d_ci < 1e-6
                good &= ok
                oc = max(data["other_check"]) if data["other_check"] else None
                id_rows.append([sname, arm, G, ci_str(pub, scale=1.0), ci_str(ref, scale=1.0), f"{d_pt:.1e} / {d_ci:.1e}", "n/a (no kcal_scenes.csv)" if oc is None else f"{oc:.1e}", "PASS" if ok else "FAIL"])
                if oc is not None and oc > 1e-3:
                    good = False
            scen = {"published": (data["pub_ape"], 0, 0)}
            tot_found = 0
            lv = sl.lv[arm]                                       # the J1 flags are aligned with the rows of this arm; mark them on the rows
            for r, ok_, same_ in zip(sl.rows[arm], lv["judge_ok"], lv["judge_same"]):
                r["judge_ok_flag"], r["judge_same_flag"] = bool(ok_), bool(same_)
            for name, sel in (("W_ok", lambda r: r["price"] == 0 and r["judge_ok_flag"]), ("W_same", lambda r: r["price"] == 0 and r["judge_same_flag"]), ("W_all", lambda r: True)):
                ape, n_rep, tot_found = whatif_ape(data, sel)
                scen[name] = (ape, n_rep, tot_found)
            base_ape = data["pub_ape"]
            for name in ("published", "W_ok", "W_same", "W_all"):
                ape, n_rep, _ = scen[name]
                t = median_ci(ape, idx)
                dd = np.median(ape[idx], axis=1) - np.median(base_ape[idx], axis=1)
                dt = (float(np.median(ape) - np.median(base_ape)), float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5)))
                rows.append([arm, name, G, ci_str(t, scale=1.0), ("" if name == "published" else ci_str(dt, scale=1.0, signed=True)), ("" if name == "published" else f"{n_rep} of {tot_found}")])
                csv_rows.append(dict(set=sname, arm=arm, scenario=name, scenes=G, median_ape=f"{t[0]:.4f}", lo=f"{t[1]:.4f}", hi=f"{t[2]:.4f}", delta_vs_published=f"{dt[0]:.4f}",
                                     delta_lo=f"{dt[1]:.4f}", delta_hi=f"{dt[2]:.4f}", items_repriced=n_rep, found_items=tot_found))
        md += [f"### {SET_TITLE[sname]}", "", md_table(["arm", "scenario", "scenes", "per-plate kcal APE %, median [95 % CI]", "change vs published, points [95 % CI]", "items re-priced / found items"], rows), ""]
    lines_id += [md_table(["set", "arm", "kcal-population scenes", "recomputed median [CI]", "published (summary.json)", "max |difference| point / interval", "max |other kcal difference| (kcal)", "result"], id_rows), ""]
    return "\n".join(md), csv_rows, good


# ------------------------------------------------------------------------------------------------------------------ T6 shortlist recall
def table_t6(sls: dict[str, SetLv], V1: dict, V2: dict | None, lines_id: list[str]) -> tuple[str, list[dict], bool]:
    """Share of scored items whose top-1 / top-10 shortlist candidate names include one that is exact / price / judge_same / judge_ok for the true name, per capture (T0 = stock
    scan, SEG's; T2 = low-ring capture, FROZEN1's), where a5_candidates.csv exists (val and dev)."""
    md = ["## T6. A5 shortlist recall (pooled top-10 names per detected item; items = scored items of the capture's arm: T0 -> SEG, T2 -> FROZEN1)", "",
          "top-1 = the rank-1 name of the shortlist, top-10 = any of the ten names. exact = same string after norm_name (the registered level; 'tomato slices' is exact for 'tomato slice'); "
          "exact, raw string = the shortlist file's own flag is_true_exact (the two names are the same string, no singularising; the published shortlist recall); price = the registered price "
          "flag of the candidate (a5_candidates.csv is_true_price); judge_same / judge_ok = exact OR J1 relation same / in same, narrower, broader.", ""]
    csv_rows, good = [], True
    lines_id += ["## Identity check: shortlist flags (T6)", "", "Raw-string equality of the candidate and the true name (judge form) against is_true_exact of a5_candidates.csv, and the per-item "
                 "any-of-ten flags against a5_in_shortlist_exact / a5_in_shortlist_price of kcal_inputs.csv.", ""]
    id_rows = []
    for sname, sl in sls.items():
        cp = CANDIDATES.get(sname)
        kp = SETS[sname] / "kcal_inputs.csv"
        if not cp or not Path(cp).exists() or not kp.exists():
            continue
        cand: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
        for r in read_csv(cp):
            cand[(r["cap"], r["scene"], r["inst"])].append(r)
        for k in cand:
            cand[k].sort(key=lambda r: int(r["rank"]))
        ki = [r for r in read_csv(kp) if r["label"] == "auto" and r["role"] == "scored"]
        ix = {s: i for i, s in enumerate(sl.scenes)}
        rows = []
        for cap, arm in (("T0", "SEG"), ("T2", "FROZEN1")):
            its = sorted([r for r in ki if r["arm"] == arm and r["cap"] == cap], key=lambda r: (r["scene"], int(r["gid"])))
            if not its:
                continue
            sid = np.array([ix[r["scene"]] for r in its])
            n_s = np.bincount(sid, minlength=sl.S).astype(float)
            flags = {(top, lv): np.zeros(len(its)) for top in (1, 10) for lv in T6_LEVELS}
            bad_exact = bad_kc = 0
            for i, r in enumerate(its):
                cs = cand.get((cap, r["scene"], r["a5_inst"]), []) if r["a5_inst"] != "" else []
                true = r["true_name"]
                for top in (1, 10):
                    sub = cs[:top]
                    raw = [c["is_true_exact"] == "1" for c in sub]                                    # the shortlist file's own flag: raw (judge-form) string equality
                    ex = [norm_name(c["name"]) == norm_name(true) for c in sub]                       # the registered exact level
                    pr = [c["is_true_price"] == "1" for c in sub]
                    rel = [("same" if judge_form(true) == judge_form(c["name"]) else V1[(judge_form(true), judge_form(c["name"]))]) for c in sub]
                    flags[(top, "exact_raw")][i] = float(any(raw))
                    flags[(top, "exact")][i] = float(any(ex))
                    flags[(top, "price")][i] = float(any(pr))
                    flags[(top, "judge_same")][i] = float(any(e or x == "same" for e, x in zip(ex, rel)))
                    flags[(top, "judge_ok")][i] = float(any(e or x in OK_RELATIONS for e, x in zip(ex, rel)))
                bad_exact += sum(int((judge_form(c["name"]) == judge_form(true)) != (c["is_true_exact"] == "1")) for c in cs)
                bad_kc += int(flags[(10, "exact_raw")][i] != float(r["a5_in_shortlist_exact"] == "1")) + int(flags[(10, "price")][i] != float(r["a5_in_shortlist_price"] == "1"))
            ok = bad_exact == 0 and bad_kc == 0
            good &= ok
            id_rows.append([sname, cap, arm, len(its), bad_exact, bad_kc, "PASS" if ok else "FAIL"])
            for top in (1, 10):
                cells = []
                for lv in T6_LEVELS:
                    t = ratio_ci(np.bincount(sid, weights=flags[(top, lv)], minlength=sl.S), n_s, sl.idx)
                    cells.append(ci_str(t))
                    csv_rows.append(dict(set=sname, capture=cap, top=top, level=lv, pct=f"{100 * t[0]:.4f}", lo=f"{100 * t[1]:.4f}", hi=f"{100 * t[2]:.4f}", items=len(its)))
                rows.append([f"{cap} ({arm})", f"top-{top}", len(its)] + cells)
        md += [f"### {SET_TITLE[sname]}", "", md_table(["capture", "shortlist", "items"] + [LEVEL_TITLE[l] for l in T6_LEVELS], rows), ""]
    lines_id += [md_table(["set", "capture", "arm", "items", "is_true_exact disagreements (candidate rows)", "kcal_inputs flag disagreements (items)", "result"], id_rows), ""]
    return "\n".join(md), csv_rows, good


# ------------------------------------------------------------------------------------------------------------------ sheets for the owner and for a second model family
def relation_pool(pairs: list[dict], V1: dict, row_only: bool) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {r: [] for r in RELATIONS}
    for p in sorted(pairs, key=lambda p: p["id"]):
        if p["exact"] or (p["ref"], p["pred"]) not in V1:
            continue
        if row_only and sum(int(p[c]) for c in p if c.startswith("row_")) == 0:
            continue
        out[V1[(p["ref"], p["pred"])]].append(p)
    return out


def pick(pool: list[dict], n: int, rng: np.random.Generator) -> list[dict]:
    if len(pool) <= n:
        return list(pool)
    return [pool[i] for i in sorted(rng.permutation(len(pool))[:n])]


def make_sheets(pairs: list[dict], runs: dict, judges: dict, out_dir: Path) -> dict:
    V1 = run_verdicts(runs, "J1", judges)
    V2 = run_verdicts(runs, "J2", judges)
    conf1 = {k: v["confidence"] for k, v in runs[judges["J1"]["run"]].items()}
    conf2 = {k: v["confidence"] for k, v in runs[judges["J2"]["run"]].items()} if V2 else {}
    out_dir.mkdir(parents=True, exist_ok=True)
    info = {}
    # (4) human check: 12 per J1 relation (seeded), from the row pairs, a relation short of 12 topped up from the shortlist-only pairs; verdict column empty, key apart
    rng = np.random.default_rng(SEEDS["human"])
    rows_pool, all_pool = relation_pool(pairs, V1, True), relation_pool(pairs, V1, False)
    chosen = []
    for rel in RELATIONS:
        sel = pick(rows_pool[rel], 12, rng)
        if len(sel) < 12:
            have = {p["id"] for p in sel}
            sel += pick([p for p in all_pool[rel] if p["id"] not in have], 12 - len(sel), rng)
        chosen += sel
    order = np.random.default_rng(SEEDS["human"] + 1).permutation(len(chosen))
    chosen = [chosen[i] for i in order]
    write_csv_plain(out_dir / "human_check.csv", ["id", "reference", "predicted", "verdict"], [[p["id"], p["ref"], p["pred"], ""] for p in chosen])
    write_csv_plain(out_dir / "human_check_key.csv", ["id", "reference", "predicted", "J1_relation", "J1_confidence", "J2_relation", "J2_confidence", "in_row_files"],
                    [[p["id"], p["ref"], p["pred"], V1[(p["ref"], p["pred"])], conf1[(p["ref"], p["pred"])], (V2 or {}).get((p["ref"], p["pred"]), ""), conf2.get((p["ref"], p["pred"]), ""),
                      int(sum(int(p[c]) for c in p if c.startswith("row_")) > 0)] for p in chosen])
    info["human_check"] = dict(Counter(V1[(p["ref"], p["pred"])] for p in chosen))
    # (5) blind sample: 300 pairs stratified by J1 relation, equal allocation with the remainder of short strata spread over the others, no verdicts
    rng = np.random.default_rng(SEEDS["blind"])
    avail = {r: len(all_pool[r]) for r in RELATIONS}
    alloc = {r: 0 for r in RELATIONS}
    left = 300
    open_ = [r for r in RELATIONS]
    while left > 0 and open_:
        share = max(left // len(open_), 1)
        for r in list(open_):
            take = min(share, avail[r] - alloc[r], left)
            alloc[r] += take
            left -= take
            if alloc[r] >= avail[r]:
                open_.remove(r)
            if left == 0:
                break
    sample = []
    for r in RELATIONS:
        sample += pick(all_pool[r], alloc[r], rng)
    sample = [sample[i] for i in np.random.default_rng(SEEDS["blind"] + 1).permutation(len(sample))]
    write_tsv(out_dir / "blind_sample.tsv", [dict(id=p["id"], reference=p["ref"], predicted=p["pred"]) for p in sample], ["id", "reference", "predicted"])
    info["blind_sample"] = alloc
    (out_dir / "rubric.md").write_text(
        "# Rubric and output format\n\n" + INSTRUCTIONS.replace(FORMAT_NOTE, "").rstrip() + "\n\n## Output format\n\n"
        "You get a TSV file with the columns id, reference, predicted. Return a TSV with the header `id<TAB>relation` and one row per input id, where relation is exactly one of: "
        "same, narrower, broader, group, different. Judge each pair on its own, by the rules above.\n")
    # (2) binary disagreements J1 against J2
    if V2:
        dis = []
        for p in pairs:
            k = (p["ref"], p["pred"])
            if k in V1 and k in V2 and (V1[k] in OK_RELATIONS) != (V2[k] in OK_RELATIONS):
                dis.append(dict(id=p["id"], reference=p["ref"], predicted=p["pred"], J1=V1[k], J1_confidence=conf1[k], J2=V2[k], J2_confidence=conf2[k],
                                rows=sum(int(p[c]) for c in p if c.startswith("row_")), exact=p["exact"]))
        dis.sort(key=lambda r: (-int(r["rows"]), r["reference"], r["predicted"]))
        write_tsv(out_dir / "disagreements.tsv", dis, ["id", "reference", "predicted", "J1", "J1_confidence", "J2", "J2_confidence", "rows", "exact"])
        info["disagreements"] = len(dis)
    return info


def write_csv_plain(path: Path, header: list[str], rows: list[list]) -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


# ------------------------------------------------------------------------------------------------------------------ commands
PAIR_COLS = ["id", "ref", "pred", "exact", "row_sealed", "row_val", "row_dev", "cand_val", "cand_dev"]


def cmd_pairs(a) -> int:
    pairs = collect_pairs()
    write_tsv(Path(a.out), pairs, PAIR_COLS)
    ne = [p for p in pairs if not p["exact"]]
    print(f"{len(pairs)} unique ordered pairs ({len(ne)} non-exact, {len(pairs) - len(ne)} exact by norm_name) -> {a.out}")
    for c in PAIR_COLS[4:]:
        print(f"  pairs seen in {c}: {sum(1 for p in pairs if int(p[c]) > 0)}")
    print(f"  names: {len({p['ref'] for p in pairs})} references, {len({p['pred'] for p in pairs})} predicted, {len({p['ref'] for p in pairs} | {p['pred'] for p in pairs})} distinct")
    return 0


def cmd_controls(a) -> int:
    rows = [dict(id=pair_id(x, y), reference=x, predicted=y, expected=e) for x, y, e in CONTROLS]
    if a.write:
        write_tsv(OUT / "controls.tsv", rows, ["id", "reference", "predicted", "expected"])
        print(f"{len(rows)} controls -> {OUT / 'controls.tsv'}")
    if a.score:
        runs = load_judgments()
        if a.score not in runs:
            raise SystemExit(f"no run {a.score!r} in judgments.jsonl")
        sc = score_controls({k: v["relation"] for k, v in runs[a.score].items()})
        print(f"{a.score}: binary right {sc['binary']} / {sc['n']} (need {CONTROL_PASS['binary']}), five-way right {sc['five']} / {sc['n']} (need {CONTROL_PASS['five']}), "
              f"answered {sc['answered']}: {'PASS' if sc['passed'] else 'FAIL'}")
        for x, y, e, g in sc["misses"]:
            print(f"  {x} -> {y}: expected {e}, got {g}")
        return 0 if sc["passed"] else 1
    if not a.write:
        for x, y, e in CONTROLS:
            print(f"{e:9s} {x} -> {y}")
    return 0


def cmd_judge(a) -> int:
    pairs = load_pairs() if not a.controls else []
    if a.controls:
        target = control_pairs()
    elif a.reverse:
        ne = [p for p in pairs if not p["exact"]]
        sel = sorted(np.random.default_rng(SEEDS["rev_sample"]).permutation(len(ne))[:a.sample])
        target = [(ne[i]["pred"], ne[i]["ref"]) for i in sel]
    else:
        target = [(p["ref"], p["pred"]) for p in pairs]
        if a.sample:
            sel = sorted(np.random.default_rng(a.sample_seed).permutation(len(target))[:a.sample])
            target = [target[i] for i in sel]
    s = judge_pairs(target, model=a.model, run=a.run, seed=a.seed, effort=a.effort, role=a.role, offline=a.offline, dry_run=a.dry_run, workers=a.workers)
    print(json.dumps({k: (round(v, 6) if isinstance(v, float) else v) for k, v in s.items() if k != "estimate"}))
    if a.dry_run:
        print("estimate:", json.dumps({k: (round(v, 6) if isinstance(v, float) else v) for k, v in s["estimate"].items()}) if "estimate" in s else "nothing to send")
    elif a.controls:
        runs = load_judgments()
        sc = score_controls({k: v["relation"] for k, v in runs.get(a.run, {}).items()})
        print(f"controls {a.run}: binary {sc['binary']} / {sc['n']}, five-way {sc['five']} / {sc['n']}: {'PASS' if sc['passed'] else 'FAIL'}")
        for x, y, e, g in sc["misses"]:
            print(f"  {x} -> {y}: expected {e}, got {g}")
    return 0


def cmd_embed(a) -> int:
    pairs = load_pairs()
    names = sorted({p["ref"] for p in pairs} | {p["pred"] for p in pairs})
    if a.backend == "openai":
        vecs = embed_names_openai(names)
        store_vectors("openai", vecs, dict(model=EMBED_MODEL, dim=len(next(iter(vecs.values()))), names=len(vecs)))
    else:
        info = json.loads((MODEL_DIR / "DOWNLOAD_INFO.json").read_text()) if (MODEL_DIR / "DOWNLOAD_INFO.json").exists() else {}
        vecs = embed_names_local(names)
        import sentence_transformers
        import torch
        store_vectors("local", vecs, dict(model=info.get("repo", "all-MiniLM-L6-v2"), revision=info.get("revision"), dim=len(next(iter(vecs.values()))), names=len(vecs),
                                          sentence_transformers=sentence_transformers.__version__, torch=torch.__version__, device="cpu"))
    tab = cosine_table(pairs)
    write_tsv(OUT / "similarity.tsv", tab, ["id", "ref", "pred", "exact", "cos_openai", "cos_local"])
    have = {be: sum(1 for r in tab if r[f"cos_{be}"]) for be in ("openai", "local")}
    print(f"{len(names)} names embedded with {a.backend}; similarity.tsv: cosines for {have} of {len(tab)} pairs")
    if a.backend == "openai":
        print(json.dumps(write_spend()))
    return 0


def cmd_sheets(a) -> int:
    pairs, judges, runs = load_pairs(), load_judges(), load_judgments()
    if "J1" not in judges:
        raise SystemExit("J1 is not assigned yet")
    info = make_sheets(pairs, runs, judges, OUT)
    print(json.dumps(info))
    return 0


def cmd_score(a) -> int:
    pairs, judges, runs = load_pairs(), load_judges(), load_judgments()
    if "J1" not in judges:
        raise SystemExit("J1 is not assigned yet")
    V1 = run_verdicts(runs, "J1", judges)
    V2 = run_verdicts(runs, "J2", judges)
    conf1 = {k: v["confidence"] for k, v in runs[judges["J1"]["run"]].items()}
    need = {(judge_form(r["true"]), judge_form(r["pred"])) for s in SETS for arm_rows in load_set_rows(s).values() for r in arm_rows if r["found"] and r["pred"]}
    need = {k for k in need if k[0] != k[1]}
    miss1 = [k for k in need if k not in V1]
    if miss1:
        raise SystemExit(f"{len(miss1)} row pair(s) have no J1 verdict, first: {miss1[:3]} (run pairs and judge again)")
    note = ""
    if V2 is not None and any(k not in V2 for k in need):
        note = f"J2 covers only part of the row pairs ({sum(1 for k in need if k in V2)} of {len(need)}): the second-judge columns are left out."
        V2 = None
    sls = {s: SetLv(s, V1, V2, a.B) for s in SETS}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    idl: list[str] = []
    ok1 = identity_checks(sls, idl)
    t5, c5, ok5 = table_t5(sls, V1, idl)
    t6, c6, ok6 = table_t6(sls, V1, V2, idl)
    (out / "identity_checks.md").write_text("# Identity checks (registered values reproduced from the row files)\n\n" + "\n".join(idl) + "\n")
    print(f"identity checks: levels {'PASS' if ok1 else 'FAIL'}, kcal {'PASS' if ok5 else 'FAIL'}, shortlist {'PASS' if ok6 else 'FAIL'}  -> {out / 'identity_checks.md'}")
    if not (ok1 and ok5 and ok6):
        print("STOP: the registered values are not reproduced; no table written. See identity_checks.md.")
        return 3
    t1, c1 = table_t1(sls)
    t2, c2 = table_t2(sls)
    t3, c3 = table_t3(sls, V1, conf1)
    sim = load_similarity()
    t4, simlist, simcsv, extra = table_t4(pairs, runs, judges, sls, sim)
    head = ("# Name judge: tables\n\nGenerated by `python3 -I pipeline/eval/name_judge.py score` from the committed files (rows of the three sets, judgments.jsonl, judges.json, "
            "similarity.tsv); no key, no network. Every number computed on the sealed rows is exploratory, post hoc, not pre-registered. "
            f"J1 = {judges['J1']['model']} (run {judges['J1']['run']}), J2 = {judges['J2']['model'] if 'J2' in judges else 'not assigned'}. {note}\n")
    for fn, txt in (("T1_levels.md", t1), ("T2_differences.md", t2), ("T3_price_vs_judge.md", t3), ("T4_reliability.md", t4), ("T5_calorie_whatifs.md", t5), ("T6_shortlist_recall.md", t6)):
        (out / fn).write_text(txt + "\n")
    (out / "tables.md").write_text(head + "\n" + "\n\n".join([t1, t2, t3, t4, t5, t6]) + "\n")
    if simlist:
        (out / "similarity_lists.md").write_text(simlist + "\n")

    def wcsv(name, rows):
        if rows:
            write_csv_plain(out / name, list(rows[0]), [[r[c] for c in rows[0]] for r in rows])
    wcsv("T1_levels.csv", c1)
    wcsv("T2_differences.csv", c2)
    wcsv("T3_pairs.csv", c3)
    wcsv("T5_calorie_whatifs.csv", c5)
    wcsv("T6_shortlist_recall.csv", c6)
    wcsv("similarity_eval.csv", simcsv)
    print(f"tables written to {out}")
    return 0


PROBE_PAIRS = [("rye bread", "bread"), ("lamb chop", "mutton meat"), ("honey", "maple syrup"), ("walnut", "walnuts"), ("hot dog", "frankfurter")]      # dummy pairs: none is a control or a project pair


def api_get_models(key: str, opener=None) -> list[str]:
    req = urllib.request.Request("https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {key}"})
    with (opener or urllib.request.urlopen)(req, timeout=60) as r:
        return sorted(m["id"] for m in json.loads(r.read().decode())["data"])


def api_probe_call(key: str, model: str, extra: dict, opener=None) -> dict:
    """One Responses API call with the judge's request shape on the dummy pairs plus `extra` parameters; returns status, the (scrubbed) error message or the token usage."""
    req = dict(model=model, instructions=INSTRUCTIONS, input=[{"role": "user", "content": [{"type": "input_text", "text": user_text(PROBE_PAIRS)}]}], store=False, max_output_tokens=4000,
               text={"format": {"type": "json_schema", "name": "judgments", "schema": SCHEMA, "strict": True}})
    req.update(extra)
    r = urllib.request.Request("https://api.openai.com/v1/responses", data=json.dumps(req).encode(), method="POST",
                               headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    try:
        with (opener or urllib.request.urlopen)(r, timeout=300) as resp:
            b = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode()).get("error", {}).get("message", "")
        except ValueError:
            msg = "unparsed"
        return dict(ok=False, status=e.code, message=scrub(msg, key)[:240])
    u = b.get("usage") or {}
    return dict(ok=True, status="completed" if b.get("status") == "completed" else b.get("status"), model=b.get("model"), input_tokens=int(u.get("input_tokens") or 0),
                output_tokens=int(u.get("output_tokens") or 0), reasoning_tokens=int((u.get("output_tokens_details") or {}).get("reasoning_tokens") or 0))


def cmd_probe(a) -> int:
    """What the API accepts, on dummy pairs (nothing from the controls or the project): the model list, whether each judge model takes a temperature, which reasoning efforts it takes.
    Writes results/namejudge/api_probe.txt and puts the cost of the successful calls into the ledger."""
    key = load_key()
    ids = api_get_models(key)
    want = [i for i in ids if re.search(r"^gpt-6|^text-embedding", i)]
    out = [f"# API probe {L.now_iso()} (dummy pairs only; the key is never printed)", "", f"models listed by the API: {len(ids)}; of them gpt-6* and text-embedding*:", ""] + [f"  {i}" for i in want] + [""]
    out.append("judge models present: " + ", ".join(f"{m}: {'yes' if m in ids else 'NO'}" for m in MODELS) + f"; embedding model {EMBED_MODEL}: {'yes' if EMBED_MODEL in ids else 'NO'}")
    out += ["", "request shape = the judge's (strict JSON schema, rubric as instructions, 5 dummy pairs); extra parameter tested; result", ""]
    CACHE.mkdir(parents=True, exist_ok=True)
    for m in MODELS:
        for extra in ({"reasoning": {"effort": "low"}}, {"reasoning": {"effort": "low"}, "temperature": 0}, {"reasoning": {"effort": "minimal"}}, {"reasoning": {"effort": "none"}}):
            res = api_probe_call(key, m, extra)
            if res["ok"]:
                usd = L.cost_usd(res["model"] or m, dict(input_tokens=res["input_tokens"], output_tokens=res["output_tokens"], cache_read_input_tokens=0, cache_creation_input_tokens=0))
                with open(CACHE / "ledger.jsonl", "a") as lf:
                    lf.write(json.dumps(dict(ts=L.now_iso(), key="probe", model=res["model"] or m, tag="probe", usd=usd, input_tokens=res["input_tokens"], output_tokens=res["output_tokens"],
                                             cache_read_input_tokens=0, cache_creation_input_tokens=0)) + "\n")
                out.append(f"{m} {json.dumps(extra)}: accepted; input {res['input_tokens']}, output {res['output_tokens']} (reasoning {res['reasoning_tokens']}) tokens, model id returned {res['model']}")
            else:
                out.append(f"{m} {json.dumps(extra)}: HTTP {res['status']}: {res['message']}")
    write_spend()
    (OUT / "api_probe.txt").parent.mkdir(parents=True, exist_ok=True)
    (OUT / "api_probe.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out[:8]) + f"\n... written to {OUT / 'api_probe.txt'}")
    print(f"track total {spend_now():.4f} USD")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pairs", help="collect the unique pairs")
    p.add_argument("--out", default=str(OUT / "pairs.tsv"))
    p.set_defaults(fn=cmd_pairs)
    p = sub.add_parser("controls", help="list / write / score the 42 control pairs")
    p.add_argument("--write", action="store_true")
    p.add_argument("--score", metavar="RUN")
    p.set_defaults(fn=cmd_controls)
    p = sub.add_parser("judge", help="send pairs to a model through the cache")
    p.add_argument("--model", required=True, choices=MODELS)
    p.add_argument("--run", required=True, help="run id stored in judgments.jsonl (for example j1a, j1b, j2, rev, ctl-luna)")
    p.add_argument("--seed", type=int, required=True, help="shuffle seed of the batches")
    p.add_argument("--role", choices=["J1", "J1b", "J2", "REV"], help="record this run as that judge in judges.json")
    p.add_argument("--effort", default=EFFORT)
    p.add_argument("--controls", action="store_true", help="the 42 control pairs instead of the real pairs")
    p.add_argument("--reverse", action="store_true", help="a seeded sample of --sample pairs with reference and predicted swapped")
    p.add_argument("--sample", type=int, default=0)
    p.add_argument("--sample-seed", type=int, default=0)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--dry-run", action="store_true", help="print the cost estimate and stop")
    p.add_argument("--offline", action="store_true", help="replay the request cache only (no key, no network)")
    p.set_defaults(fn=cmd_judge)
    p = sub.add_parser("embed", help="text embeddings of every name and the pair cosines")
    p.add_argument("--backend", choices=["openai", "local"], required=True)
    p.set_defaults(fn=cmd_embed)
    p = sub.add_parser("sheets", help="human-check sheet and key, blind sample, rubric.md, disagreements")
    p.set_defaults(fn=cmd_sheets)
    p = sub.add_parser("score", help="all tables from the committed files")
    p.add_argument("--B", type=int, default=BOOT_B)
    p.add_argument("--out", default=str(OUT))
    p.set_defaults(fn=cmd_score)
    p = sub.add_parser("probe", help="list the models and test the accepted parameters on dummy pairs")
    p.set_defaults(fn=cmd_probe)
    p = sub.add_parser("agreement", help="agreement of a TSV of verdicts (columns id, relation) with J1 and J2")
    p.add_argument("tsv")
    p.set_defaults(fn=cmd_agreement)
    return ap


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    try:
        return a.fn(a)
    except SystemExit:
        raise
    except BudgetStop as e:
        print(f"STOPPED, budget: {scrub(e)}")
        return 4
    except Exception as e:                                                                  # noqa: BLE001  (never show a traceback that could carry a secret)
        print(f"ERROR {type(e).__name__}: {scrub(e)}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
