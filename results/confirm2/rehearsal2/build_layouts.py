#!/usr/bin/env python3
"""Rehearsal 2: builds the two DEVELOPMENT layouts (A = first sealed set, roots main and v3b_nom; B = validation plates with the two repeats, roots main, rep2, rep3) for the arm scorer
(eval.c2_arms) and the independent recomputation (tools/c2_recompute.py) from committed files, the local run tree of the first sealed set's root main and the validation run tarball.
Run JSON that is not on disk (v3b_nom, rep2, rep3) is synthesized from the replay rows (id, name, kind, volume_pipeline_ml = volume_ml = v_stock, footprint, height).  Changes no program."""
import json, os, shutil, sys, tarfile
from pathlib import Path
import numpy as np, pandas as pd

WT = Path("/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes")
sys.path[:0] = [str(WT / "pipeline"), str(WT)]
from eval import c2_threevol as C2TV, frozen_score as FS, c2_arms as C   # noqa: E402

OUT = Path(sys.argv[1]); RES = WT / "results"
S2, S2R = RES / "fullplates/stage2", RES / "fullplates/stage2r"
FAMM = Path("/home/nate/data/foodseg_main/famm/sealed_runs/frozen/confirm/main")
VALTAR = RES / "frozen/val/runs_json.tar.gz"
LAYOUTS = {
    "A": {"main": dict(pub=RES / "confirm/main", rows=S2 / "tv_rows_s1_main.csv", man=S2 / "manifest_s1_main.json", tag="s1_main", runs="famm"),
          "v3b_nom": dict(pub=RES / "confirm/v3b_nom", rows=S2 / "tv_rows_s1_v3b.csv", man=S2 / "manifest_s1_v3b.json", tag="s1_v3b", runs="synth")},
    "B": {"main": dict(pub=RES / "frozen/val", rows=S2 / "tv_rows_val.csv", man=S2 / "manifest_val.json", tag="val", runs="valtar"),
          "rep2": dict(pub=RES / "valrep/pipe/rep2/score_rows", rows=S2R / "tv_rows_valrep2.csv", man=S2R / "manifest_valrep2.json", tag="valrep2", runs="synth"),
          "rep3": dict(pub=RES / "valrep/pipe/rep3/score_rows", rows=S2R / "tv_rows_valrep3.csv", man=S2R / "manifest_valrep3.json", tag="valrep3", runs="synth")},
}
PRIOR, FIRST = RES / "fullplates/thin/prior_table.csv", RES / "confirm/main/summary.json"


def num(x):
    try:
        v = float(x)
        return v if np.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def synth_runs(root: Path, tv: pd.DataFrame):
    d = root / "runs" / "FROZEN1"
    for (st, scene), g in tv.groupby(["set", "scene"]):
        items = [{"id": int(r["chain_item_id"]), "name": r["item_name"], "kind": (r["kind"] or None), "volume_pipeline_ml": num(r["v_stock"]), "volume_ml": num(r["v_stock"]),
                  "footprint_cm2": num(r["footprint_cm2"]), "height_mm": num(r["height_mm"])} for _, r in g.iterrows()]
        (d / st).mkdir(parents=True, exist_ok=True)
        (d / st / f"{scene}.json").write_text(json.dumps({"status": "ok", "items": items}))


def minimal_summary(pub: Path, dst: Path):
    it = pd.read_csv(pub / "rows_items.csv"); sc = pd.read_csv(pub / "rows_scenes.csv")
    it, sc = it[it["arm"] == "FROZEN1"], sc[sc["arm"] == "FROZEN1"]
    pt = lambda v: [float(v), float(v), float(v)]
    doc = {"note": "development layout: minimal summary (the point estimates the arm scorer's stage 1 reads) computed from the rows; the chain root has no summary.json in the repository",
           "absolute": {"FROZEN1": {"median_ape": pt(np.median(it["ape"].astype(float))), "median_signed_found": pt(np.median(it.loc[it["found"].astype(int) == 1, "signed"].astype(float))),
                                    "per_scan_volume_ape": pt(np.median(sc["tot_v_ape"].astype(float)))}}}
    dst.write_text(json.dumps(doc, indent=1))


report = {}
for L, roots in LAYOUTS.items():
    base, tvb = OUT / L / "base", OUT / L / "tv"
    if (OUT / L).exists():
        sys.exit(f"{OUT / L} exists")
    rec = {"prior_table": str(PRIOR), "first_test_summary": str(FIRST), "hold_families": [l.strip() for l in (RES / "frozen2/hold_families.txt").read_text().splitlines() if l.strip()], "roots": {}}
    for name, s in roots.items():
        rd, sd, td = base / name, base / name / "score", tvb / name
        sd.mkdir(parents=True); td.mkdir(parents=True)
        for f in ("rows_items.csv", "rows_scenes.csv", "crash_rows.csv"):
            if (s["pub"] / f).is_file():
                shutil.copy2(s["pub"] / f, sd / f)
        if (s["pub"] / "summary.json").is_file():
            shutil.copy2(s["pub"] / "summary.json", sd / "summary.json")
        else:
            minimal_summary(s["pub"], sd / "summary.json")
        tv = pd.read_csv(s["rows"], dtype=str, keep_default_na=False)
        if s["runs"] == "famm":
            shutil.copytree(FAMM / "runs", rd / "runs")
        elif s["runs"] == "valtar":
            with tarfile.open(VALTAR) as t:
                mem = [m for m in t.getmembers() if m.name.startswith("main/runs/")]
                for m in mem:
                    m.name = m.name[len("main/"):]
                t.extractall(rd, members=mem, filter="data")
        else:
            synth_runs(rd, tv)
        h = FS.hash_run_tree(rd)
        committed = s["pub"] / "rows.sha256"
        want = committed.read_text().split()[0] if committed.is_file() else None
        how = "own record over the development run tree" if want != h else "the committed rows.sha256 verifies against the run tree"
        (sd / "rows.sha256").write_text(f"{h}  runs/\n")
        shutil.copy2(s["rows"], td / "rows.csv"); shutil.copy2(s["man"], td / "manifest.json")
        C2TV.write_record(td)
        probs = C2TV.verify_rows(td)
        report[f"{L}/{name}"] = {"run_files": sum(1 for p in (rd / "runs").rglob("*") if p.is_file()), "rows_sha256": how, "committed_matches": want == h, "tv_problems": probs}
        rec["roots"][name] = {"rows_items": str(sd / "rows_items.csv"), "rows_scenes": str(sd / "rows_scenes.csv"), "summary": str(sd / "summary.json"), "replay_rows": str(td / "rows.csv"),
                              "replay_manifest": str(td / "manifest.json"), "replay_record": str(td / "tv.sha256"), "replay_root_tag": s["tag"]}
    lay = C.layout(base, tvb, roots=list(roots))
    for name, s in roots.items():
        lay[name]["root_tag"] = s["tag"]
    (OUT / L / "roots_arms.json").write_text(json.dumps(lay, indent=1))
    (OUT / L / "roots_rec.json").write_text(json.dumps(rec, indent=1))
    report[L] = {"roots": list(lay), "roles": {n: lay[n]["role"] for n in lay}}
(OUT / "build_report.json").write_text(json.dumps(report, indent=1))
print(json.dumps(report, indent=1)[:2500])
