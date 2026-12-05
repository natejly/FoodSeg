P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; CODE=$S/frozen/code_c07844f3; SEALDIR=$S/frozen/confirm/sealed
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
echo "start $(date -Is)"
python -u -m eval.frozen_seal verify $SEALDIR/SEAL.json --code $CODE --lists-dir $SEALDIR/lists --meta $SEALDIR/META.json
echo "verify_rc=$?"
for r in main v3b_nom v3b_high e2only; do
  echo "root $r: hash-rows now:"
  python -u -m eval.frozen_score hash-rows --root $S/frozen/confirm/$r
  echo "root $r: rows.sha256 written before the rows were read:"
  cat $S/frozen/confirm/$r/score/rows.sha256
done
echo "end $(date -Is)"
