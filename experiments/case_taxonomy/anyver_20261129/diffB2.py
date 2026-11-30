"""content comparison for segment B: records as multisets; tables without the order-dependent evidence samples"""
import gzip
import json
from collections import Counter

W, R = "/root/work/anyver/df2908090cda", "/root/work/task4"
res = {"records": {}}


def canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False)


allnew = {}
for b in ("riscv", "arm64", "x86_64", "arm", "powerpc"):
    x = json.load(gzip.open(f"{W}/rec_{b}.json.gz", "rt"))
    y = json.load(gzip.open(f"{R}/rec_{b}.json.gz", "rt"))
    cx, cy = Counter(map(canon, x)), Counter(map(canon, y))
    res["records"][b] = {"n": [len(x), len(y)], "same_multiset": cx == cy, "only_new": sum((cx - cy).values()),
                         "only_old": sum((cy - cx).values())}
    allnew[b] = set(cx)
    print(b, res["records"][b], flush=True)


def strip(rows, keys=("evidence",)):
    return [{k: v for k, v in r.items() if k not in keys} for r in rows]


for name, a, b in (("t3/out/cands.json", "out/df2908090cda/t3/out/cands.json", "../task4_20261125/t3/out/cands.json"),
                   ("out/table.json", "out/df2908090cda/out/table.json", "../task4_20261125/out/table.json")):
    x, y = json.load(open(a)), json.load(open(b))
    xr, yr = (x["rows"], y["rows"]) if isinstance(x, dict) else (x, y)
    diffk = Counter(k for p, q in zip(xr, yr) for k in set(p) | set(q) if p.get(k) != q.get(k))
    res[name] = {"n": [len(xr), len(yr)], "identical": x == y, "same_without_evidence": strip(xr) == strip(yr),
                 "diff_keys": dict(diffk)}
    print(name, res[name], flush=True)
json.dump(res, open("out/df2908090cda/cmpB_content.json", "w"), indent=1)
