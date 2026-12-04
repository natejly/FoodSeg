"""MAIN/realmask: raw SAM 3 detections of the prompts of a dump against the STORED masks and against an older dump of the same prompts.

    python -m eval.rmask_dumpcmp --scan SCAN_NAME --new DUMP2.npz --old OLD_DUMP.npz --out OUT.json [--thresholds 0.2,0.3,0.5]

Per prompt of the new dump and per score threshold t (union of the detections with score >= t of a frame):
  n_det        mean number of detections >= t per frame
  top          mean best score per frame (0 where nothing)
  frames       frames with >= 1 detection >= t
  recall_<item>    share of the stored item's pixels inside the union, mean over frames (item = kiwi / sweet potato; stored ids as eval.rmask_run.STORED_NAMES)
  excess       share of the union's pixels outside BOTH stored items, mean over frames with a detection (plate / towel / shadow / other food)
  both         share of frames in which the union touches both stored items (a detection spanning the two foods: merged)
Reproducibility (same phrase in the old and the new dump): mean abs score difference of the top detection, mean IoU of the top detections.
Reads only; numpy + PIL.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

STORED_ROOT = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36/geom_real/masks")
STORED_NAMES = {"20261017_212836_scan": {"1": "kiwi", "2": "sweet potato", "3": "sweet potato"},
                "20261017_213105_scan": {"1": "sweet potato", "2": "kiwi"}}


def main(argv=None) -> None:
    from foodscan.sam_replay import ReplayBackend
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", required=True)
    ap.add_argument("--new", type=Path, required=True)
    ap.add_argument("--old", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--thresholds", default="0.2,0.3,0.5")
    a = ap.parse_args(argv)
    ths = [float(x) for x in a.thresholds.split(",")]
    new = ReplayBackend(a.new)
    old = ReplayBackend(a.old) if a.old else None
    nf = len(new.idx["frames"])
    prompts = new.idx["prompts"]
    sd = STORED_ROOT / a.scan / "masks"
    acc: dict = {}
    repro: dict = {}
    for fi in range(nf):
        L = np.asarray(Image.open(sd / f"{fi:06d}.png"))
        h, w = new.idx["frames"][str(fi)]["hw"]
        Ls = np.asarray(Image.fromarray(L).resize((w, h), Image.NEAREST)).astype(int)
        it = {n: np.isin(Ls, [int(k) for k, v in STORED_NAMES[a.scan].items() if v == n]) for n in ("kiwi", "sweet potato")}
        anyit = it["kiwi"] | it["sweet potato"]
        for p in prompts:
            m, s = new.detect(fi, p)
            for t in ths:
                sel = s >= t
                u = m[sel].any(0) if sel.any() else np.zeros((h, w), bool)
                r = acc.setdefault((p, t), {"n": [], "top": [], "frames": 0, "rec_k": [], "rec_s": [], "excess": [], "both": []})
                r["n"].append(int(sel.sum()))
                r["top"].append(float(s.max()) if len(s) else 0.0)
                r["frames"] += int(sel.any())
                r["rec_k"].append(float((u & it["kiwi"]).sum() / max(it["kiwi"].sum(), 1)))
                r["rec_s"].append(float((u & it["sweet potato"]).sum() / max(it["sweet potato"].sum(), 1)))
                if sel.any() and u.sum():
                    r["excess"].append(float((u & ~anyit).sum() / u.sum()))
                    r["both"].append(float((u & it["kiwi"]).any() and (u & it["sweet potato"]).any()))
            if old is not None and p != "food" and p in old.idx["prompts"]:     # old key "food" holds the phrase "single food item", not the literal "food"
                mo, so = old.detect(fi, p)
                rr = repro.setdefault(p, {"dtop": [], "iou": [], "dn": []})
                rr["dtop"].append(abs((float(so.max()) if len(so) else 0.0) - (float(s.max()) if len(s) else 0.0)))
                if len(so) and len(s):
                    i0, j0 = mo[0], m[0]
                    rr["iou"].append(float((i0 & j0).sum() / max((i0 | j0).sum(), 1)))
                rr["dn"].append(abs(int((so >= 0.3).sum()) - int((s >= 0.3).sum())))
    out = {"scan": a.scan, "frames": nf, "prompts": {}, "repro": {}}
    for (p, t), r in acc.items():
        out["prompts"].setdefault(p, {})[str(t)] = {"n_det": float(np.mean(r["n"])), "top": float(np.mean(r["top"])), "frames": r["frames"], "recall_kiwi": float(np.mean(r["rec_k"])),
                                                   "recall_sweet_potato": float(np.mean(r["rec_s"])), "excess": float(np.mean(r["excess"])) if r["excess"] else None,
                                                   "both": float(np.mean(r["both"])) if r["both"] else None}
    for p, r in repro.items():
        out["repro"][p] = {"mean_abs_dtop": float(np.mean(r["dtop"])), "max_abs_dtop": float(np.max(r["dtop"])), "mean_iou_top": float(np.mean(r["iou"])) if r["iou"] else None,
                           "mean_abs_dn03": float(np.mean(r["dn"]))}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print("done", a.scan)


if __name__ == "__main__":
    main()
