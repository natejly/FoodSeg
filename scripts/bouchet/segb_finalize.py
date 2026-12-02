"""Helpers of the segbench chain (stdlib only): failing / list / attempts / summary / readme. See segb_stage.sbatch."""
from __future__ import annotations

import argparse
import json
import shutil
import statistics
from collections import defaultdict
from pathlib import Path


def qa_state(scans: Path, qa: Path, n: int, id0: int):
    """-> {sid: (passes, reason)} for every planned id."""
    out = {}
    for i in range(id0, id0 + n):
        sid = f"s{i}"
        if not (scans / sid / "gt.json").exists():
            out[sid] = (False, "not generated")
            continue
        f = qa / f"{sid}.json"
        if not f.exists():
            out[sid] = (False, "no QA result")
            continue
        q = json.load(open(f))
        ok = q.get("status") == "pass"
        out[sid] = (ok, "pass" if ok else f"QA {q.get('status')}: {','.join(q.get('failed') or [])}")
    return out


def cmd_failing(a):
    st = qa_state(Path(a.scans), Path(a.qa), a.n, a.id0)
    Path(a.out).write_text("".join(s + "\n" for s, (ok, _) in st.items() if not ok))


def cmd_list(a):
    st = qa_state(Path(a.scans), Path(a.qa), a.n, a.id0)
    Path(a.out).write_text("".join(s + "\n" for s, (ok, _) in st.items() if ok))


def cmd_attempts(a):
    att = {f.stem[len("attempt_"):]: json.load(open(f)) for f in Path(a.state).glob("attempt_s*.json")}
    Path(a.out).write_text(json.dumps(att, indent=1))


def cmd_summary(a):
    scans, plan = Path(a.scans), json.load(open(a.plan))
    st = qa_state(scans, Path(a.qa), a.n, a.id0)
    strata = {s: k for k, v in plan["strata"].items() for s in v}
    man = json.load(open(a.manifest))["scenes"] if Path(a.manifest).exists() else {}
    kinds = {}
    for sid in st:
        g = scans / sid / "gt.json"
        kinds[sid] = json.load(open(g))["container"]["kind"] if g.exists() else "unknown"
    cnt = defaultdict(lambda: [0, 0])
    for sid, (ok, _) in st.items():
        for key in (("stratum", strata.get(sid, "?")), ("kind", kinds[sid])):
            cnt[key][1] += 1
            cnt[key][0] += ok
    L = ["# segbench QA summary", "", f"{sum(ok for ok, _ in st.values())} of {len(st)} planned scenes pass the QA gate and are in scenes.txt.", "",
         "| group | pass / planned |", "|---|---|"]
    L += [f"| {k[0]} = {k[1]} | {v[0]} / {v[1]} |" for k, v in sorted(cnt.items())]
    mins = {sid: min((p["dist_mm"] for p in m["pair_distances_mm"]), default=None) for sid, m in man.items()}
    vals = sorted(v for v in mins.values() if v is not None)
    L += ["", "## Minimum item-item gap per scene (mm, nearest GT surface samples; upper bound of the true gap by ~1-2 mm)", ""]
    if vals:
        q = lambda f: vals[min(len(vals) - 1, int(f * len(vals)))]
        L += [f"n = {len(vals)}; min {vals[0]}, p25 {q(.25)}, median {statistics.median(vals)}, p75 {q(.75)}, max {vals[-1]}; "
              f"scenes with min gap <= 1.5 mm: {sum(v <= 1.5 for v in vals)}", "", "| stratum | kind | n | median min gap | scenes <= 1.5 mm |", "|---|---|---|---|---|"]
        grp = defaultdict(list)
        for sid, v in mins.items():
            if v is not None:
                grp[(man[sid]["stratum"], man[sid]["kind"])].append(v)
        L += [f"| {s} | {k} | {len(v)} | {statistics.median(v)} | {sum(x <= 1.5 for x in v)} |" for (s, k), v in sorted(grp.items())]
    else:
        L += ["no passing scenes"]
    L += ["", "## Dropped scenes", ""]
    drop = [(s, r) for s, (ok, r) in st.items() if not ok]
    L += [f"- {s} ({strata.get(s, '?')}, {kinds[s]}): {r}" for s, r in drop] or ["none"]
    Path(a.out).write_text("\n".join(L) + "\n")
    pics = Path(a.pics)
    pics.mkdir(parents=True, exist_ok=True)
    for sid, (ok, _) in st.items():
        fr = sorted((scans / sid / "rgb").glob("*.jpg"))
        if ok and fr:
            shutil.copy(fr[len(fr) // 3], pics / f"{sid}.jpg")


def cmd_readme(a):
    ids = Path(a.scenes).read_text().split()
    code = Path(a.code)
    commit = (code / "COMMIT").read_text().strip() if (code / "COMMIT").exists() else "unknown"
    P = "/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench"
    L = f"""# segbench: 3D segmentation stress benchmark (synthetic)

{len(ids)} QA-passing scenes of 60 planned (s902000-s902059). Code commit {commit} (deployed at {code}).
Missing dumps at the time of writing: {a.missing.strip() or 'none'}.

- Strata (15 planned each): mixed s902000-14, duplicates s902015-29, lookalike s902030-44 (crowded layout, items in or near contact, planned by scripts/bouchet/segbench/plan.json), sparse s902045-59 (sparse layout, 2-4 items). Half plates, half bowls (--mesh-dish alternate).
- Generation: MetaFood3D meshes only (--mesh-only), hard preset, MPM settle 2.0 s, 24 views, 128 spp, iphone_v2 noise, seed 902 (regeneration rounds use seed 902+1000*round, same scene id/plan). Crowded hull gap: GAP="{a.gap}" mm (chosen from the test2 measurement, see STATUS.md).
- QA: python -m synth.qa_gate (interpenetration, floating, visibility ...); failing scenes regenerated up to 3 rounds; the rest dropped (qa_summary.md).
- Outputs in {P}: scenes.txt (ids), manifest.json (scorer shape: stratum, kind, contacts, scan_dir, items, qa), qa_summary.md, pics/, dump/food_stock/segbench and dump/single_stock/segbench (SAM 3 stock dumps, generic prompt "food" resp. "single food item", all oracle names + container + clutter prompts, floor 0.05). Scenes: /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/segbench/scans.
- Commands: bash scripts/bouchet/segb_chain.sh <code dir> "<gap>" (stages in scripts/bouchet/segb_stage.sbatch: gen, qa, regen x3, finalize, dump, final); scorer pipeline/eval/segbench_score.py.
"""
    Path(a.out).write_text(L)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="c", required=True)
    for name, fn, args in [("failing", cmd_failing, "scans qa n id0 out"), ("list", cmd_list, "scans qa n id0 out"), ("attempts", cmd_attempts, "state out"),
                           ("summary", cmd_summary, "scans qa manifest scenes plan n id0 out pics"), ("readme", cmd_readme, "out code gap missing scenes")]:
        p = sp.add_parser(name)
        for x in args.split():
            p.add_argument("--" + x, type=int if x in ("n", "id0") else str, default=(60 if x == "n" else 902000 if x == "id0" else ""))
        p.set_defaults(f=fn)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
