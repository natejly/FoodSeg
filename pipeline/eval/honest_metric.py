"""Strict, oracle-free per-item volume metric for runs that carry `gt_match` (synth_learn.rm_match), shared by the scorers.

Why: rm_match gives a kept item that covers several scored GT items (a merged blob) target = SUM of their GT volumes.  eval.samlift_report then shares the blob volume
back to the members in GT proportion (every member inherits the blob's relative error, member errors cancel); the per-kept-item tables score the blob once vs the sum.
Both use GT volumes to decide how the prediction is read, so neither is a per-item error a user would see.

Strict rule (this module)
  * every kept item that owns >= 1 scored GT item is assigned to AT MOST ONE of them: its best match by point overlap (IoU of the item's lift points and the GT item's, the
    same quantity rm_match uses; needs `ov` = {(gt id, item id): shared points}, see samlift_freed.overlap).  Without `ov` (no lift.npz kept) the proxy is the largest GT
    volume among the owned items (pick = 'largest'; label it as a proxy).  `pick='best'` takes the member with the smallest error (optimistic bound, uses GT).
  * the item's FULL predicted volume is scored against that one GT item.
  * every other scored GT item (covered by a blob, dropped, no lifted points, other) has no prediction: missed, APE 100 % (est = 0), flagged with the reason.
Group-sum view: per connected group (one kept item with all the scored GT items it owns), est = item volume, gt = sum of the owned GT volumes (cancellation allowed).
Singleton groups are identical under both views.  Orphan kept items (own no scored GT item) are ignored by both.
APE in %, 100 * |est / gt - 1|.  CIs: scene-clustered bootstrap of the median (seed 0).
"""
from __future__ import annotations

import numpy as np


SAM_SOURCES = ("sam3", "sam3_lora")


def check_mask_source(j: dict, sc: str = "", require: bool = False) -> None:
    """Refuse a run row whose masks are not SAM 3 / SAM 3 + LoRA output (an earlier bug let GT masks into a "SAM" arm).
    A present `mask_source` must be in SAM_SOURCES; an absent one is refused only with require=True (legacy runs predate the field)."""
    if "mask_source" in j or require:
        if j.get("mask_source") not in SAM_SOURCES:
            raise ValueError(f"scene {sc!r}: mask_source={j.get('mask_source')!r}, the strict scorer only accepts {SAM_SOURCES}")


def scene_rows(j: dict, sc: str, field: str = "volume_ml", ov: dict | None = None, pick: str = "overlap", override: dict | None = None,
               require_source: bool = False) -> tuple[list[dict], list[dict]]:
    """-> (gt_rows, group_rows) for one run JSON.  gt_rows: one per scored GT item, est = strict estimate (None = missed), est_prop = old proportional share (None if unmatched).
    require_source: the SAM 3 / LoRA benchmark passes True (row must carry mask_source in SAM_SOURCES); see check_mask_source."""
    check_mask_source(j, sc, require_source)
    m = j["gt_match"]
    vol = {int(i["id"]): (i.get(field) if i.get(field) is not None else i.get("volume_ml")) for i in j["items"]}
    vol.update({int(k): float(v) for k, v in (override or {}).items()})     # e.g. {item id: corrected volume} (synth_learn.apply output)
    gts = {int(g["id"]): g for g in m["gt_items"] if g["scored"]}
    its = {int(k): v for k, v in m["items"].items()}
    n_g, n_i = {}, {}
    for (g, i), n in (ov or {}).items():
        n_g[g] = n_g.get(g, 0) + n
        n_i[i] = n_i.get(i, 0) + n
    chosen, grows = {}, []
    for i, it in its.items():
        mem = [g for g in it.get("gt_ids", []) if g in gts]
        v = vol.get(i)
        if not mem or v is None:
            continue
        v = float(v)
        if len(mem) == 1:
            g = mem[0]
        elif pick == "best":
            g = min(mem, key=lambda x: abs(v / gts[x]["volume_ml"] - 1))
        elif pick == "overlap" and ov:
            iou = {x: (ov.get((x, i), 0) / max(n_g.get(x, 0) + n_i.get(i, 0) - ov.get((x, i), 0), 1)) for x in mem}
            g = max(mem, key=lambda x: (iou[x], gts[x]["volume_ml"]))
        else:
            g = max(mem, key=lambda x: gts[x]["volume_ml"])
        chosen[g] = (i, v, len(mem))
        grows.append({"scene": sc, "item": i, "n_gt": len(mem), "est": v, "gt": float(sum(gts[x]["volume_ml"] for x in mem))})
    rows = []
    for gid, g in gts.items():
        gv = float(g["volume_ml"])
        i, v, n = chosen.get(gid, (None, None, 0))
        prop = None
        if g["status"] == "matched" and g.get("owner") in its and gid in its[g["owner"]].get("gt_ids", []) and vol.get(g["owner"]) is not None and its[g["owner"]]["target_ml"] > 0:
            prop = float(vol[g["owner"]]) * gv / its[g["owner"]]["target_ml"]
        why = "" if v is not None else ("blob" if g["status"] == "matched" else g["status"])
        rows.append({"scene": sc, "gid": gid, "vol": gv, "est": v, "est_prop": prop, "item": i, "n_group": n, "missed": v is None, "why": why})
    return rows, grows


def ape(est, gt) -> np.ndarray:
    return 100.0 * np.abs(np.asarray(est, float) / np.asarray(gt, float) - 1.0)


def metrics(rows: list[dict], grows: list[dict]) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """name -> (APE values, scene label per value).  strict = missed counted as 100 %; strict_pred = only GT items that got a prediction; prop = old proportional share
    (matched GT items only); group = group-sum APE per kept item (as the per-kept-item tables); group_u100 = group + one 100 % row per GT item without a kept owner."""
    pr = [r for r in rows if not r["missed"]]
    pp = [r for r in rows if r["est_prop"] is not None]
    unowned = [r for r in rows if r["why"] not in ("", "blob")]
    out = {
        "strict": ([100.0 if r["missed"] else float(ape(r["est"], r["vol"])) for r in rows], [r["scene"] for r in rows]),
        "strict_pred": (list(ape([r["est"] for r in pr], [r["vol"] for r in pr])) if pr else [], [r["scene"] for r in pr]),
        "prop": (list(ape([r["est_prop"] for r in pp], [r["vol"] for r in pp])) if pp else [], [r["scene"] for r in pp]),
        "group": (list(ape([g["est"] for g in grows], [g["gt"] for g in grows])) if grows else [], [g["scene"] for g in grows]),
    }
    out["group_u100"] = (out["group"][0] + [100.0] * len(unowned), out["group"][1] + [r["scene"] for r in unowned])
    return {k: (np.asarray(v[0], float), np.asarray(v[1], object)) for k, v in out.items()}


def boot_median(vals: np.ndarray, scenes: np.ndarray, B: int = 10000, seed: int = 0) -> tuple[float, float, float]:
    """Scene-clustered bootstrap of the median -> (point, lo 2.5 %, hi 97.5 %)."""
    if not len(vals):
        return (float("nan"),) * 3
    u, inv = np.unique(scenes, return_inverse=True)
    per = [vals[inv == k] for k in range(len(u))]
    rng = np.random.default_rng(seed)
    d = np.array([np.median(np.concatenate([per[i] for i in rng.integers(0, len(u), len(u))])) for _ in range(B)])
    return float(np.median(vals)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def fmt_ci(t) -> str:
    return "%.1f [%.1f, %.1f]" % t


def summary(rows: list[dict], grows: list[dict], B: int = 10000) -> dict:
    """Headline numbers (each (median, lo, hi)) + % GT items missed, for pooled rows of many scenes."""
    mt = metrics(rows, grows)
    s = {k: boot_median(*mt[k], B=B) for k in mt}
    n = len(rows)
    s["n_gt"], s["n_groups"] = n, len(grows)
    s["missed_pct"] = 100.0 * sum(r["missed"] for r in rows) / n if n else float("nan")
    s["missed_blob_pct"] = 100.0 * sum(r["why"] == "blob" for r in rows) / n if n else float("nan")
    return s


def md_rows(label: str, s: dict) -> str:
    return (f"| {label} | {s['n_gt']} | {fmt_ci(s['prop'])} | {fmt_ci(s['strict'])} | {fmt_ci(s['strict_pred'])} | {fmt_ci(s['group'])} | {fmt_ci(s['group_u100'])} | "
            f"{s['missed_pct']:.1f} ({s['missed_blob_pct']:.1f} blob) |")


MD_HEAD = ("| set | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |\n"
           "|---|---|---|---|---|---|---|---|")
