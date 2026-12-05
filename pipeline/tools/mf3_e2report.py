"""MF3D EASY-single, stage 2a: the numbers of the E2_near_plane diagnosis, from the tables of `tools.mf3_e2diag scan` and the chain's own QA gate records only (docs/MF3D_SINGLE.md section 2).

    python -m tools.mf3_e2report --in results/mf3d/redraw/diag --gate-values results/mf3d/redraw/e2_gate_values.tsv --split results/voldial/easy_split_v2.tsv --out results/mf3d/redraw

Inputs : DIAG/{attempts,rings,distractors}.tsv, DIAG/frames_all.tsv(.gz) (one row per frame of every attempt and capture, from the kept depth maps and specs), e2_gate_values.tsv (the E2_near_plane value
         of the chain's own synth.qa_gate record of every capture of every attempt, extracted on the cluster with jq), easy_split_v2.tsv (category-level DEV / TEST split).
Outputs: OUT/diagnosis.json (every number quoted in the doc), OUT/t6_failing_captures.tsv (the deciding frame of each failing T6 capture), OUT/t2_failing_captures.tsv, OUT/scene_attempts.tsv (the 16 scenes
         that had a rejected attempt: one row per attempt and capture), OUT/rings_summary.tsv (per capture and ring).
Nothing here reads a scan, a render or a volume estimate.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

FAIL_M, WARN_M = 0.06, 0.10


# ------------------------------------------------------------------------------------------------------------------------ io
def load_tsv(path) -> list[dict]:
    p = Path(path)
    if not p.exists() and Path(str(p) + ".gz").exists():
        p = Path(str(p) + ".gz")
    op = gzip.open if p.suffix == ".gz" else open
    with op(p, "rt") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def write_tsv(path, rows: list[dict], cols: list[str]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join("" if r.get(c) is None else (f"{r[c]:.5g}" if isinstance(r[c], float) else str(r[c])) for c in cols) + "\n")


def med(v):
    v = sorted(v)
    n = len(v)
    return None if not n else (v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2]))


def stats(v):
    v = [x for x in v if x is not None]
    return {"n": len(v), "min": min(v) if v else None, "median": med(v), "max": max(v) if v else None}


def binom_tail(n: int, k: int, p: float) -> float:
    """P(X >= k) for X ~ Binomial(n, p)."""
    return float(sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1)))


# ------------------------------------------------------------------------------------------------------------------------ the parts
def gate_part(A, qa) -> dict:
    """The gate's verdict by capture and the cross-check of the diagnosis tool's closest depth against the chain's own QA record (E2_near_plane `value`) for every capture."""
    out: dict = {"by_capture": {}, "crosscheck": {}}
    qmap = {(r["sid"], r["attempt"], r["label"]): r for r in qa}
    for cap in ("T2", "T6"):
        rr = [a for a in A if a["cap"] == cap]
        out["by_capture"][cap] = {"n_attempts": len(rr), "n_fail_e2": sum(int(a["gate_fail"]) for a in rr),
                                  "n_fail_accepted_attempts": sum(int(a["gate_fail"]) for a in rr if a["accepted"] == "1"),
                                  "min_depth_accepted": stats([num(a["min_depth_m"]) for a in rr if a["accepted"] == "1"]), "min_depth_rejected": stats([num(a["min_depth_m"]) for a in rr if a["accepted"] == "0"]),
                                  "n_warn_band_accepted": sum(1 for a in rr if a["accepted"] == "1" and FAIL_M <= (num(a["min_depth_m"]) or 9) < WARN_M)}
    bad, n, miss = [], 0, []
    for a in A:
        q = qmap.get((a["sid"], a["attempt"], a["cap"]))
        if q is None:
            miss.append(f"{a['sid']} a{a['attempt']} {a['cap']}")
            continue
        n += 1
        d1, d2 = num(q["depth_clean_min_m"]), num(a["min_depth_m"])
        qa_e2 = "E2_near_plane" in (q["failed"] or "").split("+")        # the gate's own verdict on this check
        if d1 is None or d2 is None or abs(d1 - d2) > 2e-5 or qa_e2 != (a["gate_fail"] == "1"):
            bad.append(f"{a['sid']} a{a['attempt']} {a['cap']}: qa {d1} (E2 failed: {qa_e2}) tool {d2} (below {FAIL_M}: {a['gate_fail'] == '1'})")
    out["crosscheck"] = {"n_compared": n, "n_missing_qa_record": len(miss), "n_mismatch": len(bad), "mismatches": bad[:10], "tolerance_m": 2e-5}
    fails = Counter()
    for r in qa:
        if r["label"] in ("T2", "T6") and r["status"] == "fail":
            fails[(r["label"], r["failed"])] += 1
    out["failed_gate_sets_in_qa_records"] = {f"{k[0]}:{k[1]}": v for k, v in sorted(fails.items())}
    out["stock_capture"] = {"n": sum(1 for r in qa if r["label"] == "stock"), "n_fail": sum(1 for r in qa if r["label"] == "stock" and r["status"] == "fail"),
                            "min_depth": stats([num(r["depth_clean_min_m"]) for r in qa if r["label"] == "stock"])}
    return out


def ring_part(R) -> tuple[dict, list[dict]]:
    rows, out = [], {}
    for cap in ("T2", "T6"):
        for ring in sorted({r["ring"] for r in R if r["cap"] == cap}, key=lambda s: (s not in ("stock", "low", "15", "30", "50", "70", "top"), ["stock", "low", "15", "30", "50", "70", "top"].index(s) if s in ("stock", "low", "15", "30", "50", "70", "top") else 9)):
            rr = [r for r in R if r["cap"] == cap and r["ring"] == ring]
            e = {"cap": cap, "ring": ring, "n_attempts": len(rr), "n_frames": sum(int(r["n_frames"]) for r in rr), "n_frames_below_006": sum(int(r["n_below_006"]) for r in rr),
                 "n_frames_below_010": sum(int(r["n_below_010"]) for r in rr), "n_attempts_with_fail_frame": sum(1 for r in rr if int(r["n_below_006"]) > 0),
                 "ring_min_depth_min": min(num(r["min_depth_m"]) for r in rr), "ring_min_depth_median": med([num(r["min_depth_m"]) for r in rr]), "median_cam_height_m": med([num(r["median_cam_height_m"]) for r in rr]),
                 "median_dist_m": med([num(r["median_dist_m"]) for r in rr if num(r["median_dist_m"]) is not None])}
            rows.append(e)
            out[f"{cap}:{ring}"] = e
    return out, rows


def failing_part(F, A, cap) -> tuple[list[dict], dict]:
    """One row per capture that fails the gate: its deciding frame (smallest depth) and every other frame below 0.06 m."""
    fr = defaultdict(list)
    for r in F:
        if r["cap"] == cap and r["level"] == "fail":
            fr[(r["sid"], r["attempt"])].append(r)
    rows = []
    for a in sorted([a for a in A if a["cap"] == cap and a["gate_fail"] == "1"], key=lambda a: (a["sid"], int(a["attempt"]))):
        ff = fr[(a["sid"], a["attempt"])]
        dec = min(ff, key=lambda r: num(r["min_depth_m"]))
        rows.append({"sid": a["sid"], "attempt": int(a["attempt"]), "accepted": a["accepted"], "n_fail_frames": len(ff), "fail_frames": ",".join(f"{r['ring']}:{r['frame']}" for r in sorted(ff, key=lambda r: int(r["frame"]))),
                     "deciding_frame": int(dec["frame"]), "ring": dec["ring"], "drawn_el_deg": num(dec["el_deg"]), "cam_dist_m": num(dec["dist_m"]), "cam_height_m": num(dec["cam_height_m"]), "cam_radius_m": num(dec["cam_radius_m"]),
                     "min_depth_m": num(dec["min_depth_m"]), "cause": dec["cause"], "object": dec["obj_name"], "object_top_m": num(dec["obj_top_m"]), "object_radius_from_axis_m": num(dec["obj_radius_m"]),
                     "radial_gap_m": num(dec["radial_gap_m"]), "az_offset_deg": num(dec["az_offset_deg"]), "n_tall_table_objects": int(a["n_tall"]), "n_table_objects": int(a["n_distractors"]),
                     "item": a["item_category"], "item_top_m": num(a["item_top_m"]), "dish_R_m": num(a["dish_R_m"])})
    allf = [r for k in fr for r in fr[k]]
    summ = {"n_captures": len(rows), "n_fail_frames": len(allf), "fail_frames_by_ring": dict(sorted(Counter(r["ring"] for r in allf).items())),
            "captures_by_ring_of_deciding_frame": dict(sorted(Counter(r["ring"] for r in rows).items())),
            "captures_by_cause_of_deciding_frame": dict(sorted(Counter(f"{r['cause']}:{r['object'] or ''}" for r in rows).items(), key=lambda kv: (-kv[1], kv[0]))),
            "fail_frames_by_cause": dict(sorted(Counter(f"{r['cause']}:{r['obj_name'] or ''}" for r in allf).items(), key=lambda kv: (-kv[1], kv[0]))),
            "deciding_frame_index_range": [min((r["deciding_frame"] for r in rows), default=None), max((r["deciding_frame"] for r in rows), default=None)],
            "drawn_el_deg_of_deciding_frames": stats([r["drawn_el_deg"] for r in rows]), "cam_height_m_of_deciding_frames": stats([r["cam_height_m"] for r in rows]),
            "cam_radius_m_of_deciding_frames": stats([r["cam_radius_m"] for r in rows]), "min_depth_m": stats([r["min_depth_m"] for r in rows]),
            "object_radius_from_axis_m_table_objects": stats([r["object_radius_from_axis_m"] for r in rows if r["cause"] == "table_object"]),
            "radial_gap_m_table_objects": stats([r["radial_gap_m"] for r in rows if r["cause"] == "table_object"]),
            "abs_az_offset_deg_table_objects": stats([abs(r["az_offset_deg"]) for r in rows if r["cause"] == "table_object" and r["az_offset_deg"] is not None]),
            "object_top_m_table_objects": stats([r["object_top_m"] for r in rows if r["cause"] == "table_object"])}
    return rows, summ


def near_part(F, cap) -> dict:
    """Which object the frames in the warn band (0.06 to 0.10 m) and below 0.06 m are looking at."""
    c = {lv: Counter(r["cause"] for r in F if r["cap"] == cap and r["level"] == lv) for lv in ("fail", "warn")}
    return {lv: dict(sorted(v.items(), key=lambda kv: (-kv[1], kv[0]))) for lv, v in c.items()}


def approach_part(A) -> dict:
    out = {}
    for cap in ("T2", "T6"):
        rr = [a for a in A if a["cap"] == cap]
        out[cap] = {k: stats([num(a[k]) for a in rr]) for k in ("min_cam_to_food_m", "min_cam_to_dish_m", "min_cam_to_table_m", "min_cam_to_distractor_m")}
        out[cap]["n_attempts_without_any_table_object"] = sum(1 for a in rr if int(a["n_distractors"]) == 0)
    return out


def draw_part(A, D) -> dict:
    out: dict = {}
    for cap in ("T2", "T6"):
        rr = [a for a in A if a["cap"] == cap]
        by_t = defaultdict(lambda: [0, 0])
        by_n = defaultdict(lambda: [0, 0])
        for a in rr:
            by_t[min(int(a["n_tall"]), 2)][0] += 1
            by_t[min(int(a["n_tall"]), 2)][1] += int(a["gate_fail"])
            by_n[min(int(a["n_distractors"]), 3)][0] += 1
            by_n[min(int(a["n_distractors"]), 3)][1] += int(a["gate_fail"])
        first = [a for a in rr if a["attempt"] == "0"]
        out[cap] = {"fail_by_n_tall_table_objects": {("2+" if k == 2 else str(k)): {"n": v[0], "n_fail": v[1]} for k, v in sorted(by_t.items())},
                    "fail_by_n_table_objects": {("3" if k == 3 else str(k)): {"n": v[0], "n_fail": v[1]} for k, v in sorted(by_n.items())},
                    "first_attempts": {"n": len(first), "n_with_tall_table_object": sum(1 for a in first if int(a["n_tall"]) >= 1), "n_fail": sum(int(a["gate_fail"]) for a in first),
                                       "n_fail_with_tall": sum(int(a["gate_fail"]) for a in first if int(a["n_tall"]) >= 1), "n_fail_without_tall": sum(int(a["gate_fail"]) for a in first if int(a["n_tall"]) == 0)},
                    "fail_without_tall_table_object": [{"sid": a["sid"], "attempt": int(a["attempt"]), "min_depth_m": num(a["min_depth_m"]), "cause": a["deciding_cause"], "object": a["deciding_object"], "object_top_m": num(a["deciding_object_top_m"])}
                                                        for a in rr if a["gate_fail"] == "1" and int(a["n_tall"]) == 0]}
    tall = [d for d in D if d["cap"] == "T6" and (num(d["top_m"]) or 0) >= 0.05]
    out["T6"]["tall_table_objects"] = {"n_instances": len(tall), "nearest_camera_approach_m": stats([num(d["min_cam_dist_m"]) for d in tall]), "radius_from_dish_axis_m": stats([num(d["radius_m"]) for d in tall]),
                                       "n_within_010_of_a_camera_centre": sum(1 for d in tall if (num(d["min_cam_dist_m"]) or 9) < 0.10), "by_name": dict(sorted(Counter(d["name"] for d in tall).items()))}
    out["T6"]["all_table_objects_radius_from_dish_axis_m"] = stats([num(d["radius_m"]) for d in D if d["cap"] == "T6"])
    return out


def object_part(A) -> dict:
    """Does the failure follow the food?  First attempts (one per scene) of the T6 capture: item height, dish radius and camera distance of the scenes whose first attempt failed the gate against the others."""
    first = [a for a in A if a["cap"] == "T6" and a["attempt"] == "0"]
    t2 = {a["sid"]: a for a in A if a["cap"] == "T2" and a["attempt"] == "0"}
    fail = [a for a in first if a["gate_fail"] == "1" or t2.get(a["sid"], {}).get("gate_fail") == "1"]
    ok = [a for a in first if a not in fail]
    out: dict = {"n_first_attempts": len(first), "n_failed_t2_or_t6": len(fail), "n_passed": len(ok)}
    try:
        from scipy.stats import mannwhitneyu
    except Exception:       # noqa: BLE001
        mannwhitneyu = None
    for k in ("item_top_m", "item_rmax_m", "dish_R_m", "median_dist_ring0_m"):
        x, y = [num(a[k]) for a in fail], [num(a[k]) for a in ok]
        e = {"failed": stats(x), "passed": stats(y)}
        if mannwhitneyu is not None and x and y:
            e["mannwhitney_two_sided_p"] = float(mannwhitneyu(x, y, alternative="two-sided").pvalue)
        out[k] = e
    out["categories_of_failed_first_attempts"] = dict(sorted(Counter(a["item_category"] for a in fail).items()))
    out["tallest_item_top_m_among_failed_first_attempts"] = max((num(a["item_top_m"]) or 0) for a in fail) if fail else None
    return out


def persistence_part(F, A) -> dict:
    """The camera jitter of the lowest ring is drawn from a stream seeded by the scene id (`synth.lowring`): identical for every attempt of a scene.  Checked on the drawn elevations; and the attempt-level
    failure rate of first attempts against second attempts."""
    by = defaultdict(dict)
    for r in F:
        if r["cap"] == "T6" and r["ring"] in ("15", "30", "50", "70"):
            by[r["sid"]].setdefault(int(r["attempt"]), {})[int(r["frame"])] = num(r["el_deg"]) - num(r["ring_el_deg"])
    diffs = []
    for sid, d in by.items():
        ks = sorted(d)
        for i in range(len(ks)):
            for j in range(i + 1, len(ks)):
                a, b = d[ks[i]], d[ks[j]]
                common = sorted(set(a) & set(b))
                if common:
                    diffs.append(max(abs(a[f] - b[f]) for f in common))
    res = {"scenes_with_two_or_more_attempts": sum(1 for d in by.values() if len(d) >= 2), "elevation_jitter_max_abs_difference_deg_between_attempts": max(diffs) if diffs else None}
    # attempt level: an attempt is rejected when T2 or T6 fails the gate (every rejected attempt of this set failed E2 in T6 or T2)
    att = defaultdict(lambda: {"fail": 0})
    for a in A:
        att[(a["sid"], int(a["attempt"]))]["fail"] |= int(a["gate_fail"])
    n0 = sum(1 for (s, k) in att if k == 0)
    f0 = sum(v["fail"] for (s, k), v in att.items() if k == 0)
    n1 = sum(1 for (s, k) in att if k == 1)
    f1 = sum(v["fail"] for (s, k), v in att.items() if k == 1)
    p0 = f0 / n0 if n0 else None
    res.update({"first_attempts": {"n": n0, "n_rejected_by_e2": f0, "rate": p0}, "second_attempts": {"n": n1, "n_rejected_by_e2": f1, "rate": f1 / n1 if n1 else None},
                "binomial_tail_p_second_attempt_failures_if_same_rate_as_first": binom_tail(n1, f1, p0) if n1 and p0 else None,
                "p_all_four_further_attempts_fail_if_rate_is_first_attempt_rate": p0 ** 4 if p0 is not None else None,
                "p_all_four_further_attempts_fail_if_rate_is_second_attempt_rate": (f1 / n1) ** 4 if n1 else None})
    return res


def scene_rows(A, split) -> list[dict]:
    sp = {r["scene_id"]: r for r in split}
    bad = {a["sid"] for a in A if a["accepted"] == "0"}
    rows = []
    for a in sorted([a for a in A if a["sid"] in bad], key=lambda a: (a["sid"], int(a["attempt"]), a["cap"])):
        s = sp.get(a["sid"], {})
        rows.append({"sid": a["sid"], "split": s.get("split"), "category": s.get("category"), "attempt": int(a["attempt"]), "accepted": a["accepted"], "cap": a["cap"], "gate_fail": a["gate_fail"], "min_depth_m": num(a["min_depth_m"]),
                     "deciding_ring": a["deciding_ring"], "deciding_cause": a["deciding_cause"], "deciding_object": a["deciding_object"], "n_table_objects": a["n_distractors"], "tall_table_objects": a["tall_names"],
                     "nearest_tall_cam_m": num(a["nearest_tall_cam_m"]), "item_top_m": num(a["item_top_m"]), "dish_R_m": num(a["dish_R_m"]), "median_dist_ring0_m": num(a["median_dist_ring0_m"])})
    return rows


# ------------------------------------------------------------------------------------------------------------------------ driver
def report(diag, gate_values, split, out) -> dict:
    d = Path(diag)
    A, R, D, F = load_tsv(d / "attempts.tsv"), load_tsv(d / "rings.tsv"), load_tsv(d / "distractors.tsv"), load_tsv(d / "frames_all.tsv")
    qa, sp = load_tsv(gate_values), load_tsv(split)
    rings, ring_rows = ring_part(R)
    t6_rows, t6 = failing_part(F, A, "T6")
    t2_rows, t2 = failing_part(F, A, "T2")
    res = {"n_attempts": len({(a["sid"], a["attempt"]) for a in A}), "n_scenes": len({a["sid"] for a in A}), "n_captures": len(A), "n_frames": len(F), "gate": gate_part(A, qa), "rings": rings, "t6_failing": t6, "t2_failing": t2,
           "near_frames_by_cause": {"T6": near_part(F, "T6"), "T2": near_part(F, "T2")}, "camera_approach": approach_part(A), "draw": draw_part(A, D), "object": object_part(A), "persistence": persistence_part(F, A)}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "diagnosis.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    cols6 = list(t6_rows[0].keys()) if t6_rows else ["sid"]
    write_tsv(out / "t6_failing_captures.tsv", t6_rows, cols6)
    write_tsv(out / "t2_failing_captures.tsv", t2_rows, list(t2_rows[0].keys()) if t2_rows else ["sid"])
    sr = scene_rows(A, sp)
    write_tsv(out / "scene_attempts.tsv", sr, list(sr[0].keys()) if sr else ["sid"])
    write_tsv(out / "rings_summary.tsv", ring_rows, list(ring_rows[0].keys()) if ring_rows else ["cap"])
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--gate-values", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    r = report(a.inp, a.gate_values, a.split, a.out)
    print(f"diagnosis: {r['n_attempts']} attempts of {r['n_scenes']} scenes, {r['n_captures']} captures, {r['n_frames']} frames; T6 failing captures {r['t6_failing']['n_captures']}, T2 {r['t2_failing']['n_captures']}; "
          f"cross-check mismatches {r['gate']['crosscheck']['n_mismatch']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
