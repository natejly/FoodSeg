"""CONFIRM-2: size the generation from the MEASURED acceptance rates of the earlier captures (docs/CONFIRM2_CAPTURE.md section 1.3).  Numbers only, from files.

Inputs (all earlier, non-CONFIRM-2 data): the generation manifest of the first set (accepted / failed plate scenes of set confirm, the generation seconds of the accepted attempts), the capture summaries of the first sealed set (tolerant list,
results/confirmcap/primary), of the validation capture (results/valcap) and of the validation repeats (results/valrep), the render seconds of the validation captures (results/valcap/render_times.tsv, results/valrep/render_times.tsv).
Acceptance of a CONFIRM-2 scene = the generation chain accepts it, the stock capture and capture 1 pass every gate (the first set: 'both pass', validation: 'both pass'), and both repeats pass (validation repeats, 'both repeats pass' of the scenes
whose capture 1 passed).  The rates are combined as a product (independent stages); the pessimistic value uses the LOWEST measured rate of each stage.  P(accepted >= 200) is the binomial tail for n generated scenes.
    python -m tools.seal2_sizing --manifest ng2_manifest.jsonl --out results/confirm2cap [--target 200] [--n 260]
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def binom_sf(n: int, p: float, k: int) -> float:
    """P(X >= k), X ~ Binomial(n, p), exact."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def posterior_predictive(t2: dict, rep_both: tuple, target: int, ns: list[int], draws: int = 200000, seed: int = 0) -> dict:
    """P(accepted < target) and the mean for n generation-accepted scenes when the rates are UNCERTAIN: uniform-prior Beta posteriors of the capture-1 rate (three readings: the first set alone, the validation capture alone = the most pessimistic,
    both pooled) and of the both-repeats rate, then a binomial draw.  Fixed seed, `draws` draws."""
    import numpy as np
    rng = np.random.default_rng(seed)
    kc, nc = t2["confirm_set"]
    kv, nv = t2["validation_set"]
    readings = {"first_set_capture1": (kc, nc), "validation_capture1_alone": (kv, nv), "pooled_capture1": (kc + kv, nc + nv)}
    out = {"draws": draws, "seed": seed, "repeats_both_pass": list(rep_both), "readings": {}}
    pr = rng.beta(1 + rep_both[0], 1 + rep_both[1] - rep_both[0], draws)
    for name, (k, n) in readings.items():
        pc = rng.beta(1 + k, 1 + n - k, draws)
        out["readings"][name] = {"capture1": [k, n]}
        for m in ns:
            acc = rng.binomial(m, pc * pr)
            out["readings"][name][str(m)] = {"mean": float(acc.mean()), "p_below_target": float((acc < target).mean())}
    return out


def read_tsv_col(p: Path, col: int) -> list[float]:
    return [float(ln.split("\t")[col]) for ln in p.read_text().splitlines() if ln.strip()]


def generation_rates(manifest: Path) -> dict:
    rows = [json.loads(ln) for ln in manifest.read_text().splitlines() if ln.strip()]
    rows = [r for r in rows if r.get("set") == "confirm" and r.get("dish") == "plate"]
    by: dict[str, list[dict]] = {}
    for r in rows:
        by.setdefault(r["scene"], []).append(r)
    started = len(by)
    accepted = [sid for sid, rs in by.items() if any(r["status"] == "accepted" for r in rs)]
    failed = [sid for sid, rs in by.items() if sid not in set(accepted) and any(r["status"] in ("gen_failed", "finalize_failed") or (r["status"] == "rejected" and int(r.get("attempt", 0)) >= 1) for r in rs)]
    secs = [r["gen"]["secs"] for r in rows if r["status"] == "accepted" and (r.get("gen") or {}).get("secs")]
    return {"scenes_started": started, "accepted": len(accepted), "failed_final": len(failed), "open": started - len(accepted) - len(failed), "rate": len(accepted) / max(1, len(accepted) + len(failed)),
            "gen_secs_median": statistics.median(secs), "gen_secs_mean": sum(secs) / len(secs), "n_gen_secs": len(secs)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", required=True, help="generation manifest of the first set (nightgen2 manifest.jsonl)")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--out", required=True)
    ap.add_argument("--target", type=int, default=200)
    ap.add_argument("--n", type=int, default=270, help="the generation target actually chosen")
    ap.add_argument("--confirm-t2-gpu-h", type=float, default=58.5, help="docs/CONFIRM_CAPTURE.md 6.5: GPU-hours of the 308 capture-1 renders of the first set")
    ap.add_argument("--confirm-t2-renders", type=int, default=308)
    a = ap.parse_args(argv)
    R = Path(a.repo)
    cc = json.loads((R / "results/confirmcap/primary/confirmcap_summary.json").read_text())
    vc = json.loads((R / "results/valcap/valcap_summary.json").read_text())
    vr = json.loads((R / "results/valrep/valrep_summary.json").read_text())
    gen = generation_rates(Path(a.manifest))
    t2 = {"confirm_set": (cc["n_both_pass"], cc["n_accepted_plate_confirm"]), "validation_set": (vc["n_both_pass"], vc["n_accepted_plate_confirm"])}
    rep_both = (vr["n_3valid"], vr["n_scenes"])                    # scenes whose capture 1 passed (the 95 listed scenes): both repeats pass
    rep_each = (sum(v["n_pass"] for v in vr["by_rep"].values()), 2 * vr["n_scenes"])
    stages = {"generation_accepts": (gen["accepted"], gen["accepted"] + gen["failed_final"]), "capture1_and_stock_pass_given_accepted": min(t2.values(), key=lambda kn: kn[0] / kn[1]),
              "both_repeats_pass_given_capture1_pass": rep_both}
    rates = {k: {"k": v[0], "n": v[1], "rate": v[0] / v[1], "wilson95": wilson(*v)} for k, v in stages.items()}
    rates["capture1_by_set"] = {k: {"k": v[0], "n": v[1], "rate": v[0] / v[1], "wilson95": wilson(*v)} for k, v in t2.items()}
    rates["one_repeat_pass_rate_over_all_scenes_of_the_validation_repeats"] = {"k": rep_each[0], "n": rep_each[1], "rate": rep_each[0] / rep_each[1], "wilson95": wilson(*rep_each)}
    p_meas = math.prod(rates[k]["rate"] for k in stages)                                  # lowest measured rate of each stage
    p_conf = (gen["accepted"] / (gen["accepted"] + gen["failed_final"])) * (t2["confirm_set"][0] / t2["confirm_set"][1]) * (rep_both[0] / rep_both[1])
    p_low = math.prod(rates[k]["wilson95"][0] for k in stages)                            # lower Wilson limit of every stage (very pessimistic)
    # n = generation-ACCEPTED scenes the chain is asked for (the failed ones are already inside the generation rate: the chain keeps claiming until n are accepted)
    p_cap = math.prod(rates[k]["rate"] for k in list(stages)[1:])
    p_cap_conf = (t2["confirm_set"][0] / t2["confirm_set"][1]) * (rep_both[0] / rep_both[1])
    p_cap_low = math.prod(rates[k]["wilson95"][0] for k in list(stages)[1:])
    table = []
    for n in sorted({220, 230, 240, 250, 255, 260, a.n, 270, 280}):
        table.append({"n_generated_accepted": n, "expected_all4_pessimistic_measured": round(n * p_cap, 1), "expected_all4_first_set_rates": round(n * p_cap_conf, 1), "expected_all4_wilson_lower": round(n * p_cap_low, 1),
                      "p_ge_target_pessimistic_measured": round(binom_sf(n, p_cap, a.target), 6), "p_ge_target_first_set_rates": round(binom_sf(n, p_cap_conf, a.target), 6), "p_ge_target_wilson_lower": round(binom_sf(n, p_cap_low, a.target), 4)})
    post = posterior_predictive(t2, rep_both, a.target, sorted({250, 260, 270, a.n}))
    vt2 = statistics.mean(read_tsv_col(R / "results/valcap/render_times.tsv", 3)) / 3600
    vrep = statistics.mean(read_tsv_col(R / "results/valrep/render_times.tsv", 3)) / 3600
    c2h = a.confirm_t2_gpu_h / a.confirm_t2_renders
    started = a.n / rates["generation_accepts"]["rate"]
    gpu = {"generation_h_per_accepted_scene_mean": gen["gen_secs_mean"] / 3600, "capture1_h_per_render_first_set": c2h, "capture1_h_per_render_validation": vt2, "repeat_h_per_render_validation": vrep,
           "scenes_started_for_n": round(started, 1), "estimate_gpu_h_total": round(a.n * (gen["gen_secs_mean"] / 3600) + a.n * c2h + 2 * a.n * vrep, 1),
           "note": "generation seconds = the accepted attempt of the first set's plate scenes (a failed attempt costs extra and is not in this mean); capture 1 at the FIRST set's (larger) per-render cost; repeats at the validation repeats' per-render cost"}
    res = {"target_all4": a.target, "n_chosen": a.n, "generation_first_set": gen, "stage_rates_lowest_measured": rates, "product_lowest_measured_of_stages_2_3": p_cap, "product_first_set_stages_2_3": p_cap_conf,
           "product_wilson_lower_stages_2_3": p_cap_low, "product_lowest_measured_all_three_stages": p_meas, "product_first_set_all_three": p_conf, "table": table, "posterior_predictive": post, "gpu": gpu,
           "inputs": ["results/confirmcap/primary/confirmcap_summary.json", "results/valcap/valcap_summary.json", "results/valrep/valrep_summary.json", "results/valcap/render_times.tsv", "results/valrep/render_times.tsv",
                      "the nightgen2 manifest (counts and gen.secs only)"]}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "sizing.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    L = ["# CONFIRM-2 sizing (generated by `tools.seal2_sizing`, numbers from the files listed in sizing.json)", "",
         f"Target: {a.target} scenes in which the stock capture, capture 1 and both repeats pass.  Generation target chosen: {a.n} accepted plate scenes.", "",
         "| stage | measured | rate | Wilson 95 % |", "|---|---|---|---|"]
    for k in stages:
        r = rates[k]
        L.append(f"| {k} | {r['k']} of {r['n']} | {r['rate']:.4f} | {r['wilson95'][0]:.3f}-{r['wilson95'][1]:.3f} |")
    for k, r in rates["capture1_by_set"].items():
        L.append(f"| capture 1 and stock pass, {k} | {r['k']} of {r['n']} | {r['rate']:.4f} | {r['wilson95'][0]:.3f}-{r['wilson95'][1]:.3f} |")
    L += ["", f"Product of stages 2-3 (capture 1 + both repeats): lowest measured {p_cap:.4f}, first-set rates {p_cap_conf:.4f}, Wilson lower {p_cap_low:.4f}.", "",
          "| generation-accepted scenes | expected all-four, lowest measured | expected, first-set rates | expected, Wilson lower | P(>= target), lowest measured | P(>= target), first-set rates | P(>= target), Wilson lower |", "|---|---|---|---|---|---|---|"]
    for t in table:
        L.append(f"| {t['n_generated_accepted']} | {t['expected_all4_pessimistic_measured']} | {t['expected_all4_first_set_rates']} | {t['expected_all4_wilson_lower']} | {t['p_ge_target_pessimistic_measured']} | {t['p_ge_target_first_set_rates']} | {t['p_ge_target_wilson_lower']} |")
    L += ["", "Posterior predictive (Beta posteriors of the rates, fixed seed; P(accepted < target)):", "", "| reading of the capture-1 rate | " + " | ".join(f"n = {m}" for m in sorted({250, 260, 270, a.n})) + " |", "|---|" + "---|" * len(sorted({250, 260, 270, a.n}))]
    for name, v in post["readings"].items():
        L.append(f"| {name} ({v['capture1'][0]} of {v['capture1'][1]}) | " + " | ".join(f"{v[str(m)]['p_below_target']:.4f} (mean {v[str(m)]['mean']:.1f})" for m in sorted({250, 260, 270, a.n})) + " |")
    L += ["", f"GPU: generation {gpu['generation_h_per_accepted_scene_mean']:.3f} h per accepted scene, capture 1 {gpu['capture1_h_per_render_first_set']:.3f} h per render (first set; validation {gpu['capture1_h_per_render_validation']:.3f}), repeats {gpu['repeat_h_per_render_validation']:.3f} h per render; "
          f"scenes the chain starts for {a.n} accepted: {gpu['scenes_started_for_n']}; estimate {gpu['estimate_gpu_h_total']} GPU-h.", "", gpu["note"]]
    (out / "sizing.md").write_text("\n".join(L) + "\n")
    print((out / "sizing.md").read_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
