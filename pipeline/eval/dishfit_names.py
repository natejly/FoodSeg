"""Per-GT-name table of arms (strict per-item rows of eval.volseg_score): median APE and signed median per name, paired against a reference arm, plus thin / thick and plate / bowl splits.

    python -m eval.dishfit_names --runs ROOT --gtinfo gtinfo.json --scenes LIST --ref LABEL --arm LABEL=TAG:RUNG:VAR ... --out OUT.md [--boot 2000]

Names with fewer than 3 items are pooled in `other`.  Thin / thick = the observed item height of the reference run (`height_mm` of the kept item that owns the GT item,
no ground truth; `--thin-mm`, default 15 mm).
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from eval import volseg_score as VS


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--gtinfo", type=Path, required=True)
    ap.add_argument("--scenes", type=Path, required=True)
    ap.add_argument("--arm", action="append", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--thin-mm", type=float, default=15.0)
    a = ap.parse_args(argv)
    gtinfo = json.loads(a.gtinfo.read_text())
    scenes = [(s, Path(d).name) for s, d in (ln.split("\t") for ln in a.scenes.read_text().splitlines() if ln.strip())]
    arms = {}
    for sp in a.arm:
        lab, spec = sp.split("=", 1)
        arms[lab] = VS.load_arm(a.runs, spec, scenes, gtinfo)
    common = sorted(set.intersection(*[set(x["scenes"]) for x in arms.values()]))
    # thinness from the reference run: height_mm of the kept item that owns each GT item
    tag, rung, var = a.arm[[s.split("=")[0] for s in a.arm].index(a.ref)].split("=", 1)[1].split(":")[:3]
    height = {}
    for sset, sc in scenes:
        f = a.runs / tag / rung / sset / f"{sc}.json"
        if sc in common and f.exists():
            j = json.loads(f.read_text())
            own = {int(k): v.get("gt_ids", []) for k, v in j["gt_match"]["items"].items()}
            for it in j["items"]:
                for g in own.get(int(it["id"]), []):
                    height[(sc, g)] = it.get("height_mm")
    kind = {sc: gtinfo[f"{s}:{sc}"]["container"] for s, sc in scenes}

    def rows(arm):
        out = []
        for sc in common:
            for g, x in sorted(arms[arm]["scenes"][sc]["gt"].items()):
                out.append({"scene": sc, "gid": g, "name": x["name"], "vol": x["vol"], "est": x["est"], "h": height.get((sc, g)), "kind": kind[sc]})
        return out
    R = {k: rows(k) for k in arms}
    ref = R[a.ref]
    cnt = defaultdict(int)
    for r in ref:
        cnt[r["name"]] += 1
    L = [f"# per-name volume, arms vs {a.ref} ({len(common)} scenes, {len(ref)} items)\n"]

    def block(title, flt):
        L.append(f"\n## {title}\n")
        L.append("| group | n | " + " | ".join(f"{k} median APE" for k in arms) + " | " + " | ".join(f"{k} signed" for k in arms if k != a.ref) + " | paired d(APE) vs ref: " + ", ".join(k for k in arms if k != a.ref) + " |")
        L.append("|---|---|" + "---|" * (2 * len(arms) - 1 + 1))
        keys = sorted({r["name"] if cnt[r["name"]] >= 3 else "other" for r in ref if flt(r)}, key=lambda n: -cnt.get(n, 0))
        for key in keys + ["ALL"]:
            sel = [i for i, r in enumerate(ref) if flt(r) and (key == "ALL" or (r["name"] if cnt[r["name"]] >= 3 else "other") == key)]
            if not sel:
                continue
            cells = [key, str(len(sel))]
            for k in arms:
                by = defaultdict(list)
                for i in sel:
                    r = R[k][i]
                    by[r["scene"]].append(abs(r["est"] / r["vol"] - 1) * 100)
                cells.append(VS.fmt(VS.boot_stat({s: np.array(v) for s, v in by.items()}, sorted(by), a.boot)) if len(by) > 1 else f"{np.median([x for v in by.values() for x in v]):.1f}")
            for k in arms:
                if k == a.ref:
                    continue
                cells.append(f"{np.median([(R[k][i]['est'] / R[k][i]['vol'] - 1) * 100 for i in sel]):+.1f}")
            ds = []
            for k in arms:
                if k == a.ref:
                    continue
                A_, B_ = defaultdict(list), defaultdict(list)
                for i in sel:
                    A_[R[k][i]["scene"]].append(abs(R[k][i]["est"] / R[k][i]["vol"] - 1) * 100)
                    B_[ref[i]["scene"]].append(abs(ref[i]["est"] / ref[i]["vol"] - 1) * 100)
                sc = sorted(A_)
                ds.append(VS.fmt(VS.paired({s: np.array(A_[s]) for s in sc}, {s: np.array(B_[s]) for s in sc}, sc, a.boot)) if len(sc) > 1 else f"{np.median([x for v in A_.values() for x in v]) - np.median([x for v in B_.values() for x in v]):+.1f}")
            L.append("| " + " | ".join(cells) + " | " + "; ".join(ds) + " |")
    block("by GT name", lambda r: True)
    block(f"thin items (observed height <= {a.thin_mm:.0f} mm)", lambda r: r["h"] is not None and r["h"] <= a.thin_mm)
    block(f"thick items (> {a.thin_mm:.0f} mm)", lambda r: r["h"] is not None and r["h"] > a.thin_mm)
    block("plate scenes", lambda r: r["kind"] == "plate")
    block("bowl scenes", lambda r: r["kind"] != "plate")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
