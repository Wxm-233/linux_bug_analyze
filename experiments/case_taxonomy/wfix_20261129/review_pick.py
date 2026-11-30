"""G2 抽样与取上下文（criteria 二 G2）。在 WSL 里运行：python3 review_pick.py
规则 2 翻转的全部核对，超过 30 条用种子 20261129 抽 30 条；规则 1 翻转的抽 10 条。
输出 review/pick.json（抽中的条目）和 review/context.txt（源码上下文，供人工核对）。"""
import json
import random
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINUX = Path("/root/repos/linux")
MODES = ["arm", "i386", "i386am", "arm32", "mips32", "ppc32", "rv32"]


def main():
    r1, r2 = [], []
    for m in MODES:
        p = HERE / "out" / m / "changes.json"
        for c in json.load(open(p, encoding="utf-8")):
            c["mode_build"] = m
            (r1 if c["rule"] == "规则1" else r2 if c["rule"] == "规则2" else []).append(c)
    rnd = random.Random(20261129)
    p2 = r2 if len(r2) <= 30 else rnd.sample(r2, 30)
    p1 = r1 if len(r1) <= 10 else rnd.sample(r1, 10)
    (HERE / "review").mkdir(exist_ok=True)
    json.dump({"n_rule1": len(r1), "n_rule2": len(r2), "rule2": p2, "rule1": p1}, open(HERE / "review" / "pick.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    out = []
    for tag, rows in (("规则2", p2), ("规则1", p1)):
        for i, c in enumerate(rows, 1):
            F, line = c["task"][0], c["task"][1]
            path, func = F.split(":", 1)
            src = (LINUX / path).read_text(errors="replace").splitlines() if (LINUX / path).exists() else []
            out.append(f"\n===== {tag}#{i} [{c['mode_build']}] {F}:{line} iface={c['task'][3]} {c['task'][4]} {c['old']}→{c['new']}\n  why: {c['why']}")
            lo, hi = max(0, line - 4), min(len(src), line + 2)
            out += [f"  {k + 1:5d}| {src[k]}" for k in range(lo, hi)]
            if tag == "规则2" and src:
                d = next((k for k, s in enumerate(src) if re.search(rf"\b{re.escape(func)}\s*\(", s) and not s.rstrip().endswith(";")
                          and (s.startswith("static") or (k > 0 and src[k - 1].startswith("static")))), None)
                if d is not None:
                    out.append(f"  --def {d + 1}: {src[d - 1] if not src[d].startswith('static') else ''} {src[d]}".rstrip())
                for k, s in enumerate(src):
                    if k != d and re.search(rf"\b{re.escape(func)}\s*\(", s):
                        out.append(f"  --call {k + 1}: {s.strip()}")
    (HERE / "review" / "context.txt").write_text("\n".join(out), encoding="utf-8")
    print("rule1", len(r1), "rule2", len(r2), "picked", len(p1), len(p2))


if __name__ == "__main__":
    main()
