"""Manifest rows and progress lines of the overnight generation chain (scripts/bouchet/nightgen_fin.sbatch, docs/NIGHTGEN.md).

    python -m eval.nightgen_manifest verdict --qa QA_DIR --sid s930000          -> "pass" or "fail <check,check>" (stdout)
    python -m eval.nightgen_manifest row --sid S --attempt A --status accepted|rejected|gen_failed|finalize_failed --gen GEN --qa QA --var VAR \
        --plan plan.json --state STATE --out manifest.jsonl [--rejected DIR] [--fin-secs N] [--variants tdm,tdclean,lidclean]
    python -m eval.nightgen_manifest progress --manifest manifest.jsonl --state STATE      -> one line (counts, GB, scenes/h over the last hour)

One JSON line per scene attempt that ended (accepted / rejected by the QA gate / generation failed / finalize failed): split, stratum, container,
items (mesh id, category, true volume, mass), seed, QA result, generator commit, timings, bytes per component, paths.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path


def tree_bytes(p: Path) -> int:
    n = 0
    if not p.exists():
        return 0
    for r, _, fs in os.walk(p):
        for f in fs:
            try:
                n += os.lstat(os.path.join(r, f)).st_size       # symlinks (shared rgb / gt) count as links, not targets
            except OSError:
                pass
    return n


def qa_result(qa: Path, sid: str) -> dict:
    f = qa / f"{sid}.json"
    if not f.exists():
        return {"status": "none", "failed": [], "warned": []}
    q = json.load(open(f))
    return {"status": q.get("status"), "failed": q.get("failed") or [], "warned": q.get("warned") or []}


def cmd_verdict(a) -> None:
    q = qa_result(Path(a.qa), a.sid)
    print("pass" if q["status"] == "pass" else "fail " + (",".join(q["failed"]) or str(q["status"])))


def cmd_row(a) -> None:
    gen, var, qa, state = Path(a.gen), Path(a.var), Path(a.qa), Path(a.state)
    plan = json.load(open(a.plan))["scenes"].get(a.sid, {})
    gj = state / "gen" / f"{a.sid}.a{a.attempt}.json"
    ginfo = json.load(open(gj)) if gj.exists() else {}
    row = {"scene": a.sid, "attempt": a.attempt, "status": a.status, "split": plan.get("split"), "stratum": plan.get("stratum"),
           "planned_stratum": plan.get("planned_stratum"), "layout": plan.get("layout"), "dish_planned": plan.get("dish"),
           "planned_items": [i["id"] for i in plan.get("items", [])], "seed_arg": ginfo.get("seed"), "gap_mm": ginfo.get("gap") if plan.get("layout") == "crowded" else None,
           "generator_commit": ginfo.get("commit"), "recipe_requested": ginfo.get("recipe"), "gen": {k: ginfo.get(k) for k in ("secs", "t_start", "t_end", "job", "partition", "host", "gpu", "rc")},
           "fin_secs": a.fin_secs, "t_row": int(time.time()), "qa": qa_result(qa, a.sid)}
    scan = Path(a.rejected) / "scan" if a.status == "rejected" and a.rejected else gen / "scans" / a.sid
    g = scan / "gt.json"
    if g.exists():
        gt = json.load(open(g))
        c = gt.get("container", {})
        prov = gt.get("provenance", {})
        row["container"] = {k: c.get(k) for k in ("kind", "R", "H", "capacity_ml")}
        row["items"] = [{"id": it["id"], "mesh": it.get("asset_id"), "name": it["name"], "category": it.get("category"),
                         "volume_ml": round(float(it["volume_ml"]), 3), "mass_g": it.get("mass_g"), "kcal": it.get("kcal")} for it in gt["items"]]
        row["n_items"] = len(gt["items"])
        row["total_volume_ml"] = round(float(gt["total_volume_ml"]), 3) if "total_volume_ml" in gt else round(sum(i["volume_ml"] for i in row["items"]), 3)
        row["seed_provenance"] = prov.get("seed")
        rc = prov.get("recipe")                                 # what the generator actually applied (synth.simv2): absent for v1 scenes
        row["recipe"] = rc["name"] if rc else "v1"
        row["recipe_flags"] = rc["flags"] if rc else []
        row["recipe_mismatch"] = bool(ginfo.get("recipe") and ginfo.get("recipe") != row["recipe"])   # requested v2 but a v1 scan came out (or the reverse)
        row["scene_index"] = prov.get("scene_index")
        row["mesh_only"] = prov.get("mesh_only")
        try:                                                    # contact graph as in the segbench manifest
            if a.scripts_dir:
                sys.path.insert(0, a.scripts_dir)
            import segb_manifest as sm
            from synth.qa_common import SceneData
            pairs = sm.contacts(SceneData(scan), [it["id"] for it in gt["items"]])
            row["n_contact_pairs"] = sum(p["touch"] for p in pairs)
            row["min_pair_gap_mm"] = min((p["dist_mm"] for p in pairs), default=None)
        except Exception as e:                                  # contacts are a convenience; never block the manifest
            row["contacts_error"] = repr(e)[:200]
    if a.status == "accepted":
        vs = a.variants.split(",") if a.variants else []
        row["paths"] = {"lidar": str(gen / "scans" / a.sid), "raw": str(gen / "raw" / a.sid), "spec": str(gen / "specs" / a.sid),
                        **{v: str(var / v / a.sid) for v in vs}}
        row["variants_present"] = [v for v in vs if (var / v / a.sid / "gt.json").exists()]
        row["bytes"] = {"lidar": tree_bytes(gen / "scans" / a.sid), "raw": tree_bytes(gen / "raw" / a.sid),
                        **{v: tree_bytes(var / v / a.sid) for v in vs}}
        row["bytes_total"] = sum(row["bytes"].values())
    with open(a.out, "a") as f:
        f.write(json.dumps(row) + "\n")


def cmd_progress(a) -> None:
    rows = [json.loads(l) for l in open(a.manifest)] if Path(a.manifest).exists() else []
    acc = [r for r in rows if r["status"] == "accepted"]
    cnt = {}
    for r in acc:
        cnt[r["split"]] = cnt.get(r["split"], 0) + 1
    now = time.time()
    last_h = sum(1 for r in acc if now - r["t_row"] < 3600)
    gb = sum(r.get("bytes_total", 0) for r in acc) / 1e9
    claims = len([p for p in (Path(a.state) / "claims").iterdir() if p.name.endswith(".a0")]) if (Path(a.state) / "claims").exists() else 0
    n_v2 = sum(r.get("recipe") == "v2" for r in acc)
    print(f"accepted {len(acc)} (v1 {len(acc) - n_v2} v2 {n_v2}; train {cnt.get('train', 0)} val {cnt.get('val', 0)} test {cnt.get('test', 0)}); rejected "
          f"{sum(r['status'] == 'rejected' for r in rows)}; gen_failed {sum(r['status'] == 'gen_failed' for r in rows)}; finalize_failed "
          f"{sum(r['status'] == 'finalize_failed' for r in rows)}; {gb:.1f} GB kept; claimed scenes {claims}; accepted in last hour {last_h}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="c", required=True)
    v = sp.add_parser("verdict"); v.add_argument("--qa", required=True); v.add_argument("--sid", required=True); v.set_defaults(f=cmd_verdict)
    r = sp.add_parser("row")
    for k in ("sid", "status", "gen", "qa", "var", "plan", "state", "out"):
        r.add_argument("--" + k, required=True)
    r.add_argument("--attempt", type=int, default=0)
    r.add_argument("--rejected", default=None)
    r.add_argument("--fin-secs", type=float, default=None)
    r.add_argument("--variants", default="")
    r.add_argument("--scripts-dir", default=None)
    r.set_defaults(f=cmd_row)
    p = sp.add_parser("progress"); p.add_argument("--manifest", required=True); p.add_argument("--state", required=True); p.set_defaults(f=cmd_progress)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
