"""MF3D arms: the judged name levels of docs/MF3D_SINGLE.md 3.11 (track MAIN/mf3d-arms; DEVELOPMENT assets, nothing is tuned or selected).  CPU, local; no network and no key: the verdicts are read from the
committed cache results/namejudge/judgments.jsonl through namer2_judge (this module never sends a request and never touches the key file).

    python -m eval.mfa_judged levels --src results/mf3d/arms --split results/voldial/easy_split_v2.tsv --out results/mf3d/arms/names_judged [--boot 10000] [--cat-summary results/mf3d/arms/cat/summary.json]

Per arm, the share of the scored items whose given name is right at five levels (a missed item is wrong at every level):
    exact        the scorer's `exact` column of rows_items.csv (cropname_core.match_level, norm_name)
    price        the scorer's `price` column (same nutrition-table row, or kcal per gram and density both within 15 %)
    judge J1     exact OR J1 (gpt-6-luna) relation in {same, narrower, broader}                (namer2_judge.levels: judge_ok_j1)
    judge J2     exact OR J2 (gpt-6.2-sol) relation in {same, narrower, broader}               (judge_ok_j2)
    both judges  exact OR (J1 ok AND J2 ok)                                                    (both_ok: the level "both judges accept", docs/NAMER2.md 0.6)
The levels are not all nested: exact implies both judges implies each judge, but price is neither above nor below the judge levels (docs/NAME_JUDGE.md 0.4).

Intervals are the scorer's own statistic, IMPORTED: frozen_score.boot1 (percentile bootstrap, B = 10 000, np.random.default_rng(0) afresh, clusters drawn with replacement with all their items), the FOOD CATEGORY as
the cluster (the rows' `scene` replaced by the category of the split, exactly as eval.mfa_cat does).  Identity check first: exact and price of every arm (point and both ends) must equal cat/summary.json (rnri_exact,
rnri_price) within 1e-9, n_items and the number of clusters must equal its n_items / n_scenes, and the four oracle arms must be right at every level; otherwise nothing is written (exit 1).

Where the items go (per arm): exact / accepted by both judges but not exact (same for both judges, or narrower or broader) / accepted by one judge only / rejected by both judges / missed; and, for the
pairs of the arms, the (true name, given name) pairs that both judges reject (the real naming errors), those the judges split and those both accept without an exact match; the three lists
partition the items that are not exact.  Outputs in --out: levels.json, levels.md.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from eval import frozen_score as FS
from eval import mfa_cat as MC
from eval import mfa_prep as MP
from eval import name_judge as NJ
from eval import namer2_judge as N2

AUTO = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8")
ORACLE = ("GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")
LEVELS = ("exact", "price", "judge_j1", "judge_j2", "both_ok")
TITLES = {"exact": "exact %", "price": "price level %", "judge_j1": "judge J1 %", "judge_j2": "judge J2 %", "both_ok": "both judges accept %"}
PAIR_ARM = "FROZEN1"                       # the arm whose rejected pairs docs/MF3D_SINGLE.md 3.11 lists
TOL = 1e-9


# ------------------------------------------------------------------------------------------------------------------------------ rows and levels
def read_items(src, cmap: dict[str, str]) -> dict[str, list[dict]]:
    """rows_items.csv of --src by arm, `scene` := the food category (scene_id keeps the scene), sorted by (scene_id, gid).  A scene that is not a DEV scene of the split is refused (mfa_cat.relabelled)."""
    _, items = MC._read(Path(src) / "rows_items.csv")
    out: dict[str, list[dict]] = defaultdict(list)
    for r in sorted(MC.relabelled(items, cmap), key=lambda r: (r["scene_id"], int(r["gid"]))):
        out[r["arm"]].append(r)
    return dict(out)


def judged_rows(rows: list[dict]) -> list[dict]:
    """One dict per item row of ONE arm: the five level flags (0/1), the two relations (None: no verdict was needed, identical words) and the outcome class.  A missing verdict raises
    namer2_judge.MissingVerdicts (nothing is ever defaulted)."""
    found = [int(float(r["found"])) > 0 for r in rows]
    ask = [{"true": r["true_name"], "pred": r["pred_name"] if f else "", "exact": int(float(r["exact"])) if f else 0} for r, f in zip(rows, found)]
    lv = N2.levels(ask)
    rel, _ = N2.cached([(a["true"], a["pred"]) for a in ask if a["pred"]])
    out = []
    for r, f, a, v in zip(rows, found, ask, lv):
        key = (NJ.judge_form(a["true"]), NJ.judge_form(a["pred"])) if f else None
        rl = rel.get(key) if key else None
        if not f:
            oc = "missed"
        elif a["exact"]:
            oc = "exact"
        elif v["both_ok"]:
            oc = "both_same" if rl is None or rl == ("same", "same") else "both_other"
        elif v["judge_ok_j1"] or v["judge_ok_j2"]:
            oc = "one"
        else:
            oc = "none"
        out.append({"exact": a["exact"], "price": int(float(r["price"])) if f else 0, "judge_j1": int(v["judge_ok_j1"]), "judge_j2": int(v["judge_ok_j2"]), "both_ok": int(v["both_ok"]),
                    "rel": rl, "outcome": oc})
    return out


def pair_table(rows: list[dict], jr: list[dict], outcomes: tuple[str, ...]) -> list[dict]:
    """The (true name, given name) pairs of the items of the given outcome classes, with the number of items, how many of them are right at the price level, their scenes and the two relations, most frequent first."""
    cnt, rel, scenes, priced = Counter(), {}, defaultdict(list), Counter()
    for r, j in zip(rows, jr):
        if j["outcome"] in outcomes:
            k = (r["true_name"], r["pred_name"])
            cnt[k] += 1
            priced[k] += j["price"]
            rel[k] = j["rel"]
            scenes[k].append(r["scene_id"])
    return [{"true": t, "pred": p, "items": n, "price_items": int(priced[(t, p)]), "J1": rel[(t, p)][0] if rel[(t, p)] else "", "J2": rel[(t, p)][1] if rel[(t, p)] else "", "scenes": sorted(scenes[(t, p)])}
            for (t, p), n in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))]


def arm_result(rows: list[dict], B: int) -> tuple[dict, list[dict]]:
    jr = judged_rows(rows)
    labels = [r["scene"] for r in rows]
    vec = {lv: np.array([j[lv] for j in jr], float) for lv in LEVELS}
    if not (np.all(vec["exact"] <= vec["both_ok"]) and np.all(vec["both_ok"] <= vec["judge_j1"]) and np.all(vec["both_ok"] <= vec["judge_j2"])):     # by construction; a break would be a bug
        raise SystemExit("REFUSED: the levels are not nested (exact <= both judges <= each judge)")
    oc = Counter(j["outcome"] for j in jr)
    res = {"n_items": len(rows), "n_clusters": len(set(labels)),
           "counts": {lv: int(vec[lv].sum()) for lv in LEVELS},
           "share": {lv: list(FS.boot1(vec[lv], labels, np.mean, B)) for lv in LEVELS},
           "outcomes": {k: int(oc.get(k, 0)) for k in ("exact", "both_same", "both_other", "one", "none", "missed")},
           "price_vs_both": {"price1_both1": int(((vec["price"] == 1) & (vec["both_ok"] == 1)).sum()), "price1_both0": int(((vec["price"] == 1) & (vec["both_ok"] == 0)).sum()),
                             "price0_both1": int(((vec["price"] == 0) & (vec["both_ok"] == 1)).sum()), "price0_both0": int(((vec["price"] == 0) & (vec["both_ok"] == 0)).sum())},
           "rejected_pairs": pair_table(rows, jr, ("none",)), "split_pairs": pair_table(rows, jr, ("one",)), "accepted_pairs": pair_table(rows, jr, ("both_same", "both_other"))}
    if sum(res["outcomes"].values()) != len(rows):
        raise SystemExit("REFUSED: the outcome classes do not add up to the number of items")
    return res, jr


# ------------------------------------------------------------------------------------------------------------------------------ checks and tables
def identity(arms: dict, cat_summary: dict) -> dict:
    """exact and price of every arm against the scorer's category-clustered summary.json, and the oracle arms at every level."""
    out, ok = {}, True
    for arm in (*AUTO, *ORACLE):
        a, s = arms[arm], cat_summary["absolute"][arm]
        d = {"exact": max(abs(x - y) for x, y in zip(a["share"]["exact"], s["rnri_exact"])), "price": max(abs(x - y) for x, y in zip(a["share"]["price"], s["rnri_price"])),
             "n_items_equal": a["n_items"] == s["n_items"], "n_clusters_equal": a["n_clusters"] == s["n_scenes"]}
        d["ok"] = bool(d["exact"] <= TOL and d["price"] <= TOL and d["n_items_equal"] and d["n_clusters_equal"])
        if arm in ORACLE:
            d["all_levels_full"] = all(a["counts"][lv] == a["n_items"] and all(abs(x - 1.0) <= TOL for x in a["share"][lv]) for lv in LEVELS)
            d["ok"] = bool(d["ok"] and d["all_levels_full"])
        ok = ok and d["ok"]
        out[arm] = d
    return {"against": "cat/summary.json (rnri_exact, rnri_price, n_items, n_scenes)", "tolerance": TOL, "arms": out, "ok": bool(ok)}


def _ci(t, nd: int = 1) -> str:
    return f"{100 * t[0]:.{nd}f} [{100 * t[1]:.{nd}f}, {100 * t[2]:.{nd}f}]"


def levels_md(res: dict, pair_arm: str = PAIR_ARM) -> str:
    n, k = res["n_items"], res["n_clusters"]
    L = [f"Name levels, the five automatic arms (EASY-single DEV, n = {n} scored items in {k} food categories): the share of the {n} items whose given name is right on the right item at each level, with the 95 % "
         f"category-clustered percentile bootstrap interval (B = {res['B']}, seed 0, the scorer's own `boot1`).  A missed item is wrong at every level.  The two judge columns count a name as right when it is exact or "
         f"the judge's relation is same, narrower or broader; the last column needs both judges (J1 = {res['judges']['J1']}, J2 = {res['judges']['J2']}).", "",
         "| arm | items | categories | " + " | ".join(TITLES[lv] for lv in LEVELS) + " |", "|---|---|---|" + "---|" * len(LEVELS)]
    for arm in AUTO:
        a = res["arms"][arm]
        L.append(f"| {arm} | {a['n_items']} | {a['n_clusters']} | " + " | ".join(_ci(a["share"][lv]) for lv in LEVELS) + " |")
    L += ["", f"Items right per level (of {n}): " + "; ".join(f"{arm} " + " / ".join(str(res["arms"][arm]["counts"][lv]) for lv in LEVELS) for arm in AUTO) + " (exact / price / J1 / J2 / both).",
          "", f"Price level against \"both judges accept\" (items: both right / price only / judges only / neither): " + "; ".join(
              f"{arm} " + " / ".join(str(res["arms"][arm]["price_vs_both"][k_]) for k_ in ("price1_both1", "price1_both0", "price0_both1", "price0_both0")) for arm in AUTO) + ".",
          "", f"The four oracle rows ({', '.join(ORACLE)}) carry the true name: {n} of {n} items at all five levels (checked, `checks.identity`).", "",
          f"Where the {n} items go ({k} categories; the classes add up to {n} in every row).  `both accept, not exact` splits into pairs that both judges call `same` (a synonym or a spelling variant) and pairs with a narrower or "
          "broader name for at least one judge.", "",
          "| arm | exact | both accept, not exact: same | both accept, not exact: narrower or broader | accepted by one judge only | rejected by both | missed | items |", "|---|---|---|---|---|---|---|---|"]
    for arm in AUTO:
        o = res["arms"][arm]["outcomes"]
        L.append(f"| {arm} | {o['exact']} | {o['both_same']} | {o['both_other']} | {o['one']} | {o['none']} | {o['missed']} | {res['arms'][arm]['n_items']} |")
    a = res["arms"][pair_arm]
    L += ["", f"{pair_arm}: the name pairs that both judges reject (relation group or different for J1 and for J2; {a['outcomes']['none']} of the {a['n_items']} items, {len(a['rejected_pairs'])} pairs; "
          "items = the number of scenes with that pair):", "", "| items | true name | name given | J1 | J2 | of which right at the price level |", "|---|---|---|---|---|---|"]
    L += [f"| {p['items']} | {p['true']} | {p['pred']} | {p['J1']} | {p['J2']} | {p['price_items']} |" for p in a["rejected_pairs"]]
    L += ["", f"{pair_arm}: the pairs the judges split (one accepts, the other rejects; {a['outcomes']['one']} items, {len(a['split_pairs'])} pairs; wrong at the level \"both judges accept\"):", "",
          "| items | true name | name given | J1 | J2 | of which right at the price level |", "|---|---|---|---|---|---|"]
    L += [f"| {p['items']} | {p['true']} | {p['pred']} | {p['J1']} | {p['J2']} | {p['price_items']} |" for p in a["split_pairs"]]
    n_acc = a["outcomes"]["both_same"] + a["outcomes"]["both_other"]
    L += ["", f"{pair_arm}: the names both judges accept although they are not exact ({n_acc} items, {len(a['accepted_pairs'])} pairs; right at the level \"both judges accept\", wrong at the exact level):", "",
          "| items | true name | name given | J1 | J2 | of which right at the price level |", "|---|---|---|---|---|---|"]
    L += [f"| {p['items']} | {p['true']} | {p['pred']} | {p['J1']} | {p['J2']} | {p['price_items']} |" for p in a["accepted_pairs"]]
    return "\n".join(L) + "\n"


def build(src, split, B: int, cat_summary=None) -> dict:
    src = Path(src)
    cmap = MC.category_map(MP.read_split(split))
    items = read_items(src, cmap)
    missing = [a for a in (*AUTO, *ORACLE) if a not in items]
    if missing:
        raise SystemExit(f"REFUSED: arms {missing} are not in {src / 'rows_items.csv'}")
    arms = {arm: arm_result(items[arm], B)[0] for arm in (*AUTO, *ORACLE)}
    cs = json.loads(Path(cat_summary or src / "cat" / "summary.json").read_text())
    idc = identity(arms, cs)
    n = {a["n_items"] for a in arms.values()}
    c = {a["n_clusters"] for a in arms.values()}
    if len(n) != 1 or len(c) != 1:
        raise SystemExit(f"REFUSED: the arms do not share one item set (items {sorted(n)}, clusters {sorted(c)})")
    return {"B": B, "unit": "food category", "levels": list(LEVELS), "n_items": n.pop(), "n_clusters": c.pop(),
            "judges": {"J1": "gpt-6-luna", "J2": "gpt-6.2-sol", "effort": N2.EFFORT, "rubric": NJ.RUBRIC_HASH, "ok_relations": sorted(NJ.OK_RELATIONS)},
            "arms": arms, "checks": {"identity": idc}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["levels"])
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--split", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=FS.B_DEFAULT)
    ap.add_argument("--cat-summary", type=Path)
    a = ap.parse_args(argv)
    try:
        res = build(a.src, a.split, a.boot, a.cat_summary)
    except N2.MissingVerdicts as e:
        print(f"STOPPED, a judge verdict is missing (nothing written, nothing sent): {str(e)[:600]}")
        return 1
    if not res["checks"]["identity"]["ok"]:
        print("REFUSED: the identity check failed, nothing written: " + json.dumps(res["checks"]["identity"], default=float)[:1500])
        return 1
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "levels.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    (a.out / "levels.md").write_text(levels_md(res))
    for arm in AUTO:
        x = res["arms"][arm]
        print(f"{arm:8s} items {x['n_items']} categories {x['n_clusters']}  " + "  ".join(f"{lv} {x['counts'][lv]}" for lv in LEVELS))
    print(f"identity ok: {res['checks']['identity']['ok']} -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
