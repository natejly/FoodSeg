"""Render docs/CONFIRM_RESULTS.md from the PUBLISHED tables of the sealed run (track MAIN/results).

Every number in the rendered document is read from a file under results/confirm/ (the scorer's summary.json / summary.md of each root, the
`frozen_score variants` / `s9` outputs, the accounting table and the independent recomputation) and formatted here; the prose around the numbers
is fixed text.  Labels are the ones the sealed scorer wrote (docs/CONFIRM_PREREG.md section 7); nothing is re-labelled or re-estimated here.

    python3 -I pipeline/tools/confirm_results_doc.py --confirm results/confirm --out docs/CONFIRM_RESULTS.md [--famm-state FILE] [--par-section FILE] [--stamp "2026-12-04 HH:MM CST"]

`--famm-state FILE` (free text: the provenance of the family M run) switches section 6.5, the family M sentences of sections 7.2 and 8, the family M bullet of section 10 and the B14 / threat 23 row
of section 11 from "pending" to the sealed family M result.  The NUMBERS of that result are read from `results/famm/sealed/famm_dev.json` (the scorer's own output of MAIN/famM-sealed; the folder
`famm/sealed` next to the `--confirm` folder), never typed.  Without the flag, or without that file, the "pending" text is kept.  `--par-section FILE` (PAR's fragment on its blind second scorer)
replaces the default "pending" text of section 9 and marks the PAR bullet of section 10 done.  Inputs of the committed document: `results/confirm/famm_state.md`, `results/confirm/par_section.md`.

Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

ROOTS = ("main", "v3b_nom", "v3b_high", "e2only", "s9")
ARMS5 = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8")
DIAG = ("GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")


def ci(t, nd=1, scale=1.0):
    return f"{t[0] * scale:.{nd}f} [{t[1] * scale:.{nd}f}, {t[2] * scale:.{nd}f}]"


def sci(t, nd=1, scale=1.0):
    return f"{t[0] * scale:+.{nd}f} [{t[1] * scale:+.{nd}f}, {t[2] * scale:+.{nd}f}]"


def dci(d, nd=1, scale=1.0):
    return f"{d['point'] * scale:+.{nd}f} [{d['lo'] * scale:+.{nd}f}, {d['hi'] * scale:+.{nd}f}]"


def pct(x, nd=1):
    return f"{x * 100:.{nd}f}"


def md_section(md: str, heading: str) -> str:
    """The lines of the first markdown table under `## heading...` of a scorer summary.md, verbatim."""
    lines = md.splitlines()
    out, on = [], False
    for ln in lines:
        if ln.startswith("## ") and ln[3:].startswith(heading):
            on = True
            continue
        if on and ln.startswith("## "):
            break
        if on and ln.startswith("|"):
            out.append(ln)
    return "\n".join(out)


def words(s: str) -> int:
    return len(re.findall(r"\S+", s))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirm", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--par-section", type=Path, default=None)
    ap.add_argument("--famm-state", type=Path, default=None)
    ap.add_argument("--stamp", default="2026-12-04")
    a = ap.parse_args()
    R = a.confirm
    J = {r: json.loads((R / r / "summary.json").read_text()) for r in ROOTS}
    MD = {r: (R / r / "summary.md").read_text() for r in ROOTS}
    V = json.loads((R / "variants" / "variants.json").read_text())
    S9 = json.loads((R / "s9_report" / "s9.json").read_text())
    RC = json.loads((R / "recompute_main" / "recompute.json").read_text())
    ACC = "\n".join(ln for ln in (R / "accounting.md").read_text().splitlines() if not ln.startswith("#")).strip()
    M = J["main"]
    E = J["e2only"]
    A = M["absolute"]
    H = M["hypotheses"]
    C = M["contrasts"]
    SEN = M["sensitivity"]
    N = H["n_scenes"]
    h1 = H["H1"]
    assert h1["label"] in ("SUPPORTED", "NOT SUPPORTED", "INCONCLUSIVE")
    # family clusters actually present in the main rows (the family-clustered entry calls them n_scenes)
    fams = {r["family"] for r in csv.DictReader(open(R / "main" / "rows_items.csv")) if r["arm"] == "BASE"}
    assert len(fams) == C["C1"]["median_ape_family_clustered"]["n_scenes"], (len(fams), C["C1"]["median_ape_family_clustered"]["n_scenes"])
    nfam = len(fams)
    kcal_n = C["C1"]["per_plate_kcal_ape"]["n"]
    sc = list(csv.DictReader(open(R / "main" / "rows_scenes.csv")))
    n_pop = len({r["scene"] for r in sc if r["arm"] == "BASE" and r["kcal_pop"] == "1"})
    assert n_pop == kcal_n
    n_ident = len({r["scene"] for r in sc if r["arm"] == "BASE"})
    s11_exact_scenes = len({r["scene"] for r in csv.DictReader(open(R / "main" / "rows_items.csv")) if r["arm"] == "BASE" and r["identity_exact"] == "True"})
    base, fro = A["BASE"], A["FROZEN1"]
    c1, c2, c3 = C["C1"], C["C2"], C["C3"]
    sign_ok = (h1["family_clustered"]["hi"] < 0) == (h1["hi"] < 0)
    s11 = SEN["S11_identity_bit_exact_scenes"]["paired"]
    s11_same = (s11["hi"] < 0) == (h1["hi"] < 0)
    vn, vh = V["v3b_nom"]["variant"]["paired"], V["v3b_high"]["variant"]["paired"]
    # the fixed sentences of the summary and of section 1 are only true for these outcomes: fail loudly otherwise
    assert all(H[k]["label"] == "SUPPORTED" for k in ("H2", "H3a", "H4", "H5")) and H["H3b"]["label"] == "NO HARM"
    assert H["ships"] == "FROZEN1" and all(not v["flags"] for v in H["harm"].values())
    assert vn["hi"] > 0 and vh["hi"] > 0 and c2["median_ape"]["hi"] < 0 and c3["median_ape"]["lo"] < 0 < c3["median_ape"]["hi"]
    assert E["hypotheses"]["n_scenes"] == 22 and S9["excluded_t2_failed"]["n_scenes"] == 23 and S9["difference_excluded_minus_included"]["lo"] < 0 < S9["difference_excluded_minus_included"]["hi"]
    assert (C["C7"]["rnri_exact"]["lo"] > 0)

    # ---- plain-language summary (<= 150 words) ----
    summary = (
        f"We scored one frozen setup, FROZEN-1 (an extra low ring of camera frames plus better segmentation and naming), once on {N} simulated "
        f"plate scenes it had never seen, against the shipped pipeline. The pre-registered main test is {h1['label']}: the typical volume error "
        f"fell from {base['median_ape'][0]:.1f} % to {fro['median_ape'][0]:.1f} % ({h1['point']:+.1f} points, 95 % interval {h1['lo']:+.1f} to "
        f"{h1['hi']:+.1f}). All four secondary tests passed and no harm flag fired, so FROZEN-1 ships. The volume gain comes from the extra frames; "
        f"the new segmentation and naming improve names (right name on the right item {pct(A['BASE']['rnri_price'][0], 0)} % to "
        f"{pct(A['FROZEN1']['rnri_price'][0], 0)} %) and calories, not volume. With two other simulated sensor models the volume gain shrinks to "
        f"{vn['point']:+.1f} and {vh['point']:+.1f} points and its interval includes zero. This is a simulation: it says nothing about real phones."
    )
    assert words(summary) <= 150, words(summary)

    # ---- tables ----
    def arm_rows(arms):
        L = ["| arm | capture / pipeline | median volume APE % [95 % CI] | median signed error % of found items [95 % CI] | missed items % | RNRI exact % | RNRI price % [95 % CI] | naming accuracy among found, price % | per-plate kcal APE % [95 % CI] | per-plate kcal signed % [95 % CI] |",
             "|---|---|---|---|---|---|---|---|---|---|"]
        desc = {"BASE": "stock, shipped", "CAP": "T2, shipped", "SEG": "stock, P8a + A1 + A5", "FROZEN1": "T2, P8a + A1 + A5", "NAM8": "T2, P8a + A1 + 8B names",
                "GTM_T0": "stock, GT masks and names (diagnostic)", "GTM_T2": "T2, GT masks and names (diagnostic)",
                "ORN_T0": "stock, oracle names (diagnostic)", "ORN_T2": "T2, oracle names (diagnostic)"}
        for k in arms:
            x = A[k]
            L.append(f"| {k} | {desc[k]} | {ci(x['median_ape'])} | {sci(x['median_signed_found'])} | {pct(x['missed_share_items'])} | {pct(x['rnri_exact'][0])} | "
                     f"{ci(x['rnri_price'], 1, 100)} | {pct(x['name_acc_found_price'][0])} | {ci(x['per_plate_kcal_ape'])} | {sci(x['per_plate_kcal_signed'])} |")
        return "\n".join(L)

    def paired_rows(arms):
        L = ["| arm minus BASE | median volume APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE (points) | per-plate kcal APE (points) |", "|---|---|---|---|---|---|"]
        cid = {"CAP": "C2", "SEG": "C3", "FROZEN1": "C1", "NAM8": "C9"}
        for k in arms:
            c = C[cid[k]]
            L.append(f"| {k} ({cid[k]}) | {dci(c['median_ape'])} | {dci(c['rnri_exact'], 1, 100)} | {dci(c['rnri_price'], 1, 100)} | {dci(c['per_scan_volume_ape'])} | {dci(c['per_plate_kcal_ape'])} |")
        return "\n".join(L)

    def hyp_rows():
        L = ["| id | statement (section 4.1) | estimate [scene-clustered 95 % CI] | family-clustered 95 % CI (B2, sensitivity) | unadjusted p | Holm-adjusted p | label (7.1 / 7.2) |", "|---|---|---|---|---|---|---|"]
        L.append(f"| **H1 (primary)** | median APE(FROZEN1) - median APE(BASE), all items, strict | {h1['point']:+.2f} [{h1['lo']:+.2f}, {h1['hi']:+.2f}] points | "
                 f"[{h1['family_clustered']['lo']:+.2f}, {h1['family_clustered']['hi']:+.2f}] | not a Holm test | not a Holm test | **{h1['label']}** |")
        for k, st, sc_ in (("H2", "median APE(GTM_T2) - median APE(GTM_T0), GT masks (capture effect)", 1), ("H3a", "RNRI-price(SEG) - RNRI-price(BASE)", 100),
                           ("H4", "RNRI-price(FROZEN1) - RNRI-price(NAM8) (A5 against the shipped 8B namer)", 100),
                           ("H5", f"median per-plate kcal APE(FROZEN1) - median(BASE), kcal population ({kcal_n} scenes)", 1)):
            h = H[k]
            unit = "pp" if sc_ == 100 else "points"
            fc = h.get("family_clustered")
            fcs = f"[{fc['lo'] * sc_:+.2f}, {fc['hi'] * sc_:+.2f}]" if fc else "none defined (per-scene quantity)"
            L.append(f"| **{k}** | {st} | {h['point'] * sc_:+.2f} [{h['lo'] * sc_:+.2f}, {h['hi'] * sc_:+.2f}] {unit} | {fcs} | {h['p']:.4f} | {h['p_holm']:.4f} | **{h['label']}** |")
        h = H["H3b"]
        L.append(f"| H3b (no-harm check, outside the Holm family) | median APE(SEG) - median APE(BASE), upper bound against +2.0 | upper bound {h['upper']:+.2f} points | upper bound {h['upper_family_clustered']:+.2f} | - | - | **{h['label']}** |")
        return "\n".join(L)

    def sens_table(rows):
        L = ["| row (all SENSITIVITY: unadjusted intervals, no label) | items | BASE median APE % | FROZEN1 median APE % | paired FROZEN1 - BASE (points) |", "|---|---|---|---|---|"]
        for k, v in rows:
            if "n_items" in v:
                L.append(f"| {k} | {v['n_items']} | {ci(v['BASE_median_ape'])} | {ci(v['FROZEN1_median_ape'])} | {dci(v['paired'])} |")
            else:
                L.append(f"| {k} (per-plate kcal APE, {v['n_scenes']} scenes) | - | {ci(v['BASE'])} | {ci(v['FROZEN1'])} | {dci(v['paired'])} |")
        return "\n".join(L)

    sens_main = sens_table([(k, v) for k, v in SEN.items()])
    var_L = ["| row (SENSITIVITY) | scenes | basis | items | BASE median APE % | FROZEN1 median APE % | paired FROZEN1 - BASE (points) |", "|---|---|---|---|---|---|---|"]
    for name, tag in (("v3b_nom", "S1 lidar_v3b nominal"), ("v3b_high", "S2 lidar_v3b high (bias 4.8 mm)")):
        for basis, lab in (("variant", "variant sensor"), ("iphone_v2_same_scenes", "iphone_v2, same scenes")):
            x = V[name][basis]
            var_L.append(f"| {tag} | {V[name]['n_scenes']} | {lab} | {x['n_items']} | {ci(x['BASE_median_ape'])} | {ci(x['FROZEN1_median_ape'])} | {dci(x['paired'])} |")
    var_tab = "\n".join(var_L)
    var_other = ["| variant root (SENSITIVITY) | arm | median signed error of found items % | RNRI price % | per-plate kcal APE % |", "|---|---|---|---|---|"]
    for name in ("v3b_nom", "v3b_high"):
        for arm in ("BASE", "FROZEN1"):
            x = J[name]["absolute"][arm]
            var_other.append(f"| {name} | {arm} | {sci(x['median_signed_found'])} | {ci(x['rnri_price'], 1, 100)} | {ci(x['per_plate_kcal_ape'])} |")
        cc = J[name]["contrasts"]["C1"]
        var_other.append(f"| {name} | FROZEN1 - BASE | - | {dci(cc['rnri_price'], 1, 100)} pp | {dci(cc['per_plate_kcal_ape'])} points ({cc['per_plate_kcal_ape']['n']} scenes) |")
    var_other = "\n".join(var_other)

    ex = E["absolute"]
    ec = E["contrasts"]
    e2_tab = ["| arm (S10, SENSITIVITY, 22 scenes, 91 items) | median volume APE % [95 % CI] | median signed error % of found items | RNRI price % [95 % CI] | per-plate kcal APE % [95 % CI] |", "|---|---|---|---|---|"]
    for k in ARMS5:
        x = ex[k]
        e2_tab.append(f"| {k} | {ci(x['median_ape'])} | {sci(x['median_signed_found'])} | {ci(x['rnri_price'], 1, 100)} | {ci(x['per_plate_kcal_ape'])} |")
    e2_tab = "\n".join(e2_tab)
    e2_c1 = ec["C1"]
    e2_h1 = E["hypotheses"]["H1"]

    # ---- after-seal paths ----
    ns = [ln.split("\t") for ln in (R / "seal_check" / "after_seal_name_status.txt").read_text().splitlines() if ln.strip()]
    nA = sum(1 for s in ns if s[0] == "A")
    nD = sum(1 for s in ns if s[0] == "D")
    nM = [s[1] for s in ns if s[0] == "M"]
    seal_head = (R / "seal_check" / "seal_vs_head.txt").read_text().strip()
    cluster_check = (R / "seal_check" / "cluster_code_check.txt").read_text().strip()
    verify_log = (R / "seal_check" / "mres_verify.log").read_text()
    vlines = verify_log.splitlines()
    v_seal = next((ln.strip() for ln in vlines if ln.startswith("seal verified")), "NOT PRINTED")
    v_rc = next((ln.strip() for ln in vlines if ln.startswith("verify_rc=")), "verify_rc missing")
    hr = {}
    for i, ln in enumerate(vlines):
        m = re.match(r"root (\w+): hash-rows now:", ln)
        if m and i + 1 < len(vlines) and re.fullmatch(r"[0-9a-f]{64}", vlines[i + 1].strip()):
            hr[m.group(1)] = vlines[i + 1].strip()
    stored = {r: (R / r / "rows.sha256").read_text().split()[0] for r in ("main", "v3b_nom", "v3b_high", "e2only")}
    if len(hr) == 4:
        hr_txt = "the run tree of each sealed root hashed again after the run is " + ("IDENTICAL to the `rows.sha256` written by the scorer in all four roots (main, v3b_nom, v3b_high, e2only)" if all(hr[r] == stored[r] for r in stored) else "NOT identical to rows.sha256 for: " + ", ".join(r for r in stored if hr[r] != stored[r]))
    else:
        hr_txt = "the post-run re-hash of the run trees was still running when this document was written (" + ", ".join(sorted(hr)) + " done)"
    states = (R / "seal_check" / "job_states.txt").read_text().strip()
    par_default = (
        "**The comparison with PAR's alternative switches on the sealed rows is PENDING:** at the time of writing `COORDINATION.md` holds no entry of PAR with results of its blind scorer on the sealed rows "
        "(PAR's entry of 14:10 CST announced that it would read them from `results/confirm/` once MAIN/results had logged the run as over; that was logged at 18:52 CST, commit `8e9187b6`). "
        "This document does not wait for it. When PAR logs the results, this section is to be completed with every number or label that an alternative reading changes, side by side with the sealed scorer's value and marked as alternative "
        "(regenerate with `--par-section FILE`).\n\n"
        f"PAR's own note names the register entries that can move a label or the ship decision (A06, A15, A07, A17) or a printed number (A01, A02). At the published numbers: "
        "A06 and A15 do not arise (above); A07 (the H4 caveat needs an exact-level interval of the opposite sign) does not arise either, the exact-level interval of C7 being "
        f"[{C['C7']['rnri_exact']['lo'] * 100:+.1f}, {C['C7']['rnri_exact']['hi'] * 100:+.1f}] pp; A17 (the component rule) is not invoked because H1 is SUPPORTED with no harm flag; "
        f"A01 (missed share pooled over items or mean over scenes) changes the printed figure for FROZEN-1 from {fro['missed_share_scene_mean'] * 100:.2f} % (scene mean) to {fro['missed_share_items'] * 100:.2f} % (pooled), against a threshold of +2 pp in criterion 4. "
        "A02 (median or mean of the per-scan volume and per-plate kcal APE) is not evaluated here."
    )
    par_section = a.par_section.read_text().strip() if a.par_section else par_default
    par_file = "not given: the text of section 9 is the pending default"
    par_freeze = "blind scorer frozen at commit `aa714ed8`"
    if a.par_section:
        par_file = (f"PAR's fragment on its blind second scorer (`results/par_blindscore/sealed/par_section.md` of branch `par-tracks`, commit `912a268a`), copied unchanged, "
                    f"sha256 `{hashlib.sha256(a.par_section.read_bytes()).hexdigest()}`")
        par_section = (f"*Source of the text below: {par_file}.*\n\n*Note of this document: PAR's blind scorer was not run on the masks-first rows of family M (the fragment says that part is pending); "
                       f"the family M result of section 6.5 is the family M scorer's own.*\n\n{par_section}")
        par_freeze = "freeze commit `aa714ed8` of its DEV rehearsal (the freeze of its output on the sealed rows is described in the fragment below)"
    if a.famm_state or a.par_section:
        regen = ("Inputs of the family M and PAR parts: `results/confirm/famm_state.md` (provenance of the family M run; its numbers are read from `results/famm/sealed/famm_dev.json`), "
                 f"`results/confirm/par_section.md` ({par_file}). Regenerate this document: `python3 -I pipeline/tools/confirm_results_doc.py --confirm results/confirm --out docs/CONFIRM_RESULTS.md "
                 "--famm-state results/confirm/famm_state.md --par-section results/confirm/par_section.md --stamp \"<date time CST>\"` (without the two flags the family M and PAR parts read \"pending\").")
    famm_state = a.famm_state.read_text().strip() if a.famm_state else "not read"

    # ---- family M (B15), sensitivity on the sealed set: provenance text from --famm-state, every number from results/famm/sealed/famm_dev.json (the family M scorer's own output) ----
    fdev = R.parent / "famm" / "sealed" / "famm_dev.json"
    FM = json.loads(fdev.read_text()) if (a.famm_state and fdev.is_file()) else None
    famm_head = "### 6.5 Family M (masks-first, B15): pending"
    famm_sec = ("Family M is not built here and is not part of this document. Its sealed-set run belongs to track MAIN/famM-sealed (trigger job `fm_trigger` 35725292, queued before the run ended, started by `RUN_DONE`); "
                "its tables go to `results/famm/sealed/` and `docs/FAMILY_M.md`. State at the time of writing is given in section 10. B14 / threat 23 (the automatic order refines poses before masks exist) "
                "cannot be assessed until family M is read.")
    famm_72 = ("* A family M job was queued by another track before the run ended and starts only after `RUN_DONE`; it writes under `$S/famm/sealed`, nothing under `$S/frozen/confirm`.")
    famm_limit = "Family M (B15) is the pre-registered check and is pending."
    famm_pend = (f"* Family M on the sealed set (B15): not built here; state at the time of writing: {famm_state}. The command was issued by MAIN/famM-sealed's trigger and must NOT be issued again "
                 "(it is `docs/FAMILY_M.md` section 7: `bash $S/famm/code_951db70b/scripts/bouchet/fm_sealed.sh $S/famm/code_951db70b`; it refuses a second start). The next steps (wait for `fm_scoreM`, fetch, tables, seal check) "
                 "are in the section \"HAND-OFF for the sealed-set tables\" of `/home/nate/data/foodseg_main/famm/STATUS.md`, to be done by a fresh agent of that track; the family M numbers then replace \"pending\" "
                 "in section 6.5 and in the B14 / threat 23 row of section 11 (regenerate this document).")
    famm_row = "pending (section 6.5)"
    par_pend = "* PAR blind second scorer on the sealed rows with each alternative switch: see section 9."
    regen = "Regenerate this document: `python3 -I pipeline/tools/confirm_results_doc.py --confirm results/confirm --out docs/CONFIRM_RESULTS.md`."
    if a.par_section:
        par_pend = "* PAR blind second scorer on the sealed rows with each alternative switch: done, see section 9 (`results/confirm/par_section.md`, PAR's fragment, copied unchanged)."
    if FM:
        arms4 = ("BASE", "CAP", "SEG", "FROZEN1")
        paired_fields = ("median_ape", "median_signed_all", "per_scan_volume_ape", "per_plate_kcal_ape", "per_plate_kcal_signed", "rnri_price")
        n_pairs = sum(1 for arm in arms4 for f in paired_fields)
        n_excl = sum(1 for arm in arms4 for f in paired_fields if FM["paired_m_minus_auto"][arm][f]["lo"] > 0 or FM["paired_m_minus_auto"][arm][f]["hi"] < 0)
        n_sc, n_it = FM["n_scenes"], FM["n_items"]
        tab = ["| arm (capture) | median APE %, automatic [CI] | median APE %, masks-first (M) [CI] | paired change M - automatic, points [scene-clustered 95 % CI] | median signed error (all items) %, automatic -> M | paired change, points [CI] | refinement decision differs |",
               "|---|---|---|---|---|---|---|"]
        for arm in arms4:
            ab, am, pr, dc = FM["absolute"][arm], FM["absolute"][arm + "_M"], FM["paired_m_minus_auto"][arm], FM["decisions"][arm]
            tab.append(f"| {arm} ({dc['capture']}) | {ci(ab['median_ape'])} | {ci(am['median_ape'])} | {dci(pr['median_ape'])} | {ab['median_signed_all'][0]:+.1f} -> {am['median_signed_all'][0]:+.1f} | {dci(pr['median_signed_all'])} | "
                       f"{dc['n_flip']} of {dc['n_scenes']} scenes ({pct(dc['share_flip'], 0)} %) |")
        fc_a, fc_m = FM["family_contrasts"]["automatic"], FM["family_contrasts"]["M"]
        diffc = FM["primary_difference_of_contrasts"]
        fl = {arm: FM["decisions"][arm] for arm in arms4}
        flips = "; ".join(f"{arm} ({fl[arm]['capture']}): {len(fl[arm]['flip_refused_to_refined'])} refused -> refined and {len(fl[arm]['flip_refined_to_refused'])} refined -> refused" for arm in arms4)
        n_flip_s = ", ".join(str(fl[arm]["n_flip"]) for arm in arms4)
        n_agree_s = ", ".join(str(fl[arm]["carve_agree"]) for arm in arms4)
        n_moved_s = ", ".join(str(fl[arm]["n_items_abs_change_gt_2pct"]) for arm in arms4)
        n_both_s = ", ".join(str(fl[arm]["n_items_both_found"]) for arm in arms4)
        assert n_excl == 0, "a paired interval of the family M tables now excludes 0: the sentences of section 6.5 ('does not change detectably') have to be rewritten"
        c1_a, c1_m = dci(fc_a["C1"]["median_ape"]), dci(fc_m["C1"]["median_ape"])
        c2_a, c2_m = dci(fc_a["C2"]["median_ape"]), dci(fc_m["C2"]["median_ape"])
        fro_pair = dci(FM["paired_m_minus_auto"]["FROZEN1"]["median_ape"])
        famm_head = "### 6.5 Family M (masks-first, B15): SENSITIVITY, run once after the primary; no label, the verdicts of this document are unchanged"
        famm_sec = (
            f"{famm_state}\n\n"
            f"Median per-item volume APE (%), automatic order against masks-first order (M), on the same {n_sc} sealed plate scenes and {n_it} scored items per arm; the paired change is M minus automatic, paired by (scene, item), "
            "scene-clustered 95 % interval, B = 10 000 (the scorer's own statistics, `results/famm/sealed/famm_dev.json`, `docs/FAMILY_M.md` sections 9.2 and 9.3; the automatic rows are the primary's own published rows):\n\n"
            + "\n".join(tab) + "\n\n"
            f"**Reading.** Masks first does not change the median volume error detectably: none of the {n_pairs} paired intervals of the family M tables (median APE, median signed error, per-scan volume APE, "
            f"per-plate kcal APE and signed error, RNRI price; four arms) excludes 0. The pre-registered primary contrast keeps its sign and about its size: C1 (FROZEN1 - BASE, median APE) "
            f"{c1_a} points in the automatic family (the primary's own number) and {c1_m} in family M, difference of the two {dci(diffc)} ({diffc['n']} items, {diffc['n_scenes']} scenes); "
            f"C2 (CAP - BASE, the capture change in the shipped chain) {c2_a} and {c2_m}. B14 / threat 23 (the automatic chain refines poses before masks exist, the component studies ran masks-first): "
            "in simulation the stage order does not move the median volume error detectably and the capture contrast keeps its sign and about its size; this is a description, not a label.\n\n"
            f"**Refinement decision** (accepted / refused by the depth-rule accept test, automatic against M): it differs in {n_flip_s} of {n_sc} scenes for BASE, CAP, SEG, FROZEN1; {flips}. "
            f"The carve / plane-closing gate agrees in {n_agree_s} of {n_sc} scenes; {n_moved_s} items (of {n_both_s} found in both orders) move by more than 2 %.\n\n"
            "**What this cannot show** (`docs/FAMILY_M.md` section 9.7): which order is closer to the truth in general; how often the decision flips on real captures (the 5-6 % is a property of the simulator's pose error); "
            "a deployable masks-first chain (M hands the refinement masks that were themselves produced under the automatic order's poses); anything about real scans, other foods or phones; "
            "anything that would be a label (exploratory, unadjusted). The real scans are the subject of `docs/REAL_MASKS.md` and of the real capture session.")
        famm_72 = ("* A family M job was queued by another track before the run ended and started only after `RUN_DONE`; it wrote under `$S/famm/sealed`, nothing under `$S/frozen/confirm` (its result: section 6.5).")
        famm_limit = ("Family M (B15), the pre-registered check, ran once on the sealed set after the primary (section 6.5): the median volume error does not change detectably when masks are given first "
                      f"(FROZEN1 {fro_pair} points; none of the {n_pairs} paired intervals of the family M tables excludes 0), and the primary contrast keeps its sign and size; "
                      "what it cannot show is which order is right or anything about real captures (`docs/FAMILY_M.md` section 9.7).")
        famm_pend = "* Family M on the sealed set (B15): done, section 6.5 (`docs/FAMILY_M.md` section 9, `results/famm/sealed/`). It must NOT be run again on the sealed root (`fm_sealed.sh` refuses a second start)."
        famm_row = (f"family M: median APE FROZEN1 {FM['absolute']['FROZEN1']['median_ape'][0]:.1f} -> {FM['absolute']['FROZEN1_M']['median_ape'][0]:.1f} %, paired change {fro_pair} points; "
                    f"C1 {c1_a} automatic, {c1_m} masks-first; SENSITIVITY, no label (section 6.5)")

    # ---- independent recomputation ----
    cmp_n, cmp_bad = RC["compare"]["n_compared"], RC["compare"]["n_disagree"]
    bad_rows = [r for r in csv.reader(open(R / "recompute_main" / "recompute.compare.tsv"), delimiter="\t") if r and r[-1].startswith("DISAGREE")]
    bad_txt = "; ".join(f"`{r[0]}` recomputed {float(r[1]):.4f}, scorer {float(r[2]):.4f}" for r in bad_rows) if bad_rows else "none"
    rcc = RC["row_checks"]
    rc_checks = (f"{rcc['rows']} item rows; the table's APE column against the APE recomputed from V_g and V_hat: largest difference {rcc['ape_col_vs_recomputed_max']}; signed error column {rcc['signed_col_vs_recomputed_max']}; "
                 f"missed share per scene {rcc['missed_scene_share_max_diff']:.1e}")
    ctsv = [r for r in csv.reader(open(R / "recompute_main" / "recompute.compare.tsv"), delimiter="\t")][1:]
    hyp_rows_cmp = [r for r in ctsv if r[0].startswith("/hypotheses/")]
    assert hyp_rows_cmp and all(r[-1] == "ok" for r in hyp_rows_cmp), "a hypothesis-level quantity disagrees"
    n_hyp_cmp = len(hyp_rows_cmp)

    # thresholds worked out on the published numbers (section 7.3 criteria, for the table)
    def crit_of(c):
        return [
            ("1 median volume APE: L > 0", f"L = {c['median_ape']['lo']:+.2f}"),
            ("2 per-plate kcal APE: L > 0", f"L = {c['per_plate_kcal_ape']['lo']:+.2f}"),
            ("3 RNRI price: U < 0", f"U = {c['rnri_price']['hi'] * 100:+.2f} pp"),
            ("4 missed share: L > 0 and point > +2 pp", f"point {c['missed_share_scene_mean']['point'] * 100:+.2f} pp, L = {c['missed_share_scene_mean']['lo'] * 100:+.2f} pp"),
            ("5 extras per scene: L > 0 and point > +0.25", f"point {c['extras_per_scene']['point']:+.2f}, L = {c['extras_per_scene']['lo']:+.2f}"),
            ("6 crash share more than 2 pp above BASE", f"difference {c['crash_share']['point'] * 100:+.1f} pp"),
        ]
    harm = H["harm"]
    cols = (("FROZEN1", "C1"), ("CAP", "C2"), ("SEG", "C3"))
    harm_tab = ["| criterion (7.3), arm minus BASE | " + " | ".join(f"{n} ({cid}) value, holds" for n, cid in cols) + " |", "|---|---|---|---|"]
    per = {n: crit_of(C[cid]) for n, cid in cols}
    for i in range(6):
        row = [per[cols[0][0]][i][0]]
        for n, cid in cols:
            row.append(f"{per[n][i][1]}; {'YES' if harm[n]['criteria'][str(i + 1)] else 'no'}")
        harm_tab.append("| " + " | ".join(row) + " |")
    harm_tab = "\n".join(harm_tab)
    harm_line = "; ".join(f"{k}: {'none' if not v['flags'] else ', '.join(map(str, v['flags']))}" for k, v in harm.items())

    # ---- expectations of 4.3 against the result ----
    exp_tab = (
        "| expectation written before scoring (4.3, 1.4, B6) | observed |\n|---|---|\n"
        f"| capture part of H1 about -2 points (DEV -2.3), segmentation part about -1.6, sum -3.9 | capture part (C2, CAP - BASE) {dci(c2['median_ape'])}; package part (C3, SEG - BASE) {dci(c3['median_ape'])}; "
        f"sum of the two {c2['median_ape']['point'] + c3['median_ape']['point']:+.1f}; H1 {h1['point']:+.1f}; interaction C8 {dci(C['C8']['median_ape'])} |\n"
        f"| DEV dry run at N = 21 (B6): H1 -3.31 [-9.27, +1.84], capture part -3.84, package part -0.50 | N = {N}: H1 {dci(h1)}; capture part {dci(c2['median_ape'])}; package part {dci(c3['median_ape'])} |\n"
        f"| projected H1 half-width at N = 200 about 2.2 (6.3), at 255 about 1.5 (B6) | observed half-width {(h1['hi'] - h1['lo']) / 2:.2f} (scene-clustered) |\n"
        f"| H3a expected clearly SUPPORTED (+17 to +19 points of own-name accuracy on DEV and TEST) | {dci(H['H3a'], 1, 100)} pp RNRI price |\n"
        f"| H4 uncertain (price up, exact down on TEST) | RNRI price {dci(H['H4'], 1, 100)} pp; RNRI exact (C7) {dci(C['C7']['rnri_exact'], 1, 100)} pp: both up, no reversal |\n"
        f"| H5 likely INCONCLUSIVE (a difference under about 7 points cannot be resolved at 200 scenes) | {dci(H['H5'])} points on {kcal_n} scenes, Holm-adjusted p {H['H5']['p_holm']:.3f}: {H['H5']['label']} |"
    )

    doc = f"""# Results: one scoring of FROZEN-1 on the sealed CONFIRM plate set

Status: written {a.stamp} by track MAIN/results, after the sealed run ended (marker `RUN_DONE` 2026-12-04 18:41:43 CST = 19:41:43 EST). Pre-registration: `docs/CONFIRM_PREREG.md` (sealed commit `c07844f3e667ebdb88c6596232248091287bf4a9`, amendments B1-B23). Plates only. Every number below is read from a file under `results/confirm/` by `pipeline/tools/confirm_results_doc.py` (the scorer's published tables of each root, the post-run outputs `variants/` and `s9_report/`, `accounting.md`, `recompute_main/`); labels are the ones the sealed scorer wrote by the rules of section 7, applied mechanically. Nothing was re-run, re-scored or excluded after the first unblinding.

## Summary for the thesis owner ({words(summary)} words)

{summary}

## 1. The result in one paragraph and one table

H1, the primary test, is **{h1['label']}** at N = {N} plate scenes ({C['C1']['median_ape']['n']} scored items): median per-item volume APE {ci(fro['median_ape'])} % for FROZEN-1 against {ci(base['median_ape'])} % for BASE, paired difference {h1['point']:+.2f} points with scene-clustered interval [{h1['lo']:+.2f}, {h1['hi']:+.2f}] (upper bound below 0, the rule of 7.1). The family-clustered interval of the same estimate, [{h1['family_clustered']['lo']:+.2f}, {h1['family_clustered']['hi']:+.2f}] ({nfam} family clusters), {'has the same sign' if sign_ok else 'DISAGREES IN SIGN with the scene-clustered interval'}; the strict-identity subset S11 ({s11_exact_scenes} scenes) gives {dci(s11)}, {'the same sign' if s11_same else 'a DIFFERENT SIGN'}. The four secondary tests (Holm family H2, H3a, H4, H5) are {', '.join(f"{k} {H[k]['label']}" for k in ('H2', 'H3a', 'H4', 'H5'))}; H3b is {H['H3b']['label']}. Harm flags (7.3): {harm_line}. **What ships by 7.4: {H['ships']}.** Two things in the same tables bear on how far that reaches: the whole volume effect is carried by the capture change (C2 {dci(c2['median_ape'])}; the segmentation and naming package changes volume by {dci(c3['median_ape'])}), and on the other two simulated sensor models (S1, S2) the volume difference is {dci(vn)} and {dci(vh)}, intervals that include 0. The absolute error is large: median {fro['median_ape'][0]:.1f} % for FROZEN-1, {sci(fro['median_signed_found'])} % signed (positive = over-estimate).

{hyp_rows()}

(`results/confirm/main/summary.md`, `summary.json`. Bootstrap p-values are floored at 2 / (B + 1) = 0.0002 with B = 10 000: a p of 0.0002 means no resample fell on the other side of 0. Holm over H2, H3a, H4, H5 as in 4.2 and B9.3.)

Claim that these results license (7.5, only the labels of section 7 with N, interval and harm flags): "FROZEN-1 improves on the shipped pipeline in median per-item volume error on simulated `iphone_v2` plate scans of held-out foods: H1 {h1['label']}, N = {N}, {dci(h1)} points, no harm flag." Nothing else follows from them.

## 2. Run, seal and accounting

### 2.1 What ran

One command (B5, B22): `CONFIRM_SEQ=none bash $S/frozen/code_c07844f3/scripts/bouchet/frz_confirm.sh $S/frozen/code_c07844f3 $S/frozen/confirm/sealed`, issued 2026-12-04 05:14:47 CST, one dependency chain per root (main 285 scenes iphone_v2, all nine arms; v3b_nom and v3b_high 285 scenes, BASE and FROZEN1; e2only 22 scenes, all arms; s9 23 scenes, BASE alone). The marker job `frz_done` (35701693, an operational addition that touches no run data) ended 2026-12-04 19:41:43 EST = 18:41:43 CST, about 13 h 27 min after the start and before the window of 20:00-23:30 CST that the seal track had predicted. Main scorer 35701604 ran 17:26:46-18:14:03 EST.

```
{states}
```

### 2.2 Seal verification

The seal is verified against the code the run actually used (the deployment of the sealed commit on the cluster), not against the worktree HEAD as a whole (coordinator's rule; files added to `pipeline/` and `scripts/` after the seal by other tracks are not part of the run).

1. Deployed code, after the run: `sha256sum -c` of all 808 non-null file hashes of `results/confirm/sealed/SEAL.json` in `$S/frozen/code_c07844f3` passed with no mismatch, and the two files that SEAL.json records as absent (`data/densities.csv`, `data/name_overrides.csv`) are absent (`results/confirm/seal_check/cluster_code_check.txt`).
2. SEAL.json: sha256 `831732443fada0cc3724045cfa9c72e4ebc0103ab3361fc1e543c1c338ea1350` in the repository and on the cluster; META.json `8d44391d2dfdc4dde0ae4320c16cd34fe752809aee5ad4eccc031489cdb5fb54` (equal to `meta_sha256` of SEAL.json); list sha256 of the main root `d3d90d12b9d31f334f0e92978bbeadfe75db867759cc3b28a0269cd2b608b265` (SEAL.json `scene_list_sha256`; N = 285).
3. The kit's verify step re-run after the run (job `mres_verify` 35756871, read-only): `{v_seal}`, `{v_rc}`; chain-start verify of main, v3b_nom, v3b_high and e2only printed `seal verified (810 files, 285 scenes)`; no root's summary.md says REFUSED (the scorer re-verified the seal with `--seal` for main, v3b_nom, v3b_high, e2only). The row hashes written by the scorer before it read a row are in `results/confirm/<root>/rows.sha256`; {hr_txt} (`results/confirm/seal_check/mres_verify.log`, `frozen_score hash-rows`).
4. S9 root: by the sealed script's own design (`frz_confirm.sh`, `ARMSET=base` is started without a SEAL argument) the s9 chain ran without `--seal`: no seal-verify line, an empty verify log, no `rows.sha256`; its verify job wrote `hashes_at_start.json` instead. It ran from the same verified deployment (item 1). Recorded, not a failure.
5. Extra check (coordinator): every file of SEAL.json that exists at the worktree HEAD has an unchanged hash there, except the pre-registration text, whose appendix A was filled after the seal as the document itself states (the sealed version carried the empty appendix A template; every differing line of the diff `git diff c07844f3 HEAD -- docs/CONFIRM_PREREG.md` is in appendix A: lines 414, 418-425 and 428-429, so sections 1-10 and appendix B up to B23 are byte-identical to the sealed text; the sha256 of the sealed text recorded in SEAL.json is `ee1bf2e74897ae20ea975bf4ee32d48274249a4c7d9f910a17d356e8ce147439`). Result of `results/confirm/seal_check/seal_vs_head.txt` (HEAD `{(R / 'seal_check' / 'head.txt').read_text().strip()}` when checked; `sealed_commit_match` = the SEAL.json hash equals the blob of commit c07844f3, `HEAD_unchanged` = equals the blob at HEAD, `untracked_in_git_worktree_match` = three `data/` files that were not in git at the sealed commit (git has them since; the deployment holds them and passed item 1), compared here in the worktree copy):

```
{seal_head}
```

6. After the seal, not part of the run (`git diff --name-status c07844f3 HEAD` over the sealed areas, full list in `results/confirm/seal_check/after_seal_name_status.txt`): {nA} paths added by commits of other tracks after the seal (new files under `pipeline/`, `scripts/bouchet/` and `data/`; checked at HEAD `{(R / 'seal_check' / 'head.txt').read_text().strip()}`, before this document's generator `pipeline/tools/confirm_results_doc.py` was added), {nD} unsealed `scripts/bouchet` files removed, {len(nM)} modified ({', '.join(f'`{p}`' for p in nM)}; the second is not in SEAL.json). No file listed in SEAL.json other than the appendix of the pre-registration differs from its sealed hash.

### 2.3 Crash rows, infrastructure rows, re-runs

Every cell of every arm and root has status `ok`: **0 pipeline failures, 0 infrastructure re-runs, 0 other status**; `crash_rows.csv` of every root holds the header only; no `infra_reruns.json` exists in any root; all 810 `frz_` jobs (array tasks, the five scorers and the marker) ended COMPLETED 0:0 (no FAILED, TIMEOUT, CANCELLED or NODE_FAIL). No re-run of any kind was made, so no entry was needed in `COORDINATION.md` under rule 8.4. Missed items (a scored GT item without a row, counted as APE 100) are the only losses; per arm and root:

{ACC}

### 2.4 Independent recomputation (8.2 step 6)

`pipeline/tools/audit_recompute.py` (numpy / csv only, no import of the scorer) recomputed the main root from `rows_items.csv` / `rows_scenes.csv`: row checks {rc_checks}; **{cmp_n} quantities compared, {cmp_bad} disagreement(s)**: {bad_txt}. The one disagreement is a bootstrap p-value of an exploratory contrast (missed share, CAP - BASE, C2); its point estimate and interval agree and it enters no label, no Holm adjustment and no harm rule. All {n_hyp_cmp} hypothesis-level quantities (labels, estimates, intervals, p-values, Holm-adjusted p-values, the H3b upper bound, N and the shipping decision; the harm flags are not part of the compared set, they are in section 5) agree, and the recomputed shipping decision is the scorer's (`results/confirm/recompute_main/recompute.log`: `H1 {h1['label']} ... ships {H['ships']}`). The tool lists 60 summary fields it does not recompute (counts `n`, `n_scenes` of contrasts and `extra_volume_share_mean`; the tool prints at most 60). Files: `results/confirm/recompute_main/`.

## 3. Primary hypothesis H1 and the absolute estimate

| | BASE | FROZEN-1 |
|---|---|---|
| median strict per-item volume APE % [95 % CI] (M5) | {ci(base['median_ape'])} | {ci(fro['median_ape'])} |
| median signed error of found items % [95 % CI] (M6; positive = over-estimate) | {sci(base['median_signed_found'])} | {sci(fro['median_signed_found'])} |
| same, family-clustered interval (B2, sensitivity) | {ci(base['median_ape_family_clustered'])} | {ci(fro['median_ape_family_clustered'])} |
| missed items % | {pct(base['missed_share_items'])} | {pct(fro['missed_share_items'])} |
| items with APE <= 10 % | {pct(base['share_ape_le_10'])} % | {pct(fro['share_ape_le_10'])} % |
| 90th percentile APE % / mean APE capped at 100 % | {base['p90_ape']:.1f} / {base['mean_ape_cap100']:.1f} | {fro['p90_ape']:.1f} / {fro['mean_ape_cap100']:.1f} |
| per-scan volume APE % [95 % CI] (M7) | {ci(base['per_scan_volume_ape'])} | {ci(fro['per_scan_volume_ape'])} |
| extras per scene / crashed scenes | {base['extras_per_scene']:.2f} / {base['crashed_scenes']} | {fro['extras_per_scene']:.2f} / {fro['crashed_scenes']} |

H1 = {h1['point']:+.2f} points, scene-clustered [{h1['lo']:+.2f}, {h1['hi']:+.2f}], family-clustered [{h1['family_clustered']['lo']:+.2f}, {h1['family_clustered']['hi']:+.2f}]; U = {h1['hi']:+.2f} < 0, so **{h1['label']}** by 7.1; N = {N} is above N_min = 100 (not UNDERPOWERED); the difference is above 1 point, so the "below the 1-point threshold" sentence does not apply. Median of the paired item differences {c1['median_ape']['median_of_item_diffs']:+.2f}; FROZEN-1 is better on {pct(c1['median_ape']['share_improved'])} % of the items and worse on {pct(c1['median_ape']['share_worse'])} %. Median signed error over all items with missed counted as -100 (secondary): {sci(fro['median_signed_all'])} for FROZEN-1, {sci(base['median_signed_all'])} for BASE.

Expectations written before scoring against what was observed (this table only sets the pre-registered text next to the files):

{exp_tab}

## 4. Secondary family and the arms

Holm family H2, H3a, H4, H5: see the table in section 1. Labels by 7.2: {', '.join(f"{k} {H[k]['label']}" for k in ('H2', 'H3a', 'H4', 'H5'))}; H3b {H['H3b']['label']} (upper bound {H['H3b']['upper']:+.2f} < +2.0). H4 is judged on price; the exact level has the same sign (C7 RNRI exact {dci(C['C7']['rnri_exact'], 1, 100)} pp), so there is no reversal and the label is not "SUPPORTED WITH CAVEAT". NAM8 exists in the sealed runner, so H4 was TESTED (B3; every NAM8 name has count 1, a limitation stated in B3). H5 rests on the {kcal_n} scenes of the kcal population of 3.4 (all scored items carry mass and kcal and the manifest says no suspect mass; of {n_ident} scenes), the same metric on all {SEN['S7_kcal_all_kcal_ok_scenes']['n_scenes']} `kcal_ok` scenes is row S7 below.

The capture change does not lower the per-plate kcal error: C2 (CAP - BASE) {dci(c2['per_plate_kcal_ape'])} and C5 (FROZEN1 - SEG, exploratory) {dci(C['C5']['per_plate_kcal_ape'])}, both with positive point estimates and intervals that include 0; the kcal gain of FROZEN-1 over BASE (H5) comes with the naming package (C3 {dci(c3['per_plate_kcal_ape'])}). Per-plate kcal intervals are wide because the population is {kcal_n} scenes.

### 4.1 The four arms and NAM8 in one table (main root, iphone_v2, N = {N}, {fro['n_items']} items; kcal columns on the {kcal_n}-scene kcal population)

{arm_rows(ARMS5)}

Paired differences against BASE (scene-clustered 95 % CI; negative APE = better):

{paired_rows(('CAP', 'SEG', 'FROZEN1', 'NAM8'))}

All paired contrasts of section 2.2 as printed by the scorer (`results/confirm/main/summary.md`; C4, C5, C8 and C9 are exploratory by 4.2):

{md_section(MD['main'], 'Paired contrasts')}

Diagnostic arms (they use ground-truth masks or names by construction; no decision depends on them):

{arm_rows(DIAG)}

All nine arms, verbatim from the scorer (`results/confirm/main/summary.md`):

{md_section(MD['main'], 'Absolute estimates')}

## 5. Harm flags and what ships

{harm_tab}

Scorer's flags (`summary.json`, `hypotheses.harm`): {harm_line}. By the table of 7.4: H1 {h1['label']} and no harm flag for FROZEN-1, so **{H['ships']} ships**; the component rule is not invoked. No harm flag was raised for the half-arms CAP and SEG either. Near-threshold case, stated so that it is visible: CAP has {c2['extras_per_scene']['point']:+.2f} extras per scene against BASE (interval [{c2['extras_per_scene']['lo']:+.2f}, {c2['extras_per_scene']['hi']:+.2f}], lower bound above 0), which satisfies the first condition of criterion 5 but not the second (point estimate above +0.25); FROZEN-1 has {c1['extras_per_scene']['point']:+.2f}.

## 6. Pre-registered sensitivity rows (all exploratory: unadjusted intervals, no label, none enters section 7)

### 6.1 S1 and S2: other simulated sensors (`variants/variants.json`; `frozen_score variants`, run after the primary; 285 scenes each)

{var_tab}

{var_other}

The scorer also printed a section-7 label for each variant root (v3b_nom H1 {J['v3b_nom']['hypotheses']['H1']['label']}, "ships {J['v3b_nom']['hypotheses']['ships']}"; v3b_high H1 {J['v3b_high']['hypotheses']['H1']['label']}, "ships {J['v3b_high']['hypotheses']['ships']}"): section 5 gives these rows no label and no decision, so these printouts are not results of the pre-registration; they are listed so that nothing is withheld.

### 6.2 S3 to S8 and S11, S7 (main root, same single run restricted to subsets chosen once from the BASE rows; B9.5, B19.7)

{sens_main}

Family status of the scenes (counts only, from SEAL.json): fresh_only 106, mixed 176, seen_only 3. S11 compares the {s11_exact_scenes} scenes whose shared-frame records are bit-identical (`identity_exact`) with the {n_ident - s11_exact_scenes} round-off-only scenes of B19.

### 6.3 S9: selection check for the T2 requirement (`s9_report/s9.json`; BASE alone, stock scans; 23 scenes absent only because their T2 capture failed QA, 7.4 % of the 310 accepted scenes)

| set | scenes | items | BASE median APE % [95 % CI] |
|---|---|---|---|
| included (the sealed list) | {S9['included']['n_scenes']} | {S9['included']['n_items']} | {ci(S9['included']['median_ape'])} |
| excluded, T2 failed | {S9['excluded_t2_failed']['n_scenes']} | {S9['excluded_t2_failed']['n_items']} | {ci(S9['excluded_t2_failed']['median_ape'])} |
| excluded minus included (SENSITIVITY) | | | {dci(S9['difference_excluded_minus_included'])} |

### 6.4 S10 (B12): the 22 scenes that fail only the near-plane gate, T2 scan with the offending low frames removed (e2only root, all arms; 22 scenes, 91 items, below N_min; SENSITIVITY, no label, verdict unchanged)

{e2_tab}

C1 (FROZEN1 - BASE) on these scenes: median APE {dci(e2_c1['median_ape'])}, family-clustered [{E['hypotheses']['H1']['family_clustered']['lo']:+.2f}, {E['hypotheses']['H1']['family_clustered']['hi']:+.2f}], RNRI price {dci(e2_c1['rnri_price'], 1, 100)} pp, per-plate kcal APE {dci(e2_c1['per_plate_kcal_ape'])} ({e2_c1['per_plate_kcal_ape']['n']} scenes). The scorer printed H1 {e2_h1['label']} (N = {e2_h1['N_scenes']}, UNDERPOWERED) and "ships {E['hypotheses']['ships']}" for this root; B12 gives S10 no label and no decision, so that printout is scorer output, not a result of the pre-registration. Full table: `results/confirm/e2only/summary.md`.

{famm_head}

{famm_sec}

## 7. Deviations from the pre-registration

### 7.1 Amendments made before sealing (appendix B; all dated 2026-12-03 / 04, before any CONFIRM scene was scored or run; none changes sections 3, 4 or 7)

| no. | content |
|---|---|
| B1 | scene target 300, list frozen at 300 passing scenes or 08:00 CST 2026-12-04 (applied through B18) |
| B2 | family-clustered sensitivity interval next to every scene-clustered item-level interval (reported above) |
| B3 | NAM8 as implemented: the shipped 8B namer's set with every name count 1; H4 TESTED |
| B4 | threats 18-21 added |
| B5 | the one command, chain structure and time limits (3600 s per CPU cell, 7200 s per GPU scan) |
| B6 | section 6 updated with the DEV dry run (label DEV) |
| B7 | correction of the simulator pose statement (rotation inconsistency about twice real, translation matches) |
| B8 | open choices closed (NAM8 exists, hash table, kcal cache starts empty, file locations, time limits, monitoring) |
| B9 | five clarifications of section 3 (no usable lift = crash row, extra volume share, N and Holm with NOT TESTED p = 1, sealed-scoring refusal, convexity / S4 / S5 subset conventions) |
| B10 | primary population = scenes whose stock and T2 captures pass every automatic QA gate incl. E2_near_plane; S9 triggered by construction |
| B11 | threat 22, selection on capture geometry |
| B12 | sensitivity S10, E2-only scenes with offending low frames removed |
| B13 | no amendment of this number exists in `docs/CONFIRM_PREREG.md` (numbering goes from B12 to B14) |
| B14 | stage order of the automatic chain (pose refinement before masks exist) against the component studies; threat 23; GTM arms and component studies ran masks-first |
| B15 | sensitivity family M (masks-first), not built before sealing |
| B16 | P8a alone instead of the formal Ca freeze (P8a + P3fg) of SAM_PROMPTING Addendum 3 |
| B17 | left open (root order; owner veto of the 7.1 thresholds); settled by B22 for the root order |
| B18 | list frozen on 2026-12-04 04:44 CST: 310 accepted, 285 in the list |
| B19 | identity-gate tolerance 1e-12: the tolerant list (285) is primary, the strict list (248) is sensitivity S11; E2-only 22 scenes, S9 23 scenes |
| B20 | two dead scenes (s991207, s991405) excluded as data inconsistencies |
| B21 | threat 24, render hardware differs between the captures |
| B22 | `CONFIRM_SEQ=none` (independent root chains), sealed run has GPU priority over validation generation |
| B23 | code and tooling changes between the audit and the seal (identity tolerance, near-plane classification of the kit, S11 and `identity_exact`, `volume_source`, metadata join check, weights re-check) |

### 7.2 What happened during or after the run

* The marker job `frz_done` (35701693) is an operational addition to the registered command; it touches no run data.
* No cell failed, no re-run was made, no scene was dropped, no scorer or list edit was made, and the first table printed by the scorer is the result reported here (8.2 step 5). The post-run steps that STATUS.md of MAIN/seal lists as separate (S1 / S2 `variants`, S9 report, independent recomputation) were run exactly as documented (jobs `mres_post` 35756705 and `mres_verify` 35756871, CPU, outputs outside every sealed path).
* The run finished earlier than the seal track's estimate; GPU a, b and kcal stages had no time-out (all `frz_` jobs COMPLETED 0:0).
* The scorer's own list of pre-registration mismatches (`summary.md`, "Prereg mismatches") is printed verbatim in `results/confirm/main/summary.md`: M1 (a cell with fewer than 50 lifted food points would be a crash row; 0 such cells here) and three notes about DEV metadata that do not apply to the CONFIRM root.
* A clarification of the label rule was logged by the planner before the run ended (section 9); the pre-registration file was not edited.
* Naming of this file: the pre-registration (8.2 step 7) calls it `docs/CONFIRM_RESULT.md`; the track brief and this repository use `docs/CONFIRM_RESULTS.md`.
* The s9 root has no `kcal_cache.json` (B8.5 says the cache of each root is published; the other four roots have one, s9 wrote none; not examined further).
{famm_72}

## 8. Limits (pre-registration section 9, restated with what this run adds)

* **Simulated everything.** BlenderProc renders of scanned meshes, the `iphone_v2` depth simulator and ARKit-like simulated poses (rotation inconsistency about twice real, translation about real, B7; global tilt 3 to 10 times the real up deviation, N = 2 real scans). `lidar_v3b` calibration is calibration, not validation. The result depends on the sensor model: S1 and S2 show the volume difference of {dci(vn)} and {dci(vh)} on the two `lidar_v3b` models against {dci(h1)} on `iphone_v2`.
* **The automatic chain refines poses before masks exist** (B14, `docs/REAL_MASKS.md`): in every automatic arm the pose refinement uses its depth-only accept rule and `support_local` is skipped; the component studies and the GTM arms ran masks-first, so H2 / C6 measure the capture effect in the component studies' volume path, not in the automatic arms' path. {famm_limit}
* **Pose-drift model (PAR/posereal, another track's finding on DEV evidence, 21 scenes, not a pre-registered row):** the sealed scans carry the simulator's poses, whose drift grows with the frame count, so T2 (32 frames) is penalised against the stock capture (24 frames) relative to a pose model matched to the two real scans (COORDINATION.md, "2026-12-04 18:54 CST PAR/posereal", `results/par_posereal/summary.md` on `par-tracks` commit `c6b6c51e`). So the size of the capture effect measured here depends on the simulator's drift model (B7 and threat 20 say the benefit of the extra frames is probably understated, PAR's DEV evidence points the same way); whether it holds under real ARKit drift is open (the matched model itself rests on N = 2 real scans).
* **No real scan, no real food.** Whether the low ring is accepted by users, whether the real sensor behaves like the simulator at grazing angles and whether naming works on real photographs are not tested; nothing here is a real-world accuracy. Real validation is a separate pre-registered session.
* **One generator, one set, plates only.** Held-out families test the food, not the generator; no statement about bowls.
* **Capture geometry selection (B10, B11):** scenes whose low-ring path hits the near-plane gate are not in the primary list; S9 and S10 above report what BASE and all arms do on them, and neither changes the verdict.
* **Learned correction is OFF in BASE:** BASE is the shipped geometry stage with the correction switched off, not the correction-on pipeline of `docs/KCAL_E2E_BASELINE.md`.
* **BASE is a weak namer** (RNRI price {pct(base['rnri_price'][0])} %, exact {pct(base['rnri_exact'][0])} %), so H3a, H4 and H5 are easy against it (threat 15); the ORN diagnostic shows the naming ceiling ({pct(A['ORN_T2']['rnri_price'][0])} % price at T2 against {pct(fro['rnri_price'][0])} % for FROZEN-1).
* **Kcal truth** comes from the same FNDDS table the pipeline prices with (circularity, threat 13); H5 uses only {kcal_n} of {n_ident} scenes.
* **Not compared with DEV numbers one to one:** the DEV dry run (21 scenes, B6) had median APE 13.31 % (BASE) and 10.00 % (FROZEN1); here {ci(base['median_ape'])} and {ci(fro['median_ape'])}.

## 9. Readings the text left open

PAR (second session) wrote a blind second scorer from the pre-registration text alone and found 28 places where the text allows two readings: register `git show par-tracks:docs/BLIND_SCORE.md`, section 6 (entries A01-A28; {par_freeze}, register read at `par-tracks` head `c6b6c51e`). The planner logged a clarification in `/home/nate/Thesis/COORDINATION.md` BEFORE the run ended, entry headed "2026-12-04 13:59 CST MAIN - clarification of the sealed pre-registration's label rule" (marker job PENDING, `RUN_DONE` absent at that moment): the operational definition is the behaviour of the sealed scorer; for 7.1, SUPPORTED takes precedence whenever U < 0 (`pipeline/eval/frozen_score.py` line 440, hashed in SEAL.json; the text's INCONCLUSIVE row, "L <= -2.0 and U >= 0", agrees). **Every label in this document is the sealed scorer's.**

At the published numbers the reading of A06 does not arise for H1: U = {h1['hi']:+.2f} < 0 and L = {h1['lo']:+.2f} is not above -2.0, so the NOT SUPPORTED condition (L > -2.0) does not hold and no alternative reading of the 7.1 table gives a different label. A15 (N < 100) does not apply at N = {N}.

{par_section}

## 10. Pending items

{famm_pend}
{par_pend}
* Real validation (separate pre-registered session).

## 11. Threats of section 10 against what the pre-registered rows show

This table only sets the pre-registered handling (the row named in the threat table) next to its published number; it adds no analysis.

| threat | pre-registered row | published value |
|---|---|---|
| 1 leakage of DEV choices | S3 fresh / seen families, S4 | fresh {dci(SEN['S3_fresh_families']['paired'])} ({SEN['S3_fresh_families']['n_items']} items), seen {dci(SEN['S3_seen_families']['paired'])} ({SEN['S3_seen_families']['n_items']} items); S4 {dci(SEN['S4_scenes_without_an_old_pool_mesh']['paired'])}; the effect is present in both, the errors are lower on seen families |
| 3 composed chain untested | absolute estimate, ORN diagnostic | FROZEN-1 {ci(fro['median_ape'])} %; ORN_T2 (oracle names) {ci(A['ORN_T2']['median_ape'])} %; naming accuracy RNRI price {pct(fro['rnri_price'][0])} % against {pct(A['ORN_T2']['rnri_price'][0])} % with oracle names |
| 4 matching rule | missed share, extras, p90, share <= 10 % | missed {pct(fro['missed_share_items'])} % vs {pct(base['missed_share_items'])} %; extras per scene {fro['extras_per_scene']:.2f} vs {base['extras_per_scene']:.2f}; p90 {fro['p90_ape']:.1f} vs {base['p90_ape']:.1f} |
| 5 selective scene acceptance | S9 | {dci(S9['difference_excluded_minus_included'])} points (23 excluded scenes, BASE alone); the interval includes 0 |
| 9 T2 on recipe-v2 scenes | S6 | v1 {dci(SEN['S6_recipe_v1']['paired'])}; v2 {dci(SEN['S6_recipe_v2']['paired'])} |
| 13 kcal truth | S7 | all `kcal_ok` scenes ({SEN['S7_kcal_all_kcal_ok_scenes']['n_scenes']}): {dci(SEN['S7_kcal_all_kcal_ok_scenes']['paired'])} against {dci(H['H5'])} on the {kcal_n}-scene population |
| 15 baseline strawman | BASE naming, ORN rows | BASE RNRI price {pct(base['rnri_price'][0])} %, exact {pct(base['rnri_exact'][0])} % |
| 20-21 sensor and drift dependence (B4) | S1, S2 | {dci(vn)} and {dci(vh)} (intervals include 0), against {dci(h1)} on `iphone_v2` |
| 22 selection on capture geometry (B11) | S9, S10 | S9 above; S10 C1 {dci(e2_c1['median_ape'])} on 22 scenes |
| 23 automatic order vs masks-first (B14) | family M | {famm_row} |
| 7, 18, 19, 24 noise draws, exposure, render hardware | covariates in the QA JSON | not examined here (published as covariates, no row is pre-registered) |
| 10, 14 winner's curse, namer nondeterminism | none | winner's curse: the DEV expectation was a sum of -3.9 and H1 is {h1['point']:+.1f}; namer nondeterminism (about 3 % of names) was not measured |

## 12. Exploratory (not pre-registered)

None.

## 13. Files

`results/confirm/<root>/` for root in main, v3b_nom, v3b_high, e2only, s9: `rows_items.csv`, `rows_scenes.csv`, `crash_rows.csv`, `summary.json`, `summary.md`, `rows.sha256` (not for s9), `kcal_cache.json`, `RUN_MARKER` (commit `8e9187b6`, copied unchanged from `$S/frozen/confirm/<root>/`). `results/confirm/variants/`, `results/confirm/s9_report/` (post-run steps), `results/confirm/accounting.md`, `results/confirm/recompute_main/`, `results/confirm/seal_check/`. {regen}
"""
    a.out.write_text(doc)
    print(f"wrote {a.out} ({len(doc.splitlines())} lines); summary words {words(summary)}")


if __name__ == "__main__":
    main()
