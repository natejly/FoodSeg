#!/usr/bin/env python3
"""voldial_render_summary.py: DEV-only render statistics of the EASY-single set (MAIN/mf3d's array mf3_scene 35788244), from
  queue/sacct_render.txt  (sacct -j 35788244 -X -P -n --format=JobID,Partition,State,Start,End,Elapsed,AllocTRES%80,NodeList)
  queue/render_times_dev.tsv  (the DEV rows of $S/mf3d/state/render_times.tsv: sid, stage, seconds, host, gpu, attempt, rc)
  results/voldial/easy_split_v2.tsv (DEV rows only are used; array index k = scene s(998000 + k))
usage: python3 pipeline/tools/voldial_render_summary.py QUEUE_DIR SPLIT.tsv OUT_DIR   -> OUT_DIR/render_tasks_dev.tsv, render_times_dev.tsv, render_summary.md"""
import re, sys, shutil
import pandas as pd

Q, SPLIT, OUT = sys.argv[1].rstrip("/") + "/", sys.argv[2], sys.argv[3].rstrip("/") + "/"
sp = pd.read_csv(SPLIT, sep="\t")
dev = set(sp[sp["split"] == "DEV"]["scene_id"])
rt = pd.read_csv(Q + "render_times_dev.tsv", sep="\t", header=None, names=["sid", "stage", "secs", "host", "gpu", "attempt", "rc"])
assert set(rt.sid) <= dev
dead = {s for s in dev if s not in set(rt[rt.stage == "variants"].sid)}      # a scene with no variants row never finished
rows = []
for ln in open(Q + "sacct_render.txt"):
    f = ln.rstrip("\n").split("|")
    k = int(f[0].split("_")[1]); sid = f"s{998000 + k}"
    if sid not in dev: continue
    m = re.search(r"gres/gpu:([a-z0-9_]+)=1", f[6]); h, mi, s = [int(x) for x in f[5].split(":")]
    rows.append(dict(scene=sid, partition=f[1], gpu=m.group(1) if m else "?", state=f[2], start=f[3], end=f[4], elapsed_s=h * 3600 + mi * 60 + s, dead=int(sid in dead),
                     attempts=int(rt[rt.sid == sid].attempt.nunique())))
d = pd.DataFrame(rows).sort_values("scene")
d.to_csv(OUT + "render_tasks_dev.tsv", sep="\t", index=False)
rt.to_csv(OUT + "render_times_dev.tsv", sep="\t", index=False, header=True)
L = ["# Render statistics of the DEV scenes (EASY-single, array mf3_scene 35788244; DEV scenes only; files render_tasks_dev.tsv, render_times_dev.tsv)", ""]
L.append(f"DEV tasks {len(d)} (one task = one scene), scenes done {int((d.dead == 0).sum())}, dead {int(d.dead.sum())}, scenes that needed a second attempt {int((d.attempts > 1).sum())} (the dead ones included). Task wall hours in all: {d.elapsed_s.sum() / 3600:.2f}. First DEV task start {d.start.min()} (cluster time), last DEV task end {d.end.max()}; span {(pd.to_datetime(d.end).max() - pd.to_datetime(d.start).min()).total_seconds() / 3600:.2f} h.")
L.append("")
L.append("| partition | GPU | tasks | scenes done | dead | median task wall (min) | mean (min) | task wall hours |"); L.append("|---|---|---|---|---|---|---|---|")
for (p, g), x in d.groupby(["partition", "gpu"]):
    L.append(f"| {p} | {g} | {len(x)} | {int((x.dead == 0).sum())} | {int(x.dead.sum())} | {x.elapsed_s.median() / 60:.1f} | {x.elapsed_s.mean() / 60:.1f} | {x.elapsed_s.sum() / 3600:.2f} |")
L.append("")
L.append("Median seconds per stage and attempt by GPU model (render_times_dev.tsv; stage rows of every attempt):"); L.append("")
st = ["gen", "T2", "T6", "qa", "variants"]
L.append("| GPU | rows (gen) | " + " | ".join(st) + " |"); L.append("|---|---|" + "---|" * len(st))
for g, x in rt.groupby("gpu"):
    L.append(f"| {g} | {int((x.stage == 'gen').sum())} | " + " | ".join(f"{x[x.stage == s].secs.median():.0f}" for s in st) + " |")
L.append("")
open(OUT + "render_summary.md", "w").write("\n".join(L) + "\n")
print("wrote", OUT, len(d), "tasks")
