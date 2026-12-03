"""H6 data: per-scene samples for the heatmap-conditioned per-food volume estimators (docs/HEATMAP_CONSENSUS.md, Part B).  numpy + scipy only; runs locally (DEV, TEST) and on the cluster (nightgen).

    python -m eval.heat_h6_data build --field F --runs RUNDIR --gtinfo GTINFO.json --manifest M.json --list LIST --set-name segbench --out OUT.pkl [--frozen frozen.json]

Per scene one record (everything GT-free except keys prefixed `gt_` / `y_`, which are LABELS and scoring only):
  inst : list of kept baseline instances with their feature vector F (GT-free; heatmap statistics of the instance's own and neighbouring points, the frozen pipeline volume,
         the Part-A (A1) assigned name) and labels y_logratio = ln(target / pipeline volume) (target = GT volume of the GT item(s) the instance owns, rm_match), gt_name.
  names: per (scene, oracle name) record: GT volume (scored items), A1 pipeline volume sum, H2 soft volume, heatmap-weighted statistics (soft and hard-mask variants) = GBM-F features.
  cloud: fixed-size (<= NPT) sample of the heat ROI with the per-point channels of the point / height-map models.
The heatmap used is the FROZEN phase-1 H2 posterior (rescale on, beta 3, c_t 0.3, eps 0.02, foreground t0.3); the names are the frozen A1 assignment of Part A.
"""
from __future__ import annotations

import argparse
import json
import pickle
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from eval import heat_core as H
from eval import heat_name as N
from eval import heat_volume as HV

NPT = 1536
NFG = 1024
H2CFG = {"beta": 3.0, "rescale": True, "fg": "t0.3", "method": "col"}
INST_FEATS = ["ln_pipe", "ln_env", "foot", "height", "ln_npts", "share_scene", "share_name", "n_same", "ratio_h2_pipe", "c_k", "n_inst", "n_slots", "K", "ln_corr_total",
              "plane_mode", "bowl", "q_own", "p_def_own", "q_rival", "q_bg", "ent", "frac_arg", "margin_A1", "nb_q_own", "nb_q_bg", "nb_frac_other", "contact6", "contact12", "mean_hdish"]
NAME_FEATS = ["c_k", "K", "n_total", "ln_corr_total", "ln_h2", "h2_frac", "ln_unit", "n_eff_frac", "foot_soft", "h_mean", "h_std", "h_p90", "contact", "ent", "bg", "ln_pipe_A1", "n_inst_A1",
              "ln_pipe_own", "plane_mode", "bowl"]
HARD_FEATS = ["ln_pipe_own", "n_hard_frac", "h_mean_hard", "h_std_hard", "h_p90_hard", "foot_hard"]


def _wstats(h: np.ndarray, w: np.ndarray) -> tuple[float, float, float]:
    ws = w.sum()
    if ws <= 1e-9:
        return 0.0, 0.0, 0.0
    m = float((w * h).sum() / ws)
    sd = float(np.sqrt(max((w * (h - m) ** 2).sum() / ws, 0.0)))
    o = np.argsort(h)
    cw = np.cumsum(w[o]) / ws
    p90 = float(h[o][min(np.searchsorted(cw, 0.9), len(h) - 1)])
    return m, sd, p90


def build_scene(sd: N.SceneData, V: dict, a1: dict, rng: np.random.Generator) -> dict | None:
    Z = sd.Z
    K = len(sd.names)
    ids = sorted(sd.items)
    if not ids:
        return None
    st = N.instance_stats(sd, a1)
    S, st = N.evidence_matrix(sd, a1, st)
    assign, dg = N.solve(sd, S, st, a1)
    fgkey = H2CFG["fg"]
    used = int(V.get(f"{fgkey}__used", 0)) if f"{fgkey}__used" in V else 0
    fg = V[f"{fgkey}__fg_roi"].astype(bool) if used else sd.fg.copy()
    qfull = HV.posterior_cfg(Z, {**HV.DEFAULT, **{k: H2CFG[k] for k in ("beta", "rescale")}}, fg)
    qn = H.food_names(qfull).astype(np.float64)
    pbg = qfull[:, -1].astype(np.float64)
    pdef = Z["p"].astype(np.float64)
    pdn = H.food_names(Z["p"]).astype(np.float64)
    alloc = HV.scene_alloc(Z, V, None, H2CFG) if used else None
    corr = float(alloc["tot"]) if alloc else float(sum(it["vol"] for it in sd.items.values()))
    h2 = {n: (alloc["est"].get(n, 0.0) if alloc else 0.0) for n in sd.names}
    plane_mode = float(str(V.get(f"{fgkey}__mode", "carve")) == "plane") if used else 0.0
    bowl = float(sd.meta.get("container_pred") not in (None, "plane"))
    X = Z["xyz"].astype(np.float64)
    hd = Z["h_dish"].astype(np.float64)
    ent = Z["entropy"].astype(np.float64)
    lab = sd.lab_roi
    n_roi = len(X)
    # neighbour structure on food points
    fgi = np.nonzero(fg | ((lab > 0) & (lab < 252)))[0]
    tree = cKDTree(X[fgi]) if len(fgi) else None
    pip_total = sum(it["vol"] for it in sd.items.values())
    name_of = {}
    for i in ids:
        a = assign.get(i)
        name_of[i] = max(a, key=lambda x: x[1])[0] if a else None
    pip_by_name: dict[str, float] = {}
    n_by_name: dict[str, int] = {}
    for i in ids:
        if name_of[i] is not None:
            pip_by_name[name_of[i]] = pip_by_name.get(name_of[i], 0.0) + sd.items[i]["vol"]
            n_by_name[name_of[i]] = n_by_name.get(name_of[i], 0) + 1
    # hard baseline names -> name index per ROI point
    hard = np.full(n_roi, -1, np.int64)
    for i in ids:
        nm = N.norm(sd.h0_names.get(str(i), ""))
        if nm in sd.names:
            hard[lab == i] = sd.names.index(nm)
    inst_rows = []
    for r, i in enumerate(ids):
        it = sd.items[i]
        nm = name_of[i]
        if nm is None:
            continue
        k = sd.names.index(nm)
        idx = it["idx"]
        row = {"id": i, "name": nm, "gt_name": it["own_name"], "pipe": it["vol"], "target": (it["target_ml"] if it["n_gt"] >= 1 else None), "n_gt": it["n_gt"]}
        if len(idx):
            w = np.minimum(Z["nviews"][idx].astype(np.float64), N.N_VIEW_CAP) / N.N_VIEW_CAP + 1e-6
            ws = w.sum()
            qi = qn[idx]
            riv = np.delete(qi, k, axis=1).max(1) if K > 1 else np.zeros(len(idx))
            q_own = float((w * qi[:, k]).sum() / ws)
            p_def = float((w * pdn[idx][:, k]).sum() / ws)
            q_riv = float((w * riv).sum() / ws)
            q_bg = float((w * pbg[idx]).sum() / ws)
            e = float((w * ent[idx]).sum() / ws)
            fa = float((w * (qi.argmax(1) == k)).sum() / ws)
            mh = float((w * hd[idx]).sum() / ws)
            Pi = X[idx]
            if tree is not None:
                dd, jj = tree.query(Pi, k=16, distance_upper_bound=0.012)
                dd, jj = np.asarray(dd), np.asarray(jj)
                ok = np.isfinite(dd)
                jglob = np.where(ok, fgi[np.minimum(jj, len(fgi) - 1)], -1)
                other = ok & (lab[np.where(ok, jglob, 0)] != i)
                nb_idx = np.unique(jglob[other])
                c12 = float(other.any(1).mean())
                c6 = float((other & (dd < 0.006)).any(1).mean())
            else:
                nb_idx, c6, c12 = np.zeros(0, int), 0.0, 0.0
            if len(nb_idx):
                nb_q = float(qn[nb_idx, k].mean())
                nb_bg = float(pbg[nb_idx].mean())
                nb_other = float(((lab[nb_idx] > 0) & (lab[nb_idx] < 252)).mean())
            else:
                nb_q, nb_bg, nb_other = 0.0, 1.0, 0.0
        else:
            q_own = p_def = q_riv = q_bg = e = fa = mh = nb_q = nb_bg = nb_other = c6 = c12 = 0.0
        srt = np.sort(S[r])[::-1]
        margin = float(S[r, k] - (srt[1] if len(srt) > 1 and srt[0] == S[r, k] else srt[0])) if K > 1 else 0.0
        pn = pip_by_name.get(nm, it["vol"])
        row["F"] = [np.log(max(it["vol"], 1e-3)), np.log(max(it["env"], 1e-3)), float(it["foot"] or 0.0), float(it["height"] or 0.0), np.log(max(len(idx), 1)), it["vol"] / max(pip_total, 1e-6), it["vol"] / max(pn, 1e-6),
                    n_by_name.get(nm, 1), h2.get(nm, 0.0) / max(pn, 1e-6), sd.counts[k], len(ids), sum(sd.counts), K, np.log(max(corr, 1e-3)), plane_mode, bowl, q_own, p_def, q_riv, q_bg, e, fa, margin,
                    nb_q, nb_bg, nb_other, c6, c12, mh]
        inst_rows.append(row)
    # per-name records
    name_rows = []
    fgm = fg & (np.arange(n_roi) >= 0)
    nf = max(int(fgm.sum()), 1)
    for k, nm in enumerate(sd.names):
        w = qn[:, k] * fgm
        wh = ((hard == k) & fgm).astype(np.float64)
        n_eff = float(w.sum())
        hm, hs, hp = _wstats(hd[fgm], w[fgm]) if fgm.any() else (0, 0, 0)
        hmh, hsh, hph = _wstats(hd[fgm], wh[fgm]) if fgm.any() else (0, 0, 0)
        riv = np.delete(qn, k, axis=1).max(1) if K > 1 else np.zeros(n_roi)
        contact = float((w * (riv > 0.3)).sum() / max(n_eff, 1e-9))
        row = {"name": nm, "gt": sd.gt_names.get(nm, 0.0),
               "F": [sd.counts[k], K, sum(sd.counts), np.log(max(corr, 1e-3)), np.log(max(h2[nm], 1e-3)), h2[nm] / max(corr, 1e-6), np.log(N.UNIT_G.get(nm, 60.0)), n_eff / nf, float(((qn[:, k] > 0.5) & fgm).sum() / nf),
                      hm, hs, hp, contact, float((w * ent).sum() / max(n_eff, 1e-9)), float((w * pbg).sum() / max(n_eff, 1e-9)), np.log(max(pip_by_name.get(nm, 0.0), 1e-3)), n_by_name.get(nm, 0),
                      np.log(max(sum(it["vol"] for it in sd.items.values() if it["name_own"] == nm), 1e-3)), plane_mode, bowl],
               "FH": [np.log(max(sum(it["vol"] for it in sd.items.values() if it["name_own"] == nm), 1e-3)), float(wh.sum() / nf), hmh, hsh, hph, float(wh.sum() / nf)],
               "pipe_A1": pip_by_name.get(nm, 0.0), "h2": h2[nm], "count": sd.counts[k],
               "pipe_oracle": float(sum(it["vol"] for it in sd.items.values() if (it["own_name"] or (it["name_own"] if it["name_own"] in sd.names else None)) == nm))}
        name_rows.append(row)
    # cloud sample (channels documented in the module doc)
    foodidx = np.nonzero(fgm | ((lab > 0) & (lab < 252)))[0]
    pick_fg = rng.choice(foodidx, min(NFG, len(foodidx)), replace=False) if len(foodidx) else np.zeros(0, int)
    rest = np.setdiff1d(np.arange(n_roi), foodidx)
    pick_bg = rng.choice(rest, min(NPT - len(pick_fg), len(rest)), replace=False) if len(rest) else np.zeros(0, int)
    pick = np.concatenate([pick_fg, pick_bg]).astype(int)
    wv = np.where(fgm[pick], corr / nf, 0.0)
    scale_fg = float(len(foodidx) / max(len(pick_fg), 1))
    cloud = {"local": Z["local"][pick].astype(np.float32), "h_dish": hd[pick].astype(np.float32), "normals": Z["normals"][pick].astype(np.float32), "rgb": Z["rgb"][pick].astype(np.float32) / 255.0,
             "nviews": (Z["nviews"][pick].astype(np.float32) / 24.0), "entropy": ent[pick].astype(np.float32), "qn": qn[pick].astype(np.float32), "pbg": pbg[pick].astype(np.float32),
             "pdef": pdn[pick].astype(np.float32), "hard": hard[pick], "inst": lab[pick].astype(np.int32), "fg": fgm[pick], "wv": (wv * scale_fg).astype(np.float32), "scale_fg": scale_fg}
    return {"scene": sd.scene, "key": sd.key, "meta": sd.meta, "names": sd.names, "counts": sd.counts, "corr": corr, "plane_mode": plane_mode, "inst": inst_rows, "name_rows": name_rows,
            "cloud": cloud, "gt_total": float(sum(g["vol"] for g in sd.gt.values())),
            "assign": {str(i): name_of[i] for i in ids}, "gt_rows": {str(g): {"name": d["name"], "vol": d["vol"], "item": d["item"]} for g, d in sd.gt.items()}}


def build(field: Path, runs: Path, gtinfo: dict, manifest: dict, lines: list[tuple[str, str]], a1: dict, truth: dict | None = None, seed: int = 0, log=print) -> list[dict]:
    rng = np.random.default_rng(seed)
    out = []
    for sset, sc in lines:
        try:
            sd = N.load_scene(field, runs, sc, sset, gtinfo, manifest, (truth or {}).get(sc))
            if sd is None or not sd.items:
                continue
            V = dict(np.load(field / f"{sc}.vol.npz", allow_pickle=False))
            rec = build_scene(sd, V, a1, rng)
            if rec:
                out.append(rec)
        except Exception as e:                                                             # noqa: BLE001
            log(f"FAIL {sc}: {e!r}")
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--field", type=Path, required=True)
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--gtinfo", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--frozen", type=Path, default=None)
    ap.add_argument("--a1", default=None, help="JSON of the A1 config (default: the frozen Part-A A1)")
    ap.add_argument("--truth", type=Path, default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    a1 = json.loads(a.a1) if a.a1 else json.loads(a.frozen.read_text())["A1"]
    lines = [(ln.split("\t")[0], Path(ln.split("\t")[1].strip()).name) for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards]
    recs = build(a.field, a.runs, json.loads(a.gtinfo.read_text()), json.loads(a.manifest.read_text())["scenes"], lines, a1,
                 json.loads(a.truth.read_text()) if a.truth else None)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "wb") as f:
        pickle.dump({"recs": recs, "a1": a1, "inst_feats": INST_FEATS, "name_feats": NAME_FEATS, "hard_feats": HARD_FEATS}, f)
    print("wrote", a.out, len(recs), "scenes")


if __name__ == "__main__":
    main()
