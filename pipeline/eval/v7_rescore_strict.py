"""v7h re-score with the canonical strict metric (eval.honest_metric): one row per scored GT item, missed / merged-away = 100 %, same bootstrap draws for all arms.
No pipeline run: reads the stored samlift_run JSONs + the frozen checkpoint.
    python -m eval.v7_rescore_strict --ckpt stack_sam.pkl --runs RUNS --list LIST --out OUT [--boot 10000]
"""
import argparse, json
from pathlib import Path
import numpy as np
from eval import honest_metric as H
from eval.v7_score import boot
from synth_learn import rm_apply as A, rm_data as D, rm_model as M


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True); ap.add_argument("--runs", required=True); ap.add_argument("--list", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--boot", type=int, default=10000)
    a = ap.parse_args()
    want = [f"{t}:{Path(d).name}" for t, d in (l.rstrip("\n").split("\t") for l in open(a.list) if l.strip()) if t == "v7h"]
    models, meta = M.load_ckpt(a.ckpt)
    js = {arm: {f"v7h:{f.stem}": json.loads(f.read_text()) for f in sorted((Path(a.runs) / arm / "v7h").glob("*.json"))} for arm in ("A0", "A1")}
    res1, _ = D.load_results(a.runs, "A1", ["v7h"])
    items1, _, _, _ = D.build(res1)
    io, _, _ = A.predict_tables(models, meta, items1)
    ov = {(r.scene, int(r.item_id)): float(r.v_learned) for r in io.itertuples()}
    rows = {"A0": [], "A1": [], "A2": []}
    for arm, src in (("A0", "A0"), ("A1", "A1"), ("A2", "A1")):
        for sc, j in js[src].items():
            if "error" in j or not j.get("gt_match"):
                continue
            ovr = {i: v for (s, i), v in ov.items() if s == sc} if arm == "A2" else None
            g, _ = H.scene_rows(j, sc, override=ovr, pick="largest")
            rows[arm] += g
    scn = sorted(set(want))
    ps = {}
    for arm, rr in rows.items():
        d = {}
        for r in rr:
            d.setdefault(r["scene"], []).append(1.0 if r["missed"] else abs(r["est"] / r["vol"] - 1))
        ps[arm] = {s: np.array(v) for s, v in d.items()}
    out = {"n_rows": {k: len(v) for k, v in rows.items()}, "item_strict": boot(ps, scn, a.boot),
           "rates": {k: {"own": sum(not r["missed"] for r in v) / len(v), "merged_away_blob": sum(r["why"] == "blob" for r in v) / len(v),
                         "missed_other": sum(r["why"] not in ("", "blob") for r in v) / len(v), "own_with_n_group_ge2": sum((not r["missed"]) and r["n_group"] >= 2 for r in v) / len(v)} for k, v in rows.items()},
           "why_counts": {k: {w: sum(r["why"] == w for r in v) for w in {r["why"] for r in v}} for k, v in rows.items()}}
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "scores_strict_per_gt.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
