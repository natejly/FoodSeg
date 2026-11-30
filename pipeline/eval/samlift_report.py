"""run_meal variants with gt_match -> failure / error tables (numpy only; runs anywhere the run JSONs are).

    python -m eval.samlift_report --runs ROOT --variants a,b[,c] --sets v3val,v3test [--gt-runs ROOT_GT] [--unmatched100] [--out FILE.md] [--min-n 5]

ROOT/<variant>/<set>/<scene>.json = eval.runmeal_learned_run result with `gt_match` (synth_learn.rm_match): gt_items (scored, status, owner, volume_ml, name, source, touch),
items{kept item id: n_gt, gt_ids, target_ml}, container, scored_total_ml; plus items[] (id, name, kind, volume_ml), dropped_items.
Reserved held-out sets (v4test, v4novel, fresh_test, fresh_novel) are refused unless --look is given (never pass it for development work).

Conventions (also printed in the output header)
 * scored GT item = volume > 1 mL, on the dish (rm_match 'scored').
 * rm_match: a scored GT item is OWNED by the pipeline label with the highest point IoU.  Owner = kept item -> matched; owner = dropped item (< min_item_points) -> dropped;
   no owner -> no lifted points; anything else -> other.  A kept item that owns >= 2 scored GT items is a MERGED item: it is scored once against the SUM of the covered GT
   volumes (target = sum, as rm_match).  Those GT items are reported as 'merged' (matched = owner alone).  'merge-lost' = GT items in merged groups minus the number of groups
   (= the 'merged into neighbour' count of eval.merge_report); 'matched (docs)' = alone + one per merged group.
 * orphan = kept pipeline item that owns no scored GT item (fragment / false positive / unscored GT item such as a leaf < 1 mL).
 * split GT item (carried by >= 2 pipeline items) cannot be read from gt_match (one owner per GT item); it is shown only if gt_match has a `split` list (gt ids), else n/a.
 * per-item rows (unpaired tables): one row per kept item with n_gt >= 1, est = volume_ml, target = target_ml; convention U100 adds one row per unmatched GT item (est 0 =
   100 % error).  Paired tables are per scored GT item (key scene:set + gt id): a merged item's volume is shared in proportion to the GT volumes (relative error identical for each
   covered GT item, so a merged item counts n_gt times there); unmatched GT items are dropped (convention D) or counted as est 0 (U100).
 * class on the dish = (scene, GT name): sum of volume_ml of all pipeline items with that (normalised) name vs sum of the scored GT volumes of that name; classes without a pipeline item
   are dropped (D) or est 0 (U100).  Scene total = sum of all pipeline items vs scored_total_ml.
 * APE in %, signed = 100*(est/gt - 1).  CI = scene-clustered paired bootstrap, 10000 resamples, seed 0 (eval.synthstack_report.boot: difference of medians of APE, vs the first variant).
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np

from eval.synthstack_report import boot

RESERVED = {"v4test", "v4novel", "fresh_test", "fresh_novel", "v5h", "v6h", "v7h"}   # v7h = plated-volume final-claim set (results/v7/V7_PREREG.md), reserved until a freeze commit; v6h = the fresh held-out set of the segmentation-upgrade confirmation (results/seg_upgrade/V6.md), same one-look rule; v5h = the v5 held-out test set of the SAM 3 LoRA benchmark (one run after freeze)
STACK_TOUCH = 0.02


def norm_name(s: str) -> str:
    return re.sub(r"[\s_\-]+", " ", str(s).lower()).strip()


def check_sets(sets, look: bool = False) -> None:
    bad = sorted(set(sets) & RESERVED)
    if bad and not look:
        raise SystemExit(f"refusing reserved held-out sets {bad} without --look")


def load(root, variant, sets) -> dict:
    """-> {'<set>:<scene>': run json} (errored scenes skipped)."""
    out = {}
    for s in sets:
        for f in sorted((Path(root) / variant / s).glob("*.json")):
            j = json.loads(f.read_text())
            if "error" not in j and j.get("gt_match"):
                out[f"{s}:{j.get('scene', f.stem)}"] = j
    return out


def gt_rows(j: dict, sc: str) -> list[dict]:
    """One row per scored GT item: refined status (matched / merged / dropped / no lifted points / other), est share of the owner item."""
    m = j["gt_match"]
    its = {int(k): v for k, v in m["items"].items()}
    vol = {int(i["id"]): i for i in j["items"]}
    out = []
    for g in m["gt_items"]:
        if not g["scored"]:
            continue
        st, est, iid = g["status"], None, None
        if st == "matched":
            iid = g["owner"]
            it = its.get(iid, {})
            st = "merged" if it.get("n_gt", 0) >= 2 else "matched"
            if it.get("target_ml", 0) > 0 and iid in vol:
                est = float(vol[iid].get("volume_ml") or 0.0) * g["volume_ml"] / it["target_ml"]
        out.append({"scene": sc, "gid": int(g["id"]), "name": g["name"], "vol": float(g["volume_ml"]), "status": st, "est": est, "item": iid,
                    "source": g.get("source") or "", "stacked": g["touch"] > STACK_TOUCH, "container": "bowl" if m.get("container") == "bowl" else "plate",
                    "asset": g.get("asset") or "", "split": int(g["id"]) in set(m.get("split") or [])})
    return out


def item_rows(j: dict, sc: str) -> list[dict]:
    m = j["gt_match"]
    its = {int(k): v for k, v in m["items"].items()}
    out = []
    for it in j["items"]:
        a = its.get(int(it["id"]), {"n_gt": 0, "target_ml": 0.0, "touch": 0.0, "gt_source": ""})
        out.append({"scene": sc, "id": int(it["id"]), "name": it.get("name", ""), "kind": it.get("kind", ""), "est": float(it.get("volume_ml") or 0.0),
                    "n_gt": a["n_gt"], "target": a["target_ml"], "orphan": a["n_gt"] == 0, "source": a.get("gt_source", ""), "stacked": a.get("touch", 0.0) > STACK_TOUCH})
    return out


def class_rows(j: dict, sc: str) -> list[dict]:
    est, gt = {}, {}
    for it in j["items"]:
        n = norm_name(it.get("name", ""))
        est[n] = est.get(n, 0.0) + float(it.get("volume_ml") or 0.0)
    for g in j["gt_match"]["gt_items"]:
        if g["scored"]:
            n = norm_name(g["name"])
            gt[n] = gt.get(n, 0.0) + float(g["volume_ml"])
    return [{"scene": sc, "name": n, "gt": v, "est": est.get(n), "has": n in est} for n, v in gt.items()]


def scene_row(j: dict, sc: str) -> dict:
    return {"scene": sc, "gt": float(j["gt_match"]["scored_total_ml"]), "est": float(sum(max(i.get("volume_ml") or 0.0, 0.0) for i in j["items"]))}


def pct(est, gt):
    return 100.0 * (np.asarray(est, float) / np.asarray(gt, float) - 1.0)


def stat_row(err) -> str:
    err = np.asarray(err, float)
    if not len(err):
        return "0 | | | |"
    a = np.abs(err)
    return f"{len(a)} | {np.median(a):.1f} | {np.median(err):+.1f} | {a.mean():.1f} | {100 * np.mean(a < 10):.0f}"


def counts(grows: list[dict], irows: list[dict], gt_ref: dict | None = None) -> dict:
    """Matched / failure counts for one variant (pure)."""
    c = Counter(r["status"] for r in grows)
    groups = len({(r["scene"], r["item"]) for r in grows if r["status"] == "merged"})
    out = {"scored": len(grows), "matched": c["matched"], "merged": c["merged"], "merge_groups": groups, "merge_lost": c["merged"] - groups,
           "matched_docs": c["matched"] + groups, "dropped": c["dropped"], "no_lift": c["no lifted points"], "other": c["other"],
           "split": sum(r["split"] for r in grows), "orphans": sum(r["orphan"] for r in irows), "orphan_ml": sum(r["est"] for r in irows if r["orphan"]),
           "items": len(irows), "scenes": len({r["scene"] for r in irows} | {r["scene"] for r in grows})}
    if gt_ref is not None:
        lost = [r for r in grows if r["status"] != "matched"]
        out["lost"] = len(lost)
        out["lost_but_matched_in_gt_masks"] = sum(1 for r in lost if gt_ref.get((r["scene"], r["gid"])) == "matched")
    return out


def item_errors(irows: list[dict], grows: list[dict], u100: bool):
    sel = [r for r in irows if r["n_gt"] >= 1 and r["target"] > 1.0]
    est = [r["est"] for r in sel]
    gt = [r["target"] for r in sel]
    if u100:
        um = [r for r in grows if r["status"] in ("dropped", "no lifted points", "other")]
        est += [0.0] * len(um)
        gt += [r["vol"] for r in um]
    return pct(est, gt) if gt else np.array([])


def paired_gt(rows_by_v: dict, vs: list[str], u100: bool):
    """-> keys, gt, {v: est} on the GT items scored in every variant (u100: unmatched est 0; else only items estimated in every variant)."""
    base = {(r["scene"], r["gid"]): r for r in rows_by_v[vs[0]]}
    keys = []
    for k, r in base.items():
        if all(k in d for d in ({(x["scene"], x["gid"]): x for x in rows_by_v[v]} for v in vs)):
            keys.append(k)
    maps = {v: {(x["scene"], x["gid"]): x for x in rows_by_v[v]} for v in vs}
    keep = [k for k in keys if u100 or all(maps[v][k]["est"] is not None for v in vs)]
    gt = np.array([base[k]["vol"] for k in keep])
    est = {v: np.array([maps[v][k]["est"] or 0.0 for k in keep]) for v in vs}
    return keep, gt, est, base


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, type=Path)
    ap.add_argument("--variants", required=True)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--gt-runs", type=Path, default=None, help="dir holding <set>/<scene>.json of the GT-mask run (same scenes)")
    ap.add_argument("--unmatched100", action="store_true", help="paired tables: count unmatched GT items as 100 %% error (default: drop them)")
    ap.add_argument("--min-n", type=int, default=5)
    ap.add_argument("--look", action="store_true", help="allow the reserved held-out sets (one look only; do not use for development)")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--strict", action="store_true", help="append section 6: strict oracle-free per-item metric (eval.honest_metric); default output unchanged")
    ap.add_argument("--ov", type=Path, default=None, help="with --strict: ROOT/<variant>/<set>/<scene>.json overlap counts (eval.samlift_freed overlap); else largest-GT proxy")
    a = ap.parse_args(argv)
    sets, vs = a.sets.split(","), a.variants.split(",")
    check_sets(sets, a.look)
    out = []
    P = out.append
    R = {v: load(a.runs, v, sets) for v in vs}
    GR = {v: [r for sc, j in R[v].items() for r in gt_rows(j, sc)] for v in vs}
    IR = {v: [r for sc, j in R[v].items() for r in item_rows(j, sc)] for v in vs}
    gt_ref = None
    if a.gt_runs:
        gj = {}
        for s in sets:
            for f in sorted((a.gt_runs / s).glob("*.json")):
                j = json.loads(f.read_text())
                if "error" not in j and j.get("gt_match"):
                    gj[f"{s}:{j.get('scene', f.stem)}"] = j
        gt_ref = {(r["scene"], r["gid"]): r["status"] for sc, j in gj.items() for r in gt_rows(j, sc)}
    P(f"# samlift report: runs {a.runs}, variants {vs}, sets {sets}\n")
    P("Conventions" + __doc__.split("Conventions", 1)[1] + "\n")
    P(f"Scenes with a result per variant: " + ", ".join(f"{v} {len(R[v])}" for v in vs) + ". Paired tables use the scenes/items present in every variant.\n")
    P("## 1. Matching and failures (all scenes of each variant)\n")
    P("| variant | scenes | GT items scored | matched alone | in merged groups | merge-lost | matched (docs) | dropped | no lifted pts | other | split | kept items | orphans (n / mL) |"
      + (" lost with these masks | of which matched alone in GT-mask run |" if gt_ref else "") + "\n|" + "---|" * (13 + (2 if gt_ref else 0)))
    C = {}
    for v in vs:
        C[v] = counts(GR[v], IR[v], gt_ref)
        c = C[v]
        P(f"| {v} | {c['scenes']} | {c['scored']} | {c['matched']} | {c['merged']} ({c['merge_groups']} groups) | {c['merge_lost']} | {c['matched_docs']} | {c['dropped']} | {c['no_lift']} | {c['other']} | "
          f"{c['split'] if any('split' in j['gt_match'] for j in R[v].values()) else 'n/a'} | {c['items']} | {c['orphans']} / {c['orphan_ml']:.0f} |"
          + (f" {c['lost']} | {c['lost_but_matched_in_gt_masks']} |" if gt_ref else ""))
    P("\n## 2. Per-item error (unpaired; each variant on its own items)\n")
    P("| variant | convention | n rows | median APE | median signed | mean APE | share APE < 10 % |\n|---|---|---|---|---|---|---|")
    for v in vs:
        for nm, u in (("D: matched items only", False), ("U100: unmatched = 100 %", True)):
            P(f"| {v} | {nm} | {stat_row(item_errors(IR[v], GR[v], u))} |")
    u100 = a.unmatched100
    cn = "U100 (unmatched = 100 %)" if u100 else "D (unmatched dropped)"
    keys, gt, est, base = paired_gt(GR, vs, u100)
    sc = np.array([k[0] for k in keys])
    P(f"\n## 3. Paired per-GT-item error, convention {cn}: {len(keys)} GT items in {len(set(sc))} scenes\n")
    terc = np.percentile([base[k]["vol"] for k in base], [100 / 3, 200 / 3]) if base else (0, 0)
    subs = {"all": lambda r: True, "isolated": lambda r: not r["stacked"], "stacked": lambda r: r["stacked"], "plate": lambda r: r["container"] == "plate", "bowl": lambda r: r["container"] == "bowl",
            "size small": lambda r: r["vol"] <= terc[0], "size mid": lambda r: terc[0] < r["vol"] <= terc[1], "size large": lambda r: r["vol"] > terc[1]}
    for s in sorted({r["source"] for r in base.values()}):
        subs[f"source={s}"] = (lambda s: lambda r: r["source"] == s)(s)
    for sn, f in subs.items():
        m = np.array([f(base[k]) for k in keys], bool)
        if m.sum() < a.min_n:
            continue
        P(f"### {sn} (n = {int(m.sum())})\n\n| variant | n | median APE | median signed | mean APE | <10 % | change vs {vs[0]} [95 % CI] |\n|---|---|---|---|---|---|---|")
        for v in vs:
            e = pct(est[v][m], gt[m])
            d = ""
            if v != vs[0]:
                dd, ci = boot(sc[m], np.abs(e), np.abs(pct(est[vs[0]][m], gt[m])))
                d = f"{dd:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]"
            P(f"| {v} | {stat_row(e)} | {d} |")
        P("")
    # classes
    CR = {v: [r for scn, j in R[v].items() for r in class_rows(j, scn)] for v in vs}
    cm = {v: {(r["scene"], r["name"]): r for r in CR[v]} for v in vs}
    ck = [k for k in cm[vs[0]] if all(k in cm[v] for v in vs) and (u100 or all(cm[v][k]["has"] for v in vs))]
    P(f"\n## 4. Per food class on the dish (scene x GT class name), convention {cn}: {len(ck)} classes\n")
    if ck:
        cg = np.array([cm[vs[0]][k]["gt"] for k in ck])
        cs = np.array([k[0] for k in ck])
        P(f"| variant | n | median APE | median signed | mean APE | <10 % | change vs {vs[0]} [CI] |\n|---|---|---|---|---|---|---|")
        for v in vs:
            e = pct([cm[v][k]["est"] or 0.0 for k in ck], cg)
            d = ""
            if v != vs[0]:
                dd, ci = boot(cs, np.abs(e), np.abs(pct([cm[vs[0]][k]["est"] or 0.0 for k in ck], cg)))
                d = f"{dd:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]"
            P(f"| {v} | {stat_row(e)} | {d} |")
        P("\nGT classes with no same-name pipeline item: " + ", ".join(f"{v} {sum(1 for r in CR[v] if not r['has'])} of {len(CR[v])}" for v in vs))
    # scene totals
    SR = {v: {r["scene"]: r for r in (scene_row(j, scn) for scn, j in R[v].items()) if r["gt"] > 0} for v in vs}
    ok = sorted(set.intersection(*[set(SR[v]) for v in vs]))
    P(f"\n## 5. Scene total volume ({len(ok)} scenes; all pipeline items vs scored GT total)\n")
    if ok:
        sg = [SR[vs[0]][s]["gt"] for s in ok]
        P(f"| variant | n | median APE | median signed | mean APE | <10 % | change vs {vs[0]} [CI] |\n|---|---|---|---|---|---|---|")
        for v in vs:
            e = pct([SR[v][s]["est"] for s in ok], sg)
            d = ""
            if v != vs[0]:
                dd, ci = boot(np.array(ok), np.abs(e), np.abs(pct([SR[vs[0]][s]["est"] for s in ok], sg)))
                d = f"{dd:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]"
            P(f"| {v} | {stat_row(e)} | {d} |")
    if a.strict:
        from eval.honest_metric import MD_HEAD, md_rows, scene_rows, summary
        P("\n## 6. Strict per-item metric (no oracle allocation): each kept item scored in full against ONE GT item, the others it covers are missed (100 %); group-sum = per kept item vs the sum\n")
        P(MD_HEAD)
        for v in vs:
            rows, grows = [], []
            for scn, j in R[v].items():
                s_, f_ = scn.split(":", 1)
                ovf = a.ov / v / s_ / f"{f_}.json" if a.ov else None
                ov = {tuple(map(int, k.split(","))): n for k, n in json.loads(ovf.read_text())["cnt"].items()} if ovf and ovf.exists() else None
                r_, g_ = scene_rows(j, scn, ov=ov)
                rows += r_
                grows += g_
            P(md_rows(v, summary(rows, grows, 2000)))
    txt = "\n".join(out) + "\n"
    if a.out:
        a.out.write_text(txt)
    print(txt)


if __name__ == "__main__":
    main()
