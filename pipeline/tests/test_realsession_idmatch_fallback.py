"""pipeline/eval/realsession_idmatch.py: the fallback of amendment A5.2 of docs/REAL_SESSION_PREREG.md (a click that no item mask contains: the item's 3-D points projected into the reference frame).  Synthetic
frames, clouds, label maps, sheets and run files only.

What is pinned: the projection is the pipeline's own (`foodscan.labels.project`, the loader's pose convention); the count is inclusive at the radius and counts only points in front of the camera; the winner
needs n = 50 points and twice the runner-up; the rule only acts on foods that A5 calls missing and never changes an earlier outcome or item (a winner that holds another food's click by its mask is not given a
second food; two missing foods with one winner are ambiguous); no name and no volume enters; every failure of the input (no lift file, a broken array, a frame without a pose) leaves the foods missing and
says why; the session row, the cells, the fallback table, the fetch lists and step 8b of the script."""
from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_idmatch as I  # noqa: E402
from test_realsession_idmatch import ITEMS, LM, W, H, World, _transform, _write_frames, default_items  # noqa: E402

ARK = np.diag([1.0, -1.0, -1.0, 1.0])
FX, CX, CY = 100.0, 96.0, 72.0
R_PX = I.FALLBACK_RADIUS_FRAC * W                                           # 9.6 px for the synthetic 192 px image


def cam_for(elev: float = 70.0) -> dict:
    return {"T_cw": np.array(_transform(elev)) @ ARK, "K": np.array([[FX, 0, CX], [0, FX, CY], [0, 0, 1.0]]), "w": W, "h": H}


def world_points(cam: dict, pixels, depth: float = 0.4) -> np.ndarray:
    """3-D points (world) that project exactly to the given pixels (u, v) of `cam` at the camera depth `depth`."""
    pts = []
    for u, v in pixels:
        pc = np.array([(u - CX) * depth / FX, (v - CY) * depth / FX, depth, 1.0])
        pts.append((cam["T_cw"] @ pc)[:3])
    return np.array(pts)


def blob(cx: float, cy: float, n: int, spread: float = 4.0, seed: int = 0) -> list[tuple[float, float]]:
    rng = np.random.default_rng(seed)
    return [(cx + float(a), cy + float(b)) for a, b in rng.uniform(-spread, spread, size=(n, 2))]


def write_lift(path: Path, cam: dict, clouds: dict[int, list], depth: float = 0.4) -> Path:
    """`<scan>.lift.npz` as eval.frozen_run._save_run writes it: xyz, lift_label and the instances string; `clouds` = {label: [pixels]}."""
    xs, ls = [], []
    for lab, pix in clouds.items():
        xs.append(world_points(cam, pix, depth))
        ls += [lab] * len(pix)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, lift_label=np.array(ls, np.int32), xyz=np.concatenate(xs).astype(np.float32), instances=np.array("{}"))
    return path


# ------------------------------------------------------------------------------------------------------------ the camera and the projection

def test_the_frame_camera_follows_the_loaders_convention(tmp_path):
    f = _write_frames(tmp_path / "scan", [50, 60, 70])
    cam = I.read_frame_camera(f, 2)
    assert np.allclose(cam["T_cw"], np.array(_transform(70)) @ ARK) and cam["K"][0, 0] == 100.0 and cam["K"][0, 2] == 96.0 and (cam["w"], cam["h"]) == (W, H)
    assert I.read_frame_camera(f, 0)["T_cw"][1, 2] != cam["T_cw"][1, 2]                                    # the row with that index, not the position
    with pytest.raises(ValueError, match="not in"):
        I.read_frame_camera(f, 9)


def test_a_frame_row_with_a_pose_or_intrinsics_that_is_not_a_finite_matrix_is_refused(tmp_path):
    d = tmp_path / "scan"
    d.mkdir()
    row = {"index": 0, "trackingState": "normal", "intrinsics": [[100.0, 0, 96], [0, 100.0, 72], [0, 0, 1]], "transform": _transform(70), "imageWidth": W, "imageHeight": H}
    for bad in ({"transform": [[1.0, 0, 0, None]] * 4}, {"intrinsics": [[1, 2], [3, 4]]}, {"transform": [[float("nan")] * 4] * 4}):
        (d / "frames.jsonl").write_text(json.dumps(dict(row, **bad)) + "\n")
        with pytest.raises((ValueError, TypeError)):
            I.read_frame_camera(d / "frames.jsonl", 0)


def test_the_projection_is_the_pipelines_own(tmp_path):
    from foodscan import labels
    cam = cam_for()
    rng = np.random.default_rng(3)
    X = np.concatenate([world_points(cam, [(10, 20), (170, 100), (96, 72)], 0.5), rng.normal(size=(40, 3)) * 0.3])
    u, v, ok = I.project_points(X, cam)
    u0, v0, z0 = labels.project(X, cam["K"], np.linalg.inv(cam["T_cw"]))
    assert np.array_equal(ok, z0 > 0) and np.allclose(u[ok], u0[ok]) and np.allclose(v[ok], v0[ok])
    assert ok.sum() > 3 and (~ok).sum() > 3                                                                # both kinds of point are in the sample


def test_points_built_for_pixels_project_back_to_them_and_a_point_behind_the_camera_is_not_counted():
    cam = cam_for()
    pix = [(10.5, 20.25), (170.0, 100.0), (96.0, 72.0)]
    u, v, ok = I.project_points(world_points(cam, pix), cam)
    assert ok.all() and np.allclose(u, [p[0] for p in pix]) and np.allclose(v, [p[1] for p in pix])
    behind = world_points(cam, [(96.0, 72.0)], depth=-0.4)                                                 # the same pixel, but behind the camera
    ub, vb, okb = I.project_points(behind, cam)
    assert not okb[0]


def test_the_projection_uses_fx_for_u_and_fy_for_v_and_the_radius_the_width_of_the_reference_frame(tmp_path):
    """Frames of different widths and unequal focal lengths: the camera of a frame is its own row, so the radius is 5 % of THAT row's width and a point built for a pixel projects back to it."""
    d = tmp_path / "scan"
    d.mkdir()
    rows = []
    for k, (w, fx, fy) in enumerate(((192, 100.0, 100.0), (192, 100.0, 100.0), (384, 140.0, 190.0))):
        rows.append({"index": k, "trackingState": "normal", "intrinsics": [[fx, 0, w / 2], [0, fy, 72.0], [0, 0, 1]], "transform": _transform(70), "imageWidth": w, "imageHeight": H})
    (d / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    cam = I.read_frame_camera(d / "frames.jsonl", 2)
    assert cam["w"] == 384 and cam["K"][0, 0] == 140.0 and cam["K"][1, 1] == 190.0
    pix = [(150.0, 30.0), (300.0, 110.0)]
    pts = []
    for u, v in pix:                                                                                      # the world point that projects to (u, v) at depth 0.4 with this camera
        pc = np.array([(u - cam["K"][0, 2]) * 0.4 / cam["K"][0, 0], (v - cam["K"][1, 2]) * 0.4 / cam["K"][1, 1], 0.4, 1.0])
        pts.append((cam["T_cw"] @ pc)[:3])
    u, v, ok = I.project_points(np.array(pts), cam)
    assert ok.all() and np.allclose(u, [p[0] for p in pix]) and np.allclose(v, [p[1] for p in pix])
    items = [{"item_id": 3, "mask_ids": [3]}]
    cls = I.classify_points({"C": (100.0, 20.0)}, items, LM, W, H)
    lift = tmp_path / "x.lift.npz"
    np.savez(lift, xyz=np.array(pts, np.float32), lift_label=np.array([3, 3], np.int32))
    new, rec = I.scan_fallback(cls, items, {"C": (100.0, 20.0)}, d / "frames.jsonl", 2, lift)
    assert rec["applied"] and rec["radius_px"] == pytest.approx(0.05 * 384)                                   # not 0.05 * 192, the width of the first row


def test_a_pose_that_cannot_be_inverted_leaves_the_foods_missing_and_says_why(tmp_path):
    d = tmp_path / "scan"
    d.mkdir()
    singular = [[1.0, 0.0, 0.0, 0.1], [0.0, 0.5, 0.8, 0.2], [0.0, 0.5, 0.8, 0.3], [0.0, 0.0, 0.0, 1.0]]            # finite, but two rows of the rotation are equal
    row = {"index": 2, "trackingState": "normal", "intrinsics": [[100.0, 0, 96], [0, 100.0, 72], [0, 0, 1]], "transform": singular, "imageWidth": W, "imageHeight": H}
    (d / "frames.jsonl").write_text(json.dumps(row) + "\n")
    with pytest.raises(ValueError, match="singular"):
        I.read_frame_camera(d / "frames.jsonl", 2)
    items = ITEMS + [{"item_id": 3, "mask_ids": [3]}]
    pts = {"A": (40.0, 40.0), "C": (100.0, 20.0)}
    cls = A5_cls(pts, items)
    lift = write_lift(tmp_path / "x.lift.npz", cam_for(), {3: blob(100, 20, 90)})
    new, rec = I.scan_fallback(cls, items, pts, d / "frames.jsonl", 2, lift)
    assert not rec["applied"] and "singular" in rec["reason"] and new["foods"]["C"]["outcome"] == "missing" and new["foods"]["A"]["via"] == "mask"
    po, why = I.projection_only(pts, items, d / "frames.jsonl", 2, lift)
    ag, why2 = I.projection_label_agreement(items, d / "frames.jsonl", 2, lift, LM)
    assert po is None and "singular" in why and ag is None and "singular" in why2
    # an invertible rotation whose inverse fails numerically is also caught: the projection sits inside the guarded block
    from unittest import mock
    ok_frames = _write_frames(tmp_path / "scan2", [50, 60, 70])
    with mock.patch.object(I, "project_points", side_effect=np.linalg.LinAlgError("Singular matrix")):
        new2, rec2 = I.scan_fallback(cls, items, pts, ok_frames, 2, lift)
        assert not rec2["applied"] and "Singular" in rec2["reason"] and new2["foods"]["C"]["outcome"] == "missing"
        assert I.projection_only(pts, items, ok_frames, 2, lift)[0] is None and I.projection_label_agreement(items, ok_frames, 2, lift, LM)[0] is None


# ------------------------------------------------------------------------------------------------------------ the lift file

def test_read_lift_gives_the_two_arrays_and_refuses_a_file_that_does_not_fit(tmp_path):
    cam = cam_for()
    f = write_lift(tmp_path / "a.lift.npz", cam, {1: [(40, 40)] * 3, 2: [(100, 20)] * 2})
    xyz, lab = I.read_lift(f)
    assert xyz.shape == (5, 3) and lab.tolist() == [1, 1, 1, 2, 2] and xyz.dtype == np.float64
    np.savez(tmp_path / "no_xyz.npz", lift_label=np.zeros(3, np.int32))
    np.savez(tmp_path / "shape.npz", lift_label=np.zeros(4, np.int32), xyz=np.zeros((3, 3)))
    np.savez(tmp_path / "wide.npz", lift_label=np.zeros(3, np.int32), xyz=np.zeros((3, 2)))
    for name, msg in (("no_xyz.npz", "no xyz"), ("shape.npz", "do not fit"), ("wide.npz", "do not fit")):
        with pytest.raises(ValueError, match=msg):
            I.read_lift(tmp_path / name)
    (tmp_path / "junk.npz").write_bytes(b"not a zip")
    with pytest.raises(Exception):
        I.read_lift(tmp_path / "junk.npz")


def test_the_labels_of_an_item_leave_out_background_clutter_and_container_and_default_to_the_id():
    its = [{"item_id": 1, "mask_ids": [1, 0, 253, 254, 7]}, {"item_id": 2}, {"item_id": 3, "mask_ids": [253]}, {"item_id": 4, "mask_ids": None}]
    assert I.item_labels(its) == {1: {1, 7}, 2: {2}, 3: set(), 4: {4}}


# ------------------------------------------------------------------------------------------------------------ counts and the winner

def test_the_count_is_inclusive_at_the_radius_and_counts_only_points_in_front_of_the_camera():
    u = np.array([106.0, 96.0, 99.0, 106.01, 96.0, 96.0])
    v = np.array([72.0, 62.0, 75.0, 72.0, 82.01, 72.0])
    ok = np.array([True, True, True, True, True, False])                                                    # the last point is behind the camera
    assert I.projection_counts((96.0, 72.0), {1: {1}, 2: {2}}, u, v, ok, np.ones(6, int), 10.0) == {1: 3, 2: 0}     # exactly 10 px away counts (twice), 10.01 does not


def test_the_count_of_an_item_uses_all_of_its_labels_and_none_of_the_others():
    cam = cam_for()
    xyz = np.concatenate([world_points(cam, [(96.0, 72.0)] * 2), world_points(cam, [(97.0, 72.0)] * 3), world_points(cam, [(95.0, 73.0)] * 4)])
    lab = np.array([5] * 2 + [6] * 3 + [253] * 4)
    u, v, ok = I.project_points(xyz, cam)
    assert I.projection_counts((96.0, 72.0), {1: {5, 6}, 2: set(), 3: {7}}, u, v, ok, lab, R_PX) == {1: 5, 2: 0, 3: 0}


@pytest.mark.parametrize("counts,winner", [({"a": 50, "b": 25}, "a"), ({"a": 50, "b": 26}, None), ({"a": 49, "b": 0}, None), ({"a": 100, "b": 100}, None), ({}, None), ({"a": 60}, "a"),
                                           ({"a": 0, "b": 0}, None), ({"a": 120, "b": 59, "c": 10}, "a"), ({"b": 1000, "a": 499}, "b"), ({"b": 1000, "a": 501}, None),
                                           ({"a": 100, "b": 90, "c": 1}, None), ({"c": 1, "b": 90, "a": 100}, None), ({"a": 100, "b": 40, "c": 1}, "a"), ({"x": 7, "y": 3, "z": 300}, "z")])
def test_the_winner_needs_fifty_points_and_twice_the_runner_up(counts, winner):
    got, top, second = I.projection_winner(counts)
    assert got == winner and top == max(counts.values(), default=0)


def test_the_constants_are_the_registered_ones():
    assert (I.FALLBACK_RADIUS_FRAC, I.FALLBACK_MIN_POINTS, I.FALLBACK_RATIO) == (0.05, 50, 2.0)                # A5.2: r = 5 % of the width, n = 50, twice the runner-up
    assert 0.05 * 1920 == 96.0


# ------------------------------------------------------------------------------------------------------------ the outcomes

def A5_cls(points, items=ITEMS):
    return I.classify_points(points, items, LM, W, H)


def test_a_missing_food_gets_the_winner_and_every_other_food_keeps_its_outcome_and_item():
    pts = {"A": (40.0, 40.0), "B": (140.0, 100.0), "C": (100.0, 20.0)}                        # A on item 1, B on item 2, C on the background: missing
    items = ITEMS + [{"item_id": 3, "mask_ids": [3]}]
    cls = A5_cls(pts, items)
    assert cls["foods"]["C"]["outcome"] == "missing" and cls["extra_items"] == [3]
    new, det = I.apply_fallback(cls, items, {"C": {1: 3, 2: 0, 3: 80}})
    assert new["foods"]["C"] == {"outcome": "matched", "item": 3, "label": 0, "via": "projection"} and det["C"]["status"] == "assigned"
    for f in ("A", "B"):
        assert new["foods"][f] == dict(cls["foods"][f], via="mask")
    assert new["extra_items"] == [] and new["merged_items"] == []


def test_a_winner_that_holds_another_foods_click_by_its_mask_is_not_given_a_second_food():
    pts = {"A": (40.0, 40.0), "B": (140.0, 100.0), "C": (100.0, 20.0)}
    cls = A5_cls(pts)
    new, det = I.apply_fallback(cls, ITEMS, {"C": {1: 400, 2: 3}})                           # item 1 has the points near C, but it holds A's click
    assert new["foods"]["C"]["outcome"] == "missing" and new["foods"]["C"]["item"] is None and det["C"]["status"].startswith("stays missing: the winner holds another food's click")
    assert new["foods"]["A"]["outcome"] == "matched" and new["foods"]["A"]["item"] == 1 and new["merged_items"] == []         # A is not turned into an ambiguous food


def test_two_missing_foods_with_the_same_winner_are_both_ambiguous_and_the_item_is_merged():
    items = ITEMS + [{"item_id": 3, "mask_ids": [3]}]
    pts = {"A": (40.0, 40.0), "C": (100.0, 20.0), "D": (110.0, 130.0)}
    cls = A5_cls(pts, items)
    new, det = I.apply_fallback(cls, items, {"C": {3: 90}, "D": {3: 70}})
    assert new["foods"]["C"]["outcome"] == new["foods"]["D"]["outcome"] == "ambiguous" and new["foods"]["C"]["item"] == new["foods"]["D"]["item"] == 3
    assert new["merged_items"] == [3] and 3 not in new["extra_items"] and det["C"]["status"].startswith("ambiguous")
    assert new["foods"]["A"]["outcome"] == "matched"


def test_an_ambiguous_food_of_a5_stays_ambiguous_and_its_item_stays_merged():
    merged = [{"item_id": 7, "mask_ids": [1, 2]}, {"item_id": 8, "mask_ids": [3]}]
    cls = A5_cls({"A": (40.0, 40.0), "B": (140.0, 100.0), "C": (100.0, 20.0)}, merged)
    new, det = I.apply_fallback(cls, merged, {"C": {7: 300, 8: 0}})
    assert new["foods"]["A"]["outcome"] == new["foods"]["B"]["outcome"] == "ambiguous" and new["foods"]["C"]["outcome"] == "missing"        # the winner 7 holds A's and B's clicks
    assert new["merged_items"] == [7] and new["extra_items"] == [8]


def test_a_food_below_the_thresholds_stays_missing_with_the_reason():
    cls = A5_cls({"A": (40.0, 40.0), "C": (100.0, 20.0)})
    for counts, text in (({1: 0, 2: 0}, "no point of any item"), ({2: 49}, "fewer than 50"), ({2: 60, 1: 40}, "less than 2 times the runner-up")):
        new, det = I.apply_fallback(cls, ITEMS, {"C": counts})
        assert new["foods"]["C"]["outcome"] == "missing" and text in det["C"]["status"]


def test_names_and_volumes_play_no_part_in_the_fallback():
    a = [{"item_id": 1, "mask_ids": [1], "name": "apple", "volume_ml": 1.0}, {"item_id": 2, "mask_ids": [2], "name": "bread", "volume_ml": 1e6}, {"item_id": 3, "mask_ids": [3], "name": "x", "volume_ml": -4.0}]
    b = [{"item_id": 1, "mask_ids": [1], "name": "zzz", "volume_ml": 1e6}, {"item_id": 2, "mask_ids": [2], "name": "qqq", "volume_ml": 1.0}, {"item_id": 3, "mask_ids": [3], "name": "y", "volume_ml": 77.0}]
    pts = {"A": (40.0, 40.0), "C": (100.0, 20.0)}
    ca, cb = A5_cls(pts, a), A5_cls(pts, b)
    assert I.apply_fallback(ca, a, {"C": {3: 99}}) == I.apply_fallback(cb, b, {"C": {3: 99}})


def test_the_rule_never_changes_what_a5_decided_randomised():
    """Random clicks, items and counts: every food that A5 calls matched or ambiguous keeps outcome and item; an assigned food has a winner with at least 50 points and twice the runner-up; an item that
    holds a click by its mask never receives a fallback food; the extra and merged items are consistent with the claims."""
    rng = random.Random(52)
    assigned = ambiguous = blocked = 0
    for case in range(600):
        labels = [1, 2, 3, 253]
        items = [{"item_id": 10 + k, "mask_ids": [lab]} for k, lab in enumerate(rng.sample(labels[:3], rng.randint(1, 3)))]
        if rng.random() < 0.3:
            items[0]["mask_ids"] = items[0]["mask_ids"] + [x for x in labels[:3] if x not in items[0]["mask_ids"]][:1]
        spots = [(40.0, 40.0), (140.0, 100.0), (4.0, 4.0), None, None]                                    # on label 1, on label 2, on label 3, or anywhere
        pts = {}
        for k in range(rng.randint(1, 4)):
            sp = rng.choice(spots)
            pts[f"f{k}"] = sp if sp is not None else (rng.uniform(0, W - 1), rng.uniform(0, H - 1))
        try:
            cls = I.classify_points(pts, items, LM, W, H)
        except ValueError:
            continue
        counts = {f: {it["item_id"]: rng.choice([0, 0, 10, 49, 50, 51, 100, 400]) for it in items} for f in pts}
        new, det = I.apply_fallback(cls, items, counts)
        holders = {c["item"] for c in cls["foods"].values() if c["outcome"] != "missing"}
        for f, c in cls["foods"].items():
            if c["outcome"] != "missing":
                assert new["foods"][f] == dict(c, via="mask")
            else:
                n_ = new["foods"][f]
                assert n_["via"] in (None, "projection")
                if n_["via"] == "projection":
                    assert n_["item"] not in holders
                    win, top, second = I.projection_winner(counts[f])
                    assert win == n_["item"] and top >= 50 and top >= 2 * second
                    assigned += n_["outcome"] == "matched"
                    ambiguous += n_["outcome"] == "ambiguous"
                else:
                    assert n_["outcome"] == "missing" and n_["item"] is None
                    blocked += det[f].get("blocked_by_mask_claim") is not None
        held = {}
        for f, c in new["foods"].items():
            if c["item"] is not None:
                held.setdefault(c["item"], []).append(f)
        assert sorted(new["merged_items"]) == sorted(i for i, fs in held.items() if len(fs) >= 2)
        assert sorted(new["extra_items"]) == sorted(it["item_id"] for it in items if it["item_id"] not in held)
        for f, c in new["foods"].items():
            if c["outcome"] == "matched":
                assert len(held[c["item"]]) == 1
            if c["outcome"] == "ambiguous":
                assert len(held[c["item"]]) >= 2
    assert assigned > 20 and ambiguous > 2 and blocked > 5                                                   # the generator reaches every branch


# ------------------------------------------------------------------------------------------------------------ one scan from files

def scan_files(tmp_path: Path, clouds: dict, depth: float = 0.4):
    scan = tmp_path / "scan"
    frames = _write_frames(scan, [50, 60, 70, 65, 55])
    cam = I.read_frame_camera(frames, 2)
    lift = write_lift(tmp_path / "run.lift.npz", cam, clouds, depth)
    return frames, lift, cam


def test_scan_fallback_assigns_the_item_whose_points_project_near_the_click(tmp_path):
    items = ITEMS + [{"item_id": 3, "mask_ids": [3]}]
    pts = {"A": (40.0, 40.0), "B": (140.0, 100.0), "C": (100.0, 20.0)}
    cls = A5_cls(pts, items)
    clouds = {1: blob(40, 40, 120), 2: blob(140, 100, 120, seed=1), 3: blob(100, 20, 90, seed=2), 253: blob(100, 20, 500, seed=3)}          # the dish (253) is not an item
    frames, lift, cam = scan_files(tmp_path, clouds)
    new, rec = I.scan_fallback(cls, items, pts, frames, 2, lift)
    assert rec["applied"] and rec["radius_px"] == pytest.approx(R_PX) and new["foods"]["C"]["item"] == 3 and new["foods"]["C"]["via"] == "projection"
    assert rec["foods"]["C"]["top"] == 90 and rec["foods"]["C"]["second"] == 0 and new["foods"]["A"]["via"] == "mask"


def test_points_of_the_dish_clutter_and_unlisted_labels_belong_to_no_item(tmp_path):
    items = ITEMS + [{"item_id": 3, "mask_ids": [3]}]
    cls = A5_cls({"A": (40.0, 40.0), "C": (100.0, 20.0)}, items)
    clouds = {253: blob(100, 20, 300), 254: blob(100, 20, 300, seed=1), 9: blob(100, 20, 300, seed=2), 3: blob(100, 20, 10, seed=3)}
    frames, lift, cam = scan_files(tmp_path, clouds)
    new, rec = I.scan_fallback(cls, items, {"A": (40.0, 40.0), "C": (100.0, 20.0)}, frames, 2, lift)
    assert rec["applied"] and new["foods"]["C"]["outcome"] == "missing" and rec["foods"]["C"]["top"] == 10


def test_the_offset_between_the_recorded_and_the_fused_pose_is_tolerated_up_to_the_radius_and_not_beyond(tmp_path):
    items = ITEMS + [{"item_id": 3, "mask_ids": [3]}]
    pts = {"A": (40.0, 40.0), "C": (100.0, 20.0)}
    cls = A5_cls(pts, items)
    for shift, ok in ((0.0, True), (5.0, True), (R_PX - 2.0, True), (R_PX + 12.0, False)):
        frames, lift, cam = scan_files(tmp_path, {3: blob(100 + shift, 20, 150, spread=3.0)})
        new, rec = I.scan_fallback(cls, items, pts, frames, 2, lift)
        assert (new["foods"]["C"]["item"] == 3) is ok, shift


def test_scan_fallback_leaves_the_foods_missing_and_says_why_when_its_input_is_not_usable(tmp_path):
    items = ITEMS + [{"item_id": 3, "mask_ids": [3]}]
    pts = {"A": (40.0, 40.0), "C": (100.0, 20.0)}
    cls = A5_cls(pts, items)
    frames, lift, cam = scan_files(tmp_path, {3: blob(100, 20, 90)})
    for kw, text in (({"lift_path": None}, "no lift file"), ({"lift_path": tmp_path / "gone.npz"}, "no lift file"), ({"frame": 9}, "not in"), ({"frames_path": tmp_path / "nowhere.jsonl"}, "No such file")):
        args = {"frames_path": frames, "frame": 2, "lift_path": lift}
        args.update(kw)
        new, rec = I.scan_fallback(cls, items, pts, args["frames_path"], args["frame"], args["lift_path"])
        assert not rec["applied"] and text in rec["reason"] and new["foods"]["C"]["outcome"] == "missing" and new["foods"]["A"]["via"] == "mask"
    bad = tmp_path / "bad.npz"
    np.savez(bad, lift_label=np.zeros(3, np.int32))
    new, rec = I.scan_fallback(cls, items, pts, frames, 2, bad)
    assert not rec["applied"] and "no xyz" in rec["reason"]
    (tmp_path / "junk.npz").write_bytes(b"junk")
    new, rec = I.scan_fallback(cls, items, pts, frames, 2, tmp_path / "junk.npz")
    assert not rec["applied"] and new["foods"]["C"]["outcome"] == "missing"


def test_scan_fallback_does_nothing_when_no_food_is_missing(tmp_path):
    cls = A5_cls({"A": (40.0, 40.0), "B": (140.0, 100.0)})
    new, rec = I.scan_fallback(cls, ITEMS, {"A": (40.0, 40.0), "B": (140.0, 100.0)}, tmp_path / "none.jsonl", 2, None)
    assert not rec["applied"] and rec["reason"] == "no missing food" and all(c["via"] == "mask" for c in new["foods"].values())


def test_a_run_of_one_item_is_enough_but_only_with_the_points(tmp_path):
    items = [{"item_id": 3, "mask_ids": [3]}]
    pts = {"C": (100.0, 20.0)}
    cls = I.classify_points(pts, items, LM, W, H)
    frames, lift, cam = scan_files(tmp_path, {3: blob(100, 20, 50)})
    assert I.scan_fallback(cls, items, pts, frames, 2, lift)[0]["foods"]["C"]["item"] == 3                   # exactly n points, no runner-up
    frames, lift, cam = scan_files(tmp_path, {3: blob(100, 20, 49)})
    assert I.scan_fallback(cls, items, pts, frames, 2, lift)[0]["foods"]["C"]["outcome"] == "missing"


# ------------------------------------------------------------------------------------------------------------ the session row

@pytest.fixture()
def world(tmp_path):
    return World(tmp_path)


C_CLICK = (100.0, 20.0)


def three_items(scan, arm):
    return default_items() + [{"id": 3, "name": "item three", "volume_ml": 12.0, "mask_ids": [3]}]


def lifts_for(world: World, clouds: dict, roots=("root", "root_m"), only=None):
    """a lift file of every run of the session: <refmasks>/<root>/runs/<arm>/real/<scan>.lift.npz, exactly where the row looks for it (clouds = {label: [pixels]})."""
    cam = I.read_frame_camera(world.scans_root / world.scans[0]["scan_folder"] / "frames.jsonl", world.ref_frame)
    arms = {"FROZEN1": "guided", "CAP": "guided", "SEG": "free", "BASE": "free"}
    for s in world.scans:
        if only is not None and s["scan_folder"] not in only:
            continue
        for arm, mode in arms.items():
            if mode != s["mode"]:
                continue
            for root in roots:
                write_lift(world.refmasks / root / "runs" / arm / "real" / f"{s['scan_folder']}.lift.npz", cam, clouds)


def regions_with_b_on_the_background(world: World):
    """food b's click is at (100, 20): background in the label map (no item mask), where the points of item 3 project"""
    return world.write_regions(points={"a": (40.0, 40.0), "b": C_CLICK})


def test_a_missing_food_is_assigned_by_projection_in_the_session_row_and_the_cell_says_so(world):
    world.fill(three_items)
    world.write_regions(points={"a": (40.0, 40.0), "b": C_CLICK})
    lifts_for(world, {1: blob(40, 40, 100), 2: blob(140, 100, 100, seed=1), 3: blob(100, 20, 100, seed=2)})
    world.run(world.tmp / "regions.csv", out=world.tmp / "o")
    summ = json.loads((world.tmp / "o" / "idmatch" / "summary.json").read_text())
    for comb, c in summ["combinations"].items():
        k = c["counts"]["guided"]
        assert (k["foods"], k["matched"], k["missing"], k["ambiguous"], k["mask_missing"], k["by_projection"], k["projection_ambiguous"]) == (18, 18, 0, 0, 9, 9, 0), comb
        assert c["fallback"]["foods_missing_under_a5"] == 12 and c["fallback"]["assigned"] == 12 and c["fallback"]["stays_missing"] == 0 and c["fallback"]["not_applicable_scans"] == {}
    cells = list(csv.DictReader((world.tmp / "o" / "idmatch" / "cells.csv").open()))
    b = [c for c in cells if c["combination"] == "frozen / automatic" and c["food"] == "P01b"][0]
    a = [c for c in cells if c["combination"] == "frozen / automatic" and c["food"] == "P01a"][0]
    assert b["region_via"] == "projection" and b["region_item"] == "3" and a["region_via"] == "mask" and a["region_item"] == "1"
    fb = list(csv.DictReader((world.tmp / "o" / "idmatch" / "fallback.csv").open()))
    assert len(fb) == 4 * 12 and {r["status"] for r in fb} == {"assigned"} and list(fb[0]) == I.FALLBACK_COLUMNS
    r0 = [r for r in fb if r["combination"] == "frozen / automatic" and r["food"] == "P01b" and r["mode"] == "guided"][0]
    assert (r0["winner_item"], r0["top_points"], r0["second_points"], r0["reference_frame"]) == ("3", "100", "0", "2") and float(r0["click_x"]) == 100.0
    text = (world.tmp / "o" / "SUMMARY.md").read_text()
    assert "Fallback for a click that no item mask contains (amendment A5.2" in text and "12 assigned by projection" in text
    assert "matched (by projection, A5.2)" in text


def test_the_tables_with_the_fallback_equal_those_of_a_click_placed_on_the_item(world):
    """A food assigned by projection is a matched food like any other: the region tables are those of the same session with the click on the mask of that item."""
    world.fill(three_items)
    world.write_regions(path=world.tmp / "r_bg.csv", points={"a": (40.0, 40.0), "b": C_CLICK})
    lifts_for(world, {1: blob(40, 40, 100), 3: blob(100, 20, 100, seed=2)})
    world.run(world.tmp / "r_bg.csv", out=world.tmp / "o_projection")
    world.write_regions(path=world.tmp / "r_on.csv", points={"a": (40.0, 40.0), "b": (2.0, 2.0)})                        # (2, 2) is inside the mask of label 3
    world.run(world.tmp / "r_on.csv", out=world.tmp / "o_mask")
    for fam in ("frozen", "shipped"):
        for order in ("automatic", "masks-first"):
            a = json.loads((world.tmp / "o_projection" / "tables_region" / fam / order / "tables.json").read_text())
            b = json.loads((world.tmp / "o_mask" / "tables_region" / fam / order / "tables.json").read_text())
            assert a == b


def test_without_the_lift_file_the_foods_stay_missing_as_under_a5_and_the_scans_are_listed(world):
    world.fill(three_items)
    world.write_regions(path=world.tmp / "r.csv", points={"a": (40.0, 40.0), "b": C_CLICK})
    world.run(world.tmp / "r.csv", out=world.tmp / "o")
    summ = json.loads((world.tmp / "o" / "idmatch" / "summary.json").read_text())
    c = summ["combinations"]["frozen / automatic"]
    assert c["counts"]["guided"]["missing"] == 9 and c["counts"]["guided"]["by_projection"] == 0 and c["counts"]["guided"]["matched"] == 9
    assert c["fallback"]["assigned"] == 0 and c["fallback"]["stays_missing"] == 12 and len(c["fallback"]["not_applicable_scans"]) == 12
    assert "no lift file" in next(iter(c["fallback"]["not_applicable_scans"].values()))
    text = (world.tmp / "o" / "SUMMARY.md").read_text()
    assert "fallback not applicable on 12 scan(s)" in text and "no lift file" in text


def test_each_order_reads_its_own_lift_file(world):
    world.fill(three_items)
    world.write_regions(path=world.tmp / "r.csv", points={"a": (40.0, 40.0), "b": C_CLICK})
    lifts_for(world, {1: blob(40, 40, 100), 3: blob(100, 20, 100, seed=2)}, roots=("root",))                              # the masks-first runs have no lift file
    world.run(world.tmp / "r.csv", out=world.tmp / "o")
    summ = json.loads((world.tmp / "o" / "idmatch" / "summary.json").read_text())
    assert summ["combinations"]["frozen / automatic"]["fallback"]["assigned"] == 12 and summ["combinations"]["frozen / masks-first"]["fallback"]["assigned"] == 0
    assert summ["combinations"]["shipped / masks-first"]["fallback"]["stays_missing"] == 12


def test_a_winner_that_holds_another_foods_click_leaves_the_food_missing_in_the_row(world):
    world.fill(three_items)
    world.write_regions(path=world.tmp / "r.csv", points={"a": (40.0, 40.0), "b": C_CLICK})
    lifts_for(world, {1: blob(100, 20, 300), 3: blob(100, 20, 20, seed=2)})                                                 # the points near the click are item 1's, which holds a's click
    world.run(world.tmp / "r.csv", out=world.tmp / "o")
    summ = json.loads((world.tmp / "o" / "idmatch" / "summary.json").read_text())
    c = summ["combinations"]["frozen / automatic"]
    assert c["counts"]["guided"]["matched"] == 9 and c["counts"]["guided"]["missing"] == 9 and c["counts"]["guided"]["by_projection"] == 0
    fb = list(csv.DictReader((world.tmp / "o" / "idmatch" / "fallback.csv").open()))
    assert {r["status"] for r in fb} == {"stays missing: the winner holds another food's click by its mask"}


def test_one_scan_with_a_singular_reference_pose_does_not_stop_the_row(world):
    world.fill(three_items)
    world.write_regions(path=world.tmp / "r.csv", points={"a": (40.0, 40.0), "b": C_CLICK})
    lifts_for(world, {1: blob(40, 40, 100), 3: blob(100, 20, 100, seed=2)})
    broken = world.scans[0]["scan_folder"]
    f = world.scans_root / broken / "frames.jsonl"
    rows = [json.loads(ln) for ln in f.read_text().splitlines()]
    for r in rows:
        if r["index"] == world.ref_frame:
            r["transform"] = [[1.0, 0.0, 0.0, 0.1], [0.0, 0.5, 0.8, 0.2], [0.0, 0.5, 0.8, 0.3], [0.0, 0.0, 0.0, 1.0]]
    f.write_text("".join(json.dumps(r) + "\n" for r in rows))
    world.run(world.tmp / "r.csv", out=world.tmp / "o")
    text = (world.tmp / "o" / "SUMMARY.md").read_text()
    assert "LinAlgError" not in text and text.split("## P1 under region identity")[1].count("NOT PRODUCED") == 0 and (world.tmp / "o" / "tables_region" / "frozen" / "automatic" / "tables.md").exists()
    summ = json.loads((world.tmp / "o" / "idmatch" / "summary.json").read_text())
    c = summ["combinations"]["frozen / automatic"]["fallback"]
    assert c["assigned"] == 11 and c["stays_missing"] == 1 and "singular" in c["not_applicable_scans"][broken]


def test_the_fetch_list_and_the_row_use_the_same_set_folder_for_the_lift_file_of_the_masks_first_run(world, capsys):
    """The masks-first root keeps its result file under another set folder than the automatic root: the list names (and the row reads) the lift file under the set folder of the AUTOMATIC run."""
    world.fill(three_items)
    reg = world.write_regions(path=world.tmp / "r.csv", points={"a": (40.0, 40.0), "b": C_CLICK})
    for f in sorted((world.fetch / "root_m" / "runs").glob("*/real/*.json")):
        target = f.parent.parent / "other" / f.name
        target.parent.mkdir(exist_ok=True)
        f.rename(target)
    args = ["--fetch", str(world.fetch), "--items", str(world.ip), "--scans", str(world.sp), "--scans-root", str(world.scans_root), "--regions", str(reg)]
    capsys.readouterr()
    I.main(["refmask-list", "--kind", "lifts", *args])
    lifts = [ln for ln in capsys.readouterr().out.splitlines() if ln]
    assert len(lifts) == 48 and all("/real/" in m for m in lifts) and not any("/other/" in m for m in lifts)
    cam = I.read_frame_camera(world.scans_root / world.scans[0]["scan_folder"] / "frames.jsonl", world.ref_frame)
    for m in lifts:
        write_lift(world.refmasks / m, cam, {1: blob(40, 40, 100), 3: blob(100, 20, 100, seed=2)})
    world.run(reg, out=world.tmp / "o")
    summ = json.loads((world.tmp / "o" / "idmatch" / "summary.json").read_text())
    assert summ["combinations"]["frozen / masks-first"]["fallback"]["assigned"] == 12 and summ["combinations"]["frozen / automatic"]["fallback"]["assigned"] == 12


def test_the_fallback_does_not_change_the_registered_tables(world):
    world.fill(three_items)
    world.write_regions(path=world.tmp / "r.csv", points={"a": (40.0, 40.0), "b": C_CLICK})
    lifts_for(world, {1: blob(40, 40, 100), 3: blob(100, 20, 100, seed=2)})
    world.run(None, out=world.tmp / "o_without")
    world.run(world.tmp / "r.csv", out=world.tmp / "o_with")
    for f in sorted((world.tmp / "o_without" / "tables").glob("*/*/tables.*")):
        assert f.read_bytes() == (world.tmp / "o_with" / "tables" / f.relative_to(world.tmp / "o_without" / "tables")).read_bytes()


# ------------------------------------------------------------------------------------------------------------ the lists of files to fetch

def test_the_fetch_lists_name_label_maps_and_lift_files_of_both_orders(world, capsys):
    world.fill(three_items)
    reg = world.write_regions()
    args = ["--fetch", str(world.fetch), "--items", str(world.ip), "--scans", str(world.sp), "--scans-root", str(world.scans_root), "--regions", str(reg)]

    def listing(*extra):
        capsys.readouterr()
        I.main(["refmask-list", *extra, *args])
        return [ln for ln in capsys.readouterr().out.splitlines() if ln]
    masks = listing()
    lifts = listing("--kind", "lifts")
    both = listing("--kind", "all")
    assert len(masks) == 24 and all(m.endswith(".png") and m.startswith("root/") for m in masks)                          # 12 scans x 2 pipelines, as before A5.2
    assert len(lifts) == 48 and all(m.endswith(".lift.npz") for m in lifts) and len({m.split("/")[0] for m in lifts}) == 2     # 12 scans x 2 pipelines x 2 orders
    assert sorted(both) == sorted(masks + lifts)
    assert any(m.startswith("root_m/runs/FROZEN1/real/") for m in lifts) and any(m.startswith("root/runs/BASE/real/") for m in lifts)


def test_with_the_fetched_label_maps_only_the_runs_with_a_missing_food_are_listed(world, capsys):
    world.fill(three_items)
    reg = world.write_regions(path=world.tmp / "r.csv")                                                                    # a on (40, 40), b on (140, 100): nothing is missing
    first = world.scans[0]["scan_folder"]
    rows, _ = I.read_regions(reg)
    for r in rows:
        if r["scan_folder"] == first and r["item_id"].endswith("b"):
            r["x"], r["y"] = C_CLICK                                                                                         # only the first scan has a click on the background
    I.write_regions(reg, rows)
    args = ["--fetch", str(world.fetch), "--items", str(world.ip), "--scans", str(world.sp), "--scans-root", str(world.scans_root), "--regions", str(reg)]
    capsys.readouterr()
    I.main(["refmask-list", "--kind", "lifts", "--refmasks", str(world.refmasks), *args])
    lifts = [ln for ln in capsys.readouterr().out.splitlines() if ln]
    assert sorted(lifts) == sorted(f"{root}/runs/{arm}/real/{first}.lift.npz" for root in ("root", "root_m") for arm in ("FROZEN1", "CAP"))
    capsys.readouterr()
    I.main(["refmask-list", "--kind", "lifts", *args])
    assert len([ln for ln in capsys.readouterr().out.splitlines() if ln]) == 48                                           # without --refmasks: every run


def test_a_run_whose_label_map_is_missing_needs_no_lift_file(world, capsys):
    world.fill(three_items)
    reg = world.write_regions(path=world.tmp / "r.csv", points={"a": (40.0, 40.0), "b": C_CLICK})
    import shutil
    shutil.rmtree(world.refmasks)
    args = ["--fetch", str(world.fetch), "--items", str(world.ip), "--scans", str(world.sp), "--scans-root", str(world.scans_root), "--regions", str(reg)]
    capsys.readouterr()
    I.main(["refmask-list", "--kind", "lifts", "--refmasks", str(world.refmasks), *args])
    assert capsys.readouterr().out.strip() == ""


# ------------------------------------------------------------------------------------------------------------ the rehearsal check and the unchanged check (development)

def test_the_rehearsal_check_counts_missing_foods_changes_of_earlier_outcomes_and_the_projection_alone(world):
    from eval import realsession_idmatch_dev as V
    world.fill(three_items)
    reg = world.write_regions(path=world.tmp / "r.csv", points={"a": (40.0, 40.0), "b": (140.0, 100.0)})
    lifts_for(world, {1: blob(40, 40, 100), 2: blob(140, 100, 100, seed=1), 3: blob(100, 20, 60, seed=2)})
    res = V.rehearsal_check(world.ip, world.sp, world.scans_root, world.fetch, reg, world.refmasks, world.tmp / "chk")
    st = res["stats"]
    assert res["cells"] == 4 * 24 and st["foods"] == 96 and st["missing_under_a5"] == 0 and st["assigned_by_projection"] == 0 and st["earlier_changed"] == 0
    assert st["mask_claims"] == 96 and st["projection_agrees_with_mask"] == 96 and st["projection_differs_from_mask"] == 0 and st["projection_no_assignment"] == 0 and st["registered_agrees_with_region"] in range(0, 97)
    md = (world.tmp / "chk" / "rehearsal_fallback.md").read_text()
    assert "Foods missing under A5 (masks only): 0; assigned by the fallback: 0" in md and "the same item as the mask in 96" in md and "label agreement" in md
    rows = list(csv.DictReader((world.tmp / "chk" / "rehearsal_fallback.csv").open()))
    assert list(rows[0]) == V.REHEARSAL_COLUMNS and len(rows) == 96
    assert all(r["projection_item"] == r["mask_item"] for r in rows)
    # a click on the background: missing under A5, assigned by the fallback; the other foods are untouched
    reg2 = world.write_regions(path=world.tmp / "r2.csv", points={"a": (40.0, 40.0), "b": C_CLICK})
    lifts_for(world, {1: blob(40, 40, 100), 3: blob(100, 20, 100, seed=2)})
    res2 = V.rehearsal_check(world.ip, world.sp, world.scans_root, world.fetch, reg2, world.refmasks, world.tmp / "chk2")
    assert res2["stats"]["missing_under_a5"] == 48 and res2["stats"]["assigned_by_projection"] == 48 and res2["stats"]["earlier_changed"] == 0 and res2["stats"]["mask_claims"] == 48


def _folder(tmp_path: Path, name: str, cells: list[dict], summary: dict, extra_files=("s",)):
    d = tmp_path / name
    d.mkdir()
    with (d / "val_cells.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cells[0]))
        w.writeheader()
        w.writerows(cells)
    (d / "val_compare.json").write_text(json.dumps(summary))
    (d / "val_scene_status.csv").write_text("scene\ns1\n")
    (d / "val_gt_clicks.csv").write_text("scan_folder\ns1\n")
    return d


def test_the_unchanged_check_accepts_added_columns_and_quantities_and_refuses_a_moved_number(tmp_path):
    from eval import realsession_idmatch_dev as V
    cells = [{"order": "automatic", "scene": "s1", "gid": "1", "Z_item": "1", "Z_err": "2.5"}, {"order": "automatic", "scene": "s1", "gid": "2", "Z_item": "", "Z_err": ""}]
    old = _folder(tmp_path, "old", cells, {"Z": {"assigned": 1}, "G": {"assigned": 2}})
    new_cells = [dict(c, ZF_item=c["Z_item"], ZF_via="mask") for c in cells]
    new = _folder(tmp_path, "new", new_cells, {"Z": {"assigned": 1}, "G": {"assigned": 2}, "ZF": {"assigned": 2}})
    c = V.unchanged_check(old, new)
    assert c["pass"] and c["new_columns_added"] == ["ZF_item", "ZF_via"] and c["summary_quantities_added"] == 1 and c["cells_with_a_changed_old_column"] == 0
    assert "PASS" in V.unchanged_check_markdown(c, "t")
    moved = _folder(tmp_path, "moved", [dict(new_cells[0], Z_err="2.50001"), new_cells[1]], {"Z": {"assigned": 1}, "G": {"assigned": 2}})
    c2 = V.unchanged_check(old, moved)
    assert not c2["pass"] and c2["cells_with_a_changed_old_column"] == 1
    changed = _folder(tmp_path, "changed", new_cells, {"Z": {"assigned": 2}, "G": {"assigned": 2}})
    c3 = V.unchanged_check(old, changed)
    assert not c3["pass"] and c3["summary_quantities_changed_or_removed"] == ["/Z/assigned"]
    removed = _folder(tmp_path, "removed", new_cells, {"Z": {}, "G": {"assigned": 2}})
    assert not V.unchanged_check(old, removed)["pass"]
    reordered = _folder(tmp_path, "reordered", [dict(reversed(list(c.items()))) for c in new_cells], {"Z": {"assigned": 1}, "G": {"assigned": 2}})
    assert not V.unchanged_check(old, reordered)["pass"]                                                                   # the old columns must keep their order
