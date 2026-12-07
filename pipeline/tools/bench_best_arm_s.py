"""bench_best_arm_s: population 4 of amendment A1 (the single-food development scenes through the full pipeline, section 2.4) and the quoted sections 7 (calories) and 8 (single foods, weighed real scans) of
docs/BENCH_BEST_ARM.md.  Reads only committed files; the arms are the committed module's (pipeline/eval/fullplates_thin.py, unchanged).

    PYTHONPATH=pipeline:. python3 pipeline/tools/bench_best_arm_s.py [--part all|quotes|pop4] [--B 10000] [--out results/bench_best_arm] [--doc docs/BENCH_BEST_ARM.md] [--no-doc]

Population 4: the committed development replay rows of the chain's own kept items on the 51 single-food development scenes (results/mf3d/tv/tv_rows_single_{frozen1,base}.csv; frozen configuration 1 at the low-ring
capture and the shipped chain at the standard capture, iPhone model only) joined to the benchmark's published scorer rows (results/mf3d/arms/rows_items.csv: truth, found flags, published volumes) by the
committed `FC.join_root` (amendment A1 of stage 2 is applied there), then `FC.prepare_frame`, `TH.attach_names`, `TH.make_cell(..., "K", ...)` and `TH.plate_frame_k`; statistics are those of
pipeline/tools/bench_best_arm.py with scenes and, next to them, food categories as clusters.  Identity first: R0 per item equals the published rows, the roles equal the identity tool's, the declared counts hold.
The 46 scenes of the volume-dial rows (results/voldial/round2b/r2b_sam_items.csv) are the part the blend's weights were chosen on.  No true-mask rows are computed here.
Quoted sections: lines are copied from the committed documents by this script, with the source lines and the commit of the source printed; nothing is recomputed and no file of the held-out single-food scoring is opened.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from tools import bench_best_arm as BB
from tools import bench_best_arm_g as BG

REPO, OUT, DOC = BB.REPO, BB.OUT, BB.DOC
TH, FC = BB.TH, BB.FC
ARMS = ("R0", "C2", "C1", "T2_C1")
PAIRS = (("T2_C1", "R0"), ("C1", "R0"), ("T2_C1", "C1"))
NAME = BB.ARM_NAME
ROOTS4 = (("frozen1", "FROZEN1", "low-ring capture (T2), frozen configuration 1"), ("base", "BASE", "standard capture (T0), the shipped chain"))
PARTS = (("all", "all development scenes"), ("in46", "the scenes of the volume-dial rows (in-sample for the blend's weights)"), ("out5", "the scenes that are not in the volume-dial rows (not used for the weights)"))
SOURCES_S = ("results/mf3d/tv/tv_rows_single_frozen1.csv", "results/mf3d/tv/tv_rows_single_base.csv", "results/mf3d/tv/identity_items_single_frozen1.csv", "results/mf3d/tv/identity_items_single_base.csv",
             "results/mf3d/arms/rows_items.csv", "results/voldial/round2b/r2b_sam_items.csv", "docs/MF3D_SINGLE.md")
QUOTED_DOCS = ("docs/FULL_PLATES_KCAL.md", "docs/VOL_DIAL.md", "docs/FULL_PLATES.md")
INTRO4 = ("Population 4 of amendment A1 (section 0.A1): the single-food development scenes (one food alone on a plate) through the full pipeline, with the chain's own masks and names, at the standard capture "
          "(the shipped chain, BASE) and at the low-ring capture (frozen configuration 1, FROZEN1), under the iPhone LiDAR model. The rows are the committed development replay in `results/mf3d/tv/` (its README "
          "says how they were made and checked) joined to the benchmark's published scorer rows `results/mf3d/arms/rows_items.csv`; the arms are computed by the committed module `eval.fullplates_thin` as on the "
          "plates, and amendment A1 of stage 2 (a plane volume that is empty where the envelope is not above zero) is applied by the committed join `eval.fullplates_chain.join_root`. **In-sample for the blend's "
          "weights:** the owner chose the blend's weights on the development scenes of the volume-dial study, and the scenes of its rows are the part marked in-sample; the other scenes were not used for the "
          "weights and are shown separately. Every scene has been looked at before: DEVELOPMENT, descriptive. Error as in section 2 (strict per item); intervals are 95 % percentile bootstrap intervals with scenes as "
          "clusters (the first scorer's routine) and, next to them, with food categories as clusters (as the single-food studies used). A scene holds one food, so the scene total differs from the item only where the "
          "chain kept an extra item. **Second sensor model: no rows** (no chain run exists under it). **True masks (the ceiling for the masks): no rows computed in this version.** The held-out single-food objects "
          "are not touched; their one scoring is quoted in section 8.")
INTRO7 = ("Stage 5 (`docs/FULL_PLATES_KCAL.md`) prices the volumes of every arm into calories per plate with two price paths: K, the chain's own prices (the item's name decides the price), and E, exact calories per "
          "mL of the true food. This section quotes stage 5's headline next to R0 and C1 for T2(C1): nothing is recomputed here, and the source's own labels stand (for instance 'sixth use of these rows' where the "
          "held-out families enter). The unit is the median per-plate calorie error in percent with a 95 % interval (scenes as clusters); the second table of each pair is the difference to R0 in points (arm "
          "minus R0, paired). Label: DEVELOPMENT, descriptive; simulated scans only; no calorie number of this sheet is a confirmatory number.")
INTRO8 = ("The held-out single-food objects were scored once, with the blend frozen beforehand; that scoring is quoted from `docs/VOL_DIAL.md` with its label, and no file of it is opened by this sheet. The two weighed "
          "real scans (kiwi and sweet potato in two scans; truth = weighed mass over handbook density) are quoted from `docs/FULL_PLATES.md`. The arms there are R0 (the shipped gate), C2 (plane closing) and C1 "
          "(the blend). **T2(C1) has no rows on the held-out single foods and none on the real scans:** the thin-sheet cap was computed on simulated plates and on the single-food development scenes only "
          "(population 4, section 2.4).")


def fmt(x, nd: int = 1) -> str:
    return BG.fmt(x, nd)


def iv(m, lo, hi) -> str:
    return BG.iv(m, lo, hi)


# ------------------------------------------------------------------------------------------------------------------------------ population 4
def build_root(tag: str, arm: str, prior, items_all: pd.DataFrame) -> tuple:
    root = f"single_{tag}"
    tv = pd.read_csv(REPO / f"results/mf3d/tv/tv_rows_single_{tag}.csv", low_memory=False, dtype={"scene": str})
    items = items_all[items_all["arm"] == arm].sort_values(["scene", "gid"]).reset_index(drop=True)
    fam = {(s, int(g)): f for s, g, f in zip(items["scene"], items["gid"], items["family"])}

    def derive(missing):
        return pd.DataFrame({"family": [fam[(s, int(g))] for s, g in zip(missing["scene"], missing["gid"])], "hold": [0] * len(missing)})

    empty = pd.DataFrame({"scene": pd.Series([], dtype=object), "item_id": pd.Series([], dtype="int64"), "family": pd.Series([], dtype=object), "hold": pd.Series([], dtype="int64"),
                          "true_vol_ml": pd.Series([], dtype=float), "geom_vol_ml": pd.Series([], dtype=float), "dual_v_carve": pd.Series([], dtype=float), "dual_v_plane": pd.Series([], dtype=float)})
    rr, nonrow, facts = FC.join_root(root, tv, items, empty, derive=derive)
    lut = {(root, str(s), int(c)): n for s, c, n in zip(tv["scene"], tv["chain_item_id"], tv["item_name"])}
    frame = TH.attach_names(FC.prepare_frame(rr, "SINGLE"), lut)
    cell = TH.make_cell(f"S/{tag}", "K", "val", "ip", frame, prior)
    pf, _, extra_scenes = TH.plate_frame_k(cell, nonrow, prior)
    f = cell.frame
    p = {"key": tag, "cell": cell, "frame": f, "vt": f["vt"].to_numpy(float), "found": f["found"].to_numpy(bool), "scene": f["scene"].astype(str).to_numpy(object), "category": f["family"].astype(str).to_numpy(object),
         "arms": {a: np.asarray(cell.outs[a], float) for a in ARMS}, "affected": np.asarray(cell.aff["T2_C1"], bool), "pf": pf, "nonrow": nonrow, "extra_scenes_changed": sorted(extra_scenes.get("T2_C1", set()))}
    facts = {k: v for k, v in facts.items() if k in ("scored_items", "found", "missed", "hold_items", "plates", "chain_rows", "chain_rows_that_are_rows", "nonrow_chain_rows")}
    return p, facts, items


def identity_checks_s(roots: dict, items_all: pd.DataFrame, dial: set) -> list:
    checks: list = []
    for tag, arm, _ in ROOTS4:
        p, facts, items = roots[tag]
        f = p["frame"]
        mine = pd.DataFrame({"scene": p["scene"].astype(str), "ape": BB.SP.ape(p["arms"]["R0"], p["vt"]), "v": p["arms"]["R0"], "found": p["found"], "gid": p["cell"].src["gid"].astype(int).to_numpy()})
        j = mine.merge(items[["scene", "gid", "ape", "V_hat", "found"]].rename(columns={"ape": "ape_pub", "found": "found_pub"}), on=["scene", "gid"], how="outer", indicator=True)
        keys_ok = bool((j["_merge"] == "both").all()) and not mine.duplicated(["scene", "gid"]).any()
        d_ape = BB._max_abs(j["ape"], j["ape_pub"]) if keys_ok else float("inf")
        found_ok = bool(keys_ok and (j["found"].astype(int).to_numpy() == j["found_pub"].astype(int).to_numpy()).all())
        fnd = j[j["found"].fillna(False).astype(bool)] if keys_ok else j.iloc[:0]
        rel_v = float(np.max(np.abs(fnd["v"].to_numpy(float) - fnd["V_hat"].to_numpy(float)) / np.maximum(np.abs(fnd["v"].to_numpy(float)), 1e-12))) if keys_ok and len(fnd) else float("inf")
        BB._add(checks, f"s.items_{tag}", f"R0 per item of {arm} equals the benchmark's published scorer rows (results/mf3d/arms/rows_items.csv): same {len(items)} items, same found flags, strict error equal to "
                f"{BB.TOL_ABS}, volumes of found items equal (relative 1e-9)", keys_ok and found_ok and d_ape <= BB.TOL_ABS and rel_v <= 1e-9, items=int(len(mine)), published_items=int(len(items)),
                max_abs_diff_ape=d_ape, max_rel_diff_volume=rel_v)
        ident = pd.read_csv(REPO / f"results/mf3d/tv/identity_items_single_{tag}.csv", low_memory=False)
        roles = ident["role"].astype(str).value_counts().to_dict() if "role" in ident.columns else {}
        ok = (roles.get("scored", -1) == len(items) == facts["scored_items"] and roles.get("extra", -1) == len(p["nonrow"]) == facts["nonrow_chain_rows"]
              and facts["chain_rows"] == facts["chain_rows_that_are_rows"] + facts["nonrow_chain_rows"] and facts["hold_items"] == 0)
        BB._add(checks, f"s.roles_{tag}", f"the join of {arm}'s chain rows to the published rows has as many scored and extra items as the identity tool's role column (results/mf3d/tv/identity_items_single_{tag}.csv), "
                "every chain row is a scored or an extra item, and no item is of a held-out family", ok, roles=roles, **facts)
    a, b = (set(zip(roots[t][0]["scene"], roots[t][0]["cell"].src["gid"].astype(int))) for t in ("frozen1", "base"))
    scenes = set(roots["frozen1"][0]["scene"])
    cats = items_all[items_all["arm"] == "FROZEN1"].drop_duplicates("scene").set_index("scene")["family"]
    BB._add(checks, "s.declared_counts", "the two captures hold the same scored items; the scenes are the 51 development scenes in 22 categories, and the scenes of the volume-dial rows among them are 46 in 21 categories (amendment A1)",
            a == b and len(a) == 51 and len(scenes) == 51 and cats.nunique() == 22 and len(scenes & dial) == 46 and cats[sorted(scenes & dial)].nunique() == 21, scored=len(a), scenes=len(scenes),
            categories=int(cats.nunique()), dial_scenes=len(scenes & dial), dial_categories=int(cats[sorted(scenes & dial)].nunique()))
    return checks


def stats_root(p: dict, dial: set, cat_of_scene: dict, B: int) -> dict:
    scene, cat, pf = p["scene"], p["category"], p["pf"]
    pf_scene = pf["scene"].astype(str).to_numpy(object)
    pf_cat = np.array([cat_of_scene[s] for s in pf_scene], dtype=object)
    inn = np.isin(scene.astype(str), list(dial))
    masks = {"all": np.ones(len(scene), bool), "in46": inn, "out5": ~inn}
    out = {}
    for part, m in masks.items():
        if not m.any():
            out[part] = None
            continue
        pm = np.isin(pf_scene, list(set(scene[m])))
        r = {"scenes": int(len(set(scene[m]))), "categories": int(len(set(cat[m]))), "items": int(m.sum()), "found": int(p["found"][m].sum()), "cap_changes_items": int(p["affected"][m].sum()),
             "arms": {}, "plate": {}, "paired": {}}
        for lab, labels, plabels in (("scene", scene, pf_scene), ("category", cat, pf_cat)):
            r["arms"][lab] = {a: BB.item_stats(p["arms"][a][m], p["vt"][m], p["found"][m], labels[m], B) for a in ARMS}
            pfx = pf[pm].reset_index(drop=True).assign(scene=plabels[pm])
            r["plate"][lab] = {a: BB.plate_stats(pfx, a, B) for a in ARMS}
            r["paired"][lab] = {f"{a}_vs_{ref}": BB.paired_stats(p["arms"][a][m], p["arms"][ref][m], p["vt"][m], labels[m], B) for a, ref in PAIRS}
        out[part] = r
    return out


def expectations_s(res: dict) -> list:
    out = []
    lo = res["frozen1"]["all"]
    c1, r0 = lo["arms"]["scene"]["C1"]["median"], lo["arms"]["scene"]["R0"]["median"]
    out.append({"id": "g", "text": "identity: with the true masks at the standard capture the sheet reproduces the committed scores of the volume-dial study on the 46 scenes (shipped gate 16.1, plane closing 7.7, blend 7.0)", "held": None,
                "verdict": "not evaluated: no true-mask rows of the single foods were computed in this version (the first step for the next worker)", "values": {}})
    half = bool(7.0 <= c1 <= 10.0 and c1 < r0)
    out.append({"id": "h", "text": "with the pipeline's masks the blend is within 2 points of its true-mask value at each capture, and at the low-ring capture it lies between 7 and 10 %, below the 12.6 % of frozen configuration 1 on the 51 scenes",
                "held": None if half else False, "values": {"C1 median at the low-ring capture, all scenes": c1, "R0 median at the low-ring capture, all scenes": r0},
                "verdict": (f"half evaluated: at the low-ring capture C1's median, {c1:.2f} %, " + ("lies between 7 and 10 % and below R0's " + f"{r0:.2f} %" if half else f"does not lie between 7 and 10 % and below R0's {r0:.2f} %") +
                            "; the half that compares with the true-mask value is not evaluated (no true-mask rows): " + ("not decidable here" if half else "failed on the evaluated half"))})
    n = {t: res[t]["all"]["cap_changes_items"] for t in ("frozen1", "base")}
    out.append({"id": "i", "text": "the cap changes no item, or at most 2", "held": bool(all(v <= 2 for v in n.values())), "values": {"items changed, low-ring capture": n["frozen1"], "items changed, standard capture": n["base"]}, "verdict": ""})
    return out


def table_root(r: dict, tag: str, title: str) -> str:
    out = [f"**{title}** (iPhone LiDAR model; chain's masks and names; DEVELOPMENT; in-sample for the blend's weights on the in-sample part)", "",
           "| Part | Scenes (categories) | Items | Arm | Median error per item, % [95 %, scenes as clusters] | [95 %, categories as clusters] | Mean, % | Within 10 % | Median error of the scene total, % [scenes] | [categories] |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for part, label in PARTS:
        q = r[part]
        if q is None:
            out.append(f"| {label} | no rows | | | | | | | | |")
            continue
        for i, a in enumerate(ARMS):
            s, c = q["arms"]["scene"][a], q["arms"]["category"][a]
            ps, pc = q["plate"]["scene"][a], q["plate"]["category"][a]
            out.append(f"| {label if i == 0 else ''} | {str(q['scenes']) + ' (' + str(q['categories']) + ')' if i == 0 else ''} | {q['items'] if i == 0 else ''} | {NAME[a]} | {iv(s['median'], s['lo'], s['hi'])} | "
                       f"[{fmt(c['lo'])}, {fmt(c['hi'])}] | {fmt(s['mean'])} | {fmt(100 * s['le10'])} % | {iv(ps['plate_median'], ps['plate_lo'], ps['plate_hi'])} | [{fmt(pc['plate_lo'])}, {fmt(pc['plate_hi'])}] |")
    return "\n".join(out)


def table_paired4(res: dict) -> str:
    out = ["| Capture | Part | T2(C1) minus R0, points [scenes] ([categories]) | C1 minus R0 | T2(C1) minus C1 | Items the cap changes |", "|---|---|---|---|---|---|"]
    for tag, _, title in ROOTS4:
        for part, label in PARTS:
            q = res[tag][part]
            if q is None:
                continue
            cells = []
            for c in ("T2_C1_vs_R0", "C1_vs_R0", "T2_C1_vs_C1"):
                s, k = q["paired"]["scene"][c], q["paired"]["category"][c]
                cells.append(f"{iv(s['diff'], s['lo'], s['hi'])} ([{fmt(k['lo'])}, {fmt(k['hi'])}])")
            out.append(f"| {title} | {label} | " + " | ".join(cells) + f" | {q['cap_changes_items']} of {q['items']} |")
    return "\n".join(out)


def block_pop4(res: dict, exps: list, checks: list, roots: dict, cmp12: dict) -> str:
    parts = [table_root(res[t], t, title) for t, _, title in ROOTS4]
    parts.append("Paired differences of the medians (arm minus reference, points; scene-clustered 95 % interval, then the category-clustered one):\n\n" + table_paired4(res))
    ex = [f"scenes holding a kept extra item that the cap changes: {', '.join(roots[t][0]['extra_scenes_changed']) or 'none'} ({title})" for t, _, title in ROOTS4]
    parts.append("Items the cap changes are counted over the scored items; extras: " + "; ".join(ex) + ". " + f"R0 at the low-ring capture on all scenes: median {cmp12['mine']:.2f} %; the document `docs/MF3D_SINGLE.md` (line {cmp12['line']}) prints {cmp12['doc_median']} [{cmp12['doc_lo']}, {cmp12['doc_hi']}] for FROZEN1 (categories as clusters); this sheet's category-clustered interval is [{cmp12['mine_lo']:.1f}, {cmp12['mine_hi']:.1f}].")
    out = ["| Expectation (amendment A1) | Statement | Values | Verdict |", "|---|---|---|---|"]
    for e in exps:
        vals = ", ".join(f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in e["values"].items())
        verdict = e["verdict"] or ("held" if e["held"] else "failed")
        out.append(f"| ({e['id']}) | {e['text']} | {vals} | {verdict} |")
    parts.append("\n".join(out))
    parts.append("Identity checks of population 4 (the generator stops if one fails):\n\n" + BB.block_identity(checks))
    return "\n\n".join(parts)


# ------------------------------------------------------------------------------------------------------------------------------ quotes
def _lines(rel: str) -> list:
    return (REPO / rel).read_text(encoding="utf-8").split("\n")


def _find(lines: list, prefix: str, start: int = 0) -> int:
    for k in range(start, len(lines)):
        if lines[k].startswith(prefix):
            return k
    raise BB.BenchError(f"quote: no line starts with {prefix!r}")


def _heading(lines: list, i: int) -> str:
    while i >= 0 and not re.match(r"#{1,6} ", lines[i]):
        i -= 1
    return lines[i].lstrip("# ").strip() if i >= 0 else ""


def _q(ls: list) -> str:
    return "\n".join(("> " + x) if x.strip() else ">" for x in ls)


def quote_kcal() -> str:
    rel = "docs/FULL_PLATES_KCAL.md"
    L = _lines(rel)
    i1, i2 = _find(L, "**order step 1, path K"), _find(L, "**order step 2: all plates of the first sealed set")
    end = _find(L, "<!-- end: kcal5_headline -->", i2)
    keep1 = [x for x in L[i1:i2] if x.startswith(("**order step 1", "| cell |", "|---", "| validation plates"))]
    c = BB.git("log", "-1", "--format=%h", "--", rel)
    return "\n\n".join([f"Sources: `{rel}` (commit {c}).",
                        f"Quoted unchanged from `{rel}`, section 5 (heading \"{_heading(L, i1)}\"), lines {i1 + 1} to {i2} (only the heading lines, the table headers and the row of the validation plates of order step 1) with the source's own labels:",
                        _q(keep1),
                        f"Quoted unchanged from `{rel}`, lines {i2 + 1} to {end} (order step 2: all plates of the first sealed set; the held-out families enter; the source labels it 'sixth use of these rows'):",
                        _q([x for x in L[i2:end]]).rstrip(">\n ")])


def quote_single() -> str:
    rel_v, rel_f = "docs/VOL_DIAL.md", "docs/FULL_PLATES.md"
    V, F = _lines(rel_v), _lines(rel_f)
    a = _find(V, "**What was scored.** The 28 TEST scenes")
    b = _find(V, "1. *Size of the error.* At T0 with GT masks the score of C1 is")
    c = _find(V, "3. *Difference to the shipped gate*")
    cv, cf = BB.git("log", "-1", "--format=%h", "--", rel_v), BB.git("log", "-1", "--format=%h", "--", rel_f)
    t = _find(F, "**Transfer check on the four real item-scan cells")
    h = _find(F, "APE in percent of every arm on the four cells", t)
    tab = [x for x in F[h + 1:h + 12] if x.startswith("|")][:6]
    cut = ["| " + " | ".join(cells[:4]) + " |" if k != 1 else "|---|---|---|---|" for k, cells in enumerate([[y.strip() for y in x.strip().strip("|").split("|")] for x in tab])]
    lim = _find(F, "Limit of every report of C1:")
    return "\n\n".join([f"Sources: `{rel_v}` (commit {cv}), `{rel_f}` (commit {cf}).",
                        f"**The held-out single-food objects** (the TEST scoring of the frozen arms, one event; quoted unchanged from `{rel_v}`, lines {a + 1}, {b + 1} and {c + 1}, under the headings \"{_heading(V, a)}\" and \"{_heading(V, b)}\"; "
                        "the numbers concern the blend C1 and the shipped gate R0, not T2(C1); nothing of this scoring is recomputed or opened here):",
                        _q([V[a], "", V[b], "", V[c]]),
                        f"**The two weighed real scans** (quoted unchanged from `{rel_f}`, lines {t + 1} and {h + 1} to {h + len(tab) + 1}, only the columns cell, R0, C2 and C1 of the source's table):",
                        _q([F[t], "", F[h], ""] + cut),
                        f"The source's limit of every report of C1 (`{rel_f}`, line {lim + 1}):", _q([F[lim]])])


# ------------------------------------------------------------------------------------------------------------------------------ driver
def ensure_before(doc: str, anchor: str, heading: str, name: str, intro: str) -> str:
    if f"<!-- block: {name} -->" in doc:
        return doc
    i = doc.index("\n" + anchor + "\n") + 1
    return doc[:i] + f"{heading}\n\n{intro}\n\n<!-- block: {name} -->\n<!-- end: {name} -->\n\n" + doc[i:]


def run(part: str, B: int, out: Path, doc_path: Path | None, log=print) -> dict:
    t0 = time.time()
    recs = [BB.source_record(r) for r in SOURCES_S + QUOTED_DOCS]
    log("sources: " + ", ".join(f"{r['path'].split('/')[-1]}@{r['commit']}{'' if r['clean'] else ' (DIRTY)'}" for r in recs))
    out.mkdir(parents=True, exist_ok=True)
    blocks, bench = {}, {"B": B, "sources": recs, "label": "development, descriptive; simulated scans only; in-sample for the blend's weights on the in-sample part"}
    if part in ("all", "quotes"):
        blocks["bench_kcal"], blocks["bench_single_quote"] = quote_kcal(), quote_single()
    if part in ("all", "pop4"):
        prior = TH.load_prior(REPO / "results/fullplates/thin/prior_table.csv")
        items_all = pd.read_csv(REPO / "results/mf3d/arms/rows_items.csv", low_memory=False, dtype={"scene": str})
        dial = set(pd.read_csv(REPO / "results/voldial/round2b/r2b_sam_items.csv", usecols=["scene"], dtype={"scene": str})["scene"])
        roots = {}
        for tag, arm, _ in ROOTS4:
            roots[tag] = build_root(tag, arm, prior, items_all)
        log(f"population 4 built ({round(time.time() - t0, 1)} s)")
        checks = identity_checks_s(roots, items_all, dial)
        for c in checks:
            log(f"  [{'ok' if c['ok'] else 'FAILED'}] {c['id']}")
        (out / "identity_s.json").write_text(json.dumps({"B": B, "checks": checks}, indent=1, default=BB._jsonable))
        BB.require_identity(checks)
        cat_of_scene = items_all[items_all["arm"] == "FROZEN1"].drop_duplicates("scene").set_index("scene")["family"].astype(str).to_dict()
        res = {tag: stats_root(roots[tag][0], dial, cat_of_scene, B) for tag, _, _ in ROOTS4}
        exps = expectations_s(res)
        doc12 = next((k, ln) for k, ln in enumerate(_lines("docs/MF3D_SINGLE.md")) if ln.startswith("| FROZEN1 | 22 | 51 |"))
        m = re.search(r"\| (\d+\.\d) \[(-?\d+\.\d), (-?\d+\.\d)\] \|", doc12[1])
        mine = res["frozen1"]["all"]["arms"]["category"]["R0"]
        cmp12 = {"line": doc12[0] + 1, "doc_median": m.group(1), "doc_lo": m.group(2), "doc_hi": m.group(3), "mine": mine["median"], "mine_lo": mine["lo"], "mine_hi": mine["hi"]}
        BB._add(checks, "s.r0_median_as_documented", "R0 at the low-ring capture on the 51 development scenes has the median error that docs/MF3D_SINGLE.md prints for FROZEN1 (rounded to one decimal)", f"{mine['median']:.1f}" == m.group(1), **cmp12)
        BB.require_identity(checks)
        (out / "identity_s.json").write_text(json.dumps({"B": B, "checks": checks}, indent=1, default=BB._jsonable))
        flat = [{"capture": t, "part": pa, "cluster": lab, "arm": a, "scenes": q["scenes"], "items": q["items"], "cap_changes_items": q["cap_changes_items"] if a == "T2_C1" else 0, **s}
                for t, per in res.items() for pa, q in per.items() if q for lab in ("scene", "category") for a, s in q["arms"][lab].items()]
        pd.DataFrame(flat).to_csv(out / "s_headline.csv", index=False)
        pd.DataFrame([{"capture": t, "part": pa, "cluster": lab, "comparison": c, **s} for t, per in res.items() for pa, q in per.items() if q for lab in ("scene", "category") for c, s in q["paired"][lab].items()]).to_csv(out / "s_paired.csv", index=False)
        pd.DataFrame([{"capture": t, "part": pa, "cluster": lab, "arm": a, **s} for t, per in res.items() for pa, q in per.items() if q for lab in ("scene", "category") for a, s in q["plate"][lab].items()]).to_csv(out / "s_plates.csv", index=False)
        blocks["bench_pop4"] = block_pop4(res, exps, checks, roots, cmp12)
        bench.update(checks=checks, tables=res, expectations=exps, facts={t: roots[t][1] for t in roots})
    bench["code"] = {"generator_sha256": BB.sha256_file(Path(__file__)), "git_head": BB.git("rev-parse", "--short=12", "HEAD")}
    (out / f"bench_s_{part}.json").write_text(json.dumps(bench, indent=1, default=BB._jsonable))
    if doc_path is not None:
        text = Path(doc_path).read_text()
        if "bench_kcal" in blocks:
            text = BG.ensure_block(text, "## 7. Calories (quoted from stage 5)", "bench_kcal", INTRO7)
            text = BG.ensure_block(text, "## 8. Single foods and the two weighed real scans (quoted)", "bench_single_quote", INTRO8)
        if "bench_pop4" in blocks:
            text = ensure_before(text, "## 3. Per plate", "### 2.4 Population 4 (amendment A1): the single-food development scenes through the full pipeline", "bench_pop4", INTRO4)
        for name, content in blocks.items():
            text = BB.splice(text, name, content)
        Path(doc_path).write_text(text)
    log(f"done in {round(time.time() - t0, 1)} s")
    return blocks


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--part", choices=("all", "quotes", "pop4"), default="all")
    ap.add_argument("--B", type=int, default=BB.B_DEFAULT)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--doc", type=Path, default=DOC)
    ap.add_argument("--no-doc", action="store_true")
    a = ap.parse_args(argv)
    run(a.part, a.B, a.out, None if a.no_doc else a.doc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
