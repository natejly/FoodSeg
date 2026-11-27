#!/bin/bash
# Submit the step-3 chain on the Bouchet login node: drift views (verify2_drift, fresh salt 9001) of the iphone_v2 stress scans, then default / noise_adapt / shrink
# volume runs on clean (nv_i2, mf_i2) and drifted (nv_i2d, mf_i2d) sets.   usage: bash synthv5_stress_chain.sh RENDER_NV_JOB RENDER_MF_JOB   (DRY=1 echoes)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthv5; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv5/stress
K=$P/resume_noise/keys/mf_125.txt
NEWKW='{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object","noise_adapt":true}'     # run_meal's built-in kwargs + noise_adapt
JNV=$1; JMF=$2
sb() { if [ -n "${DRY:-}" ]; then echo "sbatch $*"; echo 0; else sbatch --parsable "$@"; fi; }
cat > $R/stress_prep.sh <<EOF
#!/bin/bash
#SBATCH --job-name=v5strD
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=$R/logs/%x-%j.out
set -euo pipefail
module load miniconda; source activate $P/envs/thesis
cd $R/code/pipeline; export PYTHONPATH=$R/code/pipeline OMP_NUM_THREADS=2
python -u -m eval.verify2_drift $S/nv_i2 $S/nv_i2d --salt 9001 --scale 1.0
python -u -m eval.verify2_drift $S/mf_i2 $S/mf_i2d --salt 9001 --scale 1.0 --keys "\$(cat $K)"
EOF
JD=$(sb --dependency=afterok:$JNV:$JMF $R/stress_prep.sh)
echo drift $JD
vol() { # SET DEPENDENCY KEYSFILE   (RKW has commas: pass through the environment, not --export)
  for cfg in default adapt shrink; do
    rkw=""; gate=hard
    [ $cfg = adapt ] && rkw="$NEWKW"
    [ $cfg = shrink ] && gate=shrink
    j=$(DRY=${DRY:-} SC=$S/$1 OUT=$1/$cfg RKW="$rkw" KEYSFILE=${3:-} NSHARDS=8 FOODSCAN_GRAVITY_GATE_MODE=$gate sb --dependency=afterok:$2 --array=0-7 -J v5strV_${1}_$cfg --export=ALL $R/synthv5_stress_vol.sbatch)
    echo vol $1 $cfg $j
  done
}
vol nv_i2 $JNV ""
vol mf_i2 $JMF $K
vol nv_i2d $JD ""
vol mf_i2d $JD $K
