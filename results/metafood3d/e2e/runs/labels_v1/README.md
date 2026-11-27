# labels_v1: generic-"food" naming + fragment merge (B, MF3D sim scans, same VLM names as robust_v1)

Code: `foodscan/segment.py` `name_generic` (called from `_write_outputs`, segment.py:622; meta now carries `name_px`),
`foodscan/labels.py` `merge_contiguous` / `label_contacts` (after the lift; run_meal.py:181-185, flag `MERGE_ITEMS`),
test `tests/test_label_merge.py`. Tables: `compare_subset.md` (GPU re-run, 191 affected + 60 control), `resim/compare.md` (all 598, CPU re-score
from the saved masks), `resim_nomerge/`, `resim_norename/` (ablations), `real/` vs `real_base/` (real demo scans, new vs robust_v1 code).
Cluster code copy `pipeline_mf3d_labels` = pipeline_mf3d_robust (robust_v1 code) + labels.py/segment.py + run_meal hunk (scripts/bouchet/mf3d_labels_sync.sh).
Jobs: B 32751761 (6 shards), resim 32751762/3/4, real 32752047 (new) / 32751549 (base).

Root causes. (1) 121/122 "food"-top scans of robust_v1 had exactly one VLM prompt; the instance's named-prompt pixels were 0 for 115/122 (SAM's named prompt never
fired at 0.2), so `_choose_name` (segment.py:304; needs >= 10 % / 30 % named pixels) left "food". (2) fragments: SAM returns the pieces of one object as
extra same-frame masks (instances.json: n_raw == n_frames, e.g. Carrot_3 frame 5 has ids 1,2,3,5,11,13,15,17); `cluster_ids` cannot-links ids sharing frames
(labels.py:428) so they never join, and fragments wrap the main mask (3D contact 0.64-1.0 of the fragment).
Non-bowl B, robust_v1 -> labels_v1 (same scans): all 598 (CPU re-score): top=food 21.5 % -> 0 %, syn match 51.2 -> 56.0 %, items/object 1.69 -> 1.07, items==1 86 -> 96 %,
mass APE med/mean 27.8/44.5 -> 29.3/46.1, kcal_predname 33.3/65.6 -> 34.5/64.8, failures 12 -> 12. Control 60: identical. GPU re-run on the 251 = same items/names as the re-score.
Ablation: merge alone leaves mass 28.1/44.1 (items 1.07); the mass/kcal change comes from the rename: of 122 formerly-food scans the VLM name is right for only 28 (23 %).
