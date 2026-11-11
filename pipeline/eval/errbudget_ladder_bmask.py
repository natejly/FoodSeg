"""Mask oracle cost (A = GT masks + oracle name, B = SAM 3 masks) on the 125 MF3D keys, from EXISTING runs (local, numpy only).

    python -m eval.errbudget_ladder_bmask OUT_MD

B = results/metafood3d/e2e/runs/integrated_v1/auto/raw/B/orbit (VLM names -> SAM 3 -> lift -> auto carve; job 32755171 reusing the masks of 32753527).
That tree predates the carve shell correction (volume_ml = carved volume without shell), so the shell is applied offline with the same function as
foodscan.volume.carve_shell_corrected_ml (a pure function of carved mL and margin); check: the integrated A runs + this shell reproduce the CURRENT default
(gate_validation OFF, which carries the shell) for every key.
Optional 2nd argument: dir of the new run (ladder Boracle, B-mode with oracle names, current code) -> adds the A vs B-oracle-names rows.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
RUN = REPO / "results/metafood3d/e2e/runs"
KEYS = (REPO / "results/error_budget/ladder/keys_mf3d.txt").read_text().strip().split(",")
HELD = set((REPO / "results/error_budget/ladder/keys_mf3d_heldout.txt").read_text().strip().split(","))


def shell(v, margin_mm, s=0.7):
    if v <= 0 or margin_mm > 4.5:
        return v
    area = (36 * np.pi * (v * 1e-6) ** 2) ** (1 / 3)
    return max(v - s * 1e-3 * area * 1e6, 0.5 * v)


def vol(j, apply_shell):
    r = j["result"]
    m = (r["support"].get("carve") or {}).get("margin_mm", 99)
    tot, ok = 0.0, False
    for i in r["items"]:
        if i["volume_envelope_ml"] > 0:
            ok = True
            tot += shell(i["volume_carved_ml"], m) if (apply_shell and i.get("volume_carved_ml") is not None) else i["volume_ml"]
    return tot, ok


def boot(a, b, B=10000):
    rng = np.random.default_rng(0)
    ix = rng.integers(0, len(a), (B, len(a)))
    d = np.median(b[ix], 1) - np.median(a[ix], 1)
    return float(np.median(b) - np.median(a)), *np.percentile(d, [2.5, 97.5])


def main():
    md = ["## Mask oracle: A (GT masks) vs B (SAM 3 masks), MF3D orbit, 125 watertight non-bowl keys\n"]
    cur = {k: json.loads((RUN / f"gate_validation/raw/off/A/orbit/{k}.json").read_text()) for k in KEYS}
    gt = {k: json.loads((REPO / f"results/metafood3d/e2e/gt/{k}.json").read_text())["mesh_vol"] if (REPO / f"results/metafood3d/e2e/gt/{k}.json").exists() else None for k in KEYS}
    if any(v is None for v in gt.values()):     # fall back to the GT embedded in the integrated per_object.csv
        gt = {}
        for r in csv.DictReader(open(RUN / "integrated_v1/per_object.csv")):
            if r["mesh_vol_ml"] and r["key"] in KEYS:
                gt[r["key"]] = float(r["mesh_vol_ml"])
    A_int, B_int = {}, {}
    for k in KEYS:
        A_int[k] = json.loads((RUN / f"integrated_v1/auto/raw/A/orbit/{k}.json").read_text())
        p = RUN / f"integrated_v1/auto/raw/B/orbit/{k}.json"
        B_int[k] = json.loads(p.read_text()) if p.exists() else {"error": "missing"}
    d = [abs(vol(A_int[k], True)[0] / vol(cur[k], False)[0] - 1) for k in KEYS]
    md.append(f"Check: integrated A auto + offline shell vs the current default (gate_validation OFF) over {len(KEYS)} keys: max rel diff {max(d):.2e}, median {np.median(d):.2e}.\n")
    # per-scan table
    names = {}
    for r in csv.DictReader(open(RUN / "integrated_v1/per_object.csv")):
        if r["mode"] == "B" and r["variant"] == "orbit" and "auto" in r["cfg"]:
            names[r["key"]] = r
    rows = []
    for k in KEYS:
        j = B_int[k]
        fail = "error" in j or not vol(j, True)[1]
        a = vol(cur[k], False)[0]
        b = None if fail else vol(j, True)[0]
        nm = names.get(k, {})
        rows.append({"key": k, "held": k in HELD, "gt": gt[k], "A": a, "B": b, "fail": fail, "iou": None if fail else j.get("mask_iou_pooled"),
                     "name_ok": nm.get("name_match_syn", "") in ("True", "1", "1.0", "true"), "n_items": 0 if fail else len(j["result"]["items"]), "prompts": j.get("prompts")})
    with open(REPO / "results/error_budget/ladder/bmask_rows.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["key", "heldout", "gt_ml", "A_ml", "B_ml", "B_fail", "mask_iou_pooled", "name_match_syn", "n_items", "prompts"])
        for r in rows:
            w.writerow([r["key"], r["held"], r["gt"], r["A"], r["B"], r["fail"], r["iou"], r["name_ok"], r["n_items"], "|".join(r["prompts"] or [])])

    def block(title, sel):
        R = [r for r in sel if not r["fail"]]
        nf = len(sel) - len(R)
        a = np.array([100 * (r["A"] / r["gt"] - 1) for r in R])
        b = np.array([100 * (r["B"] / r["gt"] - 1) for r in R])
        ci = boot(np.abs(a), np.abs(b))
        # failures counted as APE 100 % (volume 0)
        allA = np.array([abs(100 * (r["A"] / r["gt"] - 1)) for r in sel])
        allB = np.array([100.0 if r["fail"] else abs(100 * (r["B"] / r["gt"] - 1)) for r in sel])
        ci2 = boot(allA, allB)
        return (f"| {title} | {len(sel)} | {nf} | {np.median(abs(a)):.2f} / {np.median(a):+.2f} | {np.median(abs(b)):.2f} / {np.median(b):+.2f} | "
                f"{ci[0]:+.2f} [{ci[1]:+.2f}, {ci[2]:+.2f}] | {np.median(allA):.2f} -> {np.median(allB):.2f}, d {ci2[0]:+.2f} [{ci2[1]:+.2f}, {ci2[2]:+.2f}] |")
    md += ["| subset | n scans | B failures (no usable item) | A median APE / signed % (n usable) | B median APE / signed % | d median APE (B - A) [95% CI] | failures counted as APE 100 %: A -> B |", "|---|---|---|---|---|---|---|"]
    for t, f in (("all 125", lambda r: True), ("held-out 63", lambda r: r["held"]),
                 ("VLM name == oracle (naming-independent)", lambda r: r["name_ok"]), ("held-out and name ok", lambda r: r["held"] and r["name_ok"]),
                 ("mask IoU >= 0.9", lambda r: (r["iou"] or 0) >= 0.9), ("mask IoU < 0.9 (usable)", lambda r: (not r["fail"]) and (r["iou"] or 0) < 0.9)):
        sel = [r for r in rows if f(r)]
        if len(sel) > 3 and any(not r["fail"] for r in sel):
            md.append(block(t, sel))
    io = np.array([r["iou"] for r in rows if r["iou"] is not None])
    md.append(f"\nMask IoU (pooled, SAM 3 foreground vs GT): median {np.median(io):.3f}, p10 {np.percentile(io, 10):.3f}, n<0.9: {(io < 0.9).sum()} of {len(io)}.\n")
    if len(sys.argv) > 2:
        bd = Path(sys.argv[2])
        R2 = []
        for r in rows:
            if not r["held"]:
                continue
            p = bd / "B/orbit" / f"{r['key']}.json"
            j = json.loads(p.read_text()) if p.exists() else {"error": "missing"}
            fail = "error" in j or not vol(j, False)[1]     # current code: volume_ml already carries the shell
            R2.append({**r, "B": None if fail else vol(j, False)[0], "fail": fail, "iou": None if fail else j.get("mask_iou_pooled"), "prompts": j.get("prompts")})
        md += ["\n### B with ORACLE category names, current code (ladder Boracle), held-out 63\n", "| subset | n scans | B failures | A median APE / signed % | B median APE / signed % | d median APE (B - A) [95% CI] | failures as 100 %: A -> B |", "|---|---|---|---|---|---|---|"]
        md.append(block("held-out 63, oracle names", R2))
        md.append(block("held-out, mask IoU >= 0.9", [r for r in R2 if (r["iou"] or 0) >= 0.9]))
        md.append(block("held-out, mask IoU < 0.9", [r for r in R2 if (not r["fail"]) and (r["iou"] or 0) < 0.9]))
        io2 = np.array([r["iou"] for r in R2 if r["iou"] is not None])
        md.append(f"\nMask IoU: median {np.median(io2):.3f}, p10 {np.percentile(io2, 10):.3f}; scans with B volume more than 10 % off A: {sum(1 for r in R2 if not r['fail'] and abs(r['B'] / r['A'] - 1) > 0.1)}\n")
        with open(REPO / "results/error_budget/ladder/bmask_oracle_names_rows.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["key", "gt_ml", "A_ml", "B_ml", "B_fail", "mask_iou_pooled", "prompts"])
            for r in R2:
                w.writerow([r["key"], r["gt"], r["A"], r["B"], r["fail"], r["iou"], "|".join(r["prompts"] or [])])
    Path(sys.argv[1]).write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
