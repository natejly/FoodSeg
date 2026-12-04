# Rehearsal 1 (code 0df3962d, frozen pipeline only, both scans as guided repeats 1 and 2)

First end-to-end run of the one command on the cluster: jobs 35732434-35732445, session `sample_session` (the two real scans of docs/REAL_CHECK.md as a one-plate SAMPLE session), caps R00 / R01, arm FROZEN1 only, both stage orders.
Result: the frozen pipeline in the automatic order reproduces `results/frozen/real/real_table.md` to the last digit (`reproduce.md`, 4 of 4, max |d volume| 0.000000 mL); in the masks-first order the volumes differ from
`results/famm/real` by 0.004-0.19 mL (0.07 %), explained in `docs/REAL_SESSION_RUN.md` section 7 (SAM 3 on another GPU type). The `shipped` rows of `reproduce.md` FAIL because rehearsal 1 ran no shipped arm;
`results/realready/rehearsal2/` is the run of the final design. Contents: stage times and accounting of the chain, the run JSONs of both orders, the plan.
