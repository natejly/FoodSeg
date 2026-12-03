"""Tests of the madima track on tiny synthetic fixtures (no dataset file is read or needed)."""
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval import madima_io as IO  # noqa: E402
from eval import madima_register as RG  # noqa: E402


# ----------------------------------------------------------------------------------------------- io
def test_parse_details_formats():
    t = "mask - img1\n0: Everything Else\n1: Rice \n2,3: apple\n255: ref card img1\n\nmask2 - img2\n0: everything else\n1: pasta\n"
    d = IO.parse_details(t)
    assert d[0] == "everything else" and d[1] == "rice" and d[2] == "apple" and d[3] == "apple" and d[255] == "ref card img1"
    # first description wins when two masks are described in one file
    assert IO.parse_details("1: a\n1: b\n")[1] == "a"
    assert IO.parse_details("mask:\n0:everything else\n1:couscous\n") == {0: "everything else", 1: "couscous"}
    assert IO.parse_details("") == {}


def _tiny_xlsx(path):
    shared = ["MEAL_ID", "FOOD", "VOLUME", "Meal00", "Rice", "PLASTIC FOOD", "Meal10", "Cake", "REAL FOOD"]
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    sst = f'<?xml version="1.0"?><sst {ns}>' + "".join(f"<si><t>{s}</t></si>" for s in shared) + "</sst>"

    def row(r, cells):
        return f'<row r="{r}">' + "".join(f'<c r="{ref}" t="s"><v>{v}</v></c>' if isinstance(v, int) and t else f'<c r="{ref}"><v>{v}</v></c>' for ref, v, t in cells) + "</row>"
    rows = [
        row(1, [("A1", 0, True), ("B1", 1, True), ("C1", 2, True)]),
        row(2, [("A2", 3, True), ("B2", 4, True), ("C2", 139.5, False), ("E2", 5, True)]),
        row(3, [("A3", 6, True), ("B3", 7, True), ("C3", 200, False), ("E3", 8, True)]),
    ]
    sheet = f'<?xml version="1.0"?><worksheet {ns}><sheetData>' + "".join(rows) + "</sheetData></worksheet>"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/sharedStrings.xml", sst)
        z.writestr("xl/worksheets/sheet1.xml", sheet)
        z.writestr("xl/workbook.xml", "<workbook/>")


def test_read_volume_gt(tmp_path):
    p = tmp_path / "v.xlsx"
    _tiny_xlsx(p)
    rows = IO.read_volume_gt(p)
    assert rows == [{"meal": "Meal00", "food": "Rice", "volume_ml": 139.5, "group": "plastic"}, {"meal": "Meal10", "food": "Cake", "volume_ml": 200.0, "group": "real"}]


def test_parse_obj_quads_negative_indices_and_cap_volume(tmp_path):
    # unit cube without bottom face (top + 4 walls), quads, vertices 1..8; z up; the 4 walls + top enclose the volume above z = 0
    verts = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
    faces = ["5 6 7 8", "1 2 6 5", "2 3 7 6", "3 4 8 7", "4 1 5 8"]       # outward normals
    txt = "# comment\n" + "".join(f"v {x} {y} {z}\n" for x, y, z in verts) + "".join(f"f {f}\n" for f in faces)
    p = tmp_path / "c.obj"
    p.write_text(txt)
    o = IO.parse_obj(p)
    assert o["v"].shape == (8, 3) and o["f"].shape == (10, 3) and o["vt"] is None
    assert abs(IO.cap_volume(o["v"], o["f"], 0.0) - 1.0) < 1e-9
    st = IO.mesh_stats(o["v"], o["f"])
    assert st["open_edges"] == 4 and st["nonmanifold_edges"] == 0 and st["n_faces"] == 10
    # negative (relative) indices and vt/vn index forms
    p2 = tmp_path / "n.obj"
    p2.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 0 1\nvn 0 0 1\nf -3/1/1 -2/2/1 -1/3/1\n")
    o2 = IO.parse_obj(p2)
    assert o2["f"].tolist() == [[0, 1, 2]] and o2["ft"].tolist() == [[0, 1, 2]]


def test_load_lidar_and_masks(tmp_path):
    meal = tmp_path / "Meal99"
    ld = meal / "MEAL99_LIDAR" / "40"
    ld.mkdir(parents=True)
    H, W = 8, 6
    arr = np.zeros((H, W, 3))
    arr[..., :] = np.arange(H * W).reshape(H, W, 1)
    np.save(ld / "real_depth.npy", arr)
    mk = np.zeros((H * 2, W * 2), np.uint8)                       # mask stored at 2x resolution: nearest-resized
    mk[:8, :6] = 1
    mk[10:, 6:] = 255
    Image.fromarray(mk).save(ld / "mask.png")
    Image.fromarray(np.zeros((H, W, 3), np.uint8)).save(ld / "MEAL99_IMG_1.png")   # odd RGB name
    (ld / "Details.txt").write_text("mask\n0: everything else\n1: Cake\n")
    v = IO.load_lidar(meal, "40")
    assert v["depth"].shape == (H, W) and v["channels_equal"] and v["mask"].shape == (H, W) and v["mask_native_shape"] == (H * 2, W * 2)
    assert v["rgb"].shape == (H, W, 3) and v["labels"] == {0: "everything else", 1: "cake"}
    m = IO.item_masks(v)
    assert list(m) == ["cake"] and m["cake"].sum() == 4 * 3         # 255 (card) excluded, 2x nearest resize of the 8x6 block
    # allow_pickle=False: an object array is refused
    np.save(ld / "bad.npy", np.array([{"a": 1}], dtype=object), allow_pickle=True)
    with pytest.raises(ValueError):
        np.load(ld / "bad.npy", allow_pickle=False)


# ----------------------------------------------------------------------------------------------- register helpers
def test_match_label_to_folders():
    f = ["Filet", "Grape", "Muffin"]
    assert RG.match_label_to_folders("chicken fillet", f) == ["Filet"]
    assert RG.match_label_to_folders("grape", f) == ["Grape"]
    assert RG.match_label_to_folders("tuna", f) == []
    assert RG.match_label_to_folders("apple", ["Apple1", "Apple2", "Sushi"]) == ["Apple1", "Apple2"]
    assert RG.match_label_to_folders("samosa", ["Samosa1", "Samosa5"]) == ["Samosa1", "Samosa5"]
    assert RG.match_label_to_folders("mashed potato", ["Chicken", "Potato"]) == ["Potato"]
    assert RG.match_label_to_folders("apple", ["Apples", "Pancake"]) == ["Apples"]
    assert RG.match_label_to_folders("scrambled eggs", ["ScrambledEgg", "Cheese"]) == ["ScrambledEgg"]
    assert RG.match_label_to_folders("pita", ["Bread", "Burger"]) == ["Bread"]


def test_camera_rotation_looks_down_and_is_proper():
    for yaw in (0.0, 1.0, -2.3):
        R = RG.R_cam_to_world(yaw)
        assert np.allclose(R.T @ R, np.eye(3), atol=1e-12) and abs(np.linalg.det(R) - 1) < 1e-12
        assert np.allclose(R[:, 2], [0, 0, -1])                       # optical axis points to -Z world
    R = RG.R_cam_to_world(0.4, 0.05, -0.03)
    assert np.allclose(R.T @ R, np.eye(3), atol=1e-12) and R[2, 2] < -0.99


def test_plate_silhouette_disc_with_reflection_blob():
    H, W = 256, 192
    yy, xx = np.mgrid[0:H, 0:W]
    rgb = np.full((H, W, 3), 15, np.uint8)
    disc = (xx - 90) ** 2 + (yy - 150) ** 2 < 60 ** 2
    rgb[disc] = 230
    blob = (xx - 90) ** 2 / 50 ** 2 + (yy - 30) ** 2 / 10 ** 2 < 1                  # bright table reflection, separated from the plate
    rgb[blob] = 200
    food = (xx - 90) ** 2 + (yy - 150) ** 2 < 20 ** 2
    rgb[food] = (200, 120, 40)
    m = RG.plate_silhouette(rgb, food)
    assert RG.iou(m, disc) > 0.95 and not m[blob].any()


def test_filter_scaled_mesh_drops_stray_faces():
    v = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 50.0], [1, 0, 50.0], [0, 1, 50.0]], float)
    f = np.array([[0, 1, 2], [3, 4, 5]])
    _, f2 = RG.filter_scaled_mesh(v, f)
    assert f2.tolist() == [[0, 1, 2]]


def test_render_depth_of_box_and_registration_recovers_pose():
    pytest.importorskip("open3d")
    # a 10 x 6 x 3 cm box (top face z = 3) on the table, camera 40 cm above looking down: z-depth of the top = 37 cm
    x0, x1, y0, y1, z1 = -5.0, 5.0, -3.0, 3.0, 3.0
    v = np.array([[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    quads = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    f = np.array([t for q in quads for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))], np.int64)
    sc = RG.Scene({"box": (v, f)})
    W, H = 96, 128
    R = RG.R_cam_to_world(0.5)
    fpx = 0.93 * W
    # build a camera that looks at the box centre
    off = np.array([0.0, 0.0, 1.5])
    C2 = off + np.array([0.0, 0.0, 40.0])
    z, gid, _, nrm = sc.render(W, H, fpx, R, C2)
    assert abs(z[H // 2, W // 2] - (C2[2] - z1)) < 1e-3                 # top face, z-depth along the optical axis
    assert np.allclose(nrm[H // 2, W // 2], [0, 0, 1], atol=1e-3) or np.allclose(nrm[H // 2, W // 2], [0, 0, -1], atol=1e-3)
    mask = gid == sc.gid["box"]
    assert mask.any()
    # registration: recover (dx, dy, h, yaw) from a perturbed start using the silhouette only
    reg = RG.Registration({"box": mask}, sc, None, None, W=W, H=H)
    ctr = v.mean(0)
    p_true = np.array([C2[0] - ctr[0], C2[1] - ctr[1], C2[2], 0.5, 0.0, 0.0, 0.93])
    assert reg.score(p_true, ctr) > 0.999
    p0 = p_true + np.array([0.6, -0.5, 1.5, 0.05, 0.0, 0.0, 0.0])
    s0 = reg.score(p0, ctr)
    outs = reg.fit(ctr, 43.0, 0.93, fit_f=False, yaw_step=60, n_start=2)
    assert outs[0][0] > max(s0, 0.9)


# ----------------------------------------------------------------------------------------------- label fallback and depth statistics
def test_load_lidar_uses_zoe_details_when_lidar_details_do_not_describe_the_mask(tmp_path):
    meal = tmp_path / "Meal98"
    ld = meal / "MEAL98_LIDAR" / "40"
    zd = meal / "MEAL98_ZOE" / "40"
    ld.mkdir(parents=True)
    zd.mkdir(parents=True)
    H, W = 4, 4
    np.save(ld / "real_depth.npy", np.ones((H, W, 3)))
    mk = np.zeros((H, W), np.uint8)
    mk[:2, :2] = 1
    mk[2:, 2:] = 2
    Image.fromarray(mk).save(ld / "mask.png")
    Image.fromarray(np.zeros((H, W, 3), np.uint8)).save(ld / "image_1_original.png")
    (ld / "details.txt").write_text("mask - img1\n0: couscous\n1: falafel\n")                 # Meal12/40-style: describes labels {0, 1} for a {0, 1, 2} mask
    (zd / "details.txt").write_text("mask:\n0: everything else\n1: couscous\n2: falafel\n255: ref card\n")
    v = IO.load_lidar(meal, "40")
    assert v["labels_source"] == "zoe" and set(IO.item_masks(v)) == {"couscous", "falafel"}
    # a consistent LiDAR details file is kept
    (ld / "details.txt").write_text("0: everything else\n1: rice\n2: stew\n")
    v = IO.load_lidar(meal, "40")
    assert v["labels_source"] == "lidar" and set(IO.item_masks(v)) == {"rice", "stew"}


def test_robust_affine_recovers_gain_with_outliers():
    from eval import madima_depth as D
    rng = np.random.default_rng(0)
    z = rng.uniform(350, 400, (60, 80))
    real = 1800.0 - 3.0 * z + rng.normal(0, 1.0, z.shape)
    real[:5, :5] += 300                                              # outliers
    a, b, rms, n = D.robust_affine(real, z, np.ones_like(z, bool))
    assert abs(b + 3.0) < 0.02 and abs(a - 1800) < 8 and 0.8 < rms < 1.3 and n < z.size
    zr = D.to_range_mm(real, a, b)
    assert abs(np.median(zr - z)) < 0.2


def test_quantise_like_file_is_on_the_png_grid_and_floor_is_small():
    from eval import madima_depth as D
    z = np.linspace(330.0, 400.0, 500)
    q = D.quantise_like_file(z, 1800.0, -3.0, 3.24)
    assert np.allclose(q / 3.24, np.round(q / 3.24))
    e = (D.to_range_mm(q, 1800.0, -3.0) - z)
    assert np.abs(e).max() <= 0.5 * 3.24 / 3.0 + 1e-9 and abs(np.sqrt((e ** 2).mean()) - (3.24 / 3.0) / np.sqrt(12)) < 0.02


def test_remove_plane_and_bias_lowfreq_on_planted_field():
    from eval import madima_depth as D
    H, W = 200, 160
    yy, xx = np.mgrid[0:H, 0:W]
    plane = 0.02 * xx - 0.01 * yy + 3.0
    rng = np.random.default_rng(1)
    field = ndimage_gauss(rng.normal(size=(H, W)), 12)
    field = 1.5 * field / field.std()                                  # 1.5 mm rms, correlation length ~ 12 px
    err = plane + field
    m = np.ones((H, W), bool)
    r = D.remove_plane(err, m)
    assert abs(np.nanmean(r)) < 0.3 and abs(np.nanstd(r) - 1.5) < 0.35                # the plane is gone, the field stays
    out = D.bias_lowfreq(np.where(m, err, np.nan), {"table": np.pad(np.ones((H - 40, W - 40), bool), 20), "plate": np.zeros((H, W), bool)}, px_mm=1.0, sigma_mm=3.0)
    assert 0.8 < out["table"]["rms_mm"] < 1.6 and np.isnan(out["plate"]["rms_mm"])


def ndimage_gauss(a, s):
    from scipy import ndimage
    return ndimage.gaussian_filter(a, s)


def test_render_gt_box_on_table_and_encoding_roundtrip():
    pytest.importorskip("open3d")
    from eval import madima_depth as D
    x0, x1, y0, y1, z1 = -5.0, 5.0, -4.0, 4.0, 3.0
    v = np.array([[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    quads = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    f = np.array([t for q in quads for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))], np.int64)
    item = RG.Scene({"box": (v, f)})
    W, H = 96, 128
    p = np.array([0.0, 0.0, 40.0, 0.3, 0.0, 0.0, 0.93])
    ctr = np.array([0.0, 0.0, 1.5])
    gt = D.render_gt(p, ctr, None, item, W=W, H=H)
    assert gt["names"] == ["box"]
    c = (H // 2, W // 2)
    assert abs(gt["z_mm"][c] - (40.0 - z1) * 10) < 0.05 and gt["item"][c] == 1          # box top (mesh only: no whole-meal mesh)
    corner = (2, 2)
    assert gt["src"][corner] == 1 and 399.0 < gt["z_mm"][corner] < 420.0                 # table plane, slightly farther off-axis
    # encode through an affine and the quantiser, then recover it
    real = D.quantise_like_file(gt["z_mm"], 1800.0, -3.0, 3.24)
    sel = np.ones(real.shape, bool)
    a, b, rms, n = D.robust_affine(real, gt["z_mm"], sel)
    assert abs(b + 3.0) < 0.05 and (rms / 3.0) < 0.6


# ----------------------------------------------------------------------------------------------- single-view volume estimators
def _dome_view(a_mm=40.0, h_mm=30.0, noise_units=0.0, tilt=0.0, seed=0):
    """Synthetic view: a flat plate at the adapter's ring depth with a spherical-cap dome (base radius a, height h) on it; real = L0 + b (z - z_ref)."""
    from eval import madima_volume as V
    ad = V.Adapter(535.3, {"40": 392.4, "60": 598.7}, {"40": -2.55, "60": -2.4}, 19.6)
    K = V.intrinsics(ad, centres_on_integers=True)
    H, W = V.H0, V.W0
    v, u = np.mgrid[0:H, 0:W]
    up, vp = (u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1]
    z_plate = ad.h_mm["40"] - ad.c_ring_mm
    n2 = up ** 2 + vp ** 2 + 1
    R = (a_mm ** 2 + h_mm ** 2) / (2 * h_mm)
    zc = z_plate - h_mm + R
    disc = zc ** 2 - n2 * (zc ** 2 - R ** 2)
    t = np.where(disc > 0, (zc - np.sqrt(np.maximum(disc, 0))) / n2, np.inf)
    z_plane = z_plate + tilt * (u - W / 2) * 0.7                      # optional tilt of the plate (mm per px slope)
    dome = np.isfinite(t) & (t < z_plane)
    z = np.where(dome, t, z_plane)
    rng = np.random.default_rng(seed)
    real = 700.0 + ad.gain["40"] * (z - z_plate + 0.0) + rng.normal(0, noise_units, z.shape)
    return ad, real, dome, np.pi * h_mm * (3 * a_mm ** 2 + h_mm ** 2) / 6 / 1000.0                # exact cap volume, mL


def test_env_and_pc_on_a_synthetic_dome():
    pytest.importorskip("open3d")
    from eval import madima_volume as V
    ad, real, dome, v_true = _dome_view()
    out = V.estimate_items(real, {"dome": dome}, "40", ad)["dome"]
    assert abs(out["volume_envelope_ml"] / v_true - 1) < 0.04, (out, v_true)            # the visible top closed to the plane IS the cap volume
    assert out["volume_pc_ml"] < out["volume_envelope_ml"]                              # the shipped underside correction removes volume
    assert 0 < out["underside_ml"] < 0.2 * out["footprint_cm2"] * out["height_max_mm"] / 10 + 1e-6
    assert out["ring_tilt_deg"] < 0.5 and out["n_pts"] > 1000


def test_env_scales_inversely_with_the_gain_and_is_robust_to_noise_and_plate_tilt():
    pytest.importorskip("open3d")
    from eval import madima_volume as V
    ad, real, dome, v_true = _dome_view(noise_units=1.0)
    e1 = V.estimate_items(real, {"d": dome}, "40", ad)["d"]["volume_envelope_ml"]
    e2 = V.estimate_items(real, {"d": dome}, "40", ad, gain=ad.gain["40"] * 1.25)["d"]["volume_envelope_ml"]
    assert abs(e1 / v_true - 1) < 0.08 and abs(e2 / e1 - 1 / 1.25) < 0.04              # heights (and the volume) scale with 1/gain
    ad, real, dome, v_true = _dome_view(tilt=0.01)
    o = V.estimate_items(real, {"d": dome}, "40", ad)["d"]
    assert abs(o["volume_envelope_ml"] / v_true - 1) < 0.1 and o["ring_tilt_deg"] > 0.1   # a tilted plate is levelled by the ring plane


def test_ring_plane_and_missing_ring():
    pytest.importorskip("open3d")
    from eval import madima_volume as V
    rng = np.random.default_rng(0)
    xy = rng.uniform(-0.05, 0.05, (500, 2))
    z = 0.4 + 0.1 * xy[:, 0] + rng.normal(0, 3e-4, 500)
    z[:20] -= 0.01                                                   # outliers toward the camera
    pl = V.fit_ring_plane(np.c_[xy, z])
    assert pl.normal[2] < 0 and abs(np.degrees(np.arccos(abs(pl.normal[2]))) - np.degrees(np.arctan(0.1))) < 0.5
    assert V.fit_ring_plane(np.zeros((10, 3))) is None
    ad = V.Adapter(535.3, {"40": 392.4}, {"40": -2.55}, 19.6)
    real = np.zeros((V.H0, V.W0))
    m = np.zeros(real.shape, bool)
    m[100:200, 100:200] = True
    out = V.estimate_items(real, {"x": m}, "40", ad)
    assert np.isnan(out["x"]["volume_pc_ml"])


def test_gate_statistic_one_view_never_opens_the_carve_gate():
    pytest.importorskip("open3d")
    from eval import madima_volume as V
    ad = V.Adapter(535.3, {"40": 392.4}, {"40": -2.55}, 19.6)
    rng = np.random.default_rng(1)
    real = 700.0 + rng.normal(0, 2.55 * 3.0, (V.H0, V.W0))               # flat table, 3 mm range noise
    rgb = np.full((V.H0, V.W0, 3), 20, np.uint8)
    g = V.gate_statistic(real, rgb, np.zeros(real.shape, bool), "40", ad)
    assert 2.0 < g["sigma_mm"] < 4.5 and g["carve_gate_open"] is False and "1 views" in g["gate_why"]


# ----------------------------------------------------------------------------------------------- SAM 3 replay path (no GPU)
def test_sam_replay_masks_and_matching(tmp_path):
    from foodscan.sam_replay import save_dump
    from eval import madima_sam as S
    H, W = 80, 60
    a = np.zeros((H, W), bool)
    a[10:30, 10:30] = True
    b = np.zeros((H, W), bool)
    b[45:70, 30:55] = True
    prompts = ["food", "rice", "stew", "plate", "bowl", "cup", "fork", "knife", "spoon", "napkin", "phone"]
    dets = {p: (np.zeros((0, H, W), bool), np.zeros(0, np.float32)) for p in prompts}
    dets["food"] = (np.stack([a, b]), np.array([0.9, 0.8], np.float32))
    dets["rice"] = (a[None], np.array([0.6], np.float32))
    dets["stew"] = (b[None], np.array([0.5], np.float32))
    dump = tmp_path / "dump"
    dump.mkdir()
    save_dump(dump / "MealXX_40.npz", prompts, [dets], extra={"image_hw": [H, W]})
    (tmp_path / "names.json").write_text('{"MealXX_40": ["rice", "stew"]}')
    S.main(["masks", "--dump", str(dump), "--names", str(tmp_path / "names.json"), "--out", str(tmp_path / "masks")])
    inst = json.loads((tmp_path / "masks" / "MealXX_40" / "instances.json").read_text())
    assert sorted(v["name"] for v in inst.values()) == ["rice", "stew"]
    lm = np.asarray(Image.open(tmp_path / "masks" / "MealXX_40" / "000000.png"))
    gt = {"rice": np.roll(a, 1, axis=0), "stew": b, "extra": np.zeros((H, W), bool)}
    gt["extra"][0:4, 0:4] = True
    m, miss, orph, ious = S.match_instances(lm, inst, gt)
    assert set(m) == {"rice", "stew"} and miss == ["extra"] and orph == [] and ious["stew"] > 0.99 and ious["rice"] > 0.8


def test_effective_names_follow_the_registered_mesh_assignment():
    reg = {"names": ["croissant", "apple (halved)"], "label_assignment_changed": True, "mesh_folders": {"croissant": ["Apple"], "apple (halved)": ["Croissant"]}}
    assert RG.effective_names(reg, ["Apple", "Croissant"]) == {"croissant": "apple (halved)", "apple (halved)": "croissant"}
    reg["label_assignment_changed"] = False
    assert RG.effective_names(reg, ["Apple", "Croissant"]) == {"croissant": "croissant", "apple (halved)": "apple (halved)"}


# ----------------------------------------------------------------------------------------------- converter
def _fake_meal(tmp_path, H=96, W=72):
    meal = tmp_path / "Meal97"
    ld = meal / "MEAL97_LIDAR" / "40"
    ld.mkdir(parents=True)
    rng = np.random.default_rng(0)
    real = np.full((H, W), 700.0)
    real[30:60, 20:50] += 90.0                                   # an item nearer the camera (higher file value)
    real[:6] = 0.0                                               # invalid rows
    np.save(ld / "real_depth.npy", np.repeat(real[..., None], 3, axis=2))
    mk = np.zeros((H, W), np.uint8)
    mk[30:60, 20:50] = 1
    Image.fromarray(mk).save(ld / "mask.png")
    Image.fromarray((rng.random((H, W, 3)) * 255).astype(np.uint8)).save(ld / "image_1_original.png")
    (ld / "details.txt").write_text("0: everything else\n1: Rice\n")
    return {"meal": "Meal97", "group": "real", "dir": meal}


def test_convert_view_writes_a_loadable_one_frame_scan(tmp_path):
    from eval import madima_convert as C
    from eval import madima_volume as V
    from foodscan.loader import Scan
    ad = V.Adapter(535.3, {"40": 392.4, "60": 598.7}, {"40": -2.55, "60": -2.4}, 19.6)
    meal = _fake_meal(tmp_path)
    sd = C.convert_view(meal, "40", tmp_path / "out", ad, None, {("Meal97", "rice"): 123.0})
    s = Scan(sd, poses="arkit")
    f = s.frames[0]
    d = f.depth()
    assert len(s) == 1 and f.depth_size == (72, 96) and d.shape == (96, 72) and d.dtype == np.float32
    assert np.allclose(f.K_depth, [[535.3, 0, 35.5], [0, 535.3, 47.5], [0, 0, 1]])
    assert np.allclose(f.T_cw[:3, 3], [0, 0.3924, 0])
    assert np.allclose(f.T_cw[:3, 2], [0, -1, 0])                           # optical axis looks down (-Y world)
    assert d[:6].max() == 0 and d[40, 30] < d[70, 5] and d[70, 5] > 0         # invalid rows stay 0, the nearer item has a smaller range
    assert np.isclose((d[70, 5] - d[40, 30]) * 1000, 90.0 / 2.55, atol=0.5)  # 90 file units / 2.55 per mm
    inst = json.loads((sd / "masks" / "instances.json").read_text())
    assert inst == {"1": {"name": "rice", "concept_index": 0, "mean_score": 1.0, "kind": "food"}}
    assert (np.asarray(Image.open(sd / "masks" / "000000.png")) == 1).sum() == 30 * 30
    assert json.loads((sd / "gt" / "volumes.json").read_text()) == {"rice": 123.0}
    assert json.loads((sd / "meta.json").read_text())["confidence"] == "none in the dataset"
