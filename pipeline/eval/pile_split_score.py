"""Scoring for results/pile_split/PREREG.md.

    python -m eval.pile_split_score tune DATA OUT RES_DIR     # TUNE tables + fit G2 weight -> RES_DIR/FROZEN.json
    python -m eval.pile_split_score test DATA OUT RES_DIR     # TEST tables (needs FROZEN.json; run once) + questions + cost -> RES_DIR/test_tables.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import plated_ladder_report as LR
from eval.honest_metric import boot_median, scene_rows
from eval.synthstack_report import boot

ROOT = Path(__file__).resolve().parents[2]
GRID = [round(0.1 * i, 1) for i in range(11)]


def load(data: Path, info: dict, split: dict):
    dev = [f"{d.parent.name}:{d.name}" for s in sorted(data.iterdir()) if s.is_dir() for d in sorted(s.iterdir()) if d.is_dir()]
    S = {"tune": set(split["tune"]), "test": set(split["test"])}
    rows = {"gt": [], "sam": []}
    for k in dev:
        d = data / k.replace(":", "/")
        for arm in ("gt", "sam"):
            if not (d / f"{arm}.json").exists():
                continue
            j = json.loads((d / f"{arm}.json").read_text())
            if "error" in j or not j.get("gt_match"):
                continue
            ov = None
            if arm == "sam" and (d / "ov.json").exists():
                ov = {tuple(map(int, a.split(","))): n for a, n in json.loads((d / "ov.json").read_text())["cnt"].items()}
            r, _ = scene_rows(j, k, ov=ov)
            rows[arm] += r
            for g_ in j["gt_match"]["gt_items"]:
                LR.TOUCH[(k, int(g_["id"]))] = float(g_["touch"])
    return rows, S


def answers(out: Path) -> dict:
    A = {}
    for f in sorted(out.glob("answers_*.json")):
        for r in json.loads(f.read_text()):
            if r.get("answer"):
                A[r["key"]] = r["answer"]
    return A


def groups_of(rows, info):
    by = {}
    for n, r in enumerate(rows):
        g = info[r["scene"]]["items"].get(str(r["gid"]))
        by.setdefault((r["scene"], g["group"] if g else r["gid"]), []).append(n)
    return by


def apply(rows, info, A, mode, w=0.0, use_conf=False):
    """-> (new rows, share records [(scene, gid, used share, gt share, group size, identical)])."""
    out = [dict(r) for r in rows]
    recs = []
    for (sc, g), ix in groups_of(rows, info).items():
        mem = [n for n in ix if rows[n]["est"] is not None]
        if len(mem) < 2 or len(ix) < 2:
            continue
        T = sum(rows[n]["est"] for n in mem)
        gv = np.array([rows[n]["vol"] for n in mem])
        gs = gv / gv.sum()
        s0 = np.array([rows[n]["est"] for n in mem]) / T
        ans = A.get(f"{sc}|g{g}")
        s1 = None
        if ans:
            d = {int(x["id"]): max(float(x["share"]), 0.0) for x in ans["shares"]}
            if all(rows[n]["gid"] in d for n in mem) and sum(d[rows[n]["gid"]] for n in mem) > 0:
                v = np.array([d[rows[n]["gid"]] for n in mem])
                s1 = v / v.sum()
        if mode == "gt":
            s = gs
        elif mode == "g0" or s1 is None:
            s = s0
        elif mode == "g1":
            s = s1
        else:
            ww = w * (min(max(ans["confidence"], 0), 1) if use_conf else 1.0)
            s = (1 - ww) * s0 + ww * s1
        for n, si in zip(mem, s):
            out[n]["est"] = float(T * si)
        names = {x["name"] for x in info[sc]["items"].values() if x["group"] == g}
        recs.append((sc, [rows[n]["gid"] for n in mem], s, gs, len(ix), len(names) == 1, s1 is not None))
    return out, recs


def share_err(recs, keep):
    e = [100 * abs(a - b) for sc, ids, s, gs, *_ in recs if sc in keep for a, b in zip(s, gs)]
    return float(np.mean(e)) if e else float("nan")


def subset(rows, keep):
    return [r for r in rows if r["scene"] in keep]


def table(title, cols, info, small_ml, ref, extra=None):
    ref_rows = cols[ref]
    ix = LR.strata(ref_rows, info, small_ml)
    sc = np.array([r["scene"] for r in ref_rows], object)
    A = {k: LR.apes(v) for k, v in cols.items()}
    names = LR.STRATA[1:]
    out = [f"### {title}\n", f"| arm | n | median APE [95 % CI] | change vs {ref} [CI] | % < 10 | " + " | ".join(names) + " |", "|---|---|---|---|---|" + "---|" * len(names)]
    for k, a in A.items():
        m, lo, hi = boot_median(a, sc)
        d = ""
        if k != ref:
            dd, ci = boot(sc, a, A[ref])
            d = f"{dd:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]"
        cells = [f"{np.median(a[ix[s]]):.1f} ({len(ix[s])})" if len(ix[s]) >= 3 else "" for s in names]
        out.append(f"| {k} | {len(a)} | **{m:.1f}** [{lo:.1f}, {hi:.1f}] | {d} | {100 * (a < 10).mean():.0f} | " + " | ".join(cells) + " |")
    # group-size / identical-vs-mixed strata (items in groups with >= 2 scored members only)
    gi = {}
    for (s_, g), ixs in groups_of(ref_rows, info).items():
        names_ = {x["name"] for x in info[s_]["items"].values() if x["group"] == g}
        for n in ixs:
            gi[n] = (len(ixs), len(names_) == 1)
    cats = {"size 2": lambda t: t[0] == 2, "size 3": lambda t: t[0] == 3, "size >= 4": lambda t: t[0] >= 4,
            "identical items": lambda t: t[0] >= 2 and t[1], "mixed items": lambda t: t[0] >= 2 and not t[1], "size >= 3 mixed": lambda t: t[0] >= 3 and not t[1]}
    out += ["", "By group (items in groups with >= 2 scored members; median APE, change vs " + ref + " paired, n items):", "",
            "| arm | " + " | ".join(cats) + " |", "|---|" + "---|" * len(cats)]
    for k, a in A.items():
        cells = []
        for c, f in cats.items():
            m = np.array([n for n, t in gi.items() if f(t)], int)
            if len(m) < 3:
                cells.append("")
                continue
            s = f"{np.median(a[m]):.1f} ({len(m)})"
            if k != ref:
                dd, ci = boot(sc[m], a[m], A[ref][m])
                s += f" {dd:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]"
            cells.append(s)
        out.append(f"| {k} | " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def arms(rows, info, A, frozen=None, w=0.0, conf=False):
    cols, recs = {}, {}
    for nm, md in (("G0", "g0"), ("G1", "g1"), ("GT shares", "gt")):
        cols[nm], recs[nm] = apply(rows, info, A, md)
    if frozen:
        cols[f"G2 (w={frozen['w']}{', conf' if frozen['conf'] else ''})"], recs["G2"] = apply(rows, info, A, "g2", frozen["w"], frozen["conf"])
    return cols, recs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["tune", "test"])
    ap.add_argument("data", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("res", type=Path)
    a = ap.parse_args(argv)
    info = json.loads((ROOT / "results/plated_volume/tables/gt_info.json").read_text())
    split = json.loads((ROOT / "results/plated_volume/stack/split.json").read_text())
    rows, S = load(a.data, info, split)
    A = answers(a.out)
    allv = np.array([r["vol"] for r in rows["gt"]])
    small_ml = float(np.percentile(allv, 100 / 3))
    keep = S[a.stage]
    a.res.mkdir(parents=True, exist_ok=True)
    md = [f"Stage {a.stage}: {len(keep & {r['scene'] for r in rows['gt']})} scenes, answers for {len(A)} groups, small = GT <= {small_ml:.1f} mL (all-dev tercile)\n"]
    if a.stage == "tune":
        g = subset(rows["gt"], keep)
        sc = np.array([r["scene"] for r in g], object)
        res = {}
        for conf in (False, True):
            for w in GRID:
                new, _ = apply(g, info, A, "g2", w, conf)
                res[(conf, w)] = float(np.median(LR.apes(new)))
        best = {c: min(((v, w) for (cc, w), v in res.items() if cc == c))[1] for c in (False, True)}
        # ties -> smaller w: min over (value, w) tuples already breaks ties by smaller w
        pick = False if res[(False, best[False])] <= res[(True, best[True])] else True
        fr = dict(w=best[pick], conf=pick, tune_median={"G2": res[(False, best[False])], "G2c": res[(True, best[True])]}, grid={f"{'c' if c else ''}{w}": v for (c, w), v in res.items()})
        (a.res / "FROZEN.json").write_text(json.dumps(fr, indent=1))
        md.append("G2 weight grid (TUNE, GT masks, median per-item strict APE):\n\n| w | G2 | G2c |\n|---|---|---|\n" + "\n".join(f"| {w} | {res[(False, w)]:.2f} | {res[(True, w)]:.2f} |" for w in GRID) + f"\n\nFrozen: {fr['w']} conf={fr['conf']}\n")
        frozen = fr
    else:
        frozen = json.loads((a.res / "FROZEN.json").read_text())
    for arm in ("gt", "sam"):
        r = subset(rows[arm], keep)
        cols, recs = arms(r, info, A, frozen)
        md.append(table(f"{a.stage.upper()}, {arm.upper()} masks: per-item strict median APE", cols, info, small_ml, "G0"))
        se = "| arm | share error (pp, mean abs, group members) | groups |\n|---|---|---|\n"
        se += "\n".join(f"| {k} | {share_err(v, keep):.2f} | {len(v)} |" for k, v in recs.items())
        md.append(f"Share error inside groups ({arm.upper()} masks; G1 falls back to G0 shares where GPT output is unusable):\n\n" + se + "\n")
        nov = sum(1 for x in recs["G1"] if not x[6])
        md.append(f"Groups without a usable GPT answer: {nov} of {len(recs['G1'])}\n")
    if a.stage == "test":
        qs = []
        for f in sorted(a.out.glob("answers_*.json")):
            for r in json.loads(f.read_text()):
                if r.get("answer") and r["answer"]["question"].strip():
                    qs.append((r["key"], r["answer"]["relation"], r["answer"]["confidence"], r["answer"]["question"]))
        md.append(f"GPT clarification questions (all splits): {len(qs)} of {len(A)} groups\n\n" + "\n".join(f"- `{k}` ({rel}, conf {c:.2f}): {q}" for k, rel, c, q in qs) + "\n")
    (a.res / f"{a.stage}_tables.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
