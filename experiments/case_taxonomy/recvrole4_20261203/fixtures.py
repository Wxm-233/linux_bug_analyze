"""G0 fixtures for recvrole4 (criteria 五 G0): comment removal, C8-C10, synonyms, program baseline arg, exclusion rule. Pure."""
import json


def U(cond, uses, params, param="v", aliases=()):
    st = [{"n": 1, "role": "签名", "line": 1, "text": "int f(...)"}, {"n": 2, "role": "条件", "line": 2, "text": cond},
          {"n": 3, "role": "出口", "line": 3, "text": "return -EINVAL;"}]
    for k, (t, op) in enumerate(uses, 4):
        st.append({"n": k, "role": "使用", "line": 10 + k, "text": t, "op": op})
    return {"param": param, "aliases": list(aliases), "params": params, "file": "x.c", "package": {"stmts": st, "callees": []},
            "shape": "其他", "preds": [], "proxy": "前提", "cond": cond}


def A(v, p, arg, uses, role="使用前提"):
    return {"value": v, "condition": 2, "role": role, "requirement": {"predicate": p, "arg": arg, "uses": uses}, "evidence": [2] + uses}


def main(M):
    rows = []

    def ok(name, cond, info=None):
        rows.append({"name": name, "ok": bool(cond), "info": info})
        print("OK " if cond else "BAD", name, "" if cond else info)

    s = 'x = 1; /* c1 */ y = "/* not */"; // tail\nz = 2;'
    ok("P1 去注释，字符串里的不动", M.strip_comments(s).replace(" ", "") == 'x=1;y="/*not*/";\nz=2;'.replace(" ", ""), M.strip_comments(s))
    ok("P2 clean 不截断", len(M.clean("a" * 600)) == 600)

    # H05 shape: another parameter null-checked, value only a call argument
    u5 = U("if (!vcpu && irq_is_private(kvm, intid))", [("irq = vgic_get_vcpu_irq(vcpu, intid);", "作实参"), ("vgic_get_irq(kvm, intid);", "作实参")],
           ["kvm", "vcpu", "intid", "level", "owner"], param="kvm")
    ok("C8 照抄整个条件 → 拒收", M.check4(u5, A("kvm", "其他", "!vcpu && irq_is_private(kvm, intid)", [5]))[0] == "拒收")
    o, w = M.check4(u5, A("kvm", "谓词为真", "irq_is_private", [5]))
    ok("C10 另一个形参被判空、值只作实参 → 值归错", o == "拒收" and "C10" in w[0], (o, w))
    # H06 shape: another parameter compared with a constant -> C10 must NOT fire (amendment 1)
    u6 = U("if (change == KVM_MR_MOVE && kvm_page_track_has_external_user(kvm))", [("return kvm_alloc_memslot_metadata(kvm, new);", "作实参")],
           ["kvm", "old", "new", "change"], param="kvm")
    ok("C10 不管与常量比较（修订 1）", M.check4(u6, A("kvm", "其他", "kvm_page_track_has_external_user(kvm)", [4]))[0] == "已核对前提",
       M.check4(u6, A("kvm", "其他", "kvm_page_track_has_external_user(kvm)", [4])))
    ok("C8 arg 不是条件里的一项 → 拒收", M.check4(u6, A("kvm", "其他", "kvm_page_track(kvm)", [4]))[0] == "拒收")
    o, w = M.check4(u6, A("kvm", "其他", "change == KVM_MR_MOVE", [4]))
    ok("C9 值不在所引那一项 → 拒收", o == "拒收" and "C9" in w[0], (o, w))
    u1 = U("BUG_ON(dead_task->mm)", [("release_vm86_irqs(dead_task);", "作实参")], ["dead_task"], param="dead_task")
    ok("单项条件的“其他”照抄整个条件仍可", M.check4(u1, A("dead_task", "其他", "dead_task->mm", [4]))[0] == "已核对前提")

    # synonyms
    u9 = U("if (!address_ok(regs, ea, nb))", [("return read_mem_unaligned(dest, ea, nb, regs);", "作实参")], ["dest", "ea", "nb", "regs"], param="ea")
    ok("同义：address_ok → 用户地址可访问", M.check4(u9, A("ea", "用户地址可访问", "", [4]))[0] == "已核对前提")
    ok("同义：__is_lm_address → 线性映射地址", M.pred_matches4("线性映射地址", "", "VIRTUAL_BUG_ON(!__is_lm_address(x))", ["x"]))
    ok("同义不放宽别的：access_ok 不算有效页帧", not M.pred_matches4("有效页帧", "", "if (!access_ok(p, n))", ["p"]))

    # program baseline: 其他 takes the operand holding the value
    u7 = dict(u6, shape="其他", proxy="前提")
    pa = M.R2.program_answer(u7)
    ok("程序对照：“其他”取含该值的那一项", pa["requirement"]["arg"] == "kvm_page_track_has_external_user(kvm)", pa)

    # exclusion rule (names): a family is excluded when its function name was seen
    ok("排除按函数名", M.fam_name("arch/x86/kvm/x86.c::kvm_vm_ioctl_irq_line") == "kvm_vm_ioctl_irq_line")
    ok("split_top 剥外层括号、按 && || 分项", M.split_top("(a && (b || c)) ") == ["a", "(b || c)"], M.split_top("(a && (b || c)) "))

    allok = all(r["ok"] for r in rows)
    p = M.HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d["G0"] = {"pass": allok, "n": len(rows), "passed": sum(r["ok"] for r in rows), "rows": rows}
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("G0", allok, f"{sum(r['ok'] for r in rows)}/{len(rows)}")
