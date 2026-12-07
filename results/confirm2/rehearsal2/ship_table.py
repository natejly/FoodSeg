#!/usr/bin/env python3
"""Rehearsal 2, milestone 2, case k at FUNCTION LEVEL (no program changed): the ship table of 7.4 (four rows, the component rule, the tie, the blockers) and the capture recommendation of 7.4,
for a grid of made-up inputs, with an oracle written here from the text (not from either program), against BOTH programs' own functions:
  eval.c2_arms.ship_decision(h1_label, flags, hyp, medians, d6t)  (+ its recommend_captures)   and   tools.c2_recompute.ship_decision(h1, flags, ha1, ha2, ha3, point_c1, point_c2) + capture_recommendation(...).
Grid: H1 {SUPPORTED, NOT SUPPORTED, INCONCLUSIVE, NOT TESTED} x flags of T2(C1) (none; each of F1..F5 raised; each not evaluated; F5 not applicable) x HA3 {SUPPORTED, NOT TESTED, NOT SHOWN, REVERSED, NOT SUPPORTED}
x flags of C1 (none, F1 raised, F2 not evaluated, F5 raised: must not block) x flags of C2 (same) x HA1 x HA2 {SUPPORTED, NOT SHOWN} x medians (C1 < C2, C2 < C1, tie).
Output: planted/ship_table_result.json (counts and the first examples of every disagreement); one summary line per check on stdout."""
import sys, re, json, itertools, subprocess
from pathlib import Path
WT = Path("/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes"); W = Path("/home/nate/data/foodseg_main/confirm2/rehearsal2")
sys.path[:0] = [str(WT / "pipeline"), str(WT / "pipeline/tools"), str(WT)]
from eval import c2_arms as CA        # noqa: E402
import c2_recompute as CR             # noqa: E402

FL = ("F1", "F2", "F3", "F4", "F5")
def git(*a): return subprocess.run(["git", "-C", str(WT), *a], capture_output=True, text=True).stdout.strip()
PROG = {f: dict(commit=git("log", "-1", "--format=%h", "--", f), dirty=git("status", "--short", "--", f)) for f in ("pipeline/eval/c2_arms.py", "pipeline/tools/c2_recompute.py")}

def state(kind, f=None):
    d = {x: "ok" for x in FL}
    if kind == "raised": d[f] = "raised"
    if kind == "ne": d[f] = "not_evaluated"
    if kind == "na": d["F5"] = "not_applicable"
    return d
T2_STATES = [("none", None)] + [("raised", f) for f in FL] + [("ne", f) for f in FL] + [("na", None)]
C_STATES = [("none", None), ("raised", "F1"), ("ne", "F2"), ("raised", "F5")]
BAD = ("raised", "not_evaluated")                 # 7.4: a flag that cannot be evaluated counts as raised

def oracle(h1, t2, ha3, c1, c2, ha1, ha2, m1, m2):
    """7.4, from the text: the table of four rows and the component rule."""
    if h1 == "NOT TESTED": return "not decided", None, None
    blockers = [f for f in FL if t2[f] in BAD] + (["HA3"] if ha3 == "REVERSED" else [])
    if h1 == "SUPPORTED" and not blockers: return "FROZEN-2", 0, None
    a1 = ha1 == "SUPPORTED" and not any(c1[f] in BAD for f in FL[:4])
    a2 = ha2 == "SUPPORTED" and not any(c2[f] in BAD for f in FL[:4])
    nbl = len(blockers) if h1 == "SUPPORTED" else 1
    if a1 and a2: return ("C2" if m2 < m1 else "C1"), nbl, (a1, a2)         # exact tie: C1
    return ("C1" if a1 else "C2" if a2 else "FROZEN-1"), nbl, (a1, a2)

def flags_S(t2, c1, c2):
    out = {}
    for arm, st in (("T2_C1", t2), ("C1", c1), ("C2", c2)):
        d = {i: {"evaluated": st[f] != "not_evaluated", "holds": st[f] == "raised"} for i, f in enumerate(FL, 1)}
        d["flagged"] = [i for i, f in enumerate(FL, 1) if st[f] in BAD]
        out[arm] = d
    return out

def run_ship():
    n = 0; bad = {"S_vs_oracle": [], "R_vs_oracle": [], "S_vs_R": [], "S_blockers": [], "R_blockers": [], "S_admitted": [], "R_admitted": []}; cnt = {k: 0 for k in bad}; rows = {1: 0, 2: 0, 3: 0, 4: 0}
    for h1, (k2, f2), ha3, (kc1, fc1), (kc2, fc2), ha1, ha2, (m1, m2) in itertools.product(
            ("SUPPORTED", "NOT SUPPORTED", "INCONCLUSIVE", "NOT TESTED"), T2_STATES, ("SUPPORTED", "NOT TESTED", "NOT SHOWN", "REVERSED", "NOT SUPPORTED"), C_STATES, C_STATES,
            ("SUPPORTED", "NOT SHOWN"), ("SUPPORTED", "NOT SHOWN"), ((10.0, 12.0), (12.0, 10.0), (11.0, 11.0))):
        t2, c1, c2 = state(k2, f2), state(kc1, fc1), state(kc2, fc2)
        want, nbl, adm = oracle(h1, t2, ha3, c1, c2, ha1, ha2, m1, m2)
        rec = CA.ship_decision(h1, flags_S(t2, c1, c2), {"HA1": {"label": ha1}, "HA2": {"label": ha2}, "HA3": {"label": ha3}, "HA5": {"label": "NOT TESTED"}, "R6": {"label": "NOT TESTED"}}, {"C1": m1, "C2": m2}, None)
        out = CR.ship_decision(h1, {"T2C1": t2, "C1": c1, "C2": c2}, ha1, ha2, ha3, m1, m2)
        s_dec, r_dec = re.sub(r"^chain with ", "", str(rec["ships"])), out["decision"]
        n += 1; rows[rec.get("table_row", 0)] = rows.get(rec.get("table_row", 0), 0) + 1
        key = (h1, k2, f2, ha3, kc1, fc1, kc2, fc2, ha1, ha2, m1, m2)
        def note(kind, extra):
            cnt[kind] += 1
            if len(bad[kind]) < 4: bad[kind].append({"input": key, **extra})
        if s_dec != want: note("S_vs_oracle", {"S": s_dec, "oracle": want})
        if r_dec != want: note("R_vs_oracle", {"R": r_dec, "oracle": want})
        if s_dec != r_dec: note("S_vs_R", {"S": s_dec, "R": r_dec})
        if nbl is not None:
            if len(rec.get("blocked_by", [])) != nbl: note("S_blockers", {"S": rec.get("blocked_by"), "expected_n": nbl})
            if len(out["blocked_by"]) != nbl: note("R_blockers", {"R": out["blocked_by"], "expected_n": nbl})
        elif h1 == "NOT TESTED":
            if len(rec.get("blocked_by", [])) != 1: note("S_blockers", {"S": rec.get("blocked_by"), "note": "H1 NOT TESTED"})
        if adm is not None:
            if tuple(bool(rec.get("admitted", {}).get(a)) for a in ("C1", "C2")) != adm: note("S_admitted", {"S": rec.get("admitted"), "oracle": adm})
            if (out["admitted_C1"], out["admitted_C2"]) != adm: note("R_admitted", {"R": (out["admitted_C1"], out["admitted_C2"]), "oracle": adm})
    return n, cnt, bad, rows

def run_capture():
    """7.4: recommended iff (HA5 SUPPORTED and FROZEN-2 ships) or (R6 SUPPORTED and (FROZEN-1 ships or H1 NOT TESTED)), and the interval of D6t of the arm that ships (T2(C1); R0) does not lie wholly above 0; C1 and C2: never.
    D6t not available (None): the text does not say; recorded apart."""
    n = 0; cnt = {"S_vs_oracle": 0, "R_vs_oracle": 0, "S_vs_R": 0, "none_cases": 0}; bad = {k: [] for k in cnt}
    for dec, ha5, r6, lo1, lo0 in itertools.product(("FROZEN-2", "FROZEN-1", "C1", "C2", "not decided"), ("SUPPORTED", "NOT SHOWN", "NOT TESTED"), ("SUPPORTED", "NOT SHOWN", "NOT TESTED"), (-1.0, 0.0, 0.5, None), (-1.0, 0.0, 0.5, None)):
        arm_lo = {"FROZEN-2": lo1, "FROZEN-1": lo0, "not decided": lo0}.get(dec, "x")
        lab = ha5 if dec == "FROZEN-2" else r6 if dec in ("FROZEN-1", "not decided") else None
        want = bool(lab == "SUPPORTED" and arm_lo is not None and not arm_lo > 0)
        ship = {"ships": ("chain with " + dec) if dec in ("C1", "C2") else dec}
        s = CA.recommend_captures(ship, {"HA5": {"label": ha5}, "R6": {"label": r6}}, {"T2_C1": {"point": 0.0, "lo": lo1, "hi": 1.0} if lo1 is not None else None, "R0": {"point": 0.0, "lo": lo0, "hi": 1.0} if lo0 is not None else None})["recommended"]
        r = CR.capture_recommendation(dec, ha5, r6, lo1, lo0)
        n += 1
        if lab == "SUPPORTED" and arm_lo is None: cnt["none_cases"] += 1
        for kind, a, b in (("S_vs_oracle", s, want), ("R_vs_oracle", r, want), ("S_vs_R", s, r)):
            if a != b:
                cnt[kind] += 1
                if len(bad[kind]) < 4: bad[kind].append({"input": (dec, ha5, r6, lo1, lo0), "S": s, "R": r, "oracle": want})
    return n, cnt, bad

if __name__ == "__main__":
    n, cnt, bad, rows = run_ship(); n2, cnt2, bad2 = run_capture()
    res = {"programs": PROG, "ship": {"combinations": n, "disagreements": cnt, "examples": bad, "table_rows_scorer": rows}, "capture": {"combinations": n2, "disagreements": cnt2, "examples": bad2}}
    (W / "planted" / "ship_table_result.json").write_text(json.dumps(res, indent=1, default=str))
    print("programs", PROG)
    print("ship table:", n, "combinations; disagreements", cnt, "; scorer's table rows", rows)
    print("capture recommendation:", n2, "combinations; disagreements", cnt2)
    for k, v in {**bad, **{"cap_" + a: b for a, b in bad2.items()}}.items():
        for x in v[:2]: print("  EXAMPLE", k, json.dumps(x, default=str)[:300])
