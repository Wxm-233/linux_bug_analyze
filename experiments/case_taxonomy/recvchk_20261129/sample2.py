"""amendment 2 (4): per-check samples on df, seed 20261129, 30 each (all if fewer)."""
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
cands = json.load(open(HERE / "out" / "df" / "cands.json", encoding="utf-8"))
for chk in ("A", "B2"):
    idx = [i for i, c in enumerate(cands) if c["check"] == chk]
    pick = idx if len(idx) <= 30 else random.Random(20261129).sample(idx, 30)
    rows = [dict(cands[i], no=n, idx=i) for n, i in enumerate(pick, 1)]
    json.dump(rows, open(HERE / f"sample_{chk}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("=====", chk, len(idx), "->", len(rows))
    for r in rows:
        q = r["req"]
        print(r["no"], f'{r["file"]}:{r["line"]}', r["func"], "->", r["callee"], "|", r.get("arg", ""), r.get("why") or r.get("preds"),
              "|", q.get("holder"), (q.get("cond") or "")[:50], q.get("req_line", ""))
