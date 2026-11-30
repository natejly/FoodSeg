#!/bin/bash
# v6 readiness (seg-upgrade Task 2): file sanity of the 150 v6 scenes on scratch + leakage three ways. CPU only, reads gt.json/spec.json/file names; opens no render, no mask.
#   usage: bash seg_v6_prep.sh CODE_DIR      (CODE_DIR = any tree holding pipeline/, e.g. $PROJ/seg_upgrade/code_d98b8a25)
# Output: stdout (tee it to results/seg_upgrade/v6/readiness.txt)
set -euo pipefail
CODE=${1:?}; P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv6/heldout
LISTV=${LISTV:-$P/seg_upgrade/splits/v6.txt}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
python - "$LISTV" "$S" "$P/sam3_lora/splits" <<'PY'
import json, sys, glob, os, collections
from pathlib import Path
from eval import v5_split
from eval.sam3_lora import split_check as sc
lst, S, SP = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rows = sc.read_list(lst)
print("== FILE SANITY (scratch)", S)
ids = [Path(d).name for _, d in rows]
exp = [f"s{7000+i:06d}" for i in range(150)]
print("list rows", len(rows), "ids == s007000..s007149:", ids == exp, "all tag v6h:", {t for t, _ in rows} == {"v6h"})
bad, nfr, cnt = [], collections.Counter(), collections.Counter()
for t, d in rows:
    d = Path(d); g = json.loads((d / "gt.json").read_text())
    nrgb = len(list((d / "rgb").glob("*")));  ndep = len(list((d / "depth").glob("*"))); ncon = len(list((d / "conf").glob("*")))
    nm = len(list((d / "gt" / "masks").glob("*"))); nfr[(nrgb, ndep, ncon)] += 1; cnt["mask_files"] += nm
    sp = d.parent.parent / "specs" / d.name / "spec.json"
    ok = nrgb == 24 and ndep == 24 and ncon == 24 and nm > 0 and sp.exists() and g["items"] and (d / "frames.jsonl").exists() and (d / "meta.json").exists() and not d.name.endswith(".tmp")
    if not ok: bad.append(d.name)
print("(rgb, depth, conf) file counts per scene:", dict(nfr), "| scenes failing file checks:", bad, "| total mask files", cnt["mask_files"])
print("stray .tmp scene dirs:", [p.name for p in S.glob("scans/*.tmp")], "| total scans dirs:", len(list(S.glob("scans/s*"))))
rep = json.loads((S / "batch_report.json").read_text()) if (S / "batch_report.json").exists() else None
print("batch_report failed:", rep and rep.get("failed"), "skipped:", rep and rep.get("skipped"))
print()
print("== LEAKAGE")
tr, va, dv = sc.read_list(SP / "train.txt"), sc.read_list(SP / "val.txt"), sc.read_list(SP / "dev.txt")
print("adapter-side lists (sam3_lora/splits): train", len(tr), "val", len(va), "dev", len(dv), "| train tags", dict(collections.Counter(t for t, _ in tr)), "| dev tags", dict(collections.Counter(t for t, _ in dv)))
inv = {}
for r in tr + va + dv + rows:
    inv[sc.sid(*r)] = v5_split.scene_record(Path(r[1]))
# 1) + 2) + test-vs-dev: split_check.check = mesh / procedural generator / meal template overlap, train+val vs test and dev vs test, plus scene-id overlap; raises LeakageError
try:
    res = sc.check([sc.sid(*r) for r in tr], [sc.sid(*r) for r in va], [sc.sid(*r) for r in dv], [sc.sid(*r) for r in rows], inv=inv)
    print("[1-2] split_check.check (train, val, dev vs v6h): PASS\n", json.dumps(res, indent=1))
except sc.LeakageError as e:
    print("[1-2] split_check.check: LEAKAGE", e); res = None
# mesh/proc/template sets for the record
for name, ts in (("train+val", tr + va), ("dev", dv)):
    tags = {"a": [inv[sc.sid(*r)] for r in ts], "t": [inv[sc.sid(*r)] for r in rows]}
    txt, o = v5_split.overlap_report(tags, ["a"], ["t"]); print(f"[table] v6h vs {name}\n" + txt)
# 3) seeds / scene indices of the generator: v6 vs everything the adapter saw or was tuned on
def prov(d):
    g = json.loads((Path(d) / "gt.json").read_text()).get("provenance") or {}
    return g.get("seed"), g.get("scene_index"), (Path(d).name)
pv = [prov(d) for _, d in rows]; pa = [prov(d) for _, d in tr + va + dv]
seeds_a = collections.Counter(s for s, _, _ in pa); seeds_v = collections.Counter(s for s, _, _ in pv)
names_a = {n for _, _, n in pa}; names_v = {n for _, _, n in pv}
pairs_a = {(s, i) for s, i, _ in pa}; pairs_v = {(s, i) for s, i, _ in pv}
print("[3] generator seeds: v6", dict(seeds_v), "| adapter-side", dict(seeds_a))
print("    seed overlap:", sorted(set(seeds_v) & set(seeds_a), key=str), "| (seed, scene_index) pair overlap:", len(pairs_a & pairs_v), "| bare scene-name overlap:", len(names_a & names_v), "(names repeat across sets by design; ids are tag/name)")
print("    scene_index range v6", min(i for _, i, _ in pv), max(i for _, i, _ in pv), "| adapter-side", min(i for _, i, _ in pa if i is not None), max(i for _, i, _ in pa if i is not None))
fatal = (res is None) or bool(pairs_a & pairs_v)   # a shared bare seed is reported; only a shared (seed, scene_index) pair or scene id would reproduce a scene
print("\nLEAKAGE RESULT:", "FAIL" if fatal else "PASS (zero mesh / generator / template overlap vs train, val, dev; no (seed, scene_index) overlap)")
sys.exit(1 if fatal else 0)
PY
