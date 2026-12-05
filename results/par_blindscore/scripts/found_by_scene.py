import sys
import pandas as pd

for root in sys.argv[1:]:
    df = pd.read_csv(root + "/rows_items.csv", dtype=str, keep_default_na=False)
    df["found_b"] = df["found"].isin(["1", "True", "true", "1.0"])
    print("=====", root, "rows", len(df), "found values", sorted(df["found"].unique())[:5])
    g = df.groupby(["arm", "scene"])["found_b"].agg(["sum", "count"]).reset_index()
    for arm, d in g.groupby("arm"):
        n_scenes = len(d)
        n_empty = int((d["sum"] == 0).sum())
        print(f"{arm:8s} scenes {n_scenes:3d}  items {int(d['count'].sum()):5d}  found {int(d['sum'].sum()):5d}  scenes with no found item {n_empty}")
