#!/usr/bin/env python3
"""namer2_judge: the naming level "both judges accept" of track MAIN/namer2 (docs/NAMER2.md 0.6), a thin wrapper around pipeline/eval/name_judge.py.

    both_ok = exact OR (J1 ok AND J2 ok)       ok = relation in {same, narrower, broader} (name_judge.OK_RELATIONS)
    J1 = gpt-6-luna, J2 = gpt-6.2-sol, effort low, rubric hash ec7c60256a6b (docs/NAME_JUDGE.md 0.3), verdicts in the committed cache results/namejudge/judgments.jsonl.

What is reused, not copied: name_judge's judge_form (the names the judges see), pair ids and verdict store (load_judgments / append_judgments), the roles of results/namejudge/judges.json
(load_judges / run_verdicts: ONLY the roles J1 and J2 count, never the repeat run J1b nor the reversal run REV), and judge_pairs (batching, shuffles, retries, rubric, effort, strict
schema, request cache, ledger, cost estimate).  What this file adds:

  pairs_of(names)      the unique ordered (true, predicted) pairs in judge form, identical forms and blank names left out
  cached(pairs)        (found, missing): found[pair] = (J1 relation, J2 relation) for the pairs BOTH judges answered in the cache
  judge_missing(...)   judge what is missing with J1 and J2 (new runs nm2-j1 and nm2-j2), append to the committed cache, register the runs
  levels(rows)         per row judge_ok_j1, judge_ok_j2, both_ok; a missing verdict raises (nothing is ever defaulted)

How the new runs are registered.  judge_pairs would replace the role entry of J1 / J2 (set_role overwrites), which would change what the existing runs mean and break the committed
tables, so it is called with role=None and the runs are recorded as two ADDITIVE roles of judges.json, J1_NM2 and J2_NM2 (same record format as the other roles plus
"supplements": "J1" / "J2").  name_judge reads the roles J1, J1b, J2 and REV by name and ignores any other key, so its tables do not change; `cached` and `levels` take, for the role J1,
the verdicts of the run behind J1 and, for the pairs that run lacks, those of the run behind J1_NM2 (likewise J2).  A pair counts when both judges answered it.  Existing lines of
judgments.jsonl are never rewritten (append only, name_judge.append_judgments).

Budget.  Request cache and ledger are the NAMER2 track's (CACHE_DIR), so the track's spend includes these calls.  name_judge hard-codes a 6 USD cap for its own track in judge_pairs
and make_client and rewrites a spend.json next to the cache; for the duration of one call this module sets the cap to the track's 15 USD (ledger of CACHE_DIR), makes the client's hard stop
min(15, ledger now + max_usd) and turns the spend.json writer off (the NAMER2 spend record is not this module's to rewrite; the ledger is the record).  The estimate of name_judge
(input tokens from the text length, output tokens per pair from the measured mean of the model in the ledger, times 1.5) is printed before each run; before the ledger of CACHE_DIR has a
measurement of its own, the mean measured on the identical requests in results/namejudge/ledger.jsonl is used instead of name_judge's blind default of 150 tokens per pair (7 to 9 times
the 17 to 21 measured there, which would price a thousand pairs above the 2 USD reserve).  A batch is refused (nothing sent) when its estimate is above max_usd or would take the ledger
past 15 USD.

Key: read at run time from the key file by name_judge.load_key, only when a request has to be sent (never when nothing is missing, never offline), held in memory, never printed,
written or cached; exception text is scrubbed (name_judge.scrub).

CLI (stdlib + numpy; run from the repository root; TSV = true<TAB>pred per line, optional header line, blank lines skipped, a line without a predicted name gives no pair)
    python3 -I pipeline/eval/namer2_judge.py missing --names FILE.tsv                  counts of unique pairs, cached, missing; cost estimate; sends nothing
    python3 -I pipeline/eval/namer2_judge.py judge   --names FILE.tsv --max-usd X      judge the missing pairs (J1 then J2); --offline replays the request cache only
    python3 -I pipeline/eval/namer2_judge.py levels  --names FILE.tsv                  per unique pair the J1 and J2 relation (MISSING where absent); exit 1 if any is missing
"""
from __future__ import annotations

import argparse
import contextlib
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from eval import name_judge as NJ  # noqa: E402

CACHE_DIR = Path("/home/nate/data/foodseg_main/namer2/llm_cache")      # request cache and ledger of the NAMER2 track (docs/NAMER2.md 0.9), outside the repository
TRACK_CAP_USD = 15.0                                                    # the track's cap (2 USD of it are reserved for these calls by the planner's budget)
RUBRIC_HASH = "ec7c60256a6b"                                            # docs/NAME_JUDGE.md 0.3; a changed rubric would make every cached verdict invisible
EFFORT = "low"
# judge -> the additive role of judges.json that holds its new run, the run id, the model (must equal the model behind the judge's role) and the shuffle seed of the run.
# Seeds: name_judge uses 0 to 8 (SEEDS); these two are distinct from those and from each other.
RUNS = {
    "J1": dict(role="J1_NM2", run="nm2-j1", model="gpt-6-luna", seed=9),
    "J2": dict(role="J2_NM2", run="nm2-j2", model="gpt-6.2-sol", seed=10),
}
SHOW = 20                                                               # pairs listed in an error message
HEADERS = {("true", "pred"), ("true", "predicted"), ("true_name", "pred_name"), ("ref", "pred"), ("reference", "predicted")}


class MissingVerdicts(RuntimeError):
    """Some (true, predicted) pair has no verdict of J1 or of J2 in the cache.  `.pairs` lists them (judge form, sorted)."""

    def __init__(self, pairs: list[tuple[str, str]], lacks: dict[str, int]):
        self.pairs = list(pairs)
        shown = "; ".join(f"{a!r} -> {b!r}" for a, b in self.pairs[:SHOW]) + (" ..." if len(self.pairs) > SHOW else "")
        super().__init__(f"{len(self.pairs)} (true, predicted) pair(s) lack a judge verdict in the cache (J1 lacks {lacks.get('J1', 0)}, J2 lacks {lacks.get('J2', 0)}); nothing is "
                         f"defaulted. Judge them first: python3 -I pipeline/eval/namer2_judge.py judge --names FILE.tsv --max-usd X. Missing: {shown}")


# ------------------------------------------------------------------------------------------------------------------ pairs
def _blank(x) -> bool:
    return x is None or (isinstance(x, float) and x != x) or not str(x).strip()


def pairs_of(names) -> list[tuple[str, str]]:
    """The unique ordered (true name, predicted name) pairs of an iterable of (true, predicted) strings, in judge form (name_judge.judge_form), sorted.  As name_judge.collect_pairs does,
    pairs whose two judge forms are identical (trivially the same food) are left out, and so are pairs with a blank name (a missed item has no predicted name) or a name with nothing
    left after judge_form.  (a, b) and (b, a) are different pairs."""
    out = set()
    for true, pred in names:
        if _blank(true) or _blank(pred):
            continue
        ref, prd = NJ.judge_form(true), NJ.judge_form(pred)
        if ref and prd and ref != prd:
            out.add((ref, prd))
    return sorted(out)


# ------------------------------------------------------------------------------------------------------------------ the committed cache and the roles
def check_definitions(judges: dict) -> None:
    """The judges of docs/NAMER2.md 0.6 are what judges.json says they are: J1 = gpt-6-luna and J2 = gpt-6.2-sol, effort low, rubric hash ec7c60256a6b, and name_judge still
    computes that hash.  A registered supplement must say the same.  Raises RuntimeError otherwise."""
    if NJ.RUBRIC_HASH != RUBRIC_HASH or NJ.EFFORT != EFFORT:
        raise RuntimeError(f"name_judge now has rubric hash {NJ.RUBRIC_HASH} / effort {NJ.EFFORT}, the NAMER2 judges are defined with {RUBRIC_HASH} / {EFFORT}")
    for j, spec in RUNS.items():
        info = judges.get(j)
        if not info:
            raise RuntimeError(f"{j} is not assigned in judges.json")
        if info.get("model") != spec["model"] or info.get("rubric") != RUBRIC_HASH or info.get("effort") != EFFORT:
            raise RuntimeError(f"role {j} of judges.json is {info.get('model')} / {info.get('rubric')} / {info.get('effort')}, the NAMER2 judge is {spec['model']} / {RUBRIC_HASH} / {EFFORT}")
        sup = judges.get(spec["role"])
        if sup is not None and (sup.get("model") != spec["model"] or sup.get("rubric") != RUBRIC_HASH or sup.get("effort") != EFFORT or sup.get("run") != spec["run"]
                                or sup.get("supplements") != j):
            raise RuntimeError(f"role {spec['role']} of judges.json does not describe run {spec['run']} of {spec['model']} as a supplement of {j}")


def _verdicts(runs: dict, judges: dict, j: str) -> dict[tuple[str, str], str]:
    """{(ref, pred): relation} of judge j: the run behind its role (name_judge.run_verdicts) and, for the pairs that run lacks, the run behind its supplement role.  Never J1b or REV."""
    out = dict(NJ.run_verdicts(runs, j, judges) or {})
    for k, v in (NJ.run_verdicts(runs, RUNS[j]["role"], judges) or {}).items():
        out.setdefault(k, v)
    return out


def _maps() -> tuple[dict[str, dict], dict, dict]:
    runs, judges = NJ.load_judgments(), NJ.load_judges()
    check_definitions(judges)
    return {j: _verdicts(runs, judges, j) for j in RUNS}, runs, judges


def cached(pairs) -> tuple[dict[tuple[str, str], tuple[str, str]], list[tuple[str, str]]]:
    """(found, missing) for `pairs` (put in judge form first, see pairs_of): found[(ref, pred)] = (J1 relation, J2 relation) for each pair that BOTH judges answered in the committed
    cache (results/namejudge/judgments.jsonl through the roles J1 and J2 of judges.json, plus the registered runs nm2-j1 / nm2-j2), missing = the other pairs, sorted."""
    maps, _, _ = _maps()
    found, missing = {}, []
    for p in pairs_of(pairs):
        if p in maps["J1"] and p in maps["J2"]:
            found[p] = (maps["J1"][p], maps["J2"][p])
        else:
            missing.append(p)
    return found, missing


# ------------------------------------------------------------------------------------------------------------------ levels
def levels(rows) -> list[dict]:
    """Per row of `rows` (dicts with true, pred and exact = the registered exact level as a bool or 0/1) a dict with
        judge_ok_j1  exact OR J1 relation in OK_RELATIONS        (name_judge's judge_ok)
        judge_ok_j2  exact OR J2 relation in OK_RELATIONS        (name_judge's j2_ok)
        both_ok      exact OR (J1 ok AND J2 ok)                  (docs/NAMER2.md 0.6)
    A missed item (pred None, NaN or blank) is False at every level whatever its exact flag.  An exact row, and a row whose two judge forms are identical, needs no verdict.
    Every other row needs a verdict of J1 and of J2 in the cache: when some are absent MissingVerdicts (a RuntimeError) lists the pairs and nothing is returned."""
    maps, _, _ = _maps()
    out, missing, lacks = [], set(), {"J1": 0, "J2": 0}
    for i, r in enumerate(rows):
        prd = "" if _blank(r["pred"]) else NJ.judge_form(r["pred"])
        if not prd:                                                                  # a missed item (or nothing left of its name): wrong at every level
            out.append(dict(judge_ok_j1=False, judge_ok_j2=False, both_ok=False))
            continue
        ref = "" if _blank(r["true"]) else NJ.judge_form(r["true"])
        if not ref:
            raise ValueError(f"row {i}: the true name {r['true']!r} is empty")
        ex = r["exact"]
        if ex not in (0, 1):
            raise ValueError(f"row {i}: exact must be a bool or 0/1, got {ex!r}")
        if ex or ref == prd:                                                         # exact, or the same words: no verdict needed
            out.append(dict(judge_ok_j1=True, judge_ok_j2=True, both_ok=True))
            continue
        rel = {j: maps[j].get((ref, prd)) for j in RUNS}
        if None in rel.values():
            if (ref, prd) not in missing:
                missing.add((ref, prd))
                for j in RUNS:
                    lacks[j] += rel[j] is None
            continue
        ok1, ok2 = rel["J1"] in NJ.OK_RELATIONS, rel["J2"] in NJ.OK_RELATIONS
        out.append(dict(judge_ok_j1=ok1, judge_ok_j2=ok2, both_ok=ok1 and ok2))
    if missing:
        raise MissingVerdicts(sorted(missing), lacks)
    return out


# ------------------------------------------------------------------------------------------------------------------ judging what is missing
@contextlib.contextmanager
def _namer2_limits(hard_usd: float):
    """For one call of name_judge.judge_pairs / estimate_cost: the track cap 15 USD instead of name_judge's 6, the client's hard stop at hard_usd, no spend.json rewrite, and the
    measured output tokens per pair of results/namejudge/ledger.jsonl as the prior while the ledger of the call has no measurement of its own.  Everything is put back on exit."""
    saved = (NJ.TRACK_CAP_USD, NJ.make_client, NJ.write_spend, NJ.measured_out_per_pair)
    make_client, measured = NJ.make_client, NJ.measured_out_per_pair

    def capped_client(model, effort=NJ.EFFORT, offline=False, opener=None, key=None, cache_dir=None, max_usd=None):
        return make_client(model, effort, offline=offline, opener=opener, key=key, cache_dir=cache_dir, max_usd=hard_usd)

    def measured_or_prior(model, cache_dir=None):
        own = measured(model, cache_dir)
        return own if own is not None else measured(model, NJ.OUT)

    NJ.TRACK_CAP_USD, NJ.make_client, NJ.write_spend, NJ.measured_out_per_pair = TRACK_CAP_USD, capped_client, (lambda *a, **k: {}), measured_or_prior
    try:
        yield
    finally:
        NJ.TRACK_CAP_USD, NJ.make_client, NJ.write_spend, NJ.measured_out_per_pair = saved


def _plan(pairs, cache_dir: Path) -> dict:
    """What a judge call would do now: the unique pairs, per judge the pairs without a verdict, and name_judge's cost estimate of sending them."""
    ps = pairs_of(pairs)
    maps, _, _ = _maps()
    todo = {j: [p for p in ps if p not in maps[j]] for j in RUNS}
    with _namer2_limits(TRACK_CAP_USD):
        est = {j: NJ.estimate_cost(RUNS[j]["model"], NJ.make_batches(todo[j], RUNS[j]["seed"]), cache_dir) for j in RUNS}
    both = sum(1 for p in ps if p in maps["J1"] and p in maps["J2"])
    return dict(pairs=ps, todo=todo, est=est, usd=sum(e["usd"] for e in est.values()), cached=both, spent=NJ.spend_now(cache_dir))


def _estimate_line(plan: dict, max_usd: float | None = None) -> str:
    parts = [f"{j} {RUNS[j]['model']}: {len(plan['todo'][j])} pairs, {plan['est'][j]['requests']} requests, {plan['est'][j]['usd']:.4f} USD "
             f"({plan['est'][j]['out_per_pair']:.1f} output tokens per pair)" for j in RUNS]
    cap = f"; --max-usd {max_usd:.4f}" if max_usd is not None else ""
    return f"estimate {plan['usd']:.4f} USD incl. the safety factor 1.5 [{'; '.join(parts)}]{cap}; ledger total so far {plan['spent']:.4f} of {TRACK_CAP_USD:.2f} USD"


def _check_cache_file() -> None:
    """append_judgments opens the cache in append mode: a last line without its newline would be glued to the first new line."""
    p = Path(NJ.JUDG)
    if p.exists() and p.stat().st_size:
        with open(p, "rb") as f:
            f.seek(-1, 2)
            if f.read(1) != b"\n":
                raise RuntimeError(f"{p} does not end with a newline: refusing to append to it")


def _register(j: str, summary: dict) -> int:
    """Record the run of judge j as its additive supplement role in judges.json (name_judge.set_role: read, set this one key, write back in the tool's own format).  Returns the number of pairs
    the run holds.  Nothing is recorded when the run has no verdict."""
    spec = RUNS[j]
    n = len(NJ.load_judgments().get(spec["run"], {}))
    if n:
        old = NJ.load_judges().get(spec["role"]) or {}
        returned = sorted(set(old.get("models_returned") or []) | set(summary.get("models_returned") or [])) or [spec["model"]]
        NJ.set_role(spec["role"], dict(run=spec["run"], model=spec["model"], models_returned=returned, effort=NJ.EFFORT, seed=spec["seed"], rubric=NJ.RUBRIC_HASH, pairs=n, supplements=j))
    return n


def judge_missing(pairs, *, max_usd: float, opener=None, key: str | None = None, offline: bool = False, workers: int = 4, cache_dir=None, log=print) -> dict:
    """Judge the pairs of `pairs` that lack a verdict of J1 (gpt-6-luna, run nm2-j1) or of J2 (gpt-6.2-sol, run nm2-j2) with that judge, through name_judge.judge_pairs, and append the verdicts to
    the committed cache.  Each judge's runs are registered (see the module docstring), so `cached` and `levels` see them at once; a second call finds nothing missing and sends nothing.

    max_usd: the most this call may cost.  The estimate is printed (through `log`) before each run; a run whose estimate is above max_usd, or whose estimate added to the ledger of
    `cache_dir` (default CACHE_DIR, the NAMER2 track's) would pass 15 USD, raises name_judge.BudgetStop and nothing is sent; the client also stops at min(15, ledger now + max_usd).
    opener / key / offline: as in name_judge.judge_pairs (a fake HTTP opener and key for tests; key None reads the key file only when a request has to be sent; offline replays the
    request cache and never reads a key).
    Returns a dict: pairs, per judge the pairs that were missing and the judge_pairs summary, still_missing (pairs lacking a verdict of either judge after the call), spent_before, spent_after.
    A pair the model leaves unanswered through name_judge's two repair rounds stays in still_missing (the run is registered with what it got); asking for it again in the identical batch
    would replay the cached answer, so ask for it together with other pairs."""
    if isinstance(max_usd, bool) or not isinstance(max_usd, (int, float)) or not math.isfinite(max_usd) or max_usd <= 0:
        raise ValueError(f"max_usd must be a positive number of USD, got {max_usd!r}")
    cache_dir = Path(cache_dir or CACHE_DIR)
    plan = _plan(pairs, cache_dir)
    res = dict(pairs=len(plan["pairs"]), missing={j: len(plan["todo"][j]) for j in RUNS}, summary={}, still_missing=[], spent_before=plan["spent"], spent_after=plan["spent"])
    if not any(plan["todo"].values()):
        return res
    log(f"[namer2-judge] {len(plan['pairs'])} unique pairs, {plan['cached']} with both verdicts cached; {_estimate_line(plan, max_usd)}")
    if not offline:                                                            # an offline replay spends nothing: a cache miss raises instead
        if plan["usd"] > max_usd:
            raise NJ.BudgetStop(f"the estimate {plan['usd']:.4f} USD for this call is above --max-usd {max_usd:.4f}: nothing sent")
        if plan["spent"] + plan["usd"] > TRACK_CAP_USD:
            raise NJ.BudgetStop(f"the ledger total {plan['spent']:.4f} + estimate {plan['usd']:.4f} USD would pass the track cap of {TRACK_CAP_USD:.2f} USD: nothing sent")
    _check_cache_file()
    with _namer2_limits(min(TRACK_CAP_USD, plan["spent"] + max_usd)):
        for j, spec in RUNS.items():
            if not plan["todo"][j]:
                continue
            s = NJ.judge_pairs(plan["todo"][j], model=spec["model"], run=spec["run"], seed=spec["seed"], effort=EFFORT, role=None, offline=offline, opener=opener, key=key,
                               cache_dir=cache_dir, workers=workers, log=log)
            res["summary"][j] = s
            log(f"[namer2-judge] {j}: run {spec['run']} now holds {_register(j, s)} pairs (registered as role {spec['role']})")
    res["still_missing"] = cached(plan["pairs"])[1]
    res["spent_after"] = NJ.spend_now(cache_dir)
    return res


# ------------------------------------------------------------------------------------------------------------------ names file and CLI
def read_names(path) -> list[tuple[str, str]]:
    """true<TAB>pred per line (UTF-8).  Blank lines and a header line (true / pred, ...) are skipped, further columns are ignored; a line whose predicted name is empty (a missed item)
    stays in the list and gives no pair.  A line without a tab is an error."""
    out = []
    with open(path, encoding="utf-8", newline="") as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip("\r\n")
            if not line.strip():
                continue
            cells = line.split("\t")
            if len(cells) < 2:
                raise ValueError(f"{path}, line {n}: expected true<TAB>pred, found no tab")
            true, pred = cells[0].strip(), cells[1].strip()
            if not out and (true.lower(), pred.lower()) in HEADERS:
                continue
            out.append((true, pred))
    return out


def cmd_missing(a) -> int:
    plan = _plan(read_names(a.names), Path(CACHE_DIR))
    lacks = {j: len(plan["todo"][j]) for j in RUNS}
    print(f"unique pairs (judge form, identical forms and blank names left out): {len(plan['pairs'])}")
    print(f"cached (a verdict of J1 and of J2 in the committed cache): {plan['cached']}")
    print(f"missing (a verdict of J1 or of J2 absent): {len(plan['pairs']) - plan['cached']}   (J1 lacks {lacks['J1']}, J2 lacks {lacks['J2']})")
    print(_estimate_line(plan))
    return 0


def cmd_judge(a) -> int:
    res = judge_missing(read_names(a.names), max_usd=a.max_usd, offline=a.offline, workers=a.workers)
    print(f"done: {res['pairs']} unique pairs; judged now J1 {res['missing']['J1']}, J2 {res['missing']['J2']}; ledger total {res['spent_before']:.4f} -> {res['spent_after']:.4f} USD; "
          f"still missing {len(res['still_missing'])}")
    for p in res["still_missing"][:SHOW]:
        print(f"  still missing: {p[0]!r} -> {p[1]!r}")
    return 1 if res["still_missing"] else 0


def cmd_levels(a) -> int:
    maps, _, _ = _maps()
    pairs = pairs_of(read_names(a.names))
    print("true\tpred\tJ1\tJ2")
    absent = 0
    for p in pairs:
        r1, r2 = maps["J1"].get(p), maps["J2"].get(p)
        absent += r1 is None or r2 is None
        print(f"{p[0]}\t{p[1]}\t{r1 or 'MISSING'}\t{r2 or 'MISSING'}")
    if absent:
        print(f"{absent} of {len(pairs)} pairs lack a verdict of J1 or of J2", file=sys.stderr)
    return 1 if absent else 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("missing", help="counts of unique pairs, cached and missing, and the cost estimate; sends nothing")
    p.add_argument("--names", required=True, help="TSV, true<TAB>pred per line")
    p.set_defaults(fn=cmd_missing)
    p = sub.add_parser("judge", help="judge the missing pairs with J1 and J2, append to the committed cache, register the runs")
    p.add_argument("--names", required=True, help="TSV, true<TAB>pred per line")
    p.add_argument("--max-usd", type=float, required=True, help="the most this call may cost (also bounded by the track cap of 15 USD on the ledger)")
    p.add_argument("--offline", action="store_true", help="replay the request cache only (no key, no network)")
    p.add_argument("--workers", type=int, default=4)
    p.set_defaults(fn=cmd_judge)
    p = sub.add_parser("levels", help="per unique pair the J1 and J2 relation from the cache (MISSING where absent)")
    p.add_argument("--names", required=True, help="TSV, true<TAB>pred per line")
    p.set_defaults(fn=cmd_levels)
    return ap


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    try:
        return a.fn(a)
    except SystemExit:
        raise
    except NJ.BudgetStop as e:
        print(f"STOPPED, budget: {NJ.scrub(e)}")
        return 4
    except Exception as e:                                                                  # noqa: BLE001  (never show a traceback that could carry a secret)
        print(f"ERROR {type(e).__name__}: {NJ.scrub(e)}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
