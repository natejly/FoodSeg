# segbench pilot: SAM 3 dump -> 3D lift replay -> eval.segbench_score

Pilot = 12 QA-passing MetaFood3D plate/bowl scenes s901000-s901011 (`$S/mf3dplate/pilot_v2/scans`). Everything below is parameterised by the
variables in step 0; for the 60-scene benchmark change only these paths (SC = scans dir, SB = benchmark root with scenes.txt + manifest.json).

## 0. Variables (cluster, bash)
```
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=$P/segbench/code_5c87b1ea            # deployed `git archive <sha> pipeline scripts data` + COMMIT file
PL=$P/segbench/pilot                      # work dir (benchmark: SB=$P/segbench)
SC=$S/mf3dplate/pilot_v2/scans            # scans (benchmark: $S/segbench/scans)
SCENES=$PL/scenes.txt                     # one scene id per line (benchmark: $SB/scenes.txt)
LIST=$PL/list.txt                         # lines  segbench<TAB><scan dir>   (benchmark: $SB/dump/list.txt, written by the dump stage)
DUMP=$S/segbench/pilot/dump               # benchmark: $SB/dump            (food_stock/ and single_stock/ below it)
RUNS=$S/segbench/pilot/runs               # benchmark: wherever you want (scratch)
```
Scenes and list:
```
for i in $(seq 901000 901011); do echo s$i; done > $SCENES
while read s; do printf 'segbench\t%s/%s\n' $SC $s; done < $SCENES > $LIST
```

## 1. Manifest (CPU, thesis env)
```
module load miniconda; source activate $P/envs/thesis
PYTHONPATH=$CODE/pipeline python $CODE/scripts/bouchet/segb_manifest.py --scenes $SC --qa $S/mf3dplate/qa_v2 --out $PL/manifest.json --stratum pilot --ids $(cat $SCENES)
# benchmark: the finalize stage already writes $SB/manifest.json (with --plan); no action
```

## 2. SAM 3 dumps (1 GPU each, ~15 s/scene + ~60 s model load; 12 scenes = 182 s food / 191 s single on gpu_devel)
```
for G in food single; do
  sbatch --partition=gpu_devel,gpu_rtx6000,gpu_h100 --cpus-per-task=6 --job-name=pilot_$G \
    --export=ALL,CODE=$CODE,GEN=$G,LIST=$LIST,OUT=$DUMP/${G}_stock $CODE/scripts/bouchet/segb_pilot_dump.sbatch
done
# (gpu_h200 rejects 8 CPUs/GPU; gpu_devel allows one job per user at a time.)  The benchmark chain's own dump stage (segb_stage.sbatch STAGE=dump) is the same invocation.
python $CODE/scripts/bouchet/segb_dump_check.py --dump $DUMP/food_stock   --list $LIST --expect-generic food
python $CODE/scripts/bouchet/segb_dump_check.py --dump $DUMP/single_stock --list $LIST --expect-generic "single food item"
```
Dump prompts (eval.samlift_dump.prompts_for): `food`, every oracle item name (unique GT names of gt/masks/instances.json, id < 252, unsimplified),
plate/bowl/cup, fork/knife/spoon/napkin/phone, sauce, food item; min_thresh 0.05, cap 60 detections/prompt/frame. With `--generic single` the key `food` holds the detections of "single food item".

## 3. Replay (CPU, day partition; ~60-70 s/scene; run several workers, they work-steal through `.claim`)
Do NOT pass KW through `sbatch --export=a=b,...` (commas break the JSON): export the variables, then `--export=ALL`.
```
export CODE RUNS LIST
for i in 1 2 3 4; do
 DUMP=$DUMP/food_stock   VARIANT=C0 KW='{"seg_mode":"image","linker":"covote","merge":"name","partition":"columns"}' sbatch --job-name=C0w$i --export=ALL $CODE/scripts/bouchet/segb_pilot_replay.sbatch
 DUMP=$DUMP/single_stock VARIANT=C1 KW='{"seg_mode":"image","linker":"covote","merge":"none","partition":"columns"}' sbatch --job-name=C1w$i --export=ALL $CODE/scripts/bouchet/segb_pilot_replay.sbatch
done
```
Oracle names: eval.samlift_run takes the name list from the scene's GT (`gt/masks/instances.json`, id < 252), not a VLM. Output: `$RUNS/<variant>/segbench/<scene>.json` + `<scene>.lift.npz`
(`lift_label`, `xyz` in the ARKit/GT frame, `instances`/`concepts` json strings), read directly by `segbench_score.from_lift` (ids < 252 kept, 253/254 -> 0).

## 4. Frame check (CPU, seconds)
```
cd $CODE/pipeline
python -m eval.segbench_frame_check --pred $RUNS/C0 --scenes $SCENES --manifest $PL/manifest.json --out $PL/frame_check_C0.json
```
Pass criterion: GT-food->pred median/p95 a few mm / ~10-20 mm, and instance-labelled pred->GT median a few mm with ~0 median residual vector.
("all pred->GT" is dominated by background the GT cloud does not cover; do not use it alone.)

## 5. Score
```
cd $CODE/pipeline
for T in "" "--gt-visible"; do n=$([ -z "$T" ] && echo full || echo vis)
  python -m eval.segbench_score --pred $RUNS/C0 --scenes $SCENES --manifest $PL/manifest.json --out $PL/score_C0_$n $T
  python -m eval.segbench_score --pred $RUNS/C1 --baseline $RUNS/C0 --scenes $SCENES --manifest $PL/manifest.json --out $PL/score_C1_$n $T
done
```
`--gt-visible` drops GT item points no camera frame sees (gt/underside.npz hidden_<id>, 15-26 % of an item's surface); without it recall/IoU is capped by unobservable undersides.
Outputs: summary.md/json (bootstrap CIs, groups by stratum/kind/contact), rows.csv, scenes.csv, pairs.csv, paired diff vs baseline.

## Tests
`cd pipeline; python -m pytest tests/test_segbench_score.py`
