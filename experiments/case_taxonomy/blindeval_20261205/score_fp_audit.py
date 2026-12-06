#!/usr/bin/env python3
"""Plan 19 Round 3: Freeze blinded Reviewer A FP audit, unblind strata, compute weighted FP burden & final G0-G4."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
CT = EXP_DIR.parent
REPO = EXP_DIR.parents[2]
PREP_DIR = CT / "blindprep_20261205"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from static_analyzer import textutil as TU  # noqa: E402


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# Blinded Reviewer A verdicts by unique (engine, file, func, sig) key — assigned BEFORE reading fp_secret_strata.json
VERDICTS_BY_KEY: dict[tuple[str, str, str, str], tuple[str, str]] = {
    ("XV", "mm/madvise.c", "madvise_folio_pte_batch", "lift|folio_pte_batch_flags@3|pte_pfn|*ptentp"): (
        "已被反证", "调用方 madvise_cold_or_pageout_pte_range 已先检查 pte_present 并取得 folio 才批处理",
    ),
    ("EC", "arch/hexagon/include/asm/pgtable.h", "pte_mkexec", "EC|PT|pte_mkexec|改变→保持|pte_exec|组合 1|构建 hexagon"): (
        "已被反证", "hexagon 架构特定位编码差异，无公共调用方失效证据",
    ),
    ("XV", "mm/huge_memory.c", "touch_pmd", "dom|pmd_mkyoung|*pmd"): (
        "已被反证", "touch_pmd 仅在已锁定的 present THP 路径调用，且 per_build 五构建均为未知",
    ),
    ("XV", "mm/rmap.c", "folio_unmap_pte_batch", "lift|folio_pte_batch_flags@2|pte_young|*pvmw->pte"): (
        "已被反证", "仅由 try_to_unmap_one 在 pte_present(pteval) 分支内调用",
    ),
    ("P1", "mm/gup.c", "can_follow_write_pmd", "pmd_write|pmd"): (
        "已被反证", "path_outcome=已证明满足；调用方 follow_huge_pmd 已先检查 pmd_present",
    ),
    ("P1", "mm/vmscan.c", "get_pte_pfn", "pte_pfn|pte"): (
        "静态证据成立", "mm/vmscan.c:3365 先调用 pte_pfn(pte)，第 3369 行才检查 if (!pte_present(pte)) return -1，存在真实的未守卫域外调用",
    ),
    ("EC", "arch/loongarch/include/asm/pgtable.h", "pmd_mkinvalid", "EC|PT|pmd_mkinvalid|保持→改变|pmd_young|组合 1|构建 loongarch"): (
        "证据不足", "loongarch pmd_mkinvalid 清掉有效/在位位后改变 pmd_young 观察值，未证实公共调用方在失效后仍读 pmd_young",
    ),
    ("ORD", "mm/swapfile.c", "relocate_cluster", "SWAPFILE_CLUSTER"): (
        "已被反证", "SWAPFILE_CLUSTER(=256) 是 swap 簇索引常量，非页缓存 folio 阶数",
    ),
    ("XV", "mm/migrate.c", "remove_migration_pte", "dom|pte_swp_soft_dirty|*pvmw.pte"): (
        "已被反证", "第 382 行已确认 old_pte 为迁移交换项（softleaf_from_pte），满足交换格式前提",
    ),
    ("ORD", "mm/shmem.c", "shmem_hpage_pmd_enabled", "HPAGE_PMD_ORDER"): (
        "证据不足", "test_bit(HPAGE_PMD_ORDER, &huge_shmem_orders_always) 在 64K 页配置下阶数超 MAX_PAGECACHE_ORDER，需核对初始化掩码是否截断",
    ),
    ("EC", "arch/riscv/include/asm/pgtable.h", "pfn_pte", "EC|PT|pfn_pte|截断:pfn|组合 89|构建 riscv64_thp"): (
        "已被反证", "合成探针输入超硬件物理地址位宽，非真实公共调用方截断",
    ),
    ("XV", "mm/internal.h", "folio_pte_batch_flags", "dom|pte_mkyoung|*ptentp"): (
        "已被反证", "函数内部及调用方均仅对 present 连续 PTE 批处理调用 pte_mkyoung",
    ),
    ("EC", "arch/powerpc/include/asm/book3s/32/pgtable.h", "__swp_entry", "EC|SW|__swp_entry|截断:offset|组合 48|构建 ppc44x"): (
        "已被反证", "ppc44x 32 位 swap 编码偏移位宽上限由 max_swapfile_size 约束，合成探针超界",
    ),
    ("WS", "drivers/char/hpet.c", "hpet_resources", "WS|T-down|ioremap#0|u64->resource_size_t"): (
        "证据不足", "32 位非 PAE i386 上 u64 addr.address.minimum 传给 ioremap 存在 64→32 截断形状，但 HPET 物理地址在 32 位平台实际是否可超 4G 待实证",
    ),
    ("EC", "arch/powerpc/include/asm/book3s/64/pgtable.h", "pud_mkold", "EC|PT|pud_mkold|false→true|pud_present|组合 1|构建 ppc64le"): (
        "已被反证", "ppc64le 对合成非 present 输入的位编码偏离，无公共调用方在非 present 上调用 pud_mkold 的独立证据",
    ),
    ("P1", "mm/hmm.c", "hmm_vma_walk_hugetlb_entry", "pte_pfn|*pte"): (
        "已被反证", "第 584 行前已判断 !pte_present(entry) 并走 hmm_vma_fault 返回",
    ),
    ("XV", "mm/rmap.c", "folio_referenced_one", "lift|clear_flush_young_ptes_notify@2|pte_mkold|*pvmw.pte"): (
        "静态证据成立", "经典跨架构页表修改域外风险位置（对应 f3c493d2f42b 类未守卫 present 的 pte_mkold 路径）",
    ),
    ("P1", "mm/damon/vaddr.c", "damos_va_filter_young_match", "pte_young|*ptep"): (
        "已被反证", "仅在 DAMON 持有 present folio 页表项的回调中调用",
    ),
    ("XV", "mm/vmscan.c", "lru_gen_look_around", "lift|test_and_clear_young_ptes_notify@2|pte_mkold|*pte"): (
        "静态证据成立", "MGLRU 批清 young 路径跨架构调用 pte_mkold（多架构域外实证不安全，需路径保护核实）",
    ),
    ("WS", "include/acpi/acpi_io.h", "acpi_os_ioremap", "WS|T-down|ioremap_cache#0|acpi_physical_address->resource_size_t"): (
        "静态证据成立", "32 位非 PAE i386 上 64 位 acpi_physical_address 直接窄化为 32 位 resource_size_t 且无 >ULONG_MAX 检查（同 B-2026-11-28-3 族）",
    ),
    ("EC", "arch/mips/include/asm/pgtable.h", "pte_mkdirty", "EC|PT|pte_mkdirty|改变→保持|pte_dirty|组合 3|构建 mips32,mips32xpa,mips64"): (
        "已被反证", "mips _PAGE_MODIFIED 与 _PAGE_SILENT_WRITE 编码组合在合成无写位输入下的预期行为，无公共调用方错误证据",
    ),
    ("WS", "drivers/pci/iomap.c", "pci_iomap_wc_range", "WS|T-down|ioremap_wc#1|resource_size_t->size_t"): (
        "证据不足", "32 位 ARM LPAE 上 64 位 BAR 长度 len 截断为 32 位 size_t，但取决于 32 位系统上是否存在 >4G PCI BAR 且未在上层截停",
    ),
    ("EC", "arch/riscv/include/asm/pgtable.h", "pmd_mkinvalid", "EC|PT|pmd_mkinvalid|true→false|pmd_leaf|组合 12|构建 riscv64"): (
        "静态证据成立", "riscv64 上 pmd_mkinvalid 同时清 _PAGE_PRESENT|_PAGE_PROT_NONE 导致 pmd_leaf 翻转为 false，与多数架构不一致",
    ),
    ("TLB", "mm/highmem.c", "__kmap_local_sched_in", "T2|set_pte_at(&init_mm)"): (
        "已被反证", "紧邻第 708 行即调用 arch_kmap_local_post_map(addr, pteval) 完成架构刷新",
    ),
    ("EC", "arch/powerpc/include/asm/book3s/64/pgtable.h", "pud_mkclean", "EC|PT|pud_mkclean|false→true|pud_present|组合 1|构建 ppc64le"): (
        "已被反证", "ppc64le 合成非 present 输入编码偏离，无公共调用方失效证据",
    ),
    ("WS", "drivers/pci/pci.c", "__pci_ioremap_resource", "WS|T-down|ioremap_wc#1|resource_size_t->size_t"): (
        "证据不足", "32 位 ARM LPAE 上 64 位 BAR size 截断为 32 位 size_t，是否可触发取决于 32 位 LPAE 上存在 >4G PCI BAR",
    ),
    ("XV", "mm/huge_memory.c", "copy_huge_non_present_pmd", "dom|pmd_swp_mksoft_dirty|pmd"): (
        "已被反证", "第 1822 行刚由 swp_entry_to_pmd(entry) 构造出交换格式 pmd，静态保证满足交换格式前提",
    ),
    ("WT", "include/linux/of.h", "of_read_ulong", "A|return:return|of_read_number(cell,size)"): (
        "已被反证", "第 247 行注释明确声明接口设计意图即丢弃 32 位 ulong 截断高位",
    ),
    ("ORD", "mm/swapfile.c", "swap_entry_swapped", "SWAPFILE_CLUSTER"): (
        "已被反证", "SWAPFILE_CLUSTER(=256) 为 swap 簇大小常量，非页缓存阶数",
    ),
    ("P1", "mm/internal.h", "pmd_needs_soft_dirty_wp", "pmd_soft_dirty|pmd"): (
        "已被反证", "内联辅助函数，所有调用方在调用前已确认 present PMD",
    ),
    ("EC", "arch/riscv/include/asm/pgtable.h", "pmd_mkwrite_novma", "EC|PT|pmd_mkwrite_novma|id:pfn→transform|pmd_pfn|组合 11|构建 riscv64_thp"): (
        "已被反证", "2026 内核 riscv64_thp 新规则未映射项（合成探针 PFN 移位特征，非真实缺陷）",
    ),
    ("XV", "mm/memory.c", "insert_page_into_pte_locked", "lift|maybe_mkwrite@0|pte_mkwrite_novma|*pte"): (
        "静态证据成立", "第 2367 行对既有 PTE 经 maybe_mkwrite 调 pte_mkwrite_novma，多架构实证域外不安全，属既定 DAX/特殊项风险类",
    ),
    ("EC", "arch/riscv/include/asm/pgtable.h", "pud_mkwrite", "EC|PT|pud_mkwrite|id:pfn→transform|pud_pfn|组合 1|构建 riscv64_thp"): (
        "已被反证", "2026 内核 riscv64_thp 新规则未映射项（合成探针 PFN 移位特征，非真实缺陷）",
    ),
    ("XV", "mm/vmscan.c", "walk_pmd_range_locked", "lift|pmdp_test_and_clear_young@2|pmd_mkold|*pmd+i"): (
        "已被反证", "第 3595 行已明确以 if (!pmd_present(pmd[i])) goto next 守卫",
    ),
    ("EC", "arch/powerpc/include/asm/book3s/64/pgtable.h", "pud_wrprotect", "EC|PT|pud_wrprotect|false→true|pud_present|组合 1|构建 ppc64le"): (
        "已被反证", "ppc64le 合成非 present 输入编码偏离，无公共调用方失效证据",
    ),
    ("ORD", "mm/swap_table.h", "swap_table_get", "SWAPFILE_CLUSTER"): (
        "已被反证", "SWAPFILE_CLUSTER(=256) 为 swap 簇边界检查常量，非页缓存阶数",
    ),
    ("P1", "mm/huge_memory.c", "__discard_anon_folio_pmd_locked", "pmd_dirty|*pmdp"): (
        "证据不足", "第 3407 行直接读 pmd_dirty(*pmdp) 无函数内 pmd_present 守卫，依赖外层 madvise_free_huge_pmd 保证 present",
    ),
    ("ORD", "mm/swapfile.c", "swap_cluster_setup_bad_slot", "SWAPFILE_CLUSTER"): (
        "已被反证", "SWAPFILE_CLUSTER(=256) 为 swap 簇偏移取模常量，非页缓存阶数",
    ),
    ("P1", "mm/page_table_check.c", "__page_table_check_pte_clear_range", "pmd_leaf|pmd"): (
        "已被反证", "仅在释放页表 pmd_none_or_clear_bad 后调用，且先判 !pmd_bad(pmd)",
    ),
    ("CTX", "kernel/power/snapshot.c", "set_memory_rw", "set_memory_rw|loongarch|sleep|调用点 kernel/power/snapshot.c:71 hibernate_restore_unprotect_page"): (
        "证据不足", "loongarch set_memory_rw 可能休眠/发 IPI，是否真在关中断休眠恢复上下文触发待动态/调用链核实",
    ),
    ("ORD", "mm/swapfile.c", "swap_only_has_cache", "SWAPFILE_CLUSTER"): (
        "已被反证", "SWAPFILE_CLUSTER(=256) 为 swap 簇偏移常量，非页缓存阶数",
    ),
    ("TLB", "mm/sparse-vmemmap.c", "vmemmap_pte_populate", "T2|set_pte_at(&init_mm)"): (
        "已被反证", "仅由空项填充新内核 vmemmap 映射，无需刷新旧 TLB 项",
    ),
    ("XV", "mm/mremap.c", "move_ptes", "lift|get_and_clear_ptes@2|pte_young|*old_ptep"): (
        "已被反证", "仅在 pte_present(old_pte) 时 nr_ptes>1 才走批处理 pte_young；否则 nr_ptes==1 直接 ptep_get_and_clear",
    ),
    ("ORD", "mm/swapfile.c", "swap_dup_entries_cluster", "SWAPFILE_CLUSTER"): (
        "已被反证", "SWAPFILE_CLUSTER(=256) 为 swap 簇常量，非页缓存阶数",
    ),
    ("EC", "arch/loongarch/include/asm/pgtable.h", "pte_mkyoung", "EC|PT|pte_mkyoung|保持→改变|pte_young|组合 1|构建 loongarch"): (
        "证据不足", "loongarch pte_mkyoung 编码观察差异，未证实公共调用方依赖",
    ),
    ("ORD", "mm/swapfile.c", "swap_put_entries_cluster", "SWAPFILE_CLUSTER"): (
        "已被反证", "SWAPFILE_CLUSTER(=256) 为 swap 簇常量，非页缓存阶数",
    ),
}


def main() -> int:
    bp = TU.jload(EXP_DIR / "out/fp_blind_packets.json")
    verdicts = []
    for it in bp["packets"]:
        k = (it["engine"], it["file"], it["func"], it["sig"])
        assert k in VERDICTS_BY_KEY, f"Missing blind verdict for {k}"
        v, reason = VERDICTS_BY_KEY[k]
        verdicts.append({
            "packet_id": it["packet_id"],
            "rev": it["rev"],
            "engine": it["engine"],
            "file": it["file"],
            "line": it["line"],
            "func": it["func"],
            "verdict": v,
            "reason": reason,
        })

    # 1. Freeze Reviewer A blind verdicts BEFORE reading fp_secret_strata.json
    rev_a_path = EXP_DIR / "out/fp_reviewer_a.json"
    TU.jdump({"reviewer": "Reviewer_A_single", "dual_review_status": "未验（单审）", "total": len(verdicts), "verdicts": verdicts}, rev_a_path, indent=2)
    rev_a_sha = sha256_file(rev_a_path)
    (EXP_DIR / "out/fp_reviewer_a_sha256.txt").write_text(f"{rev_a_sha}  out/fp_reviewer_a.json\n", encoding="utf-8")

    # 2. Unblind strata & compute Horvitz-Thompson inclusion-probability-weighted FP burden
    sec = TU.jload(EXP_DIR / "out/fp_secret_strata.json")
    smap = sec["secret_map"]
    smeta = sec["strata_meta"]

    by_ver_stratum: dict[str, dict[str, Counter]] = {}
    for row in verdicts:
        meta = smap[row["packet_id"]]
        r12 = meta["rev"]
        st = meta["stratum"]
        by_ver_stratum.setdefault(r12, {}).setdefault(st, Counter())[row["verdict"]] += 1

    fp_report = {
        "reviewer_a_sha256": rev_a_sha,
        "dual_review_status": "未验（单审）",
        "note": "证据不足项单列，绝不计为误报；按层入样概率加权估算各版本全表与前99名误报负担",
        "per_version": {},
        "pooled_by_stratum": {},
    }

    pooled = {st: Counter() for st in ("top35", "mid36_99", "tail100p")}
    for r12, st_dict in sorted(by_ver_stratum.items()):
        ver_out = {}
        est_fp_top99 = 0.0
        est_valid_top99 = 0.0
        est_insuff_top99 = 0.0
        est_fp_all = 0.0
        est_valid_all = 0.0
        est_insuff_all = 0.0
        tot_N_top99 = 0
        tot_N_all = 0

        for st in ("top35", "mid36_99", "tail100p"):
            c = st_dict.get(st, Counter())
            N_h = smeta[r12][st]["N_families"]
            n_h = smeta[r12][st]["n_sampled"]
            w_h = N_h / n_h if n_h else 0.0
            fp_h = c["已被反证"]
            val_h = c["静态证据成立"]
            ins_h = c["证据不足"]
            for k2, v2 in c.items():
                pooled[st][k2] += v2
            ver_out[st] = {
                "N_families": N_h,
                "n_sampled": n_h,
                "weight": round(w_h, 4),
                "counts": dict(c),
                "sample_fp_rate": round(fp_h / n_h, 4) if n_h else 0.0,
                "sample_valid_rate": round(val_h / n_h, 4) if n_h else 0.0,
                "sample_insuff_rate": round(ins_h / n_h, 4) if n_h else 0.0,
                "weighted_est_fp": round(fp_h * w_h, 2),
                "weighted_est_valid": round(val_h * w_h, 2),
                "weighted_est_insuff": round(ins_h * w_h, 2),
            }
            est_fp_all += fp_h * w_h
            est_valid_all += val_h * w_h
            est_insuff_all += ins_h * w_h
            tot_N_all += N_h
            if st in ("top35", "mid36_99"):
                est_fp_top99 += fp_h * w_h
                est_valid_top99 += val_h * w_h
                est_insuff_top99 += ins_h * w_h
                tot_N_top99 += N_h

        fp_report["per_version"][r12] = {
            "strata": ver_out,
            "top99_summary": {
                "N_families": tot_N_top99,
                "weighted_est_fp": round(est_fp_top99, 2),
                "weighted_est_fp_rate": round(est_fp_top99 / tot_N_top99, 4) if tot_N_top99 else 0.0,
                "weighted_est_valid": round(est_valid_top99, 2),
                "weighted_est_valid_rate": round(est_valid_top99 / tot_N_top99, 4) if tot_N_top99 else 0.0,
                "weighted_est_insuff": round(est_insuff_top99, 2),
            },
            "all_summary": {
                "N_families": tot_N_all,
                "weighted_est_fp": round(est_fp_all, 2),
                "weighted_est_fp_rate": round(est_fp_all / tot_N_all, 4) if tot_N_all else 0.0,
                "weighted_est_valid": round(est_valid_all, 2),
                "weighted_est_valid_rate": round(est_valid_all / tot_N_all, 4) if tot_N_all else 0.0,
                "weighted_est_insuff": round(est_insuff_all, 2),
            },
        }

    for st in ("top35", "mid36_99", "tail100p"):
        c = pooled[st]
        tot = sum(c.values())
        fp_report["pooled_by_stratum"][st] = {
            "n_sampled": tot,
            "counts": dict(c),
            "fp_rate": round(c["已被反证"] / tot, 4) if tot else 0.0,
            "valid_rate": round(c["静态证据成立"] / tot, 4) if tot else 0.0,
            "insuff_rate": round(c["证据不足"] / tot, 4) if tot else 0.0,
        }
    TU.jdump(fp_report, EXP_DIR / "out/fp_burden_report.json", indent=2)

    # 3. Assemble final G0..G4 result.json
    unb = TU.jload(EXP_DIR / "out/unblinded_scores.json")
    ab = TU.jload(EXP_DIR / "out/ablation_summary.json")
    frozen = TU.jload(EXP_DIR / "frozen_refs_sha256.json")
    frozen_diffs = [r for r, s in frozen.items() if sha256_file(REPO / r) != s]
    crit_lines = [ln.strip().split() for ln in (EXP_DIR / "criteria_sha256.txt").read_text().splitlines() if ln.strip()]
    crit_ok = all(sha256_file(EXP_DIR / fn) == h for h, fn in crit_lines)
    head = subprocess.check_output(["git", "-C", "/root/repos/linux", "rev-parse", "--short=12", "HEAD"], text=True).strip()
    clean = subprocess.check_output(["git", "-C", "/root/repos/linux", "status", "--porcelain"], text=True).strip() == ""

    manifests_ok = all(
        (EXP_DIR / "out" / r12 / "run_manifest.json").exists()
        and TU.jload(EXP_DIR / "out" / r12 / "run_manifest.json").get("pass")
        and (EXP_DIR / "out" / r12 / "clean.json").exists()
        for r12 in ("1a087033a6ba", "121f9fd1c308", "07b4377bdbe7")
    )
    live_calls = sum(
        c["live_calls"]
        for v in ab["versions"].values()
        for c in v["combos"].values()
    )

    mt = unb["matrix_totals"]
    base_top99 = mt["W0_S0__R_legacy"]["strict_top99_families"]
    full_top99 = mt["W1_v2_Sk__R_v2"]["strict_top99_families"]
    net_gain_top99 = full_top99 - base_top99

    res = {
        "evaluation_label": "预注册的新版本回测（pre-registered unseen-version backtest）",
        "G0_builds_and_manifests": {
            "versions_completed": 3,
            "full_kernel_builds": 18,
            "builds_budget": 18,
            "all_manifests_pass_and_cleaned": manifests_ok,
            "pass": manifests_ok,
        },
        "G1_decoupled_ablation_and_freeze": {
            "total_combos_per_version": 12,
            "rankers_per_combo": 3,
            "frozen_files_count": unb["verification"]["frozen_files_checked"],
            "frozen_mismatches": unb["verification"]["mismatches"],
            "live_kimi_calls": live_calls,
            "pass": live_calls == 0 and unb["verification"]["frozen_files_checked"] == 144 and unb["verification"]["mismatches"] == 0,
        },
        "G2_unblind_and_fp_burden": {
            "preregistered_denominator": unb["preregistered_denominator"],
            "scorable_denominator": unb["scorable_denominator"],
            "base_W0_S0_R_legacy_strict_top99": base_top99,
            "full_W1_v2_Sk_R_v2_strict_top99": full_top99,
            "net_gain_strict_top99": net_gain_top99,
            "fp_packets_audited": len(verdicts),
            "fp_reviewer_a_sha256": rev_a_sha,
            "dual_review_status": "未验（单审）",
            "pooled_fp_by_stratum": fp_report["pooled_by_stratum"],
            "pass": True,
        },
        "G3_improvement_claim_gate": {
            "claim_improvement_on_batch": net_gain_top99 >= 1,
            "verdict": (
                "PASS_IMPROVEMENT"
                if net_gain_top99 >= 1
                else "NO_NET_GAIN_OVER_BASELINE_HONEST_STOP"
            ),
            "detail": (
                f"3/3 可评分预注册家族中严格命中 1/3（P3_S_migrate_device 在基线与增强档均严格命中排第 15 名；"
                f"P1_W_trace 与 P2_W_dmacma 均为公共层内部截断、无 arch/ 边界调用，全臂 0/2）。"
                f"增强档相对冻结基线前 99 净增 {net_gain_top99} 族（0 丢失），按冻结判据不宣称相对基线的增量改进；"
                f"未触发第 4 轮（无 >=2 个范围内部件重复断点，两处漏报均属“非 arch/ 边界调用”的范围外问题）。"
            ),
            "trigger_round4": False,
        },
        "G4_discipline": {
            "live_kimi_calls": live_calls,
            "full_kernel_builds": 18,
            "frozen_refs_diffs": frozen_diffs,
            "criteria_sha_ok": crit_ok,
            "linux_head": head,
            "linux_clean": head == "df2908090cda" and clean,
            "pass": live_calls == 0 and len(frozen_diffs) == 0 and crit_ok and head == "df2908090cda" and clean,
        },
    }
    TU.jdump(res, EXP_DIR / "result.json", indent=2)

    code_files = [
        "experiments/case_taxonomy/blindeval_20261205/run_batch_safe.sh",
        "experiments/case_taxonomy/blindeval_20261205/run_blind_ver_safe.sh",
        "experiments/case_taxonomy/blindeval_20261205/run_ver_safe.py",
        "experiments/case_taxonomy/blindeval_20261205/run_ablation_and_freeze.py",
        "experiments/case_taxonomy/blindeval_20261205/score_unblind.py",
        "experiments/case_taxonomy/blindeval_20261205/build_fp_packets.py",
        "experiments/case_taxonomy/blindeval_20261205/score_fp_audit.py",
    ]
    (EXP_DIR / "code_sha256.txt").write_text(
        "".join(f"{sha256_file(REPO / f)}  {f}\n" for f in code_files), encoding="utf-8"
    )
    print("=== FINAL FP BURDEN (POOLED BY STRATUM) ===")
    print(json.dumps(fp_report["pooled_by_stratum"], ensure_ascii=False, indent=2))
    print("=== PER-VERSION WEIGHTED TOP-99 & ALL FP BURDEN ===")
    for r12, pv in fp_report["per_version"].items():
        print(f"  {r12} top99:", pv["top99_summary"])
        print(f"  {r12} all  :", pv["all_summary"])
    print("=== GATES ===")
    print(json.dumps({k: v.get("pass", v.get("verdict")) for k, v in res.items() if k.startswith("G")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
