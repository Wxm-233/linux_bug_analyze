# recvrole4 判据修订 1（2026-12-03）

写于判据之后、**任何实现和运行之前**（只是读旧题核对规则时发现）。

**改 C10（值归错）**：只在“另一个形参被**判空**”时生效，即另一项是 `!x`、`x == NULL`、`NULL == x`、`x != NULL`；去掉原文里的“`x` 与常量比较”。

理由：recvrole3 的 H06 条件是 `change == KVM_MR_MOVE && kvm_page_track_has_external_user(kvm)`，`change` 和 `kvm` 两个形参都受约束，两位审查者都同意把它记成对 `kvm` 的使用前提。按原文，`change` 与常量比较会让 C10 把这个对的回答判成“值归错”。H05 的问题（`!vcpu && irq_is_private(kvm, intid)`，真正被检查的是另一个形参是否为空）在修订后仍会被 C10 拦下。

其余不变。
