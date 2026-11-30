"""TUNE/TEST split of synth v3 TRAIN scenes for the dish study, grouped by dish: scanned dishes (asset id) share a group, procedural dishes are one group per scene.
group -> TUNE if sha1(group) % 3 == 0 else TEST. Writes tune_keys.txt / test_keys.txt (scene ids, one per line). Deterministic; run once, before any arm is run."""
import collections, csv, hashlib, pathlib
here = pathlib.Path(__file__).parent
R = [r for r in csv.DictReader(open(here / "containers_v3.csv")) if r["split"] == "train"]
tune, test = [], []
for r in R:
    g = r["asset"] or r["scene"]
    (tune if int(hashlib.sha1(g.encode()).hexdigest(), 16) % 3 == 0 else test).append(r)
for name, rows in (("tune", tune), ("test", test)):
    (here / f"{name}_keys.txt").write_text("\n".join(sorted(r["scene"] for r in rows)) + "\n")
    print(name, len(rows), collections.Counter(("bowl" if r["kind"] == "bowl" else "plate") + ("_scanned" if r["asset"] else "") for r in rows))
ta = {r["asset"] for r in tune if r["asset"]}; sa = {r["asset"] for r in test if r["asset"]}
assert not (ta & sa), "asset leaks across split"
