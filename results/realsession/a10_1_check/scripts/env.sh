# sourced by the A10.1 check scripts (track MAIN/realsession, 2026-12-06)
M=/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes          # MAIN's worktree (object store holds branch par-tracks; read with git show / git archive only)
R=/home/nate/data/foodseg_main/par_rerun_a10_1                          # scratch: the clean extraction, the inputs, every run
CP=$R/tool_7ecf718a                                                     # git archive of the tool commit, extracted into an empty folder
CK=$M/results/realsession/a10_1_check                                   # the record that is committed
PY=/home/nate/venvs/foodseg-cls/bin/python
TOOLC=7ecf718a6a2963ec3c8a4d2814bec86fbedfa747
FREEZEC=c0c9754d0bbbba63eee680f52e3b3df6e7d42d12
REHC=17fcdfc35f98a2fdd0fb81c346a4a65da260ab99
OLDC=aa1dc2fef3037a150333ec52c7df287efb10cc93
REGC=31ca4046c1b558260f09d13fb9161bc67f163898
NOTE=/home/nate/data/foodseg_par/coord/kcal_session_note_A10_1.md
