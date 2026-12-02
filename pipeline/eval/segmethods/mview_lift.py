"""Mask-graph consensus 2D->3D lifter (alternative to the covote linker + column partition).

    python -m eval.segmethods.mview_lift --dump DUMP --scan-root DIR --list LIST --manifest MANIFEST --out OUT [--kw JSON] [--variant NAME]

Per scene: fused cloud + depth-only refined poses exactly as run_meal's defaults (cached in OUT/cloud/<scene>.npz), every per-frame mask of the
generic prompt ("food" key of the dump) and of each oracle-name prompt becomes a graph node (eval.segmethods.mview_core), nodes are clustered by
view consensus, every cloud point takes the cluster with the most (weighted) votes, clusters are named by Hungarian assignment with the oracle
per-name counts.  Oracle names / counts come from the manifest only.  Output OUT/<variant>/<scene>.seg.npz (+ .seg.json).

kw (defaults): sources both|names|generic; k "oracle" | null (threshold mode); thr 0.5 (cut rate, threshold mode); tau_obs 0.3; tau_cov 0.7;
min_frames 2; thr_gen 0.3; thr_name 0.2; min_pts 30; max_per_prompt 12; weight "cos" (tokens cos+dist+score); min_share 0.5; min_nvotes 2;
pose_refine true (match the baseline's cloud frame); depth_tol 0.01; subsample 60000 (points used for the graph stage).
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np
from scipy import sparse

from eval.segmethods import mview_core as C

DEFAULTS = dict(sources="both", k="oracle", thr=0.5, tau_obs=0.3, tau_cov=0.7, min_frames=2, thr_gen=0.3, thr_name=0.2, min_pts=30,
                max_per_prompt=12, weight="cos", min_share=0.5, min_nvotes=2, pose_refine=True, depth_tol=0.01, subsample=60000)
GENERIC_KEY = "food"


def load_cloud(sd: Path, cache: Path, use_refine: bool):
    """(Scan with refined poses, pts, normals): the cloud run_meal would fuse for this scan under its default (depth-only pose refine)."""
    from foodscan.loader import Scan
    scan = Scan(sd, poses="arkit")
    if cache.exists():
        z = np.load(cache)
        for f, T in zip(scan.frames, z["T"]):
            f.T_cw = T
        return scan, z["pts"], z["normals"]
    from foodscan import run_meal as RM
    from foodscan.fuse import fuse
    from foodscan.labels import estimate_normals
    if use_refine and len(scan.frames) >= 8:
        from foodscan.pose_refine import pose_refine
        rkw = dict(RM.POSE_REFINE_DEFAULT_KW)
        rkw.pop("use_masks", None)
        rkw.update(w_sil=0.0, rule="depth")
        rkw.pop("w_obj", None)
        P, _ = pose_refine(scan, up_hint=RM.ARKIT_UP, **rkw)
        for f in scan.frames:
            f.T_cw = P[f.index]
    vp = RM.view_policy(scan)
    _, pcd = fuse(scan, voxel=0.0015, stride=vp["stride"], min_conf=vp["min_conf"])
    pts = np.asarray(pcd.points)
    nrm = np.asarray(pcd.normals) if pcd.has_normals() else estimate_normals(pts)
    cache.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache.with_name(cache.name + ".tmp.npz")
    np.savez_compressed(tmp, pts=pts.astype(np.float32), normals=nrm.astype(np.float32), T=np.array([f.T_cw for f in scan.frames]))
    tmp.replace(cache)
    return scan, pts, nrm


class Dump:
    """Random access to a samlift_dump npz."""
    def __init__(self, path: Path):
        self.z = np.load(path, allow_pickle=False)
        self.idx = json.loads(str(self.z["index"]))
        self.pi = {p: i for i, p in enumerate(self.idx["prompts"])}

    def get(self, fi: int, prompt: str):
        f = self.idx["frames"][str(fi)]
        n = f["dets"][prompt]
        h, w = f["hw"]
        k = self.pi[prompt]
        s = self.z[f"s_{fi}_{k}"].astype(np.float32)
        if n == 0:
            return np.zeros((0, h, w), bool), s
        m = np.unpackbits(self.z[f"m_{fi}_{k}"], count=n * h * w).reshape(n, h, w).astype(bool)
        return m, s


def build_nodes(scan, pts, nrm, dump: Dump, sd: Path, names: list[str], kw: dict):
    """Nodes + visibility.  Returns A (n x P csr float32), V weights list (F dense float32 (P,) of visibility weight), frame, prompt idx, score, prompt list."""
    from foodscan.labels import visible_indices
    files = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))
    by_index = {f.index: f for f in scan.frames}
    prompts = []
    if kw["sources"] in ("both", "generic"):
        prompts.append(GENERIC_KEY)
    if kw["sources"] in ("both", "names"):
        prompts += [n for n in names if n in dump.pi and n != GENERIC_KEY]
    P = len(pts)
    rows, cols, frame, pidx, score = [], [], [], [], []
    vis_w = []
    nrows = 0
    for k, fpath in enumerate(files):
        fr = by_index.get(int(fpath.stem))
        w = np.zeros(P, np.float32)
        if fr is None or str(k) not in dump.idx["frames"]:
            vis_w.append(w)
            continue
        hw = dump.idx["frames"][str(k)]["hw"]
        idx, mu, mv, wt = visible_indices(fr, pts, tuple(hw), depth_tol=kw["depth_tol"], min_conf=1, normals=nrm)
        wt = np.asarray(wt, np.float32)
        if "dist" in kw["weight"] and len(idx):
            z = np.linalg.norm(pts[idx] - fr.T_cw[:3, 3], axis=1)
            wt = wt * np.clip(0.35 / np.maximum(z, 1e-3), 0.0, 1.0).astype(np.float32)
        w[idx] = wt
        vis_w.append(w)
        for pi, p in enumerate(prompts):
            ms, ss = dump.get(k, p)
            thr = kw["thr_gen"] if p == GENERIC_KEY else kw["thr_name"]
            for j in np.argsort(-ss)[: kw["max_per_prompt"]]:
                if ss[j] < thr:
                    continue
                inside = ms[j][mv, mu]
                if inside.sum() < kw["min_pts"]:
                    continue
                sel = idx[inside]
                rows.append(np.full(len(sel), nrows, np.int32))
                cols.append(sel.astype(np.int32))
                frame.append(k)
                pidx.append(pi)
                score.append(float(ss[j]))
                nrows += 1
    A = sparse.csr_matrix((np.ones(sum(len(c) for c in cols), np.float32), (np.concatenate(rows) if rows else np.zeros(0, np.int32),
                                                                         np.concatenate(cols) if cols else np.zeros(0, np.int32))), shape=(nrows, P))
    return A, vis_w, np.array(frame, int), np.array(pidx, int), np.array(score, np.float32), prompts


def segment_scene(sd: Path, dump_path: Path, items: list[dict], out_dir: Path, scene: str, kw: dict):
    t0 = time.time()
    scan, pts, nrm = load_cloud(sd, out_dir.parent / "cloud" / f"{scene}{'' if kw['pose_refine'] else '_nr'}.npz", bool(kw["pose_refine"]))
    names_all = [str(i["name"]) for i in items]
    uniq = sorted(set(names_all))
    counts = [names_all.count(n) for n in uniq]
    K = len(names_all)
    dump = Dump(dump_path)
    A, vis_w, frame, pidx, score, prompts = build_nodes(scan, pts, nrm, dump, sd, uniq, kw)
    n, P, F = A.shape[0], len(pts), len(vis_w)
    info = {"n_nodes": int(n), "n_points": int(P), "K": K, "prompts": prompts}
    label = np.zeros(P, np.int32)
    inst: dict = {}
    if n >= 2:
        sub = np.arange(0, P, max(1, P // int(kw["subsample"])))
        Vs = sparse.csr_matrix(np.array([(w[sub] > 0) for w in vis_w]))
        As = A[:, sub]
        S, D = C.consensus_matrices(As, Vs, frame, kw["tau_obs"], kw["tau_cov"])
        kk = K if kw["k"] == "oracle" else (None if kw["k"] is None else int(kw["k"]))
        lab = C.agglomerate(S, D, frame, thr=kw["thr"], k=kk, min_frames=kw["min_frames"])
        size = np.asarray(As.sum(1)).ravel()
        keep = C.select_clusters(lab, frame, size, k=kk, min_frames=kw["min_frames"])
        info["n_clusters_kept"] = len(keep)
        if keep:
            col = {c: i for i, c in enumerate(keep)}
            nc = np.array([col.get(c, -1) for c in lab])
            ws = np.ones(len(vis_w), np.float32)
            vw = vis_w
            if "score" in kw["weight"]:                        # weight each node's vote by its SAM score
                An = sparse.diags(score) @ A
                An = sparse.csr_matrix(An)
            else:
                An = A
            label, _ = C.vote_points(An, nc, frame, vw, len(keep), kw["min_nvotes"], kw["min_share"])
            # names: evidence of cluster c for name u = sum of that name's node scores / frames of the cluster
            pnames = {pi: p for pi, p in enumerate(prompts)}
            sc = np.zeros((len(keep), len(uniq)))
            for a in range(n):
                c = nc[a]
                p = pnames[pidx[a]]
                if c >= 0 and p != GENERIC_KEY and p in uniq:
                    sc[c, uniq.index(p)] += score[a]
            for c in range(len(keep)):
                nf = len(set(frame[nc == c].tolist()))
                sc[c] /= max(nf, 1)
            nm = C.name_clusters(sc, uniq, counts)
            for c in range(len(keep)):
                inst[str(c + 1)] = {"name": nm[c] or "food", "n_frames": len(set(frame[nc == c].tolist())),
                                    "n_nodes": int((nc == c).sum())}
    info.update(seconds=round(time.time() - t0, 1), n_labelled=int((label > 0).sum()))
    return pts, label, inst, info


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--scan-root", type=Path, default=None)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--kw", default="{}")
    ap.add_argument("--variant", default="mv")
    a = ap.parse_args(argv)
    kw = {**DEFAULTS, **json.loads(a.kw)}
    from eval.segbench_score import load_manifest
    man = load_manifest(a.manifest)
    out = a.out / a.variant
    out.mkdir(parents=True, exist_ok=True)
    (out / "kw.json").write_text(json.dumps(kw))
    for ln in a.list.read_text().splitlines():
        if not ln.strip():
            continue
        sset, d = ln.split("\t")
        sd = Path(d)
        scene = sd.name
        if (out / f"{scene}.seg.npz").exists() or scene not in man:
            continue
        dp = a.dump / sset / f"{scene}.npz"
        if not dp.exists():
            print("no dump", scene, flush=True)
            continue
        try:
            pts, label, inst, info = segment_scene(sd, dp, man[scene]["items"], out, scene, kw)
            np.savez_compressed(out / f"{scene}.seg.tmp.npz", xyz=pts.astype(np.float32), label=label.astype(np.int32))
            (out / f"{scene}.seg.tmp.npz").replace(out / f"{scene}.seg.npz")
            (out / f"{scene}.seg.json").write_text(json.dumps({"instances": inst, "info": info}))
            print("ok", scene, info, flush=True)
        except Exception:                                                            # noqa: BLE001
            print("FAIL", scene, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
