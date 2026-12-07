#!/usr/bin/env python3
"""Rehearsal 2, mapping v2 (full size).  Fills the recomputation's name mapping for `compare` from the two outputs' structures.
usage: make_mapping2.py REC_JSON SCORER_VIEW_JSON OUT_MAPPING OUT_UNMAPPED [published]      (SCORER_VIEW_JSON = scorer_view.py's output)
Rules are by name pattern; a rule fires only when the scorer's path exists; a name with no rule or no scorer path stays null (unmapped) and is listed.
v2 over v1: scorer arm names (T2C1 -> T2_C1) for the absolute estimates; stage-1 status; flag statuses and flag 5 for the three arms; changed items; D6, D6t, D9 and the consensus rows
S3, S12b, S16; the ship's admitted components; p of the first six hypotheses; sensitivity rows of rep2 / rep3 are S11_rep2 / S11_rep3."""
import json, re, sys, collections
rec = json.load(open(sys.argv[1])); sc = json.load(open(sys.argv[2])); OUT, UNM = sys.argv[3], sys.argv[4]
PUB = len(sys.argv) > 5 and sys.argv[5] == "published"
ROLE = {"main": "main", "v3b_nom": "sensor_nom", "v3b_high": "sensor_high", "rep2": "rep2", "rep3": "rep3"}
AT = {"T2C1": "T2_C1", "T2C2": "T2_C2", "T2R0": "T2_R0"}
ABS = {"n_items": "n_items", "median_ape": "median_ape", "signed_found": "median_signed_found", "missed_share": "missed_share", "le10": "share_le_10", "le20": "share_le_20", "mean_ape": "mean_ape", "mean_ape_cap100": "mean_ape_cap100", "p90": "p90_ape"}
ABSP = {"plate_median": "median_ape", "plate_mean": "mean_ape", "plate_signed": "median_signed"}
S_OF_ROOT = {"v3b_nom": "S1", "v3b_high": "S2", "rep2": "S11_rep2", "rep3": "S11_rep3"}
def has(segs):
    cur = sc
    for s in segs:
        if isinstance(cur, dict) and s in cur: cur = cur[s]
        elif isinstance(cur, list) and s.isdigit() and int(s) < len(cur): cur = cur[int(s)]
        else: return False
    return True
def first(*cands):
    for c in cands:
        segs = c.split(".") if isinstance(c, str) else list(c)
        if has(segs): return segs if any("." in x for x in segs) else ".".join(segs)
    return None
def kids(*segs):
    cur = sc
    for s in segs:
        if not (isinstance(cur, dict) and s in cur): return []
        cur = cur[s]
    return list(cur) if isinstance(cur, dict) else []
STRATA = {"S4": {"hold": "HOLD families", "other": "other family units"}, "S5": {"lt10": "below 10 mL", "10_20": "10 to 20 mL", "20_80": "20 to 80 mL", "ge80": "80 mL and above"},
          "S6": {"family_fresh.fresh": "fresh families", "family_fresh.seen": "seen families", "convex.convex": "convex items", "convex.concave": "concave items", "recipe.v1": "recipe v1", "recipe.v2": "recipe v2"},
          "S7": {"carve": "carve chosen", "plane": "plane chosen"}, "S8": {"plates_with_missed": "plates with a missed item", "plates_without_missed": "plates without a missed item"}}
M = {}
for name in rec["quantities"]:
    seg = name.split("."); sc0, rest = seg[0], seg[1:]; out = None
    if sc0 in ROLE:
        role, R = ROLE[sc0], sc0
        g = rest[0]
        if g == "abs":
            arm, stat, pt = rest[1], rest[2], (rest[3] if len(rest) > 3 else None)
            sarm = AT.get(arm, arm)
            tail = lambda s: ([ABS[s]] if s in ABS else []) + ([pt] if pt else [])
            if stat in ABS: out = first(["absolute", role, sarm] + tail(stat), ["absolute_chain_only_roots", role, sarm] + tail(stat))
            elif stat in ABSP: out = first(["absolute_plates", role, sarm, ABSP[stat]] + ([pt] if pt else []))
        elif g == "n":
            out = first({"plates": f"roots.{R}.facts.plates", "scored_items": f"roots.{R}.facts.scored_items", "found_items": f"roots.{R}.facts.found", "kept_items": f"roots.{R}.facts.kept_items_published",
                         "crash_plates": f"_view.roots.{R}.crashed_plates"}.get(rest[1], "-"))
        elif g == "s1":
            f = rest[1]
            out = first({"failed_plates": f"stage1.{R}.plates_failing", "limit_pass": f"stage1.{R}.limit_pass", "limit_proceed": f"stage1.{R}.limit_fallback", "a1_rows": f"roots.{R}.facts.a1_rows", "fallback_items": f"roots.{R}.facts.fallback_items",
                         "failed_plate_ids": f"stage1.{R}.failing_plates", "median_r0_recomputed": f"roots.{R}.identity.r0_median.recomputed", "median_r0_published": f"roots.{R}.identity.r0_median.published", "median_r0_absdiff": f"roots.{R}.identity.r0_median.abs_diff",
                         "cv_fallback_rows": f"roots.{R}.facts.carve_unavailable_rows", "verdict": f"stage1.{R}.status", "words": ("hypotheses.H1.fallback_note" if R == "main" else "-"), "replay_record_verifies": "-"}.get(f, "-"))
        elif re.fullmatch(r"D\d", g):
            f = rest[1]
            out = first(f"contrasts.{g}.{f}") if R == "main" else first(f"sensitivity.{S_OF_ROOT.get(R, '-')}.{g}.{f}")
        elif re.fullmatch(r"F\d", g):
            n = g[1:]; arm = rest[1]; sarm = AT.get(arm, arm); fld = rest[2]
            if R == "main": out = first(f"_view.flags.{sarm}.{n}" if fld == "status" else f"flags.{sarm}.{n}.{fld}")
            elif R == "v3b_nom" and n == "1": out = first(f"_view.flags.{sarm}.2" if fld == "status" else f"flags.{sarm}.2.{fld}")
        elif g == "flag5" and R == "main":
            sarm = AT.get(rest[1], rest[1]); f = rest[2]
            out = first({"n_changed": f"flags.{sarm}.5.n_changed", "n_worse": f"flags.{sarm}.5.n_worse10", "share_worse": f"flags.{sarm}.5.share", "applies": f"flags.{sarm}.5.applies", "raised": f"_view.flag5_raised.{sarm}"}.get(f, "-"))
        elif g == "changed" and R == "main":
            out = first({"n_items": "hypotheses.HA3.n_changed_found", "n_scenes": "hypotheses.HA3.n_changed_scenes", "ids": "_view.changed_ids"}.get(rest[1], "-"))
        elif R != "main" and g in ("S3", "S13", "S16", "S19", "S15", "S4", "S5", "S6", "S7", "S8"):
            out = None                      # the scorer's sensitivity rows are those of root main
        elif g in ("S3", "S13", "S16", "S19", "S15"):
            out = first(f"sensitivity.{g}." + ".".join(rest[1:]), f"sensitivity.{g}.{R}." + ".".join(rest[1:]))
        elif g in STRATA and R == "main":
            for tok, lb in STRATA[g].items():
                pre = rest[1:]; tk = tok.split(".")
                if pre[:len(tk)] == tk:
                    out = first(["sensitivity", g, lb] + pre[len(tk):]); break
        elif g == "chain" and PUB:
            arm, stat, pt = rest[1], rest[2], (rest[3] if len(rest) > 3 else None)
            idx = {"point": "0", "lo": "1", "hi": "2"}.get(pt)
            out = first(["published", role, "absolute", arm, stat] + ([idx] if idx else []))
    elif sc0 == "test":
        g = rest[0]; f = ".".join(rest[1:])
        if g == "H1": out = first(f"hypotheses.H1.{f}")
        elif g == "H1F": out = first({"lo": "hypotheses.H1.h1f.lo", "hi": "hypotheses.H1.h1f.hi", "n_families": "hypotheses.H1.h1f.n_clusters", "B": "hypotheses.H1.h1f.B", "label": "hypotheses.H1.h1f.label", "intervals_disagree": "hypotheses.H1.pair.disagree_about_0"}.get(f, "-"))
        elif re.fullmatch(r"HA\d", g): out = first({"p_raw": f"hypotheses.{g}.p_used", "p_adj": f"hypotheses.{g}.p_holm"}.get(f, f"hypotheses.{g}.{f}"))
        elif re.fullmatch(r"R[1-5]", g) and not PUB: out = None      # layout B (restricted to 92 plates, the scorer reads the committed 95-plate summary): compared on layout A only (DECISIONS_12 item 6)
        elif re.fullmatch(r"R[1-5]", g):
            m = {"first_label": "first_test_label", "first_point": "first_test.point", "first_lo": "first_test.lo", "first_hi": "first_test.hi", "same_label": "label_comparison", "diff": "difference.point", "diff_lo": "difference.lo", "diff_hi": "difference.hi", "verdict": "word", "p_adj": "p_holm"}
            out = first(f"replication.{g}.{m.get(f, f)}")
        elif g == "R6": out = first(f"hypotheses.R6.{f}")
        elif g == "ship": out = first({"decision": "ship.ships", "admitted_C1": "ship.admitted.C1", "admitted_C2": "ship.admitted.C2", "route": "-"}.get(f, f"ship.{f}"))
        elif g == "capture": out = first(f"ship.three_captures.{f}")
        elif re.fullmatch(r"F\d", g) and rest[2:] == ["status"]: out = first(f"_view.flags.{AT.get(rest[1], rest[1])}.{g[1:]}")
        elif g == "cons":
            h, r = rest[1], rest[2:]
            if h in ("D6", "D9"): out = first(f"contrasts.{h}." + ".".join(r))
            elif h == "D6t" and r[0] in ("R0", "T2C1"): out = first(f"contrasts.{'D6t_R0' if r[0] == 'R0' else 'D6t'}." + ".".join(r[1:]))
            elif h in ("S3", "S12b"): out = first(f"sensitivity.{h}." + ".".join(r))
            elif h == "S16": out = first("sensitivity.S16.contrasts." + ".".join(r), "sensitivity.S16." + ".".join(r))
            elif h == "n": out = first({"items": "contrasts.D6.n", "scenes": "contrasts.D6.n_scenes", "plates": "contrasts.D6t.n"}.get(r[0], "-"))
    M[name] = out
json.dump(M, open(OUT, "w"), indent=0)
un = [k for k, v in M.items() if v is None]
json.dump(un, open(UNM, "w"), indent=0)
print(f"names {len(M)} mapped {len(M) - len(un)} unmapped {len(un)}")
