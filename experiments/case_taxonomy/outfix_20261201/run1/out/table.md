# 正式主表（outfix_20261201：改正三处模板错误，加结构化字段）

共 301 行。改动 59 处（见 `changes.json`）。

| 检查 | 行数 | 有使用点 | 可直接交付 | 路径：已证明满足 / 可能不满足 / 未知 |
|---|---|---|---|---|
| CTX | 3 | 3 | 3 | 0 / 0 / 3 |
| EC | 40 | 37 | 37 | 0 / 0 / 40 |
| ORD | 58 | 58 | 58 | 0 / 0 / 58 |
| P1 | 51 | 51 | 51 | 0 / 0 / 51 |
| TLB | 4 | 0 | 0 | 0 / 0 / 4 |
| WK | 4 | 0 | 0 | 0 / 0 / 4 |
| WS | 78 | 78 | 78 | 0 / 0 / 78 |
| WT | 8 | 5 | 5 | 0 / 1 / 7 |
| XA | 1 | 1 | 1 | 0 / 0 / 1 |
| XV | 54 | 43 | 43 | 2 / 0 / 52 |

## 有缺口的行

| no | 检查 | 原因 |
|---|---|---|
| 118 | XV | 包装 pmd_mkwrite 定义体（arch/riscv/include/asm/pgtable.h:856）里没找到 pmd_mkwrite_novma( |
| 140 | XV | 包装 maybe_mkwrite 定义体（include/linux/mm.h:2033）里没找到 pte_mkwrite_novma( |
| 143 | XV | 包装 swap_pte_batch 定义体（mm/internal.h:524）里没找到 pte_swp_exclusive( |
| 144 | XV | 包装 swap_pte_batch 定义体（mm/internal.h:524）里没找到 pte_swp_exclusive( |
| 150 | XV | 包装 pte_mkwrite 定义体（arch/riscv/include/asm/pgtable.h:450）里没找到 pte_mkwrite_novma( |
| 151 | XV | 包装 get_and_clear_ptes 定义体（include/linux/pgtable.h:910）里没找到 pte_young( |
| 152 | XV | 包装 clear_flush_young_ptes_notify 定义体（mm/internal.h:1565）里没找到 pte_mkold( |
| 153 | XV | 包装 pmdp_clear_flush_young_notify 定义体（mm/internal.h:1576）里没找到 pmd_mkold( |
| 162 | XV | 包装 pmdp_test_and_clear_young 定义体（arch/riscv/include/asm/pgtable.h:1020）里没找到 pmd_mkold( |
| 163 | XV | 包装 pmdp_test_and_clear_young_notify 定义体（mm/internal.h:1596）里没找到 pmd_mkold( |
| 164 | XV | 包装 test_and_clear_young_ptes_notify 定义体（mm/internal.h:1586）里没找到 pte_mkold( |
| 169 | EC | 没有公共消费者证据 |
| 187 | EC | 没有公共消费者证据 |
| 200 | EC | 没有公共消费者证据 |
| 205 | TLB | 改动后的映射在哪里被使用没有追 |
| 206 | TLB | 改动后的映射在哪里被使用没有追 |
| 207 | TLB | 改动后的映射在哪里被使用没有追 |
| 208 | TLB | 改动后的映射在哪里被使用没有追 |
| 209 | WK | 默认效果被谁依赖没有追 |
| 210 | WK | 默认效果被谁依赖没有追 |
| 211 | WK | 默认效果被谁依赖没有追 |
| 218 | WT | 依赖操作里没有可定位的使用行 |
| 219 | WT | 依赖操作里没有可定位的使用行 |
| 221 | WT | 依赖操作里没有可定位的使用行 |
| 222 | WK | 默认效果被谁依赖没有追 |
