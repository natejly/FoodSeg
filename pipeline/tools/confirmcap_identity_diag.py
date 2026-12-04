"""CONFIRM capture: diagnostic of the sensor_identity / pose_identity QA failures (numbers only: gt.json config blocks and frames.jsonl pose records; no image, no depth, no mask)."""
import json, glob, math, sys
from pathlib import Path
S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"; C = f"{S}/confirmcap"; N = f"{S}/nightgen2/gen"
from eval import confirmcap as K

def diff(a, b, path=""):
    """-> (max abs diff, max rel diff, [non-numeric / structural mismatches])"""
    if isinstance(a, dict) and isinstance(b, dict):
        out = [0.0, 0.0, []]
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out[2].append(f"{path}/{k}: missing in {'stock' if k not in a else 'T2'}"); continue
            d = diff(a[k], b[k], f"{path}/{k}"); out = [max(out[0], d[0]), max(out[1], d[1]), out[2] + d[2]]
        return tuple(out)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            return (0.0, 0.0, [f"{path}: length {len(a)} vs {len(b)}"])
        out = [0.0, 0.0, []]
        for i, (x, y) in enumerate(zip(a, b)):
            d = diff(x, y, f"{path}[{i}]"); out = [max(out[0], d[0]), max(out[1], d[1]), out[2] + d[2]]
        return tuple(out)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        ad = abs(float(a) - float(b)); return (ad, ad / max(abs(float(a)), abs(float(b)), 1e-300), [] if True else [])
    return (0.0, 0.0, [] if a == b else [f"{path}: {str(a)[:30]} vs {str(b)[:30]}"])

rows = {}
for f in sorted(glob.glob(f"{C}/qa/s9*.json")):
    q = json.load(open(f))
    if q["ok"]:
        continue
    bad = [k for k, v in q["checks"].items() if isinstance(v, dict) and v.get("ok") is False]
    if not ({"sensor_identity", "pose_identity"} & set(bad)):
        continue
    sid = q["sid"]
    gs, gt = json.load(open(f"{N}/scans/{sid}/gt.json")), json.load(open(f"{C}/T2/scans/{sid}/gt.json"))
    keys = {}
    for k in K.GT_SAME_KEYS:
        if not K._same(gs.get(k), gt.get(k)):
            d = diff(gs.get(k), gt.get(k), k); keys[k] = {"max_abs": d[0], "max_rel": d[1], "non_numeric": d[2][:3]}
    fs = [json.loads(l) for l in open(f"{N}/scans/{sid}/frames.jsonl") if l.strip()]
    ft = [json.loads(l) for l in open(f"{C}/T2/scans/{sid}/frames.jsonl") if l.strip()][:len(fs)]
    fd = diff(fs, ft, "frames")
    pi = q["checks"].get("pose_identity", {})
    rows[sid] = {"recipe": q["recipe"], "failed_checks": bad, "gt_keys_differ": keys, "frames_shared_max_abs": fd[0], "frames_shared_max_rel": fd[1], "frames_nonnumeric": fd[2][:3],
                 "qa_exported_pose_max_abs_diff": pi.get("exported_pose_max_abs_diff"), "qa_identity_problems": (pi.get("problems") or [])[:2]}
agg = {"n": len(rows), "keys_differing": {}, "max_rel_any_gt_key": max((v["max_rel"] for r in rows.values() for v in r["gt_keys_differ"].values()), default=0.0),
       "max_abs_any_gt_key": max((v["max_abs"] for r in rows.values() for v in r["gt_keys_differ"].values()), default=0.0),
       "max_frames_shared_abs": max((r["frames_shared_max_abs"] for r in rows.values()), default=0.0), "max_frames_shared_rel": max((r["frames_shared_max_rel"] for r in rows.values()), default=0.0),
       "any_nonnumeric": [s for s, r in rows.items() if r["frames_nonnumeric"] or any(v["non_numeric"] for v in r["gt_keys_differ"].values())]}
for r in rows.values():
    for k in r["gt_keys_differ"]:
        agg["keys_differing"][k] = agg["keys_differing"].get(k, 0) + 1
Path(f"{C}/lists/identity_diag.json").write_text(json.dumps({"aggregate": agg, "scenes": rows}, indent=1, sort_keys=True))
print(json.dumps(agg, indent=1, sort_keys=True))
