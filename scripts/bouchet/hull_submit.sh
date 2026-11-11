#!/bin/bash
# usage (on the cluster): hull_submit.sh SET VAR [refine] [NSHARDS]   -> sbatch of hull_run.sbatch; "refine" = final pose-refine setting, out dir tag pr_
cd ~/project_cpsc4900/cpsc4900_njl36/resume_hull
export SET=$1 VAR=$2 NSHARDS=${4:-4}
if [ "${3:-}" = refine ]; then
  export TAG=pr_ EXTRA='--pose-refine --pose-refine-kw {"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}'
else
  export TAG= EXTRA=
fi
sbatch --parsable --array=0-$((NSHARDS-1)) scripts/bouchet/hull_run.sbatch
