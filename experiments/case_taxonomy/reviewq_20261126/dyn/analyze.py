"""reviewq dyn（plan.md）：从串口日志里取 rcu_batch_start / rcu_batch_end，按 CPU 配对，按批次开始时刻算窗口，按 plan.md 的判定输出。

    python analyze.py logs/run_arm.log logs/run_x86.log  -> result.json
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINE = re.compile(r"\[(\d+)\][^\d]*\s(\d+)\.(\d{6}): rcu_batch_(start|end): \S+ (?:CBs=(\d+) bl=(\d+)|CBs-invoked=(\d+))")
RRN = 3_000_000
MARGIN = 10_000_000


def parse(path):
    txt = Path(path).read_text(encoding="utf-8", errors="replace")
    pend, batches = {}, []
    for m in LINE.finditer(txt):
        cpu, t = int(m.group(1)), int(m.group(2)) * 1_000_000_000 + int(m.group(3)) * 1000
        if m.group(4) == "start":
            pend[cpu] = (t, int(m.group(5)), int(m.group(6)))
        else:
            if cpu in pend:
                ts, qlen, bl = pend.pop(cpu)
                batches.append({"t": ts, "qlen": qlen, "bl": bl, "n": int(m.group(7))})
    return batches


def classify(b):
    x = (b["t"] + RRN) % (1 << 32)
    near = min(x, (1 << 32) - x, abs(x - (1 << 31))) < MARGIN  # 离 0（回绕）和 2^31 两个边界的距离
    return ("负" if x >= (1 << 31) else "正"), near


def summary(batches):
    s = Counter()
    for b in batches:
        w, near = classify(b)
        if near:
            s["边界附近（剔除）"] += 1
            continue
        k = ">32" if b["n"] > 32 else ("=32" if b["n"] == 32 else "<32")
        s[f"{w}窗口 {k}"] += 1
    return dict(s)


def main():
    arm, x86 = parse(sys.argv[1]), parse(sys.argv[2])
    sa, sx = summary(arm), summary(x86)
    g = lambda s, k: s.get(k, 0)
    ok = (g(sa, "正窗口 >32") == 0 and g(sa, "正窗口 =32") >= 5 and g(sa, "负窗口 >32") >= 5 and g(sx, "正窗口 >32") >= 5)
    unsup = g(sa, "正窗口 >32") > 0
    few = min(g(sa, "正窗口 =32") + g(sa, "正窗口 >32"), g(sa, "负窗口 >32") + g(sa, "负窗口 =32") + g(sa, "负窗口 <32"),
              g(sx, "正窗口 >32") + g(sx, "正窗口 =32") + g(sx, "正窗口 <32")) < 5
    verdict = "确认" if ok else ("不支持" if unsup else ("无法判定" if few else "不支持"))
    dist = lambda bs, w: Counter(min(b["n"], 1000) // 32 * 32 for b in bs if classify(b)[0] == w and not classify(b)[1])
    res = {"arm": {"batches": len(arm), "summary": sa, "n_hist_pos": dict(sorted(dist(arm, "正").items())),
                   "n_hist_neg": dict(sorted(dist(arm, "负").items()))},
           "x86": {"batches": len(x86), "summary": sx, "n_hist_pos": dict(sorted(dist(x86, "正").items())),
                   "n_hist_neg": dict(sorted(dist(x86, "负").items()))},
           "verdict": verdict}
    (HERE / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
