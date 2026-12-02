"""segbench_score: synthetic boxes (two touching food boxes, 254 plate slab, 252 table distractor), pred at a different density."""
import json
from pathlib import Path

import numpy as np

from eval import segbench_score as S


def box(lo, hi, n, rng):
    return rng.uniform(lo, hi, (n, 3)).astype(np.float32)


def make_scan(root, name, seed=0):
    rng = np.random.default_rng(seed)
    A = box([0, 0, 0], [.04, .04, .02], 6000, rng)
    B = box([.04, 0, 0], [.08, .04, .02], 6000, rng)
    P = box([-.05, -.05, -.005], [.13, .09, 0], 6000, rng)
    T = box([-.2, -.2, -.02], [-.15, -.15, -.01], 500, rng)
    xyz = np.vstack([A, B, P, T]); lab = np.r_[np.full(6000, 1), np.full(6000, 2), np.full(6000, 254), np.full(500, 252)].astype(np.uint8)
    sd = Path(root) / name; (sd / "gt").mkdir(parents=True)
    np.savez(sd / "gt" / "points.npz", xyz=xyz, label=lab)
    (sd / "gt.json").write_text(json.dumps({"items": [{"id": 1, "name": "apple", "volume_ml": 32.0}, {"id": 2, "name": "bread", "volume_ml": 32.0}]}))
    return sd


def pred_from(sd, relabel, seed=1, n=9000):
    """Pred cloud: jittered subsample of GT (different density); relabel(xyz_orig, gtlabel) -> pred label."""
    z = np.load(sd / "gt" / "points.npz")
    rng = np.random.default_rng(seed)
    i = rng.choice(len(z["xyz"]), n, replace=False)
    xyz = z["xyz"][i] + rng.normal(0, 0.0003, (n, 3)).astype(np.float32)
    return {"xyz": xyz, "label": relabel(z["xyz"][i], z["label"][i]).astype(np.int32), "instances": {}}


def oracle(x, l):
    return np.where(l <= 2, l, 0)


def run(sd, pred, contacts=None):
    return S.score_scene(S.load_gt(sd), pred, 6, 10, contacts)


def oc(r):
    return {x["item_id"]: x["outcome"] for x in r["items"]}


def test_oracle(tmp_path):
    sd = make_scan(tmp_path, "s0")
    r = run(sd, pred_from(sd, oracle), [[1, 2]])
    assert r["scene"]["miou"] > 0.9 and oc(r) == {1: "clean", 2: "clean"}
    assert r["scene"]["PQ"] > 0.9 and r["scene"]["extras"] == 0
    assert r["pairs"][0]["pair_separated"] == 1.0


def test_auto_contacts(tmp_path):
    sd = make_scan(tmp_path, "s0")
    r = run(sd, pred_from(sd, oracle))
    assert r["pairs"] and r["pairs"][0]["source"] == "auto"


def test_merged(tmp_path):
    sd = make_scan(tmp_path, "s0")
    r = run(sd, pred_from(sd, lambda x, l: np.where(l <= 2, 1, 0)), [[1, 2]])
    assert oc(r) == {1: "merged", 2: "merged"} and r["pairs"][0]["pair_separated"] == 0.0 and r["scene"]["miou"] < 0.7


def test_split(tmp_path):
    sd = make_scan(tmp_path, "s0")
    r = run(sd, pred_from(sd, lambda x, l: np.where(l == 1, np.where(x[:, 0] < .02, 1, 3), np.where(l == 2, 2, 0))))
    assert oc(r) == {1: "split", 2: "clean"}


def test_missed(tmp_path):
    sd = make_scan(tmp_path, "s0")
    r = run(sd, pred_from(sd, lambda x, l: np.where(l == 1, 1, 0)))
    assert oc(r) == {1: "clean", 2: "missed"} and r["scene"]["miou"] < 0.6


def test_extras(tmp_path):
    sd = make_scan(tmp_path, "s0")

    def rl(x, l):
        out = oracle(x, l)
        out[(l == 254) & (x[:, 0] < -.02)] = 5          # blob on the plate
        out[l == 252] = 6                               # blob on the table (non-food GT)
        return out
    assert run(sd, pred_from(sd, rl))["scene"]["extras"] == 2
    p = pred_from(sd, oracle)
    p["xyz"] = np.vstack([p["xyz"], np.random.default_rng(3).uniform(1, 1.02, (100, 3)).astype(np.float32)])
    p["label"] = np.r_[p["label"], np.full(100, 7)].astype(np.int32)
    assert run(sd, p)["scene"]["extras"] == 1


def test_from_lift(tmp_path):
    rng = np.random.default_rng(0)
    xyz = rng.uniform(0, 1, (50, 3)).astype(np.float32)
    lab = np.r_[np.full(10, 1), np.full(10, 2), np.full(10, 253), np.full(10, 254), np.zeros(10)].astype(np.int32)
    np.savez(tmp_path / "x.lift.npz", xyz=xyz, lift_label=lab, instances=json.dumps({"1": {"name": "Apple"}, "2": {"name": "bread"}}),
             concepts=json.dumps([]))
    (tmp_path / "x.json").write_text(json.dumps({"items": [{"id": 1, "name": "Apple", "volume_ml": 30.0}]}))
    p = S.from_lift(tmp_path / "x.lift.npz", tmp_path / "x.json")
    assert set(np.unique(p["label"])) == {0, 1, 2} and p["instances"]["1"]["volume_ml"] == 30.0 and p["instances"]["2"]["name"] == "bread"
    S.save_seg(tmp_path / "y", p)
    q = S.load_pred(tmp_path, "y")
    assert np.array_equal(q["label"], p["label"]) and q["instances"] == p["instances"]
    assert S.convert_run_dir(tmp_path, tmp_path / "o") == ["x"]
    assert S.load_pred(tmp_path, "x")["instances"]["1"]["name"] == "Apple"


def test_names_volumes(tmp_path):
    sd = make_scan(tmp_path, "s0")
    p = pred_from(sd, oracle)
    p["instances"] = {"1": {"name": "Apple", "volume_ml": 24.0}, "2": {"name": "toast", "volume_ml": 32.0}}
    a, b = run(sd, p)["items"]
    assert a["name_ok"] == 1.0 and b["name_ok"] == 0.0 and abs(a["volume_ape"] - 25) < 1e-6 and b["volume_ape"] == 0


def test_bootstrap_deterministic():
    n = np.array([1., 2, 0, 3, 1]); d = np.array([2., 2, 2, 3, 2])
    assert S.boot_ratio(n, d, 200, 0) == S.boot_ratio(n, d, 200, 0)
    assert S.boot_ratio(n, d, 200, 0) != S.boot_ratio(n, d, 200, 1)
    lo, hi = S.boot_ratio(n, d, 200, 0)[1:]
    assert lo <= n.sum() / d.sum() <= hi


def test_cli_end_to_end(tmp_path):
    scans, good, bad = tmp_path / "scans", tmp_path / "good", tmp_path / "bad"
    good.mkdir(); bad.mkdir()
    man = {"scenes": {}}
    for i in range(3):
        sc = "s%d" % i
        sd = make_scan(scans, sc, seed=i)
        S.save_seg(good / sc, pred_from(sd, oracle, seed=i))
        S.save_seg(bad / sc, pred_from(sd, lambda x, l: np.where(l <= 2, 1, 0), seed=i))
        man["scenes"][sc] = {"stratum": "mixed" if i < 2 else "duplicates", "kind": "plate", "contacts": [[1, 2]]}
    (tmp_path / "m.json").write_text(json.dumps(man))
    (tmp_path / "scenes.txt").write_text("s0\ns1\ns2\n")
    out = tmp_path / "out"
    assert S.main(["--pred", str(good), "--baseline", str(bad), "--scenes", str(tmp_path / "scenes.txt"), "--manifest", str(tmp_path / "m.json"),
                   "--out", str(out), "--scan-root", str(scans), "--boot", "100"]) == 0
    for f in ("rows.csv", "summary.json", "summary.md", "scenes.csv"):
        assert (out / f).exists()
    js = json.loads((out / "summary.json").read_text())
    d = js["paired_vs_baseline"]["diff"]
    assert d["mIoU"]["est"] > 0.2 and d["clean_rate"]["est"] > 0.9 and d["merged_rate"]["est"] < -0.9
    assert "stratum=mixed" in js["arm"]["groups"]
    (good / "s2.seg.npz").unlink()
    res = S.run_arm(good, ["s0", "s2"], S.load_manifest(tmp_path / "m.json"), str(scans), 6, 10)
    assert [r["outcome"] for r in res["items"] if r["scene"] == "s2"] == ["missed", "missed"]


def test_frame_check(tmp_path):
    from eval import segbench_frame_check as F
    sd = make_scan(tmp_path, "s0")
    gt = S.load_gt(sd)
    p = pred_from(sd, oracle)
    r = F.frame_stats(gt, p, np.where(p["label"] > 0, p["label"], 0))
    assert r["gtfood2pred_med_mm"] < 3 and r["inst2gt_med_mm"] < 1 and abs(r["inst_median_residual_mm"][0]) < 1
    q = {**p, "xyz": p["xyz"] + np.array([0.3, 0, 0], np.float32)}      # rigid 300 mm shift must show up
    r2 = F.frame_stats(gt, q, p["label"])
    assert r2["gtfood2pred_med_mm"] > 100 and r2["inst_median_residual_mm"][0] > 20


def test_gt_visible(tmp_path):
    sd = make_scan(tmp_path, "s0")
    z = np.load(sd / "gt" / "points.npz")
    W = np.eye(4); W[:3, 3] = [0.5, -0.2, 0.1]                           # world -> arkit
    A = np.linalg.inv(W)
    gj = json.loads((sd / "gt.json").read_text()); gj["world_to_arkit"] = W.tolist(); (sd / "gt.json").write_text(json.dumps(gj))
    a = z["xyz"][z["label"] == 1][:2000].astype(float)                     # pretend the first 2000 points of item 1 are hidden (stored in world frame)
    np.savez(sd / "gt" / "underside.npz", hidden_1=a @ A[:3, :3].T + A[:3, 3], contact_1=a[:10])
    g = S.load_gt(sd, visible_only=True)
    assert (g["label"] == 1).sum() == 4000 and (g["label"] == 2).sum() == 6000
    assert len(S.load_gt(sd)["label"]) == len(z["label"])
    assert len(S.load_gt(make_scan(tmp_path, "s1"), visible_only=True)["label"]) == len(z["label"])    # no underside file -> unchanged


def test_best_iou_metric(tmp_path):
    scans, good = tmp_path / "scans", tmp_path / "good"
    good.mkdir()
    sd = make_scan(scans, "s0")
    S.save_seg(good / "s0", pred_from(sd, oracle))
    (tmp_path / "scenes.txt").write_text("s0\n")
    out = tmp_path / "out"
    assert S.main(["--pred", str(good), "--scenes", str(tmp_path / "scenes.txt"), "--out", str(out), "--scan-root", str(scans), "--boot", "50"]) == 0
    assert json.loads((out / "summary.json").read_text())["arm"]["groups"]["overall"]["best_iou"]["est"] > 0.8
