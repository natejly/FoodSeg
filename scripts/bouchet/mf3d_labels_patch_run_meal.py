"""Apply the labelling hunk of foodscan/run_meal.py (labels.merge_contiguous after the lift) to a cluster code copy whose
run_meal.py predates it (pipeline_mf3d_labels = pipeline_mf3d_robust + labels.py/segment.py + this).  Idempotent.
    python mf3d_labels_patch_run_meal.py <copy>/foodscan/run_meal.py"""
import sys

p = sys.argv[1]
s = open(p).read()
if "merge_contiguous" in s:
    sys.exit(0)
for a, b in [
    ("from .labels import CLUTTER, CONTAINER, DEFAULT_LINKED_WEIGHTING, estimate_normals, lift_for_meal, split_by_label",
     "from .labels import (CLUTTER, CONTAINER, DEFAULT_LINKED_WEIGHTING, estimate_normals, lift_for_meal, merge_contiguous,\n                     split_by_label)"),
    ("        labels[(labels == CLUTTER) | (labels == CONTAINER)] = 0\n",
     "        labels[(labels == CLUTTER) | (labels == CONTAINER)] = 0\n"
     "        if MERGE_ITEMS:   # contiguous same-name fragments -> one item; generic \"food\" touching a named item takes its name\n"
     "            gen = lambda v: \"food\" if v.get(\"name_source\") == \"vlm_single\" else v[\"name\"]   # a renamed generic still merges as generic\n"
     "            labels, merged_names, merge_map = merge_contiguous(pts, labels, {k: gen(v) for k, v in meta.items()})\n"
     "            meta = {**meta, **{k: {**meta.get(k, {}), \"name\": n} for k, n in merged_names.items() if n != \"food\"}}\n"
     "            reg_info[\"merge\"] = {\"merged\": {int(k): int(v) for k, v in merge_map.items()}, \"items\": len(merged_names)}\n"),
    ("ARKIT_UP = np.array([0.0, 1.0, 0.0])\n",
     "ARKIT_UP = np.array([0.0, 1.0, 0.0])\nMERGE_ITEMS = True    # labels.merge_contiguous after the lift\n"),
]:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
open(p, "w").write(s)
