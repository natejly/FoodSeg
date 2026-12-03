#!/bin/bash
#SBATCH --job-name=poolwide_pip
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# install pytetwild (fTetWild bindings, MPL-2.0) into a scratch --target dir, using the sam3d env's python
set -o pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
module load miniconda; source activate $P/envs/sam3d
python --version
pip install --no-deps --target $S/poolwide/pylib pytetwild manifold3d fast-simplification 2>&1 | tail -5
PYTHONPATH=$S/poolwide/pylib python -c "
import pytetwild, manifold3d, numpy as np
print('pytetwild', getattr(pytetwild,'__version__',None), 'manifold3d', manifold3d.__version__)
import pymeshfix, open3d, trimesh, scipy, skimage; print(pymeshfix.__version__, open3d.__version__, trimesh.__version__, scipy.__version__, skimage.__version__)
"
du -sh $S/poolwide/pylib; find $S/poolwide/pylib | wc -l
