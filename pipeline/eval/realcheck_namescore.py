"""realcheck 3(f) scoring (local, stdlib): exact-name accuracy of the VLM naming arms on the REAL items.

    python -m eval.realcheck_namescore --naming gpu/naming.json --crops gpu/crops_dim/real/names.json [--crops-plain gpu/crops_plain/real/names.json] --cands gpu/crops_dim/real/cands.json --truth gpu/bundle_truth.json --out results/realcheck/naming_summary.json

Arms: N0 / RM (eval.realcheck_gpu name: adopted scan-level namer with 2 full frames; run_meal's crop-around-the-footprint path with 3 frames, vote; per scan the answer is a LIST of names, an item counts as right when its
true name is in the list: set recall), and the frozen per-instance crop-naming arms of docs/CROP_NAMING.md (O-dim-j, O-dim-sc, C-dim-a30 and C-dim-a10 from eval.cropname_run; one name per instance, exact match
after lower-casing / singularising).  Truth: kiwi and sweet potato (weighed).  N = number of scored items (2 per scan, 2 scans = 4) and, for RM, 6 frame-set repeats.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def norm(n):
    return " ".join(w[:-1] if w.endswith("s") and not w.endswith("ss") else w for w in str(n or "").lower().replace("-", " ").replace("_", " ").split())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--naming", type=Path, required=True)
    ap.add_argument("--crops", type=Path, nargs="*", default=[])
    ap.add_argument("--cands", type=Path, nargs="*", default=[])
    ap.add_argument("--truth", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    truth = json.loads(a.truth.read_text())
    out = {"scan_level": {}, "instance": {}, "shortlist_contains_truth": {}}
    nm = json.loads(a.naming.read_text())
    for arm in ("N0", "RM"):
        hit = tot = 0
        extra = 0
        for r in nm:
            for row in r["arms"][arm]:
                got = [norm(x) for x in row["names"]]
                for t in r["truth"]:
                    tot += 1
                    hit += norm(t) in got
                extra += len([g for g in got if g not in {norm(t) for t in r["truth"]}])
        out["scan_level"][arm] = {"items_scored": tot, "right": hit, "accuracy_pct": 100 * hit / tot, "extra_wrong_names": extra, "runs": sum(len(r["arms"][arm]) for r in nm)}
    for k, cp in enumerate(a.crops):
        names = json.loads(cp.read_text())["sam"]
        tag = cp.parent.parent.name
        for arm, per in names.items():
            if arm == "S":
                out.setdefault("scene_list", {})[tag] = per
                continue
            rows = []
            for scene, d in per.items():
                for key, name in d.items():
                    rows.append({"scene": scene, "key": key, "name": name, "truth": truth[scene][key], "exact": norm(name) == norm(truth[scene][key])})
            out["instance"][f"{tag}:{arm}"] = {"N": len(rows), "right": sum(r["exact"] for r in rows), "accuracy_pct": 100 * sum(r["exact"] for r in rows) / max(len(rows), 1), "rows": rows}
    for cf in a.cands:
        c = json.loads(cf.read_text())["sam"]
        tag = cf.parent.parent.name
        for arm, per in c.items():
            if not arm.startswith("C-"):
                continue
            rows = [(scene, key, truth[scene][key] in [norm(x) for x in lst] or truth[scene][key] in lst, len(lst)) for scene, d in per.items() for key, lst in d.items()]
            out["shortlist_contains_truth"][f"{tag}:{arm}"] = {"N": len(rows), "contains": sum(r[2] for r in rows), "list_sizes": [r[3] for r in rows]}
    a.out.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: ({a_: {x: y for x, y in v.items() if x != "rows"} for a_, v in d.items()} if isinstance(d, dict) else d) for k, d in out.items()}, indent=1))


if __name__ == "__main__":
    main()
