"""Does Open3D's segment_plane stay deterministic after o3d.utility.random.seed(0)? (verification helper; same call as foodscan/volume.py:84-86)"""
import numpy as np
import open3d as o3d

rng = np.random.default_rng(0)
pts = np.c_[rng.uniform(-.3, .3, (60000, 2)), rng.normal(0, .002, 60000)][:, [0, 2, 1]]
pts = np.r_[pts, rng.normal(0, .03, (20000, 3)) + [0, .03, 0]]
pcd = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))
res = set()
for i in range(40):
    o3d.utility.random.seed(0)
    m, _ = pcd.segment_plane(distance_threshold=0.002, ransac_n=3, num_iterations=2000)
    res.add(tuple(np.round(m, 12)))
print("distinct coarse planes over 40 identically seeded calls:", len(res))
