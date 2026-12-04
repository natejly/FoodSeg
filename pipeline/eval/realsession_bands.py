"""Decision bands of the real-session claim: primary +-5 %, secondary +-3 % (pre-registration amendment A1, 2026-12-04).

Same rule for both bands (docs/REAL_SESSION_PREREG.md section 3): the whole 95 % cluster-robust t interval of the mean signed volume
error inside the band = CONFIRMED, wholly on one side outside the band = REFUTED, otherwise NOT DECIDED; same interval, same procedure
gate on the calibration object, same minimum number of valid items.  Both verdicts are always printed, in one table, whatever the outcome.

Why this is a separate file: `realsession_score.py` and `tests/test_realsession_score.py` are listed in the seal of
`results/confirm/sealed/SEAL.json` and must not change until the sealed analyses are done; that file still has
`PRIMARY_MARGIN_PCT = 3.0` and prints the +-3 % verdict as the primary one.  This module imports it unchanged, runs the same `score`
steps and replaces its P1 verdict by the two band verdicts.  To be applied after the sealed analyses (amendment A1): set
`PRIMARY_MARGIN_PCT = 5.0` in `realsession_score.py`, fold `apply_bands` / `bands_section` into `tables` / `write_markdown`, retire this file.

    cd pipeline
    python3 -m eval.realsession_bands score --items ... --scans ... --plates ... --scans-root ... --results ... --out ../results/realsession/session1
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from eval import realsession_score as RS
from eval import realsession_sheet as sheet

PRIMARY_BAND_PCT = 5.0              # the registered primary claim: "average volume bias within +-5 %"
SECONDARY_BAND_PCT = 3.0            # pre-registered SECONDARY claim: "within +-3 %", reported whatever the outcome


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
    a = ap.parse_args(argv)
    session = sheet.validate_session(a.items, a.scans, a.plates, a.scans_root)
    if session["errors"]:
        print(f"{len(session['errors'])} sheet errors: run `python -m eval.realsession_sheet validate` and fix them first", file=sys.stderr)
        for i in session["errors"][:10]:
            print(f"  {i['where']} / {i['field']}: {i['msg']}", file=sys.stderr)
        return 2
    results = RS.read_session_results(a.results, session, tag=a.tag, arm_guided=a.arm_guided, arm_free=a.arm_free)
    names_given = all(v.get("names_given", True) for v in results.values()) if results else True
    how = a.match if a.match != "auto" else ("name" if names_given else "hybrid")
    rows = RS.build_rows(session, results, how)
    T = RS.tables(session, rows, a.boot, a.seed, {"names_given": names_given, "match": how})
    apply_bands(T, a.primary_band, a.secondary_band)
    if a.compare_realcheck:
        T["compare_realcheck_T2"] = RS.compare_with_realcheck_t2(rows, a.compare_realcheck)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "tables.json").write_text(json.dumps(T, indent=1, default=str))
    md = write_markdown(T, session, a.label or str(a.results))
    if a.compare_realcheck:
        c = T["compare_realcheck_T2"]
        md += (f"\n## Check against docs/REAL_CHECK.md table T2\n\n{c['n_compared']} of {c['n_in_t2']} scan-item rows compared (volume and mass, learned correction OFF and ON): "
               f"**{'MATCH' if c['match'] else 'MISMATCH ' + str(c['mismatches'])}**.\n")
    (a.out / "tables.md").write_text(md)
    print(md[:1800])
    return 0


if __name__ == "__main__":
    sys.exit(main())
