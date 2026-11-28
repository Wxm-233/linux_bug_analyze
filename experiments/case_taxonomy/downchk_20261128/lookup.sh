cd /root/repos/linux/arch/powerpc/include/asm/book3s/64
echo "== pmd_leaf"; grep -n "define pmd_leaf\|static inline bool pmd_leaf\|pmd_leaf(pmd_t" pgtable.h | head; sed -n "$(grep -n 'static inline bool pmd_leaf' pgtable.h | head -1 | cut -d: -f1),+6p" pgtable.h
echo "== swp entry to pte/pmd"; grep -n "__swp_entry_to_pte\|__swp_entry_to_pmd\|__pmd_to_swp_entry\|SWP_TYPE_BITS\|_PAGE_PTE)" pgtable.h | head -12
echo "== pfn_pmd / pmd_trans_huge"; grep -rn "pmd_t pfn_pmd\|define pfn_pmd" . ../../../../mm/book3s64/ 2>/dev/null | head; grep -n "static inline int pmd_trans_huge\|radix__pmd_trans_huge\|hash__pmd_trans_huge" pgtable.h radix.h hash.h 2>/dev/null | head
sed -n "$(grep -n 'pmd_t pfn_pmd' /root/repos/linux/arch/powerpc/mm/book3s64/pgtable.c | cut -d: -f1),+8p" /root/repos/linux/arch/powerpc/mm/book3s64/pgtable.c
sed -n "$(grep -n 'static inline int radix__pmd_trans_huge' radix.h | cut -d: -f1),+4p" radix.h
