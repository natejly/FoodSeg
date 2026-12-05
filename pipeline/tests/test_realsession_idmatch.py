"""pipeline/eval/realsession_idmatch.py: amendment A5 of docs/REAL_SESSION_PREREG.md (region identity).  Synthetic frames, label maps, sheets and run files only."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_driver as D  # noqa: E402
from eval import realsession_idmatch as I  # noqa: E402
from eval import realsession_score as S  # noqa: E402
from eval import realsession_sheet as R  # noqa: E402
from test_realsession_score import _write  # noqa: E402

W, H = 192, 144                    # the synthetic "full resolution" image
MW, MH = 96, 72                    # the saved label maps are half resolution, as the real ones (960 x 720 for 1920 x 1440)


# ------------------------------------------------------------------------------------------------------------ rule REF

def _transform(elev_deg: float) -> list[list[float]]:
    """ARKit camera-to-world of a camera looking down at `elev_deg` below the horizon: the camera z axis is (0, sin e, cos e), so transform[1][2] = sin e."""
    e = math.radians(elev_deg)
    return [[1.0, 0.0, 0.0, 0.1], [0.0, math.cos(e), math.sin(e), 0.2], [0.0, -math.sin(e), math.cos(e), 0.3], [0.0, 0.0, 0.0, 1.0]]


def _write_frames(scan_dir: Path, elevations, tracking=None, indices=None, w=W, h=H) -> Path:
    scan_dir.mkdir(parents=True, exist_ok=True)
    p = scan_dir / "frames.jsonl"
    with p.open("w") as f:
        for k, e in enumerate(elevations):
            f.write(json.dumps({"index": (indices[k] if indices else k), "timestamp": 0.1 * k, "trackingState": (tracking[k] if tracking else "normal"),
                                "intrinsics": [[100.0, 0, 96], [0, 100.0, 72], [0, 0, 1]], "transform": _transform(e), "imageWidth": w, "imageHeight": h}) + "\n")
    return p


@pytest.mark.parametrize("n,k", [(0, 0), (1, 1), (5, 5), (10, 10), (24, 10), (32, 10), (50, 10), (51, 11), (292, 59), (207, 42), (1125, 225)])
def test_number_of_candidates_is_the_first_fifth_at_least_ten_at_most_all(n, k):
    assert I.n_candidates(n) == k


def test_overhead_score_is_the_cosine_to_straight_down(tmp_path):
    p = _write_frames(tmp_path / "s", [90, 60, 30, 0])
    fr = I.read_frames(p)
    assert [round(f["u"], 9) for f in fr] == [1.0, round(math.sin(math.radians(60)), 9), round(math.sin(math.radians(30)), 9), 0.0]
    assert fr[0]["w"] == W and fr[0]["h"] == H and fr[0]["tracking"] == "normal"


def test_the_reference_frame_is_the_steepest_among_the_first_frames_only(tmp_path):
    elev = [40, 55, 62, 50, 58, 61, 45, 52, 57, 49, 65, 88, 89, 70, 50, 40, 60, 62, 64, 66, 68, 69, 70, 71, 40, 40, 40, 40, 40, 40]      # 30 frames: K = 10
    cands = I.reference_candidates(_write_frames(tmp_path, elev).parent)
    assert [c["index"] for c in cands][:3] == [2, 5, 4] and len(cands) == 10                                       # 88 and 89 degrees lie outside the first ten frames
    assert [c["rank"] for c in cands] == list(range(10))
    assert max(c["index"] for c in cands) <= 9
    long = [30.0] * 60 + [89.0] * 5                                                                                # n = 65: K = 13, the steep frames are not candidates
    assert all(c["index"] < 13 for c in I.reference_candidates(_write_frames(tmp_path / "b", long).parent))


def test_ties_go_to_the_smaller_index_and_a_tiny_difference_is_a_tie(tmp_path):
    fr = [{"index": i, "tracking": "normal", "u": u, "w": W, "h": H} for i, u in enumerate([0.5, 0.9, 0.9 + 5e-10, 0.9 - 5e-10, 0.8])]
    assert [c["index"] for c in I.ranked_candidates(fr)][:4] == [1, 2, 3, 4]                                       # u within 1e-9 of the maximum: the smaller index first
    fr2 = [{"index": i, "tracking": "normal", "u": u, "w": W, "h": H} for i, u in enumerate([0.5, 0.9, 0.9 + 5e-8])]
    assert [c["index"] for c in I.ranked_candidates(fr2)] == [2, 1, 0]                                             # a difference of 5e-8 is not a tie
    assert I.ranked_candidates([]) == []


def test_frames_that_are_not_tracking_normally_are_not_candidates_unless_none_is(tmp_path):
    fr = [{"index": i, "tracking": t, "u": u, "w": W, "h": H} for i, (t, u) in enumerate([("limited", 0.99), ("normal", 0.5), ("normal", 0.6), ("notAvailable", 0.95)])]
    assert [c["index"] for c in I.ranked_candidates(fr)] == [2, 1]
    allbad = [{"index": i, "tracking": "limited", "u": u, "w": W, "h": H} for i, u in enumerate([0.1, 0.7, 0.3])]
    assert [c["index"] for c in I.ranked_candidates(allbad)] == [1, 2, 0]


def test_candidates_are_ranked_by_the_frame_index_value_not_the_file_position_for_ties():
    fr = [{"index": 7, "tracking": "normal", "u": 0.8, "w": W, "h": H}, {"index": 3, "tracking": "normal", "u": 0.8, "w": W, "h": H}]
    assert [c["index"] for c in I.ranked_candidates(fr)] == [3, 7]


# ------------------------------------------------------------------------------------------------------------ annotation file

def _rows(scan="s1", frame=0, pts=(("P01a", 40.0, 40.0), ("P01b", 140.0, 100.0)), **extra):
    return [dict(scan_folder=scan, item_id=i, frame=frame, x=x, y=y, **extra) for i, x, y in pts]


def test_regions_roundtrip_comments_and_optional_columns(tmp_path):
    p = tmp_path / "regions.csv"
    I.write_regions(p, _rows("s2", 3, rank=1, annotated_at="2026-12-05T10:00:00", image_w=W, image_h=H) + _rows("s1", 0, rank=0, annotated_at="t", image_w=W, image_h=H))
    rows, problems = I.read_regions(p)
    assert problems == [] and [r["scan_folder"] for r in rows] == ["s1", "s1", "s2", "s2"] and rows[2]["frame"] == 3 and rows[2]["x"] == 40.0 and rows[2]["rank"] == "1"
    typed = tmp_path / "typed.csv"
    typed.write_text("# typed by hand: one point per food\nscan_folder,item_id,frame,x,y\n\ns1,P01a,0,40,40\ns1,P01b, 0 ,140.5, 100\n# a comment\n")
    rows, problems = I.read_regions(typed)
    assert problems == [] and len(rows) == 2 and rows[1]["x"] == 140.5 and rows[1]["frame"] == 0


@pytest.mark.parametrize("text,msg", [("scan_folder,item_id,frame,x\ns1,P01a,0,40\n", "missing column"),
                                      ("scan_folder,item_id,frame,x,y\ns1,P01a,zero,40,40\n", "frame"),
                                      ("scan_folder,item_id,frame,x,y\ns1,P01a,1.5,40,40\n", "integer"),
                                      ("scan_folder,item_id,frame,x,y\ns1,P01a,0,nan,40\n", "finite"),
                                      ("scan_folder,item_id,frame,x,y\n,P01a,0,1,2\n", "required"),
                                      ("", "empty")])
def test_regions_problems_are_reported_not_raised(tmp_path, text, msg):
    p = tmp_path / "r.csv"
    p.write_text(text)
    rows, problems = I.read_regions(p)
    assert rows == [] and any(msg in x for x in problems)
    assert I.read_regions(tmp_path / "absent.csv")[1][0].endswith("not found")


def test_merge_replaces_one_scan_and_keeps_the_others(tmp_path):
    p = tmp_path / "r.csv"
    I.write_regions(p, _rows("a", 1) + _rows("b", 2))
    I.merge_scan_rows(p, "a", _rows("a", 5, pts=(("P01a", 1.0, 2.0), ("P01b", 3.0, 4.0))))
    rows, _ = I.read_regions(p)
    assert sorted((r["scan_folder"], r["frame"]) for r in rows) == [("a", 5), ("a", 5), ("b", 2), ("b", 2)]
    assert not list(tmp_path.glob("*.tmp"))                                                                        # atomic: no temporary file is left
    I.merge_scan_rows(p, "c", _rows("c", 0))
    assert {r["scan_folder"] for r in I.read_regions(p)[0]} == {"a", "b", "c"}


CANDS = [{"index": 4, "u": 0.9, "w": W, "h": H, "rank": 0, "tracking": "normal"}, {"index": 2, "u": 0.8, "w": W, "h": H, "rank": 1, "tracking": "normal"}]
FOODS = ["P01a", "P01b"]


def test_valid_annotation_gives_frame_rank_and_points():
    probs, info = I.validate_scan_rows("s1", FOODS, _rows(frame=2), CANDS)
    assert probs == [] and info["frame"] == 2 and info["rank"] == 1 and info["points"] == {"P01a": (40.0, 40.0), "P01b": (140.0, 100.0)} and (info["w"], info["h"]) == (W, H)


@pytest.mark.parametrize("rows,msg", [
    ([], "no annotation"),
    (_rows(frame=4)[:1], "no point for food"),
    (_rows(frame=4) + _rows(frame=4, pts=(("P01c", 5.0, 5.0),)), "not foods of this scan"),
    (_rows(frame=4, pts=(("P01a", 40.0, 40.0), ("P01a", 41.0, 41.0), ("P01b", 140.0, 100.0))), "one point per food"),
    ([dict(_rows(frame=4)[0]), dict(_rows(frame=3)[1])], "several frames"),
    (_rows(frame=3), "not a candidate of rule REF"),
    (_rows(frame=4, pts=(("P01a", 40.0, 40.0), ("P01b", float(W), 100.0))), "outside"),
    (_rows(frame=4, pts=(("P01a", -0.5, 40.0), ("P01b", 140.0, 100.0))), "outside"),
    (_rows(frame=4, pts=(("P01a", 40.2, 40.7), ("P01b", 40.9, 40.1))), "same pixel"),
    (_rows(frame=4, image_w=999, image_h=H), "image_w"),
])
def test_invalid_annotations_are_refused_with_the_reason(rows, msg):
    probs, info = I.validate_scan_rows("s1", FOODS, rows, CANDS)
    assert info is None and any(msg in p for p in probs), probs


def test_a_scan_whose_frames_file_is_missing_is_refused():
    probs, info = I.validate_scan_rows("s1", FOODS, _rows(frame=4), None)
    assert info is None and any("frames.jsonl" in p for p in probs)


def test_the_last_pixel_row_and_column_are_inside_the_image():
    probs, info = I.validate_scan_rows("s1", FOODS, _rows(frame=4, pts=(("P01a", 0.0, 0.0), ("P01b", W - 1e-6, H - 1e-6))), CANDS)
    assert probs == [] and info is not None


# ------------------------------------------------------------------------------------------------------------ label maps, claims, outcomes

def _label_map(regions: dict[int, tuple[int, int, int, int]], shape=(MH, MW)) -> np.ndarray:
    m = np.zeros(shape, np.uint8)
    for lab, (r0, r1, c0, c1) in regions.items():
        m[r0:r1, c0:c1] = lab
    return m


LM = _label_map({1: (10, 30, 10, 30), 2: (40, 60, 60, 80), 3: (0, 4, 0, 4), 253: (60, 70, 0, 10), 254: (62, 72, 90, 96)})
ITEMS = [{"item_id": 1, "mask_ids": [1]}, {"item_id": 2, "mask_ids": [2]}]


def test_map_pixel_scaling_floor_and_edges():
    assert I.map_pixel(40.0, 40.0, W, H, MW, MH) == (20, 20)
    assert I.map_pixel(41.99, 41.99, W, H, MW, MH) == (20, 20) and I.map_pixel(42.0, 42.0, W, H, MW, MH) == (21, 21)
    assert I.map_pixel(0.0, 0.0, W, H, MW, MH) == (0, 0)
    assert I.map_pixel(W - 1e-9, H - 1e-9, W, H, MW, MH) == (MH - 1, MW - 1)
    assert I.map_pixel(W + 5.0, 10.0, W, H, MW, MH) is None and I.map_pixel(-1.0, 10.0, W, H, MW, MH) is None
    assert I.map_pixel(10.0, 10.0, 1920, 1440, 960, 720) == (5, 5)                                                 # the real sizes: a map pixel covers 2 x 2 image pixels


def test_each_food_is_claimed_by_the_item_whose_mask_holds_its_point():
    cls = I.classify_points({"A": (40.0, 40.0), "B": (140.0, 100.0)}, ITEMS, LM, W, H)
    assert cls["foods"]["A"] == {"outcome": "matched", "item": 1, "label": 1} and cls["foods"]["B"] == {"outcome": "matched", "item": 2, "label": 2}
    assert cls["merged_items"] == [] and cls["extra_items"] == []


def test_a_point_on_background_clutter_container_an_unused_label_or_outside_the_map_is_missing():
    pts = {"bg": (100.0, 20.0), "clutter": (10.0, 130.0), "container": (190.0, 140.0), "unused": (4.0, 4.0), "gone": (140.0, 100.0), "outside": (W + 5.0, 10.0)}
    cls = I.classify_points(pts, [{"item_id": 1, "mask_ids": [1]}], LM, W, H)
    assert {k: v["outcome"] for k, v in cls["foods"].items()} == {k: "missing" for k in pts}
    assert cls["foods"]["clutter"]["label"] == 253 and cls["foods"]["container"]["label"] == 254 and cls["foods"]["unused"]["label"] == 3 and cls["foods"]["bg"]["label"] == 0
    assert cls["foods"]["outside"]["label"] is None                                                   # the point lies outside the map: no label at all
    assert cls["extra_items"] == [1]                                                                               # item 1 claims nothing


def test_two_foods_in_one_item_are_both_ambiguous_and_the_item_is_merged_not_extra():
    merged = [{"item_id": 7, "mask_ids": [1, 2]}, {"item_id": 8, "mask_ids": [3]}]
    cls = I.classify_points({"A": (40.0, 40.0), "B": (140.0, 100.0)}, merged, LM, W, H)
    assert cls["foods"]["A"]["outcome"] == cls["foods"]["B"]["outcome"] == "ambiguous" and cls["foods"]["A"]["item"] == 7
    assert cls["merged_items"] == [7] and cls["extra_items"] == [8]                                                # the other item claims no point: extra


def test_an_item_made_of_several_labels_is_claimed_through_any_of_them():
    items = [{"item_id": 5, "mask_ids": [1, 3]}, {"item_id": 6, "mask_ids": [2]}]
    cls = I.classify_points({"A": (4.0, 4.0), "B": (140.0, 100.0)}, items, LM, W, H)
    assert cls["foods"]["A"] == {"outcome": "matched", "item": 5, "label": 3}


def test_a_fragment_without_a_point_is_extra_and_never_added_to_a_food():
    frag = ITEMS + [{"item_id": 9, "mask_ids": [3]}]
    cls = I.classify_points({"A": (40.0, 40.0), "B": (140.0, 100.0)}, frag, LM, W, H)
    assert cls["extra_items"] == [9] and cls["foods"]["A"]["item"] == 1


def test_a_label_shared_by_two_items_is_an_error_not_a_guess():
    with pytest.raises(ValueError, match="belongs to items"):
        I.classify_points({"A": (40.0, 40.0)}, [{"item_id": 1, "mask_ids": [1]}, {"item_id": 2, "mask_ids": [1, 2]}], LM, W, H)


def test_names_and_volumes_play_no_part_in_the_outcome():
    a = [{"item_id": 1, "mask_ids": [1], "name": "apple", "volume_ml": 1.0}, {"item_id": 2, "mask_ids": [2], "name": "bread", "volume_ml": 1e6}]
    b = [{"item_id": 1, "mask_ids": [1], "name": "zzz", "volume_ml": 1e6}, {"item_id": 2, "mask_ids": [2], "name": "qqq", "volume_ml": 1.0}]
    pts = {"A": (40.0, 40.0), "B": (140.0, 100.0)}
    assert I.classify_points(pts, a, LM, W, H) == I.classify_points(pts, b, LM, W, H)


# ------------------------------------------------------------------------------------------------------------ the click taken from the ground truth

def _blob(shape, r0, r1, c0, c1):
    m = np.zeros(shape, bool)
    m[r0:r1, c0:c1] = True
    return m


def test_gt_click_is_the_centre_of_a_convex_mask():
    m = _blob((40, 60), 10, 20, 20, 40)                          # rows 10..19, columns 20..39: centroid (30.0, 15.0) -> pixel (30, 15)
    assert I.gt_click_point(m) == (30.5, 15.5)
    single = np.zeros((5, 5), bool)
    single[3, 1] = True
    assert I.gt_click_point(single) == (1.5, 3.5)


def test_gt_click_of_a_ring_moves_to_the_nearest_mask_pixel():
    m = _blob((40, 40), 10, 31, 10, 31) & ~_blob((40, 40), 15, 26, 15, 26)        # a ring around the centre (20.5, 20.5): the centroid pixel (20, 20) is in the hole
    x, y = I.gt_click_point(m)
    assert m[int(y), int(x)] and (x, y) != (20.5, 20.5)
    assert abs(x - 20.5) + abs(y - 20.5) == pytest.approx(6.0)                    # the hole (rows and columns 15..25) is 11 wide: the nearest ring pixel centres are 6 pixels from the centre along one axis
    assert (x, y) == (20.5, 14.5)                                                 # four ring pixels tie (top, bottom, left, right): the smallest y wins, the top of the ring (row 14, column 20)


def test_gt_click_tie_rule_is_smallest_y_then_smallest_x():
    m = np.zeros((9, 9), bool)
    m[1, 4] = m[7, 4] = m[4, 1] = m[4, 7] = True                                  # four pixels at the same distance from the centroid (4.5, 4.5)
    assert I.gt_click_point(m) == (4.5, 1.5)
    m2 = np.zeros((9, 9), bool)
    m2[4, 1] = m2[4, 7] = True                                                    # same distance left and right: smallest x
    assert I.gt_click_point(m2) == (1.5, 4.5)


def test_gt_click_of_a_split_mask_lies_on_the_mask():
    m = np.zeros((30, 60), bool)
    m[10:15, 5:10] = True
    m[10:15, 45:50] = True                                                        # centroid between the two parts, in the background
    x, y = I.gt_click_point(m)
    assert m[int(y), int(x)]


def test_gt_visibility_threshold_and_empty_mask():
    assert I.gt_visible(_blob((100, 100), 0, 20, 0, 25)) and not I.gt_visible(_blob((100, 100), 0, 20, 0, 24))      # 500 pixels or more
    with pytest.raises(ValueError):
        I.gt_click_point(np.zeros((4, 4), bool))


# ------------------------------------------------------------------------------------------------------------ the session row, end to end on a synthetic session

FOODS_TRUTH = [("apple", 100.0, "round"), ("bread", 140.0, "thin")]
ARMS = {"FROZEN1": "guided", "CAP": "guided", "SEG": "free", "BASE": "free"}


class World:
    """A synthetic session: `plates` plates with two foods each (names 'apple', 'bread'), 3 guided + 1 free scan per plate, frames.jsonl and meta.json per scan folder, run files in `fetch/root` and
    `fetch/root_m`, label maps of the reference frame in `refmasks/root/runs/<arm>/real/<scan>.masks/`, and `regions.csv` with the points of the foods at the centre of their regions."""

    def __init__(self, tmp: Path, plates: int = 3):
        self.tmp, self.plates = tmp, plates
        self.scans_root, self.fetch, self.refmasks = tmp / "scans", tmp / "fetch", tmp / "out" / "refmasks"
        self.items, self.scans = [], []
        for p in range(1, plates + 1):
            pid = f"P{p:02d}"
            for k, (name, vol, shape) in enumerate(FOODS_TRUTH):
                g = round(vol * R.water_density_g_ml(20.0), 5)
                self.items.append(dict(plate_id=pid, item_id=f"{pid}{'ab'[k]}", kind="food", food_name=name, shape_class=shape, bagged="no", mass_before_g=vol, mass_after_g=vol,
                                       disp_1_g=g, disp_2_g=g, disp_3_g=g, holder_blank_g=0, water_temp_c=20.0, kcal_per_100g=100))
            for slot, mode, rep in (("g1", "guided", 1), ("g2", "guided", 2), ("g3", "guided", 3), ("f1", "free", 1)):
                self.scans.append(dict(scan_folder=f"20261205_{p:02d}{rep}000_{pid.lower()}_{slot}", plate_id=pid, mode=mode, repeat=rep,
                                       stop_reason="free" if mode == "free" else "covered", scan_valid="yes"))
        self.ip = _write(tmp / "items.csv", R.ITEM_COLUMNS, self.items)
        self.sp = _write(tmp / "scans.csv", R.SCAN_COLUMNS, self.scans)
        for s in self.scans:
            _write_frames(self.scans_root / s["scan_folder"], [50, 60, 70, 65, 55, 45, 62, 58, 61, 59, 66, 67])         # K = 10; the steepest of the first ten is index 2 (70 degrees)
            (self.scans_root / s["scan_folder"] / "meta.json").write_text(json.dumps({"savedFrames": 300, "guideMode": s["mode"], "scanMode": "plated"}))
        self.ref_frame = 2
        self.validated = R.validate_session(self.ip, self.sp)
        assert self.validated["errors"] == []

    def folders(self, mode=None):
        return [s["scan_folder"] for s in self.scans if mode in (None, s["mode"])]

    def write_run(self, root: str, scan: str, arm: str, items: list[dict], lm: np.ndarray | None = LM, status="ok", error=None):
        f = self.fetch / root / "runs" / arm / "real" / f"{scan}.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        body = {"scene": scan, "status": status, "items": [dict({"kind": "single", "mass_g": it["volume_ml"], "kcal": it["volume_ml"], "volume_pipeline_ml": it["volume_ml"]}, **it) for it in items],
                "support": {"pose_correct": {"refine": {"mode": "refine", "gain_all": 0.5, "gain_obj": 0.6}}, "carve": {"used": True, "why": "w"}}}
        if error:
            body = {"scene": scan, "error": error}
        f.write_text(json.dumps(body))
        if root == "root" and lm is not None:
            d = self.refmasks / "root" / "runs" / arm / "real" / f"{scan}.masks"
            d.mkdir(parents=True, exist_ok=True)
            Image.fromarray(lm).save(d / f"{self.ref_frame:06d}.png")

    def fill(self, items_for=None, lm=LM, roots=("root", "root_m")):
        """Run files for every scan and arm: `items_for(scan, arm)` -> list of item dicts; default = two correctly sized items over the two regions, names that match nothing."""
        for s in self.scans:
            for arm, mode in ARMS.items():
                if mode != s["mode"]:
                    continue
                for root in roots:
                    its = items_for(s["scan_folder"], arm) if items_for else default_items()
                    self.write_run(root, s["scan_folder"], arm, its, lm)

    def write_regions(self, path=None, points=None, skip=(), frame=None):
        pts = points or {"a": (40.0, 40.0), "b": (140.0, 100.0)}
        rows = []
        for s in self.scans:
            if s["scan_folder"] in skip:
                continue
            pid = s["plate_id"]
            for k, key in enumerate("ab"):
                rows.append(dict(scan_folder=s["scan_folder"], item_id=f"{pid}{key}", frame=self.ref_frame if frame is None else frame, x=pts[key][0], y=pts[key][1], rank=0))
        return I.write_regions(path or self.tmp / "regions.csv", rows)

    def run(self, regions, out=None, a3=None, submitted_dir=None, parts=None, boot=60):
        out = out or self.tmp / "out"
        log = self.tmp / "log.md"
        return D.run_scoring(self.tmp, out, self.fetch, self.scans_root, log, "synthetic", boot, 1, a3 or D_NO_A3, None, self.ip, self.sp, None, parts, False, None,
                             regions, self.refmasks, submitted_dir)


D_NO_A3 = {"registered": False, "primary": None, "primary_order": None, "primary_pipeline": None, "family": None, "mode": None, "message": "x"}
A3_FZ = {"registered": True, "primary": "masks-first", "primary_order": "masks-first", "primary_pipeline": "FROZEN1", "family": "frozen", "mode": "guided", "message": "x"}


def default_items(vol_a=100.0, vol_b=140.0):
    """item 1 sits on region 1 (the food at (40, 40)), item 2 on region 2; names that equal no true name, so that the registered matcher falls back to the volumes."""
    return [{"id": 1, "name": "item one", "volume_ml": vol_a, "mask_ids": [1]}, {"id": 2, "name": "item two", "volume_ml": vol_b, "mask_ids": [2]}]


def swapped_items(scan, arm):
    """the volumes of the two items are such that the registered volume assignment swaps them (150 on the food of 100 mL, 105 on the food of 140 mL)."""
    return [{"id": 1, "name": "item one", "volume_ml": 150.0, "mask_ids": [1]}, {"id": 2, "name": "item two", "volume_ml": 105.0, "mask_ids": [2]}]


@pytest.fixture()
def world(tmp_path):
    return World(tmp_path)


def test_region_identity_keeps_the_items_where_the_registered_volume_assignment_swaps_them(world):
    world.fill(swapped_items)
    regions = world.write_regions()
    res = world.run(regions)
    summ = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())
    comp = summ["combinations"]["frozen / automatic"]
    reg, region = comp["registered_same_scans"], comp["region"]
    assert reg["n_items"] == 6 and region["n_items"] == 6 and reg["n_plates"] == 3
    # registered: apple (100 mL) gets the item of 105 mL (+5 %), bread (140 mL) the item of 150 mL (+7.14 %); region: apple 150 mL (+50 %), bread 105 mL (-25 %)
    assert reg["est"] == pytest.approx((5.0 + 100 * (150 - 140) / 140) / 2, abs=1e-4)    # the truth is the displacement reading rounded to 5 decimals
    assert region["est"] == pytest.approx((50.0 - 25.0) / 2, abs=1e-4)
    assert comp["difference"]["est"] == pytest.approx(region["est"] - reg["est"])
    k = comp["counts"]["guided"]
    assert (k["scans"], k["foods"], k["matched"], k["missing"], k["ambiguous"]) == (9, 18, 18, 0, 0)
    assert (k["cells_differ"], k["swaps"], k["one_sided"], k["foods_affected"]) == (18, 18, 0, 6)                    # every cell of the guided scans differs: a swap on each
    assert comp["counts"]["free"]["cells_differ"] == 6 and comp["counts"]["free"]["foods"] == 6
    text = res and (world.tmp / "out" / "SUMMARY.md").read_text()
    assert "P1 under region identity (amendment A5" in text and "no claim is attached" in text
    assert (world.tmp / "out" / "tables_region" / "frozen" / "automatic" / "tables.md").exists() and (world.tmp / "out" / "idmatch" / "cells.csv").exists()
    cells = list(csv.DictReader((world.tmp / "out" / "idmatch" / "cells.csv").open()))
    first = [c for c in cells if c["combination"] == "frozen / automatic" and c["food"] == "P01a"][0]
    assert first["region_item"] == "1" and first["registered_item"] == "2" and first["differs"] == "1" and float(first["region_err_pct"]) == pytest.approx(50.0)


def test_when_the_registered_assignment_agrees_with_the_regions_nothing_differs(world):
    world.fill(lambda s, a: default_items())
    world.run(world.write_regions())
    summ = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())
    for comb, c in summ["combinations"].items():
        assert c["counts"]["guided"]["cells_differ"] == 0 and c["difference"]["est"] == pytest.approx(0.0, abs=1e-9) and c["counts"]["guided"]["matched"] == 18


def test_registered_tables_and_the_summary_before_the_added_section_are_identical_with_and_without_regions(world, tmp_path):
    world.fill(swapped_items)
    out1, out2 = world.tmp / "o_without", world.tmp / "o_with"
    world.run(None, out=out1)
    world.run(world.write_regions(), out=out2)
    for rel in ("per_scan_log.md", "per_scan_log.csv", "per_item_all.csv", "failed_scans.md", "failed_scans.csv", "tables/frozen/automatic/tables.md", "tables/frozen/automatic/tables.json",
                "tables/frozen/masks-first/tables.md", "tables/shipped/automatic/tables.md", "tables/shipped/masks-first/tables.json"):
        assert (out1 / rel).read_bytes() == (out2 / rel).read_bytes(), rel
    s1, s2 = (out1 / "SUMMARY.md").read_text(), (out2 / "SUMMARY.md").read_text()
    assert s2.startswith(s1) and len(s2) > len(s1) and "region identity" in s2 and "region identity" not in s1
    assert not (out1 / "idmatch").exists() and not (out1 / "tables_region").exists()


def test_the_sealed_matcher_is_restored_after_every_call(world):
    orig = S.match_items
    world.fill(swapped_items)
    world.run(world.write_regions())
    assert S.match_items is orig
    with pytest.raises(RuntimeError):
        with I.patched_match(lambda *a: {}):
            assert S.match_items is not orig
            raise RuntimeError("boom")
    assert S.match_items is orig


def test_a_click_on_the_background_is_missing_and_counts_as_minus_100_in_the_sensitivity(world):
    world.fill(lambda s, a: default_items())
    regions = world.write_regions(points={"a": (100.0, 20.0), "b": (140.0, 100.0)})            # the click of food a is on the background
    world.run(regions)
    summ = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())
    c = summ["combinations"]["frozen / automatic"]
    k = c["counts"]["guided"]
    assert (k["foods"], k["matched"], k["missing"], k["ambiguous"]) == (18, 9, 9, 0) and k["extra_items"] == 9      # item 1 claims nothing: one extra item per guided scan
    assert k["extra_volume_ml"] == pytest.approx(9 * 100.0)
    assert c["region"]["n_items"] == 3 and c["registered_same_scans"]["n_items"] == 6                  # the items of food a have no valid scan under region identity
    assert c["region"]["p1_missing_as_minus100"] is not None and c["region"]["p1_missing_as_minus100"] < c["region"]["est"]    # P1a counts the missing foods as -100 %
    assert k["one_sided"] == 9 and k["swaps"] == 0 and k["cells_differ"] == 9                          # the registered matcher gave food a an item, the regions give it none


def test_two_clicks_in_one_item_are_ambiguous_for_both_and_the_item_is_merged(world):
    world.fill(lambda s, a: default_items())
    world.run(world.write_regions(points={"a": (40.0, 40.0), "b": (50.0, 30.0)}))                # both foods clicked inside region 1
    k = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())["combinations"]["frozen / automatic"]["counts"]["guided"]
    assert (k["foods"], k["matched"], k["missing"], k["ambiguous"], k["merged_items"], k["extra_items"]) == (18, 0, 0, 18, 9, 9)
    assert k["merged_volume_ml"] == pytest.approx(9 * 100.0) and k["extra_volume_ml"] == pytest.approx(9 * 140.0)             # the merged item is the one of 100 mL, the extra one the item of 140 mL
    c = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())["combinations"]["frozen / automatic"]
    assert c["region"]["n_items"] == 0 and c["registered_same_scans"]["n_items"] == 6                                          # an ambiguous food has no item: no error in P1 ...
    assert c["region"]["p1_missing_as_minus100"] == pytest.approx(-100.0)                                                      # ... and counts as -100 % in the sensitivity, as a missed item does
    cells = [r for r in csv.DictReader((world.tmp / "out" / "idmatch" / "cells.csv").open()) if r["combination"] == "frozen / automatic"]
    assert {r["region_outcome"] for r in cells} == {"ambiguous"} and {r["region_item"] for r in cells} == {""} and {r["region_err_pct"] for r in cells} == {""}


def test_a_scan_without_an_annotation_is_refused_listed_and_left_out_of_both_rows(world):
    world.fill(swapped_items)
    skip = world.folders("guided")[:1]
    world.run(world.write_regions(skip=skip))
    summ = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())
    assert list(summ["refused"]) == skip and "no annotation" in summ["refused"][skip[0]][0]
    c = summ["combinations"]["frozen / automatic"]
    assert skip[0] in c["excluded"] and c["counts"]["guided"]["scans"] == 8
    assert (world.tmp / "out" / "tables_registered_same_scans" / "frozen" / "automatic" / "tables.md").exists()      # the like-for-like registered tables exist because a scan was left out
    text = (world.tmp / "out" / "idmatch" / "IDMATCH.md").read_text()
    assert skip[0] in text and "no valid region annotation" in text


def test_an_annotation_with_the_wrong_frame_or_a_missing_food_is_refused_for_that_scan_only(world):
    world.fill(swapped_items)
    p = world.write_regions()
    rows, _ = I.read_regions(p)
    bad = world.folders("guided")[1]
    rows = [r for r in rows if not (r["scan_folder"] == bad and r["item_id"].endswith("b"))]                  # one food missing
    other = world.folders("guided")[2]
    for r in rows:
        if r["scan_folder"] == other:
            r["frame"] = 7                                                                                      # not the reference frame candidates' first, but a candidate? frame 7 is among the first 10: valid
    I.write_regions(p, rows)
    world.run(p)
    summ = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())
    assert list(summ["refused"]) == [bad] and "no point for food" in summ["refused"][bad][0]


def test_a_missing_label_map_leaves_the_scan_out_and_says_why(world):
    world.fill(swapped_items)
    scan = world.folders("guided")[0]
    shutil.rmtree(world.refmasks / "root" / "runs" / "FROZEN1" / "real" / f"{scan}.masks")
    world.run(world.write_regions())
    summ = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())
    ex = summ["combinations"]["frozen / automatic"]["excluded"]
    assert list(ex) == [scan] and "no label map of the reference frame" in ex[scan]
    assert summ["combinations"]["shipped / automatic"]["excluded"] == {}                                    # the other pipeline's label map is there


def test_a_failed_scan_stays_in_both_rows_as_a_registered_failure(world):
    world.fill(swapped_items)
    scan = world.folders("guided")[0]
    world.write_run("root", scan, "FROZEN1", [], error="RuntimeError('boom')")
    world.run(world.write_regions())
    c = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())["combinations"]["frozen / automatic"]
    assert c["excluded"] == {} and scan in c["scans_without_result"] and c["counts"]["guided"]["scans"] == 8
    assert c["registered_same_scans"]["n_items"] == c["region"]["n_items"] == 6                          # the item still has two other guided scans


def test_the_masks_first_order_reads_the_automatic_runs_label_maps(world):
    world.fill(swapped_items)
    for s in world.scans:                                                                                 # the masks-first run has other item ids over the SAME labels
        for arm, mode in ARMS.items():
            if mode == s["mode"]:
                world.write_run("root_m", s["scan_folder"], arm, [{"id": 11, "name": "m one", "volume_ml": 120.0, "mask_ids": [1]}, {"id": 12, "name": "m two", "volume_ml": 130.0, "mask_ids": [2]}], lm=None)
    world.run(world.write_regions())
    m = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())["combinations"]["frozen / masks-first"]
    assert m["counts"]["guided"]["matched"] == 18 and not m["excluded"]
    cells = [c for c in csv.DictReader((world.tmp / "out" / "idmatch" / "cells.csv").open()) if c["combination"] == "frozen / masks-first" and c["food"] == "P01a"]
    assert {c["region_item"] for c in cells} == {"11"} and {c["region_volume_ml"] for c in cells} == {"120.0"}


def test_the_roles_follow_amendment_a3(world):
    world.fill(swapped_items)
    world.run(world.write_regions(), a3=A3_FZ)
    summ = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())["combinations"]
    assert summ["frozen / masks-first"]["role"] == "PRIMARY" and summ["frozen / automatic"]["role"] == "sensitivity (A3)" and summ["shipped / automatic"]["role"] == "descriptive"


# ------------------------------------------------------------------------------------------------------------ the order of annotation and submission

def test_annotation_state_ok_post_hoc_changed_none(tmp_path):
    reg = tmp_path / "regions.csv"
    sub = tmp_path / "submitted"
    sub.mkdir()
    assert I.annotation_state(None, sub)["state"] == "none" and I.annotation_state(reg, sub)["state"] == "none"
    I.write_regions(reg, _rows())
    assert I.annotation_state(reg, sub)["state"] == "post_hoc"                                              # no copy at submission: the file is newer than the pipeline run
    assert I.annotation_state(reg, None)["state"] == "unknown"
    shutil.copy(reg, sub / "regions.csv")
    assert I.annotation_state(reg, sub)["state"] == "ok"
    I.write_regions(reg, _rows(frame=1))
    st = I.annotation_state(reg, sub)
    assert st["state"] == "changed" and st["hash"] != st["submitted_hash"]


def test_post_hoc_is_labelled_and_a_changed_file_refuses_the_row(world, tmp_path):
    world.fill(swapped_items)
    reg = world.write_regions()
    sub = world.tmp / "submitted"
    sub.mkdir()
    world.run(reg, out=world.tmp / "o1", submitted_dir=sub)
    s = (world.tmp / "o1" / "SUMMARY.md").read_text()
    assert "POST HOC" in s and "tables_region" in s
    shutil.copy(reg, sub / "regions.csv")
    world.run(reg, out=world.tmp / "o2", submitted_dir=sub)
    s = (world.tmp / "o2" / "SUMMARY.md").read_text()
    section = s.split("## P1 under region identity")[1]
    assert not any(w in section for w in ("POST HOC", "REFUSED", "ORDER NOT VERIFIABLE", "NOT PRODUCED")) and (world.tmp / "o2" / "idmatch" / "cells.csv").exists()
    assert json.loads((world.tmp / "o2" / "idmatch" / "summary.json").read_text())["annotation_state"]["state"] == "ok"
    rows, _ = I.read_regions(reg)
    rows[0]["x"] += 2.0
    I.write_regions(reg, rows)
    world.run(reg, out=world.tmp / "o3", submitted_dir=sub)
    s = (world.tmp / "o3" / "SUMMARY.md").read_text()
    assert "REFUSED" in s and not (world.tmp / "o3" / "idmatch").exists() and (world.tmp / "o3" / "tables" / "frozen" / "automatic" / "tables.md").exists()


def test_a_missing_regions_file_is_said_in_the_summary_and_changes_nothing_else(world):
    world.fill(swapped_items)
    world.run(world.tmp / "nope.csv")
    s = (world.tmp / "out" / "SUMMARY.md").read_text()
    assert "NOT PRODUCED" in s and "regions.csv" in s and (world.tmp / "out" / "tables" / "frozen" / "automatic" / "tables.md").exists()


def test_an_error_inside_the_row_never_stops_the_registered_tables(world, monkeypatch):
    world.fill(swapped_items)

    def boom(*a, **k):
        raise RuntimeError("synthetic failure inside the added row")

    monkeypatch.setattr(I, "session_region_row", boom)
    world.run(world.write_regions())
    s = (world.tmp / "out" / "SUMMARY.md").read_text()
    assert "NOT PRODUCED" in s and "synthetic failure" in s and (world.tmp / "out" / "tables" / "frozen" / "automatic" / "tables.md").exists()


def test_the_two_part_flow_and_a_free_primary_still_run(world, tmp_path):
    world.fill(swapped_items)
    a3_free = dict(A3_FZ, primary_pipeline="SEG", mode="free")
    world.run(world.write_regions(), a3=a3_free)
    s = (world.tmp / "out" / "SUMMARY.md").read_text()
    assert "MODE SWAP" in s and "P1 under region identity" in s and (world.tmp / "out" / "tables_region" / "frozen" / "automatic" / "tables.md").exists()
    parts = world.tmp / "parts.csv"
    parts.write_text("plate_id,part\n" + "\n".join(f"P{p:02d},1" for p in range(1, 4)) + "\n")
    world.run(world.write_regions(), out=world.tmp / "o_parts", a3=A3_FZ, parts=parts)
    assert (world.tmp / "o_parts" / "tables_region" / "frozen" / "automatic" / "tables.md").exists()


# ------------------------------------------------------------------------------------------------------------ the command line: check and the fetch list

def test_check_lists_scans_without_an_annotation_and_exits_nonzero(world, capsys):
    world.fill(swapped_items)
    skip = world.folders("free")[:1]
    reg = world.write_regions(skip=skip)
    args = ["check", "--items", str(world.ip), "--scans", str(world.sp), "--scans-root", str(world.scans_root), "--regions", str(reg)]
    assert I.main(args) == 1
    out = capsys.readouterr().out
    assert "11 valid scan(s) with a valid annotation, 1 without" in out and skip[0] in out
    reg2 = world.write_regions()
    assert I.main(args[:-1] + [str(reg2)]) == 0


def test_refmask_list_names_one_label_map_per_annotated_scan_and_pipeline(world, capsys):
    world.fill(swapped_items)
    reg = world.write_regions()
    I.main(["refmask-list", "--fetch", str(world.fetch), "--items", str(world.ip), "--scans", str(world.sp), "--scans-root", str(world.scans_root), "--regions", str(reg)])
    lines = capsys.readouterr().out.split()
    assert len(lines) == 24                                                                                   # 12 scans x 2 pipelines
    g = world.folders("guided")[0]
    f = world.folders("free")[0]
    assert f"root/runs/FROZEN1/real/{g}.masks/000002.png" in lines and f"root/runs/CAP/real/{g}.masks/000002.png" in lines
    assert f"root/runs/SEG/real/{f}.masks/000002.png" in lines and f"root/runs/BASE/real/{f}.masks/000002.png" in lines
    assert all(l.startswith("root/runs/") for l in lines)                                                   # label maps always from the automatic root


# ------------------------------------------------------------------------------------------------------------ the click tool (scripts/real_session/annotate_regions.py)

import importlib.util  # noqa: E402
import types  # noqa: E402

_spec = importlib.util.spec_from_file_location("annotate_regions", Path(__file__).resolve().parents[2] / "scripts" / "real_session" / "annotate_regions.py")
AR = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(AR)


def _session_folder(world: World, plate_extra: bool = True) -> Path:
    """the world's sheets under the names the tool expects, plus a control plate, a calibration plate and an invalid scan"""
    sess = world.tmp / "session"
    sess.mkdir()
    shutil.copy(world.ip, sess / "items.csv")
    shutil.copy(world.sp, sess / "scans.csv")
    return sess


def test_the_tool_plans_the_valid_scans_of_food_plates_in_sheet_order_and_skips_what_is_done(world):
    sess = _session_folder(world)
    reg = sess / "regions.csv"
    tasks, notes = AR.build_plan(sess, world.scans_root, reg)
    assert [t.scan_folder for t in tasks] == world.folders() and notes == []
    assert tasks[0].foods == [("P01a", "apple"), ("P01b", "bread")] and tasks[0].candidates[0]["index"] == 2
    world.write_regions(reg, skip=world.folders()[:5])
    tasks, _ = AR.build_plan(sess, world.scans_root, reg)
    assert [t.scan_folder for t in tasks] == world.folders()[:5]                                  # the annotated scans are not shown again
    assert len(AR.build_plan(sess, world.scans_root, reg, redo=True)[0]) == 12
    assert [t.scan_folder for t in AR.build_plan(sess, world.scans_root, reg, plate="P01")[0]] == world.folders()[:4][:0] + [f for f in world.folders()[:5] if "_p01_" in f]
    assert [t.scan_folder for t in AR.build_plan(sess, world.scans_root, reg, scan=world.folders()[0])[0]] == world.folders()[:1]


ELEV_TOOL = [50, 60, 70, 65, 55, 45, 62, 58, 61, 59, 66, 67]


def test_the_tool_skips_invalid_scans_controls_calibration_and_scans_without_frames(world):
    sess = _session_folder(world)
    rows = list(csv.DictReader((sess / "scans.csv").open()))
    rows[0]["scan_valid"] = "no"
    rows.append(dict(scan_folder="20261205_130000_e01_g1", plate_id="E01", mode="guided", repeat=1, stop_reason="covered", scan_valid="yes"))
    rows.append(dict(scan_folder="20261205_140000_p01_x9", plate_id="P01", mode="free", repeat=1, stop_reason="free", scan_valid="yes"))        # no folder on disk
    _write(sess / "scans.csv", R.SCAN_COLUMNS, rows)
    _write_frames(world.scans_root / "20261205_130000_e01_g1", ELEV_TOOL)                                              # the control scan has usable frames: only its plate keeps it out of the plan
    tasks, notes = AR.build_plan(sess, world.scans_root, sess / "regions.csv")
    names = [t.scan_folder for t in tasks]
    assert world.folders()[0] not in names and "20261205_130000_e01_g1" not in names and "20261205_140000_p01_x9" not in names and len(names) == 11
    assert any("marked invalid" in n for n in notes) and any("20261205_140000_p01_x9" in n and "frames.jsonl" in n for n in notes)
    assert not any("e01" in n for n in notes)                                                                          # the control scan is not even mentioned: a control plate has no region row


def test_the_tool_reads_sheets_with_comment_lines(tmp_path):
    p = tmp_path / "s.csv"
    p.write_text("# SAMPLE\n# another comment\nplate_id,item_id,kind,food_name\nP01,P01a,food,kiwi\n\nP01,P01b,food,sweet potato\n")
    assert AR.read_sheet(p) == [{"plate_id": "P01", "item_id": "P01a", "kind": "food", "food_name": "kiwi"}, {"plate_id": "P01", "item_id": "P01b", "kind": "food", "food_name": "sweet potato"}]


def _annotator(world):
    sess = _session_folder(world)
    task = AR.build_plan(sess, world.scans_root, sess / "regions.csv")[0][0]
    return AR.Annotator(task), task, sess


def test_annotator_flow_click_undo_next_frame_and_rows(world):
    ann, task, _ = _annotator(world)
    assert ann.current == ("P01a", "apple") and not ann.complete and ann.cand["index"] == 2
    assert not ann.click(-1.0, 5.0) and "outside" in ann.message and not ann.click(W, 5.0) and not ann.click(5.0, H + 0.1)
    assert ann.click(40.123, 40.987) and ann.current == ("P01b", "bread")
    assert not ann.click(40.9, 40.2) and "already" in ann.message                                  # the same pixel
    assert ann.click(140.0, 100.0) and ann.complete and ann.current is None
    assert not ann.click(10.0, 10.0) and "Enter" in ann.message                                   # every food has a point
    ann.undo()
    assert ann.current == ("P01b", "bread") and len(ann.points) == 1
    assert ann.next_frame() and ann.rank == 1 and ann.points == [] and ann.cand["index"] == task.candidates[1]["index"]
    assert ann.click(40.0, 40.0) and ann.click(140.0, 100.0)
    rows = ann.rows(__import__("datetime").datetime(2026, 12, 5, 10, 30, 0))
    assert [(r["item_id"], r["frame"], r["x"], r["y"], r["rank"]) for r in rows] == [("P01a", task.candidates[1]["index"], 40.0, 40.0, 1), ("P01b", task.candidates[1]["index"], 140.0, 100.0, 1)]
    assert rows[0]["image_w"] == W and rows[0]["annotated_at"] == "2026-12-05T10:30:00"
    probs, info = I.validate_scan_rows(task.scan_folder, ["P01a", "P01b"], [dict(r, scan_folder=task.scan_folder) for r in rows], task.candidates)
    assert probs == [] and info["rank"] == 1                                                      # what the tool writes is what the scorer accepts


def test_annotator_runs_out_of_frames_and_refuses_incomplete_rows(world):
    ann, task, _ = _annotator(world)
    for _ in range(len(task.candidates) - 1):
        assert ann.next_frame()
    assert not ann.next_frame() and "skip" in ann.message and ann.rank == len(task.candidates) - 1
    with pytest.raises(ValueError):
        ann.rows()


def _tk_root():
    import tkinter as tk
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no display for tkinter")
    root.withdraw()
    return root


def test_the_window_logic_saves_a_scan_with_the_points_in_image_pixels(world):
    sess = _session_folder(world)
    for s in world.scans[:2]:
        d = world.scans_root / s["scan_folder"] / "rgb"
        d.mkdir(parents=True, exist_ok=True)
        for fr in range(12):
            Image.fromarray(np.full((H, W, 3), 80 + fr, np.uint8)).save(d / f"{fr:06d}.jpg")
    out = sess / "regions.csv"
    tasks = AR.build_plan(sess, world.scans_root, out, scan=None)[0][:2]
    root = _tk_root()
    try:
        app = AR.App(root, tasks, out, max_w=96, max_h=72)                                         # shown at half size: window pixels are half the image pixels
        assert app.scale == pytest.approx(0.5) and app.ann.task is tasks[0]
        app.on_click(types.SimpleNamespace(x=20, y=20))                                             # image (40, 40)
        app.on_click(types.SimpleNamespace(x=70, y=50))                                             # image (140, 100)
        assert app.ann.complete and "all points placed" in app.title_var.get()
        app.on_key(types.SimpleNamespace(keysym="Return"))
        rows, probs = I.read_regions(out)
        assert probs == [] and [(r["item_id"], r["x"], r["y"], r["frame"]) for r in rows] == [("P01a", 40.0, 40.0, 2), ("P01b", 140.0, 100.0, 2)]
        assert app.saved == 1 and app.ann.task is tasks[1]
        app.on_key(types.SimpleNamespace(keysym="Return"))                                          # not complete: nothing saved
        assert app.saved == 1 and "not every food" in app.status_var.get()
        app.on_click(types.SimpleNamespace(x=20, y=20))
        app.on_key(types.SimpleNamespace(keysym="n"))                                               # a food is not visible: next frame, the point is dropped
        assert app.ann.rank == 1 and app.ann.points == []
        app.on_key(types.SimpleNamespace(keysym="s"))
        assert app.skipped == [tasks[1].scan_folder] and app.k == 2
        assert {r["scan_folder"] for r in I.read_regions(out)[0]} == {tasks[0].scan_folder}         # a skipped scan writes nothing
    finally:
        try:
            root.destroy()
        except Exception:                                                                           # noqa: BLE001
            pass


def test_the_tool_check_and_list_modes_open_no_window(world, capsys):
    sess = _session_folder(world)
    sr = ["--scans-root", str(world.scans_root)]
    assert AR.main([str(sess), "--check"] + sr) == 1 and "12 scan(s) without a valid annotation" in capsys.readouterr().out
    assert AR.main([str(sess), "--list"] + sr) == 0 and "12 scan(s) to annotate" in capsys.readouterr().out
    assert AR.main([str(sess), "--check"]) == 1 and "cannot be shown" in capsys.readouterr().out         # scans not found under the default scans root: a problem, never a pass
    world.write_regions(sess / "regions.csv")
    assert AR.main([str(sess), "--check"] + sr) == 0 and "every valid scan" in capsys.readouterr().out
    assert AR.main([str(sess)] + sr) == 0 and "nothing to do" in capsys.readouterr().out
    assert AR.main(["--help-long"]) == 0 and "Format (CSV" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        AR.main([])                                                                                      # the session folder is required


def test_an_unreadable_label_map_is_no_label_map_for_that_scan_not_a_crash(world):
    world.fill(swapped_items)
    scan = world.folders("guided")[0]
    (world.refmasks / "root" / "runs" / "FROZEN1" / "real" / f"{scan}.masks" / f"{world.ref_frame:06d}.png").write_bytes(b"this is not a png")
    world.run(world.write_regions())
    ex = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())["combinations"]["frozen / automatic"]["excluded"]
    assert list(ex) == [scan] and "no label map result" in ex[scan]
    assert (world.tmp / "out" / "idmatch" / "cells.csv").exists() and "NOT PRODUCED" not in (world.tmp / "out" / "SUMMARY.md").read_text().split("## P1 under region identity")[1]


def test_the_full_report_has_the_shares_within_3_5_and_10_percent(world):
    world.fill(swapped_items)
    world.run(world.write_regions())
    md = (world.tmp / "out" / "idmatch" / "IDMATCH.md").read_text()
    assert "Share of the scan rows within 3, 5 and 10 %" in md and "| frozen / masks-first | 18 / 18 |" in md


def test_a_regions_file_with_a_byte_order_mark_is_read(tmp_path):
    p = tmp_path / "bom.csv"
    p.write_bytes("﻿scan_folder,item_id,frame,x,y\ns1,P01a,0,40,40\n".encode("utf-8"))
    rows, problems = I.read_regions(p)
    assert problems == [] and len(rows) == 1 and rows[0]["scan_folder"] == "s1"


# ------------------------------------------------------------------------------------------------------------ gaps found by the independent review (2026-12-05)

def test_the_first_k_rows_are_taken_first_and_the_tracking_filter_applied_to_them_after():
    """A5 point 3: the candidates are the first K rows in file order, restricted to the normal ones: a normal frame beyond row K is never a candidate, and K is not extended to make up for dropped rows."""
    n = 30                                                                                                            # K = 10
    fr = [{"index": i, "tracking": "limited" if i < 5 else "normal", "u": 0.5 + 0.01 * i, "w": W, "h": H} for i in range(n)]
    fr[20]["u"] = 0.999                                                                                               # the steepest frame of all, but beyond the first ten rows
    assert [c["index"] for c in I.ranked_candidates(fr)] == [9, 8, 7, 6, 5]


def test_every_food_row_of_the_plate_is_a_food_to_annotate_whether_or_not_its_volume_is_valid():
    validated = {"items": [{"plate_id": "P01", "item_id": "P01a", "kind": "food", "food_name": "apple", "valid_volume": True},
                           {"plate_id": "P01", "item_id": "P01b", "kind": "food", "food_name": "crumbs", "valid_volume": False},
                           {"plate_id": "C01", "item_id": "C01a", "kind": "calibration", "food_name": "block", "valid_volume": True}],
                 "scans": [{"scan_folder": "s1", "plate_id": "P01"}, {"scan_folder": "c1", "plate_id": "C01"}, {"scan_folder": "e1", "plate_id": "E01"}]}
    assert I.foods_by_scan(validated) == {"s1": [{"item_id": "P01a", "food_name": "apple"}, {"item_id": "P01b", "food_name": "crumbs"}]}


def test_the_x_scale_uses_the_width_and_the_y_scale_the_height_when_the_two_scales_differ():
    assert I.map_pixel(100.0, 100.0, 192, 144, 48, 72) == (50, 25)                                                    # (row, col) = (floor(100 * 72 / 144), floor(100 * 48 / 192))
    assert I.map_pixel(191.0, 1.0, 192, 144, 48, 72) == (0, 47) and I.map_pixel(1.0, 143.0, 192, 144, 48, 72) == (71, 0)


def test_a_non_numeric_image_size_and_an_unreadable_pose_refuse_one_scan_not_the_row(world):
    probs, info = I.validate_scan_rows("s1", FOODS, _rows(frame=4, image_w="abc", image_h=H), CANDS)
    assert info is None and any("image_w 'abc' is not a number" in p for p in probs)
    world.fill(swapped_items)
    bad = world.folders("guided")[0]
    lines = (world.scans_root / bad / "frames.jsonl").read_text().splitlines()
    first = json.loads(lines[0])
    first["transform"] = None                                                                                        # a null pose in the first row
    (world.scans_root / bad / "frames.jsonl").write_text("\n".join([json.dumps(first)] + lines[1:]) + "\n")
    world.run(world.write_regions())
    summ = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())
    assert list(summ["refused"]) == [bad] and "frames.jsonl" in summ["refused"][bad][0] and summ["n_annotated"] == 11


def test_a_row_with_a_trailing_comma_is_read_like_the_sheet_reader_reads_it(tmp_path):
    p = tmp_path / "r.csv"
    p.write_text("scan_folder,item_id,frame,x,y\ns1,P01a,0,40,40,\ns1,P01b,0,140,100,,extra\n")
    rows, problems = I.read_regions(p)
    assert problems == [] and [(r["item_id"], r["x"]) for r in rows] == [("P01a", 40.0), ("P01b", 140.0)]


def test_a_plate_that_mixes_foods_with_a_calibration_item_is_left_out_not_assigned_by_the_registered_matcher(world, tmp_path):
    """The registered matcher would silently assign such a plate (the region row would then equal it while the cells said otherwise): the scan is left out and says why."""
    import copy
    world.fill(swapped_items)
    validated = copy.deepcopy(world.validated)
    scan = world.folders("guided")[0]
    extra = dict(next(p for p in validated["pairs"] if p["scan_folder"] == scan), item_id="P01x", kind="calibration", food_name="block")
    validated["pairs"].append(extra)
    summ = I.session_region_row(validated, world.fetch, world.write_regions(), world.scans_root, world.refmasks, tmp_path / "mixed", world.tmp / "log.md", "synthetic", 40, 1,
                                D_NO_A3, None, "guided", submitted_dir=None)
    ex = summ["combinations"]["frozen / automatic"]["excluded"]
    assert list(ex) == [scan] and "non-food item together with foods" in ex[scan]
    assert summ["combinations"]["frozen / automatic"]["counts"]["guided"]["scans"] == 8


def _set_masks_source(world, root_arm_scan, source):
    f = world.fetch / "root_m" / "runs" / root_arm_scan[0] / "real" / f"{root_arm_scan[1]}.json"
    j = json.loads(f.read_text())
    j["masks_source"] = source
    f.write_text(json.dumps(j))


def test_the_masks_first_run_must_name_the_automatic_runs_saved_masks_as_its_source(world):
    world.fill(swapped_items)
    g = world.folders("guided")
    good = f"/nfs/S/realready/sessions/x/root/runs/FROZEN1/real/{g[0]}.masks"
    _set_masks_source(world, ("FROZEN1", g[0]), good)                                                                  # the saved masks of the automatic root: accepted
    _set_masks_source(world, ("FROZEN1", g[1]), f"/nfs/S/realready/sessions/x/root_m/runs/FROZEN1/real/{g[1]}.masks")    # another root
    _set_masks_source(world, ("FROZEN1", g[2]), f"/nfs/S/realready/sessions/x/root/runs/CAP/real/{g[2]}.masks")           # another arm
    world.run(world.write_regions())
    summ = json.loads((world.tmp / "out" / "idmatch" / "summary.json").read_text())["combinations"]
    assert sorted(summ["frozen / masks-first"]["excluded"]) == sorted(g[1:3]) and all("masks_source" in v for v in summ["frozen / masks-first"]["excluded"].values())
    assert summ["frozen / automatic"]["excluded"] == {} and summ["shipped / masks-first"]["excluded"] == {}             # the check concerns the masks-first run of that arm only


def test_a_refused_or_vanished_regions_file_leaves_no_files_of_an_earlier_run(world):
    world.fill(swapped_items)
    reg = world.write_regions()
    world.run(reg)
    assert (world.tmp / "out" / "idmatch" / "cells.csv").exists() and (world.tmp / "out" / "tables_region").exists()
    reg.unlink()
    world.run(reg)
    assert "NOT PRODUCED" in (world.tmp / "out" / "SUMMARY.md").read_text().split("## P1 under region identity")[1]
    assert not (world.tmp / "out" / "idmatch").exists() and not (world.tmp / "out" / "tables_region").exists()


def test_frames_subsampled_by_the_pipeline_make_the_row_not_defined(world, tmp_path):
    world.fill(swapped_items)
    log = world.tmp / "log.md"
    D.run_scoring(world.tmp, world.tmp / "out", world.fetch, world.scans_root, log, "synthetic", 40, 1, D_NO_A3, None, world.ip, world.sp, None, None, False, tmp_path / "derived",
                  world.write_regions(), world.refmasks, None)
    section = (world.tmp / "out" / "SUMMARY.md").read_text().split("## P1 under region identity")[1]
    assert "NOT PRODUCED" in section and "subsampled" in section and "renumbered" in section
    assert not (world.tmp / "out" / "idmatch").exists() and (world.tmp / "out" / "tables" / "frozen" / "automatic" / "tables.md").exists()


def test_the_registered_summary_is_on_disk_before_the_added_row_is_computed(world, monkeypatch):
    """A failure of the hook outside its own handler, or an interrupt in it, must not take the registered SUMMARY.md with it."""
    world.fill(swapped_items)
    reg = world.write_regions()
    monkeypatch.setattr(D, "region_note", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the import failed")))
    world.run(reg)
    s = (world.tmp / "out" / "SUMMARY.md").read_text()
    assert "NOT PRODUCED" in s.split("## P1 under region identity")[1] and "the import failed" in s and "## P1 by pipeline and stage order" in s
    (world.tmp / "out" / "SUMMARY.md").unlink()
    monkeypatch.setattr(D, "region_note", lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        world.run(reg)
    assert "## P1 by pipeline and stage order" in (world.tmp / "out" / "SUMMARY.md").read_text()                     # the registered part was written first


def test_the_tool_reads_sheets_with_trailing_commas_and_refuses_a_picture_that_is_not_the_frame(world):
    sess = _session_folder(world)
    p = sess / "items.csv"
    p.write_text(p.read_text().replace("\n", ",\n", 1))                                                               # a trailing comma on the header line: one cell beyond
    rows = AR.read_sheet(p)
    assert rows and None not in rows[0] and rows[0]["plate_id"] == "P01"
    d = world.scans_root / world.scans[0]["scan_folder"] / "rgb"
    d.mkdir(parents=True, exist_ok=True)
    for fr in range(12):
        Image.fromarray(np.zeros((H + 10, W, 3), np.uint8)).save(d / f"{fr:06d}.jpg")                                  # the pictures have the wrong size
    shutil.copy(world.ip, p)
    tasks = AR.build_plan(sess, world.scans_root, sess / "regions.csv")[0][:1]
    root = _tk_root()
    try:
        app = AR.App(root, tasks, sess / "regions.csv", max_w=96, max_h=72)
        assert not app.image_ok and "frames.jsonl says" in app.status_var.get()
        app.on_click(types.SimpleNamespace(x=20, y=20))
        assert app.ann.points == []                                                                                   # no point is placed on a picture that is not the frame's
        app.on_key(types.SimpleNamespace(keysym="Return"))
        assert not (sess / "regions.csv").exists()
        d2 = world.scans_root / world.scans[1]["scan_folder"]                                                         # no picture at all
        t2 = AR.build_plan(sess, world.scans_root, sess / "regions.csv")[0][1:2]
        app2 = AR.App(root, t2, sess / "regions.csv", max_w=96, max_h=72)
        assert not app2.image_ok and "cannot open" in app2.status_var.get()
        app2.on_click(types.SimpleNamespace(x=20, y=20))
        assert app2.ann.points == []
    finally:
        try:
            root.destroy()
        except Exception:                                                                                             # noqa: BLE001
            pass


def test_an_item_that_lists_the_background_clutter_or_container_label_never_claims_a_point_on_it():
    """A5 point 5 names the labels: 0 background, 253 clutter, 254 container, food instances 1 to K.  A run file that lists one of the three in `mask_ids` (a fallback `[id]` with id 0) claims nothing there."""
    items = [{"item_id": 0, "mask_ids": [0]}, {"item_id": 7, "mask_ids": [253, 254, 1]}, {"item_id": 8, "mask_ids": [2]}]
    pts = {"bg": (100.0, 20.0), "clutter": (10.0, 130.0), "container": (190.0, 140.0), "food": (40.0, 40.0)}
    cls = I.classify_points(pts, items, LM, W, H)
    assert {k: v["outcome"] for k, v in cls["foods"].items()} == {"bg": "missing", "clutter": "missing", "container": "missing", "food": "matched"} and cls["foods"]["food"]["item"] == 7
    assert cls["extra_items"] == [0, 8]                                                                              # item 0 holds only the background: it claims no point


def test_a_direct_call_that_refuses_removes_the_files_of_an_earlier_call(world, tmp_path):
    world.fill(swapped_items)
    reg = world.write_regions()
    sub = tmp_path / "submitted"
    sub.mkdir()
    shutil.copy(reg, sub / "regions.csv")
    out = tmp_path / "direct"
    common = (world.validated, world.fetch, reg, world.scans_root, world.refmasks, out, world.tmp / "log.md", "synthetic", 40, 1, D_NO_A3, None, "guided")
    ok = I.session_region_row(*common, submitted_dir=sub)
    assert ok["annotation_state"]["state"] == "ok" and (out / "idmatch" / "cells.csv").exists() and (out / "tables_region").exists()
    rows, _ = I.read_regions(reg)
    rows[0]["x"] += 2.0
    I.write_regions(reg, rows)                                                                                       # now it differs from the copy taken at submission
    refused = I.session_region_row(*common, submitted_dir=sub)
    assert refused["annotation_state"]["state"] == "changed" and not (out / "idmatch").exists() and not (out / "tables_region").exists()
