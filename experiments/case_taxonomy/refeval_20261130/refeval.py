"""refeval_20261130: supply check for reference evaluation of pure numeric arch hooks (criteria def98800...).
For each of the 21 df header variants of EC (/root/work/ecver/df2908090cda/cfg_*), with the variant's real compile command
(mm/.memory.o.cmd), and each interface of four families: which definition is used (arch / generic), whether -O2 folds the
result to a constant on each input, the preview comparison with an independent reference (documented definitions computed
in Python, KUnit expectation tables), and public use points from the df boundary records. No candidates. WSL.

    python3 refeval.py g0 | supply | g2
"""
import gzip
import json
import re
import shlex
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
VER = Path("/root/work/ecver/df2908090cda")
KSRC = Path("/root/repos/linux")
WORK = Path("/root/work/refeval")
DF = "df2908090cda368b01ff43709f51890076c56157"
REC = Path("/root/work/task4")
BUILDS5 = ("riscv", "arm64", "x86_64", "arm", "powerpc")
OUT = HERE / "out"


# ------------------------------------------------------------------ compile command of a variant
def cmd_of(cfg):
    line = (cfg / "mm" / ".memory.o.cmd").read_text().split("\n")[0]
    args = shlex.split(line.split(":=", 1)[1])
    if ";" in args:                                       # amendment 1.1: objtool chained after ';'
        args = args[:args.index(";")]
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
            continue
        if a == "-o":
            skip = True
            continue
        if a == "-c" or a.startswith("-Wp,-MMD") or a.endswith("mm/memory.c") or re.match(r"^-O[0-3s]$", a):
            continue
        out.append(a)
    return out


def configs():
    return sorted(p for p in VER.glob("cfg_*") if (p / "mm" / ".memory.o.cmd").exists())


def run_cc(cfg, src, extra, name):
    WORK.mkdir(parents=True, exist_ok=True)
    p = WORK / f"{cfg.name}_{name}.c"
    p.write_text(src)
    r = subprocess.run(cmd_of(cfg) + extra + ["-w", str(p)], cwd=cfg, capture_output=True, text=True, errors="replace")
    return r


def folded(ir, names):
    """single-constant return per function (as swapsym.clang_consts); None = not folded"""
    out = {}
    for nm in names:
        m = re.search(r"define [^\n]*@" + re.escape(nm) + r"\(\)[^\n]*\{\n(.*?)\n\}", ir, re.S)
        if not m:
            out[nm] = None
            continue
        body = [ln for ln in m.group(1).strip().splitlines() if ln.strip() and not ln.strip().startswith(
            (";", "#dbg_", "call void @llvm.dbg", "call void @_mcount", "call void @__fentry__", "call void @__sanitizer_cov"))]
        rm = re.fullmatch(r"\s*ret i(\d+) (-?\d+|true|false)(, !dbg !\d+)?", body[-1]) if len(body) == 1 else None
        if rm:
            v = {"true": 1, "false": 0}.get(rm.group(2))
            v = int(rm.group(2)) if v is None else v
            out[nm] = v & ((1 << int(rm.group(1))) - 1)
        else:
            out[nm] = None
    return out


def ir_info(ir):
    m = re.search(r'target datalayout = "([^"]+)"', ir)
    dl = m.group(1) if m else ""
    return {"big_endian": dl.startswith("E"), "ptr64": bool(re.search(r"p(?:\d*)?:64", dl)) or "-p:64" in dl}


# ------------------------------------------------------------------ binding: where is the used definition written
def bind(cfg, header_lines, name):
    src = "\n".join(header_lines) + f"\nvoid __refeval_use(void);\n"
    r = run_cc(cfg, src, ["-E", "-dD"], f"pp_{re.sub(r'[^A-Za-z0-9_]', '_', name)}")
    if r.returncode:
        return {"bind": "未绑定", "why": "预处理失败：" + r.stderr.strip()[-200:]}
    cur, macro, func = None, None, None
    lines = r.stdout.split("\n")
    pat_def = re.compile(r"#define\s+" + re.escape(name) + r"\(")
    pat_fn = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"\s*\(")
    for i, ln in enumerate(lines):
        mm = re.match(r'# \d+ "([^"]+)"', ln)
        if mm:
            cur = mm.group(1)
            continue
        if pat_def.match(ln):
            macro = (cur, ln[:300], ln)
        elif pat_fn.search(ln) and not ln.lstrip().startswith("#"):
            chunk = " ".join(lines[max(0, i - 2):i + 4])
            head = chunk[:chunk.find(name)]
            rest = chunk[chunk.find(name):]
            if re.search(r"\b(static|inline|__always_inline)\b", head + ln) and "{" in rest and (";" not in rest.split("{")[0]):
                func = (cur, ln.strip()[:300], body_from(lines, i))
    use = macro or func
    if not use:
        return {"bind": "未绑定", "why": "预处理结果里找不到定义"}
    f = use[0] or ""
    rel = re.sub(r"^.*?/src/", "", f)
    kind = "架构" if rel.startswith("arch/") else ("通用" if rel.startswith(("include/", "lib/")) else "其他")
    body = use[2]                                         # amendment 1.2: the whole definition, not its first line
    return {"bind": kind, "file": rel, "form": "宏" if use is macro else "函数", "text": use[1],
            "cbp": "__builtin_constant_p" in body, "asm": bool(re.search(r"\b(asm|__asm__|asm_inline)\b", body)),
            "body_len": len(body)}


def body_from(lines, i):
    """function definition starting at line i: text until the braces balance (preprocessor line markers skipped)"""
    out, depth, seen = [], 0, False
    for ln in lines[i:i + 400]:
        if re.match(r'# \d+ "', ln):
            continue
        out.append(ln)
        depth += ln.count("{") - ln.count("}")
        seen = seen or "{" in ln
        if seen and depth <= 0:
            break
    return "\n".join(out)


# ------------------------------------------------------------------ references (criteria 一)
M32, M64 = (1 << 32) - 1, (1 << 64) - 1
IN32 = [0, 1, 2, 3, 5, 0x10, 0x80, 0x100, 0x7fff, 0x8000, 0xffff, 0x10000, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff]
IN64X = [1 << 32, 1 << 63, M64]


def r_ffs(x):
    x &= M32
    return 0 if x == 0 else (x & -x).bit_length()


def r_fls(x):
    return (x & M32).bit_length()


def r_ffs_ul(x):
    return None if x == 0 else (x & -x).bit_length() - 1


def r_fls_ul(x):
    return None if x == 0 else x.bit_length() - 1


def r_csum_fold(s):
    t = (s & 0xffff) + (s >> 16)
    t = (t & 0xffff) + (t >> 16)
    return (~t) & 0xffff


def r_tcpudp(sa, da, ln, pr, sm, be):
    s = sm + sa + da + ((pr + ln) if be else ((pr + ln) << 8))
    s = (s & M32) + (s >> 32)
    s = (s & M32) + (s >> 32)
    return r_csum_fold(s & M32)


TCP = [(0x0100007f, 0x0200007f, 40, 6, 0), (0xc0a80001, 0xc0a800fe, 1500, 17, 0x12345678),
       (0xffffffff, 0xffffffff, 0xffff, 255, 0xffffffff), (0, 0, 0, 0, 0)]


def kunit_div():
    t = (KSRC / "lib/math/test_div64.c").read_text()
    divd = [int(x, 16) for x in re.findall(r"0x[0-9a-f]{16}", t.split("test_div64_dividends[] = {")[1].split("};")[0])]
    dvs = {k: int(v, 16) for k, v in re.findall(r"#define (TEST_DIV64_DIVISOR_\w) (0x[0-9a-f]+)", t)}
    divs = [dvs[n] for n in re.findall(r"(TEST_DIV64_DIVISOR_\w)", t.split("test_div64_divisors[] = {")[1].split("};")[0])]
    res = re.findall(r"\{ (0x[0-9a-f]+), (0x[0-9a-f]+) \}", t.split("test_div64_results")[1].split("};")[0])
    res = [(int(q, 16), int(r, 16)) for q, r in res]
    assert len(res) == len(divd) * len(divs), (len(res), len(divd), len(divs))
    out = []
    for i, n in enumerate(divd):
        for j, d in enumerate(divs):
            q, r = res[i * len(divs) + j]
            out.append((n, d, q, r, (q, r) == (n // d, n % d)))
    return out


def kunit_order():
    t = (KSRC / "lib/tests/bitops_kunit.c").read_text()
    body = t.split("order_test_cases[] = {")[1].split("};")[0]
    return [(int(a, 0), int(b, 0)) for a, b in re.findall(r'\{\s*"[^"]*",\s*(0x[0-9a-fA-F]+|\d+)\s*,\s*(\d+)\s*\}', body)]


def r_order(c):
    o = r_fls(c) - 1
    if c & (c - 1):
        o += 1
    return o


# ------------------------------------------------------------------ probes per family
def probes(fam, w64, be):
    """-> header lines, list of (iface, func_name, c_expr, reference value or None for undefined)"""
    P = []
    lw = 64 if w64 else 32
    ML = (1 << lw) - 1
    inul = IN32 + (IN64X if w64 else [])
    if fam == "F1":
        hdr = ["#include <linux/types.h>", "#include <linux/bitops.h>", "#include <linux/log2.h>"]
        for i, x in enumerate(IN32):
            P.append(("ffs", f"p_ffs_{i}", f"ffs((int){x:#x}U)", r_ffs(x)))
            P.append(("fls", f"p_fls_{i}", f"fls({x:#x}U)", r_fls(x)))
        for i, x in enumerate(inul):
            x &= ML
            P.append(("__ffs", f"p___ffs_{i}", f"__ffs({x:#x}UL)", r_ffs_ul(x)))
            P.append(("__fls", f"p___fls_{i}", f"__fls({x:#x}UL)", r_fls_ul(x)))
            P.append(("ffz", f"p_ffz_{i}", f"ffz({x:#x}UL)", r_ffs_ul((~x) & ML)))
        for i, x in enumerate(IN32 + IN64X):
            P.append(("fls64", f"p_fls64_{i}", f"fls64({x:#x}ULL)", x.bit_length()))
        for i, (c, e) in enumerate(kunit_order()):
            if c:
                P.append(("get_count_order", f"p_order_{i}", f"get_count_order({c:#x}U)", e))
        return hdr, P
    if fam == "F2":
        hdr = ["#include <linux/types.h>", "#include <linux/bitops.h>"]
        for n in (8, 16, 32, 64):
            for i, x in enumerate(IN32 + IN64X):
                x &= (1 << n) - 1
                P.append((f"hweight{n}", f"p_hw{n}_{i}", f"__arch_hweight{n}({x:#x}ULL)", bin(x).count("1")))
        return hdr, P
    if fam == "F3":
        hdr = ["#include <linux/types.h>", "#include <linux/in6.h>", "#include <asm/checksum.h>"]
        for i, x in enumerate(IN32):
            P.append(("csum_fold", f"p_fold_{i}", f"(__force u16)csum_fold((__force __wsum){x:#x}U)", r_csum_fold(x)))
        for i, (sa, da, ln, pr, sm) in enumerate(TCP):
            P.append(("csum_tcpudp_magic", f"p_tcp_{i}",
                      f"(__force u16)csum_tcpudp_magic((__force __be32){sa:#x}U, (__force __be32){da:#x}U, {ln}U, {pr}, (__force __wsum){sm:#x}U)",
                      r_tcpudp(sa, da, ln, pr, sm, be)))
        return hdr, P
    if fam == "F4":
        hdr = ["#include <linux/types.h>", "#include <asm/div64.h>"]
        for i, (n, d, q, r, ok) in enumerate(kunit_div()):
            P.append(("do_div", f"p_divq_{i}", f"({{ u64 __n = {n:#x}ULL; do_div(__n, {d:#x}U); __n; }})", q))
            P.append(("do_div", f"p_divr_{i}", f"({{ u64 __n = {n:#x}ULL; (u64)do_div(__n, {d:#x}U); }})", r))
        return hdr, P
    raise KeyError(fam)


FAMS = {"F1": ["ffs", "fls", "__ffs", "__fls", "ffz", "fls64", "get_count_order"],
        "F2": ["hweight8", "hweight16", "hweight32", "hweight64"],
        "F3": ["csum_fold", "csum_tcpudp_magic"], "F4": ["do_div"]}
BIND_NAME = {"hweight8": "__arch_hweight8", "hweight16": "__arch_hweight16", "hweight32": "__arch_hweight32",
             "hweight64": "__arch_hweight64"}


def eval_cfg(cfg):
    res = {"cfg": cfg.name[4:]}
    r = run_cc(cfg, "int __refeval_probe(void){return 0;}\n", ["-O2", "-S", "-emit-llvm", "-o", "-"], "info")
    if r.returncode:
        return dict(res, error=r.stderr[-300:])
    info = ir_info(r.stdout)
    w64 = "x86_64" in cfg.name or any(k in cfg.name for k in ("arm64", "riscv64", "ppc64", "s390", "loongarch", "mips64"))
    info["long64"] = w64
    res["info"] = info
    res["fams"] = {}
    for fam in FAMS:
        hdr, P = probes(fam, w64, info["big_endian"])
        src = "\n".join(hdr) + "\n" + "\n".join(f"unsigned long long {fn}(void) {{ return (unsigned long long)({ex}); }}"
                                                for _, fn, ex, ref in P if ref is not None)
        rr = run_cc(cfg, src, ["-O2", "-S", "-emit-llvm", "-o", "-"], f"ir_{fam}")
        fr = {"compiled": rr.returncode == 0}
        vals = folded(rr.stdout, [fn for _, fn, _, ref in P if ref is not None]) if rr.returncode == 0 else {}
        if rr.returncode:
            fr["error"] = rr.stderr.strip()[-400:]
        per = {}
        for iface in FAMS[fam]:
            items = [(fn, ref) for i2, fn, _, ref in P if i2 == iface]
            dom = [(fn, ref) for fn, ref in items if ref is not None]
            got = {fn: vals.get(fn) for fn, _ in dom}
            n_fold = sum(1 for v in got.values() if v is not None)
            mask = (1 << 16) - 1 if fam == "F3" else ((1 << 32) - 1 if fam == "F4" and False else None)
            diffs = []
            for fn, ref in dom:
                v = got[fn]
                if v is None:
                    continue
                vv = v & mask if mask else v
                if vv != ref:
                    diffs.append({"probe": fn, "expr": next(ex for _, f2, ex, _ in P if f2 == fn), "got": vv, "ref": ref})
            b = bind(cfg, hdr, BIND_NAME.get(iface, iface))
            per[iface] = {"bind": b, "domain": len(dom), "undefined_excluded": len(items) - len(dom), "folded": n_fold,
                          "diffs": diffs[:20], "n_diffs": len(diffs)}
        fr["ifaces"] = per
        res["fams"][fam] = fr
    return res


# ------------------------------------------------------------------ public use points (df boundary records)
def uses():
    cnt = defaultdict(Counter)
    ex = defaultdict(list)
    names = set(sum(FAMS.values(), [])) | set(BIND_NAME.values())
    for b in BUILDS5:
        for r in json.load(gzip.open(REC / f"rec_{b}.json.gz", "rt")):
            nm = r.get("iface")
            if nm in names:
                cnt[nm][b] += 1
                if len(ex[nm]) < 5:
                    ex[nm].append(f"{b} {r['F']['file']}:{r['line']} {r['F']['name']}")
    return {n: {"by_build": dict(cnt[n]), "total": sum(cnt[n].values()), "examples": ex[n]} for n in sorted(names)}


# ------------------------------------------------------------------ G0
def g0():
    cfgs = {c.name[4:]: c for c in configs()}
    rows = []
    c = cfgs["x86_64"]
    r = run_cc(c, "unsigned long long a(void){return 6*7;}\nextern unsigned long ext(void);\nunsigned long long b(void){return ext();}\n",
               ["-O2", "-S", "-emit-llvm", "-o", "-"], "g0a")
    v = folded(r.stdout, ["a", "b"])
    rows.append(("1 普通 C 函数折叠成常数", v.get("a") == 42, v.get("a")))
    rows.append(("2 外部函数记看不到", v.get("b") is None, v.get("b")))
    src = "#include <linux/types.h>\n#include <linux/compiler.h>\n#include <asm-generic/bitops/fls.h>\n" + "\n".join(
        f"unsigned long long g{i}(void){{return fls({x:#x}U);}}" for i, x in enumerate(IN32))
    r = run_cc(cfgs["riscv64"], src, ["-O2", "-S", "-emit-llvm", "-o", "-"], "g0c")
    v = folded(r.stdout, [f"g{i}" for i in range(len(IN32))])
    ok = r.returncode == 0 and all(v[f"g{i}"] == r_fls(x) for i, x in enumerate(IN32))
    rows.append(("3 通用 fls 与 Python 参照全部一致（riscv64 配置）", ok, {"rc": r.returncode, "err": r.stderr[-200:], "v": list(v.values())[:6]}))
    kd = kunit_div()
    ko = kunit_order()
    rows.append(("3b KUnit 除法表与 Python 整除一致、get_count_order 表与 fls 推导一致",
                 len(kd) == 144 and len(ko) == 7 and all(x[4] for x in kd) and all(r_order(cn) == e for cn, e in ko if cn),
                 {"div": len(kd), "order": len(ko)}))
    src = "#include <linux/types.h>\n#include <linux/bitops.h>\n#undef fls\n#define fls(x) 0\n" + "\n".join(
        f"unsigned long long h{i}(void){{return fls({x:#x}U);}}" for i, x in enumerate(IN32))
    r = run_cc(c, src, ["-O2", "-S", "-emit-llvm", "-o", "-"], "g0d")
    v = folded(r.stdout, [f"h{i}" for i in range(len(IN32))])
    nd = sum(1 for i, x in enumerate(IN32) if v[f"h{i}"] is not None and v[f"h{i}"] != r_fls(x))
    rows.append(("4 故意写错的 fls 被比出不同", nd == len(IN32) - 1, nd))
    hdr, P = probes("F1", True, False)
    und = [p for p in P if p[3] is None]
    rows.append(("5 未定义输入不进比较（__ffs(0)、__fls(0)、ffz(~0UL)）", len(und) == 3 and all(p[0] in ("__ffs", "__fls", "ffz") for p in und),
                 [p[2] for p in und]))
    b1 = bind(cfgs["x86_64"], hdr, "fls")
    b2 = bind(cfgs["arm64"], hdr, "fls")
    rows.append(("6 绑定区分架构定义和通用实现（x86_64 fls 在 arch/x86，arm64 fls 在通用头文件）",
                 b1.get("bind") == "架构" and b2.get("bind") == "通用", {"x86_64": b1.get("file"), "arm64": b2.get("file")}))
    okall = all(x[1] for x in rows)
    for x in rows:
        print("OK " if x[1] else "BAD", x[0], json.dumps(x[2], ensure_ascii=False, default=str)[:300])
    save("G0", {"pass": okall, "rows": [{"name": x[0], "ok": x[1], "got": x[2]} for x in rows]})
    print("G0", okall)


# ------------------------------------------------------------------ supply + G1
def supply():
    t0 = time.time()
    OUT.mkdir(exist_ok=True)
    per_cfg = [eval_cfg(c) for c in configs()]
    U = uses()
    summary = {}
    for fam, ifs in FAMS.items():
        for iface in ifs:
            arch_cfgs, fold_ok, fold_strict, diffs = [], [], [], []
            for pc in per_cfg:
                x = pc.get("fams", {}).get(fam, {}).get("ifaces", {}).get(iface)
                if not x:
                    continue
                if x["bind"].get("bind") == "架构":
                    arch_cfgs.append(pc["cfg"])
                    if x["domain"] and x["folded"] * 2 >= x["domain"]:
                        fold_ok.append(pc["cfg"])
                        if not x["bind"].get("cbp"):
                            fold_strict.append(pc["cfg"])
                if x["n_diffs"]:
                    diffs.append({"cfg": pc["cfg"], "bind": x["bind"].get("bind"), "file": x["bind"].get("file"),
                                  "n": x["n_diffs"], "first": x["diffs"][:3]})
            u = U.get(BIND_NAME.get(iface, iface), {"total": 0})
            u2 = U.get(iface, {"total": 0}) if iface in BIND_NAME else {"total": 0}
            summary[iface] = {"family": fam, "arch_def_cfgs": arch_cfgs, "arch_def_and_foldable": fold_ok,
                              "bindable": len(fold_ok) >= 2, "foldable_no_cbp": fold_strict, "bindable_strict": len(fold_strict) >= 2,
                              "public_uses": u.get("total", 0) + u2.get("total", 0),
                              "use_examples": (u.get("examples") or []) + (u2.get("examples") or []), "preview_diffs": diffs}
    fam_ok = {fam: any(summary[i]["bindable"] and summary[i]["public_uses"] > 0 for i in ifs) for fam, ifs in FAMS.items()}
    n_bind = sum(1 for i in summary.values() if i["bindable"])
    fam_ok_s = {fam: any(summary[i]["bindable_strict"] and summary[i]["public_uses"] > 0 for i in ifs) for fam, ifs in FAMS.items()}
    n_bind_s = sum(1 for i in summary.values() if i["bindable_strict"])
    g1 = {"bindable_ifaces": [i for i, x in summary.items() if x["bindable"]], "n_bindable": n_bind,
          "families_with_bindable_and_use": [f for f, ok in fam_ok.items() if ok],
          "pass": sum(fam_ok.values()) >= 2 and n_bind >= 4,
          "strict": {"bindable_ifaces": [i for i, x in summary.items() if x["bindable_strict"]], "n_bindable": n_bind_s,
                     "families": [f for f, ok in fam_ok_s.items() if ok], "pass": sum(fam_ok_s.values()) >= 2 and n_bind_s >= 4}}
    json.dump({"configs": per_cfg, "uses": U}, open(OUT / "supply.json", "w"), ensure_ascii=False, indent=1)
    json.dump(summary, open(OUT / "summary.json", "w"), ensure_ascii=False, indent=1)
    save("G1", g1)
    save("seconds_supply", round(time.time() - t0))
    for i, x in summary.items():
        print(f"{x['family']} {i:18s} arch={len(x['arch_def_cfgs']):2d} foldable={len(x['arch_def_and_foldable']):2d} "
              f"strict={len(x['foldable_no_cbp']):2d} bindable={x['bindable']}/{x['bindable_strict']} uses={x['public_uses']} "
              f"diffs={len(x['preview_diffs'])} strict_cfgs={x['foldable_no_cbp']}")
    print("G1", json.dumps(g1, ensure_ascii=False))


def g2():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(KSRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(KSRC), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    res = {"head": head[:12], "status_lines": len(st.splitlines()) if st else 0, "src_copy_exists": (VER / "src").exists(),
           "pass": head == DF and not st, "at": time.strftime("%F %T")}
    p = HERE / "g2.json"
    d = json.load(open(p)) if p.exists() else []
    d.append(res)
    json.dump(d, open(p, "w"), indent=1)
    print(res)


def save(key, val):
    p = HERE / "result.json"
    r = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    r[key] = val
    json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    {"g0": g0, "supply": supply, "g2": g2}[sys.argv[1]]()
