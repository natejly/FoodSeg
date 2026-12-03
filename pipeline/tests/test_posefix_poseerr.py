"""Tiny synthetic checks of eval.posefix_poseerr (numpy only): orbit of GT poses, simulator drift replay, alignment, jump detection, counterfactual variants, statistics."""
import numpy as np

from eval import posefix_poseerr as PE
from pipeline.synth.lidar import PoseNoiseParams, perturb_poses


def orbit(n=30, r=0.35, h=0.3):
    out = []
    for k in range(n):
        th = 2 * np.pi * k / n
        c = np.array([r * np.cos(th), h, r * np.sin(th)])
        z = -c / np.linalg.norm(c)                              # look at the origin
        x = np.cross([0, 1, 0], z); x /= np.linalg.norm(x)
        T = np.eye(4); T[:3, :3] = np.stack([x, np.cross(z, x), z], 1); T[:3, 3] = c
        out.append(T)
    return np.array(out)


PARAMS = PoseNoiseParams(trans_step_m=0.001, rot_step_deg=0.1, jump_p=0.15, jump_m=(0.006, 0.010))
A = np.eye(4)
A[:3, :3] = np.array([[0, -1, 0], [0, 0, 1], [-1, 0, 0]], float)
A[:3, 3] = [0.1, -0.2, 0.3]


def scene(seed=3):
    G = orbit()
    comp = PE.decompose_drift(len(G), np.random.default_rng(seed), PARAMS)
    return G, comp, PE.exported_from_drift(G, comp, A)


def test_decompose_matches_perturb_poses():
    G = orbit()
    ref = perturb_poses([np.eye(4)] * len(G), np.random.default_rng(5), PARAMS)
    comp = PE.decompose_drift(len(G), np.random.default_rng(5), PARAMS)
    D = PE._D(comp["R"], comp["t"])
    assert np.abs(D - np.array(ref)).max() < 1e-12
    assert comp["events"], "test needs at least one jump"


def test_rigid_alignment_removes_global_motion():
    G = orbit()
    th = 0.4
    M = np.eye(4); M[:3, :3] = [[np.cos(th), -np.sin(th), 0], [np.sin(th), np.cos(th), 0], [0, 0, 1]]; M[:3, 3] = [0.5, -0.2, 0.1]
    P = np.einsum("ij,njk->nik", M, G)
    e = PE.aligned_error(P, G, "rigid")
    assert e["t_mm"].max() < 1e-6 and e["r_deg"].max() < 1e-6
    assert PE.aligned_error(P, G, "raw")["t_mm"].max() > 100
    er = PE.aligned_error(P, G, "rotonly")                       # centroid-matched, rotation from orientations: also exact for a pure rigid motion
    assert er["r_deg"].max() < 1e-6 and er["t_mm"].max() < 1e-6


def test_jump_detection_and_scoring():
    G, comp, E = scene()
    det = PE.detect_jumps(E, G)
    s = PE.score_jumps(det["idx"], [i for i, _ in comp["events"]])
    assert s["recall"] >= 0.8 and s["precision"] >= 0.8, (s, det["thr_mm"])
    assert PE.detect_jumps(G, G)["idx"] == []


def test_variants():
    G, comp, E = scene()
    assert np.abs(PE.variant_poses(E, G, comp, A, "exp") - E).max() == 0
    gr = PE.aligned_error(PE.variant_poses(E, G, comp, A, "gtrot"), G, "raw")
    gt_ = PE.aligned_error(PE.variant_poses(E, G, comp, A, "gttrans"), G, "raw")
    assert gr["r_deg"].max() < 1e-9 and gt_["t_mm"].max() < 1e-9
    full = PE.aligned_error(E, G, "rigid")["t_mm"]
    nj = PE.aligned_error(PE.variant_poses(E, G, comp, A, "nojump"), G, "rigid")["t_mm"]
    jo = PE.aligned_error(PE.variant_poses(E, G, comp, A, "jumponly"), G, "rigid")["t_mm"]
    assert nj.mean() < full.mean() and jo.max() > 4          # a jump of >= 6 mm shows up unless the alignment absorbs it entirely
    assert PE.variant_poses(E, G, comp, A, "nojump").shape == E.shape
    d = PE.oracle_components(E, G, comp, A)
    assert d["recon_err_mm"] < 1e-9 and d["true_jumps"] == len(comp["events"])


def test_summarize_and_drift():
    G, comp, E = scene()
    s = PE.summarize(E, G)
    assert s["rigid_t_med"] > 0 and s["rigid_r_med"] > 0 and len(s["rigid_t_by_frame"]) == len(G)
    assert s["orbit_closes"] if "orbit_closes" in s else s["rigid_orbit_closes"] in (True, False)
    z = PE.summarize(G, G)
    assert z["rigid_t_max"] < 1e-6 and z["n_jumps"] == 0


def test_stats():
    rng = np.random.default_rng(0)
    x = {f"s{i}": np.full(3, float(i)) for i in range(12)}
    y = {k: v * 2 + rng.normal(0, 0.1, 3) for k, v in x.items()}
    rho, lo, hi, n, ns = PE.clustered_spearman(x, y, B=300)
    assert rho > 0.9 and lo > 0.5 and n == 36 and ns == 12
    m = PE.boot_median(np.arange(10.0), B=300)
    assert m[0] == 4.5 and m[1] <= m[0] <= m[2]
