"""Arm G: sequential Bayesian evidence fusion over the views of a 3D instance (docs/NAME_3D.md A4).  CPU, numpy.

    python -m eval.name3d_bayes --data DATA --b0 B0 --n3d N3D --views views_siglip2_so400m.npz --perview q8_dev.npz --out OUT [--split dev]

State: posterior over the V1 vocabulary (2404 labels), uniform prior; per view t (information order) in log space
    log p_t(l) = log p_(t-1)(l) + w_t * [ s_t(l) / tau + kappa * c_t(l) ] + const
    s_t = cosine(SigLIP 2 So400m view embedding, label text embedding)       c_t = bge-large cosine(open single-view VLM name of view t, label)
    w_t = q_t * (1 - rho_t)      q_t = vf_t * (0.5 if border) * area_t / max area       rho_t = max over earlier views of clip(cos(e~_t, e~_j), 0, 1)  (e~ = embedding - split mean)
Views enter in the greedy information order (first the highest q, then argmax q_i * (1 - max_(j used) rho_ij)).  tau, kappa are fitted on the EVEN-numbered DEV scenes (GT condition,
mean NLL of the true label) and checked on the odd-numbered scenes.  Writes OUT/names_G.json (arms G1.img / G1.vlm / G1.both + ablations; the format eval.name3d_score reads),
OUT/g_results.json and OUT/g_report.md (accuracy, NLL, Brier, ECE, reliability, stopping curves, flagging).  The expected-kcal analysis (G3) is eval.name3d_bayes_kcal.
"""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np

from eval import cropname_core as C
from eval.name3d_score import Boot, mcnemar

TAUS = (0.003, 0.005, 0.01, 0.02, 0.05)
KAPPAS = (2.0, 5.0, 10.0, 20.0, 40.0)
THETAS = (0.5, 0.7, 0.9)


# ------------------------------------------------------------------ vocabulary tables
class Vocab:
    def __init__(self, labels: list[str]):
        self.labels = labels
        self.norm = [C.norm_name(x) for x in labels]
        nid: dict[str, int] = {}
        self.nid = np.array([nid.setdefault(n, len(nid)) for n in self.norm])
        keys = [C.price_key(x) for x in labels]
        rid: dict[str, int] = {}
        self.row = np.array([(-1 if k["row"] is None else rid.setdefault(k["row"], len(rid))) for k in keys])
        self.kcal = np.array([np.nan if k["kcal_g"] is None else k["kcal_g"] for k in keys], float)
        self.rho = np.array([k["rho"] for k in keys], float)

    def eq_row(self, a: int) -> np.ndarray:
        """eq[b] = answering label a counts as price-correct if the truth were label b (the asymmetric rule of eval.cropname_core.match_level)."""
        same_row = (self.row == self.row[a]) & (self.row[a] >= 0)
        same_norm = self.nid == self.nid[a]
        ck = ~np.isnan(self.kcal) & ~np.isnan(self.kcal[a]) & (np.abs(self.kcal[a] - self.kcal) <= 0.15 * np.abs(self.kcal))
        cr = np.abs(self.rho[a] - self.rho) <= 0.15 * np.abs(self.rho)
        return same_row | same_norm | (ck & cr)

    def truth_vecs(self, name: str):
        """(exact class, price-correct set) of V1 labels for a true name: label correct for `exact` iff its normalised form equals the truth's; for `price` iff match_level says so."""
        tn = C.norm_name(name)
        ex = np.array([n == tn for n in self.norm])
        pr = np.array([C.match_level(x, name)["price"] for x in self.labels])
        return ex, pr


# ------------------------------------------------------------------ per-instance evidence
def softmax(x: np.ndarray) -> np.ndarray:
    z = x - x.max()
    e = np.exp(z)
    return e / e.sum()


def view_weights(q: np.ndarray, rho: np.ndarray, order: list[int], deflate: bool = True, use_q: bool = True) -> np.ndarray:
    w = np.zeros(len(order))
    for t, i in enumerate(order):
        r = max((rho[i, j] for j in order[:t]), default=0.0) if deflate else 0.0
        w[t] = (q[i] if use_q else 1.0) * (1.0 - r)
    return w


def info_order(q: np.ndarray, rho: np.ndarray) -> list[int]:
    """Greedy information proxy: highest quality first, then the view maximising q_i * (1 - max similarity to the views already used)."""
    left, used = list(range(len(q))), []
    while left:
        j = max(left, key=lambda i: q[i] * (1.0 - max((rho[i, u] for u in used), default=0.0)))
        used.append(j)
        left.remove(j)
    return used


def log_post(sim_img, sim_txt, w, order, tau, kappa, img=True, vlm=True, upto=None):
    lp = np.zeros(sim_img.shape[1])
    for t, i in enumerate(order[: upto if upto is not None else len(order)]):
        if img:
            lp += w[t] * sim_img[i] / tau
        if vlm:
            lp += w[t] * kappa * sim_txt[i]
    return lp


class Inst:
    __slots__ = ("src", "scene", "key", "img", "txt", "q", "rho", "order", "w", "n_views", "truth")


def load_instances(views_npz, perview_npz, n3d: Path, srcs=("gt", "sam")) -> list[Inst]:
    V, P = np.load(views_npz), np.load(perview_npz)
    keys = [k for k in V.files if k.endswith("|n5|sim")]
    embs = {k.replace("|sim", "|emb"): V[k.replace("|sim", "|emb")].astype(np.float32) for k in keys}
    mean = np.concatenate(list(embs.values())).mean(0)
    out = []
    for k in keys:
        src, scene, key, _, _ = k.split("|")
        if src not in srcs or f"{src}|{scene}|{key}|sim" not in P.files:
            continue
        meta = json.loads((n3d / src / scene / "meta.json").read_text())["instances"][key]
        views = meta["views"]
        I = Inst()
        I.src, I.scene, I.key = src, scene, key
        I.img = V[k].astype(np.float32)
        I.txt = P[f"{src}|{scene}|{key}|sim"].astype(np.float32)
        n = I.img.shape[0]
        I.n_views = n
        area = np.array([v["area"] for v in views[:n]], float)
        I.q = np.array([v["vf"] * (0.5 if v["border"] else 1.0) for v in views[:n]]) * area / area.max()
        e = embs[k.replace("|sim", "|emb")] - mean
        e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-9
        I.rho = np.clip(e @ e.T, 0.0, 1.0)
        I.order = info_order(I.q, I.rho)
        I.w = view_weights(I.q, I.rho, I.order)
        out.append(I)
    return out


# ------------------------------------------------------------------ metrics
def nll_of(p: np.ndarray, ex: np.ndarray) -> float:
    return float(-np.log(max(p[ex].sum(), 1e-12)))


def ece(conf: np.ndarray, ok: np.ndarray, bins: int = 5, equal_mass: bool = True):
    conf, ok = np.asarray(conf, float), np.asarray(ok, float)
    if len(conf) == 0:
        return float("nan"), []
    if equal_mass:
        idx = np.array_split(np.argsort(conf), bins)
    else:
        edges = np.linspace(0, 1, bins + 1)
        b = np.clip(np.digitize(conf, edges[1:-1]), 0, bins - 1)
        idx = [np.flatnonzero(b == i) for i in range(bins)]
    tab, e = [], 0.0
    for ix in idx:
        if len(ix):
            tab.append({"n": int(len(ix)), "conf": float(conf[ix].mean()), "acc": float(ok[ix].mean())})
            e += len(ix) / len(conf) * abs(conf[ix].mean() - ok[ix].mean())
    return float(e), tab


def auroc(score: np.ndarray, positive: np.ndarray) -> float:
    """P(score of a random positive > score of a random negative) (ties 0.5)."""
    s, y = np.asarray(score, float), np.asarray(positive, bool)
    if y.sum() == 0 or (~y).sum() == 0:
        return float("nan")
    pos, neg = s[y], s[~y]
    return float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()) / (len(pos) * len(neg)))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--b0", type=Path, required=True)
    ap.add_argument("--n3d", type=Path, required=True)
    ap.add_argument("--views", type=Path, required=True)
    ap.add_argument("--perview", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--split", default="dev")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    C.setup_pricing(a.data / "kcal_merged.json")
    sd = C.read_list(a.data)
    scenes = [s for s in sorted(sd) if C.is_dev(s) == (a.split == "dev")]
    rows = {s: C.scene_rows(a.data, s, sd[s]) for s in scenes}
    voc = Vocab(json.loads((a.b0 / "vocab.json").read_text())["table"])
    insts = load_instances(a.views, a.perview, a.n3d)
    # truth per instance (GT condition: key = gid; SAM: key = representing item); instances that represent no GT item have no truth
    for I in insts:
        I.truth = None
        for g, r in rows[I.scene]["rows"].items():
            if (I.src == "gt" and str(g) == I.key) or (I.src == "sam" and r["item"] is not None and str(r["item"]) == I.key):
                I.truth = (g, r["name"])
    tcache: dict[str, tuple] = {}

    def tv(name):
        if name not in tcache:
            tcache[name] = voc.truth_vecs(name)
        return tcache[name]

    even = lambda I: int(I.scene[1:]) % 2 == 0
    # ---------------------------------------------------------------- fit tau / kappa on the even GT scenes
    fit = [I for I in insts if I.src == "gt" and I.truth and even(I) and tv(I.truth[1])[0].any()]

    def mean_nll(tau, kappa, img, vlm, sel):
        return float(np.mean([nll_of(softmax(log_post(I.img, I.txt, I.w, I.order, tau, kappa, img, vlm)), tv(I.truth[1])[0]) for I in sel]))

    grid_img = {t: mean_nll(t, 0.0, True, False, fit) for t in TAUS}
    grid_vlm = {k: mean_nll(1.0, k, False, True, fit) for k in KAPPAS}
    grid_both = {(t, k): mean_nll(t, k, True, True, fit) for t, k in itertools.product(TAUS, KAPPAS)}
    best_img = min(grid_img, key=lambda t: (grid_img[t], -t))
    best_vlm = min(grid_vlm, key=lambda k: (grid_vlm[k], k))
    best_both = min(grid_both, key=lambda tk: (grid_both[tk], -tk[0], tk[1]))
    params = {"G1.img": {"tau": best_img, "kappa": 0.0, "img": True, "vlm": False}, "G1.vlm": {"tau": 1.0, "kappa": best_vlm, "img": False, "vlm": True},
              "G1.both": {"tau": best_both[0], "kappa": best_both[1], "img": True, "vlm": True}}
    # ---------------------------------------------------------------- arms (names, posteriors)
    names: dict = {"gt": {}, "sam": {}}
    post: dict = {}
    variants = dict(params)
    pb = params["G1.both"]
    variants["G1x.both.noDeflation"] = {**pb, "deflate": False}
    variants["G1x.both.noQuality"] = {**pb, "use_q": False}
    variants["G1x.both.equalWeights"] = {**pb, "deflate": False, "use_q": False}
    variants["G1x.both.fixedOrder"] = {**pb, "fixed_order": True}
    for arm, pr in variants.items():
        for I in insts:
            order = list(range(I.n_views)) if pr.get("fixed_order") else I.order
            w = view_weights(I.q, I.rho, order, pr.get("deflate", True), pr.get("use_q", True))
            p = softmax(log_post(I.img, I.txt, w, order, pr["tau"], pr["kappa"], pr["img"], pr["vlm"]))
            top = np.argsort(-p)[:10]
            post[(arm, I.src, I.scene, I.key)] = (top, p[top], p)
            names[I.src].setdefault(arm, {}).setdefault(I.scene, {})[I.key] = voc.labels[top[0]]
            # decision-theoretic variant (not pre-declared): the answer maximising the expected price-correctness
            if arm == "G1.both":
                cand = top[:10]
                best = max(cand, key=lambda a_: float((voc.eq_row(int(a_)) * p).sum()))
                names[I.src].setdefault("G1x.both.bayesdec", {}).setdefault(I.scene, {})[I.key] = voc.labels[int(best)]
    # ---------------------------------------------------------------- metrics per arm / half / source
    res: dict = {"params": params, "fit": {"n_items": len(fit), "nll_img": {str(k): v for k, v in grid_img.items()}, "nll_vlm": {str(k): v for k, v in grid_vlm.items()},
                                           "nll_both": {f"{k[0]}|{k[1]}": v for k, v in grid_both.items()}}, "arms": {}, "calibration": {}, "stopping": {}}

    def evaluate(arm, sel, label_conf: bool = False):
        ex_ok, pr_ok, hit10_ex, hit10_pr, nll, brier, conf_ex, conf_pr = [], [], [], [], [], [], [], []
        for I in sel:
            ex, pr = tv(I.truth[1])
            top, ptop, p = post[(arm, I.src, I.scene, I.key)]
            a0 = int(top[0])
            ex_ok.append(bool(ex[a0]))
            pr_ok.append(bool(pr[a0]))
            hit10_ex.append(bool(ex[top].any()))
            hit10_pr.append(bool(pr[top].any()))
            if ex.any():
                nll.append(nll_of(p, ex))
            conf_ex.append(float(p[voc.nid == voc.nid[a0]].sum()))
            conf_pr.append(float((voc.eq_row(a0) * p).sum()))
            brier.append((conf_pr[-1] - float(pr[a0])) ** 2)
        e_ex, t_ex = ece(conf_ex, ex_ok)
        e_pr, t_pr = ece(conf_pr, pr_ok)
        return {"n": len(sel), "exact": float(np.mean(ex_ok)), "price": float(np.mean(pr_ok)), "hit10_exact": float(np.mean(hit10_ex)), "hit10_price": float(np.mean(hit10_pr)),
                "nll": float(np.mean(nll)) if nll else float("nan"), "brier_price": float(np.mean(brier)),
                "ece_exact": e_ex, "ece_price": e_pr, "rel_exact": t_ex, "rel_price": t_pr,
                "ece_price_w10": ece(conf_pr, pr_ok, 10, False)[0], "conf_price": conf_pr, "ok_price": pr_ok}

    for src in ("gt", "sam"):
        for arm in list(variants) + ["G1x.both.bayesdec"]:
            if arm == "G1x.both.bayesdec":
                continue
            for half, f in (("even", even), ("odd", lambda I: not even(I)), ("all", lambda I: True)):
                sel = [I for I in insts if I.src == src and I.truth and f(I)]
                if sel:
                    r = evaluate(arm, sel)
                    res["arms"].setdefault(src, {}).setdefault(arm, {})[half] = {k: v for k, v in r.items() if k not in ("conf_price", "ok_price")}
    # ---------------------------------------------------------------- G2: stopping (GT, odd and all), G1.both and G1.img
    for arm in ("G1.both", "G1.img", "G1.vlm"):
        pr = params[arm]
        for src in ("gt", "sam"):
            sel = [I for I in insts if I.src == src and I.truth]
            curves = {t: {"price": [], "exact": [], "conf": [], "top": []} for t in range(1, 6)}
            changes = []
            for I in sel:
                ex, prc = tv(I.truth[1])
                tops, step = [], {}
                for t in range(1, I.n_views + 1):
                    p = softmax(log_post(I.img, I.txt, I.w, I.order, pr["tau"], pr["kappa"], pr["img"], pr["vlm"], upto=t))
                    a0 = int(np.argmax(p))
                    tops.append(a0)
                    step[t] = (bool(prc[a0]), bool(ex[a0]), float((voc.eq_row(a0) * p).sum()), a0)
                for t in range(1, 6):                               # instances with fewer than 5 views keep their last state
                    pz, ez, cz, az = step[min(t, I.n_views)]
                    curves[t]["price"].append(pz)
                    curves[t]["exact"].append(ez)
                    curves[t]["conf"].append(cz)
                    curves[t]["top"].append(az)
                last = tops[-1]
                changes.append(next(t for t in range(1, len(tops) + 1) if all(x == last for x in tops[t - 1:])))
            stop = {}
            for th in THETAS:
                used, okp, oke = [], [], []
                for n_i, I in enumerate(sel):
                    t_stop = next((t for t in range(1, 6) if curves[t]["conf"][n_i] >= th), 5)
                    used.append(min(t_stop, I.n_views))
                    okp.append(curves[t_stop]["price"][n_i])
                    oke.append(curves[t_stop]["exact"][n_i])
                stop[str(th)] = {"mean_views": float(np.mean(used)), "price": float(np.mean(okp)), "exact": float(np.mean(oke)),
                                 "open_calls_per_instance": 0.0 if arm == "G1.img" else float(np.mean(used))}
            res["stopping"].setdefault(arm, {})[src] = {"by_views": {str(t): {"price": float(np.mean(v["price"])), "exact": float(np.mean(v["exact"])), "mean_conf": float(np.mean(v["conf"]))} for t, v in curves.items() if v["price"]},
                                                        "views_until_top1_final": {"mean": float(np.mean(changes)), "dist": {str(k): int(np.sum(np.array(changes) == k)) for k in range(1, 6)}}, "threshold_stop": stop,
                                                        "full_5_views_price": float(np.mean(curves[5]["price"])) if curves[5]["price"] else None, "n": len(sel)}
    # ---------------------------------------------------------------- flagging (price-wrong top-1, G1.both): flag the 20 % lowest-confidence items
    for src in ("gt", "sam"):
        for half, f in (("odd", lambda I: not even(I)), ("all", lambda I: True)):
            sel = [I for I in insts if I.src == src and I.truth and f(I)]
            if not sel:
                continue
            r = evaluate("G1.both", sel)
            conf, ok = np.array(r["conf_price"]), np.array(r["ok_price"], bool)
            wrong = ~ok
            thr = np.quantile(conf, 0.2)
            flag = conf <= thr
            res["calibration"].setdefault(src, {})[half] = {"n": len(sel), "wrong_rate": float(wrong.mean()), "flag_rate": float(flag.mean()), "precision": float((wrong & flag).sum() / max(flag.sum(), 1)),
                                                             "recall": float((wrong & flag).sum() / max(wrong.sum(), 1)), "auroc_wrong": auroc(1 - conf, wrong), "ece_price": r["ece_price"],
                                                             "rel_price": r["rel_price"], "brier_price": r["brier_price"]}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "names_G.json").write_text(json.dumps(names))
    (a.out / "g_results.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "posteriors_top10.json").write_text(json.dumps({"|".join(k): {"labels": [voc.labels[int(i)] for i in v[0]], "p": [float(x) for x in v[1]]} for k, v in post.items() if k[0] == "G1.both"}))
    f1 = lambda x: f"{x * 100:.1f}"
    L = ["# Arm G: sequential Bayesian view fusion (DEV)", "", f"fitted on {len(fit)} even-scene GT items: G1.img tau {best_img}, G1.vlm kappa {best_vlm}, G1.both tau {best_both[0]} kappa {best_both[1]}", "",
         "| src | arm | half | n | top-1 price | top-1 exact | hit@10 price | hit@10 exact | NLL | Brier(price) | ECE price (5 eq-mass) | ECE exact |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for src, arms in res["arms"].items():
        for arm, halves in arms.items():
            for half, r in halves.items():
                L.append(f"| {src} | {arm} | {half} | {r['n']} | {f1(r['price'])} | {f1(r['exact'])} | {f1(r['hit10_price'])} | {f1(r['hit10_exact'])} | {r['nll']:.2f} | {r['brier_price']:.3f} | {r['ece_price']:.3f} | {r['ece_exact']:.3f} |")
    L += ["", "## Calibration / flagging (G1.both, top-1 price)", "", "| src | half | n | wrong rate | flag rate | precision | recall | AUROC | ECE | Brier |", "|---|---|---|---|---|---|---|---|---|---|"]
    for src, halves in res["calibration"].items():
        for half, r in halves.items():
            L.append(f"| {src} | {half} | {r['n']} | {f1(r['wrong_rate'])} | {f1(r['flag_rate'])} | {f1(r['precision'])} | {f1(r['recall'])} | {r['auroc_wrong']:.3f} | {r['ece_price']:.3f} | {r['brier_price']:.3f} |")
        for half, r in halves.items():
            L += ["", f"reliability (price) {src} {half}: " + "; ".join(f"n={b['n']} conf {b['conf']:.2f} acc {b['acc']:.2f}" for b in r["rel_price"])]
    L += ["", "## Stopping", ""]
    for arm, d in res["stopping"].items():
        for src, r in d.items():
            byv = ", ".join("%s: %s" % (k, f1(v["price"])) for k, v in r["by_views"].items())
            ths = "; ".join("theta %s: %.2f views, price %s, exact %s" % (th, s["mean_views"], f1(s["price"]), f1(s["exact"])) for th, s in r["threshold_stop"].items())
            L.append("- %s %s (n=%d): price by views %s; views until top-1 final: mean %.2f dist %s; %s" % (arm, src, r["n"], byv, r["views_until_top1_final"]["mean"], r["views_until_top1_final"]["dist"], ths))
    (a.out / "g_report.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:60]))


if __name__ == "__main__":
    main()
