cd $S/mf3d
echo -e "sid\tattempt\tlabel\tstatus\tdepth_clean_min_m\tdepth_noisy_min_m\tcam_to_gt_min_m\tfailed\tsource"
for d in state/done/*.json; do sid=$(basename $d .json); att=$(jq -r .attempt $d)
  for lab in stock T2 T6; do f=qa_gate/$lab/$sid.json
    [ -f $f ] && jq -r --arg sid $sid --arg att $att --arg lab $lab '[$sid, $att, $lab, .status, (.checks.E2_near_plane.value // "NA"), (.checks.E2_near_plane.depth_noisy_min_m // "NA"), (.checks.E2_near_plane.cam_to_gt_min_m // "NA"), ((.failed // []) | join("+")), "done"] | @tsv' $f
  done
done
for r in rejected/*; do b=$(basename $r); sid=${b%%.a*}; att=${b#*.a}; att=${att%%.*}
  for lab in stock T2 T6; do f=$r/qa_gate/$lab/$sid.json
    [ -f $f ] && jq -r --arg sid $sid --arg att $att --arg lab $lab '[$sid, $att, $lab, .status, (.checks.E2_near_plane.value // "NA"), (.checks.E2_near_plane.depth_noisy_min_m // "NA"), (.checks.E2_near_plane.cam_to_gt_min_m // "NA"), ((.failed // []) | join("+")), "rejected"] | @tsv' $f
  done
done
