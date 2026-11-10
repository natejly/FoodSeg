"""Pick 1-3 clean oblique frames per item of a real scan and write SAM 3D input views (thesis env, CPU).
    PYTHONPATH=<repo>/pipeline python build_views.py <scan_dir> <meal_result.json> <out_dir> [--n 3]
Per view <out>/<scan>__<item>__f<idx>.npz: rgb (720x960), mask, depth (z-depth, LiDAR resized, NaN where conf==0),
K (for 960x720), T_cw (OpenCV cam->world), plane_n, plane_d, item_id, name. Also <out>/plane.json.
"""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from foodscan.loader import Scan
from foodscan.volume import fit_support_plane_info

W, H = 960, 720


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scan"); ap.add_argument("result"); ap.add_argument("out"); ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--even", action="store_true", help="pick --n frames evenly spaced in frame index over all candidates (no score/azimuth rule)")
    ap.add_argument("--elev", type=float, nargs=2, default=(25, 70), help="camera elevation range (deg) a frame must be in")
    ap.add_argument("--min-area", type=int, default=8000, help="min mask area (px at 960x720)")
    ap.add_argument("--nbr-px", type=int, default=20, help="skip a frame when more than this many ring pixels touch another item")
    ap.add_argument("--key-by-id", action="store_true", help="file key i<id> instead of the item name (names can repeat, e.g. synthetic scans)")
    a = ap.parse_args()
    scan_dir, out = Path(a.scan), Path(a.out); out.mkdir(parents=True, exist_ok=True)
    res = json.load(open(a.result)); items = {i["id"]: i["name"] for i in res["items"]}
    sname = scan_dir.name
    lift = np.load(scan_dir / "lift.npz")
    xyz, lab = lift["xyz"], lift["lift_label"]
    plane, info = fit_support_plane_info(xyz[np.isin(lab, [0, 253])], up_hint=np.array([0, 1.0, 0]))
    n, d = plane.normal, float(plane.d)
    print(sname, "plane", n, d, info.get("tilt_deg"), flush=True)
    json.dump(dict(n=n.tolist(), d=d), open(out / "plane.json", "w"))
    scan = Scan(scan_dir, poses=None)
    u_ax, v_ax = plane.basis()
    cand = {i: [] for i in items}
    for f in scan.frames:
        if f.tracking_state != "normal":
            continue
        mp = scan_dir / "masks" / f"{f.index:06d}.png"
        if not mp.exists():
            continue
        m = np.array(Image.open(mp))
        cam = f.T_cw[:3, 3]; fwd = f.T_cw[:3, 2]
        elev = np.degrees(np.arcsin(np.clip(-fwd @ n, -1, 1)))
        for i in items:
            mi = m == i
            area = int(mi.sum())
            if area < a.min_area:
                continue
            ys, xs = np.nonzero(mi)
            if xs.min() < 12 or ys.min() < 12 or xs.max() > W - 13 or ys.max() > H - 13:
                continue                                              # touches the border
            ring = ndi.binary_dilation(mi, iterations=6) & ~mi
            other = np.isin(m, [j for j in items if j != i])
            if (ring & other).mean() * ring.sum() > a.nbr_px:               # a neighbouring item touches it
                continue
            if not (a.elev[0] <= elev <= a.elev[1]):
                continue
            c = xyz[lab == i].mean(0)
            r = cam - c; az = np.degrees(np.arctan2(r @ v_ax, r @ u_ax))
            ang = f.__dict__.get("angular", 0.0)
            cand[i].append(dict(idx=f.index, area=area, elev=float(elev), az=float(az),
                                score=-abs(elev - 45) / 45 + 0.5 * min(area / 30000, 1)))
    summary = {}
    for i, name in items.items():
        cs = sorted(cand[i], key=lambda c: -c["score"])
        pick = []
        if a.even and cs:
            byi = sorted(cs, key=lambda c: c["idx"]); k = min(a.n, len(byi))
            pick = [byi[int(round(j))] for j in np.linspace(0, len(byi) - 1, k)]
        for sep in (() if a.even else (40, 25, 12)):                      # relax the azimuth separation if too few frames qualify
            for c in cs:
                if len(pick) < a.n and c not in pick and all(abs((c["az"] - p["az"] + 180) % 360 - 180) >= sep for p in pick):
                    pick.append(c)
        print(name, "candidates", len(cs), "picked", [(p["idx"], round(p["elev"]), round(p["az"])) for p in pick], flush=True)
        summary[name] = pick
        for p in pick:
            f = next(x for x in scan.frames if x.index == p["idx"])
            rgb = np.array(Image.open(scan_dir / "rgb" / f"{f.index:06d}.jpg").convert("RGB").resize((W, H), Image.BILINEAR))
            mask = np.array(Image.open(scan_dir / "masks" / f"{f.index:06d}.png")) == i
            dep = f.depth().astype(np.float32)
            conf = f.confidence()
            if conf is not None:
                dep = np.where(conf >= 1, dep, np.nan)
            dep[dep <= 0] = np.nan
            depu = np.array(Image.fromarray(dep).resize((W, H), Image.NEAREST))
            K = f.K_rgb.copy() * (W / f.rgb_size[0]); K[2, 2] = 1   # real scans: 1920 wide (x0.5); MF3D / synth: 960 wide (x1)
            nm = f"i{i}" if a.key_by_id else name.replace(" ", "_")
            np.savez_compressed(out / f"{sname}__{nm}__f{f.index:06d}.npz", rgb=rgb, mask=mask, depth=depu, K=K,
                                T_cw=f.T_cw, plane_n=n, plane_d=d, item_id=i, name=name)
    json.dump(summary, open(out / "picks.json", "w"), indent=1)


if __name__ == "__main__":
    main()
