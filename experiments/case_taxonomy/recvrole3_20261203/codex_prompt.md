# 静态分析结果的独立复核（学术研究，第二标注人）

你好。我们在做一项 Linux 内核静态分析研究：程序在内核函数里找到“一个判断语句用到了函数的某个形参”，想知道这个判断在代码里起什么作用。我们需要一位独立的审查者给下面 30 个样本打标签，作为评测的标准答案。样本都来自公开的内核源码（Linux 主线及其两个旧版本），不涉及任何漏洞利用。

**请只依据下面给的材料作答：不要读本地文件、不要运行命令、不要上网查源码。** 材料不够就标“不能裁定”。

每个样本给了：程序挑出的编号语句（“证据包”，签名、判断、出口、判断之后用到该形参的语句），以及该函数的源码（带行号）。请回答：

1. **value**：这个判断约束的是哪个值，从“候选值”里选一个名字；如果判断真正约束的值不在候选值里，role 标“不能裁定”。
2. **role**（五选一，或“不能裁定”）：
   - 使用前提：这个值必须满足某个条件，后面的某次使用才正确，判断就是在使用前把不满足的情况挡掉（或用断言报错）。例如 `if (!p) return -EINVAL;` 之后 `p->x`。
   - 前一步失败处理：判断检查的是一次操作（分配、复制、映射、查找、调用钩子等）有没有失败，失败就退出；它说明那次操作可能失败，不是在要求这个值满足什么。例如 `if (get_user(len, optlen)) return -EFAULT;`。
   - 正常查询结果：函数本来就是查找 / 转换类，值不合适时返回“没有”（NULL、0、false）是正常的答案，不是错误。
   - 正常分派：按值选择不同的处理（解析命令行、按类型分支），匹配上就走某一支，不是在挡错误输入。
   - 证据不足 / 不能裁定：材料不够，或真正被约束的值不在候选值里。
3. 如果是使用前提：
   - **predicates**：可接受的条件说法，可以多选：非空、非错误指针、范围内、对齐、用户地址可访问、线性映射地址、有效页帧、谓词为真（判断里调用了一个谓词函数）、其他；
   - **uses**：证据包里**所有**说得通的、依赖这个判断的“使用”语句编号（只写标“使用”的编号；只是打印、或者在别的分支里的不算）。

只输出一个 JSON 对象，不要别的文字：
{"labels": [{"uid": "H01", "value": "pe", "role": "使用前提", "predicates": ["非空"], "uses": [4], "why": "不超过 40 字"}, ...]}
30 个样本都要有。非使用前提时 predicates、uses 填空数组。

---

## H01  arch/powerpc/kernel/eeh.c:1501:eeh_pe_configure（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/kernel/eeh.c
候选值：pe
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1501 行：int eeh_pe_configure(struct eeh_pe *pe)
#2 [条件] 第 1505 行：if (!pe)
#3 [出口] 第 1505 行：return -ENODEV;
#4 [使用] 第 1507 行：else ret = eeh_ops->configure_bridge(pe);
判断语句是 #2。
可以点名要定义的函数：configure_bridge
```

函数源码（第 1500～1511 行）：

```c
 1500  int eeh_pe_configure(struct eeh_pe *pe)
 1501  {
 1502  	int ret = 0;
 1503  
 1504  	/* Invalid PE ? */
 1505  	if (!pe)
 1506  		return -ENODEV;
 1507  	else
 1508  		ret = eeh_ops->configure_bridge(pe);
 1509  
 1510  	return ret;
 1511  }
```

## H02  drivers/pnp/isapnp/proc.c:24:isapnp_proc_bus_read（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/pnp/isapnp/proc.c
候选值：buf
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 24 行：static ssize_t isapnp_proc_bus_read(struct file *file, char __user * buf, size_t nbytes, loff_t * ppos)
#2 [条件] 第 37 行：if (!access_ok(buf, cnt))
#3 [出口] 第 37 行：return -EINVAL;
#4 [使用] 第 41 行：for (; pos < 256 && cnt > 0; pos++, buf++, cnt--) {
#5 [使用] 第 44 行：__put_user(val, buf);
判断语句是 #2。
可以点名要定义的函数：access_ok
```

函数源码（第 22～50 行）：

```c
   22  static ssize_t isapnp_proc_bus_read(struct file *file, char __user * buf,
   23  				    size_t nbytes, loff_t * ppos)
   24  {
   25  	struct pnp_dev *dev = pde_data(file_inode(file));
   26  	int pos = *ppos;
   27  	int cnt, size = 256;
   28  
   29  	if (pos >= size)
   30  		return 0;
   31  	if (nbytes >= size)
   32  		nbytes = size;
   33  	if (pos + nbytes > size)
   34  		nbytes = size - pos;
   35  	cnt = nbytes;
   36  
   37  	if (!access_ok(buf, cnt))
   38  		return -EINVAL;
   39  
   40  	isapnp_cfg_begin(dev->card->number, dev->number);
   41  	for (; pos < 256 && cnt > 0; pos++, buf++, cnt--) {
   42  		unsigned char val;
   43  		val = isapnp_read_byte(pos);
   44  		__put_user(val, buf);
   45  	}
   46  	isapnp_cfg_end();
   47  
   48  	*ppos = pos;
   49  	return nbytes;
   50  }
```

## H03  arch/powerpc/platforms/powernv/pci-cxl.c:131:pnv_cxl_ioda_msi_setup（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/platforms/powernv/pci-cxl.c
候选值：dev
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 131 行：int pnv_cxl_ioda_msi_setup(struct pci_dev *dev, unsigned int hwirq, unsigned int virq)
#2 [条件] 第 138 行：if (!(pe = pnv_ioda_get_pe(dev)))
#3 [出口] 第 138 行：return -ENODEV;
#4 [使用] 第 144 行：pe_warn(pe, "%s: OPAL error %d setting msi_base 0x%x " "hwirq 0x%x XIVE 0x%x PE\n", pci_name(dev), rc, phb->msi_base, hwirq, xive_num);
判断语句是 #2。
可以点名要定义的函数：pci_name, pnv_ioda_get_pe
```

函数源码（第 129～152 行）：

```c
  129  int pnv_cxl_ioda_msi_setup(struct pci_dev *dev, unsigned int hwirq,
  130  			   unsigned int virq)
  131  {
  132  	struct pci_controller *hose = pci_bus_to_host(dev->bus);
  133  	struct pnv_phb *phb = hose->private_data;
  134  	unsigned int xive_num = hwirq - phb->msi_base;
  135  	struct pnv_ioda_pe *pe;
  136  	int rc;
  137  
  138  	if (!(pe = pnv_ioda_get_pe(dev)))
  139  		return -ENODEV;
  140  
  141  	/* Assign XIVE to PE */
  142  	rc = opal_pci_set_xive_pe(phb->opal_id, pe->pe_number, xive_num);
  143  	if (rc) {
  144  		pe_warn(pe, "%s: OPAL error %d setting msi_base 0x%x "
  145  			"hwirq 0x%x XIVE 0x%x PE\n",
  146  			pci_name(dev), rc, phb->msi_base, hwirq, xive_num);
  147  		return -EIO;
  148  	}
  149  	pnv_set_msi_irq_chip(phb, virq);
  150  
  151  	return 0;
  152  }
```

## H04  arch/arm/include/asm/futex.h:134:arch_futex_atomic_op_inuser（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm/include/asm/futex.h
候选值：uaddr
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 134 行：arch_futex_atomic_op_inuser(int op, int oparg, int *oval, u32 __user *uaddr)
#2 [条件] 第 137 行：if (!access_ok(uaddr, sizeof(u32)))
#3 [出口] 第 137 行：return -EFAULT;
#4 [调用者传值] 第 251 行：ret = arch_futex_atomic_op_inuser(op, oparg, &oldval, uaddr);
#5 [使用] 第 145 行：case FUTEX_OP_SET: __futex_atomic_op("mov %0, %4", ret, oldval, tmp, uaddr, oparg);
#6 [使用] 第 148 行：case FUTEX_OP_ADD: __futex_atomic_op("add %0, %1, %4", ret, oldval, tmp, uaddr, oparg);
#7 [使用] 第 151 行：case FUTEX_OP_OR: __futex_atomic_op("orr %0, %1, %4", ret, oldval, tmp, uaddr, oparg);
#8 [使用] 第 154 行：case FUTEX_OP_ANDN: __futex_atomic_op("and %0, %1, %4", ret, oldval, tmp, uaddr, ~oparg);
#9 [使用] 第 157 行：case FUTEX_OP_XOR: __futex_atomic_op("eor %0, %1, %4", ret, oldval, tmp, uaddr, oparg);
判断语句是 #2。
可以点名要定义的函数：access_ok, arch_futex_atomic_op_inuser
```

函数源码（第 133～177 行）：

```c
  133  arch_futex_atomic_op_inuser(int op, int oparg, int *oval, u32 __user *uaddr)
  134  {
  135  	int oldval = 0, ret, tmp;
  136  
  137  	if (!access_ok(uaddr, sizeof(u32)))
  138  		return -EFAULT;
  139  
  140  #ifndef CONFIG_SMP
  141  	preempt_disable();
  142  #endif
  143  
  144  	switch (op) {
  145  	case FUTEX_OP_SET:
  146  		__futex_atomic_op("mov	%0, %4", ret, oldval, tmp, uaddr, oparg);
  147  		break;
  148  	case FUTEX_OP_ADD:
  149  		__futex_atomic_op("add	%0, %1, %4", ret, oldval, tmp, uaddr, oparg);
  150  		break;
  151  	case FUTEX_OP_OR:
  152  		__futex_atomic_op("orr	%0, %1, %4", ret, oldval, tmp, uaddr, oparg);
  153  		break;
  154  	case FUTEX_OP_ANDN:
  155  		__futex_atomic_op("and	%0, %1, %4", ret, oldval, tmp, uaddr, ~oparg);
  156  		break;
  157  	case FUTEX_OP_XOR:
  158  		__futex_atomic_op("eor	%0, %1, %4", ret, oldval, tmp, uaddr, oparg);
  159  		break;
  160  	default:
  161  		ret = -ENOSYS;
  162  	}
  163  
  164  #ifndef CONFIG_SMP
  165  	preempt_enable();
  166  #endif
  167  
  168  	/*
  169  	 * Store unconditionally. If ret != 0 the extra store is the least
  170  	 * of the worries but GCC cannot figure out that __futex_atomic_op()
  171  	 * is either setting ret to -EFAULT or storing the old value in
  172  	 * oldval which results in a uninitialized warning at the call site.
  173  	 */
  174  	*oval = oldval;
  175  
  176  	return ret;
  177  }
```

调用者（继承来的，只列一层）：

- `kernel/futex/waitwake.c:230:futex_atomic_op_inuser` 第 251 行：`ret = arch_futex_atomic_op_inuser(op, oparg, &oldval, uaddr);`

## H05  arch/arm64/kvm/vgic/vgic.c:535:kvm_vgic_inject_irq（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm64/kvm/vgic/vgic.c
候选值：kvm
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 535 行：int kvm_vgic_inject_irq(struct kvm *kvm, struct kvm_vcpu *vcpu, unsigned int intid, bool level, void *owner)
#2 [条件] 第 542 行：if (!vcpu && irq_is_private(kvm, intid))
#3 [出口] 第 542 行：return -EINVAL;
#4 [调用者传值] 第 1556 行：return kvm_vgic_inject_irq(kvm, vcpu, irq_num, level, NULL);
#5 [使用] 第 547 行：if (irq_is_private(kvm, intid)) irq = vgic_get_vcpu_irq(vcpu, intid);
#6 [使用] 第 549 行：else irq = vgic_get_irq(kvm, intid);
#7 [使用] 第 559 行：vgic_put_irq(kvm, irq);
#8 [使用] 第 568 行：vgic_queue_irq_unlock(kvm, irq, flags);
#9 [使用] 第 569 行：vgic_put_irq(kvm, irq);
判断语句是 #2。
可以点名要定义的函数：kvm_vgic_inject_irq, vgic_get_irq, vgic_get_vcpu_irq, vgic_put_irq, vgic_queue_irq_unlock
```

函数源码（第 533～572 行）：

```c
  533  int kvm_vgic_inject_irq(struct kvm *kvm, struct kvm_vcpu *vcpu,
  534  			unsigned int intid, bool level, void *owner)
  535  {
  536  	struct vgic_irq *irq;
  537  	unsigned long flags;
  538  
  539  	if (unlikely(!vgic_initialized(kvm)))
  540  		return 0;
  541  
  542  	if (!vcpu && irq_is_private(kvm, intid))
  543  		return -EINVAL;
  544  
  545  	trace_vgic_update_irq_pending(vcpu ? vcpu->vcpu_idx : 0, intid, level);
  546  
  547  	if (irq_is_private(kvm, intid))
  548  		irq = vgic_get_vcpu_irq(vcpu, intid);
  549  	else
  550  		irq = vgic_get_irq(kvm, intid);
  551  	if (!irq)
  552  		return -EINVAL;
  553  
  554  	raw_spin_lock_irqsave(&irq->irq_lock, flags);
  555  
  556  	if (!vgic_validate_injection(irq, level, owner)) {
  557  		/* Nothing to see here, move along... */
  558  		raw_spin_unlock_irqrestore(&irq->irq_lock, flags);
  559  		vgic_put_irq(kvm, irq);
  560  		return 0;
  561  	}
  562  
  563  	if (irq->config == VGIC_CONFIG_LEVEL)
  564  		irq->line_level = level;
  565  	else
  566  		irq->pending_latch = true;
  567  
  568  	vgic_queue_irq_unlock(kvm, irq, flags);
  569  	vgic_put_irq(kvm, irq);
  570  
  571  	return 0;
  572  }
```

调用者（继承来的，只列一层）：

- `arch/arm64/kvm/arm.c:1497:kvm_vm_ioctl_irq_line` 第 1556 行：`return kvm_vgic_inject_irq(kvm, vcpu, irq_num, level, NULL);`

## H06  arch/x86/kvm/x86.c:10182:kvm_arch_prepare_memory_region（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/kvm/x86.c
候选值：kvm
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 10182 行：int kvm_arch_prepare_memory_region(struct kvm *kvm, const struct kvm_memory_slot *old, struct kvm_memory_slot *new, enum kvm_mr_change change)
#2 [条件] 第 10187 行：if (change == KVM_MR_MOVE && kvm_page_track_has_external_user(kvm))
#3 [出口] 第 10187 行：return -EINVAL;
#4 [调用者传值] 第 1688 行：r = kvm_arch_prepare_memory_region(kvm, old, new, change);
#5 [使用] 第 10194 行：if (kvm_is_gfn_alias(kvm, new->base_gfn + new->npages - 1)) return -EINVAL;
#6 [使用] 第 10197 行：return kvm_alloc_memslot_metadata(kvm, new);
判断语句是 #2。
可以点名要定义的函数：kvm_alloc_memslot_metadata, kvm_arch_prepare_memory_region, kvm_is_gfn_alias, kvm_page_track_has_external_user
```

函数源码（第 10178～10206 行）：

```c
10178  int kvm_arch_prepare_memory_region(struct kvm *kvm,
10179  				   const struct kvm_memory_slot *old,
10180  				   struct kvm_memory_slot *new,
10181  				   enum kvm_mr_change change)
10182  {
10183  	/*
10184  	 * KVM doesn't support moving memslots when there are external page
10185  	 * trackers attached to the VM, i.e. if KVMGT is in use.
10186  	 */
10187  	if (change == KVM_MR_MOVE && kvm_page_track_has_external_user(kvm))
10188  		return -EINVAL;
10189  
10190  	if (change == KVM_MR_CREATE || change == KVM_MR_MOVE) {
10191  		if ((new->base_gfn + new->npages - 1) > kvm_mmu_max_gfn())
10192  			return -EINVAL;
10193  
10194  		if (kvm_is_gfn_alias(kvm, new->base_gfn + new->npages - 1))
10195  			return -EINVAL;
10196  
10197  		return kvm_alloc_memslot_metadata(kvm, new);
10198  	}
10199  
10200  	if (change == KVM_MR_FLAGS_ONLY)
10201  		memcpy(&new->arch, &old->arch, sizeof(old->arch));
10202  	else if (WARN_ON_ONCE(change != KVM_MR_DELETE))
10203  		return -EIO;
10204  
10205  	return 0;
10206  }
```

调用者（继承来的，只列一层）：

- `virt/kvm/kvm_main.c:1663:kvm_prepare_memory_region` 第 1688 行：`r = kvm_arch_prepare_memory_region(kvm, old, new, change);`
- `virt/kvm/kvm_main.c:1663:kvm_prepare_memory_region` 第 1688 行：`r = kvm_arch_prepare_memory_region(kvm, old, new, change);`

## H07  arch/powerpc/lib/sstep.c:561:write_mem（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/lib/sstep.c
候选值：ea
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 561 行：static int write_mem(unsigned long val, unsigned long ea, int nb, struct pt_regs *regs)
#2 [条件] 第 562 行：if (!address_ok(regs, ea, nb))
#3 [出口] 第 562 行：return -EFAULT;
#4 [使用] 第 564 行：if ((ea & (nb - 1)) == 0) return write_mem_aligned(val, ea, nb, regs);
#5 [使用] 第 566 行：return write_mem_unaligned(val, ea, nb, regs);
判断语句是 #2。
可以点名要定义的函数：address_ok, write_mem_aligned, write_mem_unaligned
```

函数源码（第 559～567 行）：

```c
  559  static int write_mem(unsigned long val, unsigned long ea, int nb,
  560  			       struct pt_regs *regs)
  561  {
  562  	if (!address_ok(regs, ea, nb))
  563  		return -EFAULT;
  564  	if ((ea & (nb - 1)) == 0)
  565  		return write_mem_aligned(val, ea, nb, regs);
  566  	return write_mem_unaligned(val, ea, nb, regs);
  567  }
```

## H08  arch/x86/mm/pgtable.c:511:pmdp_invalidate_ad（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/mm/pgtable.c
候选值：pmdp
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 511 行：pmd_t pmdp_invalidate_ad(struct vm_area_struct *vma, unsigned long address, pmd_t *pmdp)
#2 [条件] 第 512 行：VM_WARN_ON_ONCE(!pmd_present(*pmdp))
#3 [调用者传值] 第 2581 行：old = pmdp_invalidate_ad(vma, addr, pmdp);
#4 [使用] 第 518 行：/* * No flush is necessary. Once an invalid PTE is established, the PTE's * access and dirty bits cannot be updated. */ return pmdp_establish(vma, address, pmdp, pmd_mkinvalid(*pmdp));
判断语句是 #2。
可以点名要定义的函数：pmd_mkinvalid, pmd_present, pmdp_establish, pmdp_invalidate_ad
```

函数源码（第 509～519 行）：

```c
  509  pmd_t pmdp_invalidate_ad(struct vm_area_struct *vma, unsigned long address,
  510  			 pmd_t *pmdp)
  511  {
  512  	VM_WARN_ON_ONCE(!pmd_present(*pmdp));
  513  
  514  	/*
  515  	 * No flush is necessary. Once an invalid PTE is established, the PTE's
  516  	 * access and dirty bits cannot be updated.
  517  	 */
  518  	return pmdp_establish(vma, address, pmdp, pmd_mkinvalid(*pmdp));
  519  }
```

调用者（继承来的，只列一层）：

- `fs/proc/task_mmu.c:2577:make_uffd_wp_pmd` 第 2581 行：`old = pmdp_invalidate_ad(vma, addr, pmdp);`
- `mm/huge_memory.c:2695:change_huge_pmd` 第 2761 行：`oldpmd = pmdp_invalidate_ad(vma, addr, pmd);`

## H09  arch/powerpc/lib/sstep.c:430:read_mem（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/lib/sstep.c
候选值：ea
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 430 行：static int read_mem(unsigned long *dest, unsigned long ea, int nb, struct pt_regs *regs)
#2 [条件] 第 431 行：if (!address_ok(regs, ea, nb))
#3 [出口] 第 431 行：return -EFAULT;
#4 [使用] 第 433 行：if ((ea & (nb - 1)) == 0) return read_mem_aligned(dest, ea, nb, regs);
#5 [使用] 第 435 行：return read_mem_unaligned(dest, ea, nb, regs);
判断语句是 #2。
可以点名要定义的函数：address_ok, read_mem_aligned, read_mem_unaligned
```

函数源码（第 428～436 行）：

```c
  428  static int read_mem(unsigned long *dest, unsigned long ea, int nb,
  429  			      struct pt_regs *regs)
  430  {
  431  	if (!address_ok(regs, ea, nb))
  432  		return -EFAULT;
  433  	if ((ea & (nb - 1)) == 0)
  434  		return read_mem_aligned(dest, ea, nb, regs);
  435  	return read_mem_unaligned(dest, ea, nb, regs);
  436  }
```

## H10  arch/arm/include/asm/firmware.h:73:register_firmware_ops（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm/include/asm/firmware.h
候选值：ops
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 73 行：static inline void register_firmware_ops(const struct firmware_ops *ops)
#2 [条件] 第 74 行：BUG_ON(!ops)
#3 [使用] 第 76 行：firmware_ops = ops;
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 68～77 行）：

```c
   68   * register_firmware_ops(ops)
   69   *
   70   * A function to register platform firmware_ops struct.
   71   */
   72  static inline void register_firmware_ops(const struct firmware_ops *ops)
   73  {
   74  	BUG_ON(!ops);
   75  
   76  	firmware_ops = ops;
   77  }
```

## H11  arch/powerpc/platforms/powernv/ocxl.c:331:pnv_ocxl_get_tl_cap（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/platforms/powernv/ocxl.c
候选值：rate_buf_size
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 331 行：int pnv_ocxl_get_tl_cap(struct pci_dev *dev, long *cap, char *rate_buf, int rate_buf_size)
#2 [条件] 第 332 行：if (rate_buf_size != PNV_OCXL_TL_RATE_BUF_SIZE)
#3 [出口] 第 332 行：return -EINVAL;
#4 [使用] 第 345 行：/* * The TL capabilities are a characteristic of the NPU, so * we go with hard-coded values. * * The receiving rate of each template is encoded on 4 bits. * * On P9: * - templates 0 -> 3 are supported * - templates 0, 1 and 3 have a 0 recei
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 329～349 行）：

```c
  329  int pnv_ocxl_get_tl_cap(struct pci_dev *dev, long *cap,
  330  			char *rate_buf, int rate_buf_size)
  331  {
  332  	if (rate_buf_size != PNV_OCXL_TL_RATE_BUF_SIZE)
  333  		return -EINVAL;
  334  	/*
  335  	 * The TL capabilities are a characteristic of the NPU, so
  336  	 * we go with hard-coded values.
  337  	 *
  338  	 * The receiving rate of each template is encoded on 4 bits.
  339  	 *
  340  	 * On P9:
  341  	 * - templates 0 -> 3 are supported
  342  	 * - templates 0, 1 and 3 have a 0 receiving rate
  343  	 * - template 2 has receiving rate of 1 (extra cycle)
  344  	 */
  345  	memset(rate_buf, 0, rate_buf_size);
  346  	set_templ_rate(2, 1, rate_buf);
  347  	*cap = PNV_OCXL_TL_P9_RECV_CAP;
  348  	return 0;
  349  }
```

## H12  arch/x86/kernel/process_32.c:106:release_thread（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/kernel/process_32.c
候选值：dead_task
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 106 行：void release_thread(struct task_struct *dead_task)
#2 [条件] 第 107 行：BUG_ON(dead_task->mm)
#3 [调用者传值] 第 233 行：release_thread(p);
#4 [使用] 第 108 行：release_vm86_irqs(dead_task);
判断语句是 #2。
可以点名要定义的函数：release_thread, release_vm86_irqs
```

函数源码（第 105～109 行）：

```c
  105  void release_thread(struct task_struct *dead_task)
  106  {
  107  	BUG_ON(dead_task->mm);
  108  	release_vm86_irqs(dead_task);
  109  }
```

调用者（继承来的，只列一层）：

- `kernel/exit.c:192:release_task` 第 233 行：`release_thread(p);`

## H13  arch/x86/platform/intel/iosf_mbi.c:98:iosf_mbi_read（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/platform/intel/iosf_mbi.c
候选值：port
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 98 行：int iosf_mbi_read(u8 port, u8 opcode, u32 offset, u32 *mdr)
#2 [条件] 第 104 行：if (port == BT_MBI_UNIT_GFX)
#3 [出口] 第 104 行：{ WARN_ON(1); return -EPERM; }
#4 [使用] 第 109 行：mcr = iosf_mbi_form_mcr(opcode, port, offset & MBI_MASK_LO);
判断语句是 #2。
可以点名要定义的函数：iosf_mbi_form_mcr
```

函数源码（第 97～117 行）：

```c
   97  int iosf_mbi_read(u8 port, u8 opcode, u32 offset, u32 *mdr)
   98  {
   99  	u32 mcr, mcrx;
  100  	unsigned long flags;
  101  	int ret;
  102  
  103  	/* Access to the GFX unit is handled by GPU code */
  104  	if (port == BT_MBI_UNIT_GFX) {
  105  		WARN_ON(1);
  106  		return -EPERM;
  107  	}
  108  
  109  	mcr = iosf_mbi_form_mcr(opcode, port, offset & MBI_MASK_LO);
  110  	mcrx = offset & MBI_MASK_HI;
  111  
  112  	spin_lock_irqsave(&iosf_mbi_lock, flags);
  113  	ret = iosf_mbi_pci_read_mdr(mcrx, mcr, mdr);
  114  	spin_unlock_irqrestore(&iosf_mbi_lock, flags);
  115  
  116  	return ret;
  117  }
```

## H14  arch/arm/mach-s3c/adc.c:226:s3c_adc_register（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm/mach-s3c/adc.c
候选值：pdev
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 226 行：unsigned int selected), void (*conv)(struct s3c_adc_client *client, unsigned d0, unsigned d1, unsigned *samples_left), unsigned int is_ts)
#2 [条件] 第 229 行：WARN_ON(!pdev)
#3 [调用者传值] 第 285 行：hwmon->client = s3c_adc_register(dev, NULL, NULL, 0);
#4 [使用] 第 234 行：if (!pdev) return ERR_PTR(-EINVAL);
#5 [使用] 第 241 行：client->pdev = pdev;
判断语句是 #2。
可以点名要定义的函数：s3c_adc_register
```

函数源码（第 226～247 行）：

```c
  226  {
  227  	struct s3c_adc_client *client;
  228  
  229  	WARN_ON(!pdev);
  230  
  231  	if (!select)
  232  		select = s3c_adc_default_select;
  233  
  234  	if (!pdev)
  235  		return ERR_PTR(-EINVAL);
  236  
  237  	client = kzalloc(sizeof(*client), GFP_KERNEL);
  238  	if (!client)
  239  		return ERR_PTR(-ENOMEM);
  240  
  241  	client->pdev = pdev;
  242  	client->is_ts = is_ts;
  243  	client->select_cb = select;
  244  	client->convert_cb = conv;
  245  
  246  	return client;
  247  }
```

调用者（继承来的，只列一层）：

- `drivers/hwmon/s3c-hwmon.c:264:s3c_hwmon_probe` 第 285 行：`hwmon->client = s3c_adc_register(dev, NULL, NULL, 0);`
- `drivers/input/touchscreen/s3c2410_ts.c:260:s3c2410ts_probe` 第 317 行：`ts.client = s3c_adc_register(pdev, s3c24xx_ts_select,`
- `drivers/power/supply/s3c_adc_battery.c:287:s3c_adc_bat_probe` 第 294 行：`client = s3c_adc_register(pdev, NULL, NULL, 0);`

## H15  arch/powerpc/platforms/ps3/system-bus.c:79:ps3_close_hv_device_sb（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/platforms/ps3/system-bus.c
候选值：dev
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 79 行：static int ps3_close_hv_device_sb(struct ps3_system_bus_device *dev)
#2 [条件] 第 82 行：BUG_ON(!dev->bus_id)
#3 [调用者传值] 第 204 行：return ps3_close_hv_device_sb(dev);
#4 [使用] 第 85 行：if (ps3_is_device(dev, 1, 1)) {
#5 [使用] 第 93 行：if (ps3_is_device(dev, 1, 2)) {
#6 [使用] 第 101 行：result = lv1_close_device(dev->bus_id, dev->dev_id);
判断语句是 #2。
可以点名要定义的函数：ps3_close_hv_device_sb, ps3_is_device
```

函数源码（第 78～107 行）：

```c
   78  static int ps3_close_hv_device_sb(struct ps3_system_bus_device *dev)
   79  {
   80  	int result;
   81  
   82  	BUG_ON(!dev->bus_id);
   83  	mutex_lock(&usage_hack.mutex);
   84  
   85  	if (ps3_is_device(dev, 1, 1)) {
   86  		usage_hack.sb_11--;
   87  		if (usage_hack.sb_11) {
   88  			result = 0;
   89  			goto done;
   90  		}
   91  	}
   92  
   93  	if (ps3_is_device(dev, 1, 2)) {
   94  		usage_hack.sb_12--;
   95  		if (usage_hack.sb_12) {
   96  			result = 0;
   97  			goto done;
   98  		}
   99  	}
  100  
  101  	result = lv1_close_device(dev->bus_id, dev->dev_id);
  102  	BUG_ON(result);
  103  
  104  done:
  105  	mutex_unlock(&usage_hack.mutex);
  106  	return result;
  107  }
```

调用者（继承来的，只列一层）：

- `arch/powerpc/platforms/ps3/system-bus.c:193:ps3_close_hv_device` 第 204 行：`return ps3_close_hv_device_sb(dev);`

## H16  arch/arm64/net/bpf_jit_comp.c:3358:bpf_jit_free（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm64/net/bpf_jit_comp.c
候选值：prog
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 3358 行：void bpf_jit_free(struct bpf_prog *prog)
#2 [条件] 第 3384 行：WARN_ON_ONCE(!bpf_prog_kallsyms_verify_off(prog))
#3 [使用] 第 3387 行：bpf_prog_unlock_free(prog);
判断语句是 #2。
可以点名要定义的函数：bpf_prog_kallsyms_verify_off, bpf_prog_unlock_free
```

函数源码（第 3357～3388 行）：

```c
 3357  void bpf_jit_free(struct bpf_prog *prog)
 3358  {
 3359  	if (prog->jited) {
 3360  		struct arm64_jit_data *jit_data = prog->aux->jit_data;
 3361  		struct bpf_binary_header *hdr;
 3362  		void __percpu *priv_stack_ptr;
 3363  		int priv_stack_alloc_sz;
 3364  
 3365  		/*
 3366  		 * If we fail the final pass of JIT (from jit_subprogs),
 3367  		 * the program may not be finalized yet. Call finalize here
 3368  		 * before freeing it.
 3369  		 */
 3370  		if (jit_data) {
 3371  			bpf_jit_binary_pack_finalize(jit_data->ro_header, jit_data->header);
 3372  			kfree(jit_data);
 3373  		}
 3374  		prog->bpf_func = (void *)prog->bpf_func - cfi_get_offset();
 3375  		hdr = bpf_jit_binary_pack_hdr(prog);
 3376  		bpf_jit_binary_pack_free(hdr, NULL);
 3377  		priv_stack_ptr = prog->aux->priv_stack_ptr;
 3378  		if (priv_stack_ptr) {
 3379  			priv_stack_alloc_sz = round_up(prog->aux->stack_depth, 16) +
 3380  					      2 * PRIV_STACK_GUARD_SZ;
 3381  			priv_stack_check_guard(priv_stack_ptr, priv_stack_alloc_sz, prog);
 3382  			free_percpu(prog->aux->priv_stack_ptr);
 3383  		}
 3384  		WARN_ON_ONCE(!bpf_prog_kallsyms_verify_off(prog));
 3385  	}
 3386  
 3387  	bpf_prog_unlock_free(prog);
 3388  }
```

## H17  arch/x86/mm/pat/memtype.c:778:memtype_reserve_io（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/mm/pat/memtype.c
候选值：start
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 778 行：int memtype_reserve_io(resource_size_t start, resource_size_t end, enum page_cache_mode *type)
#2 [条件] 第 784 行：WARN_ON_ONCE(iomem_map_sanity_check(start, size))
#3 [调用者传值] 第 29 行：ret = memtype_reserve_io(base, base + size, &pcm);
#4 [使用] 第 786 行：ret = memtype_reserve(start, end, req_type, &new_type);
#5 [使用] 第 790 行：if (!is_new_memtype_allowed(start, size, req_type, new_type)) goto out_free;
#6 [使用] 第 793 行：if (memtype_kernel_map_sync(start, size, new_type) < 0) goto out_free;
#7 [使用] 第 799 行：out_free: memtype_free(start, end);
判断语句是 #2。
可以点名要定义的函数：iomem_map_sanity_check, is_new_memtype_allowed, memtype_free, memtype_kernel_map_sync, memtype_reserve, memtype_reserve_io
```

函数源码（第 776～804 行）：

```c
  776  int memtype_reserve_io(resource_size_t start, resource_size_t end,
  777  			enum page_cache_mode *type)
  778  {
  779  	resource_size_t size = end - start;
  780  	enum page_cache_mode req_type = *type;
  781  	enum page_cache_mode new_type;
  782  	int ret;
  783  
  784  	WARN_ON_ONCE(iomem_map_sanity_check(start, size));
  785  
  786  	ret = memtype_reserve(start, end, req_type, &new_type);
  787  	if (ret)
  788  		goto out_err;
  789  
  790  	if (!is_new_memtype_allowed(start, size, req_type, new_type))
  791  		goto out_free;
  792  
  793  	if (memtype_kernel_map_sync(start, size, new_type) < 0)
  794  		goto out_free;
  795  
  796  	*type = new_type;
  797  	return 0;
  798  
  799  out_free:
  800  	memtype_free(start, end);
  801  	ret = -EBUSY;
  802  out_err:
  803  	return ret;
  804  }
```

调用者（继承来的，只列一层）：

- `arch/x86/mm/iomap_32.c:22:iomap_create_wc` 第 29 行：`ret = memtype_reserve_io(base, base + size, &pcm);`
- `arch/x86/mm/pat/memtype.c:818:arch_io_reserve_memtype_wc` 第 821 行：`return memtype_reserve_io(start, start + size, &type);`

## H18  drivers/staging/media/deprecated/saa7146/av7110/av7110_av.c:999:dvb_audio_write（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/staging/media/deprecated/saa7146/av7110/av7110_av.c
候选值：buf
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 999 行：static ssize_t dvb_audio_write(struct file *file, const char __user *buf, size_t count, loff_t *ppos)
#2 [条件] 第 1011 行：if (get_user(c, buf))
#3 [出口] 第 1011 行：return -EFAULT;
#4 [使用] 第 1013 行：if (c == 0x47 && count % TS_SIZE == 0) return ts_play(av7110, buf, count, file->f_flags & O_NONBLOCK, 0);
#5 [使用] 第 1015 行：else return dvb_aplay(av7110, buf, count, file->f_flags & O_NONBLOCK, 0);
判断语句是 #2。
可以点名要定义的函数：dvb_aplay, ts_play
```

函数源码（第 997～1017 行）：

```c
  997  static ssize_t dvb_audio_write(struct file *file, const char __user *buf,
  998  			       size_t count, loff_t *ppos)
  999  {
 1000  	struct dvb_device *dvbdev = file->private_data;
 1001  	struct av7110 *av7110 = dvbdev->priv;
 1002  	unsigned char c;
 1003  
 1004  	dprintk(2, "av7110:%p, \n", av7110);
 1005  
 1006  	if (av7110->audiostate.stream_source != AUDIO_SOURCE_MEMORY) {
 1007  		printk(KERN_ERR "not audio source memory\n");
 1008  		return -EPERM;
 1009  	}
 1010  
 1011  	if (get_user(c, buf))
 1012  		return -EFAULT;
 1013  	if (c == 0x47 && count % TS_SIZE == 0)
 1014  		return ts_play(av7110, buf, count, file->f_flags & O_NONBLOCK, 0);
 1015  	else
 1016  		return dvb_aplay(av7110, buf, count, file->f_flags & O_NONBLOCK, 0);
 1017  }
```

## H19  kernel/futex/pi.c:1197:__futex_unlock_pi（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：kernel/futex/pi.c
候选值：uaddr
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1197 行：static int __futex_unlock_pi(u32 __user *uaddr, unsigned int flags)
#2 [条件] 第 1206 行：if (get_user(uval, uaddr))
#3 [出口] 第 1206 行：return -EFAULT;
#4 [调用者传值] 第 1362 行：int ret = __futex_unlock_pi(uaddr, flags);
#5 [使用] 第 1214 行：ret = get_futex_key(uaddr, flags, &key, FUTEX_WRITE);
#6 [使用] 第 1288 行：/* drops pi_state->pi_mutex.wait_lock */ ret = wake_futex_pi(uaddr, uval, pi_state, rt_waiter);
#7 [使用] 第 1323 行：/* * We have no kernel internal state, i.e. no waiters in the * kernel. Waiters which are about to queue themselves are stuck * on hb->lock. So we can safely ignore them. We do neither * preserve the WAITERS bit not the OWNER_DIED one. We a
#8 [使用] 第 1351 行：pi_faulted: ret = fault_in_user_writeable(uaddr);
判断语句是 #2。
可以点名要定义的函数：__futex_unlock_pi, fault_in_user_writeable, get_futex_key, wake_futex_pi
```

函数源码（第 1196～1315 行，已截断）：

```c
 1196  static int __futex_unlock_pi(u32 __user *uaddr, unsigned int flags)
 1197  {
 1198  	u32 curval, uval, vpid = task_pid_vnr(current);
 1199  	union futex_key key = FUTEX_KEY_INIT;
 1200  	struct futex_q *top_waiter;
 1201  	int ret;
 1202  
 1203  	if (!IS_ENABLED(CONFIG_FUTEX_PI))
 1204  		return -ENOSYS;
 1205  retry:
 1206  	if (get_user(uval, uaddr))
 1207  		return -EFAULT;
 1208  	/*
 1209  	 * We release only a lock we actually own:
 1210  	 */
 1211  	if ((uval & FUTEX_TID_MASK) != vpid)
 1212  		return -EPERM;
 1213  
 1214  	ret = get_futex_key(uaddr, flags, &key, FUTEX_WRITE);
 1215  	if (ret)
 1216  		return ret;
 1217  
 1218  	CLASS(hbr, hbr)(&key);
 1219  	auto hb = hbr.hb;
 1220  	spin_lock(&hb->lock);
 1221  retry_hb:
 1222  
 1223  	/*
 1224  	 * Check waiters first. We do not trust user space values at
 1225  	 * all and we at least want to know if user space fiddled
 1226  	 * with the futex value instead of blindly unlocking.
 1227  	 */
 1228  	top_waiter = futex_top_waiter(hb, &key);
 1229  	if (top_waiter) {
 1230  		struct futex_pi_state *pi_state = top_waiter->pi_state;
 1231  		struct rt_mutex_waiter *rt_waiter;
 1232  
 1233  		ret = -EINVAL;
 1234  		if (!pi_state)
 1235  			goto out_unlock;
 1236  
 1237  		/*
 1238  		 * If current does not own the pi_state then the futex is
 1239  		 * inconsistent and user space fiddled with the futex value.
 1240  		 */
 1241  		if (pi_state->owner != current)
 1242  			goto out_unlock;
 1243  
 1244  		/*
 1245  		 * By taking wait_lock while still holding hb->lock, we ensure
 1246  		 * there is no point where we hold neither; and thereby
 1247  		 * wake_futex_pi() must observe any new waiters.
 1248  		 *
 1249  		 * Since the cleanup: case in futex_lock_pi() removes the
 1250  		 * rt_waiter without holding hb->lock, it is possible for
 1251  		 * wake_futex_pi() to not find a waiter while the above does,
 1252  		 * in this case the waiter is on the way out and it can be
 1253  		 * ignored.
 1254  		 *
 1255  		 * In particular; this forces __rt_mutex_start_proxy() to
 1256  		 * complete such that we're guaranteed to observe the
 1257  		 * rt_waiter.
 1258  		 */
 1259  		raw_spin_lock_irq(&pi_state->pi_mutex.wait_lock);
 1260  
 1261  		/*
 1262  		 * Futex vs rt_mutex waiter state -- if there are no rt_mutex
 1263  		 * waiters even though futex thinks there are, then the waiter
 1264  		 * is leaving. The entry needs to be removed from the list so a
 1265  		 * new futex_lock_pi() is not using this stale PI-state while
 1266  		 * the futex is available in user space again.
 1267  		 * There can be more than one task on its way out so it needs
 1268  		 * to retry.
 1269  		 */
 1270  		rt_waiter = rt_mutex_top_waiter(&pi_state->pi_mutex);
 1271  		if (!rt_waiter) {
 1272  			/*
 1273  			 * Acquire a reference for the leaving waiter to ensure
 1274  			 * valid futex_q::lock_ptr.
 1275  			 */
 1276  			if (futex_key_is_private(&key))
 1277  				top_waiter->drop_fph = futex_private_hash(key.private.mm);
 1278  
 1279  			__futex_unqueue(top_waiter);
 1280  			raw_spin_unlock_irq(&pi_state->pi_mutex.wait_lock);
 1281  			goto retry_hb;
 1282  		}
 1283  
 1284  		get_pi_state(pi_state);
 1285  		spin_unlock(&hb->lock);
 1286  
 1287  		/* drops pi_state->pi_mutex.wait_lock */
 1288  		ret = wake_futex_pi(uaddr, uval, pi_state, rt_waiter);
 1289  
 1290  		put_pi_state(pi_state);
 1291  
 1292  		/*
 1293  		 * Success, we're done! No tricky corner cases.
 1294  		 */
 1295  		if (!ret)
 1296  			return ret;
 1297  		/*
 1298  		 * The atomic access to the futex value generated a
 1299  		 * pagefault, so retry the user-access and the wakeup:
 1300  		 */
 1301  		if (ret == -EFAULT)
 1302  			goto pi_faulted;
 1303  		/*
 1304  		 * A unconditional UNLOCK_PI op raced against a waiter
 1305  		 * setting the FUTEX_WAITERS bit. Try again.
 1306  		 */
 1307  		if (ret == -EAGAIN)
 1308  			goto pi_retry;
 1309  		/*
 1310  		 * wake_futex_pi has detected invalid state. Tell user
 1311  		 * space.
 1312  		 */
 1313  		return ret;
 1314  	}
 1315  
```

调用者（继承来的，只列一层）：

- `kernel/futex/pi.c:1361:futex_unlock_pi` 第 1362 行：`int ret = __futex_unlock_pi(uaddr, flags);`

## H20  ipc/syscall.c:22:ksys_ipc（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：ipc/syscall.c
候选值：ptr
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 22 行：int ksys_ipc(unsigned int call, int first, unsigned long second, unsigned long third, void __user * ptr, long fifth)
#2 [条件] 第 48 行：if (get_user(arg, (unsigned long __user *) ptr))
#3 [出口] 第 48 行：return -EFAULT;
#4 [调用者传值] 第 113 行：return ksys_ipc(call, first, second, third, ptr, fifth);
#5 [使用] 第 53 行：case MSGSND: return ksys_msgsnd(first, (struct msgbuf __user *) ptr, second, third);
#6 [使用] 第 60 行：if (!ptr) return -EINVAL;
#7 [使用] 第 63 行：if (copy_from_user(&tmp, (struct ipc_kludge __user *) ptr, sizeof(tmp))) return -EFAULT;
#8 [使用] 第 70 行：default: return ksys_msgrcv(first, (struct msgbuf __user *) ptr, second, fifth, third);
#9 [使用] 第 77 行：case MSGCTL: return ksys_old_msgctl(first, second, (struct msqid_ds __user *)ptr);
#10 [使用] 第 85 行：ret = do_shmat(first, (char __user *)ptr, second, &raddr, SHMLBA);
#11 [使用] 第 98 行：case SHMDT: return ksys_shmdt((char __user *)ptr);
#12 [使用] 第 102 行：case SHMCTL: return ksys_old_shmctl(first, second, (struct shmid_ds __user *) ptr);
判断语句是 #2。
可以点名要定义的函数：copy_from_user, do_shmat, ksys_ipc, ksys_msgrcv, ksys_msgsnd, ksys_old_msgctl, ksys_old_shmctl, ksys_shmdt
```

函数源码（第 20～108 行）：

```c
   20  int ksys_ipc(unsigned int call, int first, unsigned long second,
   21  	unsigned long third, void __user * ptr, long fifth)
   22  {
   23  	int version, ret;
   24  
   25  	version = call >> 16; /* hack for backward compatibility */
   26  	call &= 0xffff;
   27  
   28  	switch (call) {
   29  	case SEMOP:
   30  		return ksys_semtimedop(first, (struct sembuf __user *)ptr,
   31  				       second, NULL);
   32  	case SEMTIMEDOP:
   33  		if (IS_ENABLED(CONFIG_64BIT))
   34  			return ksys_semtimedop(first, ptr, second,
   35  			        (const struct __kernel_timespec __user *)fifth);
   36  		else if (IS_ENABLED(CONFIG_COMPAT_32BIT_TIME))
   37  			return compat_ksys_semtimedop(first, ptr, second,
   38  			        (const struct old_timespec32 __user *)fifth);
   39  		else
   40  			return -ENOSYS;
   41  
   42  	case SEMGET:
   43  		return ksys_semget(first, second, third);
   44  	case SEMCTL: {
   45  		unsigned long arg;
   46  		if (!ptr)
   47  			return -EINVAL;
   48  		if (get_user(arg, (unsigned long __user *) ptr))
   49  			return -EFAULT;
   50  		return ksys_old_semctl(first, second, third, arg);
   51  	}
   52  
   53  	case MSGSND:
   54  		return ksys_msgsnd(first, (struct msgbuf __user *) ptr,
   55  				  second, third);
   56  	case MSGRCV:
   57  		switch (version) {
   58  		case 0: {
   59  			struct ipc_kludge tmp;
   60  			if (!ptr)
   61  				return -EINVAL;
   62  
   63  			if (copy_from_user(&tmp,
   64  					   (struct ipc_kludge __user *) ptr,
   65  					   sizeof(tmp)))
   66  				return -EFAULT;
   67  			return ksys_msgrcv(first, tmp.msgp, second,
   68  					   tmp.msgtyp, third);
   69  		}
   70  		default:
   71  			return ksys_msgrcv(first,
   72  					   (struct msgbuf __user *) ptr,
   73  					   second, fifth, third);
   74  		}
   75  	case MSGGET:
   76  		return ksys_msgget((key_t) first, second);
   77  	case MSGCTL:
   78  		return ksys_old_msgctl(first, second,
   79  				   (struct msqid_ds __user *)ptr);
   80  
   81  	case SHMAT:
   82  		switch (version) {
   83  		default: {
   84  			unsigned long raddr;
   85  			ret = do_shmat(first, (char __user *)ptr,
   86  				       second, &raddr, SHMLBA);
   87  			if (ret)
   88  				return ret;
   89  			return put_user(raddr, (unsigned long __user *) third);
   90  		}
   91  		case 1:
   92  			/*
   93  			 * This was the entry point for kernel-originating calls
   94  			 * from iBCS2 in 2.2 days.
   95  			 */
   96  			return -EINVAL;
   97  		}
   98  	case SHMDT:
   99  		return ksys_shmdt((char __user *)ptr);
  100  	case SHMGET:
  101  		return ksys_shmget(first, second, third);
  102  	case SHMCTL:
  103  		return ksys_old_shmctl(first, second,
  104  				   (struct shmid_ds __user *) ptr);
  105  	default:
  106  		return -ENOSYS;
  107  	}
  108  }
```

调用者（继承来的，只列一层）：

- `ipc/syscall.c:112:SYSCALL_DEFINE6` 第 113 行：`return ksys_ipc(call, first, second, third, ptr, fifth);`

## H21  drivers/video/fbdev/acornfb.c:448:acornfb_check_var（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/video/fbdev/acornfb.c
候选值：var
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 448 行：acornfb_check_var(struct fb_var_screeninfo *var, struct fb_info *info)
#2 [条件] 第 502 行：if (!acornfb_valid_pixrate(var))
#3 [出口] 第 502 行：return -EINVAL;
#4 [使用] 第 509 行：/* * Validate and adjust the resolution to * match the video generator hardware. */ err = acornfb_adjust_timing(info, var, fontht);
#5 [使用] 第 517 行：/* * Validate the timing against the * monitor hardware. */ return acornfb_validate_timing(var, &info->monspecs);
判断语句是 #2。
可以点名要定义的函数：acornfb_adjust_timing, acornfb_valid_pixrate, acornfb_validate_timing
```

函数源码（第 447～518 行）：

```c
  447  acornfb_check_var(struct fb_var_screeninfo *var, struct fb_info *info)
  448  {
  449  	u_int fontht;
  450  	int err;
  451  
  452  	/*
  453  	 * FIXME: Find the font height
  454  	 */
  455  	fontht = 8;
  456  
  457  	var->red.msb_right = 0;
  458  	var->green.msb_right = 0;
  459  	var->blue.msb_right = 0;
  460  	var->transp.msb_right = 0;
  461  
  462  	switch (var->bits_per_pixel) {
  463  	case 1:	case 2:	case 4:	case 8:
  464  		var->red.offset    = 0;
  465  		var->red.length    = var->bits_per_pixel;
  466  		var->green         = var->red;
  467  		var->blue          = var->red;
  468  		var->transp.offset = 0;
  469  		var->transp.length = 0;
  470  		break;
  471  
  472  #ifdef HAS_VIDC20
  473  	case 16:
  474  		var->red.offset    = 0;
  475  		var->red.length    = 5;
  476  		var->green.offset  = 5;
  477  		var->green.length  = 5;
  478  		var->blue.offset   = 10;
  479  		var->blue.length   = 5;
  480  		var->transp.offset = 15;
  481  		var->transp.length = 1;
  482  		break;
  483  
  484  	case 32:
  485  		var->red.offset    = 0;
  486  		var->red.length    = 8;
  487  		var->green.offset  = 8;
  488  		var->green.length  = 8;
  489  		var->blue.offset   = 16;
  490  		var->blue.length   = 8;
  491  		var->transp.offset = 24;
  492  		var->transp.length = 4;
  493  		break;
  494  #endif
  495  	default:
  496  		return -EINVAL;
  497  	}
  498  
  499  	/*
  500  	 * Check to see if the pixel rate is valid.
  501  	 */
  502  	if (!acornfb_valid_pixrate(var))
  503  		return -EINVAL;
  504  
  505  	/*
  506  	 * Validate and adjust the resolution to
  507  	 * match the video generator hardware.
  508  	 */
  509  	err = acornfb_adjust_timing(info, var, fontht);
  510  	if (err)
  511  		return err;
  512  
  513  	/*
  514  	 * Validate the timing against the
  515  	 * monitor hardware.
  516  	 */
  517  	return acornfb_validate_timing(var, &info->monspecs);
  518  }
```

## H22  security/lsm_syscalls.c:107:SYSCALL_DEFINE3（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：security/lsm_syscalls.c
候选值：size
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 107 行：SYSCALL_DEFINE3(lsm_list_modules, u64 __user *, ids, u32 __user *, size, u32, flags)
#2 [条件] 第 115 行：if (get_user(usize, size))
#3 [出口] 第 115 行：return -EFAULT;
#4 [使用] 第 118 行：if (put_user(total_size, size) != 0) return -EFAULT;
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 105～129 行）：

```c
  105  SYSCALL_DEFINE3(lsm_list_modules, u64 __user *, ids, u32 __user *, size,
  106  		u32, flags)
  107  {
  108  	u32 total_size = lsm_active_cnt * sizeof(*ids);
  109  	u32 usize;
  110  	int i;
  111  
  112  	if (flags)
  113  		return -EINVAL;
  114  
  115  	if (get_user(usize, size))
  116  		return -EFAULT;
  117  
  118  	if (put_user(total_size, size) != 0)
  119  		return -EFAULT;
  120  
  121  	if (usize < total_size)
  122  		return -E2BIG;
  123  
  124  	for (i = 0; i < lsm_active_cnt; i++)
  125  		if (put_user(lsm_idlist[i]->id, ids++))
  126  			return -EFAULT;
  127  
  128  	return lsm_active_cnt;
  129  }
```

## H23  arch/powerpc/include/asm/io.h:964:bus_to_virt（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/include/asm/io.h
候选值：address
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 964 行：static inline void * bus_to_virt(unsigned long address)
#2 [条件] 第 965 行：if (address == 0)
#3 [出口] 第 965 行：return NULL;
#4 [使用] 第 967 行：return __va(address - PCI_DRAM_OFFSET);
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 964～968 行）：

```c
  964   * 32 bits still uses virt_to_bus() for it's implementation of DMA
  965   * mappings se we have to keep it defined here. We also have some old
  966   * drivers (shame shame shame) that use bus_to_virt() and haven't been
  967   * fixed yet so I need to define it here.
  968   */
```

## H24  arch/x86/kvm/x86.c:6148:kvm_vm_ioctl_irq_line（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/kvm/x86.c
候选值：kvm
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 6148 行：int kvm_vm_ioctl_irq_line(struct kvm *kvm, struct kvm_irq_level *irq_event, bool line_status)
#2 [条件] 第 6149 行：if (!irqchip_in_kernel(kvm))
#3 [出口] 第 6149 行：return -ENXIO;
#4 [使用] 第 6152 行：irq_event->status = kvm_set_irq(kvm, KVM_USERSPACE_IRQ_SOURCE_ID, irq_event->irq, irq_event->level, line_status);
判断语句是 #2。
可以点名要定义的函数：irqchip_in_kernel, kvm_set_irq
```

函数源码（第 6146～6156 行）：

```c
 6146  int kvm_vm_ioctl_irq_line(struct kvm *kvm, struct kvm_irq_level *irq_event,
 6147  			bool line_status)
 6148  {
 6149  	if (!irqchip_in_kernel(kvm))
 6150  		return -ENXIO;
 6151  
 6152  	irq_event->status = kvm_set_irq(kvm, KVM_USERSPACE_IRQ_SOURCE_ID,
 6153  					irq_event->irq, irq_event->level,
 6154  					line_status);
 6155  	return 0;
 6156  }
```

## H25  drivers/misc/genwqe/card_utils.c:212:__genwqe_alloc_consistent（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/misc/genwqe/card_utils.c
候选值：size
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 212 行：void *__genwqe_alloc_consistent(struct genwqe_dev *cd, size_t size, dma_addr_t *dma_handle)
#2 [条件] 第 213 行：if (get_order(size) >= MAX_ORDER)
#3 [出口] 第 213 行：return NULL;
#4 [使用] 第 216 行：return dma_alloc_coherent(&cd->pci_dev->dev, size, dma_handle, GFP_KERNEL);
判断语句是 #2。
可以点名要定义的函数：dma_alloc_coherent, get_order
```

函数源码（第 210～218 行）：

```c
  210  void *__genwqe_alloc_consistent(struct genwqe_dev *cd, size_t size,
  211  			       dma_addr_t *dma_handle)
  212  {
  213  	if (get_order(size) >= MAX_ORDER)
  214  		return NULL;
  215  
  216  	return dma_alloc_coherent(&cd->pci_dev->dev, size, dma_handle,
  217  				  GFP_KERNEL);
  218  }
```

## H26  arch/powerpc/kernel/eeh.c:1290:eeh_iommu_group_to_pe（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/kernel/eeh.c
候选值：group
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1290 行：struct eeh_pe *eeh_iommu_group_to_pe(struct iommu_group *group)
#2 [条件] 第 1296 行：if (!group)
#3 [出口] 第 1296 行：return NULL;
#4 [调用者传值] 第 47 行：pe = eeh_iommu_group_to_pe(group);
#5 [使用] 第 1299 行：ret = iommu_group_for_each_dev(group, &pdev, dev_has_iommu_table);
判断语句是 #2。
可以点名要定义的函数：eeh_iommu_group_to_pe, iommu_group_for_each_dev
```

函数源码（第 1289～1309 行）：

```c
 1289  struct eeh_pe *eeh_iommu_group_to_pe(struct iommu_group *group)
 1290  {
 1291  	struct pci_dev *pdev = NULL;
 1292  	struct eeh_dev *edev;
 1293  	int ret;
 1294  
 1295  	/* No IOMMU group ? */
 1296  	if (!group)
 1297  		return NULL;
 1298  
 1299  	ret = iommu_group_for_each_dev(group, &pdev, dev_has_iommu_table);
 1300  	if (!ret || !pdev)
 1301  		return NULL;
 1302  
 1303  	/* No EEH device or PE ? */
 1304  	edev = pci_dev_to_eeh_dev(pdev);
 1305  	if (!edev || !edev->pe)
 1306  		return NULL;
 1307  
 1308  	return edev->pe;
 1309  }
```

调用者（继承来的，只列一层）：

- `drivers/vfio/vfio_spapr_eeh.c:33:vfio_spapr_iommu_eeh_ioctl` 第 47 行：`pe = eeh_iommu_group_to_pe(group);`

## H27  arch/x86/kvm/irq.c:244:kvm_arch_set_irq_inatomic（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/kvm/irq.c
候选值：e
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 244 行：int kvm_arch_set_irq_inatomic(struct kvm_kernel_irq_routing_entry *e, struct kvm *kvm, int irq_source_id, int level, bool line_status)
#2 [条件] 第 256 行：if (kvm_msi_route_invalid(kvm, e))
#3 [出口] 第 256 行：return -EINVAL;
#4 [使用] 第 259 行：kvm_msi_to_lapic_irq(kvm, e, &irq);
#5 [使用] 第 270 行：return kvm_xen_set_evtchn_fast(&e->xen_evtchn, kvm);
判断语句是 #2。
可以点名要定义的函数：kvm_msi_route_invalid, kvm_msi_to_lapic_irq, kvm_xen_set_evtchn_fast
```

函数源码（第 241～277 行）：

```c
  241  int kvm_arch_set_irq_inatomic(struct kvm_kernel_irq_routing_entry *e,
  242  			      struct kvm *kvm, int irq_source_id, int level,
  243  			      bool line_status)
  244  {
  245  	struct kvm_lapic_irq irq;
  246  	int r;
  247  
  248  	switch (e->type) {
  249  #ifdef CONFIG_KVM_HYPERV
  250  	case KVM_IRQ_ROUTING_HV_SINT:
  251  		return kvm_hv_synic_set_irq(e, kvm, irq_source_id, level,
  252  					    line_status);
  253  #endif
  254  
  255  	case KVM_IRQ_ROUTING_MSI:
  256  		if (kvm_msi_route_invalid(kvm, e))
  257  			return -EINVAL;
  258  
  259  		kvm_msi_to_lapic_irq(kvm, e, &irq);
  260  
  261  		if (kvm_irq_delivery_to_apic_fast(kvm, NULL, &irq, &r))
  262  			return r;
  263  		break;
  264  
  265  #ifdef CONFIG_KVM_XEN
  266  	case KVM_IRQ_ROUTING_XEN_EVTCHN:
  267  		if (!level)
  268  			return -1;
  269  
  270  		return kvm_xen_set_evtchn_fast(&e->xen_evtchn, kvm);
  271  #endif
  272  	default:
  273  		break;
  274  	}
  275  
  276  	return -EWOULDBLOCK;
  277  }
```

## H28  arch/powerpc/kvm/powerpc.c:2170:kvm_vm_ioctl_irq_line（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/kvm/powerpc.c
候选值：kvm
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 2170 行：int kvm_vm_ioctl_irq_line(struct kvm *kvm, struct kvm_irq_level *irq_event, bool line_status)
#2 [条件] 第 2171 行：if (!irqchip_in_kernel(kvm))
#3 [出口] 第 2171 行：return -ENXIO;
#4 [使用] 第 2174 行：irq_event->status = kvm_set_irq(kvm, KVM_USERSPACE_IRQ_SOURCE_ID, irq_event->irq, irq_event->level, line_status);
判断语句是 #2。
可以点名要定义的函数：irqchip_in_kernel, kvm_set_irq
```

函数源码（第 2168～2178 行）：

```c
 2168  int kvm_vm_ioctl_irq_line(struct kvm *kvm, struct kvm_irq_level *irq_event,
 2169  			  bool line_status)
 2170  {
 2171  	if (!irqchip_in_kernel(kvm))
 2172  		return -ENXIO;
 2173  
 2174  	irq_event->status = kvm_set_irq(kvm, KVM_USERSPACE_IRQ_SOURCE_ID,
 2175  					irq_event->irq, irq_event->level,
 2176  					line_status);
 2177  	return 0;
 2178  }
```

## H29  arch/x86/include/asm/ftrace.h:52:arch_ftrace_get_regs（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/include/asm/ftrace.h
候选值：fregs
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 52 行：arch_ftrace_get_regs(struct ftrace_regs *fregs)
#2 [条件] 第 54 行：if (!arch_ftrace_regs(fregs)->regs.cs)
#3 [出口] 第 54 行：return NULL;
#4 [调用者传值] 第 193 行：return arch_ftrace_get_regs(fregs);
#5 [使用] 第 56 行：return &arch_ftrace_regs(fregs)->regs;
判断语句是 #2。
可以点名要定义的函数：arch_ftrace_get_regs
```

函数源码（第 51～57 行）：

```c
   51  arch_ftrace_get_regs(struct ftrace_regs *fregs)
   52  {
   53  	/* Only when FL_SAVE_REGS is set, cs will be non zero */
   54  	if (!arch_ftrace_regs(fregs)->regs.cs)
   55  		return NULL;
   56  	return &arch_ftrace_regs(fregs)->regs;
   57  }
```

调用者（继承来的，只列一层）：

- `include/linux/ftrace.h:189:ftrace_get_regs` 第 193 行：`return arch_ftrace_get_regs(fregs);`

## H30  net/kcm/kcmsock.c:1310:kcm_getsockopt（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：net/kcm/kcmsock.c
候选值：optlen
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1310 行：static int kcm_getsockopt(struct socket *sock, int level, int optname, char __user *optval, int __user *optlen)
#2 [条件] 第 1317 行：if (get_user(len, optlen))
#3 [出口] 第 1317 行：return -EFAULT;
#4 [使用] 第 1332 行：if (put_user(len, optlen)) return -EFAULT;
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 1308～1337 行）：

```c
 1308  static int kcm_getsockopt(struct socket *sock, int level, int optname,
 1309  			  char __user *optval, int __user *optlen)
 1310  {
 1311  	struct kcm_sock *kcm = kcm_sk(sock->sk);
 1312  	int val, len;
 1313  
 1314  	if (level != SOL_KCM)
 1315  		return -ENOPROTOOPT;
 1316  
 1317  	if (get_user(len, optlen))
 1318  		return -EFAULT;
 1319  
 1320  	len = min_t(unsigned int, len, sizeof(int));
 1321  	if (len < 0)
 1322  		return -EINVAL;
 1323  
 1324  	switch (optname) {
 1325  	case KCM_RECV_DISABLE:
 1326  		val = kcm->rx_disabled;
 1327  		break;
 1328  	default:
 1329  		return -ENOPROTOOPT;
 1330  	}
 1331  
 1332  	if (put_user(len, optlen))
 1333  		return -EFAULT;
 1334  	if (copy_to_user(optval, &val, len))
 1335  		return -EFAULT;
 1336  	return 0;
 1337  }
```
