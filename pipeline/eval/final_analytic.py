"""Analytic S18 shapes (GT masks, flat table) under F / P / L through run_meal; thin driver over eval.real_defaults_analytic (same render, sigma, outputs).

    python -m eval.final_analytic OUT --sets S18 --sigma 2|5c [--shard K --nshards N]
OUT/res/<shape>_s<sigma>.json = {key, truth_ml, F|P|L: {vol, support_local, carve}}.  real_defaults_analytic pins refine/S/dish/fuse off in its base kwargs; a variant
value of None hands the argument back to run_meal's own default, so F = no flags, P = the previous default (pins kept), L = --carve-legacy.
"""
from eval import real_defaults_analytic as R

_NONE = {"pose_refine": None, "support_local": None, "dish_surface": None, "fuse_stride": None, "fuse_min_conf": None}
R.VARIANTS.clear()
R.VARIANTS.update({"F": dict(_NONE), "P": {}, "L": {**_NONE, "carve_legacy": True}})

if __name__ == "__main__":
    R.main()
