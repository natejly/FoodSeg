"""Pose-error summary of drift_feature_synth meta. Usage: drift_feature_report.py LABEL=rows_glob [...]  (mean over frames, median over scenes; D / PC / FC)"""
import glob, json, sys
import numpy as np
for a in sys.argv[1:]:
    lab, g = a.split("=", 1); M = {}
    for p in sorted(glob.glob(g)):
        M.update(json.load(open(p))["meta"])
    ms = list(M.values())
    f = lambda e, k: np.median([np.mean(m[e][k]) for m in ms])
    fi = lambda k: np.median([m["finfo"][k] for m in ms if k in m["finfo"]] or [np.nan])
    print(f"{lab}: n={len(ms)} | raw t mm D/PC/FC {f('err_D','raw_t_mm'):.1f}/{f('err_PC','raw_t_mm'):.1f}/{f('err','raw_t_mm'):.1f} | raw r deg {f('err_D','raw_r_deg'):.2f}/{f('err_PC','raw_r_deg'):.2f}/{f('err','raw_r_deg'):.2f} | "
          f"aligned t mm {f('err_D','al_t_mm'):.2f}/{f('err_PC','al_t_mm'):.2f}/{f('err','al_t_mm'):.2f} | aligned r deg {f('err_D','al_r_deg'):.2f}/{f('err_PC','al_r_deg'):.2f}/{f('err','al_r_deg'):.2f} | "
          f"better-than-PC scenes (al_t) {sum(np.mean(m['err']['al_t_mm']) < np.mean(m['err_PC']['al_t_mm']) for m in ms)}/{len(ms)} | matches med {fi('n_matches'):.0f} rms mm {fi('rms0_mm'):.1f}->{fi('rms1_mm'):.1f} | s {fi('feat_secs'):.0f}")
