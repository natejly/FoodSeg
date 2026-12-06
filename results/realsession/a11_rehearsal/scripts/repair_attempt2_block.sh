#### STEP repair
# attempt 2 of the chain: the fixed commit, the CPU stages again, NO new GPU job (its meshes exist; the GPU stage of the first attempt completed)
C=${COMMIT2:?the commit with the correction}; echo $C > $OUT/COMMIT_attempt2
git -C $REPO archive $C pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/voldial results/s3deasy/frozen_s3d.json | wc -c > $OUT/deploy_bytes_attempt2.txt
cd $REPO && /usr/bin/time -v -o $OUT/time_deploy_attempt2.txt bash scripts/bouchet/rs_ss_deploy.sh $C | tee $OUT/deploy_attempt2.log
cd $REPO && /usr/bin/time -v -o $OUT/time_submit_attempt2.txt bash scripts/bouchet/rs_ss_submit.sh --plan $OUT/plan/cells.json --remote-session $SESSION --tag $TAG --commit $C --no-gpu | tee $OUT/submit_attempt2.log
cp $OUT/plan/CHAIN_JOBS $OUT/plan/CHAIN_JOBS_attempt2
#### END repair
