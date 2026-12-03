"""Run SAM 3D Objects on rendered views, with and without the true-depth pointmap (sam3d env, GPU).
    python run_sam3d.py <views_dir> <out_dir> [--limit N]
Per (object, view, mode in {pm, mono}) saves <out>/<name>__<view>__<mode>.npz with the local-frame mesh and the
predicted pose (quat wxyz, translation, scale; PyTorch3D camera frame), wall time and peak VRAM.
pm   = pointmap= (metric depth back-projected, converted to the PyTorch3D camera convention exactly like the
       pipeline's own MoGe pointmap path)
mono = SAM 3D's built-in MoGe monocular depth (no GT geometry)
"""
import argparse, glob, json, os, sys, time, traceback
from pathlib import Path
import numpy as np, torch

SRC = "/nfs/roberts/project/cpsc4900/cpsc4900_njl36/src/sam-3d-objects"
sys.path.append(f"{SRC}/notebook")
from inference import Inference                                   # noqa: E402
from pytorch3d.transforms import Transform3d                      # noqa: E402
from sam3d_objects.pipeline.inference_pipeline_pointmap import camera_to_pytorch3d_camera  # noqa: E402


def pointmap_p3d(depth, K):
    h, w = depth.shape
    v, u = np.mgrid[0:h, 0:w]
    pc = np.stack([(u + .5 - K[0, 2]) / K[0, 0] * depth, (v + .5 - K[1, 2]) / K[1, 1] * depth, depth], -1)
    t = torch.from_numpy(pc.reshape(-1, 3)).float()
    R = camera_to_pytorch3d_camera(device="cpu").rotation
    return Transform3d().rotate(R).transform_points(t).reshape(h, w, 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("views"); ap.add_argument("out"); ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--modes", default="pm,mono", help="comma list of pm,mono")
    ap.add_argument("--shard", type=int, default=0); ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--ckpt", default=f"{SRC}/checkpoints/hf/pipeline.yaml")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    inf = Inference(a.ckpt, compile=False)
    print("model load s", time.time() - t0, flush=True)
    files = sorted(glob.glob(f"{a.views}/*.npz"))[a.shard::a.nshards][: a.limit or None]
    log = []
    for i, f in enumerate(files):
        d = np.load(f)
        name = Path(f).stem
        for mode in a.modes.split(","):
            dst = out / f"{name}__{mode}.npz"
            if dst.exists():
                continue
            pm = pointmap_p3d(d["depth"], d["K"]) if mode == "pm" else None
            torch.cuda.synchronize(); torch.cuda.reset_peak_memory_stats()
            t = time.perf_counter()
            rec = dict(name=name, mode=mode)
            try:
                o = inf(d["rgb"], d["mask"], seed=42, pointmap=pm)
                torch.cuda.synchronize()
                rec["sec"] = time.perf_counter() - t
                m = o["mesh"][0]
                np.savez_compressed(dst, verts=m.vertices.float().cpu().numpy(), faces=m.faces.cpu().numpy(),
                                    quat=o["rotation"].float().cpu().numpy(), trans=o["translation"].float().cpu().numpy(),
                                    scale=o["scale"].float().cpu().numpy(), sec=rec["sec"])
                rec["n_verts"] = int(m.vertices.shape[0])
            except Exception as e:                                        # noqa: BLE001
                torch.cuda.synchronize()
                rec["sec"] = time.perf_counter() - t; rec["error"] = repr(e)[:300]
                traceback.print_exc()
            rec["peak_alloc_gb"] = torch.cuda.max_memory_allocated() / 2**30
            rec["peak_reserved_gb"] = torch.cuda.max_memory_reserved() / 2**30
            log.append(rec); print(i, rec, flush=True)
            with open(out / "run_log.jsonl", "a") as fh:
                fh.write(json.dumps(rec) + "\n")


if __name__ == "__main__":
    main()
