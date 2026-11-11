"""Re-render listed MF3D objects (same trajectories: per-object rng seed 1000 + tar index) at depth sigma 5 mm with correlated noise.

    python -m eval.hull_render_n5 TAR XLSX OUT KEYS.txt [--shard K --nshards N]       (KEYS.txt: comma list of cat__inst)
"""
import sys

from eval import hull_noise, mf3d_to_scan as M

if __name__ == "__main__":
    tar, xlsx, out, keys = sys.argv[1:5]
    want = set(open(keys).read().strip().split(","))
    hull_noise.install()
    orig = M.process
    M.process = lambda cat, inst, files, sheet, o, a, rng: orig(cat, inst, files, sheet, o, a, rng) if f"{cat}__{inst}" in want else "skip-unlisted"
    sys.argv = ["mf3d_to_scan", tar, xlsx, "--out", out, "--depth-noise", "0.005"] + sys.argv[5:]
    M.main()
