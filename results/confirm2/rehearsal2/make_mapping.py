#!/usr/bin/env python3
"""Rehearsal 2: fills the recomputation's name mapping (`compare`) from the two outputs' structures.  usage: make_mapping.py DIR_REC recompute.json DIR_ARMS summary_arms.json OUT_MAPPING OUT_UNMAPPED
Rules are by name pattern; a rule only fires when the scorer's path exists; names with no rule stay null and are listed (the record explains each group)."""
import json, re, sys, collections
rec = json.load(open(sys.argv[1])); sc = json.load(open(sys.argv[2])); OUT, UNM = sys.argv[3], sys.argv[4]
ROLE = {"main": "main", "v3b_nom": "sensor_nom", "v3b_high": "sensor_high", "rep2": "rep2", "rep3": "rep3"}
AT = {"T2C1": "T2_C1", "T2C2": "T2_C2", "T2R0": "T2_R0"}
ABS = {"n_items": "n_items", "median_ape": "median_ape", "signed_found": "median_signed_found", "missed_share": "missed_share", "le10": "share_le_10", "le20": "share_le_20", "mean_ape": "mean_ape", "mean_ape_cap100": "mean_ape_cap100", "p90": "p90_ape"}
ABSP = {"plate_median": "median_ape", "plate_mean": "mean_ape", "plate_signed": "median_signed"}
S_OF_ROOT = {"v3b_nom": "S1", "v3b_high": "S2", "rep2": "S11", "rep3": "S11"}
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
def lab_old(S, token):
    """the scorer's label of a stratum: matched by words"""
    ks = [k for k in kids("sensitivity", S) if k not in ("text", "status", "n_items", "n_scenes", "B")]
    words = {"hold": "hold", "other": "other", "lt10": "below 10", "10_20": "10 to 20", "20_80": "20 to 80", "ge80": "80", "carve": "carve", "plane": "plane"}
    w = words.get(token, token.replace("_", " "))
    hit = [k for k in ks if w.lower() in k.lower()]
    return hit[0] if len(hit) == 1 else None
M = {}
for name in rec["quantities"]:
    seg = name.split("."); sc0, rest = seg[0], seg[1:]; out = None
    if sc0 in ROLE:
        role, R = ROLE[sc0], sc0
        g = rest[0]
        if g == "abs":
            arm, stat, pt = rest[1], rest[2], (rest[3] if len(rest) > 3 else None)
            tail = lambda s: ([ABS[s]] if s in ABS else []) + ([pt] if pt else [])
            if stat in ABS: out = first(*[["absolute", role, arm] + tail(stat), ["absolute_chain_only_roots", role, arm] + tail(stat)])
            elif stat in ABSP: out = first(["absolute_plates", role, arm, ABSP[stat]] + ([pt] if pt else []))
        elif g == "n":
            out = first({"plates": f"roots.{R}.facts.plates", "scored_items": f"roots.{R}.facts.scored_items", "found_items": f"roots.{R}.facts.found", "kept_items": f"roots.{R}.facts.kept_items_published"}.get(rest[1], "-"))
        elif g == "s1":
            f = rest[1]
            out = first({"failed_plates": f"stage1.{R}.plates_failing", "limit_pass": f"stage1.{R}.limit_pass", "limit_proceed": f"stage1.{R}.limit_fallback", "a1_rows": f"roots.{R}.facts.a1_rows", "fallback_items": f"roots.{R}.facts.fallback_items",
                         "failed_plate_ids": f"stage1.{R}.failing_plates", "median_r0_recomputed": f"roots.{R}.identity.r0_median.recomputed", "median_r0_published": f"roots.{R}.identity.r0_median.published", "median_r0_absdiff": f"roots.{R}.identity.r0_median.abs_diff",
                         "cv_fallback_rows": f"roots.{R}.facts.carve_unavailable_rows", "replay_record_verifies": "-"}.get(f, "-"))
        elif re.fullmatch(r"D\d", g):
            f = rest[1]
            out = first(f"contrasts.{g}.{f}") if R == "main" else first(*[f"sensitivity.{S_OF_ROOT.get(R, '-')}.{g}.{f}"])
        elif re.fullmatch(r"F\d", g):
            n = g[1:]
            if R == "main": out = first(f"flags.{AT.get(rest[1], rest[1])}.{n}.{rest[2]}")
            elif R == "v3b_nom" and n == "1": out = first(f"flags.{AT.get(rest[1], rest[1])}.2.{rest[2]}")
        elif R != "main" and g in ("S3", "S13", "S16", "S19", "S15", "S4", "S5", "S6", "S7", "S8"):
            out = None                      # the scorer's sensitivity rows are those of root main
        elif g in ("S3", "S13", "S16", "S19", "S15"):
            out = first(f"sensitivity.{g}." + ".".join(rest[1:]), f"sensitivity.{g}.{R}." + ".".join(rest[1:]))
        elif g in STRATA and R == "main":
            for tok, lb in STRATA[g].items():
                pre = rest[1:]
                tk = tok.split(".")
                if pre[:len(tk)] == tk:
                    out = first(["sensitivity", g, lb] + pre[len(tk):]); break
        elif g == "chain" and len(sys.argv) > 5 and sys.argv[5] == "published":
            arm, stat, pt = rest[1], rest[2], (rest[3] if len(rest) > 3 else None)
            idx = {"point": "0", "lo": "1", "hi": "2"}.get(pt)
            out = first(["published", role, "absolute", arm, stat] + ([idx] if idx else []))
    elif sc0 == "test":
        g = rest[0]; f = ".".join(rest[1:])
        if g == "H1": out = first(f"hypotheses.H1.{f}")
        elif g == "H1F": out = first({"lo": "hypotheses.H1.h1f.lo", "hi": "hypotheses.H1.h1f.hi", "n_families": "hypotheses.H1.h1f.n_clusters", "B": "hypotheses.H1.h1f.B", "label": "hypotheses.H1.h1f.label", "intervals_disagree": "hypotheses.H1.pair.disagree_about_0"}.get(f, "-"))
        elif re.fullmatch(r"HA\d", g): out = first({"p_raw": f"hypotheses.{g}.p", "p_adj": f"hypotheses.{g}.p_holm"}.get(f, f"hypotheses.{g}.{f}"))
        elif re.fullmatch(r"R[1-5]", g):
            m = {"first_label": "first_test_label", "first_point": "first_test.point", "first_lo": "first_test.lo", "first_hi": "first_test.hi", "same_label": "label_comparison", "diff": "difference.point", "diff_lo": "difference.lo", "diff_hi": "difference.hi", "verdict": "word", "p_adj": "p_holm"}
            out = first(f"replication.{g}.{m.get(f, f)}")
        elif g == "R6": out = first(f"hypotheses.R6.{f}")
        elif g == "ship": out = first({"decision": "ship.ships"}.get(f, f"ship.{f}"))
        elif g == "capture": out = first(f"ship.three_captures.{f}")
    M[name] = out
json.dump(M, open(OUT, "w"), indent=0)
un = [k for k, v in M.items() if v is None]
c = collections.Counter(re.sub(r"\.(point|lo|hi)$", ".<pt>", re.sub(r"\.(main|rep2|rep3|v3b_nom)\b", "", ".".join(k.split(".")[:1] + [re.sub(r'\d+', '#', x) for x in k.split('.')[1:4]]))) for k in un)
json.dump(un, open(UNM, "w"), indent=0)
print(f"names {len(M)} mapped {len(M) - len(un)} unmapped {len(un)}")
print("unmapped shapes:", "; ".join(f"{k}({n})" for k, n in c.most_common(45)))
for S in ("S4", "S5", "S6", "S7", "S8", "S13", "S15", "S16", "S19", "S3"): print(S, "children:", [k for k in kids("sensitivity", S)][:12])
print("identity keys:", [k for k in kids("roots", "main", "identity")][:40] if kids("roots", "main", "identity") else [k for k in kids("roots", list(sc["roots"])[0], "identity")][:40])
print("r0_median:", sc["roots"][list(sc["roots"])[0]]["identity"].get("r0_median"))
