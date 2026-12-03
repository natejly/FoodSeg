"""Scores crop-naming arms (docs/CROP_NAMING.md): name accuracy, name-to-instance accuracy, kcal effect, paired deltas vs N0.  CPU, local or cluster.

    python -m eval.cropname_score --data DATA --split dev|test|all --out OUT --names tag=PATH [tag=PATH ...] [--boot 2000] [--cache kcal_cache.json]

--names: tag=path to a run dir's names.json ({mask_src: {arm: {scene: {key: name}}}}, cropname_run).  Row label of an arm: <tag>:<mask_src>:<arm>.
Built-in arms: N0 (the stored vlm names; nothing recomputed), ORACLE (true name on every instance that represents a GT item; stored name elsewhere: the ceiling of any namer on these masks).
mask_src gt arms name GT items directly (the render CONTROL): accuracy is per GT item; their kcal effect is the GT-crop name placed on the pipeline instance that represents that GT item.
Metrics: see eval.cropname_core (exact / row / price over the scored GT items, scene-clustered bootstrap).  kcal: eval.kcal_e2e_plated strict matching on re-priced stored runs.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import cropname_core as C
from eval import kcal_e2e_plated as KP


def instance_names(arm: dict, rows: dict, src: str) -> dict:
    """{scene: {item id: name}} on the pipeline instances.  sam arms are already per item; gt arms (keyed by GT id) are placed on the instance that represents the GT item."""
    if src == "sam":
        return {s: {int(k): v for k, v in d.items() if v} for s, d in arm.items()}
    out = {}
    for s, d in arm.items():
        out[s] = {}
        for g, r in rows[s]["rows"].items():
            if r["item"] is not None and d.get(str(g)):
                out[s][r["item"]] = d[str(g)]
    return out


def acc_records(arm: dict, rows: dict, src: str, scenes: list[str]) -> list[dict]:
    if src == "sam":
        return C.name_records({s: {int(k): v for k, v in d.items()} for s, d in arm.items()}, rows, scenes)
    ident = {s: {"rows": {g: {"item": g, "name": r["name"]} for g, r in rows[s]["rows"].items()}} for s in scenes}
    return C.name_records({s: {int(k): v for k, v in arm.get(s, {}).items()} for s in scenes}, ident, scenes)


ENS = {"E-O3": ["O-plain-j", "O-dim-j", "O-mark-j"], "E-C3": ["C-plain-c", "C-dim-c", "C-mark-c"],
       "E-6": ["C-dim-c", "O-dim-j", "C-plain-c", "O-plain-j", "C-mark-c", "O-mark-j"]}


def ensemble(arms: dict[str, dict], members: list[str]) -> dict:
    """Majority (cropname_arms.vote) over the members' names per instance; the first member's name wins ties."""
    from eval import cropname_arms as A
    if any(m not in arms for m in members):
        return {}
    out = {}
    for s in arms[members[0]]:
        out[s] = {}
        for k in arms[members[0]][s]:
            names = [arms[m].get(s, {}).get(k) for m in members]
            out[s][k] = A.vote(names[0], names[1:])
    return out


def load_arms(specs: list[str]) -> dict[str, tuple[str, dict]]:
    out = {}
    for sp in specs:
        tag, path = sp.split("=", 1)
        for src, arms in json.loads(Path(path).read_text()).items():
            for arm, d in arms.items():
                if arm != "S":
                    out[f"{tag}:{src}:{arm}"] = (src, d)
            for e, members in ENS.items():
                d = ensemble(arms, members)
                if d:
                    out[f"{tag}:{src}:{e}"] = (src, d)
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--names", nargs="*", default=[])
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--cache", type=Path, default=None)
    ap.add_argument("--only", default=None, help="comma list of substring filters on arm labels")
    a = ap.parse_args(argv)
    C.setup_pricing(a.cache or a.data / "kcal_merged.json")
    sd = C.read_list(a.data)
    scenes = [s for s in sorted(sd) if a.split == "all" or (C.is_dev(s) == (a.split == "dev"))]
    rows = {s: C.scene_rows(a.data, s, sd[s]) for s in scenes}
    arms = load_arms(a.names)
    if a.only:
        arms = {k: v for k, v in arms.items() if any(o in k for o in a.only.split(","))}
    n0 = {s: {int(i["id"]): i["name"] for i in rows[s]["run"]["items"]} for s in scenes}
    oracle = {s: {**n0[s], **{r["item"]: r["name"] for r in rows[s]["rows"].values() if r["item"] is not None}} for s in scenes}
    reg: dict[str, dict] = {"N0": {"src": "sam", "recs": C.name_records(n0, rows, scenes), "inst": n0},
                            "ORACLE": {"src": "sam", "recs": C.name_records(oracle, rows, scenes), "inst": oracle}}
    for label, (src, d) in arms.items():
        have = [s for s in scenes if s in d]
        if len(have) < len(scenes):
            print("WARNING", label, "covers", len(have), "of", len(scenes), "scenes; missing scenes count as unnamed")
        recs = acc_records(d, rows, src, scenes)
        inst = instance_names({s: d.get(s, {}) for s in scenes}, rows, src)
        # instances without an answer keep the stored name for pricing (they are scored as wrong for accuracy)
        inst = {s: {**{}, **inst.get(s, {})} for s in scenes}
        reg[label] = {"src": src, "recs": recs, "inst": inst}
    root = a.out / "reprice"
    results = {}
    base_k = None
    for label, r in reg.items():
        arm_dir = label.replace(":", "_").replace("/", "_")
        C.write_arm(a.data, root, arm_dir, r["inst"], scenes)
        k = C.kcal_arm(root, arm_dir, a.data, scenes, sd)
        keys = sorted(k["items"])
        kic = [k["items"][x]["k_ape"] for x in keys]
        res = {"n_scenes": len(scenes), "n_items": len(r["recs"]), "src": r["src"],
               **{f: C.acc_ci(r["recs"], f, a.boot) for f in ("exact", "row", "price")},
               "set_recall": C.acc_ci(r["recs"], "in_set", a.boot) if label == "N0" else None,
               "kcal_scan": KP.boot_stat(k["tot_ape"], k["scenes"], a.boot), "kcal_item": KP.boot_stat(kic, [x[0] for x in keys], a.boot),
               "kcal_scan_signed": KP.boot_stat(k["tot_sgn"], k["scenes"], a.boot)}
        results[label] = {"res": res, "k": k, "keys": keys}
        if label == "N0":
            base_k = (k, keys)
    base_recs = reg["N0"]["recs"]
    for label, r in results.items():
        if label == "N0":
            continue
        k, keys = r["k"], r["keys"]
        bk, bkeys = base_k
        # paired over the same scenes / items (every arm covers all scenes of the split)
        ds = dict(zip(k["scenes"], k["tot_ape"]))
        bs = dict(zip(bk["scenes"], bk["tot_ape"]))
        com = [s for s in bk["scenes"] if s in ds]
        r["res"]["d_kcal_scan"] = KP.boot_delta([ds[s] for s in com], [bs[s] for s in com], com, a.boot)
        ci = [x for x in bkeys if x in k["items"]]
        r["res"]["d_kcal_item"] = KP.boot_delta([k["items"][x]["k_ape"] for x in ci], [bk["items"][x]["k_ape"] for x in ci], [x[0] for x in ci], a.boot)
        for f in ("exact", "row", "price"):
            r["res"]["d_" + f] = C.paired_acc_delta(reg[label]["recs"], base_recs, f, a.boot)
    # strata for the baseline and every arm: container, density of scene, per food
    strata = {}
    cont = {s: ("plate" if json.loads((sd[s] / "gt.json").read_text())["container"]["kind"] == "plate" else "bowl") for s in scenes}
    for label in reg:
        recs = reg[label]["recs"]
        g = {}
        for gname, sel in (("sparse", lambda s: s.startswith("s901")), ("crowded", lambda s: not s.startswith("s901")),
                           ("plate", lambda s: cont[s] == "plate"), ("bowl", lambda s: cont[s] == "bowl")):
            rr = [x for x in recs if sel(x["scene"])]
            if rr:
                g[gname] = {"n_items": len(rr), "exact": C.acc_ci(rr, "exact", a.boot), "price": C.acc_ci(rr, "price", a.boot)}
        food = {}
        for nm in sorted({x["true"] for x in recs}):
            rr = [x for x in recs if x["true"] == nm]
            food[nm] = {"n": len(rr), "exact": float(np.mean([x["exact"] for x in rr])), "price": float(np.mean([x["price"] for x in rr]))}
        strata[label] = {"groups": g, "food": food}
    out = {"split": a.split, "n_scenes": len(scenes), "arms": {k: v["res"] for k, v in results.items()}, "strata": strata,
           "records": {k: reg[k]["recs"] for k in reg}}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"score_{a.split}.json").write_text(json.dumps(out, default=float))
    (a.out / f"score_{a.split}.md").write_text(to_md(out))
    print(to_md(out))


def to_md(out: dict) -> str:
    f = C.fmt
    L = [f"split {out['split']}: {out['n_scenes']} scenes.  accuracy % [95 % scene-clustered CI]; kcal APE medians %; deltas vs N0 (accuracy: mean difference in points; kcal: difference of medians)", "",
         "| arm | items | exact | row | price | kcal scan | kcal item | d exact | d price | d kcal scan | d kcal item |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for lab, r in out["arms"].items():
        d = lambda k: (f(r[k], 1, True) if k in r and k.startswith("d_") and k in ("d_exact", "d_row", "d_price") else (f(r[k], 1) if k in r else "-"))
        L.append(f"| {lab} | {r['n_items']} | {f(r['exact'], 1, True)} | {f(r['row'], 1, True)} | {f(r['price'], 1, True)} | {f(r['kcal_scan'])} | {f(r['kcal_item'])} | "
                 f"{d('d_exact')} | {d('d_price')} | {d('d_kcal_scan')} | {d('d_kcal_item')} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
