"""Prompt ablation for naming.PROMPT_SPECIFIC: recall on real Nutrition5k plates (paired bootstrap) and empty answers on MF3D scans.

    python -m eval.prompt_n5k_ablate n5k OUT [--n 507] [--variants a,b]     # vLLM up ($OPENAI_BASE_URL); writes OUT/n5k/<variant>.json
    python -m eval.prompt_n5k_ablate mf3d OUT [--cfgs base] [--variants a,b] [--only-empty-of old]   # MF3D scans, naming only
    python -m eval.prompt_n5k_ablate boot OUT [--ref old]                  # paired bootstrap of recall, every variant vs --ref and vs new
Variants are built from the pre-robust prompt (OLD, git 0d23543) by switching the robust-fix edits c1..c5 on/off.
"""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from foodscan import naming

OLD = (
    "You are labelling a photo of a meal for a nutrition study. List every distinct food item on the plate "
    "or in the bowl. Give each the MOST SPECIFIC common English name a diner would use: the exact fruit, "
    "vegetable, meat or dish ('kiwi', 'sweet potato', 'grilled chicken breast', 'white rice'), never a "
    "category word such as 'fruit', 'vegetable', 'meat', 'food', 'side', 'snack' or 'produce'. Name whole "
    "items as they are (a whole kiwi is 'kiwi', not 'kiwi slices'). Also give main ingredients and the "
    "container ('plate', 'bowl', 'cup', 'other'). Do not list utensils, the table, drinks, or the container "
    "itself. Do not merge distinct items. Do not explain. "
    "Answer with JSON only: {\"items\": [{\"name\": str, \"ingredients\": [str], \"container\": str}]}"
)
EMPTY_HINT_ROBUST = naming.EMPTY_HINT


def build(flags: set, old: str = OLD) -> str:
    """c1 'photo of food'/'visible in the image'; c2 container sentence; c3 'table' container option; c4 'table or any surface';
    c5 never-empty clause."""
    s = old
    if "c1" in flags:
        s = s.replace("a photo of a meal", "a photo of food").replace("item on the plate or in the bowl.", "item visible in the image.")
    if "c2" in flags:
        s = s.replace("visible in the image. ", "visible in the image. The food may be on a plate or in a bowl, or sit directly on a table, board or other surface with no plate at all. ", 1) \
            if "c1" in flags else s.replace("or in the bowl. ", "or in the bowl. The food may be on a plate or in a bowl, or sit directly on a table, board or other surface with no plate at all. ", 1)
    if "c3" in flags:
        s = s.replace("'cup', 'other'", "'cup', 'table' if it sits directly on a surface, 'other'")
    if "c4" in flags:
        s = s.replace("the table, drinks", "the table or any surface, drinks")
    if "c5" in flags:
        s = s.replace("Do not explain. ", "The image always contains at least one food item, so never return an empty list. Do not explain. ")
    return s


ALL = {"c1", "c2", "c3", "c4", "c5"}
VARIANTS = {"old": set(), "new": ALL}
VARIANTS.update({c: {c} for c in sorted(ALL)})
VARIANTS.update({f"new-{c}": ALL - {c} for c in sorted(ALL)})
VARIANTS.update({"c1c5": {"c1", "c5"}, "c3c5": {"c3", "c5"}, "c1c3c5": {"c1", "c3", "c5"}, "c1c3c4c5": {"c1", "c3", "c4", "c5"},
                 "c2c5": {"c2", "c5"}, "c1c4": {"c1", "c4"}, "c1c2": {"c1", "c2"}, "c1c3": {"c1", "c3"}, "c1c2c5": {"c1", "c2", "c5"}})
VARIANTS["c2c3c4"] = {"c1", "c2", "c3", "c4"} - {"c1"}   # container wording only (c2 inserted before c1 text)


def prompt_of(v: str) -> str:
    return PROMPT_OVERRIDE.get(v) or build(VARIANTS[v])


PROMPT_OVERRIDE = {}   # extra hand-written candidates: name -> prompt text (load from OUT/candidates.json)
EMPTY_HINTS = {}       # name -> empty-retry hint text ('' = default naming.EMPTY_HINT)


def patched(v: str):
    p = prompt_of(v)
    naming.PROMPT_SPECIFIC = p
    naming.PROMPTS["specific"] = p
    naming.EMPTY_HINT = EMPTY_HINTS.get(v) or EMPTY_HINT_ROBUST


tok = lambda s: {w.rstrip("s") for w in re.findall(r"[a-z]+", s.lower()) if len(w) > 2}  # noqa: E731


def load_candidates(out: Path):
    f = out / "candidates.json"
    if f.exists():
        for k, d in json.load(open(f)).items():
            PROMPT_OVERRIDE[k] = d["prompt"]
            if d.get("empty_hint"):
                EMPTY_HINTS[k] = d["empty_hint"]
            VARIANTS.setdefault(k, set())


def n5k(a):
    from eval.naming_bench import n5k_gt, n5k_image
    ids, _, _ = n5k_gt()
    ids = ids[:a.n]
    cache = {}
    d = a.out / "n5k"; d.mkdir(parents=True, exist_ok=True)
    for v in a.variants:
        dst = d / f"{v}.json"
        if dst.exists():
            continue
        patched(v)

        def one(i):
            fr = [cache.setdefault(i, n5k_image(i))]
            try:
                it = naming.name_scan(fr, empty_retry=False)
                raw_empty = not it
                if raw_empty:
                    it = naming.name_scan(fr, empty_retry=True)
            except Exception as e:  # noqa: BLE001  runaway/unparseable JSON from the VLM: counted as an empty answer
                print("ERR", i, repr(e)[:120], flush=True)
                return i, {"names": [], "raw_empty": True, "err": True}
            return i, {"names": [x["name"] for x in it], "raw_empty": raw_empty}
        with ThreadPoolExecutor(16) as ex:
            res = dict(ex.map(one, ids))
        dst.write_text(json.dumps(res))
        print(v, "raw_empty", sum(r["raw_empty"] for r in res.values()), "final_empty", sum(not r["names"] for r in res.values()), "err", sum(bool(r.get("err")) for r in res.values()), flush=True)


def counts(names: dict, ids, gt):
    rec, tot = [], []
    for i in ids:
        mass = sum(g for _, g in gt[i]) or 1
        pt = set().union(*[tok(x) for x in names[i]]) if names[i] else set()
        r = t = 0
        for ing, g in gt[i]:
            if g >= 0.1 * mass:
                t += 1
                r += bool(tok(ing) & pt)
        rec.append(r); tot.append(t)
    return np.array(rec), np.array(tot)


def boot(a):
    from eval.naming_bench import n5k_gt
    ids, gt, _ = n5k_gt()
    res, rows = {}, []
    for f in sorted((a.out / "n5k").glob("*.json")):
        d = json.load(open(f))
        res[f.stem] = d
    ids = [i for i in ids if all(i in d for d in res.values())]
    C = {v: counts({i: d[i]["names"] for i in ids}, ids, gt) for v, d in res.items()}
    tot = next(iter(C.values()))[1]
    rng = np.random.default_rng(0)
    idx = rng.integers(0, len(ids), (10000, len(ids)))
    out = {"n_plates": len(ids), "n_ingredients": int(tot.sum()), "variants": {}}
    lines = [f"plates {len(ids)}, ingredients >=10% mass {int(tot.sum())}\n",
             "| variant | recall | delta vs old [95% CI] | delta vs new [95% CI] | empty raw/final | items/dish |", "|---|---|---|---|---|---|"]

    def ci(x, y):
        d = (x[idx].sum(1) / tot[idx].sum(1)) - (y[idx].sum(1) / tot[idx].sum(1))
        return d.mean(), *np.percentile(d, [2.5, 97.5])
    for v, (r, t) in C.items():
        o, n = ci(r, C["old"][0]), ci(r, C["new"][0]) if "new" in C else (0, 0, 0)
        e = sum(res[v][i]["raw_empty"] for i in ids), sum(not res[v][i]["names"] for i in ids)
        ipd = np.mean([len(res[v][i]["names"]) for i in ids])
        out["variants"][v] = {"recall": r.sum() / t.sum(), "d_old": o, "d_new": n, "empty_raw_final": e, "items": ipd}
        lines.append(f"| {v} | {r.sum() / t.sum():.3f} | {o[0]:+.3f} [{o[1]:+.3f}, {o[2]:+.3f}] | {n[0]:+.3f} [{n[1]:+.3f}, {n[2]:+.3f}] | {e[0]}/{e[1]} | {ipd:.2f} |")
    (a.out / "boot.json").write_text(json.dumps(out, indent=1, default=float))
    (a.out / "boot.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    # first 150 plates (the original check) and the other plates, each variant vs old
    for name, j in (("first150", np.arange(len(ids)) < 150), ("rest", np.arange(len(ids)) >= 150)):
        j = np.where(j)[0]
        for v in ("new", "c1c4"):
            if v in C:
                r, t, ro, to = C[v][0][j], C[v][1][j], C["old"][0][j], C["old"][1][j]
                ii = rng.integers(0, len(j), (10000, len(j)))
                dd = r[ii].sum(1) / t[ii].sum(1) - ro[ii].sum(1) / to[ii].sum(1)
                print(f"{name} (n={len(j)}) {v} vs old: {r.sum() / t.sum():.3f} vs {ro.sum() / to.sum():.3f} delta {dd.mean():+.3f} CI [{np.percentile(dd, 2.5):+.3f}, {np.percentile(dd, 97.5):+.3f}]")


def mf3d(a):
    from foodscan.loader import Scan
    from foodscan.naming import crop_view, pick_frames
    from eval.mf3d_naming_exp import run_cfg
    P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
    scans, boxes = P / "data/metafood3d/e2e_scans", P / "results/metafood3d/e2e/runs/naming_v2/exp/boxes"
    pairs = [(v, k) for k in sorted(p.parent.name for p in (scans / "orbit").glob("*/gt.json")) for v in ("orbit", "top1")]
    d = a.out / "mf3d"
    if a.only_empty_of:   # restrict to scans where that variant's base answer was empty (needs its base run on disk)
        pairs = [(v, k) for v, k in pairs if not json.load(open(d / a.only_empty_of / "base_noretry" / v / f"{k}.json"))["names"]]
    print("pairs", len(pairs), flush=True)
    for var in a.variants:
        patched(var)
        for cfg in a.cfgs:
            for er in ((False, True) if cfg == "base" else (True,)):
                tag = f"{cfg}" if er else f"{cfg}_noretry"
                if cfg != "base":
                    tag = cfg

                def work(t, var=var, cfg=cfg, er=er, tag=tag):
                    v, k = t
                    dst = d / var / tag / v / f"{k}.json"
                    if dst.exists():
                        return
                    try:
                        fr = pick_frames(Scan(scans / v / k, poses="arkit"), 3)
                        imgs = [f.rgb() for f in fr]
                        bj = json.loads((boxes / v / f"{k}.json").read_text())["boxes"]
                        crops = [crop_view(im, b) for im, b in zip(imgs, bj)]
                        if cfg == "base":
                            try:
                                items = naming.name_scan(imgs, empty_retry=er)
                            except Exception:  # noqa: BLE001  unparseable VLM output: an empty answer
                                items = []
                        else:
                            items = run_cfg(cfg, imgs, crops)
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        dst.write_text(json.dumps({"names": [i["name"] for i in items]}))
                    except Exception as e:  # noqa: BLE001
                        print("ERR", v, k, repr(e)[:200], file=sys.stderr, flush=True)
                with ThreadPoolExecutor(48) as ex:
                    list(ex.map(work, pairs))
                fs = list((d / var / tag).glob("*/*.json"))
                print(var, tag, "n", len(fs), "empty", sum(not json.load(open(f))["names"] for f in fs), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["n5k", "mf3d", "boot"])
    ap.add_argument("out", type=Path)
    ap.add_argument("--n", type=int, default=507)
    ap.add_argument("--variants", default="")
    ap.add_argument("--cfgs", default="base")
    ap.add_argument("--only-empty-of", default="")
    a = ap.parse_args()
    a.cfgs = a.cfgs.split(",")
    load_candidates(a.out)
    a.variants = a.variants.split(",") if a.variants else list(VARIANTS)
    assert build({"c1", "c4"}) == naming.PROMPT_SPECIFIC or a.stage == "boot", "final prompt = old + c1 + c4"
    {"n5k": n5k, "mf3d": mf3d, "boot": boot}[a.stage](a)


if __name__ == "__main__":
    main()
