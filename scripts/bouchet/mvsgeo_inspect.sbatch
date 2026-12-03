#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:15:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j.out
# Inspect data facts (read-only): dense scene file shapes, raw render npz keys, Foodkit image sizes.
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
python -I - <<PY
import glob, os, json, numpy as np
from PIL import Image
S="$S"
sd=f"{S}/tdsim/gen96/scans/s903900"
print(sorted(os.listdir(sd+"/gt")), sorted(os.listdir(sd+"/gt/masks"))[:4], sorted(os.listdir(sd+"/gt/container"))[:3] if os.path.isdir(sd+"/gt/container") else "container file")
m=Image.open(sd+"/gt/masks/"+sorted(os.listdir(sd+"/gt/masks"))[0]); print("mask", m.size, m.mode, np.unique(np.array(m)))
print("seg_ids", Image.open(sd+"/gt/seg_ids/"+sorted(os.listdir(sd+"/gt/seg_ids"))[0]).size)
print("rgb", Image.open(sd+"/rgb/000000.jpg").size)
z=np.load(f"{S}/tdsim/gen96/raw/s903900/frame_000000.npz"); print({k:(z[k].shape,z[k].dtype) for k in z.files})
g=json.load(open(sd+"/gt.json")); print(list(g.keys()))
print(g.get("table_plane_arkit"), g.get("container"))
print(json.load(open(sd+"/gt/masks/instances.json")))
D=f"{S}/realval/foodkit/extracted/FoodKit_dataset"
for s in sorted(os.listdir(D)):
    fs=sorted(glob.glob(f"{D}/{s}/images/*")); ms=glob.glob(f"{D}/{s}/mask*/*")
    print(s,len(fs),len(ms),Image.open(fs[0]).size, Image.open(ms[0]).size, np.unique(np.array(Image.open(ms[0]))))
PY
