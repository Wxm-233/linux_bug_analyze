# 逐构建处理（perbuild_20261201）

P1、XV 共 105 行 × 5 构建。格子结论：{'实证': 347, '未知': 75, '不适用': 103}。

## 各接口在 5 个主构建上对域外输入的处理

| 接口 | 行数 | 处理得当 | 处理不当 | 未知/编不过 |
|---|---|---|---|---|
| `pte_pfn` | 18 | powerpc | arm、x86_64 | arm64、riscv |
| `pte_swp_soft_dirty` | 8 | arm、arm64、powerpc、riscv、x86_64 | — | — |
| `pmd_uffd` | 7 | arm64、powerpc | x86_64 | arm、riscv |
| `pmd_dirty` | 5 | arm64、powerpc | riscv、x86_64 | arm |
| `pte_young` | 5 | powerpc、x86_64 | arm、arm64、riscv | — |
| `pte_dirty` | 5 | arm、arm64、powerpc | riscv、x86_64 | — |
| `pte_swp_exclusive` | 5 | arm、arm64、powerpc、riscv、x86_64 | — | — |
| `pmd_leaf` | 4 | arm64、riscv、x86_64 | powerpc | arm |
| `pmd_young` | 3 | powerpc、riscv、x86_64 | arm64 | arm |
| `pte_uffd` | 3 | arm、arm64、powerpc | x86_64 | riscv |
| `pmd_soft_dirty` | 3 | arm64、riscv、x86_64 | powerpc | arm |
| `pmd_swp_soft_dirty` | 3 | arm、arm64、powerpc、riscv、x86_64 | — | — |
| `pte_mkold` | 3 | powerpc、x86_64 | arm、arm64、riscv | — |
| `pmd_mkold` | 3 | powerpc、riscv、x86_64 | arm64 | arm |
| `pmd_write` | 2 | arm64、riscv | powerpc | arm、x86_64 |
| `pmd_pfn` | 2 | powerpc | riscv、x86_64 | arm、arm64 |
| `pte_write` | 2 | arm64、riscv | arm、powerpc | x86_64 |
| `pte_soft_dirty` | 2 | arm、arm64、riscv、x86_64 | powerpc | — |
| `pte_swp_clear_exclusive` | 2 | arm、arm64、powerpc、riscv、x86_64 | — | — |
| `pmd_mkyoung` | 2 | arm64 | powerpc、riscv、x86_64 | arm |
| `pmd_swp_mksoft_dirty` | 2 | arm、arm64、riscv、x86_64 | powerpc | — |
| `pmd_swp_mkuffd` | 2 | arm、powerpc | arm64、x86_64 | riscv |
| `pte_mkwrite_novma` | 2 | arm | arm64、powerpc、riscv、x86_64 | — |
| `pte_special` | 1 | arm、arm64、powerpc、x86_64 | riscv | — |
| `pmd_special` | 1 | arm64、powerpc、x86_64 | riscv | arm |
| `pte_mkuffd` | 1 | arm、powerpc、x86_64 | arm64 | riscv |
| `pte_swp_clear_soft_dirty` | 1 | arm、arm64、powerpc、riscv、x86_64 | — | — |
| `pmd_mkwrite_novma` | 1 | — | arm64、powerpc、riscv、x86_64 | arm |
| `pte_mkclean` | 1 | arm、powerpc | arm64、riscv、x86_64 | — |
| `pte_clear_soft_dirty` | 1 | arm、arm64、riscv、x86_64 | powerpc | — |
| `pte_wrprotect` | 1 | x86_64 | arm、arm64、powerpc、riscv | — |
| `pte_mkyoung` | 1 | — | arm、arm64、powerpc、riscv、x86_64 | — |
| `pte_mkdirty` | 1 | x86_64 | arm、arm64、powerpc、riscv | — |
| `pte_clear_uffd` | 1 | arm、arm64、powerpc | x86_64 | riscv |
| `pte_swp_mkuffd` | 1 | arm、powerpc | arm64、x86_64 | riscv |

## 每行的候选性质（前 20 行示例）

| no | 接口 | 硬约束需要的架构（n_need） | 架构效果支持数 | 反对 |
|---|---|---|---|---|
| 59 | pmd_dirty | 2（riscv、x86_64） | 2 | riscv、x86_64 |
| 60 | pmd_young | 1（arm64） | 3 | arm64 |
| 61 | pte_uffd | 1（x86_64） | 1 | x86_64 |
| 62 | pmd_uffd | 1（x86_64） | 1 | x86_64 |
| 64 | pmd_uffd | 1（x86_64） | 1 | x86_64 |
| 65 | pte_young | 3（arm、arm64、riscv） | 2 | arm、arm64、riscv |
| 66 | pmd_young | 1（arm64） | 3 | arm64 |
| 67 | pmd_write | 1（powerpc） | 2 | powerpc |
| 68 | pmd_write | 1（powerpc） | 2 | powerpc |
| 69 | pte_pfn | 2（arm、x86_64） | 1 | arm、x86_64 |
| 70 | pte_pfn | 1（x86_64） | 1 | x86_64 |
| 71 | pmd_pfn | 2（riscv、x86_64） | 1 | riscv、x86_64 |
| 72 | pmd_dirty | 2（riscv、x86_64） | 2 | riscv、x86_64 |
| 73 | pmd_uffd | 1（x86_64） | 1 | x86_64 |
| 74 | pmd_uffd | 1（x86_64） | 1 | x86_64 |
| 75 | pmd_uffd | 1（x86_64） | 1 | x86_64 |
| 76 | pmd_dirty | 2（riscv、x86_64） | 2 | riscv、x86_64 |
| 77 | pmd_young | 1（arm64） | 3 | arm64 |
| 78 | pmd_dirty | 2（riscv、x86_64） | 2 | riscv、x86_64 |
| 79 | pmd_dirty | 2（riscv、x86_64） | 2 | riscv、x86_64 |
