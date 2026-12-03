"""kcal effect of name3d arms with the crop-naming study's re-pricing scorer (docs/NAME_3D.md; eval.cropname_core.write_arm / kcal_arm, eval.kcal_e2e_plated strict matching).  CPU.

    python -m eval.name3d_kcal --data DATA --split dev|test --out OUT --names tag=PATH/names.json --arms c4.T0.Cj,n5.T1.Cj [--src sam|gt] [--boot 2000]

Every arm's names are placed on the stored `vlm` run's instances (SAM condition: the instance's own name; GT condition: the name of the GT item put on the instance that represents it, as
eval.cropname_score does), the runs are re-priced from the stored volumes, and scored with the study's per-scan / per-item median APE (scene-clustered bootstrap).  N0 (the stored scan-level
names) and ORACLE (true names) are included; paired deltas are vs N0 and vs B0 (c4.T0.Cj).  Unnamed instances keep the stored name for pricing (they are wrong for accuracy).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval import cropname_core as C
from eval import cropname_score as CS
from eval import kcal_e2e_plated as KP


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--split", default="dev", choices=["dev", "test"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--names", nargs="+", required=True, help="tag=path/names.json")
    ap.add_argument("--arms", required=True, help="comma list of arm labels")
    ap.add_argument("--src", default="sam", choices=["sam", "gt"])
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    C.setup_pricing(a.data / "kcal_merged.json")
    sd = C.read_list(a.data)
    scenes = [s for s in sorted(sd) if C.is_dev(s) == (a.split == "dev")]
    rows = {s: C.scene_rows(a.data, s, sd[s]) for s in scenes}
    n0 = {s: {int(i["id"]): i["name"] for i in rows[s]["run"]["items"]} for s in scenes}
    oracle = {s: {**n0[s], **{r["item"]: r["name"] for r in rows[s]["rows"].values() if r["item"] is not None}} for s in scenes}
    reg = {"N0": n0, "ORACLE": oracle}
    for spec in a.names:
        tag, path = spec.split("=", 1)
        data = json.loads(Path(path).read_text()).get(a.src, {})
        for arm in a.arms.split(","):
            if arm in data:
                reg[f"{tag}:{arm}"] = CS.instance_names({s: data[arm].get(s, {}) for s in scenes}, rows, a.src)
    root = a.out / "reprice"
    res, base = {}, {}
    for label, inst in reg.items():
        arm_dir = label.replace(":", "_").replace("/", "_")
        C.write_arm(a.data, root, arm_dir, inst, scenes)
        k = C.kcal_arm(root, arm_dir, a.data, scenes, sd)
        keys = sorted(k["items"])
        kic = [k["items"][x]["k_ape"] for x in keys]
        r = {"scan": KP.boot_stat(k["tot_ape"], k["scenes"], a.boot), "item": KP.boot_stat(kic, [x[0] for x in keys], a.boot), "scan_signed": KP.boot_stat(k["tot_sgn"], k["scenes"], a.boot)}
        res[label] = r
        base[label] = (k, keys)
    out = {}
    for ref in ("N0", next((x for x in reg if x.endswith(":c4.T0.Cj")), None)):
        if ref is None:
            continue
        bk, bkeys = base[ref]
        bs = dict(zip(bk["scenes"], bk["tot_ape"]))
        for label, (k, keys) in base.items():
            if label == ref:
                continue
            ds = dict(zip(k["scenes"], k["tot_ape"]))
            com = [s for s in bk["scenes"] if s in ds]
            ci = [x for x in bkeys if x in k["items"]]
            res[label][f"d_scan_vs_{ref}"] = KP.boot_delta([ds[s] for s in com], [bs[s] for s in com], com, a.boot)
            res[label][f"d_item_vs_{ref}"] = KP.boot_delta([k["items"][x]["k_ape"] for x in ci], [bk["items"][x]["k_ape"] for x in ci], [x[0] for x in ci], a.boot)
    out = {"split": a.split, "src": a.src, "n_scenes": len(scenes), "arms": res}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"kcal_{a.split}_{a.src}.json").write_text(json.dumps(out, default=float))
    f = C.fmt
    L = [f"kcal APE %, median [95 % scene-clustered CI]; {a.split} {a.src} condition, {len(scenes)} scenes", "", "| arm | per-scan | per-item | d scan vs N0 | d item vs N0 | d scan vs B0 | d item vs B0 |", "|---|---|---|---|---|---|---|"]
    for label, r in res.items():
        g = lambda k: f(r[k]) if k in r else "-"
        b0 = [k for k in r if k.startswith("d_scan_vs_") and k.endswith(":c4.T0.Cj")]
        L.append(f"| {label} | {f(r['scan'])} | {f(r['item'])} | {g('d_scan_vs_N0')} | {g('d_item_vs_N0')} | {f(r[b0[0]]) if b0 else '-'} | {f(r[b0[0].replace('scan', 'item')]) if b0 else '-'} |")
    (a.out / f"kcal_{a.split}_{a.src}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
