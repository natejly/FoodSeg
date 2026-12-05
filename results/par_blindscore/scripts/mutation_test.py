"""Mutation test of the test suite: apply one deliberate bug at a time to a COPY of par_blindscore.py (scratch tree) and run
the tests against it.  A mutant is killed when at least one test fails; survivors point at weak tests.

usage (from the work directory): python results/par_blindscore/scripts/mutation_test.py [workers]
Scratch directory: $BLIND_MUT_ROOT (default /tmp/par_blindscore_mut).  A mutant whose text pattern is no longer in
par_blindscore.py is reported as PATTERN NOT FOUND (the pattern list follows the source of commit b8aa926c).

Result of the run on commit b8aa926c (104 mutants): 100 killed, 4 survivors that are equivalent mutants (no observable
change): 'absent cell not a crash' (the status of an absent cell is already pipeline_failure), 'infra rerun counted as
crash' (an infra_rerun_ok cell is never pipeline_failure), 'price flag without found' (found is applied again after the
closure) and 'ape <= 10 made strict' (a floating point APE is never exactly 10.0: 100 k 2^-52 or 100 k 2^-53 cannot be 10).

Rerun for the validation rows (scorer commit 2fb09bc9, 107 mutants: three added for the refine_mode vocabulary of B15): 103 killed,
the same four equivalent survivors (results/par_blindscore/val/mutation_test.txt).
"""
import multiprocessing as mp
import os
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
SRC = os.path.join(REPO, "pipeline/eval/par_blindscore.py")
TST = os.path.join(REPO, "pipeline/tests/test_par_blindscore.py")
ROOT = os.environ.get("BLIND_MUT_ROOT", "/tmp/par_blindscore_mut")
PY = sys.executable

MUTANTS = [
    ("adopt delta 2 -> 1", "ADOPT_DELTA_PTS = 2.0 ", "ADOPT_DELTA_PTS = 1.0 "),
    ("h3b guard 2 -> 3", "H3B_GUARD_PTS = 2.0 ", "H3B_GUARD_PTS = 3.0 "),
    ("min N 100 -> 90", "MIN_N = 100 ", "MIN_N = 90 "),
    ("harm missed 2 -> 3 pp", "HARM_MISSED_PP = 2.0 ", "HARM_MISSED_PP = 3.0 "),
    ("harm extras .25 -> .5", "HARM_EXTRAS_PER_SCENE = 0.25 ", "HARM_EXTRAS_PER_SCENE = 0.5 "),
    ("harm crash 2 -> 5 pp", "HARM_CRASH_PP = 2.0 ", "HARM_CRASH_PP = 5.0 "),
    ("seg kcal tol 3 -> 4", "SEG_KCAL_TOL_PTS = 3.0 ", "SEG_KCAL_TOL_PTS = 4.0 "),
    ("convex cut .8411 -> .84", "CONVEX_CUT = 0.8411 ", "CONVEX_CUT = 0.84 "),
    ("alpha .05 -> .1", "ALPHA = 0.05 ", "ALPHA = 0.1 "),
    ("ape <= 10 made strict", "ape <= APE_LE_THRESHOLD + cfg.tie_tol", "ape < APE_LE_THRESHOLD + cfg.tie_tol"),
    ("H1 supported hi < 0 -> <= 0", "supported = hi < 0", "supported = hi <= 0"),
    ("H1 not supported lo > -2 -> >=", "not_supported = lo > -ADOPT_DELTA_PTS", "not_supported = lo >= -ADOPT_DELTA_PTS"),
    ("H1 underpowered ignored", 'return "INCONCLUSIVE" if under else "NOT SUPPORTED"', 'return "NOT SUPPORTED"'),
    ("p-value without the +1", "2.0 * (1 + min(le, ge)) / (b + 1)", "2.0 * (min(le, ge)) / (b + 1)"),
    ("p-value <= 0 -> < 0", "le = int(np.sum(d <= 0))", "le = int(np.sum(d < 0))"),
    ("p-value >= 0 -> > 0", "ge = int(np.sum(d >= 0))", "ge = int(np.sum(d > 0))"),
    ("p-value cap removed", "return float(min(1.0, 2.0 * (1 + min(le, ge)) / (b + 1)))", "return float(2.0 * (1 + min(le, ge)) / (b + 1))"),
    ("holm multiplier", "run = max(run, min(1.0, (m - rank) * pvals[i]))", "run = max(run, min(1.0, (m - rank - 1 + 1e-9) * pvals[i]))"),
    ("holm no running max", "run = max(run, min(1.0, (m - rank) * pvals[i]))", "run = min(1.0, (m - rank) * pvals[i])"),
    ("holm no cap", "run = max(run, min(1.0, (m - rank) * pvals[i]))", "run = max(run, (m - rank) * pvals[i])"),
    ("ci percentiles 5/95", "CI_PCT = (2.5, 97.5) ", "CI_PCT = (5.0, 95.0) "),
    ("lower median", "hi = t // 2\n                v = (self._pick(xs, cum, lo)", "hi = (t - 1) // 2\n                v = (self._pick(xs, cum, lo)"),
    ("signed found-only mask lost", "signed = np.where(found, signed_all, np.nan)", "signed = signed_all.copy()"),
    ("ape without abs", "ape = 100.0 * np.abs(ratio - 1.0)", "ape = 100.0 * (ratio - 1.0)"),
    ("plural ss rule", 's.endswith("s") and not s.endswith("ss")', 's.endswith("s")'),
    ("absent cell not a crash", 'crash = (status == "pipeline_failure") | synthetic', 'crash = (status == "pipeline_failure")'),
    ("kcal pop ignores mass suspect", "kcal_pop = (kcal_ok == 1.0) & ~ams", "kcal_pop = (kcal_ok == 1.0)"),
    ("contrast sign", "d = out[arm_b][1] - out[arm_a][1]\n    lo, hi = percentile_ci(d)\n    return Res(out[arm_b][0] - out[arm_a][0], lo, hi, boot_pvalue(d), nu, nc)",
     "d = out[arm_a][1] - out[arm_b][1]\n    lo, hi = percentile_ci(d)\n    return Res(out[arm_b][0] - out[arm_a][0], lo, hi, boot_pvalue(d), nu, nc)"),
    ("interaction sign", "pt = (out[f][0] - out[s][0]) - (out[c][0] - out[b][0])", "pt = (out[f][0] - out[s][0]) + (out[c][0] - out[b][0])"),
    ("holm family without H5", 'HOLM_FAMILY = ("H2", "H3a", "H4", "H5")', 'HOLM_FAMILY = ("H2", "H3a", "H4")'),
    ("secondary label direction", "s = est * direction", "s = est * -direction"),
    ("harm vol L > 0 -> >= 0", "if v and ok(v[1]) and v[1] > 0:", "if v and ok(v[1]) and v[1] >= 0:"),
    ("harm rnri U < 0 -> <= 0", "if r and ok(r[2]) and r[2] < 0:", "if r and ok(r[2]) and r[2] <= 0:"),
    ("harm missed est > -> >=", "m[1] > 0 and m[0] > HARM_MISSED_PP / 100.0", "m[1] > 0 and m[0] >= HARM_MISSED_PP / 100.0"),
    ("harm crash > -> >=", "cr > HARM_CRASH_PP / 100.0", "cr >= HARM_CRASH_PP / 100.0"),
    ("ship tie goes to SEG", 'pick = "CAP" if "CAP" in tied else tied[0]', 'pick = "SEG" if "SEG" in tied else tied[0]'),
    ("common units become union", "v = np.logical_and.reduce([fin[a] for a in arms])", "v = np.logical_or.reduce([fin[a] for a in arms])"),
    ("rng seed shifted", "rng = np.random.default_rng(self.seed)\n        return rng.integers(0, n, size=(self.B, n))",
     "rng = np.random.default_rng(self.seed + 1)\n        return rng.integers(0, n, size=(self.B, n))"),
    ("S9 sign", "dd = d1 - d2", "dd = d2 - d1"),
    ("missed share definition", "missed_share = np.divide(n_missed, n_scored, out=np.full(S, np.nan), where=n_scored > 0)",
     "missed_share = np.divide(n_missed, T_dummy_scored if False else n_scored + 1, out=np.full(S, np.nan), where=n_scored > 0)"),
    ("crash extras kept", "extras = np.where(crash, 0.0, extras)", "extras = np.where(crash, extras, extras)"),
    ("crash scan APE 0", "tvape = np.where(crash, 100.0, tvape)", "tvape = np.where(crash, 0.0, tvape)"),
    ("S3 fresh mask flipped", 'make_view(T, "S3_fresh_families", item_mask=(fr == 1.0), drop_empty=de)',
     'make_view(T, "S3_fresh_families", item_mask=(fr == 0.0), drop_empty=de)'),
    ("S4 uses any_old", "sm = (~T.scene_tab[\"any_old_mesh\"]) & (~T.scene_tab[\"old_unknown\"])", "sm = (T.scene_tab[\"any_old_mesh\"]) & (~T.scene_tab[\"old_unknown\"])"),
    ("S6 recipe mask", 'make_view(T, f"S6_recipe_{rv}", scene_mask=(rc == rv))', 'make_view(T, f"S6_recipe_{rv}", scene_mask=(rc != rv))'),
    ("S7 uses kcal_pop", 'make_view(T, "S7_kcal_ok_scenes_incl_mass_suspect", scene_mask=T.kcal_ok)', 'make_view(T, "S7_kcal_ok_scenes_incl_mass_suspect", scene_mask=T.kcal_pop)'),
    ("S8 repaired flag", '(vs == "mesh_repaired_meshfix")', '(vs == "mesh_weld")'),
    ("S11 mask", 'scene_mask=(ie == 1.0)))', 'scene_mask=(ie == 0.0)))'),
    ("price not closed under exact", "price = (price_pub | exact) & found if have_price else exact.copy()", "price = price_pub & found if have_price else exact.copy()"),
    ("exact from published", 'exact = exact_rec if exact_source == "recomputed" else exact_pub', "exact = exact_pub"),
    ("p90 percentile 90 -> 80", '"ape_p90": dict(level="item", kind="quantile", f="ape", q=0.9,', '"ape_p90": dict(level="item", kind="quantile", f="ape", q=0.8,'),
    ("capped mean uncapped", "ape_cap=np.minimum(ape, APE_CAP)", "ape_cap=ape"),
    ("rnri basis switch ignored", 'if cfg.rnri_basis == "scenes":', 'if False:'),
    ("N counts all scenes of rows_scenes", "N = T.S\n", "N = T.S + len(T.no_item_scenes)\n"),
    ("family clusters unsorted codes", "uniq = sorted(set(fam))", "uniq = sorted(set(fam), reverse=True)"),
    ("kcal item scope ignored", 'if cfg.item_kcal_scope == "kcal_pop":\n            kape_ok &= kcal_pop_by_item', 'if False:\n            kape_ok &= kcal_pop_by_item'),
    ("mass suspect source ignored", 'if cfg.mass_suspect_source == "items":', 'if False:'),
    ("found-only clusters ignored", 'if cfg.found_only_clusters == "nonempty" else None', 'if False else None'),
    ("share improved sign", "improved=_share(d, lambda z: z < -cfg.tie_tol)", "improved=_share(d, lambda z: z > cfg.tie_tol)"),
    ("extras absorbed in n_items check", 'np.abs(n_found + absorbed + extras - n_items_pub) > 0.5), (n_found + absorbed + extras - n_items_pub)[msk]',
     'np.abs(n_found + extras - n_items_pub) > 0.5), (n_found + extras - n_items_pub)[msk]'),
    ("H4 caveat disabled", 'if H["H4"]["label"] == "SUPPORTED" and np.isfinite(rx.hi) and rx.hi < 0:', 'if False:'),
    ("H5 uses scan volume", '"H5": ("C1", "kcal_scan_ape_median", -1),', '"H5": ("C1", "scan_vol_ape_median", -1),'),
    ("H3a uses exact", '"H3a": ("C3", "rnri_price", +1),', '"H3a": ("C3", "rnri_exact", +1),'),
    ("H2 uses C5", '"H2": ("C6", "vol_ape_median", -1),', '"H2": ("C5", "vol_ape_median", -1),'),
    ("component rule SEG without H3b", 'h3a_label == "SUPPORTED" and h3b_label == "NO HARM" and c3_kcal_hi is not None', 'h3a_label == "SUPPORTED" and c3_kcal_hi is not None'),
    ("component rule CAP hi < 0 -> <= 0", "c2_hi < 0 and not cap_harm", "c2_hi <= 0 and not cap_harm"),
    ("exact parse replaced by pandas parser", 'return np.array([_to_float(v) for v in df[name].astype(str).to_numpy()], dtype=float)',
     'return pd.to_numeric(df[name].astype(str).str.strip().replace("", np.nan), errors="coerce").to_numpy(dtype=float)'),
    ("missed share basis ignored", 'mbasis = "missed_share_scenes" if cfg.missed_share_basis == "scenes" else "missed_share_items"', 'mbasis = "missed_share_scenes"'),
    ("label precedence ignored", 'if precedence == "supported":', "if True:"),
    ("harm kcal uses volume", 'kcal=tri("kcal_scan_ape_median")', 'kcal=tri("scan_vol_ape_median")'),
    ("harm arm map swapped", 'arm_c = {"FROZEN1": "C1", "CAP": "C2", "SEG": "C3"}', 'arm_c = {"FROZEN1": "C1", "CAP": "C3", "SEG": "C2"}'),
    ("C4 definition", '("C4", "FROZEN1", "CAP",', '("C4", "FROZEN1", "SEG",'),
    ("C7 definition", '("C7", "FROZEN1", "NAM8",', '("C7", "FROZEN1", "BASE",'),
    ("interaction pairs", 'INTERACTION = ("C8", ("FROZEN1", "SEG"), ("CAP", "BASE"),', 'INTERACTION = ("C8", ("FROZEN1", "CAP"), ("SEG", "BASE"),'),
    ("two-sample draw order", "i1 = rng.integers(0, n1, size=(self.B, n1))\n        i2 = rng.integers(0, n2, size=(self.B, n2))",
     "i2 = rng.integers(0, n2, size=(self.B, n2))\n        i1 = rng.integers(0, n1, size=(self.B, n1))"),
    ("S5 convex mask strict", "item_mask=fin & (cv >= CONVEX_CUT)", "item_mask=fin & (cv > CONVEX_CUT)"),
    ("convex flag in tables strict", "convex = np.where(np.isfinite(convexity), convexity >= CONVEX_CUT, False)", "convex = np.where(np.isfinite(convexity), convexity > CONVEX_CUT, False)"),
    ("infra rerun counted as crash", 'ncrash = int(np.sum(C["crash"] & ~C["infra_rerun"]))', 'ncrash = int(np.sum(C["crash"]))'),
    ("n_found counts present", "n_found = np.bincount(item_scene, weights=found.astype(float), minlength=S)", "n_found = np.bincount(item_scene, weights=present.astype(float), minlength=S)"),
    ("signed all: missed not -100", "signed_all = 100.0 * (ratio - 1.0)\n        ap = ", "signed_all = np.where(found, 100.0 * (ratio - 1.0), 0.0)\n        ap = "),
    ("price flag without found", "price_pub = (np.nan_to_num(px_raw, nan=0.0) == 1.0) & found", "price_pub = (np.nan_to_num(px_raw, nan=0.0) == 1.0)"),
    ("name accuracy denominator", '"name_acc_found_exact": dict(level="item", kind="ratio", f="exact", den="found_f"', '"name_acc_found_exact": dict(level="item", kind="ratio", f="exact", den="miss"'),
    ("kcal pop view uses kcal_ok", 'V_kcal = make_view(T, "kcal_pop", scene_mask=T.kcal_pop)', 'V_kcal = make_view(T, "kcal_pop", scene_mask=T.kcal_ok)'),
    ("H1 note threshold", "abs(r1.point) < SMALL_EFFECT_PTS", "abs(r1.point) < 0.1"),
    ("extra vol share derived for absorbed", "& (absorbed == 0) & np.isfinite(extras),", "& np.isfinite(extras),"),
    ("subset clusters switch ignored", 'de = cfg.subset_clusters == "scenes_with_items"', "de = True"),
    ("S7 extra metrics removed", 'for mt in ("kcal_scan_ape_median", "kcal_scan_sgn_median", "kcal_scan_ape_mean"):', 'for mt in ("kcal_scan_ape_median",):'),
    ("price column error removed", "if not have_price:\n        errors.append(", "if False:\n        errors.append("),
    ("non-finite cell errors removed", "            if bad_c.any():", "            if False:"),
    ("exit status 3 removed", "        return 3\n    return 0", "        return 0\n    return 0"),
    ("exploratory prints labels", "    if cfg.exploratory:\n        print(", "    if False:\n        print("),
    ("sign class negative strict", 'if hi < 0:\n        return "negative"', 'if hi <= 0:\n        return "negative"'),
    ("S11 sign check disabled", 's11_dis = bool(np.sign(s11.point) != np.sign(H["H1"]["est"]))', "s11_dis = False"),
    ("diagnostic tag removed", "if any(a in str(arm) for a in DIAGNOSTIC_ARMS):", "if False:"),
    ("nonempty cluster set from first arm", "np.logical_or.reduce([valid[a] for a in arms])", "valid[arms[0]]"),
    ("item rows absent check inverted", '_acc("item_rows_absent", int((~crash_item).sum()), ~present & ~crash_item,', '_acc("item_rows_absent", int((~crash_item).sum()), ~present & crash_item,'),
    ("exact estimate of H3a dropped", 'for hid, c in (("H3a", "C3"), ("H4", "C7")):', 'for hid, c in (("H4", "C7"),):'),
    ("B2 sign disagreement disabled", 'H["H1"]["family_sign_disagrees"] = H["H1"]["sign_class"] != H["H1"]["family_sign_class"]', 'H["H1"]["family_sign_disagrees"] = False'),
    ("section 5 failure swallowed silently", 'notes.append(f"section 5 rows FAILED: {type(e).__name__}: {e}")', 'notes.append(f"section 5 rows skipped: {type(e).__name__}: {e}")'),
    ("hypothesis table exact column", 'ex = (f"{_fmt(\'rnri\', h[\'exact_est\'])}', 'ex = (f"x{_fmt(\'rnri\', h[\'exact_est\'])}'),
    ("tie tolerance worse strict", "worse=_share(d, lambda z: z > cfg.tie_tol)", "worse=_share(d, lambda z: z >= cfg.tie_tol)"),
    ("tie tolerance tied", "tied=_share(d, lambda z: np.abs(z) <= cfg.tie_tol)", "tied=_share(d, lambda z: np.abs(z) < cfg.tie_tol)"),
    ("S4 unknown handling ignored", 'if cfg.s4_unknown == "exclude":', "if True:"),
    ("S4 uses known-false only by default", "        sm = ~T.scene_tab[\"any_old_mesh\"]\n        row(\"5 S4\"", "        sm = ~T.scene_tab[\"any_old_mesh\"] & ~T.scene_tab[\"old_unknown\"]\n        row(\"5 S4\""),
    # added with the validation rows (the refine_mode vocabulary 'refine' / 'refused' of B15)
    ("refine vocabulary: 'refine' not accepted", 'return "accept" in s or s.startswith("refine")', 'return "accept" in s'),
    ("refine vocabulary: 'refused' accepted", 'return "accept" in s or s.startswith("refine")', 'return "accept" in s or s.startswith("ref")'),
    ("refine vocabulary: 'accepted' not accepted", 'return "accept" in s or s.startswith("refine")', 'return s.startswith("refine")'),
]


def run(args):
    k, (name, old, new) = args
    d = os.path.join(ROOT, f"m{k:03d}")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d + "/pipeline/eval")
    os.makedirs(d + "/pipeline/tests")
    src = open(SRC).read()
    if old not in src:
        return k, name, "PATTERN NOT FOUND"
    open(d + "/pipeline/eval/par_blindscore.py", "w").write(src.replace(old, new, 1))
    shutil.copy(TST, d + "/pipeline/tests/test_par_blindscore.py")
    r = subprocess.run(["nice", "-n", "10", PY, "-I", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider",
                        d + "/pipeline/tests/test_par_blindscore.py"], capture_output=True, text=True, timeout=900)
    tail = (r.stdout.strip().splitlines() or [""])[-1]
    shutil.rmtree(d, ignore_errors=True)
    return k, name, ("KILLED" if r.returncode != 0 else "SURVIVED") + "  " + tail[:70]


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    os.makedirs(ROOT, exist_ok=True)
    with mp.Pool(workers) as pool:
        res = pool.map(run, list(enumerate(MUTANTS)))
    surv = 0
    for k, name, st in res:
        print(f"{k:3d} {name:45s} {st}")
        surv += st.startswith("SURVIVED") or st.startswith("PATTERN")
    print("mutants", len(res), "not killed", surv)
