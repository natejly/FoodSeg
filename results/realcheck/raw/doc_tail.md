
Reading the trajectories (N = 3 scans): the plate scan is one full orbit (376 deg, no gap above 5 deg) at 21-30 cm and 51-86 deg elevation; the towel scan covers only 213 deg with a 147 deg azimuth hole, at 36-43 cm (further than the 25-35 cm of `docs/collection_protocol.md`) and 64-82 deg elevation (almost overhead; the protocol asks for a circle at about 45 deg plus a top-down pass); neither scan reached 45 deg elevation. The 20261002 scan has the lowest elevation (35-74 deg) and the largest steps (1.5 deg median). Median speed 0.05-0.06 m/s, peak 0.17 (plate) and 0.39 m/s (towel; the runaway rule of `arkit_runaway` is 0.6 m/s). All 292 + 207 frames have tracking state `normal` for ARKit.

## 2. Adopted pipeline on the usable scans (step 2)

Setup (`eval.realcheck_run`, 34 base runs, N = 2 scans): `run_meal` with the shipped defaults (carve stack, pose refinement ON with `use_masks`, support-local ON, `dish_surface=flat`, merge by name), the stored SAM 3 masks of the original real run with oracle names (kiwi, sweet potato; ids mapped from the stored results and checked on `viz/summary.png`), no VLM, learned correction run in the same call (checkpoint `stack_sam_v2.pkl`; `volume_pipeline_ml` = OFF, `volume_ml` = ON). Subsets: n = 12, 24, 48, 96 evenly spaced frames, 4 grid phases each (phase p shifts the grid by p/4 of a step), and all frames (1 run). The shipped pose refinement was accepted by its own self-check in all 34 runs. Nothing in `pipeline/foodscan` was edited; the learned correction applied in every run, which requires the run_meal fingerprint to match the checkpoint.

### 2.1 Weighed items, all frames (T2)

