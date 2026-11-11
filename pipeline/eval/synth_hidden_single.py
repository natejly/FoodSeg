"""Single-item safety check of `run_meal --amodal-fill` on MF3D (orbit, oracle names + GT masks) and NV-3D clean scans.

    python -m eval.synth_hidden_single run SCANS RES TAG [--ckpt CK] [--keys FILE] --view-root VR --shard K --nshards N     (Slurm; TAG on|off)
    python -m eval.synth_hidden_single summ SCANS RES_OFF RES_ON KIND [KEYS_FILE]      KIND = mf3d | nv ; prints median APE off / on, max |dV|, items with a non-zero add
Same call as eval.mf3d_e2e_run mode A (volume auto, poses arkit); the only difference between on and off is amodal_fill=CKPT.
"""
import argparse
import json
import sys
import time
import traceback
from pathlib import Path

import numpy as np


def est(res: dict) -> float | None:
    its = [i for i in res.get("items", []) if i.get("volume_envelope_ml", 0) > 0]
    return float(sum(i["volume_ml"] for i in its)) if its else None


def run(a):
    from eval.mf3d_e2e_run import make_view, one, oracle_name  # noqa: F401
    keys = sorted(p.parent.name for p in (a.scans / "orbit").glob("*/gt.json"))
    if a.keys:
        want = set(Path(a.keys).read_text().strip().split(",")); keys = [k for k in keys if k in want]
    for i, k in enumerate(keys):
        if i % a.nshards != a.shard:
            continue
        dst = a.res / a.tag / f"{k}.json"
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        scan = a.scans / "orbit" / k; gt = json.loads((scan / "gt.json").read_text())
        try:
            view = make_view(scan, a.view_root / a.tag / k)
            out = one("A", view, a.res, "orbit", k, gt, "auto", **({"amodal_fill": a.ckpt} if a.tag == "on" else {}))
        except Exception as e:                      # noqa: BLE001
            out = {"key": k, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
        dst.write_text(json.dumps(out, default=float)); print(k, "ERR" if "error" in out else "ok", flush=True)


def ape(v, t):
    return abs(v / t - 1) * 100


def summ(a):
    keys = sorted(p.name for p in (a.scans / "orbit").iterdir() if (p / "gt.json").exists())
    if a.keys:
        want = set(Path(a.keys).read_text().strip().split(",")); keys = [k for k in keys if k in want]
    ro, rn, dV, nadd, err = [], [], [], 0, 0
    for k in keys:
        g = json.loads((a.scans / "orbit" / k / "gt.json").read_text())
        if a.kind == "mf3d":
            if g["bowl"] or not g["watertight"]:
                continue
            t = g["mesh_vol"]
        else:
            if g["truth_src"] == "ref":
                continue
            t = g["vol_gt"]
        try:
            off = json.loads((a.off / "off" / f"{k}.json").read_text()); on = json.loads((a.on / "on" / f"{k}.json").read_text())
        except OSError:
            continue
        if "error" in off or "error" in on:
            err += 1; continue
        eo, en = est(off["result"]), est(on["result"])
        if eo is None or en is None:
            continue
        ro.append(ape(eo, t)); rn.append(ape(en, t)); dV.append(abs(en - eo)); nadd += sum(i.get("amodal_added_ml", 0) > 0 for i in on["result"]["items"])
    print(f"{a.kind}: n={len(ro)} (errors {err}) median APE off {np.median(ro):.3f} on {np.median(rn):.3f}; max |V_on - V_off| {max(dV):.6f} mL; items with added>0: {nadd}; "
          f"scans with APE changed: {int((np.abs(np.array(ro) - np.array(rn)) > 1e-9).sum())}")


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("scans", type=Path); r.add_argument("res", type=Path); r.add_argument("tag", choices=["on", "off"])
    r.add_argument("--ckpt", default=None); r.add_argument("--keys", default=None); r.add_argument("--view-root", type=Path, required=True)
    r.add_argument("--shard", type=int, default=0); r.add_argument("--nshards", type=int, default=1)
    s = sub.add_parser("summ"); s.add_argument("scans", type=Path); s.add_argument("off", type=Path); s.add_argument("on", type=Path)
    s.add_argument("kind", choices=["mf3d", "nv"]); s.add_argument("keys", nargs="?", default=None)
    a = ap.parse_args()
    run(a) if a.cmd == "run" else summ(a)


if __name__ == "__main__":
    t = time.time(); main()
