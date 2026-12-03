import json,sys,glob,numpy as np
d=sys.argv[1]
for f in sorted(glob.glob(d+'/s*.json')):
    r=json.load(open(f))
    pi,pf=r['pose_init'],r['pose_final']
    dr=r['drift_unanchored_vs_init']
    pl=r.get('plane',{})
    def pp(k):
        x=pl.get(k,{}); return f"{x.get('offset_mm',float('nan')):+.1f}mm/{x.get('tilt_to_true_deg',float('nan')):.2f}d" if 'error' not in x else 'ERR'
    dc=lambda k,reg:r[k].get(reg,{}).get('med_abs_mm',float('nan'))
    print(r['scene'],f"t {pi['rigid_t_med']:.1f}->{pf['rigid_t_med']:.1f} r {pi['rigid_r_med']:.2f}->{pf['rigid_r_med']:.2f} up {r['up_err_init_deg']:.2f}->{r['up_err_final_deg']:.2f} scale/init {dr['scale_pct']:+.2f}% gt {r.get('drift_vs_gt_init',{}).get('scale_pct',float('nan')):+.2f}->{r.get('drift_vs_gt_final',{}).get('scale_pct',float('nan')):+.2f}% updrift {dr['up_drift_deg']:.2f} | plane init {pp('init')} rawd {pp('final_rawdepth')} rend {pp('final_rendered')} | depth all raw {dc('depth_raw','all'):.2f} rend {dc('depth_rendered','all'):.2f} food {dc('depth_raw','food'):.2f}/{dc('depth_rendered','food'):.2f} plate {dc('depth_raw','plate'):.2f}/{dc('depth_rendered','plate'):.2f} | {r['seconds']:.0f}s {r['gpu_mb']:.0f}MB")
