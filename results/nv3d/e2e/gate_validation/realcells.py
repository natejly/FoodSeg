import json
T = "/Users/natejly/.claude/jobs/d83f7522/tmp/gate/real/"
GT = (90.5, 252.0)
for s in ("20261017_212836_scan", "20261017_213105_scan"):
    print(s)
    for lab, suf in (("OFF+0.7", "off"), ("OFF+0", "off0"), ("GATED+0.7", "on07"), ("GATED+0", "on")):
        r = json.load(open(f"{T}{s}_{suf}.json"))
        r = r.get("result", r)
        v = sorted(i["volume_ml"] for i in r["items"])
        e = [100 * (a - g) / g for a, g in zip(v, GT)]
        pc = r["support"].get("pose_correct", {})
        print(f"  {lab:10s} kiwi {v[0]:6.1f} ({e[0]:+.1f}%) sweet potato {v[1]:6.1f} ({e[1]:+.1f}%) mean abs err {sum(abs(x) for x in e)/2:.1f}%  mode {pc.get('mode')} matches {pc.get('n_matches')}")
