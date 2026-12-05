import json
import sys

a = json.load(open(sys.argv[1]))
b = json.load(open(sys.argv[2]))
same_rec = a["records"] == b["records"]
same_sum = a["summary"] == b["summary"]
print("records equal:", same_rec, len(a["records"]), len(b["records"]), "| summary equal:", same_sum)
if not same_rec:
    n = 0
    for ra, rb in zip(a["records"], b["records"]):
        if ra != rb:
            n += 1
            if n <= 5:
                print("first diffs:", ra["quantity_id"], ra.get("value"), rb.get("value"))
    print("records that differ:", n)
ma, mb = a["meta"], b["meta"]
print("meta keys that differ:", sorted(k for k in set(ma) | set(mb) if ma.get(k) != mb.get(k)))
