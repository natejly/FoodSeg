"""Robustness experiment 1: stratify the dev replays (C0, C1, C3) by scene condition. CPU only, reads existing run JSONs.
    cd pipeline && OMP_NUM_THREADS=4 python ../results/robustness/strata.py  -> results/robustness/strata_out.json
Strict metric = eval.honest_metric.scene_rows (missed / merged-away = 100 %). Bootstrap = repo's scene-clustered (eval.honest_metric.boot_median, eval.sam3_lora.score.boot_mean, eval.synthstack_report.boot).
"""
import json, glob, sys, collections
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline"))
from eval.honest_metric import scene_rows, ape, boot_median
from eval.sam3_lora.score import boot_mean, ov_for
from eval.synthstack_report import boot
from eval.samlift_report import gt_rows

ROOT = Path(__file__).resolve().parents[2] / "results"
DEV = ROOT / "seg_upgrade/cluster_pull_2026-11-29/dev06ff8224"
B = 10000
ARMS = ["C0", "C1", "C3"]

inv = {(k, r["scene"]): r for k, v in json.load(open(ROOT / "synth_v5/inventory_existing.json")).items() for r in v}


def hdri_cls(h):
    if h == "none": return "none"
    return "studio" if ("studio" in h or "kominka" in h) else "room"


def table_cls(t):
    if t == "plain": return "plain"
    if t in ("stretch_poplin", "cotton_jersey", "hessian_380", "rough_linen"): return "textile"
    if any(s in t for s in ("concrete", "plaster")): return "stone/plaster"
    return "wood"


def load(arm):
    runs = {}
    for f in sorted(glob.glob(str(DEV / "runs" / arm / "*" / "*.json"))):
        j = json.load(open(f)); runs[f"{j['set']}:{j['scene']}"] = j
    return runs


def build(arm, runs):
    """one record per scored GT item; arm-dependent: ape, own, est ratio; scene-level: dish ape"""
    recs = []
    for scn, j in runs.items():
        s_, f_ = scn.split(":")
        ov = ov_for(DEV / "ov", arm, scn)
        rows, _ = scene_rows(j, scn, ov=ov, require_source=True)
        gts = {g["id"]: g for g in j["gt_match"]["gt_items"]}
        stat = {g["gid"]: g["status"] for g in gt_rows(j, scn)}
        meta = inv[(j["set"], j["scene"])]
        inv_items = meta["items"]
        sc_ids = [g["id"] for g in j["gt_match"]["gt_items"] if g["scored"]]
        n_sc = len(sc_ids)
        h = [i["hull_feat"] for i in j["items"] if i.get("hull_feat") and "elev_lo" in i["hull_feat"]]
        elev = float(np.mean([x["elev_lo"] for x in h])) if h else np.nan
        hold = j["support"]["pose_correct"]["refine"]["hold_rms0_mm"]
        st = j["gt_match"]["scored_total_ml"]
        dish = float(ape(sum(float(i.get("volume_ml") or 0) for i in j["items"]), st)) if st else np.nan
        vols = sorted(r["vol"] for r in rows)
        for r in rows:
            g = gts[r["gid"]]; pos = [x["id"] for x in j["gt_match"]["gt_items"]].index(r["gid"])
            recs.append(dict(scn=scn, gid=r["gid"], vol=r["vol"], est=r["est"], missed=r["missed"],
                             ape=100.0 if r["missed"] else float(ape(r["est"], r["vol"])), own=float(stat[r["gid"]] == "matched"),
                             n_items=n_sc, dish=meta["dish"], hdri=hdri_cls(meta["hdri"]), table=table_cls(meta["table"]),
                             scanned="gso dish" if meta["dish_scanned"] else "plain dish", set=j["set"], elev=elev, hold=hold, dish_ape=dish,
                             kind=inv_items[pos]["kind"], source="nv3d mesh" if g["source"] == "nv3d" else "procedural", touch=g["touch"]))
    return recs


def terc(vals, names, scene_level=True):
    """tertile labels; for scene-level covariates tertiles over scenes"""
    q = np.nanpercentile(vals, [100 / 3, 200 / 3])
    return [names[0] if v <= q[0] else names[1] if v <= q[1] else names[2] for v in vals], q


def summarize(recs, key, order, dish=True):
    out = {}
    sc = np.array([r["scn"] for r in recs], object)
    lab = np.array([key(r) for r in recs], object)
    for g in order:
        m = lab == g
        if not m.any(): continue
        a = np.array([r["ape"] for r in recs])[m]; o = np.array([r["own"] for r in recs])[m]
        ns = len(set(sc[m]))
        e = dict(n=int(m.sum()), scenes=ns, med=boot_median(a, sc[m], B, 0),
                 own=boot_mean(sc[m], o, np.zeros(len(o)), B, 0), missed=float(np.mean([r["missed"] for r, k in zip(recs, m) if k])) * 100)
        if dish:
            seen = {}
            for r, k in zip(recs, m):
                if k: seen[r["scn"]] = r["dish_ape"]
            d = np.array(list(seen.values()), float)
            e["dish"] = boot_median(d, np.array(list(seen), object), B, 0)
        out[g] = e
    return out


def main():
    data = {a: build(a, load(a)) for a in ARMS}
    # sanity vs crosscheck_table
    chk = {}
    for a in ARMS:
        r = data[a]
        s = summarize(r, lambda x: "all", ["all"])["all"]
        chk[a] = s
        print(a, "strict %.2f [%.2f,%.2f] own %.1f dish %.2f n=%d" % (*s["med"], 100 * s["own"][0], s["dish"][0], s["n"]), flush=True)
    # covariate labels attached to arm-independent records (same order of rows across arms: verify)
    keys = [(r["scn"], r["gid"]) for r in data["C0"]]
    for a in ARMS: assert [(r["scn"], r["gid"]) for r in data[a]] == keys
    base = data["C0"]
    scn_elev = {r["scn"]: r["elev"] for r in base}; scn_hold = {r["scn"]: r["hold"] for r in base}
    el_lab, el_q = terc(np.array(list(scn_elev.values())), ["low", "mid", "high"]); el_map = dict(zip(scn_elev, el_lab))
    ho_lab, ho_q = terc(np.array(list(scn_hold.values())), ["low", "mid", "high"]); ho_map = dict(zip(scn_hold, ho_lab))
    tch = np.array([r["touch"] for r in base]); tq = np.percentile(tch, [100 / 3, 200 / 3])
    vv = np.array([r["vol"] for r in base]); vq = np.percentile(vv, [100 / 3, 200 / 3])
    nb = lambda n: "1-2" if n <= 2 else "3-4" if n <= 4 else "5-6" if n <= 6 else "7+"
    strata = [
        ("items per scene (scored)", lambda r: nb(r["n_items"]), ["1-2", "3-4", "5-6", "7+"], True),
        ("dish", lambda r: r["dish"], ["plate", "bowl"], True),
        ("lighting: HDRI class", lambda r: r["hdri"], ["none", "studio", "room"], True),
        ("table surface", lambda r: r["table"], ["plain", "textile", "wood", "stone/plaster"], True),
        ("dish mesh", lambda r: r["scanned"], ["plain dish", "gso dish"], True),
        ("camera coverage: lowest-elevation tertile (scene mean elev_lo)", lambda r: el_map[r["scn"]], ["low", "mid", "high"], True),
        ("depth noise / pose RMS tertile (hold_rms0_mm)", lambda r: ho_map[r["scn"]], ["low", "mid", "high"], True),
        ("source set", lambda r: r["set"], ["gtrain", "gval", "v3train", "v3val"], True),
        ("item kind", lambda r: r["kind"], ["single", "piece", "pile", "topping", "leaves"], False),
        ("item source", lambda r: r["source"], ["nv3d mesh", "procedural"], False),
        ("occlusion proxy: GT touch fraction tertile", lambda r: "low" if r["touch"] <= tq[0] else "mid" if r["touch"] <= tq[1] else "high", ["low", "mid", "high"], False),
        ("item size: GT volume tertile", lambda r: "small" if r["vol"] <= vq[0] else "mid" if r["vol"] <= vq[1] else "large", ["small", "mid", "large"], False),
    ]
    res = dict(sanity=chk, cut=dict(elev_q=list(map(float, el_q)), hold_q=list(map(float, ho_q)), touch_q=list(map(float, tq)), vol_q=list(map(float, vq))), strata={}, gains={})
    for name, key, order, dish in strata:
        res["strata"][name] = {a: summarize(data[a], lambda r, key=key: key(r), order, dish) for a in ARMS}
        # paired gains per stratum
        lab = np.array([key(r) for r in base], object); sc = np.array([r["scn"] for r in base], object)
        res["gains"][name] = {}
        for g in order:
            m = lab == g
            if not m.any(): continue
            gg = {}
            for new, old in (("C1", "C0"), ("C3", "C1")):
                x = np.array([r["ape"] for r in data[new]])[m]; y = np.array([r["ape"] for r in data[old]])[m]
                dd, ci = boot(sc[m], x, y, B, 0)
                ox = np.array([r["own"] for r in data[new]])[m]; oy = np.array([r["own"] for r in data[old]])[m]
                gg[f"{new}-{old}"] = dict(strict=[dd, float(ci[0]), float(ci[1])], own=boot_mean(sc[m], ox, oy, B, 0))
            res["gains"][name][g] = gg
        print("done", name, flush=True)
    # per-item raw for composition
    res["items"] = {a: [dict(scn=r["scn"], gid=r["gid"], vol=r["vol"], est=r["est"], missed=r["missed"]) for r in data[a]] for a in ARMS}
    json.dump(res, open(ROOT / "robustness/strata_out.json", "w"))


if __name__ == "__main__":
    main()
