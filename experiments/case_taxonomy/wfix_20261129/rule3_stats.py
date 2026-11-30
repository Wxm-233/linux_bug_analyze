"""规则 3 的事后统计（criteria 一 规则 3：“另外统计因此没有证的有多少”）。WSL：python3 rule3_stats.py
扫描时计数器在多进程的子进程里累加，主进程的 wfix_stats.json 是空的，所以按文本事后补：
对 7 种构建里仍是“候选”的任务，看被截断的值是不是所在函数的形参；是的话，按函数是否 static、
在本单元源文件里是否以非调用形式出现（取地址），归到 rule 3 的哪一类。这是文本近似，结果里写明。"""
import gzip
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINUX = Path("/root/repos/linux")
MODES = ["arm", "i386", "i386am", "arm32", "mips32", "ppc32", "rv32"]


def func_def(src, func):
    """返回 (定义起始行下标, 签名文本)；签名到第一个 '{' 为止。"""
    for k, s in enumerate(src):
        if re.search(rf"\b{re.escape(func)}\s*\(", s) and not s.lstrip().startswith(("*", "//", "#")):
            sig = " ".join(src[max(0, k - 1):k + 8])
            sig = sig[:sig.find("{")] if "{" in sig else ""
            if sig and not sig.rstrip().endswith(";") and ";" not in sig.split(func, 1)[1]:
                return k, sig
    return None, None


def main():
    rows, cnt = [], Counter()
    for m in MODES:
        for t in json.load(gzip.open(HERE / "out" / m / "tasks.json.gz", "rt", encoding="utf-8")):
            if t["verdict"] != "候选":
                continue
            path, func = t["F"].split(":", 1)
            st = (t.get("narrow") or {}).get("src_text", "")
            f = LINUX / path
            src = f.read_text(errors="replace").splitlines() if f.exists() else []
            k, sig = func_def(src, func)
            r = {"mode": m, "F": t["F"], "line": t["line"], "iface": t["iface"], "src_text": st}
            if sig is None:
                r["cls"] = "找不到定义"
            elif not re.fullmatch(r"[A-Za-z_]\w*", st or "") or not re.search(rf"\b{re.escape(st)}\s*[,)]", sig.split(func, 1)[1]):
                r["cls"] = "不是形参（规则 2 不适用）"
            elif not re.search(r"\bstatic\b", sig.split(func, 1)[0]):
                r["cls"] = "规则 3：非 static"
            else:
                unit = LINUX / t.get("unit", path)
                text = unit.read_text(errors="replace") if unit.exists() else ""
                if path != t.get("unit"):
                    text += "\n" + "\n".join(src)
                uses = [mm for mm in re.finditer(rf"\b{re.escape(func)}\b(?!\s*\()", text)]
                r["cls"] = "规则 3：取了地址" if uses else "static 未被取地址（调用方没证出来或没有调用方）"
            cnt[r["cls"]] += 1
            rows.append(r)
    out = {"note": "文本近似：扫描时子进程计数没有汇总，事后按源码文本归类", "by_class": dict(cnt), "rows": rows}
    json.dump(out, open(HERE / "out" / "rule3_stats.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(dict(cnt), ensure_ascii=False))


if __name__ == "__main__":
    main()
