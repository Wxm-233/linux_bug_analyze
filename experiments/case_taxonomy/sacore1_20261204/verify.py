"""sacore1_20261204 verification and regression harness (criteria 826c34b6...).

    python3 verify.py g0       Pure fixtures (no kernel source, no network, 0 calls)
    python3 verify.py g1       df offline cache-replay regression + state_v2 & pre_assign analysis (0 calls)
    python3 verify.py g2       df postproc regression (outfix -> perbuild -> pathall, 0 builds)
    python3 verify.py g3       discipline & environment checks (frozen SHAs, no key leak, clean linux tree)
"""
import copy
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REPO = CT.parent.parent
sys.path.insert(0, str(REPO))

from static_analyzer import postproc as PP  # noqa: E402
from static_analyzer import recv_premise as RP  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402

OUT = HERE / "out"
DF_REV = "df2908090cda"
DF_FULL = "df2908090cda368b01ff43709f51890076c56157"
LINUX_GIT = Path("/root/repos/linux")
DF_REC_DIR = Path("/root/work/anyver/df2908090cda")


def save(key, val):
    p = HERE / "result.json"
    d = TU.jload(p) if p.exists() else {}
    d[key] = val
    TU.jdump(d, p)


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------ G0 (pure fixtures)
def _path_fixture(code, cond_line, use_marker):
    bt = TU.blank(code)
    ls = TU.line_starts(bt)
    ba = bt.find("{")
    bb = TU.match_paren(bt, ba, "{", "}")
    st0, _cq, last, ex = RP.cond_span(bt, ls, ba + 1, bb, cond_line)
    p = code.index(use_marker)
    return RP.on_path(bt, (ba, bb), st0, last, ex, p)


def g0():
    rows = []

    def ok(name, cond, info=None):
        rows.append({"name": name, "ok": bool(cond), "info": info})
        print("OK " if cond else "BAD", name, "" if cond else info)

    # 0. prompt byte identity
    p_orig = sha_file(CT / "recvrole5_20261203" / "prompt.txt")
    p_new = sha_file(RP.PROMPT_PATH)
    ok("prompt_role.txt 与 recvrole5/prompt.txt 逐字节一致", p_orig == p_new, (p_orig[:12], p_new[:12]))

    # 1. All 21 recvrole5 fixtures
    c1 = "int f(struct s *p)\n{\n\tif (!p)\n\t\treturn -EINVAL;\n\tuse_a(p);\n\treturn 0;\n}\n"
    ok("R5-P1 判断后同一块 → 在路径上", _path_fixture(c1, 3, "use_a"))
    c2 = "int f(struct s *p)\n{\n\tif (blocked) {\n\t\tWARN_ON(p->state == 1);\n\t\tclear(x);\n\t\treturn 0;\n\t}\n\tuse_b(p);\n\treturn 0;\n}\n"
    ok("R5-P2 块尾 return，块外 → 不在路径上（N06）", not _path_fixture(c2, 4, "use_b"))
    c3 = (
        "int f(int op, int *p)\n{\n\tswitch (op) {\n\tcase 1:\n\t\tif (!access_ok(p, 4))\n\t\t\treturn -EFAULT;\n"
        "\t\tuse_c(p);\n\t\tbreak;\n\tcase 2:\n\t\tuse_d(p);\n\t\tbreak;\n\t}\n\tuse_e(p);\n\treturn 0;\n}\n"
    )
    ok("R5-P3 同一 case 内 → 在", _path_fixture(c3, 5, "use_c"))
    ok("R5-P4 别的 case → 不在", not _path_fixture(c3, 5, "use_d"))
    ok("R5-P5 case 以 break 结束，switch 之后 → 在", _path_fixture(c3, 5, "use_e"))
    c4 = (
        "int f(int op, int *p)\n{\n\tswitch (op) {\n\tcase 1:\n\t\tif (get_user(v, p))\n\t\t\treturn -EFAULT;\n"
        "\t\treturn g(v);\n\tdefault:\n\t\tuse_f(p);\n\t}\n\tuse_g(p);\n\treturn 0;\n}\n"
    )
    ok("R5-P6 case 以 return 结束，switch 之后 → 不在", not _path_fixture(c4, 5, "use_g"))
    c5 = "int f(int *p, int k)\n{\n\tif (k) {\n\t\tBUG_ON(!p);\n\t\tx = 1;\n\t} else {\n\t\tuse_h(p);\n\t}\n\tuse_i(p);\n\treturn 0;\n}\n"
    ok("R5-P7 then 分支里的判断，else 分支 → 不在", not _path_fixture(c5, 4, "use_h"))
    ok("R5-P8 if/else 之后 → 在", _path_fixture(c5, 4, "use_i"))
    c6 = 'int f(int *p)\n{\n\tif (!p) {\n\t\tpr_err("bad %p", p);\n\t\treturn -EINVAL;\n\t}\n\tuse_j(p);\n\treturn 0;\n}\n'
    ok("R5-P9 出口分支里的语句 → 不在", not _path_fixture(c6, 3, "pr_err"))
    ok("R5-P10 出口之后 → 在", _path_fixture(c6, 3, "use_j"))

    al = TU.aliases_of("\n\tconst char __user *p = buf;\n\tint i;\n", ["file", "buf", "count", "ppos"])
    ok("R5-A1 多类型词声明认作别名", al.get("p") == "buf", al)
    al2 = TU.aliases_of("\n\tx = buf;\n", ["buf"])
    ok("R5-A2 没有类型词的赋值不算", "x" not in al2, al2)

    def mk_u(on_path_uses, params=("p",), cond="if (!p)"):
        return {
            "param": "p", "aliases": [], "params": list(params),
            "package": {
                "stmts": [
                    {"n": 1, "role": "签名", "text": "f"},
                    {"n": 2, "role": "条件", "text": cond},
                    {"n": 3, "role": "出口", "text": "return -1;"},
                    {"n": 4, "role": "使用", "text": "g(p);"},
                ],
                "on_path_uses": on_path_uses,
            },
        }

    ans = {"value": "p", "condition": 2, "role": "使用前提", "evidence": [2]}
    ok("R5-K1 使用前提 + 路径上有使用 → 已核对前提", RP.check5(mk_u([4]), ans)[0] == "已核对前提")
    ok("R5-K2 使用前提 + 路径上没有 → 待补证", RP.check5(mk_u([]), ans)[0] == "待补证")
    ok("R5-K3 失败处理 → 非前提角色", RP.check5(mk_u([4]), dict(ans, role="前一步失败处理"))[0] == "非前提角色")
    ok("R5-K4 错对象 → 拒收", RP.check5(mk_u([4]), dict(ans, value="q"))[0] == "拒收")
    o, w = RP.check5(mk_u([4], params=("p", "vcpu"), cond="if (!vcpu && irq_is_private(p, intid))"), ans)
    ok("R5-K5 C10 值归错 → 拒收", o == "拒收" and "C10" in w[0], (o, w))
    ok("R5-K6 证据不足 → 未解决", RP.check5(mk_u([4]), dict(ans, role="证据不足"))[0] == "未解决")
    ok("R5-K7 正确定义：值对角色对", RP.correct5({"role": "使用前提", "value": "p"}, {"aliases": []}, ans, "待补证"))
    ok("R5-K8 不能裁定不算对", not RP.correct5({"role": "不能裁定", "value": "p"}, {"aliases": []}, ans, "已核对前提"))
    ok("R5-R1 范围内匹配不再删 ->", RP.pred_range_fixed("res->end > IO_SPACE_LIMIT", ["res"]))

    # 2. All 16 recvmain fixtures
    rec = {
        "kind": "调用", "iface": "ioremap", "line": 10, "build": "x86_64", "unit": "a.c", "F": {"file": "a.c", "name": "f"},
        "bind": {"def": "arch/x86/mm/ioremap.c:186", "label": "架构层A0"},
        "resources": [{"role": "入参1", "dir": "下行"}, {"role": "入参2", "dir": "下行"}, {"role": "返回", "dir": "上行"}],
    }
    ok("RM-D1 下行实参 → 形参槽 0、1", RP.downstream_slots(rec) == [0, 1])
    ok("RM-D2 绑定到公共层的不算", RP.downstream_slots(dict(rec, bind={"def": "mm/x.c:1", "label": "公共层"})) == [])
    ok("RM-D3 包装一层不算", RP.downstream_slots(dict(rec, kind="包装一层")) == [])
    ok("RM-D4 接收方 = 绑定文件 + 接口名", RP.receiver_of(rec) == ("arch/x86/mm/ioremap.c", "ioremap"))
    drec = dict(rec, bind={"def": "arch/x86/include/asm/io.h:195（声明）", "label": "架构层A0"})
    defs = {("x86", "ioremap"): {"arch/x86/mm/ioremap.c"}}
    ok("RM-D5 声明型绑定解析到同架构的定义", RP.receivers_of(drec, defs) == [("arch/x86/mm/ioremap.c", "ioremap")])
    ok("RM-D6 找不到定义时保持原样", RP.receivers_of(dict(drec, iface="nosuch"), defs) == [("arch/x86/include/asm/io.h", "nosuch")])

    recv = {("arch/x86/mm/ioremap.c", "ioremap"): {0}}
    q = {"kind": "入参", "depth": 0, "shape": "谓词", "holder_file": "arch/x86/mm/ioremap.c", "holder_name": "ioremap", "pos": [0]}
    ok("RM-M1 要求落在接收方的同一形参槽 → 匹配", RP.matches(q, recv))
    ok("RM-M2 形参槽不同 → 不匹配", not RP.matches(dict(q, pos=[1]), recv))
    ok("RM-M3 depth 2 → 不匹配", not RP.matches(dict(q, depth=2), recv))
    ok("RM-M4 前提类（无入参）→ 不匹配", not RP.matches(dict(q, kind="前提"), recv))

    idx = defaultdict(list)
    idx[("x86_64", "a.c", "a.c", "f", 10, "ioremap")].append(rec)
    row = {"no": 7, "engine": "WS", "evidence": [{"build": "x86_64", "unit": "a.c", "F": "a.c:3 f", "line": 10, "iface": "ioremap"}]}
    sl = RP.row_slots(row, idx, {})
    ok("RM-R1 主构建证据经边界记录取到槽", {(s[0], s[1], s[2]) for s in sl} == {("arch/x86/mm/ioremap.c", "ioremap", 0), ("arch/x86/mm/ioremap.c", "ioremap", 1)}, sl)
    ws = {"no": 8, "engine": "WS", "evidence": [{"build": "i386", "mode": "i386am", "unit": "b.c", "F": "b.c:g", "line": 5, "iface": "ioremap", "arg": 0, "bind": None}]}
    by_name = {("ioremap", 0): {("arch/x86/mm/ioremap.c", "ioremap", 0)}, ("ioremap", 1): {("arch/x86/mm/ioremap.c", "ioremap", 1)}}
    sl2 = RP.row_slots(ws, {}, by_name)
    ok("RM-R2 32 位证据按架构、接口名、实参位置退路匹配", sl2 == {("arch/x86/mm/ioremap.c", "ioremap", 0, 0, RP.Q_WS)}, sl2)
    ws_mips = {"no": 9, "engine": "WS", "evidence": [dict(ws["evidence"][0], mode="mips32")]}
    ok("RM-R3 架构目录不符不匹配", RP.row_slots(ws_mips, {}, by_name) == set())

    base = {"no": 1, "engine": "XV", "properties": [{"id": "1.1", "text": "x"}], "evidence": []}
    p = {"uid": "A001", "origin": "arch/x86/mm/ioremap.c:186:__ioremap_caller", "line": 203, "cond": "!phys_addr_valid(phys_addr)",
         "state": {"predicate": "谓词为真", "arg": "phys_addr_valid"}, "model_reason": "r"}
    new = RP.append_props(base, [(p, {"file": "f", "name": "ioremap", "slot": 0}, True)])
    ok("RM-W1 只在 properties 末尾追加，原有不变", new["properties"][0] == base["properties"][0] and len(new["properties"]) == 2
       and new["properties"][1]["sources"][0]["kind"] == "接收方用法")
    ok("RM-W2 G2 检查：只追加 → 过", RP.g2_check({"rows": [base, {"no": 2, "x": 1}]}, {"rows": [new, {"no": 2, "x": 1}]})["pass"])
    ok("RM-W3 G2 检查：别的字段变了 → 不过", not RP.g2_check({"rows": [base, {"no": 2, "x": 1}]}, {"rows": [new, {"no": 2, "x": 2}]})["pass"])

    # 3. state_of_v2 fixtures (>= 12)
    s2_cases = [
        ("S2-01 A020 SHMLBA-1 判对齐", {"cond": "aliasing && flags & MAP_SHARED && (addr - (pgoff << PAGE_SHIFT)) & (SHMLBA - 1)", "preds": [], "param": "addr"}, "对齐"),
        ("S2-02 A038 移位+模运算不误判范围", {"cond": "((addr >> P4D_SHIFT) ^ ((u64)p4dp >> 3)) % PTRS_PER_P4D", "preds": [], "param": "addr"}, "其他"),
        ("S2-03 A051 & 0x3 判对齐", {"cond": "(uintptr_t)tp & 0x3", "preds": [], "param": "tp"}, "对齐"),
        ("S2-04 A115 & 0x03 判对齐", {"cond": "addr & 0x03", "preds": [], "param": "addr"}, "对齐"),
        ("S2-05 A065 & (sz - 1) 判对齐", {"cond": "addr & (sz - 1)", "preds": [], "param": "addr"}, "对齐"),
        ("S2-06 A095 & (L1_CACHE_BYTES - 1) 判对齐", {"cond": "(unsigned long)addr & (L1_CACHE_BYTES - 1)", "preds": [], "param": "addr"}, "对齐"),
        ("S2-07 A205 & (attr->bp_len - 1) 判对齐", {"cond": "attr->bp_addr & (attr->bp_len - 1)", "preds": [], "param": "attr"}, "对齐"),
        ("S2-08 IS_ALIGNED 判对齐", {"cond": "!IS_ALIGNED(addr, PAGE_SIZE)", "preds": ["IS_ALIGNED"], "param": "addr"}, "对齐"),
        ("S2-09 A090 高位溢出移位判范围", {"cond": "pfn >> (64 - PAGE_SHIFT)", "preds": [], "param": "pfn"}, "范围内"),
        ("S2-10 常规比较判范围", {"cond": "res->end > IO_SPACE_LIMIT", "preds": [], "param": "res"}, "范围内"),
        ("S2-11 直接判空判非空", {"cond": "!ops", "preds": [], "param": "ops"}, "非空"),
        ("S2-12 IS_ERR 判非错误指针", {"cond": "IS_ERR(ptr)", "preds": ["IS_ERR"], "param": "ptr"}, "非错误指针"),
        ("S2-13 谓词为真", {"cond": "!phys_addr_valid(phys_addr)", "preds": ["phys_addr_valid"], "param": "phys_addr"}, "谓词为真"),
        ("S2-14 标志位掩码不误判对齐", {"cond": "!(res->flags & IORESOURCE_IO)", "preds": [], "param": "res"}, "其他"),
        ("S2-15 ~HPAGE_PMD_MASK 保持对齐", {"cond": "address & ~HPAGE_PMD_MASK", "preds": [], "param": "address"}, "对齐"),
        ("S2-16 ~PTE_RPN_MASK 非对齐（高位溢出检查）", {"cond": "(pfn << PAGE_SHIFT) & ~PTE_RPN_MASK", "preds": [], "param": "pfn"}, "其他"),
        ("S2-17 RISCV_V_CTX_DEPTH_MASK 非对齐（标志位）", {"cond": "prev->thread.riscv_v_flags & RISCV_V_CTX_DEPTH_MASK", "preds": [], "param": "prev"}, "其他"),
    ]
    for name, u, want in s2_cases:
        got = RP.state_of_v2(u)
        ok(name, got["predicate"] == want, got)

    # 4. [前赋值] fixtures (>= 5)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "arch/x86/coco/sev").mkdir(parents=True)
        m08_src = (
            "int snp_msg_init(struct snp_msg_desc *mdesc, int vmpck_id)\n"
            "{\n"
            "\tif (vmpck_id == -1)\n"
            "\t\tvmpck_id = snp_vmpl;\n"
            "\tmdesc->vmpck = get_vmpck(vmpck_id, mdesc->secrets, &mdesc->os_area_msg_seqno);\n"
            "\tif (!mdesc->vmpck) {\n"
            "\t\treturn -EINVAL;\n"
            "\t}\n"
            "\tuse_key(mdesc->vmpck);\n"
            "\treturn 0;\n"
            "}\n"
        )
        (td / "arch/x86/coco/sev/core.c").write_text(m08_src, encoding="utf-8")
        re_src = (
            "int f_param(struct obj *p, int other)\n"
            "{\n"
            "\tother = calc();\n"
            "\tp = lookup_obj(p);\n"
            "\tif (!p)\n"
            "\t\treturn -ENOENT;\n"
            "\treturn p->val;\n"
            "}\n"
            "int f_clean(struct obj *p, int other)\n"
            "{\n"
            "\tother = calc();\n"
            "\tif (!p)\n"
            "\t\treturn -EINVAL;\n"
            "\treturn p->val;\n"
            "}\n"
        )
        (td / "arch/x86/coco/sev/other.c").write_text(re_src, encoding="utf-8")
        funcs = [
            {"file": "arch/x86/coco/sev/core.c", "line": 2, "end": 11, "name": "snp_msg_init", "params": ["mdesc", "vmpck_id"], "layer": "arch", "arch": "x86"},
            {"file": "arch/x86/coco/sev/other.c", "line": 2, "end": 8, "name": "f_param", "params": ["p", "other"], "layer": "arch", "arch": "x86"},
            {"file": "arch/x86/coco/sev/other.c", "line": 10, "end": 15, "name": "f_clean", "params": ["p", "other"], "layer": "arch", "arch": "x86"},
        ]
        ctx = RP.VersionContext("test", td, funcs)
        a_m08 = {"origin": "arch/x86/coco/sev/core.c:2:snp_msg_init", "line": 6, "slot": 0, "chains": []}
        u_m08_on = RP.unit_from(ctx, a_m08, "M08", include_pre_assign=True)
        u_m08_off = RP.unit_from(ctx, a_m08, "M08", include_pre_assign=False)
        pa_stmts = [x for x in u_m08_on["package"]["stmts"] if x["role"] == "前赋值"]
        ok("PA-1 M08 形态捕获 mdesc->vmpck = get_vmpck(...)", len(pa_stmts) == 1 and pa_stmts[0]["line"] == 5 and "get_vmpck" in pa_stmts[0]["text"], pa_stmts)
        ok("PA-2 开启前赋值后 package_text 正确指向 #3 条件且 check5 通过",
           "判断语句是 #3。" in RP.package_text(u_m08_on)
           and RP.check5(u_m08_on, {"value": "mdesc", "condition": 3, "role": "前一步失败处理", "evidence": [2, 3]})[0] == "非前提角色")
        ok("PA-3 关闭 include_pre_assign 时不插入前赋值、条件仍是 #2",
           not any(x["role"] == "前赋值" for x in u_m08_off["package"]["stmts"])
           and "判断语句是 #2。" in RP.package_text(u_m08_off))
        u_fp = RP.unit_from(ctx, {"origin": "arch/x86/coco/sev/other.c:2:f_param", "line": 5, "slot": 0, "chains": []}, "T2", include_pre_assign=True)
        ok("PA-4 参数自身重赋值 p = lookup_obj(p) 被捕获",
           any(x["role"] == "前赋值" and "lookup_obj" in x["text"] for x in u_fp["package"]["stmts"]))
        u_fc = RP.unit_from(ctx, {"origin": "arch/x86/coco/sev/other.c:10:f_clean", "line": 12, "slot": 0, "chains": []}, "T3", include_pre_assign=True)
        ok("PA-5 无关变量赋值 other = calc() 不被误捕获",
           not any(x["role"] == "前赋值" for x in u_fc["package"]["stmts"]))

    # 5. postproc fixtures (cls2, outfix, perbuild, pathall, grep_like_git)
    ok("PP-cls2 两类映射保留 check3", PP.cls2_map_row({"check": "资源检查缺失", "no": 1}) == {"check": "资源状态失配", "check3": "资源检查缺失", "no": 1}
       and PP.cls2_map_row({"check": "资源格式不匹配", "no": 2})["check"] == "类型或位宽失配")
    ir = (
        "define dso_local noundef i32 @probe__a() local_unnamed_addr #0 {\nentry:\n  ret i32 1\n}\n"
        "define dso_local i32 @probe__b() #0 {\nentry:\n  %1 = load i32, ptr @x\n  ret i32 %1\n}\n"
        "define dso_local i32 @probe__c() #0 !dbg !5 {\nentry:\n  call void @llvm.dbg.value(metadata i32 0)\n  ret i32 0, !dbg !9\n}\n"
    )
    ok("PP-perbuild IR 读值", PP.read_ir(ir) == {"a": 1, "b": "unknown", "c": 0})
    psrc = PP.probe_sources("pte_swp_exclusive", "swap_entry", include_swap_h=True)["pte_swp_exclusive__plain"]
    sp = PP.split_probe(psrc)
    ok("PP-perbuild 探针含 swap.h 且拆分为单输入文件", "#include <linux/swap.h>" in psrc and set(sp) == {"pres_k", "pres_ro", "pres_kro", "none"}
       and all(v.count("int probe__") == 1 for v in sp.values()))
    s_v, a_v, p_v = PP.perbuild_votes([
        {"build": "riscv", "verdict": "实证", "bad": [], "complete": False},
        {"build": "x86_64", "verdict": "实证", "bad": ["plain/none"], "complete": False},
        {"build": "arm64", "verdict": "实证", "bad": [], "complete": True},
    ])
    ok("PP-perbuild 计票：证据不全不投支持、处理不当仍反对", (s_v, a_v, p_v) == (["arm64"], ["x86_64"], ["riscv"]))
    ok("PP-pathall 取任务与结论映射",
       PP.path_row_task({"engine": "P1", "sig": "pmd_dirty|*pmd"}) == [("pmd_dirty", "present", "*pmd")]
       and PP.path_row_task({"engine": "XV", "rule_id": "XV-D", "sig": "dom|pte_swp_exclusive|pte"}) == [("pte_swp_exclusive", "swap", "pte")]
       and PP.path_outcome_of("充分保护（调用方 2 层）") == "已证明满足"
       and PP.path_outcome_of("无保护") == "未找到保护"
       and PP.path_outcome_of("守卫不充分") == "未知")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "mm").mkdir()
        (td / "lib").mkdir()
        (td / "mm/a.c").write_text("int foo(int x);\nstatic int bar(void) { return foo(1); }\n")
        (td / "lib/a.c").write_text("int foo2 = foo(5);\n")
        subprocess.run(["git", "init", "-q", str(td)], check=True)
        subprocess.run(["git", "-C", str(td), "add", "-A"], check=True)
        args = ["-n", "-w", "foo", "--", "*.c"]
        want = subprocess.run(["git", "-C", str(td), "grep", *args], capture_output=True, text=True).stdout
        got = TU.grep_like_git(td, args)
        ok("PP-grep_like_git 与 git grep 输出顺序一致", got == want and bool(want), (got, want))

    allok = all(r["ok"] for r in rows)
    save("G0", {"pass": allok, "n": len(rows), "passed": sum(r["ok"] for r in rows), "rows": rows})
    print(f"G0 {allok} {sum(r['ok'] for r in rows)}/{len(rows)}")
    if not allok:
        sys.exit(1)


# ------------------------------------------------------------------ G1 (recv_premise offline df regression + v2 / pre_assign analysis)
def g1():
    OUT.mkdir(parents=True, exist_ok=True)
    funcs_path = CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz"
    reqs_path = CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz"
    ctx = RP.VersionContext.from_files(DF_REV, LINUX_GIT, funcs_path)
    reqs = TU.jload(reqs_path)

    # 1. Exact v1 + include_pre_assign=False regression using offline cache replay
    units_v1 = RP.extract_units(ctx, DF_REC_DIR, reqs, include_pre_assign=False)
    cache_dir = CT / "recvmain_20261203" / "out" / "cache"
    ans_v1 = RP.evaluate_units(ctx, units_v1, cache_dir=cache_dir, out_dir=OUT / "replay_v1", transport=RP.no_net_transport)
    prem_v1 = RP.build_premises(units_v1, ans_v1, state_mode="v1")

    base_table = TU.jload(CT / "pathall_20261202" / "out" / "table.json")
    base_cards = CT / "pathall_20261202" / "out" / "cards"
    tbl_new, g2_res, summ = RP.apply_to_table(
        base_table, base_cards, prem_v1, DF_REC_DIR, OUT / "recv_v1", arch_defs=ctx.arch_defs,
    )

    ref_table = TU.jload(CT / "recvmain_20261203" / "out" / "table.json")
    ref_prem = TU.jload(CT / "recvmain_20261203" / "out" / "receiver_premises.json")["premises"]
    ref_cards = CT / "recvmain_20261203" / "out" / "cards"

    table_eq = tbl_new["rows"] == ref_table["rows"]
    prem_eq = prem_v1 == ref_prem
    card_diffs = []
    for p in sorted(ref_cards.glob("*.json")):
        if TU.jload(p) != TU.jload(OUT / "recv_v1" / "cards" / p.name):
            card_diffs.append(p.name)

    # 2. state_mode="v2" comparison on the same 343 anchors (0 calls)
    prem_v2 = RP.build_premises(units_v1, ans_v1, state_mode="v2")
    acc_v1 = {p["uid"]: p for p in prem_v1 if p["outcome"] == "已核对前提"}
    acc_v2 = {p["uid"]: p for p in prem_v2 if p["outcome"] == "已核对前提"}
    s_changes = []
    for uid in sorted(acc_v1):
        if acc_v1[uid]["state"] != acc_v2[uid]["state"]:
            s_changes.append({
                "uid": uid, "origin": acc_v1[uid]["origin"], "cond": acc_v1[uid]["cond"],
                "old": acc_v1[uid]["state"], "new": acc_v2[uid]["state"],
            })
    state_report = {
        "accepted_total": len(acc_v1),
        "changed_count": len(s_changes),
        "dist_v1": dict(Counter(p["state"]["predicate"] for p in acc_v1.values())),
        "dist_v2": dict(Counter(p["state"]["predicate"] for p in acc_v2.values())),
        "A020_is_align": acc_v2["A020"]["state"]["predicate"] == "对齐",
        "A038_is_other": acc_v2["A038"]["state"]["predicate"] == "其他",
        "changes": s_changes,
    }
    TU.jdump(state_report, OUT / "state_v2_diff.json")

    # 3. include_pre_assign=True scan on df 343 anchors + recvrole5 M08 check (0 calls)
    units_pa = RP.extract_units(ctx, DF_REC_DIR, reqs, include_pre_assign=True)
    df_pa_hits = [
        {"uid": u["uid"], "origin": u["origin"], "cond_line": u["line"], "cond": u["cond"],
         "pre_assign": u["package"]["pre_assign"]}
        for u in units_pa["units"] if (u.get("package") or {}).get("pre_assign")
    ]
    # Check M08 directly on df source (M08 is in df2908090cda: arch/x86/coco/sev/core.c:1556:snp_msg_init)
    r5_units = TU.jload(CT / "recvrole5_20261203" / "units.json")
    r5_pa = []
    for u5 in r5_units:
        if u5["ver"] != DF_REV:
            continue
        u_new = RP.unit_from(ctx, u5, u5["uid"], include_pre_assign=True)
        pa = (u_new.get("package") or {}).get("pre_assign")
        if pa:
            r5_pa.append({"uid": u5["uid"], "origin": u5["origin"], "cond_line": u5["line"], "pre_assign": pa})
    m08_hit = next((x for x in r5_pa if x["uid"] == "M08"), None)
    pa_report = {
        "df_anchors_total": len(units_pa["units"]),
        "df_with_pre_assign": len(df_pa_hits),
        "df_examples": df_pa_hits[:20],
        "r5_df_units_with_pre_assign": r5_pa,
        "M08_captured_line_1561": bool(m08_hit and m08_hit["pre_assign"]["line"] == 1561 and "get_vmpck" in m08_hit["pre_assign"]["text"]),
    }
    TU.jdump(pa_report, OUT / "pre_assign_scan.json")

    g1_res = {
        "anchors": summ["anchors"],
        "sent": summ["sent"],
        "accepted": summ["accepted"],
        "rows_with_receiver_property": summ["rows_with_receiver_property"],
        "table_rows_identical": table_eq,
        "premises_identical": prem_eq,
        "card_diffs": card_diffs[:20],
        "g2_append_only": g2_res["pass"],
        "state_v2_A020_align": state_report["A020_is_align"],
        "state_v2_A038_other": state_report["A038_is_other"],
        "state_v2_changed": state_report["changed_count"],
        "M08_captured": pa_report["M08_captured_line_1561"],
        "df_pre_assign_count": pa_report["df_with_pre_assign"],
        "pass": (
            table_eq and prem_eq and not card_diffs and g2_res["pass"]
            and summ["anchors"] == 343 and summ["sent"] == 268 and summ["accepted"] == 203
            and state_report["A020_is_align"] and state_report["A038_is_other"]
            and pa_report["M08_captured_line_1561"]
        ),
    }
    save("G1", g1_res)
    print(json.dumps(g1_res, ensure_ascii=False, indent=1))
    if not g1_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ G2 (postproc df end-to-end regression)
def g2():
    OUT.mkdir(parents=True, exist_ok=True)
    ws_table = TU.jload(CT / "wsmain_20261201" / "out" / "table.json")
    ws_cards_dir = CT / "wsmain_20261201" / "out" / "cards"
    ws_cards = {r["no"]: TU.jload(ws_cards_dir / f"{r['no']:05d}.json") for r in ws_table["rows"]}
    enc = TU.jload(CT / "perbuild_20261201" / "out" / "encoding.json")["enc"]

    r_of, c_of, _ch, _dl = PP.outfix_apply(ws_table["rows"], ws_cards, LINUX_GIT, proof_rows=(116, 117))
    r_pb, c_pb = PP.perbuild_apply(r_of, c_of, enc)
    r_pa, c_pa, _vd = PP.pathall_apply(r_pb, c_pb, LINUX_GIT)
    pri = PP.priority_rows(r_pa)

    ref_pa = TU.jload(CT / "pathall_20261202" / "out" / "table.json")["rows"]
    ref_pri = TU.jload(CT / "pathall_20261202" / "result.json")["report"]["priority_rows"]

    def strip_why(path_obj):
        p = copy.deepcopy(path_obj)
        for x in (p.get("check") or {}).get("per", []):
            x.pop("why", None)
        return p

    exact_diffs, why_only_diffs = [], []
    for a, b in zip(r_pa, ref_pa):
        if a == b:
            continue
        for k in sorted(set(a) | set(b)):
            if a.get(k) == b.get(k):
                continue
            if k == "path" and strip_why(a[k]) == strip_why(b[k]):
                why_only_diffs.append(a["no"])
            else:
                exact_diffs.append({"no": a["no"], "engine": a["engine"], "field": k})

    g2_res = {
        "rows": len(r_pa),
        "ref_rows": len(ref_pa),
        "exact_diffs": exact_diffs[:20],
        "n_exact_diffs": len(exact_diffs),
        "why_only_diffs": why_only_diffs,
        "priority_rows_n": len(pri),
        "priority_rows_match": pri == ref_pri,
        "pass": len(r_pa) == len(ref_pa) == 301 and not exact_diffs and pri == ref_pri,
    }
    TU.jdump({"rows": r_pa, "priority_rows": pri}, OUT / "postproc_df_table.json")
    save("G2", g2_res)
    print(json.dumps(g2_res, ensure_ascii=False, indent=1))
    if not g2_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ G3 (discipline & environment)
def g3():
    frozen = TU.jload(HERE / "frozen_refs_sha256.json")
    sha_changed = [r for r, want in frozen.items() if sha_file(CT / r) != want]

    # Check no obvious secret token leaked in static_analyzer/ or sacore1_20261204/ without printing secrets
    secret_re = re.compile(rb"(?<![A-Za-z0-9_])sk-[A-Za-z0-9_-]{16,}|Bearer\s+[A-Za-z0-9._-]{16,}")
    leaks = []
    for root in (REPO / "static_analyzer", HERE):
        for p in root.rglob("*"):
            if p.is_file() and p.name != "verify.py" and p.stat().st_size < 20_000_000:
                data = p.read_bytes()
                if secret_re.search(data):
                    leaks.append(str(p.relative_to(REPO)))

    head = subprocess.run(["git", "-C", str(LINUX_GIT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(LINUX_GIT), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
    g3_res = {
        "frozen_refs_checked": len(frozen),
        "frozen_refs_changed": sha_changed,
        "leak_files": leaks,
        "linux_head": head[:12],
        "linux_clean": not st,
        "llm_calls": 0,
        "kernel_builds": 0,
        "pass": not sha_changed and not leaks and head == DF_FULL and not st,
    }
    save("G3", g3_res)
    print(json.dumps(g3_res, ensure_ascii=False, indent=1))
    if not g3_res["pass"]:
        sys.exit(1)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    cmd = sys.argv[1]
    {"g0": g0, "g1": g1, "g2": g2, "g3": g3}[cmd]()
