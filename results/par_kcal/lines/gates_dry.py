"""K10a: the eight gates of the dry stage of `par_kcal_lines` (brief K10a and K10a2), on the 243 pool objects this track may read.  Written to results/par_kcal/lines/gates_dry.json
(deterministic: sorted keys, no clock).  NOTHING of the 102 held-out objects is read: the only pool reads are `pack --dry` (allow-list = the 243 ids of the frozen residual file, the 102 ids
forbidden) and one replica check of the same 243 ids; `pack --real` is never called with real paths (gate 7 uses temporary paths only).

Run (venv, from anywhere):  bash /home/nate/data/foodseg_par/kcal/run_py.sh script results/par_kcal/lines/gates_dry.py [--scratch DIR] [--out PATH]
It starts the command itself under BOTH interpreters of this machine through the project's wrappers:
  venv    /home/nate/data/foodseg_par/kcal/run_py.sh   python 3.10, numpy 1.26.4, the package open3d installed
  system  /home/nate/data/foodseg_par/recon/run_rc.sh  python 3.10, numpy 2.2.6, no open3d (the command installs its stand-in)
and, for gate 8, under the venv with PAR_KCAL_LINES_FORCE_PLACEHOLDER=1.  At most one child process runs at a time.

Gates (scaled difference = |a - b| / max(1, |a|, |b|)):
  1  lines v2 and v1 on the names and volumes of the 243 objects equal the frozen batch command (par_kcal_v2 price-csv --version 2 and 1) in mass and kcal E0, within 1e-9
  2  line loo with the dry pack (true name, volume of the residual file, own object id) reproduces the leave-one-out residuals of results/par_kcal/v2/resid_true_volume.csv
     (mass: column r_mass_seen_dsh; kcal E0: column r_kcal_e0_seen_dsh) within 1e-9; the dry pack's full table equals results/par_kcal/v2/table.json within 1e-12
  3  loo with empty object ids equals pricing with the full table (line v2); an unknown id exits with status 2 and writes nothing
  4  byte-identical priced.csv under the two interpreters for the three lines on the 243 objects and on the self-test input
  5  a second run gives the same bytes; the dry pack built twice (two processes) has the same sha256
  6  the ledger of the allow-list reader after `pack --dry` holds exactly the 243 ids and none of the 102
  7  `pack --real` refuses without GO.txt (temporary paths only; the pool is never opened; the real GO.txt does not exist)
  8  under the venv, the three lines on the 243 objects and the self-test input give the same bytes with the stand-in for open3d forced as without it
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from eval import par_kcal_lines as L
from eval import par_kcal_v2 as V

WT = L.ROOT
VENV = ["bash", "/home/nate/data/foodseg_par/kcal/run_py.sh"]
SYSTEM = ["bash", "/home/nate/data/foodseg_par/recon/run_rc.sh"]
CMD = "pipeline/eval/par_kcal_lines.py"
LINES_REL = "results/par_kcal/lines"
PACK_REL = f"{LINES_REL}/pack_dry_243.json"
FORCE = {L.FORCE_PLACEHOLDER_ENV: "1"}


def sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(interp, args, env=None, mode="script", cmd=CMD):
    e = dict(os.environ)
    e.update(env or {})
    r = subprocess.run(interp + [mode, str(cmd)] + [str(a) for a in args], capture_output=True, text=True, env=e, cwd=str(WT))
    return r.returncode, r.stdout, r.stderr


DEPLOY_PATHS = ["pipeline", "results/par_kcal/frozen", "results/par_kcal/inputs", "results/par_kcal/v2", "results/par_kcal/lines", "results/par_kcal/scripts/k4_indep.py",
                "results/poolwide/v2/pool_v2_index.jsonl", "results/poolwide/v2/SPLIT_v2.json", "scripts/par_kcal_heldout.sh", "data/density", "data/fndds", "data/nutrition_local.csv"]


def make_deploy(dest: Path) -> None:
    """The files of README section 4 copied (not checked out) into `dest`: no .git, no results of other stages; data/fndds and data/nutrition_local.csv are symlinks here and are copied by value."""
    shutil.rmtree(dest, ignore_errors=True)
    for rel in DEPLOY_PATHS:
        src, dst = WT / rel, dest / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, symlinks=False, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy(src, dst)


def env_line(stderr: str) -> str:
    for ln in stderr.splitlines():
        if ln.startswith("par_kcal_lines: python"):
            return ln
    return ""


def num(x):
    return None if x in ("", None) else float(x)


def scaled(a, b) -> float:
    return abs(a - b) / max(1.0, abs(a), abs(b))


def read(path):
    return L._read_csv(path)[1]


def price_args(line, inp, out, pack, aliases):
    a = ["price", "--line", line, "--in", inp, "--out", out]
    if aliases and line in ("v2", "loo"):
        a += ["--aliases", aliases]
    if line == "loo":
        a += ["--pack", pack]
    return a


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch", default="/home/nate/data/foodseg_par/kcal/k10a/gates")
    ap.add_argument("--out", default=str(WT / LINES_REL / "gates_dry.json"))
    a = ap.parse_args(argv)
    sc = Path(a.scratch)
    sc.mkdir(parents=True, exist_ok=True)
    G = {}
    pack_path = WT / PACK_REL
    aliases = WT / LINES_REL / "selftest_aliases.csv"
    selftest = WT / LINES_REL / "selftest_in.csv"

    # ---- inputs: the 243 objects of the frozen residual file (true name, volume as written there, own object id)
    resid = read(V.V2_RESID_CSV)
    assert len(resid) == 243
    items243 = sc / "items243.csv"
    with open(items243, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(L.IN_COLS)
        for r in resid:
            w.writerow([r["id"], r["name"], r["volume_ml"], r["id"]])
    items243_noid = sc / "items243_noid.csv"
    with open(items243_noid, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(L.IN_COLS)
        for r in resid:
            w.writerow([r["id"], r["name"], r["volume_ml"], ""])
    inputs = {"items243": items243, "selftest": selftest}

    # ---- the dry pack: built by the command (venv) into the committed place, and a second time (a second process) into scratch
    rc1, so1, se1 = run(VENV, ["pack", "--dry", "--out", WT / PACK_REL])
    assert rc1 == 0, se1[-1500:]
    rc2, so2, se2 = run(VENV, ["pack", "--dry", "--out", sc / "pack_dry_second.json"])
    assert rc2 == 0, se2[-1500:]
    rc3, so3, se3 = run(SYSTEM, ["pack", "--dry", "--out", sc / "pack_dry_system.json"])
    assert rc3 == 0, se3[-1500:]
    pack_sha = sha(pack_path)
    pack = L.load_pack(pack_path)

    # ---- the price runs: venv (A), system (B), venv again (C), venv with the stand-in forced (D)
    matrix = {}
    for tag, interp, env in (("A_venv", VENV, None), ("B_system", SYSTEM, None), ("C_venv_again", VENV, None), ("D_venv_forced", VENV, FORCE)):
        for iname, inp in inputs.items():
            for line in L.LINES:
                out = sc / f"{tag}_{line}_{iname}.csv"
                rc, so, se = run(interp, price_args(line, inp, out, pack_path, aliases if iname == "selftest" else None), env)
                assert rc == 0, f"{tag} {line} {iname}: {se[-1500:]}"
                matrix[(tag, line, iname)] = {"sha256": sha(out), "path": out, "env": env_line(se)}

    # ---- gate 1: v2 and v1 against the frozen batch command
    g1 = {"tolerance": 1e-9, "versions": {}}
    ok1 = True
    for ver, line in ((2, "v2"), (1, "v1")):
        bout = sc / f"batch_v{ver}.csv"
        r = subprocess.run(VENV + ["mod", "par_kcal_v2", "price-csv", "--version", str(ver), "--in", str(items243), "--out", str(bout)], capture_output=True, text=True, cwd=str(WT))
        assert r.returncode == 0, r.stderr[-1500:]
        batch, mine = read(bout), read(matrix[("A_venv", line, "items243")]["path"])
        hw = json.loads((V.V2_HALFWIDTHS_JSON if ver == 2 else L.H.HALFWIDTHS_JSON).read_text())
        worst = {"mass": 0.0, "kcal_e0": 0.0, "kcal_range": 0.0}
        n = bad_rule = 0
        for b, m in zip(batch, mine):
            assert b["row_id"] == m["row_id"]
            for key, bcol, mcol in (("mass", "mass_g", "mass_g"), ("kcal_e0", "kcal_e0", "kcal")):
                x, y = num(b[bcol]), num(m[mcol])
                if (x is None) != (y is None):
                    worst[key] = math.inf
                elif x is not None:
                    worst[key] = max(worst[key], scaled(x, y))
            # the kcal range recomputed from the frozen half-widths and the batch's own density source (independent of the command's code path)
            kc = num(b["kcal_e0"])
            if kc is not None:
                h = hw["half_widths"][f"kcal_e0|{b['density_source']}"]["h"]
                worst["kcal_range"] = max(worst["kcal_range"], scaled(kc * math.exp(-h), num(m["kcal_lo"])), scaled(kc * math.exp(h), num(m["kcal_hi"])))
            rule = m["rule"]
            is_row = b["density_source"] == "row"
            if is_row != rule.startswith("row:") or (is_row and (f"|step:{b['resolve_step'] or 'a'}|n:{b['row_n']}" not in rule)):
                bad_rule += 1
            n += 1
        okv = all(v <= 1e-9 for v in worst.values()) and bad_rule == 0
        ok1 = ok1 and okv
        g1["versions"][line] = {"rows": n, "largest_scaled_difference": worst, "rule_disagreements_with_batch_columns": bad_rule, "pass": okv, "batch_output_sha256": sha(bout)}
    g1["pass"] = ok1
    G["gate_1_equals_frozen_batch_command"] = g1

    # ---- gate 2: loo reproduces the frozen leave-one-out residuals; the dry pack's full table equals the frozen table
    loo = read(matrix[("A_venv", "loo", "items243")]["path"])
    worst_m = worst_k = 0.0
    n_m = n_k = mism = src_bad = 0
    for r, m in zip(resid, loo):
        assert r["id"] == m["row_id"]
        mt = num(r["mass_true_g"])
        pred_m, pred_k = num(m["mass_g"]), num(m["kcal"])
        for col, pred, true in (("r_mass_seen_dsh", pred_m, mt), ("r_kcal_e0_seen_dsh", pred_k, num(r["kcal_true"]))):
            want = num(r[col])
            have = None if (pred is None or true is None or pred <= 0 or true <= 0) else math.log(pred / true)
            if (want is None) != (have is None):
                mism += 1
            elif want is not None:
                d = scaled(have, want)
                if col == "r_mass_seen_dsh":
                    worst_m, n_m = max(worst_m, d), n_m + 1
                else:
                    worst_k, n_k = max(worst_k, d), n_k + 1
        is_row = m["rule"].startswith("row:")
        if (r["seen_source"] == "row") != is_row or (is_row and f"|n:{r['seen_row_n']}|" not in m["rule"]):
            src_bad += 1
    frozen_table = json.loads(V.V2_TABLE_JSON.read_text())
    full = pack.data["full"]
    keys_equal = set(full["rows"]) == set(frozen_table["rows"])
    worst_t = 0.0
    for k, row in frozen_table["rows"].items():
        for f, v in row.items():
            pv = full["rows"][k][f]
            if isinstance(v, str):
                if pv != v:
                    worst_t = math.inf
            else:
                worst_t = max(worst_t, scaled(float(pv), float(v)))
    for f in ("t2", "s2"):
        worst_t = max(worst_t, scaled(full[f], frozen_table[f]))
    exact = full["rows"] == frozen_table["rows"] and full["t2"] == frozen_table["t2"] and full["s2"] == frozen_table["s2"]
    G["gate_2_loo_reproduces_frozen_residuals_and_table"] = {
        "residual_file": "results/par_kcal/v2/resid_true_volume.csv", "tolerance_residuals": 1e-9, "tolerance_table": 1e-12,
        "mass": {"compared": n_m, "largest_scaled_difference": worst_m}, "kcal_e0": {"compared": n_k, "largest_scaled_difference": worst_k},
        "presence_mismatches": mism, "row_source_or_n_mismatches": src_bad, "full_table": {"same_row_keys": keys_equal, "largest_scaled_difference": worst_t, "bitwise_equal": exact},
        "pass": bool(worst_m <= 1e-9 and worst_k <= 1e-9 and mism == 0 and src_bad == 0 and keys_equal and worst_t <= 1e-12)}

    # ---- gate 3: empty object id = the full table; an unknown id exits 2
    out_noid = sc / "loo_noid.csv"
    rc, so, se = run(VENV, price_args("loo", items243_noid, out_noid, pack_path, None))
    assert rc == 0, se[-1500:]
    out_v2 = sc / "v2_noid.csv"
    rc, so, se = run(VENV, price_args("v2", items243_noid, out_v2, pack_path, None))
    assert rc == 0, se[-1500:]
    a_rows, b_rows = read(out_noid), read(out_v2)
    diffs = 0
    worst3 = 0.0
    for x, y in zip(a_rows, b_rows):
        for c in ("mass_g", "kcal", "kcal_lo", "kcal_hi"):
            p, q = num(x[c]), num(y[c])
            if (p is None) != (q is None):
                diffs += 1
            elif p is not None:
                worst3 = max(worst3, scaled(p, q))
        if x["rule"] != y["rule"] + "|table:full":
            diffs += 1
    unk = sc / "items_unknown.csv"
    unk.write_text("row_id,name,volume_ml,object_id\nu1,apple,100,metafood3d_Apple_apple_2\nu2,apple,100,no_such_object_xyz\n")
    unk_out = sc / "unknown_out.csv"
    if unk_out.exists():
        unk_out.unlink()
    rc_u, so_u, se_u = run(VENV, price_args("loo", unk, unk_out, pack_path, None))
    nocol = sc / "items_nocol.csv"
    nocol.write_text("row_id,name,volume_ml\nu1,apple,100\n")
    nocol_out = sc / "nocol_out.csv"
    if nocol_out.exists():
        nocol_out.unlink()
    rc_n, so_n, se_n = run(VENV, price_args("loo", nocol, nocol_out, pack_path, None))
    G["gate_3_empty_id_equals_full_table_and_unknown_id_refused"] = {
        "empty_id_rows": len(a_rows), "rows_differing_from_line_v2": diffs, "largest_scaled_difference": worst3,
        "unknown_id": {"exit_status": rc_u, "names_the_id": "no_such_object_xyz" in se_u, "output_written": unk_out.exists()},
        "missing_object_id_column": {"exit_status": rc_n, "output_written": nocol_out.exists()},
        "pass": bool(diffs == 0 and worst3 == 0.0 and rc_u == 2 and "no_such_object_xyz" in se_u and not unk_out.exists() and rc_n == 2 and not nocol_out.exists())}

    # ---- gate 4: two interpreters, byte-identical
    cells4 = {f"{line}/{iname}": {"venv": matrix[("A_venv", line, iname)]["sha256"], "system": matrix[("B_system", line, iname)]["sha256"]} for iname in inputs for line in L.LINES}
    for v in cells4.values():
        v["equal"] = v["venv"] == v["system"]
    e_venv = sorted({m["env"] for k, m in matrix.items() if k[0] == "A_venv"})
    e_sys = sorted({m["env"] for k, m in matrix.items() if k[0] == "B_system"})
    G["gate_4_two_interpreters_byte_identical"] = {"environments": {"venv": e_venv, "system": e_sys}, "cells": cells4, "pass": bool(all(v["equal"] for v in cells4.values()) and len(cells4) == 6)}

    # ---- gate 5: second run, dry pack twice
    cells5 = {f"{line}/{iname}": matrix[("A_venv", line, iname)]["sha256"] == matrix[("C_venv_again", line, iname)]["sha256"] for iname in inputs for line in L.LINES}
    p2, p3 = sha(sc / "pack_dry_second.json"), sha(sc / "pack_dry_system.json")
    G["gate_5_second_run_same_bytes"] = {"outputs_equal": cells5, "dry_pack_sha256": pack_sha, "dry_pack_second_process_sha256": p2, "dry_pack_equal": pack_sha == p2,
                                          "extra_dry_pack_built_under_the_system_python_sha256": p3, "extra_dry_pack_equal_under_system_python": pack_sha == p3,
                                          "pass": bool(all(cells5.values()) and pack_sha == p2)}

    # ---- gate 6: the ledger of the reader after pack --dry (in this process: the ledger lives in the process that ran the reader)
    ids102 = set(L.read_ids_102(L.Ctx()))
    V.reset_requests()
    rep = L.pack_dry(L.Ctx(), sc / "pack_dry_inprocess.json")
    ledger = set(V.requested_ids())
    allowed = {r["id"] for r in resid}
    inproc_sha = sha(sc / "pack_dry_inprocess.json")
    G["gate_6_ledger_of_the_reader"] = {"ledger_size": len(ledger), "equals_the_243_ids_of_the_residual_file": ledger == allowed, "ids_of_the_102_in_ledger": len(ledger & ids102),
                                        "in_process_pack_sha256_equals_command_pack": inproc_sha == pack_sha,
                                        "pass": bool(len(ledger) == 243 and ledger == allowed and not (ledger & ids102) and inproc_sha == pack_sha)}

    # ---- gate 7: pack --real refuses (temporary paths only)
    real_go_exists = L.GO_TXT.exists()
    refusals = {}
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        missing_pool = td / "no_such_pool.jsonl"                       # never created: any attempt to open the pool would raise FileNotFoundError, not LinesError
        ctx = L.Ctx(pool_path=missing_pool, go_path=td / "GO.txt", run_json_path=td / "run.json", loo_dir=td / "loo")
        cases = {}
        V.reset_requests()
        for label, setup in (("no GO.txt", lambda: None),
                             ("empty GO.txt", lambda: (td / "GO.txt").write_text("")),
                             ("whitespace-only GO.txt", lambda: (td / "GO.txt").write_text(" \n\t \n")),
                             ("GO.txt but no run.json", lambda: (td / "GO.txt").write_text("words of the owner, time\n")),
                             ("run.json with mode dry-run", lambda: (td / "run.json").write_text(json.dumps({"mode": "dry-run"}))),
                             ("run.json with mode real but no loo directory", lambda: (td / "run.json").write_text(json.dumps({"mode": "real"})))):
            setup()
            try:
                L.pack_real(ctx, td / "pack_345.json")
                cases[label] = "NOT REFUSED"
            except L.LinesError as e:
                cases[label] = "refused: " + str(e).replace(str(td), "<tmp>")        # the temporary directory's name is random: not part of the result file
            except Exception as e:  # noqa: BLE001
                cases[label] = f"WRONG ERROR {type(e).__name__}: {str(e).replace(str(td), '<tmp>')}"
        refusals = cases
        wrote = (td / "pack_345.json").exists()
    ok7 = all(v.startswith("refused") for v in refusals.values()) and not wrote and not V.requested_ids() and not real_go_exists
    G["gate_7_pack_real_refuses_without_go"] = {"cases": refusals, "pack_written": wrote, "reader_ledger_after": len(V.requested_ids()), "real_GO_txt_exists": real_go_exists,
                                                "note": "temporary paths only; `pack --real` was never run on the real paths", "pass": bool(ok7)}

    # ---- gate 8: the stand-in forced under the venv gives the same bytes
    cells8 = {f"{line}/{iname}": matrix[("A_venv", line, iname)]["sha256"] == matrix[("D_venv_forced", line, iname)]["sha256"] for iname in inputs for line in L.LINES}
    e_forced = sorted({m["env"] for k, m in matrix.items() if k[0] == "D_venv_forced"})
    forced_on = all("INSTALLED" in e for e in e_forced) and bool(e_forced)
    normal_off = all("not installed" in e for e in e_venv) and bool(e_venv)
    G["gate_8_forced_placeholder_same_bytes"] = {"switch": f"{L.FORCE_PLACEHOLDER_ENV}=1", "environments_forced": e_forced, "stand_in_active_when_forced": forced_on, "stand_in_absent_without_switch_under_venv": normal_off,
                                                  "outputs_equal": cells8, "pass": bool(all(cells8.values()) and forced_on and normal_off and len(cells8) == 6)}

    # ---- extras (not gates of the brief)
    ex = {}
    st_venv = run(VENV, ["self-test", "--pack", PACK_REL])
    st_sys = run(SYSTEM, ["self-test", "--pack", PACK_REL])
    ex["self_test_venv"] = {"exit_status": st_venv[0], "last_line": st_venv[1].strip().splitlines()[-1] if st_venv[1].strip() else ""}
    ex["self_test_system"] = {"exit_status": st_sys[0], "last_line": st_sys[1].strip().splitlines()[-1] if st_sys[1].strip() else ""}
    # a third environment: a plain COPY of the deploy files of README section 4 (no .git) run by the system python in isolated mode (-I: no PYTHONPATH, no user site, so the numpy of the
    # distribution, no pandas, no scipy): the self-test constants and the three lines on the 243 objects must give the same bytes
    dep = sc / "deploy"
    make_deploy(dep)
    dep_pack, dep_cmd = dep / PACK_REL, dep / CMD
    st3 = run(SYSTEM, ["self-test", "--pack", dep_pack], mode="scripti", cmd=dep_cmd)
    third = {"self_test": {"exit_status": st3[0], "last_line": st3[1].strip().splitlines()[-1] if st3[1].strip() else "", "environment": env_line(st3[2])}, "cells": {}}
    for line in L.LINES:
        o3 = sc / f"E_deploy_isolated_{line}_items243.csv"
        rc3, so3, se3 = run(SYSTEM, price_args(line, items243, o3, dep_pack, None), mode="scripti", cmd=dep_cmd)
        third["cells"][f"{line}/items243"] = {"exit_status": rc3, "equal_to_venv": bool(rc3 == 0 and sha(o3) == matrix[("A_venv", line, "items243")]["sha256"]), "environment": env_line(se3)}
    third["pass"] = bool(st3[0] == 0 and all(c["equal_to_venv"] for c in third["cells"].values()))
    ex["third_environment_deploy_copy_isolated_system_python"] = third
    # the replica of the assembly equals the frozen assembly (par_kcal_v2.assemble_union) on the 243 objects
    origin = L.origin_of_allowed(L.Ctx(), sorted(ids102))
    objs_mine, no_truth = L.assemble_objects(origin, L.Ctx())
    dev_ids = [i for i, o in origin.items() if o == "development"]
    union = V.assemble_union(dev_ids, L.H.load_heldout_ids(), allowed_sha=V.ALLOWED_SHA256)
    a_by, b_by = {o["id"]: o for o in objs_mine}, {o["id"]: o for o in union["objects"]}
    same = set(a_by) == set(b_by) and all(a_by[i].keys() == b_by[i].keys() and all(repr(a_by[i][k]) == repr(b_by[i][k]) for k in a_by[i]) for i in a_by)
    ex["assembly_replica_equals_frozen_assemble_union"] = {"objects": len(a_by), "identical": bool(same), "objects_without_truth": len(no_truth), "ledger_after_both": len(V.requested_ids())}
    ex["pack"] = {"bytes": rep["bytes"], "sha256": pack_sha, "tables_proved_equal": rep["proof"]["tables_proved_equal"], "entries_empty": rep["proof"]["entries_empty"],
                  "rows_in_full_table": rep["proof"]["rows_in_full_table"], "rows_changed_total": rep["proof"]["rows_changed_total"], "rows_dropped_total": rep["proof"]["rows_dropped_total"]}
    ex["output_sha256"] = {f"{line}/{iname}": matrix[("A_venv", line, iname)]["sha256"] for iname in inputs for line in L.LINES}
    G["extras"] = ex

    gates = [k for k in G if k.startswith("gate_")]
    out = {"what": "gates of the dry stage of par_kcal_lines (K10a), on the 243 allowed pool objects; no object of the 102 was read; deterministic, no clock",
           "all_gates_pass": bool(all(G[k]["pass"] for k in gates) and ex["assembly_replica_equals_frozen_assemble_union"]["identical"]
                                  and ex["self_test_venv"]["exit_status"] == 0 and ex["self_test_system"]["exit_status"] == 0
                                  and ex["third_environment_deploy_copy_isolated_system_python"]["pass"]), "gates": G}
    Path(a.out).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    for k in gates:
        print(f"{k}: {'pass' if G[k]['pass'] else 'FAIL'}")
    print(f"extras: self-test venv {ex['self_test_venv']['exit_status']}, system {ex['self_test_system']['exit_status']}; replica identical {ex['assembly_replica_equals_frozen_assemble_union']['identical']}; "
          f"third environment (deploy copy, isolated system python) {'pass' if ex['third_environment_deploy_copy_isolated_system_python']['pass'] else 'FAIL'}")
    print(f"all gates pass: {out['all_gates_pass']}; written to {a.out}")
    return 0 if out["all_gates_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
