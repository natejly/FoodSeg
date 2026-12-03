"""Arm b_pg of the pose + depth refinement study (docs/POSE_DEPTH_REFINE.md section 3.1): pose graph over overlapping non-adjacent frames, Open3D multiway registration (no loop closure assumed).

Nodes = all frames at R0.  Odometry edges between consecutive frames (certain); extra edges (uncertain, line-process pruning) between every pair |i - j| >= 2 whose viewing directions to the look-at
point (`view_center`, proxy of the dish centre) differ by at most `angle` deg and whose clouds overlap by >= 30 % (share of source points with a neighbour within 12 mm at the R0 poses).
Pairwise registration: voxel 4 mm clouds in the camera frames, point-to-plane ICP with Tukey kernel (scale 4.8 mm), max correspondence 12 mm, initial transform from R0, information matrix from
get_information_matrix_from_point_clouds; GlobalOptimizationLevenbergMarquardt, edge_prune_threshold 0.25, preference_loop_closure 2.0, reference node 0; then the re-gauging and refusal rule of a_icp.
Grid (DEV, by pose error): angle limit {30, 45, 60} deg.
"""
from __future__ import annotations

import time

import numpy as np

from eval import posefix_arm_icp as C

VOXEL = 0.004
MAXD = 0.012
TUKEY = 0.0048
OVERLAP = 0.30


def cam_clouds(scn: C.Scn, n_depth=None):
    o3d = C._o3d()
    out = []
    for i in range(len(scn)):
        p, _, _ = C.cam_points(scn, i, None if n_depth is None else n_depth[i])
        pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(p)).voxel_down_sample(VOXEL)
        pc.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=3 * VOXEL, max_nn=30))
        pc.orient_normals_towards_camera_location(np.zeros(3))
        out.append(pc)
    return out


def build_graph(scn, P, clouds, angle_deg):
    from scipy.spatial import cKDTree
    o3d = C._o3d()
    reg = o3d.pipelines.registration
    n = len(scn)
    Pcv = [T @ C.ARKIT_TO_CV for T in P]
    X = C.view_center(P)
    d = P[:, :3, 3] - X
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    ang = np.degrees(np.arccos(np.clip(d @ d.T, -1, 1)))
    world = [C.to_world(np.asarray(c.points), P[i]) for i, c in enumerate(clouds)]
    trees = [cKDTree(w) for w in world]
    g = reg.PoseGraph()
    for T in Pcv:
        g.nodes.append(reg.PoseGraphNode(T))
    kern = reg.TukeyLoss(k=TUKEY)
    est = reg.TransformationEstimationPointToPlane(kern)
    crit = reg.ICPConvergenceCriteria(relative_fitness=1e-6, relative_rmse=1e-6, max_iteration=30)
    n_odo = n_extra = 0
    for s in range(n):
        for t in range(s + 1, n):
            odo = t == s + 1
            if not odo:
                if ang[s, t] > angle_deg:
                    continue
                dd, _ = trees[t].query(world[s], distance_upper_bound=MAXD)
                if np.isfinite(dd).mean() < OVERLAP:
                    continue
            T0 = np.linalg.inv(Pcv[t]) @ Pcv[s]
            r = reg.registration_icp(clouds[s], clouds[t], MAXD, T0, est, crit)
            if len(r.correspondence_set) < 100:
                if odo:
                    r.transformation = T0
                else:
                    continue
            info = reg.get_information_matrix_from_point_clouds(clouds[s], clouds[t], MAXD, r.transformation)
            g.edges.append(reg.PoseGraphEdge(s, t, r.transformation, info, uncertain=not odo))
            n_odo += odo
            n_extra += not odo
    return g, {"edges_odometry": n_odo, "edges_extra": n_extra}


def compute_pg(scan_dir, angle: float, start: str = "R0", P0=None, depth=None):
    o3d = C._o3d()
    reg = o3d.pipelines.registration
    scn = C.load_scn(scan_dir)
    P_in = C.start_poses(scan_dir, start) if P0 is None else np.asarray(P0, float)
    clouds = cam_clouds(scn, depth)
    g, info = build_graph(scn, P_in, clouds, angle)
    reg.global_optimization(g, reg.GlobalOptimizationLevenbergMarquardt(), reg.GlobalOptimizationConvergenceCriteria(),
                            reg.GlobalOptimizationOption(max_correspondence_distance=MAXD, edge_prune_threshold=0.25, preference_loop_closure=2.0, reference_node=0))
    inv = np.linalg.inv(C.ARKIT_TO_CV)
    Pn = np.array([np.asarray(nd.pose) @ inv for nd in g.nodes])
    pruned = sum(1 for e in g.edges if e.uncertain and e.confidence < 0.5)
    Pf, fin = C.finalize(Pn, P_in)
    return P_in, Pf, {**info, **fin, "angle": angle, "edges_pruned": int(pruned)}


@C.register("b_pg")
def arm_b_pg(scan_dir, work, ctx):
    """b_pg: Open3D pose-graph multiway registration on top of R0."""
    cfg = C.chosen("b_pg")
    P, info = C.cached_poses("b_pg", cfg, ctx, scan_dir, lambda: compute_pg(scan_dir, float(cfg["angle"]))[1:])
    return C.pose_out(scan_dir, work, P, info)


def grid_pg(scan_dir, ctx):
    out = {}
    for ang in (30, 45, 60):
        t0 = time.time()
        P0, P, info = compute_pg(scan_dir, float(ang))
        out[f"angle{ang}"] = {"poses": P, "refused": bool(info["refused"]), "seconds": time.time() - t0, "info": info}
    return out


C.GRIDS["b_pg"] = grid_pg
