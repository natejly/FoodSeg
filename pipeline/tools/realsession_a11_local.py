"""realsession_a11_local: records and comparisons of stage 2 of amendment A11 that concern the machine (track MAIN/realsession A11; planner's note of 2026-12-06 15:03 CST in docs/REAL_SESSION_PREREG.md).

  env      record the python environment that runs (versions of python, numpy, scipy, trimesh, open3d and pandas, the sorted package list and its sha256)
             python -m tools.realsession_a11_local env --name NAME --out DIR                        -> DIR/environment_NAME.json, DIR/packages_NAME.txt
  merge    the two local replays of rehearsal (i) (`identity --which sarms` runs in the python that has trimesh, `identity --which f7` in the one that has open3d)
           into the format of the cluster's identity file
             python -m tools.realsession_a11_local merge --sarms F1 --f7 F2 --out F3
  compare  the local values against the cluster's values of rehearsal (i) (the largest difference of every arm, pass mark 0.5 % or 0.2 mL) and, through
           `tools.realsession_a11_check.cmd_identity`, against the committed rows of the midterm and of the F7 files
             python -m tools.realsession_a11_local compare --local F3 --cluster ../results/realsession/a11_rehearsal/identity_cluster.json --out DIR
  costs    a table of GNU `time -v` files (wall, user, system, CPU, peak memory)
             python -m tools.realsession_a11_local costs --files NAME=FILE [NAME=FILE ...] --out FILE.csv

No arm is computed here, nothing is selected; the tool reads result files only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import re
import sys
import time
from pathlib import Path

REL_TOL = 0.005          # the tolerance of rehearsal (i): 0.5 % of the committed value ...
ABS_TOL = 0.2            # ... or 0.2 mL (tools.s3deasy_real_cells)
SARMS = (("s_raw", "S_raw (diagnostic)"), ("s_ext", "S_ext"), ("s_fuse", "S_fuse"), ("f_old", "F_old"), ("s_mid_old", "S_mid_old"), ("f", "F"), ("s_mid", "S_mid"))
F7ARMS = (("h5", "H5"), ("h6", "H6"), ("e5", "E5"), ("e6", "E6"), ("volume_plane_ml", "E1 (plane closing of the auto run)"), ("volume_carved_ml", "E2 (forced carve of the carve run)"))


# ------------------------------------------------------------------------------------------------------------------------------ env
def _cpu_model() -> str | None:
    try:
        for ln in open("/proc/cpuinfo"):
            if ln.startswith("model name"):
                return ln.split(":", 1)[1].strip()
    except OSError:
        pass
    return None


def environment(name: str) -> tuple[dict, str]:
    import importlib
    import importlib.metadata as md
    mods = {}
    for m in ("numpy", "scipy", "trimesh", "open3d", "pandas"):
        try:
            mods[m] = str(importlib.import_module(m).__version__)
        except Exception:                                                                        # noqa: BLE001  (a missing library is a fact of the environment)
            mods[m] = None
    pk = sorted({f"{(d.metadata['Name'] or '').lower()}=={d.version}" for d in md.distributions() if d.metadata["Name"]})
    text = "\n".join(pk) + "\n"
    rec = {"name": name, "recorded": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "python": platform.python_version(), "python_executable": sys.executable, **mods,
           "n_packages": len(pk), "packages_sha256": hashlib.sha256(text.encode()).hexdigest(), "platform": platform.platform(), "machine": platform.machine(), "cpu": _cpu_model()}
    return rec, text


def cmd_env(a) -> int:
    rec, text = environment(a.name)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"environment_{a.name}.json").write_text(json.dumps(rec, indent=1) + "\n")
    (a.out / f"packages_{a.name}.txt").write_text(text)
    print(json.dumps({k: rec[k] for k in ("name", "python", "numpy", "scipy", "trimesh", "open3d", "n_packages", "packages_sha256")}))
    return 0


# ------------------------------------------------------------------------------------------------------------------------------ merge
def merge(sarms: dict, f7: dict) -> dict:
    if not sarms.get("sarms") or not f7.get("f7"):
        raise ValueError("the sarms file has no `sarms` or the f7 file has no `f7`")
    return {"which": "all", "sarms": sarms["sarms"], "f7": f7["f7"], "audit_sarms": sarms.get("audit"), "audit_f7": f7.get("audit")}


def cmd_merge(a) -> int:
    out = merge(json.loads(a.sarms.read_text()), json.loads(a.f7.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"merged {len(out['sarms'])} item-scans and {len(out['f7'])} scans into {a.out}")
    return 0


# ------------------------------------------------------------------------------------------------------------------------------ compare
def values(doc: dict) -> dict:
    """{(arm label, cell): value} of an identity file (sarms: scan/item; f7: scan/name)."""
    out: dict = {}
    for key, cell in (doc.get("sarms") or {}).items():
        for k, label in SARMS:
            out[(label, key)] = cell["s_raw"] if k == "s_raw" else (cell.get("arms") or {}).get(k)
    for scan, rec in (doc.get("f7") or {}).items():
        for name, it in rec["items"].items():
            for k, label in F7ARMS:
                out[(label, f"{scan}/{name}")] = it.get(k)
    return out


def within(local, ref) -> bool:
    return local is not None and ref is not None and (abs(local - ref) <= ABS_TOL or abs(local - ref) <= REL_TOL * abs(ref))


def compare_rows(local: dict, cluster: dict) -> list[dict]:
    lv, cv = values(local), values(cluster)
    rows = []
    for (arm, cell), c in cv.items():
        v = lv.get((arm, cell))
        d = None if v is None or c is None else v - c
        rows.append({"arm": arm, "cell": cell, "local_ml": v, "cluster_ml": c, "diff_ml": d, "rel_diff_pct": None if d is None or not c else 100.0 * d / c,
                     "identical": d == 0 if d is not None else False, "within_tolerance": within(v, c)})
    extra = sorted(set(lv) - set(cv))
    if extra:
        raise ValueError(f"local values without a cluster value: {extra[:3]}")
    return rows


def per_arm(rows: list[dict]) -> dict:
    by: dict = {}
    for r in rows:
        d = by.setdefault(r["arm"], {"n": 0, "n_identical": 0, "n_within": 0, "max_abs_diff_ml": 0.0, "max_abs_rel_diff_pct": 0.0})
        d["n"] += 1
        d["n_identical"] += int(r["identical"])
        d["n_within"] += int(r["within_tolerance"])
        d["max_abs_diff_ml"] = max(d["max_abs_diff_ml"], float("inf") if r["diff_ml"] is None else abs(r["diff_ml"]))
        if r["rel_diff_pct"] is not None:
            d["max_abs_rel_diff_pct"] = max(d["max_abs_rel_diff_pct"], abs(r["rel_diff_pct"]))
    return by


def cmd_compare(a) -> int:
    local, cluster = json.loads(a.local.read_text()), json.loads(a.cluster.read_text())
    rows = compare_rows(local, cluster)
    by = per_arm(rows)
    ok = bool(rows) and all(d["n"] == d["n_within"] for d in by.values())
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out / "local_vs_cluster.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (a.out / "local_vs_cluster.json").write_text(json.dumps({"ok": ok, "tolerance": {"rel": REL_TOL, "abs_ml": ABS_TOL}, "per_arm": by, "n_rows": len(rows),
                                                              "n_identical": sum(int(r["identical"]) for r in rows)}, indent=1) + "\n")
    L = ["# Rehearsal (i) repeated on the Linux machine: the local values against the cluster's values of rehearsal (i) (development scans; nothing is selected from it)", "",
         f"Pass mark 0.5 % or 0.2 mL (the tolerance of rehearsal (i)); difference = local minus cluster; the largest difference of every arm is printed whatever it is.  "
         f"**{'ALL ROWS WITHIN THE PASS MARK' if ok else 'A ROW IS OUTSIDE THE PASS MARK'}** ({len(rows)} comparisons, {sum(int(r['identical']) for r in rows)} of them exactly equal).", "",
         "| arm | comparisons | exactly equal | within the pass mark | largest absolute difference, mL | largest absolute relative difference, % |", "|---|---|---|---|---|---|"]
    L += [f"| {k} | {d['n']} | {d['n_identical']} | {d['n_within']} | {d['max_abs_diff_ml']:.3g} | {d['max_abs_rel_diff_pct']:.3g} |" for k, d in by.items()]
    L += ["", "Rows with the cell, the local value and the cluster's value are in `local_vs_cluster.csv`."]
    (a.out / "LOCAL_VS_CLUSTER.md").write_text("\n".join(L) + "\n")
    from tools import realsession_a11_check as CK                                                # the comparison with the committed rows (same function as the cluster's)
    rc = CK.cmd_identity(argparse.Namespace(cluster=a.local, out=a.out))
    print(json.dumps({"ok_vs_cluster": ok, "ok_vs_committed_rows": rc == 0, "per_arm": by}))
    return 0 if ok and rc == 0 else 1


# ------------------------------------------------------------------------------------------------------------------------------ costs (GNU time -v)
def parse_time_v(text: str) -> dict:
    def grab(pat):
        m = re.search(pat, text)
        return m.group(1) if m else None
    el = grab(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): ([\d:.]+)")
    secs = None
    if el:
        parts = [float(x) for x in el.split(":")]
        secs = sum(p * 60 ** i for i, p in enumerate(reversed(parts)))
    user, sysc, rss, st = grab(r"User time \(seconds\): ([\d.]+)"), grab(r"System time \(seconds\): ([\d.]+)"), grab(r"Maximum resident set size \(kbytes\): (\d+)"), grab(r"Exit status: (\d+)")
    if None in (secs, user, sysc, rss):
        raise ValueError("not a GNU time -v record")
    cpu = float(user) + float(sysc)
    return {"wall_s": secs, "user_s": float(user), "system_s": float(sysc), "cpu_s": cpu, "cpu_over_wall": cpu / secs if secs else None, "max_rss_gib": int(rss) / 1024 ** 2,
            "exit_status": int(st) if st is not None else None}


def cmd_costs(a) -> int:
    rows = []
    for item in a.files:
        name, _, path = item.partition("=")
        rows.append({"name": name, **parse_time_v(Path(path).read_text())})
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r["name"], f"wall {r['wall_s']:.0f} s, cpu {r['cpu_s']:.0f} s, peak {r['max_rss_gib']:.2f} GiB")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("env")
    e.add_argument("--name", required=True)
    e.add_argument("--out", type=Path, required=True)
    m = sub.add_parser("merge")
    m.add_argument("--sarms", type=Path, required=True)
    m.add_argument("--f7", type=Path, required=True)
    m.add_argument("--out", type=Path, required=True)
    c = sub.add_parser("compare")
    c.add_argument("--local", type=Path, required=True)
    c.add_argument("--cluster", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    t = sub.add_parser("costs")
    t.add_argument("--files", nargs="+", required=True, help="NAME=FILE of GNU time -v output")
    t.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    return {"env": cmd_env, "merge": cmd_merge, "compare": cmd_compare, "costs": cmd_costs}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
