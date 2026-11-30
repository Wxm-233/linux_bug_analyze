"""which fields differ between the df rerun (anyver) and the original task4 outputs"""
import gzip
import json
from collections import Counter

for b in ("riscv",):
    x = json.load(gzip.open(f"/root/work/anyver/df2908090cda/rec_{b}.json.gz", "rt"))
    y = json.load(gzip.open(f"/root/work/task4/rec_{b}.json.gz", "rt"))
    diffkeys, ex, nd = Counter(), [], 0
    for a, c in zip(x, y):
        if a != c:
            nd += 1
            for k in set(a) | set(c):
                if a.get(k) != c.get(k):
                    diffkeys[k] += 1
                    if len(ex) < 3:
                        ex.append((k, str(a.get(k))[:300], str(c.get(k))[:300]))
    print(b, "differing records", nd, "keys", diffkeys.most_common(8))
    for e in ex:
        print("  example", e)
t = json.load(open("out/df2908090cda/out/table.json"))
r = json.load(open("../task4_20261125/out/table.json"))
print("table", len(t["rows"]), len(r["rows"]), "rev", t.get("rev") == r.get("rev"))
dk, ex = Counter(), []
for a, c in zip(t["rows"], r["rows"]):
    for k in set(a) | set(c):
        if a.get(k) != c.get(k):
            dk[k] += 1
            if len(ex) < 3:
                ex.append((k, str(a.get(k))[:300], str(c.get(k))[:300]))
print("table row diff keys", dk.most_common(8))
for e in ex:
    print("  example", e)
