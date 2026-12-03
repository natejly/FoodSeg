#!/bin/bash
# VolE pipeline for one Foodkit scene, stage by stage, as released in github.com/GCVCG/VolE (VolE_main.sh) with the flag names of COLMAP 4.3 (their Docker image used COLMAP 3.8).
#   STAGE=gpu : feature extraction + exhaustive matching (needs a GPU)
#   STAGE=sfm : mapper (CPU), model_aligner to the ARKit positions (locations.txt), image_undistorter, model_converter
#   STAGE=mvs : OpenMVS InterfaceCOLMAP, DensifyPointCloud (mask-path, max-resolution 512), ReconstructMesh (close-holes 50, smooth 5)
# env: GPU=0 runs feature extraction / matching on the CPU (default 1); SCENE (dataset directory name), DATA (dir holding the Foodkit scenes), W (work root; per-scene dir W/SCENE), SIF (dir with colmap.sif and openmvs.sif).
# Nothing here writes into DATA.  Every stage skips itself when its output exists (resumable).
set -uo pipefail
: "${SCENE:?}" "${DATA:?}" "${W:?}" "${SIF:?}"
D=$W/$SCENE
CM="apptainer exec --nv --bind $DATA:$DATA,$W:$W $SIF/colmap.sif colmap"
OM="apptainer exec --bind $DATA:$DATA,$W:$W $SIF/openmvs.sif"
mkdir -p $D
log() { echo "$(date -Is) [$SCENE/$STAGE] $*" | tee -a $D/stages.log; }
t0=$(date +%s)
# working copy layout of the released script: images/, masks_omvs/, locations.txt (symlinks into the read-only dataset)
[ -e $D/images ] || ln -s $DATA/$SCENE/images $D/images
if [ ! -e $D/masks_omvs ]; then if [ -d $DATA/$SCENE/masks_omvs ]; then ln -s $DATA/$SCENE/masks_omvs $D/masks_omvs; else ln -s $DATA/$SCENE/masks $D/masks_omvs; fi; fi
[ -e $D/locations.txt ] || cp $DATA/$SCENE/locations.txt $D/locations.txt
case "$STAGE" in
gpu)
  if [ ! -f $D/matches.done ]; then
    rm -f $D/database.db
    $CM feature_extractor --database_path $D/database.db --image_path $D/images \
        --ImageReader.single_camera 1 --ImageReader.default_focal_length_factor 4.3 \
        --FeatureExtraction.use_gpu ${GPU:-1} --FeatureExtraction.max_image_size 1000 --SiftExtraction.max_num_features 4048 > $D/log_features.txt 2>&1 || { log "feature_extractor FAILED"; exit 1; }
    t1=$(date +%s); log "features $((t1-t0)) s"
    $CM exhaustive_matcher --database_path $D/database.db --FeatureMatching.use_gpu ${GPU:-1} > $D/log_match.txt 2>&1 || { log "matcher FAILED"; exit 1; }
    log "matching $(( $(date +%s)-t1 )) s"; touch $D/matches.done
  fi ;;
sfm)
  if [ ! -f $D/sfm.done ]; then
    rm -rf $D/sparse $D/mvs; mkdir -p $D/sparse
    # the released script runs the mapper with the GPU-less defaults of its COLMAP; BA flags copied 1:1 (ba_global_images_ratio is ba_global_frames_ratio in COLMAP >= 3.13)
    $CM mapper --database_path $D/database.db --image_path $D/images --output_path $D/sparse \
        --Mapper.ba_global_function_tolerance=0.000000000001 --Mapper.init_min_tri_angle=8 --Mapper.min_focal_length_ratio=0.1 --Mapper.max_focal_length_ratio=10 \
        --Mapper.ba_local_max_num_iterations=13 --Mapper.ba_global_max_num_iterations=25 --Mapper.ba_global_frames_ratio=1.4 --Mapper.ba_global_points_ratio=1.4 \
        --Mapper.ba_global_max_refinements=2 > $D/log_mapper.txt 2>&1 || { log "mapper FAILED"; exit 1; }
    t1=$(date +%s); log "mapper $((t1-t0)) s, models: $(ls $D/sparse | tr '\n' ' ')"
    [ -d $D/sparse/0 ] || { log "no model"; exit 1; }
    # the released script copies model 0 up and merges further disjoint models; here: model 0 only (no merge), the count of extra models is logged
    cp -r $D/sparse/0/. $D/sparse/
    mkdir -p $D/sparse/geo
    $CM model_aligner --input_path $D/sparse --output_path $D/sparse/geo --ref_images_path $D/locations.txt --ref_is_gps 0 --alignment_type ecef --alignment_max_error 3 > $D/log_align.txt 2>&1 \
        || { log "model_aligner FAILED"; exit 1; }
    mkdir -p $D/mvs/dense
    $CM image_undistorter --image_path $D/images --input_path $D/sparse/geo --output_path $D/mvs/dense --output_type COLMAP > $D/log_undist.txt 2>&1 || { log "undistorter FAILED"; exit 1; }
    $CM model_converter --input_path $D/mvs/dense/sparse --output_path $D/mvs/dense/sparse --output_type TXT > $D/log_conv.txt 2>&1 || { log "model_converter FAILED"; exit 1; }
    log "sfm total $(( $(date +%s)-t0 )) s"; touch $D/sfm.done
  fi ;;
mvs)
  if [ ! -f $D/mvs.done ]; then
    cd $D/mvs/dense || exit 1
    $OM InterfaceCOLMAP -w . -i . -o scene.mvs > $D/log_interface.txt 2>&1 || { log "InterfaceCOLMAP FAILED"; exit 1; }
    $OM DensifyPointCloud scene.mvs --mask-path $D/masks_omvs/ --ignore-mask-label 0 --filter-point-cloud 1 --max-resolution 512 --remove-dmaps 1 > $D/log_densify.txt 2>&1 || { log "Densify FAILED"; exit 1; }
    log "densify done $(( $(date +%s)-t0 )) s"
    $OM ReconstructMesh -w . scene_dense.mvs --close-holes 50 --smooth 5 > $D/log_mesh.txt 2>&1 || { log "ReconstructMesh FAILED"; exit 1; }
    log "mvs total $(( $(date +%s)-t0 )) s"; touch $D/mvs.done
  fi ;;
*) echo "unknown STAGE $STAGE"; exit 2 ;;
esac
