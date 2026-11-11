import json, numpy as np
R = {"212836": json.load(open('/tmp/mev/r212836.json')), "213105": json.load(open('/tmp/mev/r213105.json'))}
vs = ["default", "slocal", "slocal_const", "halo", "halo_slocal", "sil", "all"]
for pose in ("raw", "ref"):
    print("==", pose)
    for v in vs:
        row, errs = [], []
        for sc, r in R.items():
            it = r.get(f"{pose}_{v}", {}).get("items")
            if not it: row.append("-"); continue
            for nm in ("kiwi", "sweet potato"):
                x = it[nm]; errs.append(x["err_pct"])
                row.append(f"{nm[:2]} {x['vol']:.1f} {x['err_pct']:+.1f}%" + (f" dz{x['support'].get('dz_mm', 0):.1f}[{x['support'].get('status','')[:12]}]" if x['support'] else ""))
        print(f"{v:13s}", " | ".join(row), "| medAPE %.1f" % np.median(np.abs(errs)) if errs else "")
