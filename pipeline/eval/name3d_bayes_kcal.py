"""G3: top-k posterior names with probabilities passed to the calorie stage; expected-kcal version next to the single-name version (docs/NAME_3D.md A4).  CPU.

    python -m eval.name3d_bayes_kcal --data DATA --post posteriors_top10.json --arm G1.both --split dev --src sam|gt --out OUT [--topk 5] [--boot 2000]

For every rank r < k the stored `vlm` runs are re-priced with the r-th posterior name of every instance (eval.cropname_core.write_arm: volumes unchanged, mass / kcal re-priced through the
L1b table lookups); the expected item mass and kcal are sum_r p_r x value_r with the posterior probabilities renormalised over the top-k.  Scored with the study's strict-matching e2e scorer
(per-scan total and per-item median APE, scene-clustered bootstrap), next to the single-name (rank 0) version, N0 and the ORACLE names.  GT condition: the name of a GT item is placed on
the instance that represents it (as eval.cropname_score does).
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

import numpy as np

from eval import cropname_core as C
from eval import kcal_e2e_plated as KP


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--post", type=Path, required=True)
    ap.add_argument("--arm", default="G1.both")
    ap.add_argument("--split", default="dev", choices=["dev", "test"])
    ap.add_argument("--src", default="sam", choices=["sam", "gt"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--topk", type=int, default=5)
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    C.setup_pricing(a.data / "kcal_merged.json")
    sd = C.read_list(a.data)
    scenes = [s for s in sorted(sd) if C.is_dev(s) == (a.split == "dev")]
    rows = {s: C.scene_rows(a.data, s, sd[s]) for s in scenes}
    post = json.loads(a.post.read_text())
    P: dict = {}                                       # (scene, instance key) -> (labels, probs renormalised over the top-k)
    for k, v in post.items():
        arm, src, scene, key = k.split("|")
        if arm == a.arm and src == a.src and scene in rows:
            p = np.array(v["p"][: a.topk], float)
            P[(scene, key)] = (v["labels"][: a.topk], p / p.sum())

    def inst_of(scene: str, key: str):
        """item id of the stored run that carries this instance's name: sam -> the item itself, gt -> the instance representing GT item `key`."""
        if a.src == "sam":
            return int(key)
        r = rows[scene]["rows"].get(int(key))
        return None if r is None or r["item"] is None else r["item"]

    root = a.out / "reprice"
    arms = {}
    n0 = {s: {int(i["id"]): i["name"] for i in rows[s]["run"]["items"]} for s in scenes}
    oracle = {s: {**n0[s], **{r["item"]: r["name"] for r in rows[s]["rows"].values() if r["item"] is not None}} for s in scenes}
    for lab, inst in (("N0", n0), ("ORACLE", oracle)):
        C.write_arm(a.data, root, lab, inst, scenes)
        arms[lab] = KP.load_arm(root, lab, "kcalgoal", {s: sd[s] for s in scenes})
    for r in range(a.topk):
        inst = {s: {} for s in scenes}
        for (scene, key), (labs, p) in P.items():
            it = inst_of(scene, key)
            if it is not None and r < len(labs):
                inst[scene][it] = labs[r]
        C.write_arm(a.data, root, f"rank{r}", inst, scenes)
        arms[f"rank{r}"] = KP.load_arm(root, f"rank{r}", "kcalgoal", {s: sd[s] for s in scenes})
    # expected version: item kcal / mass = sum_r p_r value_r (the representing instance of every GT row)
    exp = copy.deepcopy(arms["rank0"])
    for s, rec in exp.items():
        for row in rec["rows"]:
            r_ = rows[s]["rows"][row["gid"]]
            it = r_["item"]
            if it is None or row["pred"] is None:
                continue
            key = str(it) if a.src == "sam" else str(row["gid"])
            if (s, key) not in P:
                continue
            labs, p = P[(s, key)]
            for fld in ("k", "m"):
                vals = []
                for r in range(len(labs)):
                    pr = arms[f"rank{r}"][s]["rows"]
                    pr = next(x for x in pr if x["gid"] == row["gid"])["pred"]
                    vals.append(0.0 if pr is None or pr[fld] is None else pr[fld])
                row["pred"][fld] = float(np.dot(p, vals))
    arms["expected"] = exp
    res, base = {}, {}
    for lab, recs in arms.items():
        keep = {s: r for s, r in recs.items() if r["kcal_ok"]}
        v = KP.arm_values(keep, "")
        keys = sorted(v["items"])
        kic = [v["items"][x]["k_ape"] for x in keys]
        res[lab] = {"scan": KP.boot_stat(v["tot_ape"], v["scenes_k"], a.boot), "item": KP.boot_stat(kic, [x[0] for x in keys], a.boot), "scan_signed": KP.boot_stat(v["tot_sgn"], v["scenes_k"], a.boot)}
        base[lab] = (v, keys)
    for ref in ("rank0", "N0"):
        bv, bkeys = base[ref]
        bs = dict(zip(bv["scenes_k"], bv["tot_ape"]))
        for lab, (v, keys) in base.items():
            if lab == ref:
                continue
            ds = dict(zip(v["scenes_k"], v["tot_ape"]))
            com = [x for x in bv["scenes_k"] if x in ds]
            ci = [x for x in bkeys if x in v["items"]]
            res[lab][f"d_scan_vs_{ref}"] = KP.boot_delta([ds[x] for x in com], [bs[x] for x in com], com, a.boot)
            res[lab][f"d_item_vs_{ref}"] = KP.boot_delta([v["items"][x]["k_ape"] for x in ci], [bv["items"][x]["k_ape"] for x in ci], [x[0] for x in ci], a.boot)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"kcal_G3_{a.arm}_{a.split}_{a.src}.json").write_text(json.dumps(res, default=float))
    f = C.fmt
    L = [f"G3 expected kcal vs single name ({a.arm}, {a.split}, {a.src}); kcal APE %, median [95 % scene-clustered CI]", "", "| arm | per-scan | per-item | d scan vs rank0 | d item vs rank0 | d scan vs N0 | d item vs N0 |", "|---|---|---|---|---|---|---|"]
    for lab in ("N0", "rank0", "expected", "ORACLE") + tuple(f"rank{r}" for r in range(1, a.topk)):
        r = res[lab]
        g = lambda k: f(r[k]) if k in r else "-"
        L.append(f"| {lab} | {f(r['scan'])} | {f(r['item'])} | {g('d_scan_vs_rank0')} | {g('d_item_vs_rank0')} | {g('d_scan_vs_N0')} | {g('d_item_vs_N0')} |")
    (a.out / f"kcal_G3_{a.arm}_{a.split}_{a.src}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
