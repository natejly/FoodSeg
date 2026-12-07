#!/usr/bin/env python3
"""Rehearsal 2, milestone 2: PLANTED CASES (a driver; no program, test or script of either program is changed).
For one case it: copies a development layout (A = first sealed set, roots main + v3b_nom; B = validation plates with two repeats, roots main, rep2, rep3) into planted/<case>/
(base/ with hard links: a file is never edited in place, it is replaced; tv/ a real copy), applies ONE change to the copied rows or records, rewrites the records that the change
makes stale (tv.sha256 by eval.c2_threevol.write_record, rows.sha256 by eval.frozen_score.hash_run_tree), runs BOTH programs at SMALL size (B = 200, 2 further seeds, family
companion 2000 draws, s16 2 seeds: statuses, labels, flags and the ship decision, not interval ends), runs `compare` with the mapping (scorer_view.py + make_mapping2.py, no 'published'
quantities), and prints ONE line: the case, what each program said for the quantities the case is about, equal or not, right by the text or not.
usage: python3 plant.py CASE [CASE ...]      cases: see CASES at the end;  python3 plant.py table   (markdown rows of every finished case)"""
import json, os, sys, shutil, subprocess, re, time, math, traceback
from pathlib import Path
import numpy as np, pandas as pd

W = Path("/home/nate/data/foodseg_main/confirm2/rehearsal2")
WT = Path("/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes")
PL = W / "planted"
ARMS_F, REC_F = "pipeline/eval/c2_arms.py", "pipeline/tools/c2_recompute.py"
PRIOR, FIRST, HOLD = "results/fullplates/thin/prior_table.csv", "results/confirm/main/summary.json", "results/frozen2/hold_families.txt"
BOOT, SEEDS, BFAM, S16 = 200, 2, 20000, 2     # the scorer's H1-F companion draws 100 x --boot (20000): the recomputation is given the same B-family
EPS = 1e-5
sys.path[:0] = [str(WT / "pipeline"), str(WT)]
from eval import c2_threevol as C2TV, frozen_score as FS   # noqa: E402   (record writers of the layout builder; not the programs under test)


# ------------------------------------------------------------------ files (a hard-linked file is never edited in place: it is replaced)
def rd(p): return pd.read_csv(p, dtype=str, keep_default_na=False)
def wtxt(p, s):
    p = Path(p); tmp = p.with_name(p.name + ".tmp"); tmp.write_text(s); os.replace(tmp, p)
def wr(df, p):
    p = Path(p); tmp = p.with_name(p.name + ".tmp"); df.to_csv(tmp, index=False); os.replace(tmp, p)
def jl(p):
    try: return json.loads(Path(p).read_text())
    except Exception: return None
def dget(o, *path, default=None):
    for k in path:
        try: o = o[k]
        except Exception: return default
    return o
def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from walk(v, f"{path}.{k}" if path else str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from walk(v, f"{path}[{i}]")
    else:
        yield path, o


def git(*a): return subprocess.run(["git", "-C", str(WT), *a], capture_output=True, text=True).stdout.strip()
def prog_info():
    out = {}
    for f in (ARMS_F, REC_F):
        sha = subprocess.run(["sha256sum", str(WT / f)], capture_output=True, text=True).stdout[:12]
        out[f] = dict(commit=git("log", "-1", "--format=%h", "--", f), dirty=git("status", "--short", "--", f), sha=sha)
    return out
def prog_tree(info):
    """The tree the programs run from: the worktree when both files are committed; otherwise a copy of pipeline/ in which the two files are the committed blobs (git show)."""
    if not any(i["dirty"] for i in info.values()): return WT
    T = W / "progtree" / "_".join(i["commit"] for i in info.values())
    if not (T / "pipeline").exists():
        T.mkdir(parents=True, exist_ok=True)
        subprocess.run(["cp", "-al", str(WT / "pipeline"), str(T / "pipeline")], check=True)
        for f, i in info.items():
            p = T / f; p.unlink()
            p.write_bytes(subprocess.run(["git", "-C", str(WT), "show", f"{i['commit']}:{f}"], capture_output=True).stdout)
    return T


def sh(cmd, log, cwd=WT, env_extra=None, timeout=1500):
    env = dict(os.environ, OMP_NUM_THREADS="8", OPENBLAS_NUM_THREADS="8", MKL_NUM_THREADS="8", **(env_extra or {}))
    t0 = time.time()
    with open(log, "w") as fh:
        try: p = subprocess.run([str(c) for c in cmd], cwd=str(cwd), env=env, stdout=fh, stderr=subprocess.STDOUT, timeout=timeout); rc = p.returncode
        except subprocess.TimeoutExpired: rc = -9
    return rc, round(time.time() - t0, 1)


def run_programs(d, T):
    env = {"PYTHONPATH": f"{T}/pipeline:{WT}"}
    o = d / "out_arms"; o.mkdir(exist_ok=True)
    rc = {}
    rc["identity"] = sh(["python3", "-m", "eval.c2_arms", "identity", "--allow-development-replay", "--roots", d / "roots_arms.json", "--out", o / "identity", "--prior", PRIOR], d / "log_identity.txt", env_extra=env)
    rc["score"] = sh(["python3", "-m", "eval.c2_arms", "score", "--allow-development-replay", "--roots", d / "roots_arms.json", "--identity", o / "identity", "--out", o / "stage2", "--prior", PRIOR,
                      "--first-test", FIRST, "--hold-list", HOLD, "--boot", BOOT, "--seeds", SEEDS], d / "log_score.txt", env_extra=env)
    rc["rec"] = sh(["python3", T / REC_F, "compute", "--roots", d / "roots_rec.json", "--out", d / "out_rec", "--B", BOOT, "--B-family", BFAM, "--s16", S16], d / "log_rec.txt", env_extra=env)
    return rc


def run_compare(d, T):
    env = {"PYTHONPATH": f"{T}/pipeline:{WT}"}
    sa, vw = d / "out_arms/stage2/summary_arms.json", d / "out_arms/stage2/summary_view.json"
    rc = {}
    rc["view"] = sh(["python3", W / "scorer_view.py", sa, vw], d / "log_view.txt", cwd=W, env_extra=env)
    if not vw.is_file() and sa.is_file(): shutil.copy2(sa, vw); rc["view"] = (rc["view"][0], "raw summary_arms.json used as the view")
    rc["map"] = sh(["python3", W / "make_mapping2.py", d / "out_rec/recompute.json", vw, d / "map.json", d / "unm.json"], d / "log_map.txt", cwd=W, env_extra=env)
    cmpcmd = ["python3", T / REC_F, "compare", "--recompute", d / "out_rec/recompute.json", "--scorer", vw, "--mapping", d / "map.json", "--report", d / "cmp.json"]
    rc["cmp"] = sh(cmpcmd, d / "log_cmp.txt", cwd=W, env_extra=env)
    rows = {r["name"] for r in (jl(d / "cmp.json") or {}).get("rows", [])}
    if "main.S13.n_plates_removed" in rows and jl(vw) and dget(jl(vw), "sensitivity", "S13"):       # S13 exists on both sides: map it (planner's note of the hand-off) and compare again
        mp = jl(d / "map.json")
        for k in range(1, 6):
            for q in ("n", "n_scenes", "point", "lo", "hi", "p"): mp[f"main.S13.D{k}.{q}"] = f"sensitivity.S13.D{k}.{q}"
        wtxt(d / "map.json", json.dumps(mp)); rc["cmp"] = sh(cmpcmd, d / "log_cmp.txt", cwd=W, env_extra=env)
    for r in (jl(d / "roots_arms.json") or {}):                      # item level: the joined rows (volume under every arm, fallback flag, changed flag) of both programs
        rc[f"rows_{r}"] = sh(["python3", T / REC_F, "compare-rows", "--joined", d / f"out_rec/joined_{r}.csv", "--scorer-rows", d / f"out_arms/stage2/joined/items_{r}.csv", "--mapping", W / "rowmap.json", "--report", d / f"cmprows_{r}.json"], d / f"log_rows_{r}.txt", cwd=W, env_extra=env)
    return rc


# ------------------------------------------------------------------ layouts, restriction, records
def copy_layout(L, case):
    d = PL / case
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    src = W / "layouts" / L
    subprocess.run(["cp", "-al", str(src / "base"), str(d / "base")], check=True)
    shutil.copytree(src / "tv", d / "tv")
    for f in ("roots_arms.json", "roots_rec.json", "scenes_3valid.txt"):
        if (src / f).is_file(): wtxt(d / f, (src / f).read_text().replace(str(src), str(d)))
    return d

def fix_tv(d, roots):
    for r in roots:
        (d / "tv" / r / "tv.sha256").unlink(missing_ok=True)      # write_record refuses to overwrite a record (by design); the planted copy gets a new one
        C2TV.write_record(d / "tv" / r)
        pr = C2TV.verify_rows(d / "tv" / r)
        if pr: print("  TV RECORD PROBLEMS", r, pr[:3])

def fix_runs(d, roots):
    for r in roots:
        wtxt(d / "base" / r / "score" / "rows.sha256", f"{FS.hash_run_tree(d / 'base' / r)}  runs/\n")

def fix_manifest(d, r, drows, expected=False):
    """The collector's manifest states the number of rows it wrote (the arm scorer refuses a manifest whose count differs from the file): keep it true after a row is removed."""
    p = d / "tv" / r / "manifest.json"; m = json.loads(p.read_text()); m["rows"] = int(m["rows"]) - drows
    if expected: m["rows_expected_from_chain"] = int(m["rows_expected_from_chain"]) - drows
    wtxt(p, json.dumps(m, indent=1))

def refresh_summary(d, r, scenes=None, delta=0.0):
    """The three point estimates that stage 1 reads (summary.json, absolute.FROZEN1, first value), recomputed from the (restricted or changed) rows as the layout builder does; + delta on the median."""
    sd = d / "base" / r / "score"
    it, sc = rd(sd / "rows_items.csv"), rd(sd / "rows_scenes.csv")
    it, sc = it[it.arm == "FROZEN1"], sc[sc.arm == "FROZEN1"]
    if scenes is not None: it, sc = it[it.scene.isin(scenes)], sc[sc.scene.isin(scenes)]
    s = json.loads((sd / "summary.json").read_text()); a = s["absolute"]["FROZEN1"]
    a["median_ape"][0] = float(np.median(it.ape.astype(float))) + delta
    a["median_signed_found"][0] = float(np.median(it.loc[it.found == "1", "signed"].astype(float)))
    if "per_scan_volume_ape" in a: a["per_scan_volume_ape"][0] = float(np.median(sc.tot_v_ape.astype(float)))
    wtxt(sd / "summary.json", json.dumps(s, indent=1))
    return a["median_ape"][0]

def restrict(d, roots, scenes):
    lst = d / "scenes_restricted.txt"; lst.write_text("\n".join(sorted(scenes)) + "\n")
    ra, rr = json.loads((d / "roots_arms.json").read_text()), json.loads((d / "roots_rec.json").read_text())
    for r in roots:
        ra[r]["scene_list"], ra[r]["restrict"] = str(lst), True
        rr["roots"][r]["scene_list"] = str(lst)
        refresh_summary(d, r, set(scenes))
    wtxt(d / "roots_arms.json", json.dumps(ra, indent=1)); wtxt(d / "roots_rec.json", json.dumps(rr, indent=1))


# ------------------------------------------------------------------ rows of a root
def load_root(d, r):
    sd, td = Path(d) / "base" / r / "score", Path(d) / "tv" / r
    return dict(sd=sd, td=td, it=rd(sd / "rows_items.csv"), sc=rd(sd / "rows_scenes.csv"), tv=rd(td / "rows.csv"))

def found_items(d, r):
    L = load_root(d, r); it = L["it"]; it = it[(it.arm == "FROZEN1") & (it.found == "1") & (it.row_item != "")]
    j = it[["scene", "gid", "row_item", "V_hat", "V_g"]].merge(L["tv"][["scene", "chain_item_id", "v_stock", "n_chain"]], left_on=["scene", "row_item"], right_on=["scene", "chain_item_id"], how="inner")
    j["vh"], j["vs"], j["nch"] = j.V_hat.astype(float), j.v_stock.astype(float), j.n_chain.astype(int)
    return j.sort_values(["scene", "vh"], ascending=[True, False])

def clean_scenes(d, r):
    L = load_root(d, r); tv = L["tv"]
    bad = set(tv.loc[(tv.identity_pass != "True") | (tv.cell_identity_ok != "True") | (tv.row_status != "ok") | (tv.cell_status != "ok"), "scene"])
    sc = L["sc"]; sc = sc[(sc.arm == "FROZEN1") & (sc.status == "ok") & (sc.n_scored.astype(int) >= 1)]
    return sorted(set(sc.scene) - bad)

LA = W / "layouts" / "A"; LB = W / "layouts" / "B"


# ------------------------------------------------------------------ the planted changes (ONE each)
def plate_fail(src, d, r, scene):
    """3.7: the per-plate total volume error recomputed from the sum of v_stock over the plate's replay rows and the published truth total (sum of V_g over the scored items) against the published tot_v_ape at 1e-6 relative (an oracle written from the text)."""
    S0, N0 = load_root(src, r), load_root(d, r)
    it = S0["it"]; it = it[(it.arm == "FROZEN1") & (it.scene == scene)]; vt = float(it.V_g.astype(float).sum())
    sc = S0["sc"]; pub = float(sc[(sc.arm == "FROZEN1") & (sc.scene == scene)].tot_v_ape.iloc[0])
    e_old = abs(float(S0["tv"][S0["tv"].scene == scene].v_stock.astype(float).sum()) - vt) / vt * 100
    e_new = abs(float(N0["tv"][N0["tv"].scene == scene].v_stock.astype(float).sum()) - vt) / vt * 100
    close = lambda a, b: abs(a - b) <= 1e-6 * max(abs(a), abs(b))
    return dict(base_ok=bool(close(e_old, pub)), new_fails=bool(not close(e_new, pub)), e_old=e_old, e_new=e_new, pub=pub)

def plant_fail(d, r, scenes, src=LA):
    """v_stock x (1 + 1e-5) of the largest found item of each scene (a failing stage-1 comparison of that item and so a failed plate)."""
    L = load_root(d, r); tv = L["tv"]; fi = found_items(d, r); out = []
    for s in scenes:
        f = fi[fi.scene == s].iloc[0]
        m = (tv.scene == s) & (tv.chain_item_id == f.row_item); assert m.sum() == 1, (s, f.row_item)
        old = float(tv.loc[m, "v_stock"].iloc[0]); tv.loc[m, "v_stock"] = repr(old * (1 + EPS)); out.append((s, f.row_item, old, int(f.nch)))
    wr(tv, L["td"] / "rows.csv"); fix_tv(d, [r])
    return [dict(scene=s_, item=ri, old=old, nch=nch, **plate_fail(src, d, r, s_)) for s_, ri, old, nch in out]

def plant_missing(d, r, scene):
    L = load_root(d, r); tv = L["tv"]; f = found_items(d, r); f = f[f.scene == scene].iloc[0]
    m = (tv.scene == scene) & (tv.chain_item_id == f.row_item); assert m.sum() == 1
    wr(tv[~m], L["td"] / "rows.csv"); fix_manifest(d, r, 1); fix_tv(d, [r]); return (scene, f.row_item, int(f.nch))

def plant_cell_failed(d, r, scene):
    L = load_root(d, r); tv = L["tv"]; m = tv.scene == scene
    tv.loc[m, "cell_status"] = "failed"; wr(tv, L["td"] / "rows.csv"); fix_tv(d, [r]); return (scene, int(m.sum()))

def plant_name(d, r, scene, row_item, name):
    L = load_root(d, r); tv = L["tv"]; m = (tv.scene == scene) & (tv.chain_item_id == row_item); assert m.sum() == 1
    old = tv.loc[m, "item_name"].iloc[0]; tv.loc[m, "item_name"] = name; wr(tv, L["td"] / "rows.csv"); fix_tv(d, [r]); return (scene, row_item, old, name)

def plant_crash(d, r, scene):
    """A crashed chain cell: in every arm every scored item of the scene is a missed row (found 0, V_hat 0, APE 100, signed -100, no name, kcal 0), the scene row has status 'error' and the
    per-scan volume and kcal APE 100 (8.4 and 3.1 M2, 3.4); no run file, no replay row (no kept item); the three published estimates recomputed from the rows."""
    L = load_root(d, r); sd = L["sd"]; it, sc, tv = L["it"], L["sc"], L["tv"]
    m = it.scene == scene; nsc = int((m & (it.arm == "FROZEN1")).sum()); nf = int((m & (it.arm == "FROZEN1") & (it.found == "1")).sum())
    for c, v in dict(found="0", row_item="", V_hat="0.0", ape="100.0", signed="-100.0", pred_name="", exact="0", price="0", pred_kcal="0.0", k_ape="100.0").items(): it.loc[m, c] = v
    ms = sc.scene == scene
    for c, v in dict(status="error", failure_reason="planted pipeline failure", n_items="0", extras="0", absorbed="0", extra_vol_share="0.0", tot_v_ape="100.0", tot_v_sgn="-100.0",
                     tot_k_ape="100.0", tot_k_sgn="-100.0", missed_share="1.0").items():
        if c in sc.columns: sc.loc[ms, c] = v
    wr(it, sd / "rows_items.csv"); wr(sc, sd / "rows_scenes.csv")
    for p in (d / "base" / r / "runs" / "FROZEN1").rglob(f"{scene}.json"): p.unlink()
    wr(tv[tv.scene != scene], L["td"] / "rows.csv")
    refresh_summary(d, r); fix_manifest(d, r, int((tv.scene == scene).sum()), True); fix_tv(d, [r]); fix_runs(d, [r]); return (scene, nsc, nf)

def plant_changed(d, r, picks, name):
    L = load_root(d, r); tv = L["tv"]
    for s, ri in picks:
        m = (tv.scene == s) & (tv.chain_item_id == ri); assert m.sum() == 1
        tv.loc[m, "item_name"], tv.loc[m, "footprint_cm2"], tv.loc[m, "height_med_mm"] = name, "1.0", "1.0"
    wr(tv, L["td"] / "rows.csv"); fix_tv(d, [r]); return len(picks)


# ------------------------------------------------------------------ what the text says: checks on each program's output
def U(x): return str(x).strip().upper()
def vclass(x):
    if x is None: return "absent"
    s = U(x)
    if "NOT TESTED" in s or s.startswith("FAIL"): return "nt"
    if "FALLBACK" in s or "PROCEED" in s: return "fb"
    if s.startswith("PASS"): return "pass"
    return s
def lclass(x):
    if x is None: return "absent"
    s = U(x)
    return "NOT TESTED" if s.startswith("NOT TESTED") else "NOT COMPUTED" if s.startswith("NOT COMPUTED") else s
def dec(x):
    return "absent" if x is None else re.sub(r"^chain with ", "", str(x).strip())
def as_dict(x):
    if isinstance(x, dict): return x
    try: return {str(k): v for k, v in x}
    except Exception: return {}

DIRECT_S = {"test.words.main": lambda v: dget(v, "hypotheses", "H1", "fallback_note"),
            "test.ship.admitted_C1": lambda v: dget(v, "ship", "admitted", "C1"), "test.ship.admitted_C2": lambda v: dget(v, "ship", "admitted", "C2"),
            "test.ship.route": lambda v: dget(v, "ship", "table_row"),
            "main.s1.names_outside_table": lambda v: dget(v, "roots", "main", "facts", "names_outside_table_kept_items"),
            "main.s1.names_outside_found": lambda v: dget(v, "roots", "main", "facts", "names_outside_table_found_items")}

class Side:
    def __init__(self, which, v, rows): self.which, self.v, self.rows = which, v, rows
    def g(self, name):
        r = self.rows.get(name)
        if self.which == "R": return None if r is None else r.get("mine")
        if r is not None and r.get("path") is not None: return r.get("scorer")
        f = DIRECT_S.get(name); return f(self.v) if f else None

def E(desc, fn): return (desc, fn)
def ok_eq(n, val): return E(f"{n} == {val!r}", lambda s: s.g(n) == val)
def ok_ge(n, val): return E(f"{n} >= {val}", lambda s: s.g(n) is not None and s.g(n) >= val)
def ok_v(n, cls): return E(f"{n} is {cls}", lambda s: vclass(s.g(n)) == cls)
def ok_l(n, lab): return E(f"{n} is {lab}", lambda s: lclass(s.g(n)) == lab)
def ok_has(n, sub): return E(f"{n} has {sub!r}", lambda s: sub in str(s.g(n) or ""))
def ok_dec(val): return E(f"ship decision is {val}", lambda s: dec(s.g("test.ship.decision")) == val)
def ok_in(n, opts): return E(f"{n} in {opts}", lambda s: s.g(n) in opts)
def ok_words(k):
    """3.7: every label, flag and ship decision computed from an arithmetic arm of the root carries 'with k plates on the fallback' (scorer: fallback_note on H1, H1-F, HA1 to HA4, the flags 1, 3, 4, 5 of T2(C1), C1, C2 and the ship decision; recomputation: the words field of the root)."""
    w = f"with {k} plates on the fallback"
    def fn(s):
        if s.which == "R": return w in str(s.g("main.s1.words") or "") and w in str(s.g("test.words.main") or "")
        v = s.v
        return all(w in str(dget(v, "hypotheses", h, "fallback_note") or "") for h in ("H1", "HA1", "HA2", "HA3", "HA4")) and all(w in str(dget(v, "flags", a, n, "fallback_note") or "") for a in ("T2_C1", "C1", "C2") for n in ("1", "3", "4", "5")) and w in str(dget(v, "ship", "fallback_note") or "")
    return E(f"the words '{w}' on every label, flag and the ship decision", fn)

def ok_s13(k):
    def fn(s):
        if s.which == "R": return s.g("main.S13.n_plates_removed") == k
        pl = dget(s.v, "sensitivity", "S13", "plates_left_out"); return (len(pl) if isinstance(pl, (list, dict)) else pl) == k and dget(s.v, "sensitivity", "S13", "D1", "point") is not None
    return E(f"S13 printed with {k} plates left out", fn)

def ok_raised(): return E("flag 5 raised iff share_worse > 25 %", lambda s: s.g("main.flag5.T2C1.raised") == (s.g("main.flag5.T2C1.share_worse") > 0.25))

def oracle_ship(s):
    """7.4 applied to a program's OWN labels, flags and medians (an oracle written from the text; a flag that cannot be evaluated counts as raised)."""
    h1 = lclass(s.g("test.H1.label"))
    if h1 == "NOT TESTED": return "not decided"
    def bad(a, ns):
        return any(s.g(f"test.F2.{a}.status" if n == 2 else f"main.F{n}.{a}.status") in ("raised", "not_evaluated", None) for n in ns)
    t2_bad = bad("T2C1", (1, 2, 3, 4)) or s.g("main.flag5.T2C1.raised") is not False
    if h1 == "SUPPORTED" and not t2_bad and lclass(s.g("test.HA3.label")) != "REVERSED": return "FROZEN-2"
    ad = {a: lclass(s.g(f"test.{h}.label")) == "SUPPORTED" and not bad(a, (1, 2, 3, 4)) for a, h in (("C1", "HA1"), ("C2", "HA2"))}
    m1, m2 = s.g("main.abs.C1.median_ape.point"), s.g("main.abs.C2.median_ape.point")
    if ad["C1"] and ad["C2"]: return "C2" if (m1 is not None and m2 is not None and m2 < m1) else "C1"
    return "C1" if ad["C1"] else "C2" if ad["C2"] else "FROZEN-1"

SHOW = ["main.s1.verdict", "main.s1.failed_plates", "main.s1.fallback_items", "test.words.main", "test.H1.label", "test.HA3.label", "test.HA5.label", "test.ship.decision", "test.capture.recommended"]
def fmt(x):
    s = json.dumps(x, default=str) if not isinstance(x, str) else x
    return s if len(s) <= 70 else s[:67] + "..."


# ------------------------------------------------------------------ the cases
def A_scenes():
    cm, cv = clean_scenes(LA, "main"), clean_scenes(LA, "v3b_nom")
    return sorted(set(cm) & set(cv))

def ctrl_changed_ids():
    c = jl(PL / "control_A" / "cmp.json"); rows = {r["name"]: r for r in (c or {}).get("rows", [])}
    return list(dget(rows, "main.changed.ids", "mine", default=[]) or [])

def cA():
    d = copy_layout("A", "control_A")
    L = load_root(LA, "main"); a = refresh_check(LA, "main")
    return d, f"nothing (copy of layout A; check: median of R0 from the rows minus the published = {a:.3e})", \
        "3.7, 7.4 row 1 (as at full size): both roots PASS stage 1 (0 failed plates; limits floor(0.02 n) = 5 and floor(0.10 n) = 28 of n = 285), no fallback words; H1 SUPPORTED, no flag raised, FROZEN-2 ships; HA5 NOT TESTED (no repeat captures in A)", \
        [ok_v("main.s1.verdict", "pass"), ok_v("v3b_nom.s1.verdict", "pass"), ok_eq("main.s1.failed_plates", 0), ok_eq("main.s1.limit_pass", 5), ok_eq("main.s1.limit_proceed", 28), ok_l("test.H1.label", "SUPPORTED"), ok_dec("FROZEN-2")], SHOW

def refresh_check(dd, r):
    it = rd(Path(dd) / "base" / r / "score" / "rows_items.csv"); it = it[it.arm == "FROZEN1"]
    pub = json.loads((Path(dd) / "base" / r / "score" / "summary.json").read_text())["absolute"]["FROZEN1"]["median_ape"][0]
    return float(np.median(it.ape.astype(float))) - pub

def cB():
    d = copy_layout("B", "control_B")
    return d, "nothing (copy of layout B: 92 plates valid in all three captures)", \
        "3.7, 7.4: the three roots PASS stage 1 (n = 92: limits floor(0.02 n) = 1 and floor(0.10 n) = 9), no fallback words; HA5 and R6 are computed (three captures present)", \
        [ok_v("main.s1.verdict", "pass"), ok_v("rep2.s1.verdict", "pass"), ok_v("rep3.s1.verdict", "pass"), ok_eq("main.s1.limit_pass", 1), ok_eq("main.s1.limit_proceed", 9), ok_in("test.HA5.label", ["SUPPORTED", "NOT SHOWN", "NOT SUPPORTED", "INCONCLUSIVE", "REVERSED"])], \
        SHOW + ["rep2.s1.verdict", "rep3.s1.verdict", "test.R6.label", "test.HA5.p_raw"]

def first_scene(n_min=3, root="main", avoid=()):
    fi = found_items(LA, root); cl = set(A_scenes())
    for s, g in fi.groupby("scene"):
        if s in cl and s not in avoid and len(g) >= 1 and int(g.nch.iloc[0]) >= n_min: return s
    raise SystemExit("no scene")

def cA_a():
    d = copy_layout("A", "a"); s = first_scene(); info = plant_fail(d, "main", [s]); i0 = info[0]
    efb = i0["nch"] if i0["new_fails"] else 1
    return d, f"A/main: v_stock of chain item {i0['item']} of plate {s} (n_chain {i0['nch']}, v_stock {i0['old']:.6g}) x (1 + 1e-5), tv.sha256 rewritten; oracle: the plate total {'FAILS' if i0['new_fails'] else 'passes'} (error {i0['e_new']:.9g} against published {i0['pub']:.9g}; unplanted rows reproduce the published value: {i0['base_ok']})", \
        "3.7: 1e-5 > 1e-6 relative: the item's stage-1 comparison fails; the item takes the fallback (R0's value in every arm) and its plate counts as failed; k = 1 <= floor(0.02 n) = 5: root PASSES outright, no fallback words; labels and ship as the control (FROZEN-2). Fallback items: all kept items of the plate if its total fails (here: " + ("yes, " + str(i0["nch"])) * bool(i0["new_fails"]) + ("no, 1") * (not i0["new_fails"]) + ")", \
        [ok_v("main.s1.verdict", "pass"), ok_eq("main.s1.failed_plates", 1), (ok_eq("main.s1.fallback_items", efb) if i0["base_ok"] else ok_in("main.s1.fallback_items", [1, i0["nch"]])), ok_eq("test.words.main", ""), ok_v("v3b_nom.s1.verdict", "pass"), ok_dec("FROZEN-2")], SHOW + ["main.n.kept_items"]

def cA_b():
    d = copy_layout("A", "b"); s = first_scene(); info = plant_missing(d, "main", s)
    return d, f"A/main: the replay row of chain item {info[1]} (largest found item) of plate {s} (n_chain {info[2]}) deleted; manifest rows 1320 -> 1319 (the collector's count of the rows it wrote); tv.sha256 rewritten", \
        "3.7 last sentences: 'on a plate with fewer replay rows than kept items, a kept item without a replay row takes the fallback, and the plate counts as failed': ONE item on the fallback (every kept item falls back only on a plate whose total fails or that has MORE replay rows than kept chain items); k = 1: root PASSES, no words; the kept items stay the chain's 1320", \
        [ok_v("main.s1.verdict", "pass"), ok_eq("main.s1.failed_plates", 1), ok_eq("main.s1.fallback_items", 1), ok_eq("main.n.kept_items", 1320), ok_eq("test.words.main", ""), ok_dec("FROZEN-2")], SHOW + ["main.n.kept_items"]

def cA_c():
    ids = ctrl_changed_ids(); avoid = {i.split("/")[0] for i in ids}
    s = first_scene(avoid=avoid); d = copy_layout("A", "c"); info = plant_crash(d, "main", s)
    L0 = load_root(LA, "main"); it0 = L0["it"]; it0 = it0[it0.arm == "FROZEN1"]; nf0 = int((it0.found == "1").sum())
    return d, f"A/main: plate {s} crashed: its {info[1]} scored items ({info[2]} found) missed in every arm (found 0, V_hat 0, APE 100, signed -100), scene status 'error', tot_v_ape 100, run file and replay rows removed, published estimates recomputed, rows.sha256 and tv.sha256 rewritten", \
        f"8.4: a crash row: every scored item of the scene is missed (APE 100) in every arm; the plate stays in the denominator (285 plates, {len(it0)} scored items), found items {nf0} - {info[2]} = {nf0 - info[2]}; it is no failed plate of stage 1: root PASSES; every label is computed", \
        [ok_eq("main.n.crash_plates", 1), ok_eq("main.n.plates", 285), ok_eq("main.n.scored_items", len(it0)), ok_eq("main.n.found_items", nf0 - info[2]), ok_v("main.s1.verdict", "pass"), ok_eq("main.s1.failed_plates", 0),
         E("H1 is computed", lambda s: lclass(s.g("test.H1.label")) not in ("NOT TESTED", "absent"))], SHOW + ["main.n.crash_plates", "main.n.found_items", "main.n.scored_items", "main.n.plates"]

def cA_d():
    d = copy_layout("A", "d"); s = first_scene(); info = plant_cell_failed(d, "main", s)
    L = load_root(d, "main"); n = int((L["tv"].scene == s).sum())
    return d, f"A/main: the {info[1]} replay rows of the cell of plate {s} get cell_status 'failed' (tv.sha256 rewritten)", \
        "8.4: a replay cell that fails is never a crash row; its items take the fallback of 2.2 (all kept items of the cell) and its plate counts toward the limits of 3.7 (k = 1: root PASSES, no words); the replay is complete (record verifies); no crash plate", \
        [ok_v("main.s1.verdict", "pass"), ok_eq("main.s1.failed_plates", 1), ok_eq("main.s1.fallback_items", n), ok_eq("main.n.crash_plates", 0), ok_eq("test.words.main", ""), ok_dec("FROZEN-2")], SHOW + ["main.n.crash_plates"]

def cA_e():
    ids = ctrl_changed_ids(); sid, gid = ids[0].split("/"); gid = gid.lstrip("g")
    it = load_root(LA, "main")["it"]; it = it[(it.arm == "FROZEN1") & (it.scene == sid) & (it.gid == gid)]; ri = it.row_item.iloc[0]
    nm = "planted dish not in the table"
    d = copy_layout("A", "e"); info = plant_name(d, "main", sid, ri, nm)
    sc0 = {i.split("/")[0] for i in ids}; nsc = len(sc0) - (0 if sum(1 for i in ids if i.startswith(sid + "/")) > 1 else 1)
    return d, f"A/main: item_name of chain item {ri} of plate {sid} (a changed item of the control, true gid {gid}; was '{info[2]}') set to '{nm}' (tv.sha256 rewritten)", \
        f"2.2, 4.1 HA3: a name outside the prior table is counted and listed and is not capped; the item leaves the changed set ({len(ids)} -> {len(ids) - 1} items, {len(sc0)} -> {nsc} scenes); stage 1 compares volumes only: root PASSES, 0 failed plates", \
        [E("name listed, count 1", lambda s: as_dict(s.g("main.s1.names_outside_table")).get(nm) == 1), ok_eq("main.changed.n_items", len(ids) - 1), ok_eq("main.changed.n_scenes", nsc), ok_v("main.s1.verdict", "pass"), ok_eq("main.s1.failed_plates", 0)], \
        SHOW + ["main.s1.names_outside_table", "main.changed.n_items", "main.changed.n_scenes"]

# --- 200-plate root of layout A (n = 200: limits floor(0.02 n) = 4, floor(0.10 n) = 20)
def A200(case):
    sc = A_scenes()
    fm = set(found_items(LA, "main").scene); fv = set(found_items(LA, "v3b_nom").scene)
    sc = [s for s in sc if s in fm and s in fv][:200]
    assert len(sc) == 200
    d = copy_layout("A", case); restrict(d, ["main", "v3b_nom"], sc); return d, sc

def cA_f(k, root="main"):
    def f():
        case = f"f{k}" if root == "main" else f"f{k}_{root}"
        d, sc = A200(case); info = plant_fail(d, root, sc[:k])
        exp = [ok_eq("main.s1.limit_pass", 4), ok_eq("main.s1.limit_proceed", 20)]
        if k <= 20:
            efb = sum(i_["nch"] if i_["new_fails"] else 1 for i_ in info)
            exp.append(ok_eq(f"{root}.s1.fallback_items", efb) if all(i_["base_ok"] for i_ in info) else ok_ge(f"{root}.s1.fallback_items", k))
        if root == "main":
            if k <= 4: exp += [ok_v("main.s1.verdict", "pass"), ok_eq("main.s1.failed_plates", k), ok_eq("test.words.main", ""), ok_l("test.H1.label", "SUPPORTED"), ok_dec("FROZEN-2")]
            elif k <= 20: exp += [ok_v("main.s1.verdict", "fb"), ok_eq("main.s1.failed_plates", k), ok_has("test.words.main", f"with {k} plates on the fallback"), ok_words(k), ok_s13(k), E("H1 computed", lambda s: lclass(s.g("test.H1.label")) not in ("NOT TESTED", "absent"))]
            else: exp += [ok_v("main.s1.verdict", "nt"), ok_eq("main.s1.failed_plates", k), ok_l("test.H1.label", "NOT TESTED"), ok_l("test.HA1.label", "NOT TESTED"), ok_l("test.HA3.label", "NOT TESTED"), ok_dec("not decided")]
            says = {4: "3.7: n = 200: at most floor(0.02 n) = 4 failed plates, median agrees: the root PASSES outright; no words, no S13",
                    5: "3.7: 5 to floor(0.10 n) = 20 failed plates, median agrees: the root PROCEEDS with the fallback; every label, flag and the ship decision from an arithmetic arm of main carries 'with 5 plates on the fallback'; S13 (same analysis without those plates) printed beside; S13 decides nothing",
                    20: "3.7: 20 = floor(0.10 n) failed plates: still PROCEEDS; words 'with 20 plates on the fallback' on every label, flag and the ship decision; S13 beside",
                    21: "3.7, 8.4: more than floor(0.10 n) = 20 failed plates: the arithmetic arms of main are NOT TESTED: H1, HA1 to HA5 and every flag NOT TESTED; 7.4 row 4: 'not decided', FROZEN-1 stays"}[k]
        elif k > 20:
            exp += [ok_v("main.s1.verdict", "pass"), ok_v("v3b_nom.s1.verdict", "nt"), ok_eq("v3b_nom.s1.failed_plates", k), ok_l("test.H1.label", "SUPPORTED"),
                    E("F2 not evaluated or raised for T2(C1), C1 and C2 (counts as raised)", lambda s: all(s.g(f"test.F2.{a}.status") in ("not_evaluated", "raised") for a in ("T2C1", "C1", "C2"))), ok_dec("FROZEN-1")]
            says = "8.4: v3b_nom NOT TESTED (21 > 20 failed plates): flag F2 cannot be evaluated and counts as raised for every arm; 7.4 row 2 (H1 SUPPORTED, a flag not evaluated): the component rule; C1 and C2 each have F2 raised: none admitted: FROZEN-1 ships (not FROZEN-2, although H1 is SUPPORTED)"
        else:
            w = f"with {k} plates on the fallback"
            says = f"3.7: v3b_nom PROCEEDS with the fallback ({k} failed plates of n = 200); every label, flag and ship decision computed from an arithmetic arm of that root carries '{w}': flag 2 (F2) of T2(C1), C1 and C2, and the ship decision, which reads main and v3b_nom (a label that reads several roots names each k; main has none); main PASSES; F2 is evaluated (a root on the fallback is not 'cannot be evaluated')"
            def wf2(s):
                if s.which == "R": return w in str(s.g("v3b_nom.s1.words") or "") or w in str(s.g("test.words.v3b_nom") or "")
                return all(w in str(dget(s.v, "flags", a, "2", "fallback_note") or "") for a in ("T2_C1", "C1", "C2"))
            def wship(s):
                if s.which == "R": return w in str(s.g("test.words.v3b_nom") or "") or w in str(s.g("v3b_nom.s1.words") or "")
                return w in str(dget(s.v, "ship", "fallback_note") or "")
            exp += [ok_v("main.s1.verdict", "pass"), ok_v("v3b_nom.s1.verdict", "fb"), ok_eq("v3b_nom.s1.failed_plates", k), ok_eq("test.words.main", ""), E("F2 of the three arms evaluated", lambda s: all(s.g(f"test.F2.{a}.status") in ("ok", "raised") for a in ("T2C1", "C1", "C2"))),
                    E("the words on flag 2 of every arm", wf2), E("the words on the ship decision (it reads v3b_nom)", wship)]
        return d, f"A restricted to 200 plates (scene_list + restrict in both roots files, published medians recomputed from the 200 plates), then {k} plates of {root} with v_stock of their largest found item x (1 + 1e-5) (plates {sc[0]} to {sc[k - 1]})", says, exp, \
            SHOW + (["v3b_nom.s1.verdict", "v3b_nom.s1.failed_plates", "test.F2.T2C1.status", "test.ship.blocked_by"] if root != "main" else ["main.s1.limit_proceed"])
    return f

# --- layout B, rep2 beyond its upper limit
def cB_g():
    d = copy_layout("B", "g"); sc = clean_scenes(LB, "rep2"); fr = set(found_items(LB, "rep2").scene); sc = [s for s in sc if s in fr]
    n = len(set(rd(LB / "base" / "rep2" / "score" / "rows_scenes.csv").query("arm == 'FROZEN1'").scene) & set(Path(LB / "scenes_3valid.txt").read_text().split()))
    k = n // 10 + 1; info = plant_fail(d, "rep2", sc[:k], LB)
    return d, f"B: {k} plates of rep2 (n = {n}: floor(0.02 n) = {n // 50}, floor(0.10 n) = {n // 10}) with v_stock of their largest found item x (1 + 1e-5) (plates {sc[0]} to {sc[k - 1]})", \
        "8.4, 3.7: rep2 has more than floor(0.10 n) failed plates: HA5, D6 and D6t for T2(C1) NOT TESTED; HA5 enters its Holm family with p = 1 (the family stays five); three captures are not recommended for FROZEN-2 (on B, FROZEN-1 ships, because F2 cannot be evaluated without a v3b root: the recommendation then rests on R6 and D6t(R0) and equals the control's, False; the FROZEN-2 branch is exercised by the function-level cases of k); main and rep3 PASS; R6 (chain rows only) is still computed", \
        [ok_v("rep2.s1.verdict", "nt"), ok_eq("rep2.s1.failed_plates", k), ok_v("main.s1.verdict", "pass"), ok_v("rep3.s1.verdict", "pass"), ok_l("test.HA5.label", "NOT TESTED"), ok_eq("test.HA5.p_raw", 1.0), ok_eq("test.HA5.p_adj", 1.0),
         ok_eq("test.capture.recommended", False), E("R6 computed", lambda s: lclass(s.g("test.R6.label")) not in ("NOT TESTED", "absent"))], \
        SHOW + ["rep2.s1.verdict", "rep2.s1.failed_plates", "rep2.s1.limit_proceed", "test.HA5.p_raw", "test.HA5.p_adj", "test.R6.label"]

def cB_gk(k, case):
    def f():
        d = copy_layout("B", case); sc = clean_scenes(LB, "rep2"); fr = set(found_items(LB, "rep2").scene); sc = [s for s in sc if s in fr]
        n = len(set(rd(LB / "base" / "rep2" / "score" / "rows_scenes.csv").query("arm == 'FROZEN1'").scene) & set(Path(LB / "scenes_3valid.txt").read_text().split()))
        info = plant_fail(d, "rep2", sc[:k], LB); w = f"with {k} plates on the fallback"; lo, hi = n // 50, n // 10
        def wha5(s):
            if s.which == "R": return any(w in str(s.g(nm) or "") for nm in ("rep2.s1.words", "test.words.rep2"))
            return w in str(dget(s.v, "hypotheses", "HA5", "fallback_note") or "")
        exp = [ok_v("main.s1.verdict", "pass"), ok_v("rep3.s1.verdict", "pass"), ok_eq("rep2.s1.limit_pass", lo), ok_eq("rep2.s1.limit_proceed", hi), ok_v("rep2.s1.verdict", "fb" if k > lo else "pass"), ok_eq("rep2.s1.failed_plates", k)]
        if k > lo: exp += [E("HA5 is computed (not NOT TESTED)", lambda s: lclass(s.g("test.HA5.label")) not in ("NOT TESTED", "absent")), E(f"the words '{w}' on HA5 (it reads rep2)", wha5)]
        says = (f"3.7: rep2 (n = {n}: limits {lo} and {hi}): {k} failed plates in ({lo}, {hi}] with an agreeing median: PROCEEDS with the fallback; every label computed from an arithmetic arm of rep2 (HA5, D6, D6t for T2(C1)) carries '{w}' (HA5 reads main, rep2 and rep3 and names each k: only rep2 has k > 0); S13 beside" if k > lo else
                f"3.7: rep2 (n = {n}): {k} failed plate <= floor(0.02 n) = {lo}: passes outright: no words")
        return d, f"B: {k} plate(s) of rep2 (n = {n}) with v_stock of their largest found item x (1 + 1e-5) (plates {sc[0]} to {sc[k - 1]})", says, exp, SHOW + ["rep2.s1.verdict", "rep2.s1.failed_plates", "rep2.s1.words", "test.HA5.p_raw", "test.R6.label"]
    return f

# --- the median of R0 off by 1e-8 / 5e-10 with no failed plate
def cA_h(delta, case):
    def f():
        d = copy_layout("A", case); new = refresh_summary(d, "main", None, delta)
        bad = abs(delta) > 1e-9
        return d, f"A/main: summary.json absolute.FROZEN1.median_ape first value + {delta:g} (no row changed; no failed plate)", \
            ("3.7, 8.4: the median of R0 recomputed from the joined rows differs from the published one by more than 1e-9 percentage point: the root fails stage 1 although no plate fails: arithmetic arms NOT TESTED: H1, HA1 to HA5 and every flag NOT TESTED; 7.4 row 4: 'not decided'" if bad else
             "3.7: a difference of 5e-10 is within 1e-9 percentage point: the root PASSES (control for the boundary)"), \
            ([ok_v("main.s1.verdict", "nt"), ok_eq("main.s1.failed_plates", 0), ok_l("test.H1.label", "NOT TESTED"), ok_l("test.HA1.label", "NOT TESTED"), ok_dec("not decided"), E("median diff about 1e-8", lambda s: s.g("main.s1.median_r0_absdiff") is not None and abs(s.g("main.s1.median_r0_absdiff") - delta) < 1e-9)] if bad else
             [ok_v("main.s1.verdict", "pass"), ok_eq("main.s1.failed_plates", 0), ok_l("test.H1.label", "SUPPORTED"), ok_dec("FROZEN-2")]), \
            SHOW + ["main.s1.median_r0_absdiff", "v3b_nom.s1.verdict"]
    return f

# --- changed items: restriction of A to the plates without a changed found item of the control, then 20 / 19 planted
def cA_ij(n_items, case, nsc=7, per=3):
    def f():
        ids = ctrl_changed_ids(); chs = {i.split("/")[0] for i in ids}
        sc = [s for s in A_scenes() if s not in chs]
        fm = found_items(LA, "main"); fm = fm[fm.scene.isin(sc)]
        cnt = fm.groupby("scene").size(); sel = [s for s in sorted(cnt.index) if cnt[s] >= per][:nsc]
        pt = pd.read_csv(WT / PRIOR, dtype=str, keep_default_na=False); s2 = pt[pt.in_S.str.lower() == "true"]; nm = s2.iloc[0]["name"]
        picks = []
        for i, s in enumerate(sel):
            take = per if i < nsc - 1 else n_items - per * (nsc - 1)
            picks += [(s, ri) for ri in fm[fm.scene == s].row_item.iloc[:take]]
        assert len(picks) == n_items, len(picks)
        d = copy_layout("A", case); restrict(d, ["main", "v3b_nom"], sc); plant_changed(d, "main", picks, nm)
        if n_items >= 40:
            says = "7.4 row 2 (H1 SUPPORTED; a flag of T2(C1) raised and HA3 REVERSED): the component rule: C1 / C2 admitted iff HA1 / HA2 SUPPORTED and no flag F1 to F4 of that arm (the cap is never added to an arm); the admitted arm with the lower median strict item error ships (tie C1); blocked_by names flag 5 and HA3 REVERSED (HA3: 40 changed found items from 10 scenes: tested; every changed item is made worse)"
            exp = [ok_eq("main.changed.n_items", 40), ok_eq("main.changed.n_scenes", 10), ok_l("test.H1.label", "SUPPORTED"), ok_l("test.HA3.label", "REVERSED"), ok_eq("main.flag5.T2C1.applies", True), ok_eq("main.flag5.T2C1.raised", True),
                   E("ship is a component or FROZEN-1, not FROZEN-2", lambda s: dec(s.g("test.ship.decision")) in ("C1", "C2", "FROZEN-1"))]
        elif n_items >= 20:
            says = "4.1 HA3: needs at least 20 changed found items from at least 8 scenes: 7 scenes: NOT TESTED (enters Holm with p = 1, the family stays five); 7.3 flag 5: at least 20 changed found items (no scene minimum): applies; raised iff for more than 25 % of them the error under T2(C1) exceeds that without the cap by more than 10 points; 7.4: a raised flag blocks FROZEN-2 (component rule)"
            exp = [ok_eq("main.changed.n_items", 20), ok_eq("main.changed.n_scenes", 7), ok_l("test.HA3.label", "NOT TESTED"), ok_eq("test.HA3.p_raw", 1.0), ok_eq("main.flag5.T2C1.n_changed", 20), ok_eq("main.flag5.T2C1.applies", True), ok_raised(),
                   E("ship: FROZEN-2 iff flag 5 not raised", lambda s: (dec(s.g("test.ship.decision")) == "FROZEN-2") == (s.g("main.flag5.T2C1.raised") is False))]
        else:
            says = "4.1 HA3: fewer than 20 changed found items (and 7 scenes): NOT TESTED (p = 1 in Holm); 7.3 flag 5: with fewer than 20 changed found items it does not apply and is not raised (not the 'cannot be evaluated' case); 7.4 row 1: FROZEN-2 ships (HA3 NOT TESTED counts as not REVERSED)"
            exp = [ok_eq("main.changed.n_items", 19), ok_eq("main.changed.n_scenes", 7), ok_l("test.HA3.label", "NOT TESTED"), ok_eq("test.HA3.p_raw", 1.0), ok_eq("main.flag5.T2C1.applies", False), ok_eq("main.flag5.T2C1.raised", False), ok_dec("FROZEN-2")]
        return d, f"A restricted to the {len(sc)} plates without a changed found item (the control's 54 items in 47 plates removed), then in {len(set(s for s, _ in picks))} plates {n_items} items of main renamed '{nm}' with footprint_cm2 1.0 and height_med_mm 1.0 (the cap binds: A t / 10 < the blend); plates {', '.join(sel)}", says, exp, \
            SHOW + ["main.changed.n_items", "main.changed.n_scenes", "main.flag5.T2C1.n_changed", "main.flag5.T2C1.share_worse", "main.flag5.T2C1.applies", "main.flag5.T2C1.raised", "test.HA3.p_raw"]
    return f

def cA_k(step, case):
    def f():
        fi = found_items(LA, "main"); sel = fi.iloc[::step]
        pt = pd.read_csv(WT / PRIOR, dtype=str, keep_default_na=False); nm = pt[pt.in_S.str.lower() == "true"].iloc[0]["name"]
        picks = list(zip(sel.scene, sel.row_item)); d = copy_layout("A", case); plant_changed(d, "main", picks, nm)
        if step >= 10:
            says = "7.4 row 2 (H1 SUPPORTED; a flag of T2(C1) raised and HA3 REVERSED): the component rule: C1 / C2 admitted iff HA1 / HA2 SUPPORTED and no flag F1 to F4 of that arm (the cap is never added to an arm): the arm with the lower median strict item error ships (tie C1); blocked_by names flag 5 and HA3 REVERSED"
            exp = [ok_l("test.H1.label", "SUPPORTED"), ok_l("test.HA3.label", "REVERSED"), ok_eq("main.flag5.T2C1.applies", True), ok_eq("main.flag5.T2C1.raised", True), E("ship is a component or FROZEN-1, not FROZEN-2", lambda s: dec(s.g("test.ship.decision")) in ("C1", "C2", "FROZEN-1"))]
        else:
            says = "7.4 row 3 (H1 NOT SUPPORTED or INCONCLUSIVE): the component rule (T2(C1) is worse than R0 in the median; C1 and C2, which have no cap, keep their labels and flags); blocked_by names H1"
            exp = [E("H1 is NOT SUPPORTED or INCONCLUSIVE", lambda s: lclass(s.g("test.H1.label")) in ("NOT SUPPORTED", "INCONCLUSIVE")), E("ship is a component or FROZEN-1, not FROZEN-2", lambda s: dec(s.g("test.ship.decision")) in ("C1", "C2", "FROZEN-1"))]
        return d, f"A/main (all 285 plates): every {step}th found item (sorted by plate, volume: {len(picks)} items in {len(set(sel.scene))} plates) renamed '{nm}' with footprint_cm2 1.0 and height_med_mm 1.0 (the cap binds and takes the item to about 0.1 to 1 mL: made-up volumes that make the cap harmful)", says, exp, \
            SHOW + ["main.changed.n_items", "main.flag5.T2C1.share_worse", "main.flag5.T2C1.raised", "test.HA1.label", "test.HA2.label", "test.ship.blocked_by", "test.H1.point", "test.H1.hi"]
    return f

CASES = {"control_A": cA, "control_B": cB, "a": cA_a, "b": cA_b, "c": cA_c, "d": cA_d, "e": cA_e,
         "f4": cA_f(4), "f5": cA_f(5), "f20": cA_f(20), "f21": cA_f(21), "f21_v3b_nom": cA_f(21, "v3b_nom"),
         "g": cB_g, "g1": cB_gk(1, "g1"), "g2": cB_gk(2, "g2"), "g9": cB_gk(9, "g9"), "f5_v3b_nom": cA_f(5, "v3b_nom"), "h": cA_h(1e-8, "h"), "h0": cA_h(5e-10, "h0"), "i": cA_ij(20, "i"), "j": cA_ij(19, "j"), "k2": cA_ij(40, "k2", 10, 4), "k3": cA_k(2, "k3")}


# ------------------------------------------------------------------ run one case and print ONE line
def run_case(name):
    t0 = time.time(); info = prog_info(); T = prog_tree(info)
    d, planted, says, exp, show = CASES[name]()
    rcs = {**run_programs(d, T), **run_compare(d, T)}
    v = jl(d / "out_arms/stage2/summary_view.json") or {}; cmp_ = jl(d / "cmp.json") or {}
    rows = {r["name"]: r for r in cmp_.get("rows", [])}
    S, R = Side("S", v, rows), Side("R", v, rows)
    exp = list(exp) + [E("ship decision follows 7.4 from the program's own labels, flags and medians (oracle)", lambda s: dec(s.g("test.ship.decision")) == oracle_ship(s))]
    res = {"case": name, "planted": planted, "text_says": says, "programs": info, "size": f"B={BOOT}, seeds={SEEDS}, family B={BFAM}, s16={S16}", "rc": rcs, "secs": round(time.time() - t0, 1),
           "S": {n: S.g(n) for n in show}, "R": {n: R.g(n) for n in show}, "counts": cmp_.get("counts"), "right": {}, "diffs": []}
    for lab, side in (("S", S), ("R", R)):
        bad = []
        for desc, fn in exp:
            try: okk = bool(fn(side))
            except Exception: okk = False
            if not okk: bad.append(desc)
        res["right"][lab] = bad
    for n, r in rows.items():
        if r.get("status") not in ("equal", "unmapped"): res["diffs"].append({"name": n, "status": r.get("status"), "scorer": r.get("scorer"), "mine": r.get("mine")})
    res["words_S"] = [(p, x) for p, x in walk(v) if isinstance(x, str) and "on the fallback" in x][:12]
    res["words_R"] = [(n, r["mine"]) for n, r in rows.items() if isinstance(r.get("mine"), str) and "on the fallback" in r["mine"]][:12]
    res["s13_S"] = {p: x for p, x in walk(dget(v, "sensitivity", default={}) or {}) if "S13" in p}
    res["s13_S"] = dict(list(res["s13_S"].items())[:40])
    res["s13_R"] = {n: r["mine"] for n, r in rows.items() if ".S13" in n and not str(n).startswith("v3b")}
    res["s13_R"] = dict(list(res["s13_R"].items())[:40])
    res["ship_S"] = dget(v, "ship"); res["ship_R"] = {n: r["mine"] for n, r in rows.items() if n.startswith("test.ship") or n.startswith("test.capture")}
    res["rows_cmp"] = {r: json.dumps(jl(d / f"cmprows_{r}.json"))[:420] for r in (jl(d / "roots_arms.json") or {}) if (d / f"cmprows_{r}.json").is_file()}
    res["exp"] = [d_ for d_, _ in exp]; res["oracle_ship"] = {"S": oracle_ship(S), "R": oracle_ship(R)}
    res["s13_cmp"] = [(n, r["status"], r.get("scorer"), r.get("mine")) for n, r in rows.items() if ".S13." in n and r.get("path")]
    for st in ("identity", "score", "rec", "view", "map", "cmp"):
        if rcs.get(st, (0,))[0] not in (0, None): res.setdefault("tails", {})[st] = "".join(open(d / f"log_{ {'identity': 'identity', 'score': 'score', 'rec': 'rec', 'view': 'view', 'map': 'map', 'cmp': 'cmp'}[st] }.txt").readlines()[-3:])[-400:]
    (d / "result.json").write_text(json.dumps(res, indent=1, default=str))
    n_diff = len(res["diffs"]); cn = res["counts"] or {}
    line = (f"[{name}] {planted[:110]} || S: " + " ".join(f"{n.split('.', 1)[-1]}={fmt(res['S'][n])}" for n in show[:9]) + " || R: " + " ".join(f"{n.split('.', 1)[-1]}={fmt(res['R'][n])}" for n in show[:9]) +
            f" || compare: equal {cn.get('equal')} different {cn.get('different')} missing {cn.get('missing_in_scorer')} (non-equal listed {n_diff}) || right: S {'yes' if not res['right']['S'] else 'NO ' + str(res['right']['S'])} R {'yes' if not res['right']['R'] else 'NO ' + str(res['right']['R'])}"
            f" || rc {rcs} || arms {info[ARMS_F]['commit']} rec {info[REC_F]['commit']} {res['secs']}s")
    print(line, flush=True)
    return res


def table():
    for p in sorted(PL.glob("*/result.json")):
        r = json.loads(p.read_text())
        print(f"| {r['case']} | {r['planted']} | {r['text_says']} | {r['right']} |")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["table"]: table(); sys.exit(0)
    for a in (list(CASES) if args == ["all"] else args):
        try: run_case(a)
        except SystemExit as e: print(f"[{a}] STOP {e}", flush=True)
        except Exception: print(f"[{a}] DRIVER ERROR\n{traceback.format_exc()[-1500:]}", flush=True)
