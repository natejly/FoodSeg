"""Regenerate the PROGRESS.md figures. Every number is typed in from a results/*.md file (source named per figure).
Run: python results/progress_figs/make_figs.py   (matplotlib only)"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.path.dirname(os.path.abspath(__file__))
# Okabe-Ito colorblind-safe palette
BLUE, ORANGE, GREEN, VERMIL, SKY, PURPLE, GREY = "#0072B2", "#E69F00", "#009E73", "#D55E00", "#56B4E9", "#CC79A7", "#888888"
plt.rcParams.update({
    "figure.facecolor": "#FAFAF7", "axes.facecolor": "#FAFAF7", "savefig.facecolor": "#FAFAF7",
    "font.size": 11, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.labelsize": 11,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True,
    "grid.color": "#E2E2DC", "grid.linewidth": 0.8, "legend.frameon": False,
})
W = 8.0  # inches * dpi 150 = 1200 px


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=150, bbox_inches="tight")
    plt.close(fig)


def err(vals):  # vals: list of (point, lo, hi) -> asymmetric yerr
    return [[p - lo for p, lo, hi in vals], [hi - p for p, lo, hi in vals]]


def label(ax, x, y, s, **kw):
    ax.text(x, y, s, ha="center", va="bottom", fontsize=9, **kw)


# a. segmentation arms on dev (seg_upgrade/head_d98b8a25/table.md)
def fig_a():
    arms = ["C0\nmain path", "C1\nprompt", "C2\nC1+merge", "C3\nC1+LoRA"]
    strict = [(45.04, 38.33, 55.47), (31.34, 27.29, 36.06), (42.32, 34.58, 50.50), (27.87, 23.66, 31.98)]
    own = [59.2, 88.2, 62.9, 95.3]
    g_strict = [30.46, 29.67, 30.27, 29.30, 30.30, 29.57, 30.15, 29.21, 30.17, 29.78, 29.70, 29.78]
    g_own = (94.2, 94.7)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 4.3), gridspec_kw={"width_ratios": [1.15, 1]})
    cols = [GREY, BLUE, SKY, GREEN]
    x = list(range(5))
    a1.bar(x[:4], [s[0] for s in strict], yerr=err(strict), color=cols, capsize=4, width=0.65, error_kw={"lw": 1.2})
    lo, hi = min(g_strict), max(g_strict)
    a1.bar(4, (lo + hi) / 2, color=PURPLE, width=0.65)
    a1.plot([4, 4], [lo, hi], color="black", lw=2.2)  # range of the 12 grid points
    a1.set_xlim(-0.6, 4.6)
    for i, s in enumerate(strict):
        label(a1, i, s[2] + 1, f"{s[0]:.1f}")
    label(a1, 4, hi + 1, f"{lo:.1f}-{hi:.1f}")
    a1.set_xticks(x); a1.set_xticklabels(arms + ["hybrid\n(12 pts)"], fontsize=8.5)
    a1.set_ylabel("strict median per-item volume error (%)"); a1.set_ylim(0, 65)
    a1.set_title("Per-item volume error (lower is better)")
    a2.bar(x[:4], own, color=cols, width=0.65)
    a2.bar(4, sum(g_own) / 2, color=PURPLE, width=0.65)
    for i, v in enumerate(own):
        label(a2, i, v + 1, f"{v:.1f}")
    label(a2, 4, g_own[1] + 1, f"{g_own[0]}-{g_own[1]}")
    a2.set_xticks(x); a2.set_xticklabels(["C0", "C1", "C2", "C3", "hybrid\ngrid"])
    a2.set_ylabel("items with their own mask (%)"); a2.set_ylim(0, 110)
    a2.set_title("Own-item rate (higher is better)")
    fig.suptitle("Segmentation arms, 174 dev scenes (552 items). Bars: 95% scene-bootstrap CI; hybrid: range of 12 points", fontsize=9.5, y=1.0)
    fig.tight_layout()
    save(fig, "fig_a_segmentation.png")


# b. error budget (robustness/STRATA.md section 5; error_budget/MASS_BUDGET.md variance shares)
def fig_b():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 4.2), gridspec_kw={"width_ratios": [1.6, 1]})
    scen = ["as measured\n(model)", "segmentation\nperfect", "density, name,\nkcal lookup perfect"]
    item = [(52.3, 44.9, 61.0), (30.4, 23.5, 37.9), (31.3, 27.4, 36.1)]
    dish = [(37.3, 28.9, 46.7), (27.8, 20.6, 36.6), (18.4, 14.2, 22.6)]
    x = range(3); w = 0.38
    a1.bar([i - w / 2 for i in x], [v[0] for v in item], w, yerr=err(item), color=SKY, capsize=3, label="per item", error_kw={"lw": 1})
    a1.bar([i + w / 2 for i in x], [v[0] for v in dish], w, yerr=err(dish), color=BLUE, capsize=3, label="dish total", error_kw={"lw": 1})
    for i in x:
        label(a1, i - w / 2, item[i][2] + 1, f"{item[i][0]:.1f}")
        label(a1, i + w / 2, dish[i][2] + 1, f"{dish[i][0]:.1f}")
    a1.set_xticks(list(x)); a1.set_xticklabels(scen, fontsize=9)
    a1.set_ylabel("median kcal error (%)"); a1.set_ylim(0, 80); a1.legend(loc="upper right")
    a1.set_title("Plated dish kcal error, arm C1 (composed model)")
    names = ["volume", "naming", "density table"]; share = [4, 39, 57]
    a2.barh(names, share, color=[BLUE, ORANGE, VERMIL], height=0.55)
    for i, v in enumerate(share):
        a2.text(v + 1.5, i, f"{v}%", va="center", fontsize=10)
    a2.set_xlim(0, 75); a2.invert_yaxis(); a2.set_xlabel("share of mass log-variance (%)")
    a2.set_title("Single items (MF3D, 290)")
    a2.grid(axis="y", visible=False)
    fig.tight_layout()
    save(fig, "fig_b_error_budget.png")


# c. robustness (robustness/STRATA.md section 2, tertile tables)
def fig_c():
    fig, axs = plt.subplots(1, 2, figsize=(W, 4.0), sharey=True)
    data = {
        "Contact with a neighbour (GT touch fraction tertile)": (["low\n(<0.040)", "mid", "high\n(>=0.184)"],
            [(24.9, 20.0, 32.1), (40.2, 30.8, 51.5), (100.0, 89.9, 100.0)],
            [(21.4, 18.8, 26.0), (28.6, 23.7, 31.5), (51.0, 43.1, 66.8)]),
        "Item size (GT volume tertile)": (["small\n(<34 mL)", "mid", "large\n(>110 mL)"],
            [(100.0, 100.0, 100.0), (33.9, 25.7, 39.5), (23.5, 17.6, 34.6)],
            [(50.1, 42.5, 65.3), (23.7, 20.4, 31.0), (25.2, 18.3, 34.7)]),
    }
    for ax, (t, (lv, c0, c1)) in zip(axs, data.items()):
        x = range(3); w = 0.38
        ax.bar([i - w / 2 for i in x], [v[0] for v in c0], w, yerr=err(c0), color=GREY, capsize=3, label="C0 (main path)", error_kw={"lw": 1})
        ax.bar([i + w / 2 for i in x], [v[0] for v in c1], w, yerr=err(c1), color=BLUE, capsize=3, label="C1", error_kw={"lw": 1})
        for i in x:
            label(ax, i + w / 2, c1[i][2] + 1.5, f"{c1[i][0]:.0f}")
        ax.set_xticks(list(x)); ax.set_xticklabels(lv, fontsize=9); ax.set_title(t, fontsize=10)
        ax.set_ylim(0, 118)
    axs[0].set_ylabel("strict median per-item volume error (%)"); axs[0].legend(loc="upper left")
    fig.tight_layout()
    save(fig, "fig_c_robustness.png")


# d. naming accuracy (user_hints/PLATED_NAMING_VALIDATE.md section 2, same judge)
def fig_d():
    groups = ["MF3D single items\n(290 scans)", "Plated, all scenes\n(174)", "Plated, single-item\nscenes (48)"]
    strict = [(47.9, 42.4, 53.8), (31.0, 24.1, 37.9), (14.6, 4.2, 25.0)]
    lenient = [(70.7, 65.5, 75.9), (56.9, 49.4, 64.4), (56.2, 41.7, 70.8)]
    fig, ax = plt.subplots(figsize=(W, 4.0))
    x = range(3); w = 0.38
    ax.bar([i - w / 2 for i in x], [v[0] for v in strict], w, yerr=err(strict), color=VERMIL, capsize=3, label="strict (judge: same food entry)", error_kw={"lw": 1})
    ax.bar([i + w / 2 for i in x], [v[0] for v in lenient], w, yerr=err(lenient), color=ORANGE, capsize=3, label="lenient (same or partial match)", error_kw={"lw": 1})
    for i in x:
        label(ax, i - w / 2, strict[i][2] + 1, f"{strict[i][0]:.1f}")
        label(ax, i + w / 2, lenient[i][2] + 1, f"{lenient[i][0]:.1f}")
    ax.set_xticks(list(x)); ax.set_xticklabels(groups); ax.set_ylim(0, 92)
    ax.set_ylabel("top VLM name correct (%)"); ax.legend(loc="upper right")
    ax.set_title("Top-name accuracy, same VLM and same judge (95% CI)")
    fig.tight_layout()
    save(fig, "fig_d_naming.png")


# e. clarification layer (user_hints/E1_RESULTS.md headline curve; ADOPTED_F1.md / E1B_RESULTS.md fusion)
def fig_e():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 4.3), gridspec_kw={"width_ratios": [1.3, 1]})
    B = [0, 1, 2, 3]
    base = (27.1, 20.5, 34.2)
    pol = {
        "never ask": (GREY, [base] * 4),
        "ask when uncertain": (BLUE, [base, (26.0, 22.5, 30.9), (26.6, 22.8, 30.6), (26.6, 22.8, 30.6)]),
        "random question": (VERMIL, [base, (30.8, 25.0, 34.5), (29.9, 25.4, 34.2), (31.1, 27.1, 34.4)]),
        "hindsight (not achievable)": (GREEN, [base, (12.5, 10.7, 16.7), (11.7, 9.3, 13.7), (11.7, 9.3, 13.7)]),
    }
    for k, (c, v) in pol.items():
        off = {"never ask": -0.06, "ask when uncertain": -0.02, "random question": 0.02, "hindsight (not achievable)": 0.06}[k]
        a1.errorbar([b + off for b in B], [t[0] for t in v], yerr=err(v), color=c, marker="o", ms=5, capsize=3, lw=1.6, label=k, ls="--" if "hind" in k else "-")
    a1.set_xticks(B); a1.set_xlabel("questions allowed per item"); a1.set_ylabel("median kcal error (%)")
    a1.set_ylim(0, 42); a1.legend(loc="lower left", fontsize=8.5)
    a1.set_title("Kcal error vs questions (MF3D held-out, MED noise)")
    f0 = [(5.31, 0.00, 12.80), (12.46, 6.15, 21.41)]
    f1 = [(-0.63, -5.37, 4.67), (1.80, -2.81, 8.36)]
    x = range(2); w = 0.38
    a2.bar([i - w / 2 for i in x], [v[0] for v in f0], w, yerr=err(f0), color=VERMIL, capsize=3, label="F0: typed name overrides", error_kw={"lw": 1})
    a2.bar([i + w / 2 for i in x], [v[0] for v in f1], w, yerr=err(f1), color=BLUE, capsize=3, label="F1: generic-word guard (adopted)", error_kw={"lw": 1})
    for i in x:
        label(a2, i - w / 2, f0[i][2] + 0.6, f"{f0[i][0]:+.1f}")
        label(a2, i + w / 2, f1[i][2] + 0.6, f"{f1[i][0]:+.1f}")
    a2.axhline(0, color="black", lw=0.8)
    a2.set_xticks(list(x)); a2.set_xticklabels(["MED noise", "HIGH noise"]); a2.set_ylim(-10, 30)
    a2.set_ylabel("kcal error vs never asking (points)"); a2.legend(loc="upper left", fontsize=8)
    a2.set_title("Typed-name fusion (held-out)")
    fig.tight_layout()
    save(fig, "fig_e_clarification.png")


# f. wrong-name detector AUROC (user_hints/NAMING_RESULTS.md, PLATED_NAMING_RESULTS.md)
def fig_f():
    groups = ["MF3D dev\n(139, out-of-fold)", "MF3D held-out\n(151)", "Plated dev\n(336 names, no refit)"]
    base = [(0.732, 0.627, 0.823), (0.739, None, None), (0.593, 0.530, 0.652)]
    new = [(0.791, 0.698, 0.871), (0.811, 0.718, 0.888), (0.575, 0.495, 0.645)]
    bar = [0.832, 0.789, None]
    fig, ax = plt.subplots(figsize=(W, 4.2))
    x = range(3); w = 0.34
    for off, vals, c, lab in [(-w / 2, base, GREY, "baseline (MF3D: B0 features; plated: vote share)"), (w / 2, new, BLUE, "new signals (S_34 detector)")]:
        ys = [v[0] for v in vals]
        ax.bar([i + off for i in x], ys, w, color=c, label=lab)
        for i, v in enumerate(vals):
            if v[1] is not None:
                ax.errorbar(i + off, v[0], yerr=[[v[0] - v[1]], [v[2] - v[0]]], color="black", capsize=3, lw=1)
            label(ax, i + off + 0.0, (v[2] if v[2] else v[0]) + 0.012, f"{v[0]:.3f}")
    for i, b in enumerate(bar):
        if b:
            ax.plot([i + w / 2 - w * 0.6, i + w / 2 + w * 0.6], [b, b], color=VERMIL, lw=2.5, label="pre-registered bar" if i == 0 else None)
    ax.axhline(0.5, color="black", lw=0.8, ls=":"); ax.text(2.45, 0.505, "chance", fontsize=8, ha="right", va="bottom")
    ax.set_ylim(0.4, 1.15); ax.set_yticks([0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]); ax.set_xticks(list(x)); ax.set_xticklabels(groups)
    ax.set_ylabel("AUROC for flagging a wrong name"); ax.legend(loc="upper right", fontsize=8.5)
    ax.set_title("Wrong-name detector: works on MF3D, does not transfer to plated scenes")
    fig.tight_layout()
    save(fig, "fig_f_detector.png")


# g. v6 confirmatory test (seg_upgrade/v6/cmp_C1_vs_C0.json, cmp_C3_vs_C1.json, PREREG.md results section)
def fig_g():
    arms = ["C0\nmain path", "C1\nprompt", "C3\nC1+LoRA"]
    strict = [(73.76, 61.32, 100.0), (34.81, 30.78, 42.73), (35.95, 29.45, 42.30)]
    dish = [(15.66, 11.41, 19.79), (12.77, 10.16, 17.01), (13.63, 10.40, 17.62)]
    cols = [GREY, BLUE, GREEN]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 4.3))
    for ax, vals, yl, ttl, top in ((a1, strict, "strict median per-item volume error (%)", "Per-item error, fresh v6 (150 scenes)", 112),
                                   (a2, dish, "median dish-total volume error (%)", "Dish-total error", 24)):
        ax.bar(range(3), [v[0] for v in vals], yerr=err(vals), color=cols, capsize=4, width=0.6, error_kw={"lw": 1.2})
        for i, v in enumerate(vals):
            label(ax, i, v[2] + top * 0.015, f"{v[0]:.1f}")
        ax.set_xticks(range(3)); ax.set_xticklabels([a if ax is a1 else a.split("\n")[0] for a in arms])
        ax.set_ylabel(yl); ax.set_ylim(0, top); ax.set_title(ttl)
    fig.tight_layout()
    save(fig, "fig_g_v6.png")


if __name__ == "__main__":
    for f in (fig_a, fig_b, fig_c, fig_d, fig_e, fig_f, fig_g):
        f()
    print("wrote figures to", OUT)
