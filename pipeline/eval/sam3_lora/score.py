"""Strict benchmark scoring of one or two arms (spec "Evaluation (pre-registered)"), from eval.samlift_run outputs + eval.samlift_freed overlap files.

    python -m eval.sam3_lora.score --runs ROOT --ov OVROOT --list SPLIT.txt --sets s1,s2.. --arm stock [--vs lora] [--freeze FREEZE.json] --out FILE.json

Provenance: rows' git_commit is the commit of the SAM dump; replay_commit (tree that ran samlift_run) is required and must be equal across arms; combined (arm "split") rows also need combine_commit.
Benchmark mode (always on here; legacy callers use eval.samlift_report / eval.samprompt_strict_paired directly) aborts with ValueError on:
 * a row whose mask_source is not sam3 / sam3_lora (eval.honest_metric.check_mask_source, require_source=True);
 * a scene of --list whose run file is missing, errored or lacks gt_match, or a run file that is not in --list (the loaded scene set must equal the split list);
 * a scene without an overlap file (--ov is mandatory);
 * a lora arm (mask_source sam3_lora) without a non-null adapter_sha256, or a stock arm with one (Amendment 6);
 * two arms that differ in scene set, scored-GT-item set, git commit, numerics (TF32 / fp16), weights sha256 or pipeline version, or rows of one arm that mix any of those;
 * paired_items != number of scored GT items;
 * a set in eval.samlift_report.RESERVED (v5h, ...) without a valid freeze marker (eval.sam3_lora.freeze) matching the arm's commit and adapter sha256.
Per arm: strict median APE with scene-clustered bootstrap CI, group-sum, old proportional metric, % GT missed, merge share, dish-total median APE, error count,
and (seg-upgrade, additive keys only) own_item_rate (share of scored GT items whose kept item owns that item alone: gt_rows status "matched"), extra_items_per_scene
(kept items with no scored GT item, item_rows "orphan"; mean over scenes) and extra_items_no_owner_per_scene (kept items no GT item at all, scored or not, owns).
With --vs: paired per-GT-item difference (--vs minus --arm); additionally paired_mean_capped_* (mean of strict APE capped at CAP, a missed item is 100),
paired_own_item_rate_*, paired_extra_items_* (mean over scenes), each [point, lo95, hi95]. The bootstrap seed and resamples are written to the JSON.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.honest_metric import ape, boot_median, metrics, scene_rows
from eval.samlift_report import RESERVED, check_sets, gt_rows, item_rows
from eval.samprompt_strict_paired import per_item
from eval.sam3_lora.freeze import check_freeze
from eval.synthstack_report import N_BOOT, boot

SEED = 0
CAP = 100.0        # per-item strict APE cap for the mean paired difference (a missed or merged-away item is already 100)
META_KEYS = ("git_commit", "numerics", "weights_sha256", "pipeline_version", "mask_source")
# provenance: git_commit = commit of the SAM DUMP (not of the combiner or replay); replay_commit = tree that ran the run_meal replay (all arms of a comparison must share it);
# combine_commit = tree that built a combined ("split") dump, required for such arms.
PROV_KEYS = ("replay_commit", "combine_commit")


def expected_scenes(list_file: Path, sets: list[str]) -> set[str]:
    out = {f"{ln.split(chr(9))[0]}:{Path(ln.split(chr(9))[1]).name}" for ln in Path(list_file).read_text().splitlines() if ln.strip()}
    bad = {s for s in out if s.split(":")[0] not in sets}
    if bad:
        raise ValueError(f"--list has scenes outside --sets: {sorted(bad)[:3]}")
    return out


def load_strict(root: Path, variant: str, sets: list[str], expected: set[str]) -> tuple[dict, int]:
    """Every expected scene must have a clean run file and no other run file may exist. -> ({scene: json}, error count)."""
    out, errs, extra = {}, [], []
    for s in sets:
        for f in sorted((Path(root) / variant / s).glob("*.json")):
            key = f"{s}:{f.stem}"
            j = json.loads(f.read_text())
            if key not in expected:
                extra.append(key)
            elif "error" in j or not j.get("gt_match"):
                errs.append(key)
            else:
                out[key] = j
    missing = sorted(expected - set(out) - set(errs))
    if errs or missing or extra:
        raise ValueError(f"arm {variant!r}: {len(errs)} errored / no gt_match scenes {errs[:3]}, {len(missing)} scenes missing {missing[:3]}, {len(extra)} not in the split list {extra[:3]}")
    return out, 0


def arm_meta(runs: dict, variant: str) -> dict:
    vals = {k: {json.dumps(j.get(k), sort_keys=True) for j in runs.values()} for k in META_KEYS + PROV_KEYS + ("adapter_sha256", "arm", "generic_prompt")}
    for k, v in vals.items():
        if len(v) != 1:
            raise ValueError(f"arm {variant!r}: rows mix {k}: {sorted(v)[:3]}")
    out = {k: json.loads(next(iter(v))) for k, v in vals.items()}
    if not out["replay_commit"]:
        raise ValueError(f"arm {variant!r}: rows carry no replay_commit (benchmark mode needs the tree that ran the replay)")
    if out["arm"] == "split" and not out["combine_commit"]:
        raise ValueError(f"arm {variant!r}: combined (split) arm without combine_commit")
    if (out["mask_source"] == "sam3_lora") != bool(out["adapter_sha256"]):      # PREREG Amendment 6(c): lora rows carry a sha, stock rows carry none
        raise ValueError(f"arm {variant!r}: mask_source {out['mask_source']!r} with adapter_sha256 {out['adapter_sha256']!r}")
    return out


def ov_for(ovroot: Path, v: str, scn: str) -> dict:
    s_, f_ = scn.split(":", 1)
    p = ovroot / v / s_ / f"{f_}.json"
    if not p.exists():
        raise ValueError(f"overlap file missing for {scn} ({p}); run eval.samlift_freed overlap --strict first")
    return {tuple(map(int, k.split(","))): n for k, n in json.loads(p.read_text())["cnt"].items()}


def extra_items(j: dict, owned_any: bool = False) -> int:
    """Kept items (run JSON `items`, after run_meal's own merge and partition steps: the rows a user would see) matched to no scored GT item (harness `item_rows`
    orphan, n_gt == 0). owned_any=True: matched to no GT item at all, scored or not."""
    if owned_any:
        owners = {g.get("owner") for g in j["gt_match"]["gt_items"]}
        return sum(int(i["id"]) not in owners for i in j["items"])
    return sum(r["orphan"] for r in item_rows(j, ""))


def boot_mean(sc, a, b, n: int = N_BOOT, seed: int = SEED, cap: float | None = None) -> list[float]:
    """Paired scene-clustered bootstrap of mean(min(a, cap) - min(b, cap)) -> [point, lo95, hi95] (percentile 2.5 / 97.5)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if cap is not None:
        a, b = np.minimum(a, cap), np.minimum(b, cap)
    d = a - b
    u, inv = np.unique(np.asarray(sc, object).astype(str), return_inverse=True)
    sums, cnts = np.bincount(inv, d, len(u)), np.bincount(inv, minlength=len(u)).astype(float)
    k = np.random.default_rng(seed).integers(0, len(u), (n, len(u)))
    bs = sums[k].sum(1) / cnts[k].sum(1)
    return [float(d.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]


def arm_summary(runs: dict, ovroot: Path, v: str) -> dict:
    rows, grows, tot, merged_n, n_gt, own_n, ex, ex_any = [], [], [], 0, 0, 0, [], []
    for scn, j in runs.items():
        r_, g_ = scene_rows(j, scn, ov=ov_for(ovroot, v, scn), require_source=True)
        rows += r_
        grows += g_
        gr = gt_rows(j, scn)
        n_gt += len(gr)
        merged_n += sum(g["status"] == "merged" for g in gr)
        own_n += sum(g["status"] == "matched" for g in gr)
        ex.append(extra_items(j))
        ex_any.append(extra_items(j, owned_any=True))
        st = j["gt_match"].get("scored_total_ml")
        if st:
            tot.append((scn, float(ape(sum(float(i.get("volume_ml") or 0) for i in j["items"]), st))))
    m = metrics(rows, grows)
    out = {"scenes": len(runs), "n_gt": len(rows), "n_gt_scored": n_gt, "errors": 0,
           "missed_pct": 100.0 * sum(r["missed"] for r in rows) / len(rows), "merged_share_pct": 100.0 * merged_n / n_gt,
           "own_item_rate": own_n / n_gt, "extra_items_per_scene": float(np.mean(ex)), "extra_items_no_owner_per_scene": float(np.mean(ex_any)),
           "dish_total_median_ape": [float(np.median([t for _, t in tot])), *boot_median(np.array([t for _, t in tot]), np.array([s for s, _ in tot], object), N_BOOT, SEED)[1:]]}
    for k in ("strict", "strict_pred", "prop", "group"):
        out[k] = list(boot_median(*m[k], N_BOOT, SEED))
    if len(rows) != n_gt:
        raise ValueError(f"arm {v!r}: {len(rows)} strict rows != {n_gt} scored GT items")
    return out


def score(runs: Path, ov: Path, list_file: Path, sets: list[str], arm: str, vs: str | None = None, freeze: Path | None = None) -> dict:
    exp = expected_scenes(list_file, sets)
    arms = [arm] + ([vs] if vs else [])
    loaded, res = {}, {"bootstrap": {"seed": SEED, "n_boot": N_BOOT}, "expected_scenes": len(exp)}
    for v in arms:
        loaded[v], _ = load_strict(runs, v, sets, exp)
        meta = arm_meta(loaded[v], v)
        res[v] = {"meta": meta, **arm_summary(loaded[v], ov, v)}
        if set(sets) & RESERVED:
            for s_ in sorted(set(sets) & RESERVED):
                check_freeze(freeze, meta["git_commit"], meta["adapter_sha256"], set_name=s_)
    check_sets(sets, bool(set(sets) & RESERVED))       # reached only with a valid marker for every arm
    if vs:
        for k in ("git_commit", "numerics", "weights_sha256", "pipeline_version", "replay_commit"):
            if res[arm]["meta"][k] != res[vs]["meta"][k]:
                raise ValueError(f"arms differ in {k}: {res[arm]['meta'][k]!r} vs {res[vs]['meta'][k]!r}")
        d = {v: per_item(loaded[v], ov, v, require_source=True, require_ov=True) for v in arms}
        if set(d[arm]) != set(d[vs]):
            raise ValueError(f"arms score different GT items: {len(set(d[arm]) ^ set(d[vs]))} differ")
        keys = sorted(d[arm])
        if len(keys) != res[arm]["n_gt_scored"] or len(keys) != res[vs]["n_gt_scored"]:
            raise ValueError(f"paired_items {len(keys)} != scored GT items {res[arm]['n_gt_scored']} / {res[vs]['n_gt_scored']}")
        sc = np.array([k[0] for k in keys], object)
        for c, name in ((0, "strict"), (1, "group")):
            x = np.array([d[vs][k][c] for k in keys], float)
            y = np.array([d[arm][k][c] for k in keys], float)
            dd, ci = boot(sc, x, y, N_BOOT, SEED)
            res[f"paired_{name}_{vs}_minus_{arm}"] = [dd, float(ci[0]), float(ci[1])]
        tag = f"{vs}_minus_{arm}"
        res[f"paired_mean_capped_{tag}"] = boot_mean(sc, [d[vs][k][0] for k in keys], [d[arm][k][0] for k in keys], N_BOOT, SEED, CAP)
        own = {v: {(scn, g["gid"]): float(g["status"] == "matched") for scn, j in loaded[v].items() for g in gt_rows(j, scn)} for v in arms}
        res[f"paired_own_item_rate_{tag}"] = boot_mean(sc, [own[vs][k] for k in keys], [own[arm][k] for k in keys], N_BOOT, SEED)
        scn_keys = sorted(loaded[arm])
        res[f"paired_extra_items_{tag}"] = boot_mean(np.array(scn_keys, object), [extra_items(loaded[vs][k]) for k in scn_keys],
                                                     [extra_items(loaded[arm][k]) for k in scn_keys], N_BOOT, SEED)
        res["paired_items"] = len(keys)
        res["merged_share_delta_pp"] = res[vs]["merged_share_pct"] - res[arm]["merged_share_pct"]
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--ov", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--vs", default=None, help="second arm, reported as (vs - arm)")
    ap.add_argument("--freeze", type=Path, default=None, help="FREEZE.json, required for v5h")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    res = score(a.runs, a.ov, a.list, a.sets.split(","), a.arm, a.vs, a.freeze)
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
