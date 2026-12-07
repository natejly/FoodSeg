"""namer2_a4_evidence: the evidence that amendment A4 of docs/NAMER2.md asks for, written as files (track MAIN/namer2).  Every number in the files is computed here, none is typed.

    python3 -I pipeline/eval/namer2_a4_evidence.py shim     --py312 PY --cache FILE --out DIR [--n 100000] [--seed 20261206]
        (i)   a4_i_shim_vs_builtin.{json,md}: the shim (eval.namer2_sum312.sum312) against the builtin sum() of a real CPython 3.12 (PY, run as a subprocess; the standard library only) bit for bit on
              N random float lists of 0 to 50 items (mixed magnitudes and signs, some with cancelling pairs) and on EVERY list that the pricing of the merged cache FILE passes to sum (every raw answer of the
              cache goes through foodscan.kcal_fallback._assess with a recording sum; the lists are written into the json, so that any 3.12 interpreter can re-check them)
    python3 -I pipeline/eval/namer2_a4_evidence.py names32  --cache FILE --report FILE --cache-new FILE --cache-pre FILE --out DIR
        (ii)  a4_ii_new_names.{json,md}: the names of the cluster fallback job (REPORT = its kcal_cache_new.report.json) priced locally from the merged cache the way the job priced them
              (kcal_fallback.price_per100 after foodscan.main set the matching level): kind, rounds asked (first, or first and repair) and kcal per 100 g against the job's report bit for bit, with and without the shim
    python3 -I pipeline/eval/namer2_a4_evidence.py identity --sets val dev sealed --cache FILE --out DIR [--committed DIR] [--B N]
        (iii) a4_iii_with_shim/identity_<set>.{json,md}: the identity checks of docs/NAMER2.md 0.7 re-run with the shim; a4_iii_before_after.{json,md}: (a) and (b) against the committed reports of A1
              (DIR/identity_<set>.json, made under 3.10 without the shim), and every row of (c) re-priced under its own name with and without the shim
(iv) the tests: scripts/nm2_a4_evidence.sh writes the pytest output into DIR/a4_iv_tests.txt.
Exit code 1 when a condition of A4 fails (the stage must then not use the shim)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import namer2_sum312 as S3  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
TOL_A1 = 1e-12                       # relative: the tolerance of A1 (a value that differs from the job's report must be within it; it is not tightened)


def _sha(path, n: int = 16) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:n]


def _rel(a: float, b: float) -> float:
    return abs(a - b) / max(abs(a), abs(b), 1e-300) if a != b else 0.0


def _provenance() -> dict:
    """The files that made the evidence: this tool, the shim module and the pricing module (first 16 hex of their sha256), and the interpreter."""
    here = Path(__file__).resolve().parent
    return {"python": sys.version.split()[0], "tool_sha256_16": _sha(__file__), "namer2_sum312_sha256_16": _sha(here / "namer2_sum312.py"), "namer2_price_sha256_16": _sha(here / "namer2_price.py")}


def _run312(py312, args, stdin: str | None = None) -> str:
    return subprocess.run([str(py312), "-I", S3.__file__, *args], input=stdin, capture_output=True, text=True, check=True).stdout


def _version(py312) -> str:
    return subprocess.run([str(py312), "-I", "-c", "import sys; print(sys.version.split()[0])"], capture_output=True, text=True, check=True).stdout.strip()


def _fallback_env(cache):
    """The pricing environment of the cluster job (eval.namer2_fallback): the merged cache, the model of the cache keys, the matching level of foodscan.main's settings; the shim installed below 3.12."""
    from eval import namer2_price as P
    P.setup_pricing(cache)
    from foodscan import kcal_fallback as KF, main as M, matching
    matching.set_level(M.SETTINGS["matching"])
    return P, KF, M.SETTINGS["matching"]


# ------------------------------------------------------------------------------------------------------------------------------ (i)
def random_part(py312, n: int, seed: int) -> dict:
    """The shim against the builtin sum() of the real CPython 3.12 on the n random lists (the same lists in both interpreters: equal digest)."""
    head, *rows = _run312(py312, ["lists", str(n), str(seed)]).splitlines()
    info = json.loads(head)
    parts = [r.split("\t") for r in rows]
    b312, s312, plain312 = [p[0] for p in parts], [p[1] for p in parts], [p[2] for p in parts]
    h = hashlib.sha256()
    here_shim, here_builtin = [], []
    lens, both_signs, wide = [], 0, 0
    for lst in S3.random_lists(n, seed):
        h.update((",".join(float.hex(x) for x in lst) + "\n").encode())
        here_shim.append(S3.enc(S3.sum312(lst)))
        here_builtin.append(S3.enc(sum(lst)))
        lens.append(len(lst))
        both_signs += any(x < 0 for x in lst) and any(x > 0 for x in lst)
        nz = [abs(x) for x in lst if x != 0]
        wide += bool(nz) and max(nz) / min(nz) > 1e6
    bad_here = [i for i in range(n) if here_shim[i] != b312[i]]
    bad_312 = [i for i in range(n) if s312[i] != b312[i]]
    want = set(bad_here[:5])
    examples = [{"index": i, "list": [float.hex(x) for x in lst], "builtin_312": b312[i], "shim_here": here_shim[i]} for i, lst in enumerate(S3.random_lists(n, seed)) if i in want]
    return {"python_here": sys.version.split()[0], "python_312": info["python"], "lists": n, "seed": seed, "lists_sha256": h.hexdigest(), "lists_sha256_in_312": info["lists_sha256"],
            "same_lists_in_both_interpreters": h.hexdigest() == info["lists_sha256"] and len(rows) == n,
            "builtin_312_sums_sha256": hashlib.sha256("\n".join(b312).encode()).hexdigest(),
            "shim_here_differs_from_builtin_312": len(bad_here), "shim_in_312_differs_from_builtin_312": len(bad_312),
            "builtin_here_differs_from_builtin_312": sum(1 for i in range(n) if here_builtin[i] != b312[i]),
            "plain_sum_differs_from_builtin_312": sum(1 for i in range(n) if plain312[i] != b312[i]),
            "length_min": min(lens), "length_max": max(lens), "length_mean": sum(lens) / n, "empty_lists": sum(1 for x in lens if x == 0),
            "lists_with_both_signs": both_signs, "lists_with_magnitude_ratio_above_1e6": wide, "examples_of_difference": examples,
            "status": "PASS" if (not bad_here and not bad_312 and h.hexdigest() == info["lists_sha256"] and len(rows) == n) else "FAIL"}


def cache_part(py312, cache) -> dict:
    """Every list that the pricing of the merged cache passes to sum: every raw answer of the cache through kcal_fallback._assess (the function that holds the three sum() calls), with a recording sum
    that returns the shim's value; the recorded lists are re-summed by the builtin of the real CPython 3.12.  If every recorded list has the same sum under both, the program under 3.12 would have
    passed the same lists at every step (induction over the calls), so the pricing of the merged cache is the same under both."""
    P, KF, level = _fallback_env(cache)
    from foodscan.nutrition import local_per100g
    entries = json.loads(Path(cache).read_text())["entries"]
    cur: dict = {}
    recorded: list = []
    types: dict = {}

    def rec(iterable, /, start=0):
        lst = list(iterable)
        for x in lst:
            types[type(x).__name__] = types.get(type(x).__name__, 0) + 1
        r = S3.sum312(lst, start)
        recorded.append({"entry": cur["key"], "items": [S3.tok(x) for x in lst], "shim_here": S3.enc(r)})
        return r

    KF.sum = rec
    try:
        statuses = {}
        for key, ent in entries.items():
            cur["key"] = key
            status, _ = KF._assess(ent["raw"], local_per100g)
            statuses[status] = statuses.get(status, 0) + 1
    finally:
        P.install_sum_shim(KF)
    out = _run312(py312, ["typed"], "\n".join(json.dumps(r["items"]) for r in recorded) + "\n").splitlines()
    parts = [o.split("\t") for o in out]
    assert len(parts) == len(recorded)
    for r, (b312, s312, plain312) in zip(recorded, parts):
        r.update(builtin_312=b312, shim_in_312=s312, plain=plain312)
    bad = [r for r in recorded if r["shim_here"] != r["builtin_312"] or r["shim_in_312"] != r["builtin_312"]]
    plain_bad = [r for r in recorded if r["plain"] != r["builtin_312"]]
    return {"cache": str(cache), "cache_sha256_16": _sha(cache), "entries": len(entries), "matching_level": level, "assess_status_counts": statuses, "sum_calls": len(recorded), "item_types": types,
            "lists_with_a_zero_or_one_item": sum(1 for r in recorded if len(r["items"]) <= 1), "shim_differs_from_builtin_312": len(bad), "plain_sum_differs_from_builtin_312": len(plain_bad),
            "lists_where_the_plain_sum_differs": [{"entry": r["entry"], "items": r["items"], "builtin_312": r["builtin_312"], "plain": r["plain"]} for r in plain_bad],
            "differing": bad, "status": "PASS" if not bad and recorded else "FAIL", "recorded_lists": recorded}


def to_md_shim(res: dict) -> str:
    r, c = res["random"], res["cache"]
    L = ["# Amendment A4 (i): the shim against the builtin sum() of a real CPython 3.12", "",
         f"Made by `pipeline/eval/namer2_a4_evidence.py shim` (here CPython {r['python_here']}; reference CPython {r['python_312']}).  Overall: **{res['status']}**.  "
         f"Files (sha256, first 16 hex): tool {res['provenance']['tool_sha256_16']}, `namer2_sum312.py` {res['provenance']['namer2_sum312_sha256_16']}, `namer2_price.py` {res['provenance']['namer2_price_sha256_16']}.", "",
         "## Random float lists", "",
         f"* {r['lists']} lists (seed {r['seed']}; {r['length_min']} to {r['length_max']} items, mean {r['length_mean']:.2f}; {r['empty_lists']} empty; {r['lists_with_both_signs']} with both signs; "
         f"{r['lists_with_magnitude_ratio_above_1e6']} with a ratio of largest to smallest magnitude above 1e6); lists sha256 `{r['lists_sha256']}`; the same lists in both interpreters: {r['same_lists_in_both_interpreters']}",
         f"* the shim run by CPython {r['python_here']} differs from the 3.12 builtin on **{r['shim_here_differs_from_builtin_312']}** lists; the shim run by CPython 3.12 itself differs on **{r['shim_in_312_differs_from_builtin_312']}**",
         f"* the test discriminates: the builtin sum() of CPython {r['python_here']} differs from the 3.12 builtin on {r['builtin_here_differs_from_builtin_312']} of the lists, the plain left-to-right sum on {r['plain_sum_differs_from_builtin_312']}",
         f"* sha256 of the 3.12 builtin sums (one line per list, exact text): `{r['builtin_312_sums_sha256']}`", ""]
    for e in r["examples_of_difference"]:
        L.append(f"* difference at list {e['index']}: builtin {e['builtin_312']}, shim {e['shim_here']}: {e['list']}")
    L += ["", "## Every list that the pricing of the merged cache passes to sum", "",
          f"* cache `{c['cache']}` ({c['entries']} entries, sha256 {c['cache_sha256_16']}); matching level {c['matching_level']}; every raw answer through `kcal_fallback._assess` ({c['assess_status_counts']}); "
          f"{c['sum_calls']} calls of sum, item types {c['item_types']}",
          f"* the shim differs from the 3.12 builtin on **{c['shim_differs_from_builtin_312']}** of the {c['sum_calls']} recorded lists (the shim run by CPython {r['python_here']} and by 3.12)",
          f"* the plain left-to-right sum (CPython 3.10's builtin) differs from the 3.12 builtin on {c['plain_sum_differs_from_builtin_312']} of them:", ""]
    for x in c["lists_where_the_plain_sum_differs"][:12]:
        L.append(f"  * `{x['entry']}`: {len(x['items'])} items, 3.12 builtin {x['builtin_312']}, plain {x['plain']}")
    if len(c["lists_where_the_plain_sum_differs"]) > 12:
        L.append(f"  * ... and {len(c['lists_where_the_plain_sum_differs']) - 12} more (all in the json file under `cache.lists_where_the_plain_sum_differs`)")
    L += ["", "The recorded lists (hex floats) are in the json file under `cache.recorded_lists`; any CPython 3.12 can re-sum them with the builtin.", ""]
    return "\n".join(L)


def run_shim(a) -> int:
    res = {"random": random_part(a.py312, a.n, a.seed), "cache": cache_part(a.py312, a.cache)}
    res["provenance"] = _provenance()
    res["status"] = "PASS" if res["random"]["status"] == "PASS" and res["cache"]["status"] == "PASS" else "FAIL"
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "a4_i_shim_vs_builtin.json").write_text(json.dumps(res, indent=1))
    (a.out / "a4_i_shim_vs_builtin.md").write_text(to_md_shim(res))
    print(f"(i) {res['status']}: random lists {res['random']['lists']}: shim differs on {res['random']['shim_here_differs_from_builtin_312']} (here) / {res['random']['shim_in_312_differs_from_builtin_312']} (in 3.12), "
          f"plain sum differs on {res['random']['plain_sum_differs_from_builtin_312']}; cache lists {res['cache']['sum_calls']}: shim differs on {res['cache']['shim_differs_from_builtin_312']}, plain on {res['cache']['plain_sum_differs_from_builtin_312']}")
    return 0 if res["status"] == "PASS" else 1


# ------------------------------------------------------------------------------------------------------------------------------ (ii)
def _price_names(P, KF, names) -> dict:
    """{name: (kcal per 100 g or None, kind, rounds asked, reason)} by kcal_fallback.price_per100 in cache-only mode (no LLM call can happen), plus the names whose answer is missing from the cache."""
    out, missing = {}, []
    for nm in names:
        KF._DOWN[0] = False
        misses: list = []
        with P._cache_only(misses):
            per, prov, _ = KF.price_per100(nm)
        if misses:
            missing.append(nm)
        out[nm] = {"kcal": (per or {}).get("kcal"), "kind": prov.get("kind"), "rounds": "first+repair" if "repair" in prov else "first", "reason": str(prov.get("fallback_reason") or "") or None}
    return {"rows": out, "missing": missing}


def names32(cache, report, cache_new, cache_pre) -> dict:
    rep = json.loads(Path(report).read_text())["rows"]
    new_keys = set(json.loads(Path(cache_new).read_text())["entries"]) - set(json.loads(Path(cache_pre).read_text())["entries"])
    P, KF, level = _fallback_env(cache)
    names = [r["name"] for r in rep]
    with_shim = _price_names(P, KF, names)
    with P.without_sum_shim():
        without = _price_names(P, KF, names)
    assert "sum" not in KF.__dict__ or sys.version_info >= (3, 12) or KF.sum is S3.sum312      # the shim is back (or was never there on 3.12)
    rows, fails = [], []
    for r in rep:
        nm = r["name"]
        job_rounds = "first+repair" if KF.cache_key(KF.model_name(), nm, "repair") in new_keys else "first"
        loc, off = with_shim["rows"][nm], without["rows"][nm]
        job_kcal = r["kcal_per_100g"]
        same_kind, same_rounds = loc["kind"] == r["kind"], loc["rounds"] == job_rounds
        priced_both = loc["kcal"] is not None and job_kcal is not None
        bit_equal = priced_both and float.hex(loc["kcal"]) == float.hex(job_kcal)
        rel = _rel(loc["kcal"], job_kcal) if priced_both else None
        reason_equal = (loc["reason"] or None) == (r.get("reason") or None)
        row = {"name": nm, "job_kind": r["kind"], "local_kind": loc["kind"], "job_rounds": job_rounds, "local_rounds": loc["rounds"], "job_kcal_per_100g": job_kcal, "local_kcal_per_100g": loc["kcal"],
               "job_kcal_hex": None if job_kcal is None else float.hex(job_kcal), "local_kcal_hex": None if loc["kcal"] is None else float.hex(loc["kcal"]), "same_kind": same_kind, "same_rounds": same_rounds,
               "bit_equal": bit_equal, "rel_diff": rel, "reason_equal": reason_equal, "without_shim_kind": off["kind"], "without_shim_rounds": off["rounds"], "without_shim_kcal_per_100g": off["kcal"],
               "without_shim_bit_equal_to_job": off["kcal"] is not None and job_kcal is not None and float.hex(off["kcal"]) == float.hex(job_kcal), "without_shim_same_kind": off["kind"] == r["kind"]}
        rows.append(row)
        ok = priced_both and same_kind and same_rounds and reason_equal and (bit_equal or (rel is not None and rel <= TOL_A1))
        if not ok:
            fails.append(nm)
    differ = [x for x in rows if not x["bit_equal"]]
    return {"names": len(rows), "matching_level": level, "cache": str(cache), "cache_sha256_16": _sha(cache), "report": str(report), "report_sha256_16": _sha(report),
            "missing_from_cache": sorted(with_shim["missing"]), "without_shim_missing_from_cache": sorted(without["missing"]), "kinds_job": {k: sum(1 for x in rows if x["job_kind"] == k) for k in sorted({x["job_kind"] for x in rows})},
            "same_kind": sum(x["same_kind"] for x in rows), "same_rounds": sum(x["same_rounds"] for x in rows), "bit_equal": sum(x["bit_equal"] for x in rows), "reason_equal": sum(x["reason_equal"] for x in rows),
            "differing_values": [{k: x[k] for k in ("name", "job_kcal_per_100g", "local_kcal_per_100g", "rel_diff")} for x in differ], "failing_names": fails,
            "without_shim_bit_equal": sum(x["without_shim_bit_equal_to_job"] for x in rows), "without_shim_same_kind": sum(x["without_shim_same_kind"] for x in rows),
            "without_shim_differs": [{k: x[k] for k in ("name", "job_kind", "without_shim_kind", "job_kcal_per_100g", "without_shim_kcal_per_100g", "local_kcal_per_100g")} for x in rows if not x["without_shim_bit_equal_to_job"]],
            "tolerance_if_not_bit_equal": TOL_A1, "status": "PASS" if not fails and not with_shim["missing"] else "FAIL", "provenance": _provenance(), "rows": rows}


def to_md_names(res: dict) -> str:
    L = ["# Amendment A4 (ii): the new names priced locally against the cluster job's report", "",
         f"Made by `pipeline/eval/namer2_a4_evidence.py names32` (CPython {sys.version.split()[0]}, the 3.12 sum shim installed).  Overall: **{res['status']}**.  "
         f"Files (sha256, first 16 hex): tool {res['provenance']['tool_sha256_16']}, `namer2_sum312.py` {res['provenance']['namer2_sum312_sha256_16']}, `namer2_price.py` {res['provenance']['namer2_price_sha256_16']}.", "",
         f"* {res['names']} names of the job (`{res['report']}`, sha256 {res['report_sha256_16']}); priced locally from the merged cache `{res['cache']}` (sha256 {res['cache_sha256_16']}) by `kcal_fallback.price_per100`, "
         f"cache only, matching level {res['matching_level']}, as `eval.namer2_fallback` does; names without a cached answer: {res['missing_from_cache'] or 'none'}",
         f"* job kinds {res['kinds_job']}; same kind on {res['same_kind']} of {res['names']}; same rounds asked (first, or first and repair; the job's rounds from the repair keys the job added to its cache) on {res['same_rounds']}; "
         f"same fallback reason text on {res['reason_equal']}",
         f"* price per 100 g bit for bit equal to the job's report on **{res['bit_equal']}** of {res['names']}; values that differ: {res['differing_values'] or 'none'} (a difference must be within {res['tolerance_if_not_bit_equal']:g} relative)",
         f"* without the shim (the builtin sum() of CPython {sys.version.split()[0]}): bit for bit equal on {res['without_shim_bit_equal']}, same kind on {res['without_shim_same_kind']}; "
         f"names whose repair answer is asked for and is not in the cache: {res['without_shim_missing_from_cache'] or 'none'}; names that differ without the shim:", ""]
    for x in res["without_shim_differs"]:
        L.append(f"  * `{x['name']}`: job {x['job_kind']} {x['job_kcal_per_100g']!r}; without the shim {x['without_shim_kind']} {x['without_shim_kcal_per_100g']!r}; with the shim {x['local_kcal_per_100g']!r}")
    L += ["", "| name | job kind | local kind | rounds job / local | job kcal per 100 g | local kcal per 100 g | bit equal |", "|---|---|---|---|---|---|---|"]
    for x in res["rows"]:
        L.append(f"| {x['name']} | {x['job_kind']} | {x['local_kind']} | {x['job_rounds']} / {x['local_rounds']} | {x['job_kcal_per_100g']!r} | {x['local_kcal_per_100g']!r} | {x['bit_equal']} |")
    return "\n".join(L) + "\n"


def run_names(a) -> int:
    res = names32(a.cache, a.report, a.cache_new, a.cache_pre)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "a4_ii_new_names.json").write_text(json.dumps(res, indent=1))
    (a.out / "a4_ii_new_names.md").write_text(to_md_names(res))
    print(f"(ii) {res['status']}: {res['names']} names, same kind {res['same_kind']}, same rounds {res['same_rounds']}, bit equal {res['bit_equal']}; without the shim bit equal {res['without_shim_bit_equal']}, same kind {res['without_shim_same_kind']}")
    return 0 if res["status"] == "PASS" else 1


# ------------------------------------------------------------------------------------------------------------------------------ (iii)
def _c_rows(t) -> list:
    """The rows of check (c): scored rows that were found, fragments and extras (eval.namer2_price.check_c's own selection)."""
    return ([("scored", r) for r in t.scored.values() if str(r.get("found")) in ("1", "1.0")] + [("fragment", f) for fs in t.fragments.values() for f in fs]
            + [("extra", e) for es in t.extras.values() for e in es])


def _reprice(P, rows) -> list:
    return [P.price_item(r, r["pred_name"])["kcal"] for _, r in rows]


def _same(x, y) -> bool:
    return (x is None and y is None) or (x is not None and y is not None and float.hex(x) == float.hex(y))


def identity_set(P, name: str, cache, out_dir: Path, committed_dir: Path, B: int | None) -> dict:
    res = P.identity(name, cache, B)
    sub = out_dir / "a4_iii_with_shim"
    P.write_identity(res, sub)
    new = json.loads(json.dumps(res, default=float))
    jp = committed_dir / f"identity_{name}.json"
    old = json.loads(jp.read_text())
    t = P.load_set(name)
    rows = _c_rows(t)
    after = _reprice(P, rows)                                         # with the shim
    with P.without_sum_shim():
        before = _reprice(P, rows)                                    # the builtin sum() of this interpreter, as under A1
    cats = {"equal_before_and_after": 0, "different_from_stored_but_unchanged_by_the_shim": 0, "fixed_by_the_shim": 0, "changed_by_the_shim_still_different": 0, "equal_before_changed_by_the_shim": 0, "rows_without_pred_kcal": 0}
    fixed, bad, stuck = [], [], []
    for (role, r), b, a_ in zip(rows, before, after):
        want = P._f(r.get("pred_kcal"))
        if want is None:
            cats["rows_without_pred_kcal"] += 1
            continue
        key = {"scene": r["scene"], "gid": r["gid"], "role": role, "pred_name": r["pred_name"], "stored": want, "before": b, "after": a_, "provenance": r.get("nutrition_provenance")}
        eq_b, eq_a, same_ba = _same(b, want), _same(a_, want), _same(b, a_)
        if same_ba and eq_a:
            cats["equal_before_and_after"] += 1
        elif same_ba:
            cats["different_from_stored_but_unchanged_by_the_shim"] += 1
            stuck.append(key)
        elif eq_a:
            cats["fixed_by_the_shim"] += 1
            fixed.append(key)
        else:
            cats["changed_by_the_shim_still_different"] += 1
            bad.append(key)
        if eq_b and not eq_a:
            cats["equal_before_changed_by_the_shim"] += 1
    tolerated_old = {(x["scene"], int(x["gid"]), x["role"]) for x in old["c"].get("a1_tolerated", [])}
    fixed_keys = {(x["scene"], int(x["gid"]), x["role"]) for x in fixed}
    c_old, c_new = old["c"], new["c"]
    c_same_fields = {k: c_old.get(k) == c_new.get(k) for k in ("rows_checked", "rows_priced_from_table", "rows_priced_from_fallback", "rows_without_pred_kcal", "rows_without_pred_kcal_but_priced", "carve_plane", "failing_rows")}
    d_keys = [k for k in new["d"] if k != "disagreeing"]
    d_same = {k: old["d"].get(k) == new["d"].get(k) for k in d_keys}
    out = {"set": name, "python": sys.version.split()[0],
           "a": {"status_before": old["a"]["status"], "status_after": new["a"]["status"], "identical_to_the_committed_report": old["a"] == new["a"]},
           "b": {"status_before": old["b"]["status"], "status_after": new["b"]["status"], "identical_to_the_committed_report": old["b"] == new["b"],
                 "median_ci_after": new["b"]["median_ci_mine"], "median_ci_before": old["b"]["median_ci_mine"], "max_abs_plate_diff_after": new["b"]["max_abs_plate_diff"], "max_abs_plate_diff_before": old["b"]["max_abs_plate_diff"]},
           "c": {"status_before": c_old["status"], "status_after": c_new["status"], "rows_checked": c_new["rows_checked"], "rows_priced_from_fallback": c_new["rows_priced_from_fallback"],
                 "fallback_rows_exactly_equal_before": c_old["fallback_rows_exactly_equal"], "fallback_rows_exactly_equal_after": c_new["fallback_rows_exactly_equal"],
                 "a1_tolerated_before": len(c_old.get("a1_tolerated", [])), "a1_tolerated_after": len(c_new.get("a1_tolerated", [])), "failing_before": c_old["failing_rows"], "failing_after": c_new["failing_rows"],
                 "status_strict_equality_after": c_new["status_strict_equality"], "same_other_fields_as_the_committed_report": c_same_fields,
                 "rows_recomputed": len(rows), "categories": cats, "fixed_rows_are_exactly_the_a1_tolerated_rows_of_the_committed_report": fixed_keys == tolerated_old,
                 "fixed_rows": fixed, "changed_still_different": bad, "different_from_stored_unchanged": [dict(x, rel_diff=_rel(x["after"], x["stored"])) for x in stuck if x["after"] is not None]},
           "d": {"status": new["d"]["status"], "counts_identical_to_the_committed_report": all(d_same.values()), "fields_that_differ": [k for k, v in d_same.items() if not v],
                 "comparable": new["d"]["comparable"], "agree": new["d"]["agree"], "disagree": new["d"]["disagree"], "comparable_before": old["d"]["comparable"], "agree_before": old["d"]["agree"], "disagree_before": old["d"]["disagree"]},
           "identity_status_after": new["status"], "missing_names_after": new["missing_names"], "cache_entries_before": old["settings"]["cache_entries"], "cache_entries_after": new["settings"]["cache_entries"],
           "cache_sha256_16_before": old["settings"]["cache_sha256_16"], "cache_sha256_16_after": new["settings"]["cache_sha256_16"], "tables": new["tables"]}
    ok = (out["a"]["identical_to_the_committed_report"] and out["a"]["status_after"] == "PASS" and out["b"]["identical_to_the_committed_report"] and out["b"]["status_after"] == "PASS"
          and out["c"]["status_after"] == "PASS" and out["c"]["a1_tolerated_after"] == 0 and c_new["fallback_rows_exactly_equal"] == c_new["rows_priced_from_fallback"]
          and cats["equal_before_changed_by_the_shim"] == 0 and cats["changed_by_the_shim_still_different"] == 0 and out["c"]["fixed_rows_are_exactly_the_a1_tolerated_rows_of_the_committed_report"]
          and out["identity_status_after"] == "PASS" and all(c_same_fields.values()))                 # (d) is a report, not a gate: its counts are listed
    out["status"] = "PASS" if ok else "FAIL"
    return out


def to_md_identity(res: dict) -> str:
    L = ["# Amendment A4 (iii): the identity checks of docs/NAMER2.md 0.7 re-run with the shim", "",
         f"Made by `pipeline/eval/namer2_a4_evidence.py identity` (CPython {res['python']}, the 3.12 sum shim installed).  Overall: **{res['status']}**.  The reports with the shim are `a4_iii_with_shim/identity_<set>.md`; "
         "the committed reports of A1 (`identity_<set>.json`, made without the shim) are the 'before'.  "
         f"Files (sha256, first 16 hex): tool {res['provenance']['tool_sha256_16']}, `namer2_sum312.py` {res['provenance']['namer2_sum312_sha256_16']}, `namer2_price.py` {res['provenance']['namer2_price_sha256_16']}.", "",
         "| set | (a) | (b) | (c) status | fallback rows equal to the stored value before / after | rows priced from the fallback | A1-tolerated before / after | failing | fixed by the shim | equal before, changed by the shim | changed, still different | (d) report |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in res["sets"].values():
        c, cats = s["c"], s["c"]["categories"]
        L.append(f"| {s['set']} | {s['a']['status_after']}, identical to the committed report: {s['a']['identical_to_the_committed_report']} | {s['b']['status_after']}, identical: {s['b']['identical_to_the_committed_report']} | {c['status_before']} -> {c['status_after']} | "
                 f"{c['fallback_rows_exactly_equal_before']} / {c['fallback_rows_exactly_equal_after']} | {c['rows_priced_from_fallback']} | {c['a1_tolerated_before']} / {c['a1_tolerated_after']} | {c['failing_before']} / {c['failing_after']} | "
                 f"{cats['fixed_by_the_shim']} | {cats['equal_before_changed_by_the_shim']} | {cats['changed_by_the_shim_still_different']} | {s['d']['status']}: comparable {s['d']['comparable_before']} -> {s['d']['comparable']}, agree {s['d']['agree_before']} -> {s['d']['agree']}, disagree {s['d']['disagree_before']} -> {s['d']['disagree']}; counts identical: {s['d']['counts_identical_to_the_committed_report']} |")
    L += [""]
    for s in res["sets"].values():
        c, cats = s["c"], s["c"]["categories"]
        L += [f"## {s['set']}", "",
              f"* every one of the {c['rows_recomputed']} rows of (c) was re-priced under its own name twice, with and without the shim: equal to the stored value before and after {cats['equal_before_and_after']}; "
              f"different from the stored value (table rows within 1e-9) and not changed by the shim {cats['different_from_stored_but_unchanged_by_the_shim']}; fixed by the shim (different before, equal after) {cats['fixed_by_the_shim']}; "
              f"equal before and changed by the shim {cats['equal_before_changed_by_the_shim']}; changed by the shim and still different {cats['changed_by_the_shim_still_different']}; rows without a stored kcal {cats['rows_without_pred_kcal']}",
              f"* the rows the shim fixed are exactly the A1-tolerated rows of the committed report: {c['fixed_rows_are_exactly_the_a1_tolerated_rows_of_the_committed_report']}; other fields of (c) identical to the committed report: {c['same_other_fields_as_the_committed_report']}",
              f"* (b) median [95 % interval] before {s['b']['median_ci_before']} after {s['b']['median_ci_after']}; largest plate difference before {s['b']['max_abs_plate_diff_before']} after {s['b']['max_abs_plate_diff_after']}",
              f"* cache entries before {s['cache_entries_before']} (sha256 {s['cache_sha256_16_before']}) after {s['cache_entries_after']} (sha256 {s['cache_sha256_16_after']}); names without a table row and without a cached answer after: {s['missing_names_after'] or 'none'}", ""]
        for x in c["fixed_rows"]:
            L.append(f"  * fixed: {x['scene']} gid {x['gid']} {x['role']} `{x['pred_name']}`: stored {x['stored']!r}, before {x['before']!r}, after {x['after']!r}")
        L.append("")
    return "\n".join(L)


def run_identity(a) -> int:
    from eval import namer2_price as P
    P.setup_pricing(a.cache)
    res = {"python": sys.version.split()[0], "provenance": _provenance(), "sets": {}}
    for s in a.sets:
        res["sets"][s] = identity_set(P, s, a.cache, a.out, a.committed or a.out, a.B)
        print(f"(iii) {s}: {res['sets'][s]['status']}  fixed {res['sets'][s]['c']['categories']['fixed_by_the_shim']}  equal-before-changed {res['sets'][s]['c']['categories']['equal_before_changed_by_the_shim']}  "
              f"A1-tolerated {res['sets'][s]['c']['a1_tolerated_before']} -> {res['sets'][s]['c']['a1_tolerated_after']}")
    res["status"] = "PASS" if all(v["status"] == "PASS" for v in res["sets"].values()) else "FAIL"
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "a4_iii_before_after.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "a4_iii_before_after.md").write_text(to_md_identity(res))
    return 0 if res["status"] == "PASS" else 1


# ------------------------------------------------------------------------------------------------------------------------------ command line
def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    ps = sub.add_parser("shim")
    ps.add_argument("--py312", type=Path, required=True)
    ps.add_argument("--cache", type=Path, required=True)
    ps.add_argument("--out", type=Path, required=True)
    ps.add_argument("--n", type=int, default=100000)
    ps.add_argument("--seed", type=int, default=20261206)
    pn = sub.add_parser("names32")
    for k in ("cache", "report", "cache-new", "cache-pre", "out"):
        pn.add_argument("--" + k, type=Path, required=True)
    pi = sub.add_parser("identity")
    pi.add_argument("--sets", nargs="+", required=True, choices=["val", "dev", "sealed"])
    pi.add_argument("--cache", type=Path, required=True)
    pi.add_argument("--out", type=Path, required=True)
    pi.add_argument("--committed", type=Path, default=None, help="directory of the committed reports of A1 (default: --out)")
    pi.add_argument("--B", type=int, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "shim":
        return run_shim(a)
    if a.cmd == "names32":
        return run_names(a)
    return run_identity(a)


if __name__ == "__main__":
    sys.exit(main())
