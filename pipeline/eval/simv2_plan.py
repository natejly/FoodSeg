"""Plan of the recipe-v2 scene family of the overnight chain (docs/NIGHTGEN.md, docs/SIM_V2.md): the nightgen split and strata, fresh ids and seeds.

    python -m eval.simv2_plan --index assets_mf3d.jsonl --texstats texture_stats.json --rejects asset_rejects.json --out-dir DIR [--n-total 1000]

Runs eval.nightgen_plan unchanged except for the id bases (train s95NNNN, val s96NNNN, held-out s97NNNN) and the per-split seeds (951 / 961 / 971, which also seed the composition
draws): the category split is the SAME as the v1 chain's (checked by the caller against $P/nightgen/SPLIT.json), the compositions are new.  Writes SPLIT.json, assets_*.jsonl, plan.json and
queue.jsonl (v1 ordering) into DIR; `eval.simv2_queue` merges them into the running chain.
"""
from eval import nightgen_plan as npl

npl.IDBASE = {"train": 950000, "val": 960000, "test": 970000}
npl.SEEDBASE = {"train": 951, "val": 961, "test": 971}

if __name__ == "__main__":
    npl.main()
