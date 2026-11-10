"""Rescore MF3D B-orbit kcal (saved masses, offline FNDDS lookup, CPU) with oracle vs predicted names, dev / held-out.

    python3 -m eval.mf3d_kcal_tail [--tail 30] [--json OUT.json]

Reads naming_v2/raw_q8_crop_vote/B/orbit (item names + mass_g) and the integrated auto per_object.csv (which objects were ok).
Split: categories (bowl pooled) sorted alphabetically, even = dev, odd = held-out; non-bowl only. kcal = sum(item mass x
nutrition.local_per100g(name) kcal / 100), 'food' -> generic_per100g (as eval.mf3d_integrated_report). Prints median/mean APE
and the worst gaps (pred APE - oracle APE) with the matched FNDDS rows, so a bad lookup row is visible next to a wrong name.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np

from foodscan.nutrition import generic_per100g, local_per100g

E2E = Path(__file__).resolve().parents[2] / "results" / "metafood3d" / "e2e"
RAW = E2E / "runs" / "naming_v2" / "raw_q8_crop_vote" / "B" / "orbit"
CSV = E2E / "runs" / "naming_v2" / "report" / "per_object.csv"


def _cat(c: str) -> str:
    return re.sub(r"\(bowl\)", "", c).strip().lower()


def per100(name: str):
    return generic_per100g() if name.strip().lower() == "food" else local_per100g(name)


def rescore() -> list[dict]:
    rows = [r for r in csv.DictReader(open(CSV)) if r["cfg"] == "integrated auto" and r["mode"] == "B" and r["variant"] == "orbit"]
    cats = sorted({_cat(r["category"]) for r in rows})
    dev = {c for i, c in enumerate(cats) if i % 2 == 0}
    out = []
    for r in rows:
        if r["error"] or r["bowl"] == "True":
            continue
        items = [i for i in json.loads((RAW / f"{r['key']}.json").read_text())["result"]["items"] if i["volume_envelope_ml"] > 0]
        gt = float(r["kcal_gt"])
        mass = sum(i.get("mass_g") or 0.0 for i in items)
        o = local_per100g(_cat(r["category"]).replace("_", " "))
        ps = [per100(i["name"]) for i in items]
        out.append(dict(key=r["key"], cat=_cat(r["category"]), dev=_cat(r["category"]) in dev, names=[i["name"] for i in items],
                        oracle=o and o["matched"], pred=[p and p["matched"] for p in ps], gt=gt,
                        o_ape=100 * abs(mass * o["kcal"] / 100 - gt) / gt if o else None,
                        p_ape=None if any(p is None for p in ps) else
                        100 * abs(sum((i.get("mass_g") or 0.0) * p["kcal"] / 100 for i, p in zip(items, ps)) - gt) / gt,
                        o_k=o and o["kcal"], p_k=[p and p["kcal"] for p in ps]))
    return out


def summarize(rows: list[dict]) -> dict:
    s = {}
    for grp, sel in (("dev", [r for r in rows if r["dev"]]), ("held", [r for r in rows if not r["dev"]]), ("all", rows)):
        for k in ("o_ape", "p_ape"):
            v = np.array([r[k] for r in sel if r[k] is not None])
            s[f"{grp}_{k}"] = (len(v), round(float(np.median(v)), 1), round(float(v.mean()), 1))
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tail", type=int, default=0)
    ap.add_argument("--decompose", type=int, default=0, help="classify the N worst dev gaps: a wrong name / b lookup row / d generic fallback")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    rows = rescore()
    s = summarize(rows)
    for k, v in s.items():
        print(f"{k:12s} n={v[0]} median {v[1]} mean {v[2]}")
    if a.tail:
        ok = [r for r in rows if r["dev"] and r["o_ape"] is not None and r["p_ape"] is not None]
        ok.sort(key=lambda r: -(r["p_ape"] - r["o_ape"]))
        for r in ok[:a.tail]:
            print(f"{r['p_ape'] - r['o_ape']:7.0f} {r['cat'][:18]:18s} pred={'|'.join(r['names'])[:28]:28s} {r['p_k']} {[(p or '')[:28] for p in r['pred']]} oracle={r['o_k']} {(r['oracle'] or '')[:22]}")
    if a.decompose:
        from foodscan.density_table import lookup as dens
        from eval.mf3d_e2e_report import toks
        ok = sorted((r for r in rows if r["dev"] and r["o_ape"] is not None and r["p_ape"] is not None),
                    key=lambda r: -(r["p_ape"] - r["o_ape"]))[:a.decompose]
        tot, by = 0.0, {}
        for r in ok:
            gap, top = r["p_ape"] - r["o_ape"], r["names"][0]
            same = bool(toks(top) & toks(r["cat"].replace("_", " ")))        # predicted name names the right food (syn-aware)
            cause = "d generic fallback" if top.lower() == "food" else ("b lookup row (name ok)" if same else "a wrong name")
            by[cause] = by.get(cause, 0.0) + gap
            tot += gap
            print(f"| {cause[:1]} | {r['cat']} | {', '.join(r['names'])[:34]} | {gap:.0f} | {r['p_k'][0]:.0f} {(r['pred'][0] or '')[:26]} | {r['o_k']} |")
        print({k: f"{100 * v / tot:.0f}%" for k, v in by.items()}, "sum gap", round(tot))
    if a.json:
        a.json.write_text(json.dumps({"summary": s, "rows": rows}, indent=1))
