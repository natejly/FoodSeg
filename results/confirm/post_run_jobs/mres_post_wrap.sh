P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; CODE=$S/frozen/code_c07844f3
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
echo "start $(date -Is)"
python -u -m eval.frozen_score variants --main $S/frozen/confirm/main/score --variants v3b_nom=$S/frozen/confirm/v3b_nom/score,v3b_high=$S/frozen/confirm/v3b_high/score --out $S/frozen/confirm/variants
echo "variants_rc=$?"
python -u -m eval.frozen_score s9 --main $S/frozen/confirm/main/score --s9 $S/frozen/confirm/s9/score --out $S/frozen/confirm/s9_report
echo "s9_rc=$?"
echo "end $(date -Is)"
