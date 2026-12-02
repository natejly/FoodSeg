import json

import numpy as np

from eval.segmethods import vlmprompt_eval as ev
from eval.segmethods import vlmprompt_ground as gr
from eval.segmethods import vlmprompt_sam3 as s3

RAW = '```json\n[{"label": "Apple", "bbox_2d": [100, 200, 300, 400], "point_2d": [200, 300]}, {"label": "apple", "bbox_2d": [500, 200, 700, 400], "point_2d": [600, 300]}]\n```'


def test_parse_rel1000_and_abs():
    it = gr.parse_items(RAW, ["apple"])
    assert len(it) == 2 and it[0]["box"] == [0.1, 0.2, 0.3, 0.4] and it[1]["point"] == [0.6, 0.3]
    ab = gr.parse_items(RAW, ["apple"], "abs", (100, 1000))
    assert ab[0]["box"] == [0.1, 1.0, 0.3, 1.0] or ab[0]["box"] is None  # abs: y clipped to H=100
    assert gr.snap_label("Apple slices", ["apple", "pear"]) == "apple"


def test_parse_truncated():
    it = gr.parse_items('[{"label": "a", "bbox_2d": [0, 0, 500, 500]}, {"label": "b", "bbox_2', ["a", "b"])
    assert len(it) == 1 and it[0]["box"] == [0, 0, 0.5, 0.5]


def test_eval_frame_duplicates():
    m1 = np.zeros((100, 100), bool); m1[10:40, 10:40] = True
    m2 = np.zeros((100, 100), bool); m2[60:90, 60:90] = True
    gts = [{"id": 1, "name": "apple", "mask": m1, "box": [.1, .1, .4, .4]}, {"id": 2, "name": "apple", "mask": m2, "box": [.6, .6, .9, .9]}]
    items = [{"label": "apple", "box": [.1, .1, .4, .4], "point": [.25, .25]}, {"label": "apple", "box": [.1, .1, .4, .4], "point": [.2, .2]}]
    e = ev.eval_frame(items, gts)
    assert e["dups"] == 1 and e["n_pred"] == 2
    ious = sorted(r["iou_assigned"] for r in e["rows"])
    assert ious[0] == 0.0 and abs(ious[1] - 1.0) < 1e-9


def test_pick_and_dedupe():
    boxes = np.array([[0, 0, 50, 50], [100, 100, 200, 200]], float)
    assert s3.pick_candidate(boxes, np.array([.9, .5]), [.1, .1, .2, .2], (1000, 1000)) == 1
    assert s3.pick_candidate(boxes, np.array([.9, .5]), [.5, .5, .6, .6], (1000, 1000)) is None
    a = np.zeros((10, 10), bool); a[:5] = True
    assert s3.dedupe([a, a.copy(), ~a]) == [True, False, True]
    assert np.allclose(s3.xyxy_to_cxcywh([0.2, 0.2, 0.6, 0.4]), [0.4, 0.3, 0.4, 0.2])
