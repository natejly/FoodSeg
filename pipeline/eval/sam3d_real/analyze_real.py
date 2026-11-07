"""Volumes + figures for SAM 3D Objects on real iPad scans (thesis env, CPU).
    PYTHONPATH=<repo>/pipeline:<repo>/pipeline/eval/sam3d_test python analyze_real.py <scan_dir> <views_dir> <sam_dir> <out_dir>
Per (item, frame, mode in {pm, mono}): watertight local volume V; raw = s^3 V with SAM 3D's own layout scale (pm = metric
pointmap conditioning); icp = similarity ICP (scale+R+t) of the mesh onto the item's fused LiDAR points (data->model plus
trimmed model->data on the mesh part above the table, so the unobserved underside does not pull the fit), then the mesh is
shifted along the table normal to rest on the plane. Volume = s_total^3 V.
"""
import json, sys
from pathlib import Path
import numpy as np, trimesh
from PIL import Image
from scipy.spatial import cKDTree
from pytorch3d_free import quat_to_R, CV2P3D
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

TRUTH = {"kiwi": (95.0, 90.5), "sweet potato": (270.0, 252.0)}      # g, mL (mid of 245-260 / 95 g @1.05)
ENVELOPE = {"20261017_213105_scan": {"kiwi": 103.9, "sweet potato": 271.4},
            "20261017_212836_scan": {"kiwi": 121.2, "sweet potato": 287.4}}


def local_volume(V, F):
    """SAM 3D meshes are closed (watertight) but have inner shells/handles, so the signed trimesh volume is ~5% of
    the true value; the solid volume comes from filling a fine voxelisation of the surface."""
    m = trimesh.Trimesh(V, F, process=True)
    m.merge_vertices(); m.remove_unreferenced_vertices()
    how = "watertight" if m.is_watertight else "not-watertight"
    vox = m.voxelized(float(m.extents.max()) / 160).fill()
    return float(vox.volume), how + "+voxfill", m


def decimate(V, F, n=12000):
    import open3d as o3d
    m = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(V.astype(float)), o3d.utility.Vector3iVector(F.astype(np.int32)))
    m = m.simplify_quadric_decimation(n)
    return np.asarray(m.vertices), np.asarray(m.triangles)


def umeyama(src, dst, with_scale=True):
    ms, md = src.mean(0), dst.mean(0)
    S, D = src - ms, dst - md
    U, sig, Vt = np.linalg.svd(D.T @ S / len(src))
    dd = np.ones(3); dd[-1] = np.sign(np.linalg.det(U) * np.linalg.det(Vt))
    R = U @ np.diag(dd) @ Vt
    s = (sig * dd).sum() / S.var(0).sum() if with_scale else 1.0
    return s, R, md - s * R @ ms


def icp(Q, N, P, n, d, iters=60, trim=0.85):
    """RIGID ICP (scale fixed; free-scale ICP against the visible-only surface collapses). Q mesh samples (world), P item points."""
    s_tot, R_tot, t_tot = 1.0, np.eye(3), np.zeros(3)
    tp = cKDTree(P)
    for _ in range(iters):
        Qc = s_tot * Q @ R_tot.T + t_tot
        tq = cKDTree(Qc)
        dj, j = tq.query(P)                              # data -> model
        k = dj <= np.quantile(dj, trim)
        src1, dst1 = Q[j[k]], P[k]
        h = Qc @ n + d
        up = h > 0.006                                    # mesh part above the table
        di, i = tp.query(Qc[up])                          # model -> data (observed side only)
        k2 = di <= np.quantile(di, trim)
        src2, dst2 = Q[up][k2], P[i[k2]]
        s, R, t = umeyama(np.vstack([src1, src2]), np.vstack([dst1, dst2]), with_scale=False)
        s_tot, R_tot, t_tot = s, R, t
    Qc = s_tot * Q @ R_tot.T + t_tot
    return s_tot, R_tot, t_tot, float(np.median(cKDTree(Qc).query(P)[0]))


def render_mesh(ax, V, F, view, color="#d9a441"):
    tri = V[F]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    sh = np.clip(nrm @ np.array([0.3, 0.5, 0.8]), 0, 1) * 0.6 + 0.4
    base = np.array(matplotlib.colors.to_rgb(color))
    pc = Poly3DCollection(tri, facecolors=base[None] * sh[:, None], edgecolors="none")
    ax.add_collection3d(pc)
    c = (V.max(0) + V.min(0)) / 2; r = (V.max(0) - V.min(0)).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.view_init(*view); ax.set_axis_off()


def main(scan_dir, views, sam, out):
    scan_dir, views, sam, out = map(Path, (scan_dir, views, sam, out)); out.mkdir(parents=True, exist_ok=True)
    sname = scan_dir.name
    lift = np.load(scan_dir / "lift.npz"); xyz, lab = lift["xyz"], lift["lift_label"]
    rows = []
    for vf in sorted(views.glob(f"{sname}__*.npz")):
        d = np.load(vf, allow_pickle=True)
        name = str(d["name"]); iid = int(d["item_id"]); n = d["plane_n"].astype(float); pd_ = float(d["plane_d"]); Tcw = d["T_cw"]
        P = xyz[lab == iid].astype(float)
        P = P[(P @ n + pd_) > 0.002]
        cen = np.median(P, 0); P = P[np.linalg.norm(P - cen, axis=1) < 0.15]
        for mode in ("pm", "mono"):
            sf = sam / f"{vf.stem}__{mode}.npz"
            row = dict(scan=sname, item=name, frame=vf.stem.split("__f")[-1], mode=mode)
            if not sf.exists():
                row["status"] = "missing"; rows.append(row); continue
            s3 = np.load(sf); Vl, Fl = s3["verts"].astype(float), s3["faces"]
            try:
                vol_l, how, m = local_volume(Vl, Fl)
            except Exception as e:                                        # noqa: BLE001
                row["status"] = "fail:" + repr(e)[:80]; rows.append(row); continue
            sc = float(np.mean(s3["scale"])); Rq = quat_to_R(s3["quat"].reshape(-1)); tq = s3["trans"].reshape(3)
            row.update(status="ok", mesh_fix=how, local_vol=vol_l, pose_scale=sc, raw_ml=sc ** 3 * vol_l * 1e6)
            Q, fi = trimesh.sample.sample_surface(m, 6000, seed=0)
            Nq = m.face_normals[fi]
            def to_world(X, Rl):                                           # local -> P3D cam -> CV cam -> world
                pc = (sc * X @ Rl.T + tq) @ CV2P3D
                return pc @ Tcw[:3, :3].T + Tcw[:3, 3]
            best = None
            for conv, Rl in (("R", Rq), ("Rt", Rq.T)):
                Qw = to_world(Q, Rl); dd = cKDTree(P).query(Qw)[0]
                if best is None or np.median(dd) < best[0]:
                    best = (np.median(dd), conv, Rl)
            row["init_resid_cm"] = float(best[0] * 100); row["conv"] = best[1]
            Qw = to_world(Q, best[2]); Nw = (Nq @ best[2].T) @ CV2P3D @ Tcw[:3, :3].T
            if mode == "mono":                                             # no metric info: start centred on the points
                Qw = Qw - np.median(Qw, 0) + np.median(P, 0)
            # scale is fixed independently of ICP: pm = SAM 3D layout scale from the metric LiDAR pointmap; both modes also get an
            # extent-matched scale (mesh height above the table and long horizontal axis vs the item's LiDAR points)
            hP = float(np.percentile(P @ n + pd_, 99)); u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0]); u2 /= np.linalg.norm(u2); v2 = np.cross(n, u2)
            xy = np.stack([P @ u2, P @ v2], 1); ax_ = np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2][0]
            LP = float(np.ptp(np.percentile(xy @ ax_, [2, 98])) / 0.96)
            hM = float(np.ptp(Qw @ n)); xq = np.stack([Qw @ u2, Qw @ v2], 1); LM = float(np.ptp(xq @ ax_))
            if mode == "mono":
                Qw = Qw - np.median(Qw, 0) + np.median(P, 0)
            Q_for_len = Qw
            s_ext = float(np.sqrt((hP / hM) * (LP / LM))) if hM > 0 and LM > 0 else 1.0
            s_fix = 1.0 if mode == "pm" else s_ext                       # mono has no metric scale of its own
            Qs = (Qw - Qw.mean(0)) * s_fix + Qw.mean(0)
            _, R_i, t_i, resid = icp(Qs, Nw, P, n, pd_)
            Qa = Qs @ R_i.T + t_i
            lift_h = float((Qa @ n + pd_).min())
            row.update(icp_scale=s_fix, icp_resid_cm=resid * 100, rest_shift_mm=-lift_h * 1e3, ext_scale_rel=s_ext,
                       lidar_h_cm=hP * 100, lidar_len_cm=LP * 100, mesh_h_cm=hM * 100, mesh_len_cm=LM * 100,
                       icp_ml=(s_fix * sc) ** 3 * vol_l * 1e6, ext_ml=(s_ext * sc) ** 3 * vol_l * 1e6)
            # aligned mesh in world, shifted to rest on the table plane
            Vw = to_world(Vl, best[2])
            Qw_c = Qw.mean(0)
            if mode == "mono":
                Vw = Vw - np.median(to_world(Q, best[2]), 0) + np.median(P, 0)
            Va = ((Vw - Qw_c) * s_fix + Qw_c) @ R_i.T + t_i
            Va = Va - n * float((Va @ n + pd_).min())
            ext = np.ptp(Va @ np.linalg.svd(Va[::50] - Va.mean(0), full_matrices=False)[2].T, 0)
            row["extent_cm"] = [float(x) * 100 for x in sorted(ext, reverse=True)]
            Vd, Fd = decimate(Va, Fl)
            np.savez_compressed(out / f"aligned__{vf.stem}__{mode}.npz", V=Vd.astype(np.float32), F=Fd, P=P.astype(np.float32))
            if mode == "pm":
                trimesh.Trimesh(Vd, Fd, process=False).export(out / f"{vf.stem}__aligned_pm.ply")
            Vl2, Fl2 = decimate(Vl, Fl, 8000)
            np.savez_compressed(out / f"local__{vf.stem}__{mode}.npz", V=Vl2.astype(np.float32), F=Fl2)
            rows.append(row); print(row, flush=True)
    json.dump(rows, open(out / "rows.json", "w"), indent=1)
    # ---- summary + figures
    summ = {}
    for item in sorted({r["item"] for r in rows}):
        for mode in ("pm", "mono"):
            rr = [r for r in rows if r["item"] == item and r["mode"] == mode and r.get("status") == "ok"]
            if not rr:
                continue
            g, ml = TRUTH.get(item, (None, None))
            def stats(key):
                v = np.array([r[key] for r in rr]); med = float(np.median(v))
                return dict(per_frame={r["frame"]: round(r[key], 1) for r in rr}, median=round(med, 1),
                            min=round(float(v.min()), 1), max=round(float(v.max()), 1),
                            spread_pct=round(float((v.max() - v.min()) / med * 100), 1),
                            err_pct_vs_truth=round((med - ml) / ml * 100, 1) if ml else None)
            summ[f"{item}/{mode}"] = dict(truth_g=g, truth_ml=ml, envelope_ml=ENVELOPE.get(sname, {}).get(item),
                                          raw=stats("raw_ml"), extent_matched=stats("ext_ml"), aligned=stats("icp_ml"),
                                          median_icp_resid_cm=round(float(np.median([r["icp_resid_cm"] for r in rr])), 2))
    json.dump(summ, open(out / "volumes.json", "w"), indent=1)
    for item in sorted({r["item"] for r in rows}):
        vfs = sorted(views.glob(f"{sname}__{item.replace(' ', '_')}__*.npz"))
        fig = plt.figure(figsize=(13, 3.9 * len(vfs)))
        for ri, vf in enumerate(vfs):
            d = np.load(vf, allow_pickle=True); n = d["plane_n"].astype(float); pd_ = float(d["plane_d"])
            ax = fig.add_subplot(len(vfs), 3, 3 * ri + 1)
            im = d["rgb"].copy(); mk = d["mask"]
            edge = mk ^ __import__("scipy.ndimage", fromlist=["x"]).binary_erosion(mk, iterations=3)
            im[edge] = [255, 40, 40]; ys, xs = np.nonzero(mk)
            pad = 40; ax.imshow(im[max(ys.min() - pad, 0):ys.max() + pad, max(xs.min() - pad, 0):xs.max() + pad]); ax.axis("off")
            ax.set_title(f"frame {vf.stem.split('__f')[-1]}: input + SAM 3 mask", fontsize=9)
            sf = sam / f"{vf.stem}__pm.npz"; af = out / f"aligned__{vf.stem}__pm.npz"
            if sf.exists():
                s3 = np.load(out / f"local__{vf.stem}__pm.npz"); ax2 = fig.add_subplot(len(vfs), 3, 3 * ri + 2, projection="3d")
                render_mesh(ax2, s3["V"].astype(float)[:, [0, 2, 1]] * [1, 1, -1], s3["F"], (20, 35)); ax2.set_title("SAM 3D mesh (local frame)", fontsize=9)
            if af.exists():
                a = np.load(af); V, F, P = a["V"].astype(float), a["F"], a["P"].astype(float)
                u, v = (lambda nn: (lambda uu: (uu, np.cross(nn, uu)))(np.cross(nn, [1, 0, 0] if abs(nn[0]) < .9 else [0, 1, 0])))(n)
                u = u / np.linalg.norm(u); v = np.cross(n, u)
                to = lambda X: np.stack([X @ u, X @ v, X @ n + pd_], 1)
                ax3 = fig.add_subplot(len(vfs), 3, 3 * ri + 3, projection="3d")
                Vt, Pt = to(V), to(P)
                render_mesh(ax3, Vt, F, (22, 40))
                ax3.scatter(*Pt.T, s=1.5, c="#1f77b4", alpha=.6)
                c = Vt.mean(0); r = np.ptp(Vt, 0).max() * .9
                g = np.array([[c[0] - r, c[1] - r, 0], [c[0] + r, c[1] - r, 0], [c[0] + r, c[1] + r, 0], [c[0] - r, c[1] + r, 0]])
                ax3.add_collection3d(Poly3DCollection([g], facecolors="#888888", alpha=.25))
                ax3.set_xlim(c[0] - r, c[0] + r); ax3.set_ylim(c[1] - r, c[1] + r); ax3.set_zlim(-r * .2, 2 * r * .8)
                rr = [x for x in rows if x["frame"] == vf.stem.split("__f")[-1] and x["item"] == item and x["mode"] == "pm"][0]
                ax3.set_title(f"aligned to LiDAR (blue), volume {rr['raw_ml']:.0f} mL", fontsize=9)
        fig.suptitle(f"{sname}: {item}  (truth ~{TRUTH[item][1]:.0f} mL)", fontsize=11)
        fig.tight_layout(); fig.savefig(out / f"fig_{item.replace(' ', '_')}.png", dpi=110); plt.close(fig)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
