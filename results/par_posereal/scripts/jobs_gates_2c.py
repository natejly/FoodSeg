"""Stage 2c: the job table (from sacct) and the gate table (from the committed gate records) as ONE generated markdown file, so that no number of
"the jobs and gates" of docs/POSE_REALISTIC.md section 11 is typed by hand.

    python -I jobs_gates_2c.py --sacct FILE --results results/par_posereal --out results/par_posereal/jobs_gates.md

sacct file: `sacct -n -X -P -o JobID,JobName,State,ExitCode,Elapsed,ElapsedRaw,Submit,Start,End,NodeList` (no header; one row per array task; times are the cluster's, EST).
Gate records read: tier1_rows/pre/g1.json (G1), summary.json (G2, G3), twins.json (G4), dual.json (G5)."""
import argparse
import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROLE = {
    "par_pre": "pre-flight: link farm (A5) and gate G1",
    "par_dual": "dual-estimator job (A2 item 3): gate G5",
    "par_gen": "variant generation",
    "par_smoke": "smoke wave: gates G2, G3",
    "par_vol_t1": "tier 1 (C0, G, RF and the off twins): Look 1, gates G2, G3",
    "par_vol_t1b": "tier 1b (forced-carve twins, sigma hook; A2 items 4, 5): gate G4",
    "par_vol_t2": "tier 2 (R1, R2, RT, K25, K50, R1off, R2off)",
    "par_vol_t3": "tier 3 (RFk1, RFk2, RFlo, RFhi)",
    "par_cons": "match check (section 2.5)",
}
SUBMISSION = [  # (label, job ids): the ids are also in the sacct file; the label says which submission of the study they belong to
    ("1st chain (stopped at G1, A5)", ["35744769", "35744770", "35744793", "35744844", "35744845", "35744863"]),
    ("dual alone", ["35745427"]),
    ("2nd chain (after A5)", ["35747346", "35747348", "35747349", "35747350", "35747351"]),
    ("stage 2c", ["35756660", "35756688", "35756701"]),
]


def hms(sec: float) -> str:
    sec = int(round(sec))
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def parse_t(s: str):
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None


def jobs_table(sacct: Path) -> list:
    rows = [ln.split("|") for ln in sacct.read_text().splitlines() if ln.strip()]
    by: dict = defaultdict(list)
    for r in rows:
        by[r[0].split("_")[0]].append(r)
    label = {j: lab for lab, ids in SUBMISSION for j in ids}
    order = [j for _, ids in SUBMISSION for j in ids if j in by] + sorted(j for j in by if j not in label)
    L = ["| job id | name | submission | role | tasks | states (exit codes) | task wall min / median / max | task-hours | first start - last end (cluster EST) |", "|---|---|---|---|---|---|---|---|---|"]
    tot = 0.0
    for j in order:
        rs = by[j]
        name = rs[0][1]
        el = [int(r[5]) for r in rs]
        st = Counter(f"{r[2]} {r[3]}" for r in rs)
        starts = [t for t in (parse_t(r[7]) for r in rs) if t]
        ends = [t for t in (parse_t(r[8]) for r in rs) if t]
        span = f"{min(starts):%m-%d %H:%M:%S} - {max(ends):%m-%d %H:%M:%S}" if starts and ends else "never started"
        th = sum(el) / 3600
        tot += th
        L.append(f"| {j} | {name} | {label.get(j, '-')} | {ROLE.get(name, '-')} | {len(rs)} | " + ", ".join(f"{v} x {k}" for k, v in sorted(st.items())) +
                 f" | {hms(min(el))} / {hms(statistics.median(el))} / {hms(max(el))} | {th:.2f} | {span} |")
    L.append("")
    L.append(f"Sum of the task wall times over the rows above: {tot:.2f} task-hours.")
    return L


def fnum(v) -> str:
    return "n/a" if v is None else (f"{v:.3g}" if isinstance(v, float) else str(v))


def gates_table(res: Path) -> list:
    g1 = json.loads((res / "tier1_rows/pre/g1.json").read_text())
    sm = json.loads((res / "summary.json").read_text())
    tw = json.loads((res / "twins.json").read_text())
    du = json.loads((res / "dual.json").read_text())
    L = ["| gate | what is checked | status | from the record | file |", "|---|---|---|---|---|"]
    L.append(f"| G1 | generator identity on every scan (stock regeneration against `frames.jsonl`, kappa 0 against the spec GT, T6s against its parent) | {'**PASS**' if g1['ok'] else '**FAIL**'} | "
             f"{g1['n_scans']} of {g1['n_expected']} scans, {g1['n_failed']} failed, {len(g1['missing_scans'])} missing; max abs difference stock - frames.jsonl {fnum(g1['max_dev_stock'])}; "
             f"max kappa-0 deviation {fnum(g1['max_dev_kappa0'])}; scans with a recipe flag {g1['n_with_recipe']}; tolerance {fnum(g1['tol'])} | `tier1_rows/pre/g1.json` |")
    for g, what in (("G2", "C0 re-run against the published rows of `results/lowring/dev/items.csv` (`total_ml` per item)"),
                    ("G3", "G with the refinement refused against the published rung-P rows")):
        x = sm["gates"][g]
        per = "; ".join(f"{a}: {v['status']} ({fnum(v.get('max_abs_diff_ml'))} mL, {v['n_items']} items, {v['n_scenes']} scenes)" for a, v in x["per_arm"].items())
        L.append(f"| {g} | {what} | **{x['status']}** | {per}; ENV-DRIFT {sm['gates']['env_drift']}, STOP {sm['gates']['stop']} | `summary.json` (gates.{g}) |")
    pa = tw["g4"]["per_arm"]
    n_pass = sum(1 for a in pa.values() for c in a.values() if c["totals"]["status"] == "PASS" and c.get("sigma_status") == "PASS")
    n_all = sum(len(a) for a in pa.values())
    mx = max(c["totals"].get("max_abs_diff_ml") or 0.0 for a in pa.values() for c in a.values())
    L.append(f"| G4 | forced-carve twins against the untwinned runs (totals, path, sigma) | **{tw['g4']['status']}** | {n_pass} of {n_all} arm-condition pairs pass in totals and in sigma; max abs difference of the totals {fnum(mx)} mL; "
             f"ENV-DRIFT {tw['g4']['env_drift']}, STOP {tw['g4']['stop']} | `twins.json` (g4) |")
    g5 = du["g5"]
    per5 = "; ".join(f"{a}: {v['status']} ({fnum(v.get('max_abs_diff_ml'))} mL, {v['n_items']} items)" for a, v in g5["per_arm"].items())
    L.append(f"| G5 | dual job stock volume against the published rows, graded on the published item set (A4 item 1) | **{g5['status']}** | {per5} | `dual.json` (g5) |")
    return L


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sacct", type=Path, required=True)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    L = ["# posereal: the jobs and the plumbing gates of the whole study (generated by `scripts/jobs_gates_2c.py`; nothing typed by hand)", "",
         f"Job table from `{a.sacct.name}` (`sacct -n -X -P`, one row per array task; times are the cluster's, EST).  Gate table from the gate records committed in this directory.", "",
         "## Jobs", ""] + jobs_table(a.sacct) + ["", "## Gates", ""] + gates_table(a.results) + [""]
    a.out.write_text("\n".join(L))
    print(f"wrote {a.out} ({len(L)} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
