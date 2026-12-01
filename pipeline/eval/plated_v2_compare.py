"""Old vs timing-free plated checkpoint, dev numbers (results/plated_volume/ADOPTED_STACK.md).
    python -m eval.plated_v2_compare OLD_STACK_DIR NEW_STACK_DIR
Reads the csv tables the rm_pipeline stages wrote: TUNE OOF (tune/sel), TEST (test/fresh), pooled OOF (final/sel). Per-item strict = the 'unmatched counted as 100 % error' rows; dish = sum of the corrected items."""
import csv, sys
from pathlib import Path


def rows(p):
    return list(csv.DictReader(open(p)))


def f(r, k="med_ape"):
    return float(r[k]) * 100


def strict(p, est):
    r = [x for x in rows(p) if x["estimator"] == est and "100" in x["convention"] and x["subset"] == "all"][0]
    return r


def cell(r, d=False):
    if d:
        return f"{f(r, 'd_med'):+.1f} [{f(r, 'd_med_lo'):+.1f}, {f(r, 'd_med_hi'):+.1f}]" if r.get("d_med") else ""
    return f"{f(r):.1f} [{f(r, 'med_lo'):.1f}, {f(r, 'med_hi'):.1f}]"


def table(root):
    root = Path(root)
    out = {}
    for cond in ("sam", "gt"):
        for stage, d in (("TUNE OOF", root / "tune/sel" / f"sel_{cond}"), ("pooled OOF", root / "final/sel" / f"sel_{cond}")):
            it, sc = strict(d / "oof_items.csv", "v_pipe"), {r["estimator"].replace("(oof items)", ""): r for r in rows(d / "oof_scene.csv")}
            lr = strict(d / "oof_items.csv", "v_learned")
            out[(stage, cond)] = (it, lr, sc["v_pipe"], sc["v_item_sum"])
        t = root / "test/fresh" / f"model_{cond}__runmeal_{cond}"
        sc = {r["estimator"]: r for r in rows(t / "scene_total.csv")}
        out[("TEST (one look)", cond)] = (strict(t / "items.csv", "v_pipe"), strict(t / "items.csv", "v_learned"), sc["v_sum"], sc["v_item_sum"])
    return out


def main(old, new):
    o, n = table(old), table(new)
    print("| stage | masks | per-item strict uncorrected | per-item OLD ckpt | per-item NEW ckpt | change OLD | change NEW | dish uncorrected | dish OLD | dish NEW |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for k in o:
        a, b = o[k], n[k]
        print(f"| {k[0]} | {'C1 SAM' if k[1] == 'sam' else 'GT'} | {cell(a[0])} | {cell(a[1])} | {cell(b[1])} | {cell(a[1], True)} | {cell(b[1], True)} | {cell(a[2])} | {cell(a[3])} | {cell(b[3])} |")
    print("\n(new run uncorrected, for the reference column: " + "; ".join(f"{k[0]}/{k[1]} {cell(v[0])} dish {cell(v[2])}" for k, v in n.items()) + ")")


if __name__ == "__main__":
    main(*sys.argv[1:3])
