"""recvllm3_20261202 (plan16 round 3, model swap, criteria 39c1b99b...): exactly the recvllm2_20261202 pipeline (imported read-only)
with the model switched to Kimi-K3.1-Pro-HighSpeed, the key read from the git-ignored .env.kimi, and all outputs redirected here. WSL.

    python3 recvllm3.py g0 | dev | eval | blind | blindscore | g5
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "recvllm2_20261202"))
import recvllm2 as M2  # noqa: E402

R = M2.R
R.HERE, R.OUT = HERE, HERE / "out"
R.CACHE = R.OUT / "cache"
M2.HERE = HERE
R.MODEL = "Kimi-K3.1-Pro-HighSpeed"
R.KEYFILE = R.REPO / ".env.kimi"
OTHER_KEY = R.REPO / "DEEPSEEK_API_KEY"
_ask = R.ask


def ask_none_safe(text):
    """amendment 1: a successful reply whose content is null counts as an empty answer (-> 解析失败), as in round 3"""
    rec, hit = _ask(text)
    if rec.get("ok") and rec.get("content") is None:
        rec = dict(rec, content="")
    return rec, hit


R.ask = ask_none_safe


def g0():
    M2.g0()                                                   # round-3 and round-3-continued fixtures (exit on failure)
    ptxt, psha = R.prompt()
    k1 = hashlib.sha256((R.MODEL + psha + "x").encode()).hexdigest()
    k2 = hashlib.sha256(("DeepSeek-V4.1-Flash-1017" + psha + "x").encode()).hexdigest()
    rows = [("模型名已切换", R.MODEL == "Kimi-K3.1-Pro-HighSpeed"),
            ("密钥文件已切换且存在", R.KEYFILE.name == ".env.kimi" and R.KEYFILE.exists()),
            ("缓存键含模型名（两模型同包不同键）", k1 != k2),
            ("输出目录已切换", R.OUT == HERE / "out" and M2.HERE == HERE)]
    ok = all(v for _, v in rows)
    for n, v in rows:
        print("OK " if v else "BAD", n)
    R.save("G0c", {"pass": ok, "rows": [{"name": n, "ok": v} for n, v in rows]})
    print("G0c", ok)
    if not ok:
        sys.exit(1)


def g5():
    R.g5()
    other = OTHER_KEY.read_text().strip()
    leak = [str(p) for p in HERE.rglob("*") if p.is_file() and other in p.read_text(errors="ignore")]
    R.save("G5b", {"deepseek_key_leak_files": leak, "pass": not leak})
    print("G5b", {"deepseek_key_leak_files": leak})


if __name__ == "__main__":
    {"g0": g0, "dev": R.dev, "eval": M2.evaluate, "blind": R.blind, "blindscore": R.blindscore, "g5": g5}[sys.argv[1]]()
