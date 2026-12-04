"""perbuild_20261201 (plan16 round 2, criteria 090e31a3...): per-build handling of out-of-domain inputs for the 105 P1/XV rows,
measured with small probes compiled against the 5 df main build trees, plus support counts and ranking of candidate properties.
Reads outfix_20261201/out/{table.json,cards/} and encrank_20261115/{probe.py (input builders), encoding.json} read-only.
Probe sources and objects go to /root/work/perbuild/ only. No model calls, no kernel builds. WSL.

    python3 perbuild.py g0      -> result.json G0
    python3 perbuild.py probe   -> out/encoding.json
    python3 perbuild.py run     -> out/{table.json,table.md,cards/,changes.json}, result.json G1
"""
import copy
import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OLD = CT / "outfix_20261201" / "out"
sys.path.insert(0, str(CT / "encrank_20261115"))
import probe as EP  # noqa: E402   (input builders only)

TREES = {"riscv": "df2908090cda_riscv_wide2", "x86_64": "df2908090cda_x86_64_wide2", "arm64": "df2908090cda_arm64_widemte2",
         "arm": "df2908090cda_arm_widearm2", "powerpc": "df2908090cda_powerpc_wide2"}
TROOT = Path("/root/work/kbuild/trees")
W = Path("/root/work/perbuild")
ARCH_OF = {b: b for b in TREES}                     # one build per architecture
P = EP.P
SWAP_OUT = {"pte": {"pres_k": ("1", f"pfn_pte({P}, PAGE_KERNEL)"),                          # amendment 3: both read-only forms
                    "pres_ro": ("defined(PAGE_READONLY)", f"pfn_pte({P}, PAGE_READONLY)"),
                    "pres_kro": ("1", f"pfn_pte({P}, PAGE_KERNEL_RO)"), "none": ("1", "__pte(0)")},
            "pmd": {"pres_k": ("1", f"pmd_mkhuge(pfn_pmd({P}, PAGE_KERNEL))"), "none": ("1", "__pmd(0)")}}
CATS = {"pres_k": "present 项", "pres_ro": "present 项", "pres_kro": "present 项", "none": "空项", "swap": "交换项",
        "mig_r": "迁移项", "mig_re": "迁移项", "mig_w": "迁移项", "dp_r": "device 项", "dp_w": "device 项", "dexcl": "device 项",
        "marker": "uffd 标记"}
RELEVANT = re.compile(r"PGTABLE|PAGE|SOFT_DIRTY|UFFD|USERFAULTFD|SOFTLEAVES|DEVICE_PRIVATE|MIGRATION|TRANSPARENT|5LEVEL|RADIX|HASH|MTE|SVNAPOT")


def is_modifier(iface):
    return bool(re.search(r"_mk|_clear_|wrprotect", iface))


def leaf_of(r):
    s = r["sig"].split("|")
    return s[0] if r["engine"] == "P1" else (s[1] if s[0] == "dom" else s[2])


# ------------------------------------------------------------------ probes (criteria 一.1)
def probe_sources(iface, domain):
    """{file_name: C source} for one interface"""
    level = iface.split("_")[0]
    out = {}
    if domain == "swap_entry":
        mods, kinds = {"plain": ""}, dict(SWAP_OUT[level])
    else:
        mods = EP.PTE_MODS if level == "pte" else EP.PMD_MODS
        kinds = EP.PTE_KINDS if level == "pte" else EP.PMD_KINDS
    for mod, mfun in mods.items():
        lines = ["#include <linux/mm.h>", "#include <linux/swapops.h>", "#include <linux/pgtable.h>"]
        if level == "pmd" and domain != "swap_entry":
            lines.append("#ifdef CONFIG_ARCH_HAS_PMD_SOFTLEAVES")
        n = 0
        for k, (cond, cons) in kinds.items():
            if is_modifier(iface):
                te = f"({level}_val({iface}(e)) != {level}_val(e))"
            elif iface.endswith("_pfn"):
                if k not in EP.HAS_PFN:
                    continue
                te = f"({iface}(e) == {P})"
            else:
                te = f"!!{iface}(e)"
            built = f"{mfun}({cons})" if mfun else cons
            lines += [f"#if {cond}", f"int probe__{k}(void) {{ {level}_t e = {built}; return {te}; }}", "#endif"]
            n += 1
        if level == "pmd" and domain != "swap_entry":
            lines.append("#endif")
        if n:
            out[f"{iface}__{mod}"] = "\n".join(lines) + "\n"
    return out


def read_ir(txt):
    """{probe name: 0/1/'unknown'} from LLVM IR text (encrank rule)"""
    got = {}
    for fm in re.finditer(r"define [^@]*@probe__(\w+)\(\)[^{]*\{\n(.*?)\n\}", txt, re.S):
        body = [l.strip() for l in fm.group(2).split("\n") if l.strip()
                and not re.match(r"(tail )?call void @(llvm\.dbg\.\w+|_mcount|__fentry__|mcount)\(", l.strip())]
        mm = re.fullmatch(r"ret i32 (\d+)(, !dbg !\d+)?", body[-1]) if body else None
        got[fm.group(1)] = int(mm.group(1)) if (mm and len(body) == 2) else "unknown"
    return got


def run_build(build, ifaces):
    t = TROOT / TREES[build]
    m = W / build
    shutil.rmtree(m, ignore_errors=True)
    m.mkdir(parents=True)
    names = []
    for iface, dom in ifaces.items():
        for name, src in probe_sources(iface, dom).items():
            (m / f"{name}.c").write_text(src)
            names.append(name)
    (m / "Kbuild").write_text("obj-m := " + " ".join(f"{n}.o" for n in names) + "\nccflags-y += -Wno-missing-prototypes -Wno-error\n")
    cmd = ["make", "-C", str(t / "src"), f"O={t / 'out'}", f"ARCH={build}", "LLVM=1", f"M={m}", "-k", "-j8"] + [f"{n}.ll" for n in names]
    log = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    (m / "build.log").write_text(log.stdout + log.stderr)
    res = {}
    for n in names:
        iface, mod = n.split("__")
        ll = m / f"{n}.ll"
        res.setdefault(iface, {})[mod] = read_ir(ll.read_text(errors="replace")) if ll.exists() else "unavailable"
    return build, res


def probe():
    rows = json.load(open(OLD / "table.json", encoding="utf-8"))["rows"]
    ifaces = {}
    for r in rows:
        if r["engine"] in ("P1", "XV"):
            ifaces[leaf_of(r)] = r["properties"][0]["predicate"]
    out = {}
    with ThreadPoolExecutor(5) as ex:
        for b, res in ex.map(lambda b: run_build(b, ifaces), TREES):
            out[b] = res
            print(b, "unavailable", sum(1 for v in res.values() for x in v.values() if x == "unavailable"), flush=True)
    (HERE / "out").mkdir(exist_ok=True)
    json.dump({"ifaces": ifaces, "enc": out}, open(HERE / "out" / "encoding.json", "w"), indent=1)


# ------------------------------------------------------------------ cells, votes, ranking (criteria 一.2-4)
def bad_of(iface, v):
    if v == "unknown":
        return None
    return (v == 0) if (iface.endswith("_pfn") and not is_modifier(iface)) else (v == 1)


def cell(r, build, enc):
    iface = leaf_of(r)
    ev_builds = {e["build"] for e in r["evidence"]}
    ch = (r["sites"].get("lift_chains") or {}).get(build)
    base = {"build": build, "binding": r["sites"]["provider"].get(build), "iface": iface}
    if build not in ev_builds:
        return dict(base, verdict="不适用", why="这个构建没编入这个使用点")
    if ch and ch.get("status") == "absent":
        return dict(base, verdict="不适用", why=f"该构建的实现不调用 {iface}()（第 1 轮逐层追）")
    res = (enc.get(build) or {}).get(iface)
    if not res or all(x == "unavailable" for x in res.values()):
        return dict(base, verdict="未知", why="探针编不过（这个构建上没有该接口或输入构造）")
    bad, ok, unk = [], [], []
    cats = {}                                                 # amendment 3: input category -> has a constant result
    for mod, kinds in res.items():
        if kinds == "unavailable":
            continue
        for k, v in kinds.items():
            b = bad_of(iface, v)
            (unk if b is None else bad if b else ok).append(f"{mod}/{k}")
            c = CATS.get(k, k)
            cats[c] = cats.get(c, False) or b is not None
    if not bad and not ok:
        return dict(base, verdict="未知", why="探针结果都不是常量", unknown=unk)
    missing = sorted(c for c, known in cats.items() if not known)
    why = ("对域外输入处理不当：" + "、".join(bad[:6]) + (" 等" if len(bad) > 6 else "")) if bad else "域外输入都读出 0 / 不改值"
    if missing:
        why += f"（证据不全：{'、'.join(missing)} 没有常量结果）"
    return dict(base, verdict="实证", bad=bad, ok=ok, unknown=unk, complete=not missing, missing_cats=missing, why=why)


def votes(cells):
    """amendment 3: (support, against, partial). support needs complete evidence and no mishandling; any mishandling is against."""
    arch = {}
    for c in cells:
        if c["verdict"] != "实证":
            continue
        a = ARCH_OF.get(c["build"], c["build"])
        bad0, full0 = arch.get(a, (False, True))
        arch[a] = (bad0 or bool(c["bad"]), full0 and c.get("complete", True))
    sup = sorted(a for a, (b, f) in arch.items() if not b and f)
    against = sorted(a for a, (b, f) in arch.items() if b)
    partial = sorted(a for a, (b, f) in arch.items() if not b and not f)
    return sup, against, partial


def rank(props):
    hard = [p for p in props if p.get("hard")]
    rest = sorted([p for p in props if not p.get("hard")], key=lambda p: (p["n_support"] is None, -(p["n_support"] or 0), p["id"]))
    out = hard + rest
    for i, p in enumerate(out, 1):
        p["rank"] = i
    return out


def build_row(r0, enc):
    r = copy.deepcopy(r0)
    iface = leaf_of(r)
    cells = [cell(r, b, enc) for b in TREES]
    sup, against, partial = votes(cells)
    unknown = sorted(c["build"] for c in cells if c["verdict"] == "未知")
    na = sorted(c["build"] for c in cells if c["verdict"] == "不适用")
    p1 = dict(r["properties"][0], hard=True, n_need=len(against), need_archs=against)
    dom = "交换格式项以外的项（present 项、空项）" if r["properties"][0]["predicate"] == "swap_entry" else "非 present 项（交换、迁移、device-private 等）"
    verb = "不改变它的值" if is_modifier(iface) else "读出 0"
    p2 = {"id": f"{r['no']}.2", "text": f"{iface}() 对{dom}{verb}（这个架构的实现自己挡住了域外输入）", "predicate": "tolerates_out_of_domain",
          "n_support": len(sup) if (sup or against) else None, "support_archs": sup, "against_archs": against,
          "partial_archs": partial, "unknown_archs": unknown, "na_archs": na, "rank": None,
          "sources": [{"kind": "架构效果", "tag": "perbuild 探针（主构建配置）", "rule": "PB"}]}
    r["properties"] = rank([p1, p2])
    r["per_build"] = cells
    n_ev = len(sup) + len(against)
    parts = []
    if sup:
        parts.append(f"处理得当（域外输入{verb}）：{'、'.join(sup)}")
    for c in cells:
        if c["verdict"] == "实证" and c["bad"]:
            parts.append(f"处理不当：{c['build']}（{c['why'].split('：', 1)[1]}）")
    if partial:
        parts.append(f"证据不全、没发现处理不当（不投票）：{'、'.join(partial)}")
    if na:
        parts.append(f"不适用：{'、'.join(na)}")
    if unknown:
        parts.append(f"未知：{'、'.join(unknown)}")
    r["各架构的处理"] = {"状态": "有" if n_ev >= 2 else r0["各架构的处理"]["状态"], "内容": "；".join(parts),
                     "来源": "perbuild 探针（主构建配置）"}
    return r


# ------------------------------------------------------------------ G0 (criteria 二)
def g0():
    rows = []
    ir = ("define dso_local noundef i32 @probe__a() local_unnamed_addr #0 {\nentry:\n  ret i32 1\n}\n"       # real clang shape
          "define dso_local i32 @probe__b() #0 {\nentry:\n  %1 = load i32, ptr @x\n  ret i32 %1\n}\n"
          "define dso_local i32 @probe__c() #0 !dbg !5 {\nentry:\n  call void @llvm.dbg.value(metadata i32 0)\n  ret i32 0, !dbg !9\n}\n")
    g = read_ir(ir)
    rows.append(("IR 读值", g == {"a": 1, "b": "unknown", "c": 0}))
    rows.append(("处理不当判定", bad_of("pte_young", 1) and not bad_of("pte_young", 0) and bad_of("pte_pfn", 0) and not bad_of("pte_pfn", 1)
                 and bad_of("pte_mkold", 1) and bad_of("pte_swp_clear_exclusive", 1) and bad_of("pte_young", "unknown") is None))
    fake = {"no": 7, "engine": "P1", "sig": "pte_young|pte", "evidence": [{"build": "riscv"}, {"build": "x86_64"}, {"build": "arm64"}],
            "sites": {"provider": {"riscv": ["d"]}, "lift_chains": {"arm64": {"status": "absent"}}},
            "properties": [{"id": "7.1", "text": "t", "predicate": "present", "rank": 1, "n_support": None, "sources": []}],
            "各架构的处理": {"状态": "部分", "内容": "x", "来源": "y"}}
    enc = {"riscv": {"pte_young": {"plain": {"swap": 0, "mig_w": 1}}}, "x86_64": {"pte_young": {"plain": {"swap": "unknown"}}}}
    cs = {c["build"]: c for c in (cell(fake, b, enc) for b in TREES)}
    rows.append(("格子结论", cs["powerpc"]["verdict"] == "不适用" and cs["arm64"]["verdict"] == "不适用" and "不调用" in cs["arm64"]["why"]
                 and cs["x86_64"]["verdict"] == "未知" and cs["riscv"]["verdict"] == "实证" and cs["riscv"]["bad"] == ["plain/mig_w"]))
    global ARCH_OF
    keep = ARCH_OF
    ARCH_OF = dict(keep, x86_64="riscv")                     # pretend two builds of one architecture
    s, a, _ = votes([{"build": "riscv", "verdict": "实证", "bad": []}, {"build": "x86_64", "verdict": "实证", "bad": []},
                     {"build": "arm64", "verdict": "未知"}, {"build": "arm", "verdict": "不适用"}])
    ARCH_OF = keep
    rows.append(("计票：同一架构只投一票，未知和不适用不投", s == ["riscv"] and a == []))
    # amendment 3: only-empty-entry evidence is partial and does not vote for support; mishandling still votes against
    fk2 = dict(fake, sig="pte_swp_exclusive|pte", properties=[dict(fake["properties"][0], predicate="swap_entry")])
    e3 = {"riscv": {"pte_swp_exclusive": {"plain": {"pres_k": "unknown", "pres_kro": "unknown", "none": 0}}},
          "x86_64": {"pte_swp_exclusive": {"plain": {"pres_k": "unknown", "none": 1}}},
          "arm64": {"pte_swp_exclusive": {"plain": {"pres_k": 0, "pres_ro": 0, "none": 0}}}}
    fk2["sites"] = {"provider": {}, "lift_chains": {}}
    c3 = {c["build"]: c for c in (cell(fk2, b, e3) for b in TREES)}
    s3, a3, p3 = votes(list(c3.values()))
    rows.append(("修订 3：只有空项结果记证据不全、不投支持；证据不全但处理不当照样反对；证据全且得当才支持",
                 c3["riscv"]["verdict"] == "实证" and c3["riscv"]["complete"] is False and "present 项" in c3["riscv"]["missing_cats"]
                 and s3 == ["arm64"] and a3 == ["x86_64"] and p3 == ["riscv"]))
    rr = build_row(fake, {})
    rows.append(("全部没有实证时 n_support 为 null", rr["properties"][1]["n_support"] is None))
    ps = rank([{"id": "1.3", "n_support": None}, {"id": "1.2", "n_support": 3}, {"id": "1.1", "hard": True, "n_support": None},
               {"id": "1.4", "n_support": 4}])
    rows.append(("排序：硬约束第一，其余按 n_support，null 在后", [p["id"] for p in ps] == ["1.1", "1.4", "1.2", "1.3"]))
    src = probe_sources("pte_swp_exclusive", "swap_entry")
    src2 = probe_sources("pmd_dirty", "present")
    rows.append(("探针：交换格式接口用 present/空项，present 接口用非 present 项",
                 "pfn_pte(" in src["pte_swp_exclusive__plain"] and "__pte(0)" in src["pte_swp_exclusive__plain"]
                 and "make_writable_migration_entry" in src2["pmd_dirty__plain"] and "swp_entry(0" not in src2["pmd_dirty__plain"]))
    rows.append(("修订 3：两种只读输入都在探针里", "#if defined(PAGE_READONLY)" in src["pte_swp_exclusive__plain"]
                 and "PAGE_KERNEL_RO" in src["pte_swp_exclusive__plain"]))
    ok = all(x[1] for x in rows)
    for n, v in rows:
        print("OK " if v else "BAD", n)
    save("G0", {"pass": ok, "rows": [{"name": n, "ok": v} for n, v in rows]})
    print("G0", ok)
    if not ok:
        sys.exit(1)


# ------------------------------------------------------------------ run + G1 (criteria 三)
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def tree_state():
    return {b: {f: sha(TROOT / t / "out" / f) for f in (".config", "vmlinux")} for b, t in TREES.items()}


def git(*a):
    return subprocess.run(["git", "-C", "/root/repos/linux", *a], capture_output=True, text=True).stdout.strip()


def cfg(p):
    d = {}
    for l in open(p, errors="replace"):
        m = re.match(r"(CONFIG_\w+)=(.*)", l)
        if m:
            d[m.group(1)] = m.group(2)
        m = re.match(r"# (CONFIG_\w+) is not set", l)
        if m:
            d[m.group(1)] = "n"
    return d


def relevant_diff(a, b):
    ca, cb = cfg(a), cfg(b)
    return sorted(k for k in set(ca) | set(cb) if RELEVANT.search(k) and ca.get(k, "n") != cb.get(k, "n"))


def run():
    st0, h0, d0 = tree_state(), git("rev-parse", "HEAD")[:12], len(git("status", "--porcelain").splitlines())
    probe()
    E = json.load(open(HERE / "out" / "encoding.json"))
    enc = E["enc"]
    old = json.load(open(OLD / "table.json", encoding="utf-8"))
    rows = old["rows"]
    new, changes = [], []
    for r in rows:
        if r["engine"] in ("P1", "XV"):
            n = build_row(r, enc)
            for k in ("properties", "各架构的处理"):
                changes.append({"no": r["no"], "field": k, "old": r[k], "new": n[k]})
            new.append(n)
        else:
            new.append(r)
    out = HERE / "out"
    (out / "cards").mkdir(parents=True, exist_ok=True)
    tab = {k: v for k, v in old.items() if k != "rows"}
    tab["note"] = old["note"] + "；perbuild_20261201 给 P1、XV 105 行加逐构建处理（主构建配置探针）、架构效果候选性质和按架构数排序"
    tab["rows"] = new
    json.dump(tab, open(out / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(changes, open(out / "changes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    byno = {r["no"]: r for r in new}
    cards_new = {}
    for p in sorted((OLD / "cards").glob("*.json")):
        c = json.load(open(p, encoding="utf-8"))
        r = byno[c["no"]]
        if r.get("per_build"):
            c["候选性质"] = r["properties"]
            c["逐构建处理"] = r["per_build"]
        cards_new[c["no"]] = c
        json.dump(c, open(out / "cards" / p.name, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    res = {}
    # G1a
    cells = [c for r in new if r.get("per_build") for c in r["per_build"]]
    vc = Counter(c["verdict"] for c in cells)
    two = sum(1 for r in new if r.get("per_build") and (r["properties"][1]["n_support"] or 0) + r["properties"][0]["n_need"] >= 2)
    res["G1a"] = {"cells": len(cells), "verdicts": dict(vc), "rows_with_2plus_arch_evidence": two,
                  "pass": len(cells) == 525 and all(c["verdict"] in ("实证", "未知", "不适用") and c.get("why") for c in cells)}
    # G1b p1dyn
    def v(b, iface, mod, kind):
        try:
            return enc[b][iface][mod][kind]
        except (KeyError, TypeError):
            return "n/a"
    checks = [("S1 arm64 pmd_young(mig_w)=1", v("arm64", "pmd_young", "plain", "mig_w"), 1),
              ("S1 arm64 pmd_dirty(mig_w)=0", v("arm64", "pmd_dirty", "plain", "mig_w"), 0),
              ("S1 riscv pmd_young(mig_w)=0", v("riscv", "pmd_young", "plain", "mig_w"), 0),
              ("S1 riscv pmd_dirty(mig_w)=1", v("riscv", "pmd_dirty", "plain", "mig_w"), 1),
              ("S1 x86_64 pmd_young(mig_w)=0", v("x86_64", "pmd_young", "plain", "mig_w"), 0),
              ("S1 x86_64 pmd_dirty(mig_w)=1", v("x86_64", "pmd_dirty", "plain", "mig_w"), 1),
              ("S2 arm64 pte_mkold 改变 dexcl", v("arm64", "pte_mkold", "plain", "dexcl"), 1),
              ("S2 riscv pte_young(dexcl)=0", v("riscv", "pte_young", "plain", "dexcl"), 0),
              ("S2 x86_64 pte_young(dexcl)=0", v("x86_64", "pte_young", "plain", "dexcl"), 0),
              ("S2 x86_64 pte_mkold 不改变 dexcl", v("x86_64", "pte_mkold", "plain", "dexcl"), 0)]
    bad = [[n, g, w] for n, g, w in checks if g != w]
    expl = {}
    for n, g, w in bad:
        b = n.split()[1]
        expl[n] = relevant_diff(f"/root/work/encprobe/{b}/.config", TROOT / TREES[b] / "out" / ".config")
    res["G1b"] = {"ok": len(checks) - len(bad), "of": len(checks), "mismatch": bad, "config_diff": expl,
                  "pass": all(expl.get(n) for n, _, _ in bad)}
    # G1c encrank overlap
    old_enc = json.load(open(CT / "encrank_20261115" / "encoding.json"))
    same, diff = 0, []
    for b in ("x86_64", "arm64", "riscv", "powerpc"):
        for iface, mods in enc.get(b, {}).items():
            level, acc = iface.split("_", 1)
            acc = "MKOLD" if acc == "mkold" else acc
            for mod, kinds in mods.items():
                if kinds == "unavailable":
                    continue
                for k, val in kinds.items():
                    o = old_enc.get(b, {}).get(level, {}).get(acc, {}).get(mod)
                    ov = o.get(k) if isinstance(o, dict) else None
                    if isinstance(ov, int) and isinstance(val, int):
                        if ov == val:
                            same += 1
                        else:
                            diff.append([b, iface, mod, k, ov, val])
    cdiff = {b: relevant_diff(f"/root/work/encprobe/{b}/.config", TROOT / TREES[b] / "out" / ".config")
             for b in {d[0] for d in diff}}
    arm_d = []
    for iface, mods in enc.get("arm", {}).items():
        level, acc = iface.split("_", 1)
        acc = "MKOLD" if acc == "mkold" else acc
        for mod, kinds in mods.items():
            if kinds == "unavailable":
                continue
            for k, val in kinds.items():
                o = old_enc.get("arm", {}).get(level, {}).get(acc, {}).get(mod)
                ov = o.get(k) if isinstance(o, dict) else None
                if isinstance(ov, int) and isinstance(val, int) and ov != val:
                    arm_d.append([iface, mod, k, ov, val])
    res["G1c"] = {"same": same, "diff": len(diff), "diff_list": diff[:40], "config_diff": {b: v[:30] for b, v in cdiff.items()},
                  "arm_lpae_vs_encrank_arm_diff": len(arm_d), "arm_examples": arm_d[:10],
                  "pass": all(cdiff.get(d[0]) for d in diff)}
    # G1d horizontal differences
    hd = []
    for iface in sorted({c["iface"] for c in cells}):
        per = {}
        for b, mods in ((b, enc.get(b, {}).get(iface)) for b in TREES):
            if not isinstance(mods, dict):
                continue
            for mod, kinds in mods.items():
                if isinstance(kinds, dict):
                    for k, val in kinds.items():
                        bb = bad_of(iface, val)
                        if bb is not None:
                            per.setdefault((mod, k), {})[b] = bb
        diffs = [(mk, d) for mk, d in per.items() if len(d) >= 2 and len(set(d.values())) == 2]
        if diffs:
            mk, d = diffs[0]
            hd.append({"iface": iface, "input": "/".join(mk), "bad_archs": sorted(a for a, x in d.items() if x),
                       "ok_archs": sorted(a for a, x in d.items() if not x), "n_inputs_differing": len(diffs)})
    res["G1d"] = {"ifaces_with_difference": len(hd), "examples": hd, "pass": len(hd) >= 2}
    # G1e
    und = []
    for a, b in zip(rows, new):
        ks = {k for k in set(a) | set(b) if a.get(k) != b.get(k)}
        allowed = {"properties", "各架构的处理", "per_build"} if a["engine"] in ("P1", "XV") else set()
        if not ks <= allowed:
            und.append([a["no"], sorted(ks - allowed)])
    cund = []
    for p in sorted((OLD / "cards").glob("*.json")):
        o = json.load(open(p, encoding="utf-8"))
        n = cards_new[o["no"]]
        ks = {k for k in set(o) | set(n) if o.get(k) != n.get(k)}
        if not ks <= {"候选性质", "逐构建处理"}:
            cund.append([o["no"], sorted(ks)])
    res["G1e"] = {"rows": len(new), "undeclared_row_diffs": und, "undeclared_card_diffs": cund, "changed_rows": len({c["no"] for c in changes}),
                  "pass": len(new) == 301 and not und and not cund and len({c["no"] for c in changes}) == 105}
    st1, h1, d1 = tree_state(), git("rev-parse", "HEAD")[:12], len(git("status", "--porcelain").splitlines())
    res["G1f"] = {"trees_same": st0 == st1, "head": [h0, h1], "status_lines": [d0, d1],
                  "pass": st0 == st1 and h0 == h1 == "df2908090cda" and d0 == d1 == 0}
    res["G1_pass"] = all(res[k]["pass"] for k in ("G1a", "G1b", "G1c", "G1d", "G1e", "G1f"))
    for k, val in res.items():
        save(k, val)
    write_md(out, new, enc, res)
    print(json.dumps({k: ({x: y for x, y in val.items() if x not in ("diff_list", "examples", "arm_examples")} if isinstance(val, dict) else val)
                      for k, val in res.items()}, ensure_ascii=False)[:3000])


def write_md(out, rows, enc, res):
    rs = [r for r in rows if r.get("per_build")]
    L = ["# 逐构建处理（perbuild_20261201）", "", f"P1、XV 共 {len(rs)} 行 × 5 构建。格子结论：{res['G1a']['verdicts']}。", "",
         "## 各接口在 5 个主构建上对域外输入的处理", "", "| 接口 | 行数 | 处理得当 | 处理不当 | 未知/编不过 |", "|---|---|---|---|---|"]
    by = {}
    for r in rs:
        by.setdefault(leaf_of(r), []).append(r)
    for iface, lst in sorted(by.items(), key=lambda x: -len(x[1])):
        ok, bad, unk = set(), set(), set()
        for b in TREES:
            mods = enc.get(b, {}).get(iface)
            if not isinstance(mods, dict) or all(x == "unavailable" for x in mods.values()):
                unk.add(b)
                continue
            vals = [bad_of(iface, v) for m in mods.values() if isinstance(m, dict) for v in m.values()]
            vals = [x for x in vals if x is not None]
            (unk if not vals else bad if any(vals) else ok).add(b)
        L.append(f"| `{iface}` | {len(lst)} | {'、'.join(sorted(ok)) or '—'} | {'、'.join(sorted(bad)) or '—'} | {'、'.join(sorted(unk)) or '—'} |")
    L += ["", "## 每行的候选性质（前 20 行示例）", "", "| no | 接口 | 硬约束需要的架构（n_need） | 架构效果支持数 | 反对 |", "|---|---|---|---|---|"]
    for r in rs[:20]:
        p1, p2 = r["properties"][0], r["properties"][1]
        L.append(f"| {r['no']} | {leaf_of(r)} | {p1['n_need']}（{'、'.join(p1['need_archs']) or '—'}） | {p2['n_support']} | {'、'.join(p2['against_archs']) or '—'} |")
    (out / "table.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def save(key, val):
    p = HERE / "result.json"
    r = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    r[key] = val
    json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    {"g0": g0, "probe": probe, "run": run}[sys.argv[1]]()
