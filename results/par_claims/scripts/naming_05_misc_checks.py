"""naming claims audit, script 5: smaller checks of docs/NAME_3D.md that need a count or a ratio.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/naming_05_misc_checks.py

 1. Uni3D / PointLLM numbers of section D5 against results/name3d/dev/pllm_uni3d_score_dev.md and pointllm_answers_dev.json.gz.
 2. Section D3 text: counts of the wrong B0 answers of the 8B and of the Qwen3.5-2B 'kiwi' collapse, from the committed raw names (results/name3d/dev/raw_dev_grid.tar.gz).
 3. Section D7 and TEST (4): share of the per-scan gap between the stored names and the true names that each arm closes (kcal_*.md).
 4. Section D6: totals of results/name3d/dev/F2_q8_gt_price.md against the numbers of the document.
 5. Section D2: the F3 diagnostic (truth on the list) against the A1 'chooser at most about 15 points' decomposition.
Writes results/par_claims/naming_recompute/05_misc_checks.json
"""
import collections
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import naming_common as K  # noqa: E402

N3 = K.RES / "name3d"
out = {}

# ---------------------------------------------------------------- 1. Uni3D / PointLLM
rows = []   # (section, arm, exact, row, price)
sec = None
for ln in (N3 / "dev/pllm_uni3d_score_dev.md").read_text().splitlines():
    if ln.startswith("### "):
        sec = ln[4:].split(" /")[0].strip()
    m = re.match(r"\|\s*(R\.uni3d\.\S+|D\.pointllm\.\S+)\s*\|\s*([\d.]+) \[[^\]]*\]\s*\|\s*([\d.]+) \[[^\]]*\]\s*\|\s*([\d.]+) \[[^\]]*\]", ln)
    if m and sec in ("gt", "sam"):
        rows.append((sec, m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4))))
uni = {}
for cond in ("gt", "sam"):
    rr = [(n, e, r, p) for c, n, e, r, p in rows if c == cond]
    top1 = [(n, p, e) for n, e, r, p in rr if n.endswith(".V1.top1")]
    hit10 = [(n, p) for n, e, r, p in rr if n.endswith(".V1.hit10")]
    hit30 = [(n, p) for n, e, r, p in rr if n.endswith(".V1.hit30")]
    uni[cond] = {"V1_top1_price_min": min(top1, key=lambda t: t[1]), "V1_top1_price_max": max(top1, key=lambda t: t[1]), "n_top1_configs": len(top1),
                 "V1_hit10_price_max": max(hit10, key=lambda t: t[1]), "V1_hit30_price_max": max(hit30, key=lambda t: t[1]),
                 "pointllm": [r for r in rr if r[0].startswith("D.pointllm")]}
out["uni3d"] = uni
pl = json.load(gzip.open(N3 / "dev/pointllm_answers_dev.json.gz"))
ans = {}
for cond, d in pl.items():
    for arm, v in d.items():
        flat = []
        if isinstance(v, dict):
            for s, items in v.items():
                if isinstance(items, dict):
                    flat += [str(x).lower().strip() for x in items.values()]
        ans[f"{cond}:{arm}"] = collections.Counter(flat).most_common(6)
out["pointllm_top_answers"] = ans
print("Uni3D", json.dumps(out["uni3d"])[:1400])
print("PointLLM P2 swapyz gt", ans.get("gt:D.pointllm.P2.swapyz"))

# ---------------------------------------------------------------- 2. D3 text counts (8B wrong B0 answers, Qwen3.5-2B kiwi)
import tarfile  # noqa: E402

d = K.SCRATCH / "raw_dev"
if not (d / "dev_grid").exists():
    d.mkdir(parents=True, exist_ok=True)
    with tarfile.open(K.REPO / "results/name3d/dev/raw_dev_grid.tar.gz") as t:
        t.extractall(d)
rec = json.loads((K.N3D_LOCAL / "score/final_dev/score_dev.json").read_text())["records"]["gt"]
names8 = json.loads((d / "dev_grid/q8/dev/names.json").read_text())["gt"]["c4.T0.Cj"]
cnt = collections.Counter()
nwrong = 0
for r in rec["q8"]["c4.T0.Cj"]:
    if r[6] == 0:
        nwrong += 1
        cnt[str(r[3]).lower()] += 1
out["d3_q8_b0_wrong"] = {"n_wrong": nwrong, "top": cnt.most_common(6)}
k35 = sum(1 for r in rec["q35"]["c4.T0.Cj"] if str(r[3]).lower() == "kiwi")
k35s = sum(1 for r in json.loads((K.N3D_LOCAL / "score/final_dev/score_dev.json").read_text())["records"]["sam"]["q35"]["c4.T0.Cj"] if str(r[3]).lower() == "kiwi")
out["d3_q35_kiwi_of_122"] = {"kiwi_gt_condition": k35, "kiwi_sam_condition": k35s, "n": len(rec["q35"]["c4.T0.Cj"])}
nm35 = json.loads((d / "dev_grid/q35/dev/names.json").read_text())
out["d3_q35_kiwi_committed_names"] = {c: sum(1 for s in nm35[c]["c4.T0.Cj"].values() for v in s.values() if str(v).lower() == "kiwi") for c in ("gt", "sam")}
print("D3 q8 B0 wrong:", out["d3_q8_b0_wrong"], "| q35 kiwi:", out["d3_q35_kiwi_of_122"], "| from committed names:", out["d3_q35_kiwi_committed_names"])

# ---------------------------------------------------------------- 3. kcal shares
def first(md, label_start, col=0):
    for ln in (N3 / md).read_text().splitlines():
        if ln.startswith("| " + label_start + " |"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            return float(cells[1 + col].split()[0])
    raise KeyError(label_start)


dev_n0, dev_or = first("dev/kcal_models_dev_sam.md", "N0"), first("dev/kcal_models_dev_sam.md", "ORACLE")
share = {}
for lab in ("q8:c4.T0.Cj", "q8:C2.R.k5.K10.T0", "q4:C2.R.k5.K10.T0", "mcpm:C2.R.k5.K10.T0", "mcpm:c4.T0.Cj", "q4:c4.T0.Cj"):
    v = first("dev/kcal_models_dev_sam.md", lab)
    share[lab] = {"per_scan": v, "closes_pct_of_gap": 100 * (dev_n0 - v) / (dev_n0 - dev_or)}
t_n0, t_or = first("test/kcal_test_sam.md", "N0"), first("test/kcal_test_sam.md", "ORACLE")
tshare = {}
for lab in ("q8:c4.T0.Cj", "mcpm:c4.T0.Cj", "mcpm:C2.R.k5.K10.T0"):
    v = first("test/kcal_test_sam.md", lab)
    tshare[lab] = {"per_scan": v, "closes_pct_of_gap": 100 * (t_n0 - v) / (t_n0 - t_or)}
out["kcal_gap_closed"] = {"dev": {"n0": dev_n0, "oracle": dev_or, "arms": share}, "test": {"n0": t_n0, "oracle": t_or, "arms": tshare}}
print("kcal share DEV", {k: round(v["closes_pct_of_gap"], 1) for k, v in share.items()})
print("kcal share TEST", {k: round(v["closes_pct_of_gap"], 1) for k, v in tshare.items()})

# ---------------------------------------------------------------- 4. F2 totals
f2 = (N3 / "dev/F2_q8_gt_price.md").read_text()
tot = json.loads(re.search(r"totals: (\{.*\})", f2).group(1))
fal = [ln for ln in f2.splitlines() if ln.startswith("| falafel")][0]
out["f2_totals_file"] = tot
out["f2_falafel_row"] = fal
out["f2_vs_doc_D6"] = {"doc": {"arms": 38, "some_arm_right": 96, "missed_by_every_arm": 26, "fixed_by_some_arm": 27, "falafel_missed_by_every_arm": "7 / 7"},
                       "file": {"arms": tot["arms_pooled"], "some_arm_right": tot["any_arm_right"], "missed_by_every_arm": tot["missed_by_every_arm"],
                                "fixed_by_some_arm": tot["B0_wrong_fixed_by_some_arm"], "falafel_missed_by_every_arm": "5 of 7 (fixed by G: 2)"},
                       "file_minus_G_fixes_consistent_with_doc": [tot["any_arm_right"] - 2, tot["missed_by_every_arm"] + 2, tot["B0_wrong_fixed_by_some_arm"] - 2]}
print("F2 file totals", tot)

# ---------------------------------------------------------------- 5. A1 decomposition vs F3
sd = json.loads((N3 / "shortlist_diag_dev_sam.json").read_text())
out["a1_shortlist_diag_keys"] = list(sd.keys())[:12]
rep = (N3 / "dev/report_dev.md").read_text()
f3 = [ln for ln in rep.splitlines() if "F3.n5.T0" in ln][:2]
out["f3_rows_report_dev"] = f3
out["a1_decomposition"] = {"recall_price_at30_sam": 70.5, "closed_choice_price_sam": 55.7, "chooser_gap_points": 70.5 - 55.7, "shortlist_gap_points": 100 - 70.5,
                           "f3_8B_price_truth_on_list_gt": 54.9, "b0_8B_price_gt": 56.6, "f3_minus_b0": 54.9 - 56.6}
print("F3 rows", f3)
K.dump(out, "05_misc_checks.json")
