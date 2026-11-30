# 修订 3a：2c 不再把 `is_vmalloc_addr` 一类当作“接收方能处理非线性地址”

2026-11-29，Claude。

写于按修订 3 在 df 上第一次运行之后。当时**代码还没冻结，父版本还没跑**，df 的 16 条候选也还没逐条判。

## 起因

修订 3 第一次运行，df 上只剩 16 条 A 候选。修订 2 时我和 Codex 都判“可能”、上游也已有补丁的 virtio_net 那条（`virtnet_xsk_pool_enable` 把 `&xsk_hdr` 交给 `virtqueue_map_single_attrs`）不见了。

查下来是 2c 造成的：
- `virtqueue_map_single_attrs` 里有 `dev_WARN_ONCE(..., is_vmalloc_addr(ptr), ...)`，碰到 vmalloc 地址就 WARN 并返回错误；
- 2c 把“对形参调用了 `is_vmalloc_addr`”当成了“能处理非线性地址”；
- 但这里的 `is_vmalloc_addr` 是用来**拒绝**的，拒绝恰恰就是缺陷的表现。

所以 2c 写错了。

## 改动

- 2c 里只保留真正会释放或处理非线性地址的函数：`vfree`、`kvfree`、`vunmap`、`vm_unmap_ram`、`iounmap`、`memunmap`、`dma_free_coherent`（第 3 个实参）、`dma_free_attrs`（第 3 个实参）、`kvfree_sensitive`；
- 去掉 `is_vmalloc_addr`、`is_vmalloc_or_module_addr`，因为单凭这一个调用分不清是“处理”还是“拒绝”；
- **已知代价**：修订 2 里 arm64 `kvm_arch_destroy_vm` 那条误报会回来（被调函数里先用 `is_vmalloc_or_module_addr` 判断后返回）；
- **夹具**：加一个例子，接收方用 `is_vmalloc_addr` 拒绝时照样报。

其余不变。改完重跑 df、冻结代码，然后才跑父版本。
