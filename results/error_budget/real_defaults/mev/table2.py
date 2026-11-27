import json, glob, numpy as np
GT = {"kiwi": 90.5, "sweet potato": 252.0}
R = {"212836": json.load(open('/tmp/mev/r212836.json')), "213105": json.load(open('/tmp/mev/r213105.json'))}
print("repeat means (mean of the 2 scans per item) and APE of those, refined poses")
for v in ["default", "slocal", "slocal_const", "halo", "halo_slocal", "sil", "all"]:
    for pose in ("raw", "ref"):
        out = []
        for nm in GT:
            vals = [R[s][f"{pose}_{v}"]["items"][nm]["vol"] for s in R]
            m = np.mean(vals)
            out.append(f"{nm[:2]} {m:.1f} ({100*(m/GT[nm]-1):+.1f}%, scan diff {abs(vals[0]-vals[1]):.1f})")
        print(f"{pose} {v:13s}", " | ".join(out))
print("\nperturbation (ref poses), signed % per item [ki212836, sp212836, sp213105, ki213105], medAPE")
specs = {1: "dil-8", 2: "dil-3", 3: "dil+3", 4: "dil+8", 5: "noise2"}
for i, nm in specs.items():
    for v in ("default", "slocal", "all"):
        errs = []
        for sc, scn in (("20261017_212836_scan", ("kiwi", "sweet potato")), ("20261017_213105_scan", ("sweet potato", "kiwi"))):
            try:
                r = json.load(open(f'/tmp/mev/pert_{sc}_{i}.json'))[f"ref_{v}"]["items"]
                errs += [r[n]["err_pct"] for n in scn]
            except Exception:
                errs += [float('nan')] * 2
        print(f"{nm:7s} {v:8s}", " ".join(f"{e:+6.1f}" for e in errs), " medAPE %.1f" % np.nanmedian(np.abs(errs)))
