#!/usr/bin/env python3
"""Independent check of stage K7a (standard library only; no import of the pipeline, numpy or pandas).

run (worktree root):  run_py.sh scripti results/par_kcal/scripts/k7_indep_a.py > results/par_kcal/k7/indep_a.txt
tamper test:          run_py.sh scripti results/par_kcal/scripts/k7_indep_a.py --tamper > results/par_kcal/k7/indep_a_tamper.txt
                      (copies the result files to a scratch folder, changes four values, runs every check on the copy: the check must find them)

Recomputed from the item files only:
 * relations inside a_objects.csv (densities, populations, the flags) and a_pred.csv (mass, APE, signed error; S equals the shipped density);
 * the SEEN FOOD predictions F, D(S) and Dsh(S) of every object by leave-one-object-out from the mass-ok objects (own ANOVA, family as the group), and the densities of the
   residual file that stand for D(S) and Dsh(S);
 * every n, family count, median, mean, 90th percentile and median signed error of a_cells.csv; every paired point, count and word of a_paired.csv (the interval ends of the
   bootstrap are NOT recomputed; the word uses the interval ends of the file);
 * the table of version 2 (key = the frozen normaliser re-implemented here, n, geometric mean, S density, m, t2, s2, w, shrunk density, ids, sha256);
 * the residual relations of resid_true_volume.csv, the six half-widths (and those at 50 and 90 %) and the coverage counts of a_coverage.csv;
 * a_rows_compare.csv (against the table, the objects and the frozen version-1 table), a_flag_counts.csv, the selection words, the allow-list hash, and a scan for the scene range
   of the sealed set.
Tolerance 1e-9 (relative to max(1, |value|)); the files carry 12 significant digits.  Prints the number of checks and of mismatches.
"""
import csv
import hashlib
import json
import math
import re
import shutil
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
RES = WT / "results" / "par_kcal"
TOL = 1e-9
CANDIDATES = ["K", "Mk", "Mg", "C0", "C1a", "C1k", "C1g", "Bsc", "Gsc", "Sk", "Sg", "W", "Bsm"]
STATS = ("median_ape", "mean_ape", "p90_ape", "median_signed")
NOT_ASSESSED = "not assessed (fewer than 5 families)"
POP_FLAG = {"mass_ok": "mass_ok", "all_weighed": None, "no_mass_suspect": "primary_v1"}

N_CHECKS = 0
BAD = []


def chk(ok, what):
    global N_CHECKS
    N_CHECKS += 1
    if not ok:
        BAD.append(what)


def close(a, b, what, tol=TOL):
    global N_CHECKS
    N_CHECKS += 1
    if a is None or b is None:
        if not (a is None and b is None):
            BAD.append(f"{what}: {a} vs {b}")
        return
    if not (abs(a - b) <= tol * max(1.0, abs(b))):
        BAD.append(f"{what}: {a} vs {b}")


def num(s):
    return None if s in ("", None) else float(s)


def rd(p):
    with open(p, newline="") as f:
        return [r for r in csv.DictReader(l for l in f if not l.startswith("#"))]


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def pctl(xs, q):
    s = sorted(xs)
    pos = q / 100.0 * (len(s) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (pos - lo) * (s[hi] - s[lo])


def sing(w):
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith(("oes", "ches", "shes", "sses")):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us")):
        return w[:-1]
    return w


def norm(s):
    s = s.lower().replace("_", " ").replace("-", " ")
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(sing(w) for w in s.split())


def variance_components(groups):
    """One-way random effects (method of moments), t2 not below 0; None when not estimable."""
    G = len(groups)
    n = [len(v) for v in groups.values()]
    N = sum(n)
    if G < 2 or N - G <= 0:
        return None
    S = [sum(v) for v in groups.values()]
    Q = [sum(x * x for x in v) for v in groups.values()]
    Tt = sum(S)
    ssw = sum(q - s * s / m for q, s, m in zip(Q, S, n))
    ssb = sum(s * s / m for s, m in zip(S, n)) - Tt * Tt / N
    n0 = (N - sum(m * m for m in n) / N) / (G - 1)
    return max(0.0, (ssb / (G - 1) - ssw / (N - G)) / n0), ssw / (N - G)


def conformal_k(n, level):
    num_, den = {0.5: (1, 2), 0.8: (4, 5), 0.9: (9, 10)}[level]
    return -(-((n + 1) * num_) // den)


def halfwidth(vals, level):
    s = sorted(vals)
    k = conformal_k(len(s), level)
    return (math.inf if k > len(s) else s[k - 1]), k


def word(dm, ci, md):
    if dm * md < 0:
        return "DISAGREE"
    if ci[1] < 0 and md < 0:
        return "BETTER"
    if ci[0] > 0 and md > 0:
        return "WORSE"
    return "NO RESOLVABLE DIFFERENCE"


def run_checks(K7, CAND):
    objs = {}
    for r in rd(K7 / "a_objects.csv"):
        o = dict(r)
        for c in ("volume_ml", "mass_g", "kcal", "kcal100_own", "d_true", "d_eff", "mass_ship", "kcal100_e0", "kcal100_e1"):
            o[c] = num(r[c])
        for c in ("mass_suspect", "flag_cat_density", "flag_atwater", "flag_fill", "mass_ok", "primary_v1"):
            o[c] = int(float(r[c]))
        objs[o["id"]] = o
    ids = sorted(objs)
    chk(len(ids) == 243, f"243 objects, found {len(ids)}")
    # ---- 1. relations inside the object file
    for o in objs.values():
        close(o["d_true"], o["mass_g"] / o["volume_ml"], f"d_true of {o['id']}")
        close(o["d_eff"], o["mass_ship"] / o["volume_ml"], f"d_eff of {o['id']}")
        chk(o["mass_ok"] == int(not o["flag_cat_density"]), f"mass_ok of {o['id']}")
        chk(o["primary_v1"] == int(not o["mass_suspect"]), f"primary_v1 of {o['id']}")
        chk(o["mass_suspect"] == int(bool(o["flag_cat_density"] or o["flag_atwater"])), f"mass_suspect of {o['id']}")
        flags = {x for x in o["audit_flags"].split(";") if x}
        chk(("cat_density" in flags) == bool(o["flag_cat_density"]) and ("atwater" in flags) == bool(o["flag_atwater"]) and ("fill" in flags) == bool(o["flag_fill"]), f"flag columns of {o['id']}")
        chk(o["origin"] in ("development", "G1", "G2", "G3"), f"origin of {o['id']}")
    chk({g: sum(o["origin"] == g for o in objs.values()) for g in ("development", "G1", "G2", "G3")} == {"development": 184, "G1": 27, "G2": 19, "G3": 13}, "origin counts 184 / 27 / 19 / 13")
    allowed_hash = hashlib.sha256(("\n".join(ids) + "\n").encode()).hexdigest()
    gates = json.loads((K7 / "gates_a.json").read_text())
    chk(allowed_hash == gates["GA3"]["allowed_sha256"] == gates["hashes"]["allowed_ids_sha256"], "allow-list hash of the object file equals the one of the gates")
    src = (WT / "pipeline" / "eval" / "par_kcal_v2.py").read_text()
    chk(re.search(r'ALLOWED_SHA256 = "([0-9a-f]{64})"', src).group(1) == allowed_hash, "allow-list hash equals the hard-coded constant of the module")
    chk(all(gates[k]["pass"] for k in ("GA1", "GA2", "GA3", "extras")) and gates.get("all_pass") is True, "gates_a.json: GA1, GA2, GA3 and the extras pass")
    fam_of = {i: objs[i]["family"] for i in ids}
    # ---- 2. relations inside the prediction file
    pred = {}
    for r in rd(K7 / "a_pred.csv"):
        key = (r["protocol"], r["estimator"])
        d, m, a, s = (num(r[c]) for c in ("pred_density", "pred_mass", "ape", "signed"))
        pred.setdefault(key, {})[r["id"]] = (d, m, a, s)
        o = objs[r["id"]]
        if d is None:
            chk(m is None and a is None and s is None, f"empty prediction row {key} {r['id']}")
            continue
        close(m, d * o["volume_ml"], f"pred_mass of {key} {r['id']}")
        close(a, 100 * abs(m / o["mass_g"] - 1), f"ape of {key} {r['id']}")
        close(s, 100 * (m / o["mass_g"] - 1), f"signed of {key} {r['id']}")
    for proto in ("NEW", "SEEN"):
        for i in ids:
            close(pred[(proto, "S")][i][0], objs[i]["d_eff"], f"S density {proto} {i}")
    chk(set(pred) == {("NEW", e) for e in ["S"] + CANDIDATES} | {("SEEN", e) for e in ("S", "F", "D(S)", "Dsh(S)")}, "the estimators of a_pred.csv")
    chk(all(len(v) == 243 for v in pred.values()), "every estimator has all 243 objects")
    # ---- 3. SEEN FOOD F, D(S), Dsh(S) by leave-one-object-out from the mass-ok objects
    train_all = [i for i in ids if objs[i]["mass_ok"]]
    loo = {}
    for i in ids:
        tr = [j for j in train_all if j != i]
        groups = {}
        for j in tr:
            groups.setdefault(fam_of[j], []).append(math.log(objs[j]["d_true"] / objs[j]["d_eff"]))
        vc = variance_components(groups)
        mates = [j for j in tr if objs[j]["category"] == objs[i]["category"]]
        if not mates:
            loo[i] = {"F": None, "D": objs[i]["d_eff"], "Dsh": objs[i]["d_eff"], "src": "shipped rule", "n": 0}
            continue
        n = len(mates)
        f_ = sum(objs[j]["d_true"] for j in mates) / n
        d_ = math.exp(sum(math.log(objs[j]["d_true"]) for j in mates) / n)
        m = sum(math.log(objs[j]["d_true"] / objs[j]["d_eff"]) for j in mates) / n
        w = 0.0
        if vc is not None:
            den = n * vc[0] + vc[1]
            w = n * vc[0] / den if den > 0 else 0.0
        loo[i] = {"F": f_, "D": d_, "Dsh": objs[i]["d_eff"] * math.exp(w * m), "src": "row", "n": n}
    for i in ids:
        p = pred[("SEEN", "F")][i][0]
        if loo[i]["F"] is None:
            chk(p is None, f"F undefined for {i}")
        else:
            close(p, loo[i]["F"], f"F {i}")
        close(pred[("SEEN", "D(S)")][i][0], loo[i]["D"], f"D(S) {i}")
        close(pred[("SEEN", "Dsh(S)")][i][0], loo[i]["Dsh"], f"Dsh(S) {i}")
    # ---- 4. cells
    cells = rd(K7 / "a_cells.csv")
    chk(len(cells) > 0, "cells present")
    for c in cells:
        P_ = pred[(c["protocol"], c["estimator"])]
        flag = POP_FLAG[c["population"]]
        sel = [i for i in ids if P_[i][0] is not None and (flag is None or objs[i][flag]) and
               (c["subset_type"] == "all" or objs[i][c["subset_type"]] == c["subset"])]
        ape, sg = [P_[i][2] for i in sel], [P_[i][3] for i in sel]
        tag = f"cell {c['table']} {c['protocol']} {c['estimator']} {c['population']} {c['subset_type']}={c['subset']}"
        chk(len(sel) == int(c["n"]) and len({fam_of[i] for i in sel}) == int(c["n_fam"]), tag + " n / families")
        if sel:
            close(median(ape), num(c["median_ape"]), tag + " median")
            close(sum(ape) / len(ape), num(c["mean_ape"]), tag + " mean")
            close(pctl(ape, 90), num(c["p90_ape"]), tag + " p90")
            close(median(sg), num(c["median_signed"]), tag + " signed median")
            chk(all(num(c[s + "_lo"]) <= num(c[s]) + 1e-9 * max(1.0, abs(num(c[s]))) and num(c[s]) <= num(c[s + "_hi"]) + 1e-9 * max(1.0, abs(num(c[s]))) for s in STATS), tag + " the point lies inside its interval")
    # ---- 5. paired lines
    pairs = rd(K7 / "a_paired.csv")
    for p in pairs:
        A, B = pred[(p["protocol"], p["estimator"])], pred[(p["protocol"], p["against"])]
        flag = POP_FLAG[p["population"]]
        sel = [i for i in ids if A[i][0] is not None and B[i][0] is not None and (flag is None or objs[i][flag]) and
               (p["subset_type"] == "all" or objs[i][p["subset_type"]] == p["subset"])]
        a, b = [A[i][2] for i in sel], [B[i][2] for i in sel]
        d = [x - y for x, y in zip(a, b)]
        tag = f"pair {p['protocol']} {p['estimator']} vs {p['against']} {p['population']} {p['subset_type']}={p['subset']}"
        nf = len({fam_of[i] for i in sel})
        chk(len(sel) == int(p["n"]) and nf == int(p["n_fam"]), tag + " n / families")
        dm, md = median(a) - median(b), median(d)
        close(dm, num(p["diff_median"]), tag + " difference of medians")
        close(md, num(p["median_of_diffs"]), tag + " median of differences")
        w = word(dm, (num(p["diff_median_lo"]), num(p["diff_median_hi"])), md) if nf >= 5 else NOT_ASSESSED
        chk(w == p["word"], tag + f" word {w} vs {p['word']}")
    # ---- 6. the table of version 2
    tab = json.loads((CAND / "table.json").read_text())
    train = sorted(train_all)
    groups = {}
    for j in train:
        groups.setdefault(fam_of[j], []).append(math.log(objs[j]["d_true"] / objs[j]["d_eff"]))
    vc = variance_components(groups)
    chk(tab["object_ids"] == train and tab["n_objects"] == len(train), "table: the ids of the mass-ok objects")
    close(tab["t2"], vc[0], "table t2")
    close(tab["s2"], vc[1], "table s2")
    cats = {}
    for j in train:
        cats.setdefault(objs[j]["category"], []).append(j)
    chk(tab["n_categories"] == len(cats) == len(tab["rows"]), "table: number of categories")
    keys = {norm(objs[js[0]]["name"]): c for c, js in cats.items()}
    chk(set(keys) == set(tab["rows"]) and len(keys) == len(cats), "table: keys are the frozen normaliser of the names")
    for key, r in tab["rows"].items():
        js = cats[keys[key]]
        n = len(js)
        d_s = objs[js[0]]["d_eff"]
        m = sum(math.log(objs[j]["d_true"] / objs[j]["d_eff"]) for j in js) / n
        w = n * vc[0] / (n * vc[0] + vc[1])
        tag = f"table row {key}"
        chk((r["category"], r["n"]) == (keys[key], n) and r["name"] == objs[js[0]]["name"], tag + " category, name, n")
        close(r["d_row"], math.exp(sum(math.log(objs[j]["d_true"]) for j in js) / n), tag + " geometric mean")
        close(r["d_s"], d_s, tag + " S density")
        close(r["m"], m, tag + " m")
        close(r["w"], w, tag + " w")
        close(r["d_shrunk"], d_s * math.exp(w * m), tag + " shrunk density")
    sha = hashlib.sha256((CAND / "table.json").read_bytes()).hexdigest()
    chk(sha == (CAND / "table.sha256.txt").read_text().split()[0], "table: sha256 file")
    hw = json.loads((CAND / "halfwidths.json").read_text())
    chk(hw["table_file"]["sha256"] == sha and hw["residual_file"]["sha256"] == hashlib.sha256((CAND / "resid_true_volume.csv").read_bytes()).hexdigest(), "half-widths: file hashes")
    # ---- 7. residuals, half-widths
    res = rd(CAND / "resid_true_volume.csv")
    chk(len(res) == 243 and {r["id"] for r in res} == set(ids), "residual file: the 243 ids")
    for r in res:
        o = objs[r["id"]]
        vol, mass_t, kt = o["volume_ml"], o["mass_g"], num(r["kcal_true"])
        close(num(r["d_true"]), o["d_true"], "resid d_true " + r["id"])
        chk(int(float(r["mass_ok"])) == o["mass_ok"] and int(float(r["mass_suspect"])) == o["mass_suspect"] and r["origin"] == o["origin"], "resid flags " + r["id"])
        close(num(r["dens_seen_dsh"]), loo[r["id"]]["Dsh"], "resid dens_seen_dsh " + r["id"])
        close(num(r["dens_seen_d"]), loo[r["id"]]["D"], "resid dens_seen_d " + r["id"])
        chk(r["seen_source"] == loo[r["id"]]["src"] and (num(r["seen_row_n"]) == loo[r["id"]]["n"] if loo[r["id"]]["n"] else r["seen_row_n"] == ""), "resid seen source " + r["id"])
        close(num(r["dens_new"]), o["d_eff"], "resid dens_new " + r["id"])
        for tag, dcol in (("seen_dsh", "dens_seen_dsh"), ("seen_d", "dens_seen_d"), ("new", "dens_new")):
            mass = num(r[dcol]) * vol
            close(num(r[f"r_mass_{tag}"]), math.log(mass / mass_t), f"resid r_mass_{tag} " + r["id"])
            for q, kc in (("kcal_e0", "kcal100_e0"), ("kcal_e1", "kcal100_e1")):
                v = num(r[f"r_{q}_{tag}"])
                if kt is None or kt <= 0:
                    chk(v is None, f"resid r_{q}_{tag} empty without kcal " + r["id"])
                else:
                    close(v, math.log(mass * num(r[kc]) / 100.0 / kt), f"resid r_{q}_{tag} " + r["id"])
    specs = [("mass", "row", "r_mass_seen_dsh", "mass_ok"), ("mass", "shipped rule", "r_mass_new", "mass_ok"), ("kcal_e0", "row", "r_kcal_e0_seen_dsh", "primary_v1"),
             ("kcal_e0", "shipped rule", "r_kcal_e0_new", "primary_v1"), ("kcal_e1", "row", "r_kcal_e1_seen_dsh", "primary_v1"), ("kcal_e1", "shipped rule", "r_kcal_e1_new", "primary_v1")]
    extra = [("mass", "row, mode d (extra)", "r_mass_seen_d", "mass_ok"), ("kcal_e0", "row, mode d (extra)", "r_kcal_e0_seen_d", "primary_v1"), ("kcal_e1", "row, mode d (extra)", "r_kcal_e1_seen_d", "primary_v1")]
    levels = {0.5: "0.5", 0.8: "0.8", 0.9: "0.9"}
    for q, srcn, col, pf in specs + extra:
        sel = [r for r in res if objs[r["id"]][pf] and r[col] != ""]
        vals = [abs(float(r[col])) for r in sel]
        e = hw["extra_mode_d"][f"{q}|{srcn}"] if "extra" in srcn else hw["half_widths"][f"{q}|{srcn}"]
        h, k = halfwidth(vals, 0.8)
        tag = f"half-width {q}|{srcn}"
        chk((e["n"], e["quantile_index_k"]) == (len(vals), k), tag + " n and k")
        close(e["h"], h, tag + " h")
        close(e["factor_down"], math.exp(-h), tag + " factor down")
        close(e["factor_up"], math.exp(h), tag + " factor up")
        close(e["median_abs_r"], median(vals), tag + " median |r|")
        chk(e["n_families"] == len({r["family"] for r in sel}), tag + " families")
        if "extra" not in srcn:
            for lv in (0.5, 0.9):
                hl, kl = halfwidth(vals, lv)
                o_ = hw["other_levels"][f"{q}|{srcn}"][levels[lv]]
                chk((o_["n"], o_["k"]) == (len(vals), kl), tag + f" n and k at {lv}")
                close(o_["h"], hl, tag + f" h at {lv}")
    # ---- 8. coverage counts
    for c in rd(K7 / "a_coverage.csv"):
        col, pf = next((s[2], s[3]) for s in specs if s[0] == c["quantity"] and s[1] == c["source"])
        lv = float(c["nominal"])
        build = [(abs(float(r[col])), r["family"]) for r in res if objs[r["id"]][pf] and r[col] != ""]
        if c["basis"] == "declared population":
            ev = [(abs(float(r[col])), r["family"]) for r in res if objs[r["id"]][pf] and r[col] != ""]
        else:
            ev = [(abs(float(r[col])), r["family"]) for r in res if r[col] != ""]
        hcache, covered = {}, 0
        for a, f in ev:
            if f not in hcache:
                hcache[f] = halfwidth([x for x, g in build if g != f], lv)[0]
            covered += a <= hcache[f]
        tag = f"coverage {c['basis']} {c['quantity']}|{c['source']} {lv}"
        chk((int(c["n_objects"]), int(c["n_covered"]), int(c["n_families"])) == (len(ev), covered, len({f for _, f in ev})), tag + " counts")
        close(num(c["covered_share"]), covered / len(ev), tag + " share")
        close(num(c["h_all"]), halfwidth([x for x, _ in build], lv)[0], tag + " h of all residuals")
        chk(num(c["ci_lo"]) <= num(c["covered_share"]) + 1e-9 and num(c["covered_share"]) <= num(c["ci_hi"]) + 1e-9, tag + " the share lies inside its interval")
    # ---- 9. the comparison with version 1, flag counts, selection words
    v1 = json.loads((RES / "frozen" / "table.json").read_text())
    by_cat = {}
    for i in ids:
        by_cat.setdefault(objs[i]["category"], []).append(i)
    rows = rd(K7 / "a_rows_compare.csv")
    chk(len(rows) == len(by_cat), "rows compare: one line per category")
    for r in rows:
        js = by_cat[r["category"]]
        key = norm(objs[js[0]]["name"])
        t, o1 = tab["rows"].get(key), v1["rows"].get(key)
        tag = "rows compare " + r["category"]
        chk((int(r["n_objects"]), int(r["n_mass_ok"])) == (len(js), sum(objs[j]["mass_ok"] for j in js)), tag + " counts")
        chk(r["shipped_kind"] == objs[js[0]]["kind"], tag + " kind")
        if t:
            chk(int(r["n_row"]) == t["n"], tag + " n")
            close(num(r["gm_true_density"]), t["d_row"], tag + " geometric mean")
            close(num(r["s_density"]), t["d_s"], tag + " S density")
            close(num(r["v2_row_density"]), t["d_shrunk"], tag + " version-2 row")
            close(num(r["v2_w"]), t["w"], tag + " w")
        else:
            chk(r["n_row"] == "" and r["v2_row_density"] == "", tag + " no row")
        chk(r["v1_source"] == ("row" if o1 else "shipped rule"), tag + " version-1 source")
        close(num(r["v1_density"]), o1["d_shrunk"] if o1 else (t["d_s"] if t else objs[sorted(js)[0]]["d_eff"]), tag + " version-1 density")
        chk(int(r["new_row"]) == int(bool(t) and not o1) and int(r["row_lost"]) == int(bool(o1) and not t), tag + " new / lost row flags")
    for r in rd(K7 / "a_flag_counts.csv"):
        sel = [objs[i] for i in ids if r["origin"] == "all" or objs[i]["origin"] == r["origin"]]
        chk((int(r["objects"]), int(r["cat_density"]), int(r["atwater"]), int(r["both"]), int(r["fill"]), int(r["mass_suspect"]), int(r["mass_ok"])) ==
            (len(sel), sum(o["flag_cat_density"] for o in sel), sum(o["flag_atwater"] for o in sel), sum(o["flag_cat_density"] and o["flag_atwater"] for o in sel),
             sum(o["flag_fill"] for o in sel), sum(o["mass_suspect"] for o in sel), sum(o["mass_ok"] for o in sel)), "flag counts " + r["origin"])
    selj = json.loads((K7 / "a_selection.json").read_text())
    words = {p["estimator"]: p["word"] for p in pairs if p["table"] == "T1" and p["population"] == "mass_ok" and p["subset_type"] == "all"}
    chk(set(words) == set(CANDIDATES), "selection: 13 estimators compared")
    for w in ("BETTER", "WORSE", "DISAGREE", "NO RESOLVABLE DIFFERENCE"):
        chk(selj["words_new_food_mass_ok"][w] == [e for e in CANDIDATES if words[e] == w], "selection words " + w)
    chk(selj["X2"] == ("S" if not any(v == "BETTER" for v in words.values()) else None) and selj["n_estimators_compared"] == 13, "selection: X2 and the number compared")
    # ---- 10. no scene of the sealed range in any file
    pat = re.compile(r"\bs99[67]\d{3}\b")
    scan = [K7 / n for n in ("a_objects.csv", "a_pred.csv", "a_cells.csv", "a_paired.csv", "a_coverage.csv", "a_rows_compare.csv", "a_flag_counts.csv", "a_selection.json", "gates_a.json",
                             "tables_a.md")] + [CAND / n for n in ("table.json", "halfwidths.json", "resid_true_volume.csv", "table.sha256.txt")]
    for p in scan:
        chk(not pat.search(p.read_text()), f"no scene id of the sealed range in {p.name}")


def main(argv):
    global N_CHECKS, BAD
    K7, CAND = RES / "k7", RES / "v2_candidate"
    tamper = "--tamper" in argv
    if tamper:
        scratch = Path("/home/nate/data/foodseg_par/kcal/k7/tamper_a")
        if scratch.exists():
            shutil.rmtree(scratch)
        K7c, CANDc = scratch / "k7", scratch / "v2_candidate"
        shutil.copytree(K7, K7c)
        shutil.copytree(CAND, CANDc)
        # four changed values: an APE, a shrunk density of the table, a residual, a coverage count
        def edit_csv(path, row, col, fn):
            with open(path, newline="") as f:
                rows = list(csv.reader(f))
            j = rows[0].index(col)
            rows[row][j] = fn(rows[row][j])
            with open(path, "w", newline="") as f:
                csv.writer(f, lineterminator="\n").writerows(rows)

        edit_csv(K7c / "a_pred.csv", 5, "ape", lambda v: repr(float(v) * 1.1))
        t = json.loads((CANDc / "table.json").read_text())
        first = next(iter(t["rows"]))
        t["rows"][first]["d_shrunk"] += 0.01
        (CANDc / "table.json").write_text(json.dumps(t, indent=1) + "\n")
        edit_csv(CANDc / "resid_true_volume.csv", 3, "r_mass_seen_dsh", lambda v: "0.5")
        edit_csv(K7c / "a_coverage.csv", 2, "n_covered", lambda v: str(int(v) + 1))
        K7, CAND = K7c, CANDc
    run_checks(K7, CAND)
    print(f"k7_indep_a: {N_CHECKS} checks, {len(BAD)} mismatches" + (" (tampered copy: the changed values must be found)" if tamper else ""))
    for b in BAD[:40]:
        print("  MISMATCH", b)
    if len(BAD) > 40:
        print(f"  ... and {len(BAD) - 40} more")
    return 0 if (len(BAD) == 0) != tamper else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
