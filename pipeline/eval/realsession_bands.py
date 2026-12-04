"""Decision bands of the real-session claim: primary +-5 %, secondary +-3 % (pre-registration amendment A1, 2026-12-04), and the optional
two-part design (amendment A2, 2026-12-04).

Same rule for both bands (docs/REAL_SESSION_PREREG.md section 3): the whole 95 % cluster-robust t interval of the mean signed volume
error inside the band = CONFIRMED, wholly on one side outside the band = REFUTED, otherwise NOT DECIDED; same interval, same procedure
gate on the calibration object, same minimum number of valid items.  Both verdicts are always printed, in one table, whatever the outcome.

Two parts (A2; `--parts parts.csv` with one `plate_id,part` row per plate of the sheets, part 1 = the registered 12 plates, part 2 = the
optional 12 further plates, appended to the same three sheets as P13-P24, E03, E04, C02):
  * PRIMARY (+-5 %) is decided on the plates of part 1 alone and is final; no +-5 % verdict is ever computed on a set that contains part 2;
  * SECONDARY (+-3 %) is decided ONCE on all plates when part 2 was run (it alone meets the minimum of section 6), on part 1 otherwise; the
    +-3 % result on part 1 is then DESCRIPTIVE ONLY; the procedure check must pass in both parts;
  * the pooled +-3 % result is a pre-registered claim only if the part-2 decision (`REALSESSION-PART2-DECISION: RUN`) was logged in the
    append-only COORDINATION.md above the entry `REALSESSION-PART1-SCORING-STARTS`; otherwise it is labelled POST HOC CONTINUATION;
  * the mean bias of each part and their difference are reported (descriptive), and so is the food coverage over both parts.
Outputs: `tables.json` / `tables.md` = part 1 (the registered analysis; with a two-part section), `tables_all.json` / `tables_all.md` = all plates.
Without `--parts` nothing of this applies and the output is that of A1.

Why this is a separate file: `realsession_score.py`, `realsession_sheet.py` and their tests are listed in the seal of
`results/confirm/sealed/SEAL.json` and must not change until the sealed analyses are done; `realsession_score.py` still has
`PRIMARY_MARGIN_PCT = 3.0` and prints the +-3 % verdict as the primary one, and the sheet validator knows no `part` column.  This module
imports both unchanged, runs the same `score` steps and replaces the P1 verdict by the band verdicts.  To be applied after the sealed
analyses: set `PRIMARY_MARGIN_PCT = 5.0` in `realsession_score.py`, add the `part` column to the plates sheet (`PLATE_COLUMNS`,
`validate_plates`, `plates_template.csv`), fold `apply_bands` / `bands_section` / the two-part functions into `tables` / `write_markdown`,
retire this file and `--parts`.

    cd pipeline
    python3 -m eval.realsession_bands score --items ... --scans ... --plates ... --scans-root ... --results ... --out ../results/realsession/session1
    python3 -m eval.realsession_bands score ... --parts ../data/real_session/parts.csv --coordination /home/nate/Thesis/COORDINATION.md      # two parts
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

from eval import realsession_score as RS
from eval import realsession_sheet as sheet

PRIMARY_BAND_PCT = 5.0              # the registered primary claim: "average volume bias within +-5 %"
SECONDARY_BAND_PCT = 3.0            # pre-registered SECONDARY claim: "within +-3 %", reported whatever the outcome

# ---- amendment A2: two-part design
DEFAULT_COORDINATION = Path("/home/nate/Thesis/COORDINATION.md")
MARK_DECISION = "REALSESSION-PART2-DECISION:"          # heading line of the decision entry: "... REALSESSION-PART2-DECISION: RUN" or "... NO"
MARK_SCORING = "REALSESSION-PART1-SCORING-STARTS"      # heading line of the entry written before the first pipeline run / scoring on a part-1 scan
MIN_FOODS_PER_PART = 8                                 # docs/REAL_SESSION.md section 1 (A1), for each part
MIN_FOODS_BOTH_PARTS = 12                              # A2: distinct foods over both parts, i.e. at least 4 foods in part 2 that part 1 does not have
SHAPES = ("round", "pile", "thin", "undercut")
LABEL_POST_HOC = "POST HOC CONTINUATION"
LABEL_DESCRIPTIVE = "DESCRIPTIVE ONLY"


def band_verdict(p1: dict, band: float) -> str:
    """Verdict on the claim 'within +-band %' from the P1 block of `realsession_score.tables`: the rule of `verdict_within`, plus the
    procedure gate (a failed gate turns CONFIRMED into NOT CONFIRMABLE), exactly as `tables` applies it for its own margin."""
    v = RS.verdict_within(p1["ci"], band)
    if p1.get("procedure_gate") == "FAIL" and v.startswith("CONFIRMED"):
        v = ("NOT CONFIRMABLE: the interval is inside the band but the displacement procedure check on the calibration object failed (" + v + ")")
    return v


def apply_bands(T: dict, primary: float = PRIMARY_BAND_PCT, secondary: float = SECONDARY_BAND_PCT) -> dict:
    """Rewrite T['P1'] in place: `verdict` / `margin_pct` become the PRIMARY band's, `verdict_secondary` the secondary band's, `bands` lists both."""
    if not (0 < secondary < primary):
        raise ValueError(f"need 0 < secondary band < primary band, got {secondary} and {primary}")
    p1 = T["P1"]
    ci = p1["ci"]
    p1["bands"] = [{"role": role, "band_pct": b, "verdict": band_verdict(p1, b), "ci_lo": ci["lo"], "ci_hi": ci["hi"]}
                   for role, b in (("PRIMARY", primary), ("SECONDARY", secondary))]
    p1["margin_pct"] = primary
    p1["verdict"] = p1["bands"][0]["verdict"]
    p1["verdict_secondary"] = p1["bands"][1]["verdict"]
    return T


def bands_section(T: dict) -> str:
    p1 = T["P1"]
    note = "" if p1["primary_claim_allowed"] else "  Below the minimum number of valid items: neither is the pre-registered claim, no verdict stands."
    L = ["### P1 by claim band (amendment A1: one interval, two bands, the same rule)", "",
         f"95 % decision interval (cluster-robust t): **{RS.fmt_ci(p1['ci'])} %**; procedure check: {p1['procedure_gate']}.{note}", "",
         "| role | claim | verdict |", "|---|---|---|"]
    for b in p1["bands"]:
        L.append(f"| {b['role']} | mean signed volume bias within +-{b['band_pct']:g} % | {b['verdict']} |")
    return "\n".join(L) + "\n\n"


def write_markdown(T: dict, session: dict, label: str) -> str:
    """`realsession_score.write_markdown` with the primary band in its P1 sentence and the two-band table after it."""
    marker = "## P2. PRIMARY"
    old = RS.PRIMARY_MARGIN_PCT
    RS.PRIMARY_MARGIN_PCT = T["P1"]["margin_pct"]
    try:
        md = RS.write_markdown(T, session, label)
    finally:
        RS.PRIMARY_MARGIN_PCT = old
    assert md.count(marker) == 1, "realsession_score.write_markdown layout changed: re-check the insertion point"
    return md.replace(marker, bands_section(T) + marker, 1)


# ----------------------------------------------------------------------------------------------------------------------------
# Amendment A2: two parts (part 1 = the registered 12 plates, part 2 = optional 12 further plates)
# ----------------------------------------------------------------------------------------------------------------------------

def read_parts(path: str | Path, plate_ids) -> dict[str, int]:
    """`parts.csv` (columns plate_id, part; part 1 or 2): the part of every plate of the sheets.  A plate of the sheets without a label is an
    error; a label for a plate that is not in the sheets is ignored (the template lists the plates of both parts).  ValueError lists every problem."""
    errs: list[str] = []
    out: dict[str, int] = {}
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        rdr = csv.DictReader(f)
        head = [h.strip() for h in (rdr.fieldnames or [])]
        if "plate_id" not in head or "part" not in head:
            raise ValueError(f"header must have the columns plate_id and part (got {head})")
        for n, r in enumerate(rdr, 2):
            pid, part = (r.get("plate_id") or "").strip().upper(), (r.get("part") or "").strip()
            if not pid:
                continue
            if part not in ("1", "2"):
                errs.append(f"line {n}: the part of {pid} must be 1 or 2, got '{part}'")
            elif pid in out:
                errs.append(f"line {n}: plate {pid} is listed twice")
            else:
                out[pid] = int(part)
    ids = set(plate_ids)
    if ids - set(out):
        errs.append(f"no part for plate(s) {sorted(ids - set(out))}")
    if errs:
        raise ValueError("; ".join(errs))
    return {p: k for p, k in out.items() if p in ids}


def subset_session(session: dict, plates: set[str]) -> dict:
    """The validated session restricted to some plates (summary counts recomputed; errors and warnings are kept as they are)."""
    items = [i for i in session["items"] if i["plate_id"] in plates]
    scans = [s for s in session["scans"] if s["plate_id"] in plates]
    pairs = [p for p in session["pairs"] if p["plate_id"] in plates]
    food = [i for i in items if i["kind"] == "food"]
    summary = dict(session["summary"], items=len(items), food_items=len(food), valid_volume_food_items=sum(1 for i in food if i["valid_volume"]),
                   valid_mass_food_items=sum(1 for i in food if i["valid_mass"]), scans=len(scans), valid_scans=sum(1 for s in scans if s["valid"]),
                   pairs=len(pairs), plate_kinds={p: k for p, k in session["summary"]["plate_kinds"].items() if p in plates})
    return {**session, "items": items, "scans": scans, "pairs": pairs, "plates": [p for p in session["plates"] if p["plate_id"] in plates],
            "summary": summary}


def procedure_gate(session: dict) -> str:
    """The gate of `realsession_score.tables` (calibration object: displacement vs geometry within LIMITS), for any subset of the session."""
    checks = [i["calibration_check_pct"] for i in session["items"] if i["kind"] == "calibration" and i["calibration_check_pct"] is not None]
    return "NOT RUN" if not checks else ("PASS" if all(abs(c) <= sheet.LIMITS["calibration_check_pct"] for c in checks) else "FAIL")


def pooled_gate(gates: list[str]) -> str:
    """The pooled claim needs the check to have passed in BOTH parts: any FAIL fails it; a part without a check leaves it NOT RUN (said, not blocking, as in A1)."""
    return "FAIL" if "FAIL" in gates else ("PASS" if gates and all(g == "PASS" for g in gates) else "NOT RUN")


def decision_state(path: str | Path) -> dict:
    """What the append-only log says about the part-2 decision.  Only heading lines (starting with '## ') count and only their ORDER in the
    file is used (an append-only log is in time order; no clock or zone is parsed): the decision is the last `REALSESSION-PART2-DECISION: RUN|NO`
    heading above the first `REALSESSION-PART1-SCORING-STARTS` heading; decisions below it are late and ignored."""
    p = Path(path)
    st = {"log": str(p), "log_found": p.is_file(), "decision": None, "decision_line": None, "scoring_start_line": None, "late_decisions": []}
    if not st["log_found"]:
        return st
    heads = [(n, ln) for n, ln in enumerate(p.read_text(errors="replace").splitlines(), 1) if ln.startswith("## ")]
    st["scoring_start_line"] = next((n for n, ln in heads if MARK_SCORING in ln), None)
    dec = [(n, m.group(1)) for n, ln in heads for m in [re.search(re.escape(MARK_DECISION) + r"\s*(RUN|NO)\b", ln)] if m]
    start = st["scoring_start_line"]
    st["late_decisions"] = [{"line": n, "decision": d} for n, d in dec if start is not None and n > start]
    before = [(n, d) for n, d in dec if start is None or n < start]
    if before:
        st["decision_line"], st["decision"] = before[-1]
    return st


def part_plan(session: dict, parts: dict[str, int], state: dict) -> dict:
    """Which plates decide which claim, from the sheets and the log only (never from a pipeline result)."""
    p2 = {p for p, k in parts.items() if k == 2}
    s2 = subset_session(session, p2)
    plates2 = {i["plate_id"] for i in s2["items"] if i["kind"] == "food" and i["valid_volume"]}
    n2 = s2["summary"]["valid_volume_food_items"]
    present = any(i["kind"] == "food" for i in s2["items"])
    complete = present and n2 >= RS.MIN_VALID_ITEMS and len(plates2) >= RS.MIN_PLATES
    plan = {"part2_present": present, "part2_valid_items": n2, "part2_plates_with_valid_items": len(plates2), "part2_complete": complete,
            "food_plates": {str(k): len({i["plate_id"] for i in session["items"] if i["kind"] == "food" and parts.get(i["plate_id"]) == k}) for k in (1, 2)},
            "secondary_basis": "all plates" if complete else "part 1", "registered": None, "why_not_registered": None, "note": None, "decision": state}
    if present and not complete:
        plan["note"] = (f"part 2 is below the minimum of section 6 ({n2} valid items on {len(plates2)} plates, needs {RS.MIN_VALID_ITEMS} on {RS.MIN_PLATES}): "
                        "its plates are descriptive and the +-3 % claim stays on part 1 (A1)")
    elif not present:
        plan["note"] = "part 2 not run: the +-3 % claim is the secondary claim of A1, on part 1" + (
            " (part 2 was planned: a RUN decision is logged, not carried out)" if state.get("decision") == "RUN" else "")
    if complete:
        if not state["log_found"]:
            why = f"the decision log was not found ({state['log']})"
        elif state["scoring_start_line"] is None:
            why = f"no {MARK_SCORING} entry in the log, so the order of the decision and the first scoring cannot be verified"
        elif state["decision"] is None:
            why = ("the part-2 decision was logged only after scoring started" if state["late_decisions"]
                   else "no part-2 decision entry above the scoring-start entry")
        elif state["decision"] != "RUN":
            why = "the decision logged before scoring was NO, part 2 was run anyway"
        else:
            why = None
        plan["registered"], plan["why_not_registered"] = why is None, why
    return plan


def foods_check(session: dict, parts: dict[str, int]) -> dict:
    """Distinct foods (normalised names) and shape classes per part, against the minimum of A2: 8 per part, 12 over both parts, four shape classes per part."""
    names: dict[int, set] = {1: set(), 2: set()}
    shapes: dict[int, set] = {1: set(), 2: set()}
    for it in session["items"]:
        k = parts.get(it["plate_id"])
        if it["kind"] == "food" and k in names and it["food_name"]:
            names[k].add(sheet.norm_name(it["food_name"]))
            shapes[k].add(it["shape_class"])
    missing = {str(k): [s for s in SHAPES if s not in shapes[k]] for k in (1, 2)}
    both = names[1] | names[2]
    ok = (min(len(names[1]), len(names[2])) >= MIN_FOODS_PER_PART and len(both) >= MIN_FOODS_BOTH_PARTS and not any(missing.values()))
    return {"foods_part1": len(names[1]), "foods_part2": len(names[2]), "foods_both_parts": len(both), "new_in_part2": len(names[2] - names[1]),
            "missing_shape_classes": missing, "minimum_per_part": MIN_FOODS_PER_PART, "minimum_both_parts": MIN_FOODS_BOTH_PARTS, "ok": ok}


def part_difference(rows: list[dict], parts: dict[str, int]) -> dict:
    """Mean item-level signed volume error of each part (cluster-robust t, plates as clusters) and part 1 minus part 2 with a Welch-type interval.
    DESCRIPTIVE: no verdict; a difference mixes the day (light, table, setup, operator), the foods and chance."""
    from scipy import stats
    g = RS.item_level(rows, "guided", "err_vol_pct")
    out: dict = {}
    for k in (1, 2):
        ids = sorted(i for i in g if parts.get(g[i]["plate"]) == k)
        out[f"part{k}"] = RS.cluster_t([g[i]["e"] for i in ids], [g[i]["plate"] for i in ids])
    a, b = out["part1"], out["part2"]
    d: dict = {"est": None, "lo": None, "hi": None, "df": None}
    if a["est"] is not None and b["est"] is not None:
        d["est"] = a["est"] - b["est"]
        if a["lo"] is not None and b["lo"] is not None:
            ga, gb = a["n_clusters"], b["n_clusters"]
            sa = (a["hi"] - a["lo"]) / (2 * stats.t.ppf(0.975, ga - 1))
            sb = (b["hi"] - b["lo"]) / (2 * stats.t.ppf(0.975, gb - 1))
            se = math.hypot(sa, sb)
            if se > 0:
                d["df"] = se ** 4 / (sa ** 4 / (ga - 1) + sb ** 4 / (gb - 1))
                q = float(stats.t.ppf(0.975, d["df"]))
                d["lo"], d["hi"] = d["est"] - q * se, d["est"] + q * se
            else:
                d["lo"] = d["hi"] = d["est"]
    out["part1_minus_part2"] = d
    return out


def two_part_analysis(session: dict, rows: list[dict], parts: dict[str, int], boot: int, seed: int, meta: dict, primary: float, secondary: float,
                      state: dict) -> tuple[dict, dict | None, dict]:
    """(tables of part 1 = the registered analysis, tables of all plates or None, plan).  The primary band is computed on part 1 only."""
    plan = part_plan(session, parts, state)
    plates1 = {p for p, k in parts.items() if k == 1}
    s1, r1 = subset_session(session, plates1), [r for r in rows if r["plate_id"] in plates1]
    T1 = RS.tables(s1, r1, boot, seed, meta)
    apply_bands(T1, primary, secondary)
    T1["two_part"] = {"parts": parts, "plan": plan}
    T_all = None
    if plan["part2_present"]:
        T1["two_part"]["part_difference"] = part_difference(rows, parts)
        T1["two_part"]["foods"] = foods_check(session, parts)
    if plan["secondary_basis"] == "all plates":
        T_all = RS.tables(session, rows, boot, seed, meta)
        gates = {"part1": T1["P1"]["procedure_gate"], "part2": procedure_gate(subset_session(session, {p for p, k in parts.items() if k == 2}))}
        p1a = T_all["P1"]
        p1a["procedure_gate"] = pooled_gate(list(gates.values()))
        raw = band_verdict(p1a, secondary)
        text = raw if plan["registered"] else f"{LABEL_POST_HOC} (not a pre-registered claim: {plan['why_not_registered']}): {raw}"
        status = ("pre-registered: the RUN decision was logged before the first part-1 scoring" if plan["registered"]
                  else f"{LABEL_POST_HOC}: {plan['why_not_registered']}")
        p1a.update(margin_pct=secondary, verdict=text, verdict_secondary=text, procedure_gate_by_part=gates, registered=plan["registered"],
                   bands=[{"role": "SECONDARY, all plates (decided once)", "band_pct": secondary, "verdict": text, "ci_lo": p1a["ci"]["lo"],
                           "ci_hi": p1a["ci"]["hi"], "registered": plan["registered"], "status": status}])
        # the +-3 % result on part 1 is now descriptive; the +-5 % verdict of part 1 is final and is not touched
        b = T1["P1"]["bands"][1]
        b["role"] = "SECONDARY on part 1 (" + LABEL_DESCRIPTIVE + ")"
        b["verdict"] = T1["P1"]["verdict_secondary"] = f"{LABEL_DESCRIPTIVE} (the +-{secondary:g} % claim is decided once, on all plates; see below): {b['verdict']}"
        T1["two_part"]["secondary_pooled"] = {"ci": p1a["ci"], "gate_by_part": gates, "gate": p1a["procedure_gate"], "verdict": text, "registered": plan["registered"],
                                             "n_items": p1a["n_items"], "n_plates": p1a["n_plates"]}
        T_all["two_part"] = T1["two_part"]
    return T1, T_all, plan


def two_part_section(T1: dict, T_all: dict | None, plan: dict) -> str:
    """Markdown block appended to tables.md / tables_all.md in two-part mode."""
    tp, p1 = T1["two_part"], T1["P1"]
    st = plan["decision"]
    L = ["## Two-part design (amendment A2)", "",
         f"Food plates by part: part 1 = {plan['food_plates']['1']}, part 2 = {plan['food_plates']['2']}; "
         f"part 2 present: {'yes' if plan['part2_present'] else 'no'}; part 2 meets the minimum of section 6 on its own: {'yes' if plan['part2_complete'] else 'no'} "
         f"({plan['part2_valid_items']} valid items on {plan['part2_plates_with_valid_items']} plates).",
         f"Decision log `{st['log']}`: " + ("not found" if not st["log_found"] else
             f"decision {st['decision'] or 'none above the scoring-start entry'}" + (f" (line {st['decision_line']})" if st["decision_line"] else "")
             + f", scoring-start entry {'at line ' + str(st['scoring_start_line']) if st['scoring_start_line'] else 'MISSING'}"
             + (f", late decision entries ignored: {st['late_decisions']}" if st["late_decisions"] else "")) + ".", ""]
    if plan["note"]:
        L += [plan["note"] + ".", ""]
    L += ["| claim | plates | verdict | status |", "|---|---|---|---|",
          f"| PRIMARY: mean signed volume bias within +-{p1['bands'][0]['band_pct']:g} % | part 1 | {p1['bands'][0]['verdict']} | "
          "FINAL: decided on part 1 alone, never re-tested |"]
    if T_all is not None:
        b = T_all["P1"]["bands"][0]
        L += [f"| SECONDARY: within +-{b['band_pct']:g} % | all plates ({T_all['P1']['n_plates']} plates, {T_all['P1']['n_items']} items) | {b['verdict']} | {b['status']} |",
              f"| SECONDARY, part 1 alone | part 1 | {p1['bands'][1]['verdict']} | {LABEL_DESCRIPTIVE} |"]
    else:
        L += [f"| SECONDARY: within +-{p1['bands'][1]['band_pct']:g} % | part 1 | {p1['bands'][1]['verdict']} | secondary claim of A1 |"]
    L += [""]
    if T_all is not None:
        sp = tp["secondary_pooled"]
        L += [f"Pooled 95 % interval (cluster-robust t, {sp['n_plates']} plates): **{RS.fmt_ci(sp['ci'])} %**; procedure check by part: {sp['gate_by_part']} -> {sp['gate']}.", ""]
    if "part_difference" in tp:
        d = tp["part_difference"]
        f = lambda c: RS.fmt_ci(c)                                                          # noqa: E731
        dd = d["part1_minus_part2"]
        L += ["### Part effect (descriptive, no verdict)", "",
              "| | items | plates | mean signed volume error, % [95 % CI] |", "|---|---|---|---|",
              f"| part 1 | {d['part1']['n']} | {d['part1']['n_clusters']} | {f(d['part1'])} |", f"| part 2 | {d['part2']['n']} | {d['part2']['n_clusters']} | {f(d['part2'])} |",
              f"| part 1 minus part 2 | | | {'n/a' if dd['est'] is None else format(dd['est'], '+.1f')}" + (
                  "" if dd["lo"] is None else f" [{dd['lo']:+.1f}, {dd['hi']:+.1f}] (Welch-type, df {dd['df'] if dd['df'] is None else round(dd['df'], 1)})") + " |", "",
              "A difference mixes the day (light, table, setup, operator), the foods and chance; it changes no verdict.", ""]
        fd = tp["foods"]
        L += ["### Food coverage (minimum of A2: 8 foods and the four shape classes in each part, 12 foods over both)", "",
              f"Distinct foods: part 1 {fd['foods_part1']}, part 2 {fd['foods_part2']} ({fd['new_in_part2']} not in part 1), both parts {fd['foods_both_parts']}; "
              f"shape classes missing: part 1 {fd['missing_shape_classes']['1'] or 'none'}, part 2 {fd['missing_shape_classes']['2'] or 'none'} -> "
              f"**{'meets the minimum' if fd['ok'] else 'BELOW THE FOOD MINIMUM (a labelled deviation, no exclusion)'}**.", ""]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score", help="realsession_score score, with the P1 verdict on the primary and the secondary band")
    s.add_argument("--items", type=Path, required=True)
    s.add_argument("--scans", type=Path, required=True)
    s.add_argument("--plates", type=Path)
    s.add_argument("--scans-root", type=Path)
    s.add_argument("--results", type=Path, required=True, help="runner results (see realsession_score.read_runner_results)")
    s.add_argument("--tag", default="base")
    s.add_argument("--arm-guided")
    s.add_argument("--arm-free")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--label", default="")
    s.add_argument("--match", default="auto", choices=["auto", "name", "hybrid", "assign"])
    s.add_argument("--boot", type=int, default=RS.BOOT_B)
    s.add_argument("--seed", type=int, default=RS.BOOT_SEED)
    s.add_argument("--compare-realcheck", type=Path, help="results/realcheck/tables.json: check S0 against T2")
    s.add_argument("--primary-band", type=float, default=PRIMARY_BAND_PCT, help="primary claim band, %% (registered: 5)")
    s.add_argument("--secondary-band", type=float, default=SECONDARY_BAND_PCT, help="secondary claim band, %% (registered: 3)")
    s.add_argument("--parts", type=Path, help="CSV plate_id,part (1 or 2) for every plate of the sheets: the two-part design of amendment A2 (without it: one part, as A1)")
    s.add_argument("--coordination", type=Path, default=DEFAULT_COORDINATION, help="append-only log with the part-2 decision entry (A2)")
    a = ap.parse_args(argv)
    session = sheet.validate_session(a.items, a.scans, a.plates, a.scans_root)
    if session["errors"]:
        print(f"{len(session['errors'])} sheet errors: run `python -m eval.realsession_sheet validate` and fix them first", file=sys.stderr)
        for i in session["errors"][:10]:
            print(f"  {i['where']} / {i['field']}: {i['msg']}", file=sys.stderr)
        return 2
    parts = None
    if a.parts:
        try:
            parts = read_parts(a.parts, session["summary"]["plate_kinds"])
        except ValueError as e:
            print(f"parts file {a.parts}: {e}", file=sys.stderr)
            return 2
    results = RS.read_session_results(a.results, session, tag=a.tag, arm_guided=a.arm_guided, arm_free=a.arm_free)
    names_given = all(v.get("names_given", True) for v in results.values()) if results else True
    how = a.match if a.match != "auto" else ("name" if names_given else "hybrid")
    rows = RS.build_rows(session, results, how)
    meta = {"names_given": names_given, "match": how}
    label = a.label or str(a.results)
    T_all, plan = None, None
    if parts is None:
        T = RS.tables(session, rows, a.boot, a.seed, meta)
        apply_bands(T, a.primary_band, a.secondary_band)
    else:
        T, T_all, plan = two_part_analysis(session, rows, parts, a.boot, a.seed, meta, a.primary_band, a.secondary_band, decision_state(a.coordination))
    if a.compare_realcheck:
        T["compare_realcheck_T2"] = RS.compare_with_realcheck_t2(rows, a.compare_realcheck)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "tables.json").write_text(json.dumps(T, indent=1, default=str))
    md = write_markdown(T, subset_session(session, {p for p, k in parts.items() if k == 1}) if parts else session, label)
    if parts is not None:
        md += "\n" + two_part_section(T, T_all, plan)
    if a.compare_realcheck:
        c = T["compare_realcheck_T2"]
        md += (f"\n## Check against docs/REAL_CHECK.md table T2\n\n{c['n_compared']} of {c['n_in_t2']} scan-item rows compared (volume and mass, learned correction OFF and ON): "
               f"**{'MATCH' if c['match'] else 'MISMATCH ' + str(c['mismatches'])}**.\n")
    (a.out / "tables.md").write_text(md)
    if T_all is not None:
        (a.out / "tables_all.json").write_text(json.dumps(T_all, indent=1, default=str))
        md_all = write_markdown(T_all, session, label + ", all plates")
        md_all = (md_all.replace("\n", "\n\n> **All plates of both parts: this file decides the SECONDARY claim only (the PRIMARY claim is decided on part 1 alone, "
                                 "tables.md); every other number here is descriptive.**\n", 1)
                  .replace("## P1. PRIMARY:", "## P1 on all plates (the PRIMARY claim is not decided here):").replace("## P2. PRIMARY:", "## P2 on all plates (descriptive):"))
        (a.out / "tables_all.md").write_text(md_all + "\n" + two_part_section(T, T_all, plan))
    print(md[:1800])
    return 0


if __name__ == "__main__":
    sys.exit(main())
