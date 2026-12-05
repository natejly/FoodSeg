#!/usr/bin/env python3
"""mf3_easy: EASY / NOT labels of food category NAMES (docs/MF3D_SINGLE.md section 0).

Two OpenAI models (gpt-6-luna and gpt-6.2-sol) label every name, text only, with the owner's rule text and nothing else, strict JSON output (name, label),
one request per about 40 names.  EASY = both models say EASY.  The labelling sees names only: no image, no count, no pipeline result; the list is not adjusted by hand.
The OpenAI plumbing is eval.name_judge's (Responses API backend with a strict JSON schema, request cache keyed by the sha256 of the canonical request, key redaction,
hard dollar cap, spend ledger); the key is read from the key file at run time into process memory only, never printed, written, cached or put on a command line,
and exception text is scrubbed.  Requests carry the rule text and the food names only.

    python -m eval.mf3_easy label --names results/mf3d/easy_names.tsv --out results/mf3d [--dry-run | --offline]

Writes `easy_categories.tsv` (category, verdict_gpt-6-luna, verdict_gpt-6.2-sol, final) and `easy_label_runs.json` (requests, tokens, dollars, the parsed answers per request).
Exit code 3 when fewer than MIN_EASY categories are EASY: the rule is then NOT loosened, the outcome is reported (docs/MF3D_SINGLE.md section 0).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from eval import name_judge as NJ  # noqa: E402  (key file, backend, client, scrub)
from tools import kcalpath_llm as L  # noqa: E402

ROOT = HERE.parents[2]
EXT = Path(os.environ.get("MF3_EASY_EXT", "/home/nate/data/foodseg_main/mf3d/easy_llm"))   # request cache and ledger: outside the repo
CAP_USD = 1.0
NAMER2_SPEND = Path("/home/nate/data/foodseg_main/namer2/spend.json")                      # the latest project record (read only)
MODELS = ["gpt-6-luna", "gpt-6.2-sol"]
PER_REQUEST = 40
MAX_OUTPUT_TOKENS = 8000
MIN_EASY = 12
LABELS = ["EASY", "NOT"]

# The owner's rule text, verbatim (2026-12-04).  It is the whole instruction of every request.
RULE = ("Label each food name EASY or NOT. EASY = a single-ingredient food in its whole or simply cut natural form that an ordinary adult would name correctly at a glance "
        "when it lies alone on a plate: whole or sliced fruit, berries, raw or plainly cooked whole vegetables, a piece of cheese, an egg, plain bread or a roll, plain nuts. "
        "NOT = mixed or prepared dishes, battered, fried or sauced foods, baked goods with fillings, processed snacks and sweets, anything whose identity depends on what is "
        "inside it, and anything commonly confused with a similar-looking food.")
RULE_SHA = hashlib.sha256(RULE.encode()).hexdigest()
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["labels"], "properties": {"labels": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["name", "label"],
    "properties": {"name": {"type": "string"}, "label": {"type": "string", "enum": LABELS}}}}}}


# ------------------------------------------------------------------------------------------------------------------ names, requests, parsing
def read_names(path) -> list[str]:
    with open(path, newline="") as f:
        names = [r["name"] for r in csv.DictReader(f, delimiter="\t")]
    if len(set(names)) != len(names):
        raise ValueError("duplicate names in the names table")
    return sorted(names)


def make_requests(names: list[str], per: int = PER_REQUEST) -> list[list[str]]:
    """ceil(n / per) consecutive slices of the sorted names, as even as possible (71 names -> 36 + 35)."""
    n = len(names)
    k = max(1, math.ceil(n / per))
    size = math.ceil(n / k)
    return [names[i:i + size] for i in range(0, n, size)]


def user_text(batch: list[str]) -> str:
    """Nothing but the names, one per line."""
    return "\n".join(batch)


def parse_labels(text: str, batch: list[str]) -> tuple[dict[str, str], list[str]]:
    """({name: label}, problems).  Valid only when every sent name comes back exactly once with a label of the enum and nothing else comes back."""
    problems: list[str] = []
    try:
        obj = json.loads(text)
        rows = obj["labels"]
        assert isinstance(rows, list)
    except Exception as e:                                             # noqa: BLE001
        return {}, [f"unparsable answer ({type(e).__name__})"]
    got: dict[str, str] = {}
    for r in rows:
        try:
            nm, lb = r["name"], r["label"]
        except Exception:                                              # noqa: BLE001
            problems.append("row without name / label")
            continue
        if nm in got:
            problems.append(f"duplicate answer for {nm!r}")
        elif nm not in batch:
            problems.append(f"unknown name {nm!r}")
        elif lb not in LABELS:
            problems.append(f"label {lb!r} for {nm!r}")
        else:
            got[nm] = lb
    missing = [n for n in batch if n not in got]
    if missing:
        problems.append(f"{len(missing)} name(s) unanswered: {missing[:3]}")
    return (got if not problems else {}), problems


# ------------------------------------------------------------------------------------------------------------------ the labelling run
class LabelError(RuntimeError):
    pass


def label_with_model(names: list[str], model: str, *, per: int = PER_REQUEST, opener=None, key: str | None = None, cache_dir=None, offline: bool = False,
                     max_usd: float = CAP_USD, max_rounds: int = 2, log=print) -> tuple[dict[str, str], dict]:
    """{name: label} from one model and the run statistics.  An invalid answer is asked again with the names in reverse order (a different request, so the cache cannot replay it),
    at most `max_rounds` times; a name still unanswered raises LabelError (nothing is defaulted)."""
    client, _ = NJ.make_client(model, offline=offline, opener=opener, key=key, cache_dir=cache_dir or (EXT / "llm_cache"), max_usd=max_usd)
    out: dict[str, str] = {}
    stats = dict(model=model, requests=[], calls=0, cache_hits=0, usd=0.0, tokens_in=0, tokens_out=0, models_returned=[])
    seen: set[str] = set()
    for i, batch in enumerate(make_requests(names, per)):
        for rnd in range(max_rounds + 1):
            order = batch if rnd % 2 == 0 else list(reversed(batch))
            resp = client.chat(RULE, [], [{"role": "user", "content": user_text(order)}], SCHEMA, MAX_OUTPUT_TOKENS, tag=f"mf3e:{model}:b{i}:r{rnd}:n{len(batch)}")
            got, problems = parse_labels(L._text_of(resp["content"]), batch)
            stats["cache_hits"] += 1 if resp.get("cached") else 0
            if not resp.get("cached"):
                stats["calls"] += 1
                stats["usd"] += resp.get("cost_usd", 0.0)
                stats["tokens_in"] += resp["usage"]["input_tokens"] + resp["usage"].get("cache_read_input_tokens", 0)
                stats["tokens_out"] += resp["usage"]["output_tokens"]
            seen.add(resp.get("model") or model)
            stats["requests"].append(dict(batch=i, round=rnd, n=len(batch), cached=bool(resp.get("cached")), problems=problems, answer=got))
            if not problems:
                out.update(got)
                break
            log(f"[{model}] request {i} round {rnd}: {len(problems)} problem(s): {problems[:2]}")
        else:
            raise LabelError(f"{model}: request {i} still invalid after {max_rounds} repeats")
    stats["models_returned"] = sorted(seen)
    stats["usd"] = round(stats["usd"], 6)
    return out, stats


def combine(per_model: dict[str, dict[str, str]], names: list[str]) -> list[dict]:
    """One row per name: the verdict of each model and final = EASY only when both say EASY."""
    rows = []
    for nm in names:
        v = {m: per_model[m][nm] for m in MODELS}
        rows.append({"category": nm, **{f"verdict_{m}": v[m] for m in MODELS}, "final": "EASY" if all(x == "EASY" for x in v.values()) else "NOT"})
    return rows


def write_tsv(path, rows: list[dict]) -> None:
    cols = ["category"] + [f"verdict_{m}" for m in MODELS] + ["final"]
    with open(path, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r[c] for c in cols])


def write_spend(cache_dir=None, spend_path=None) -> dict:
    """spend.json next to the cache, in the convention of the other tracks (eval.name_judge.write_spend): this track's total and the project total = the latest project record + this track."""
    cache_dir = Path(cache_dir or EXT / "llm_cache")
    summ = L.ledger_summary(cache_dir / "ledger.jsonl")
    try:
        before = float(json.loads(NAMER2_SPEND.read_text())["project_total_usd"])
    except (OSError, ValueError, KeyError):
        before = None
    rec = dict(track="MAIN/mf3d", step="EASY category labels", total_usd=round(summ["usd"], 6), cap_usd=CAP_USD, calls=summ["calls"], updated=L.now_iso(), by_model=summ["by_model"],
               project_before_usd=before, project_before_source=str(NAMER2_SPEND), project_total_usd=(None if before is None else round(before + summ["usd"], 6)), project_cap_usd=75.0)
    p = Path(spend_path or (cache_dir.parent / "spend.json"))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec, indent=1))
    return rec


def run(names_path, out_dir, *, dry_run=False, offline=False, opener=None, key=None, cache_dir=None, per: int = PER_REQUEST, log=print) -> int:
    names = read_names(names_path)
    reqs = make_requests(names, per)
    log(f"{len(names)} names, {len(reqs)} request(s) per model ({[len(r) for r in reqs]} names), models {MODELS}, cap {CAP_USD:.2f} USD, rule sha256 {RULE_SHA[:12]}")
    if dry_run:
        est_in = (len(RULE) + sum(len(user_text(r)) for r in reqs) / len(reqs)) / 3.5
        log(f"dry run: about {est_in:.0f} input tokens per request, nothing sent, no key read")
        return 0
    per_model, runs = {}, {}
    for m in MODELS:
        per_model[m], runs[m] = label_with_model(names, m, per=per, opener=opener, key=key, cache_dir=cache_dir, offline=offline, log=log)
        log(f"[{m}] {sum(v == 'EASY' for v in per_model[m].values())} of {len(names)} EASY; {runs[m]['calls']} call(s), {runs[m]['cache_hits']} cache hit(s), {runs[m]['usd']:.4f} USD")
    rows = combine(per_model, names)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_tsv(out_dir / "easy_categories.tsv", rows)
    n_easy = sum(r["final"] == "EASY" for r in rows)
    spend = write_spend(cache_dir)
    meta = dict(rule=RULE, rule_sha256=RULE_SHA, models=MODELS, per_request=per, n_names=len(names), n_easy=n_easy, min_easy=MIN_EASY, both_easy_rule="final = EASY only when both models say EASY",
                backend=NJ.JudgeBackend.name, effort=NJ.EFFORT, names_sha256=hashlib.sha256(Path(names_path).read_bytes()).hexdigest(),
                agreement=dict(both_easy=n_easy, only_one_easy=sum(1 for r in rows if len({r[f"verdict_{m}"] for m in MODELS}) == 2), both_not=sum(1 for r in rows if all(r[f"verdict_{m}"] == "NOT" for m in MODELS))),
                runs=runs, spend=dict(track_total_usd=spend["total_usd"], cap_usd=spend["cap_usd"], project_before_usd=spend["project_before_usd"], project_total_usd=spend["project_total_usd"]))
    (out_dir / "easy_label_runs.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")
    log(f"EASY (both models): {n_easy} of {len(names)}; spend of this step {spend['total_usd']:.4f} USD (project total {spend['project_total_usd']})")
    if n_easy < MIN_EASY:
        log(f"FEWER THAN {MIN_EASY} EASY CATEGORIES: stop and report, the rule is not loosened")
        return 3
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("label")
    p.add_argument("--names", default=str(ROOT / "results/mf3d/easy_names.tsv"))
    p.add_argument("--out", default=str(ROOT / "results/mf3d"))
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--offline", action="store_true", help="replay from the request cache only (no key, no network)")
    a = ap.parse_args(argv)
    try:
        return run(a.names, a.out, dry_run=a.dry_run, offline=a.offline)
    except (NJ.JudgeError, LabelError, L.BudgetExceeded) as e:
        print(NJ.scrub(f"STOP: {type(e).__name__}: {e}"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
