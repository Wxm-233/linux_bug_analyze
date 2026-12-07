"""Git 仓库访问与提交信息提取。"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Sequence

from .models import CommitInfo


HASH_PATTERN = re.compile(r"^[0-9a-fA-F]{4,64}$")
DIFF_FILE_RE = re.compile(r"^diff --git a/(.*?) b/(.*?)$", re.MULTILINE)
HUNK_HEADER_RE = re.compile(r"^@@ [^\n]* @@", re.MULTILINE)
SEMANTIC_DIFF_SIGNAL_RE = re.compile(
    r"\b(?:CONFIG_\w+|BITS_PER_LONG|PAGE_SIZE|PAGE_SHIFT|endian\w*|"
    r"(?:cpu_to_(?:be|le)|(?:be|le)(?:16|32|64)_to_cpu)\w*|__(?:BIG|LITTLE)_ENDIAN|"
    r"compat\w*|u32|u64|s32|s64|uintptr_t|phys_addr_t|dma_addr_t|size_t|ssize_t|"
    r"unsigned\s+long|smp_[rw]?mb|smp_load_acquire|smp_store_release|"
    r"READ_ONCE|WRITE_ONCE|pte_\w+|pmd_\w+|pgd_\w+|tlb\w*|cache\w*|dma_\w+|"
    r"iommu\w*|align\w*|__packed|__aligned|ioctl|vdso|syscall)\b",
    re.IGNORECASE,
)


class GitRepositoryError(RuntimeError):
    """Git 命令无法完成请求。"""


def read_hashes(path: Path) -> list[str]:
    """读取、校验并按首次出现顺序去重 commit hash。"""

    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError as exc:
        raise GitRepositoryError(f"无法读取 hash 文件 {path}: {exc}") from exc

    hashes: list[str] = []
    seen: set[str] = set()
    for line_number, raw_line in enumerate(lines, start=1):
        value = raw_line.strip()
        if not value or value.startswith("#"):
            continue
        if not HASH_PATTERN.fullmatch(value):
            raise GitRepositoryError(
                f"{path} 第 {line_number} 行不是合法的十六进制 commit hash: {value!r}"
            )
        normalized = value.lower()
        if normalized not in seen:
            hashes.append(value)
            seen.add(normalized)
    if not hashes:
        raise GitRepositoryError(f"hash 文件为空：{path}")
    return hashes


def truncate_text_lines(text: str, max_chars: int, *, head_ratio: float = 0.65) -> tuple[str, bool]:
    """按完整行边界保留首尾（兼顾开头背景与末尾结论/Fixes/Closes 标签），避免切碎行或丢失尾部关键标签。"""

    if max_chars <= 0 or len(text) <= max_chars:
        return text, False
    lines = text.splitlines()
    if len(lines) <= 1:
        marker = f" ... [文本已截断：原始 {len(text)} 字符] ... "
        if max_chars <= len(marker):
            return marker[:max_chars], True
        avail = max_chars - len(marker)
        head = int(avail * head_ratio)
        tail = avail - head
        return text[:head] + marker + (text[-tail:] if tail else ""), True

    marker = f"\n... [中间已省略：原始 {len(text)} 字符，保留首尾完整行与末尾标签] ...\n"
    if max_chars <= len(marker) + 20:
        return text[:max_chars], True
    budget = max_chars - len(marker)
    head_budget = int(budget * head_ratio)
    tail_budget = budget - head_budget

    head_lines: list[str] = []
    used_head = 0
    head_idx = 0
    while head_idx < len(lines):
        line_cost = len(lines[head_idx]) + (1 if head_lines else 0)
        if used_head + line_cost > head_budget:
            break
        head_lines.append(lines[head_idx])
        used_head += line_cost
        head_idx += 1

    tail_lines: list[str] = []
    used_tail = 0
    tail_idx = len(lines) - 1
    rem_budget = tail_budget + max(0, head_budget - used_head)
    while tail_idx >= head_idx:
        line_cost = len(lines[tail_idx]) + (1 if tail_lines else 0)
        if used_tail + line_cost > rem_budget:
            break
        tail_lines.append(lines[tail_idx])
        used_tail += line_cost
        tail_idx -= 1
    tail_lines.reverse()

    if not head_lines and not tail_lines:
        return text[: budget // 2] + marker + text[-(budget - budget // 2) :], True
    return "\n".join(head_lines) + marker + "\n".join(tail_lines), True


def _file_priority(path: str, block: str, focus: set[str], arch_template_seen: dict[str, int]) -> int:
    """为多文件补丁按跨架构语义边界价值打分，避免按字母序截断丢失中间的 include/kernel/mm 核心改动。"""

    score = 0
    if path in focus:
        score += 60
    if path.startswith(("include/", "scripts/Makefile")) or "/include/" in path or path.endswith(("Kconfig", "Makefile")):
        score += 40
    elif path.startswith(("kernel/", "mm/", "virt/", "rust/", "tools/include/nolibc/", "lib/")) or re.match(
        r"^arch/[^/]+/(?:kernel|mm|lib|kvm)/", path
    ):
        score += 28
    elif path.startswith(("drivers/iommu/", "drivers/irqchip/", "drivers/acpi/", "drivers/of/", "drivers/pci/", "drivers/base/")):
        score += 24
    elif path.startswith(("Documentation/", "tools/testing/selftests/")) or "/boot/dts/" in path:
        score -= 25
    elif path.endswith((".c", ".h", ".S", ".rs")):
        score += 15

    changed_lines = [
        line[1:]
        for line in block.splitlines()
        if line[:1] in ("+", "-") and not line.startswith(("+++", "---"))
    ]
    changed_text = "\n".join(changed_lines)
    signal_hits = len({m.group(0).lower() for m in SEMANTIC_DIFF_SIGNAL_RE.finditer(changed_text)})
    score += min(signal_hits * 4, 24)

    # 同一跨架构重构若同时修改十几个 arch/<X>/<same_subpath>，保留前几个代表实现，优先把额度留给公共边界文件。
    arch_match = re.match(r"^arch/[^/]+/(.+)$", path)
    if arch_match:
        subpath = arch_match.group(1)
        seen = arch_template_seen.get(subpath, 0)
        arch_template_seen[subpath] = seen + 1
        if seen >= 3 and path not in focus:
            score -= min((seen - 2) * 8, 32)
    return score


def _strip_index_metadata(block: str) -> str:
    """仅在需要压缩时移除无语义的 git blob index 行，保留文件名与 hunk 上下文。"""

    return "\n".join(
        line for line in block.splitlines() if not line.startswith("index ")
    )


def _trim_single_file_block(block: str, budget: int) -> str:
    """按完整 hunk 或完整代码行裁剪超大单文件 diff，优先保留含跨架构语义线索的 hunk，绝不在行中间切断。"""

    lines = block.splitlines()
    if not lines:
        return ""
    hunk_starts = [i for i, line in enumerate(lines) if line.startswith("@@ ")]
    if len(hunk_starts) <= 1:
        kept, _ = truncate_text_lines(block, budget, head_ratio=0.7)
        return kept if len(kept) <= budget else kept[:budget]

    header = "\n".join(lines[: hunk_starts[0]])
    if len(header) + 40 >= budget:
        kept, _ = truncate_text_lines(block, budget, head_ratio=0.7)
        return kept if len(kept) <= budget else kept[:budget]

    hunks: list[tuple[int, int, str]] = []
    for idx, start in enumerate(hunk_starts):
        end = hunk_starts[idx + 1] if idx + 1 < len(hunk_starts) else len(lines)
        hunk_text = "\n".join(lines[start:end])
        changed = "\n".join(l[1:] for l in lines[start:end] if l[:1] in ("+", "-"))
        hits = len({m.group(0).lower() for m in SEMANTIC_DIFF_SIGNAL_RE.finditer(changed)})
        # 兼顾语义命中数以及首尾 hunk
        prio = hits * 5 + (4 if idx == 0 else 2 if idx == len(hunk_starts) - 1 else 0)
        hunks.append((idx, prio, hunk_text))

    selected_indices: set[int] = set()
    used = len(header)
    omitted_note_reserve = 55
    for idx, _prio, hunk_text in sorted(hunks, key=lambda item: (-item[1], len(item[2]), item[0])):
        cost = 1 + len(hunk_text)
        if used + cost + omitted_note_reserve <= budget:
            selected_indices.add(idx)
            used += cost

    if not selected_indices:
        first_idx, _, first_hunk = sorted(hunks, key=lambda item: (-item[1], item[0]))[0]
        rem = budget - len(header) - 2
        clipped_hunk, _ = truncate_text_lines(first_hunk, max(40, rem), head_ratio=0.75)
        out = header + "\n" + clipped_hunk
        return out if len(out) <= budget else out[:budget]

    parts = [header]
    omitted = len(hunks) - len(selected_indices)
    for idx, _, hunk_text in hunks:
        if idx in selected_indices:
            parts.append(hunk_text)
    if omitted > 0:
        note = f"... [该文件其余 {omitted} 个低信号 hunk 已省略] ..."
        if sum(len(p) for p in parts) + len(parts) + len(note) <= budget:
            parts.append(note)
    return "\n".join(parts)


def truncate_diff(
    diff: str,
    max_chars: int,
    *,
    focus_files: Sequence[str] = (),
) -> tuple[str, bool]:
    """结构化、语义优先截断 diff（保留完整行/hunk 与核心边界文件）；0 表示不截断。"""

    if max_chars == 0 or len(diff) <= max_chars:
        return diff, False

    fallback_marker = (
        f"\n\n... [diff 已截断：原始 {len(diff)} 字符；"
        "保留开头与结尾，可用 --max-diff-chars 0 禁用截断] ...\n\n"
    )
    matches = list(DIFF_FILE_RE.finditer(diff))
    if not matches or max_chars <= len(fallback_marker) + 120:
        if "\n" in diff and max_chars > len(fallback_marker) + 40:
            available = max_chars - len(fallback_marker)
            head_lines: list[str] = []
            tail_lines: list[str] = []
            lines = diff.splitlines()
            head_budget = available * 2 // 3
            used_h = 0
            hi = 0
            while hi < len(lines) and used_h + len(lines[hi]) + (1 if head_lines else 0) <= head_budget:
                used_h += len(lines[hi]) + (1 if head_lines else 0)
                head_lines.append(lines[hi])
                hi += 1
            rem = available - used_h
            used_t = 0
            ti = len(lines) - 1
            while ti >= hi and used_t + len(lines[ti]) + (1 if tail_lines else 0) <= rem:
                used_t += len(lines[ti]) + (1 if tail_lines else 0)
                tail_lines.append(lines[ti])
                ti -= 1
            tail_lines.reverse()
            if head_lines or tail_lines:
                return "\n".join(head_lines) + fallback_marker + "\n".join(tail_lines), True
        if max_chars <= len(fallback_marker):
            return fallback_marker[:max_chars], True
        available = max(0, max_chars - len(fallback_marker))
        head_size = available * 2 // 3
        tail_size = available - head_size
        tail = diff[-tail_size:] if tail_size else ""
        return diff[:head_size] + fallback_marker + tail, True

    focus_set = set(focus_files)
    arch_template_seen: dict[str, int] = {}
    file_blocks: list[dict[str, object]] = []
    for idx, m in enumerate(matches):
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(diff)
        raw_block = diff[start:end].strip("\n")
        compact_block = _strip_index_metadata(raw_block)
        path = m.group(2)
        adds = sum(1 for l in compact_block.splitlines() if l.startswith("+") and not l.startswith("+++"))
        dels = sum(1 for l in compact_block.splitlines() if l.startswith("-") and not l.startswith("---"))
        prio = _file_priority(path, compact_block, focus_set, arch_template_seen)
        file_blocks.append(
            {
                "idx": idx,
                "path": path,
                "block": compact_block,
                "prio": prio,
                "stat": f"{path}(+{adds}/-{dels})",
            }
        )

    # 若仅移除 git index 元数据行后已能完整放下全部代码变更，则无需真正丢弃任何代码行！
    all_compact = "\n".join(str(b["block"]) for b in file_blocks)
    if len(all_compact) <= max_chars:
        return all_compact, False

    # 预留截断说明空间，确保总长度严格 <= max_chars 且包含 "diff 已截断" 标记
    marker_reserve = min(420, max(140, max_chars // 6))
    content_budget = max(80, max_chars - marker_reserve)

    ranked = sorted(
        file_blocks,
        key=lambda b: (-int(b["prio"]), len(str(b["block"])), int(b["idx"])),
    )
    chosen: dict[int, str] = {}
    partial_files: list[str] = []
    used = 0
    for item in ranked:
        idx = int(item["idx"])
        block_str = str(item["block"])
        sep = 1 if chosen else 0
        if used + sep + len(block_str) <= content_budget:
            chosen[idx] = block_str
            used += sep + len(block_str)
        elif content_budget - used - sep >= 220:
            trimmed = _trim_single_file_block(block_str, content_budget - used - sep)
            if trimmed:
                chosen[idx] = trimmed
                partial_files.append(str(item["path"]))
                used += sep + len(trimmed)

    if not chosen:
        top = ranked[0]
        chosen[int(top["idx"])] = _trim_single_file_block(str(top["block"]), content_budget)
        partial_files.append(str(top["path"]))

    omitted_stats = [str(b["stat"]) for b in file_blocks if int(b["idx"]) not in chosen]
    ordered_blocks = [chosen[int(b["idx"])] for b in file_blocks if int(b["idx"]) in chosen]
    body_text = "\n".join(ordered_blocks)

    omitted_preview = ", ".join(omitted_stats[:8])
    if len(omitted_stats) > 8:
        omitted_preview += f" 等共 {len(omitted_stats)} 个文件"
    detail_parts = [f"保留 {len(chosen)}/{len(file_blocks)} 个高优先级边界文件"]
    if partial_files:
        detail_parts.append(f"部分裁剪 {len(partial_files)} 个超大文件")
    if omitted_stats:
        detail_parts.append(f"省略: {omitted_preview}")
    marker = f"\n\n... [diff 已截断：原始 {len(diff)} 字符；{'；'.join(detail_parts)}] ...\n"

    if len(body_text) + len(marker) > max_chars:
        short_marker = f"\n... [diff 已截断：原始 {len(diff)} 字符；保留 {len(chosen)}/{len(file_blocks)} 文件] ...\n"
        marker = short_marker
        if len(body_text) + len(marker) > max_chars:
            body_text, _ = truncate_text_lines(body_text, max(1, max_chars - len(marker)))

    return body_text + marker, True


class GitRepository:
    """只负责从本地 Git 仓库读取提交事实。"""

    def __init__(self, path: Path):
        self.path = path.resolve()

    def _run(self, args: Sequence[str]) -> str:
        try:
            proc = subprocess.run(
                ["git", *args],
                cwd=self.path,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=True,
            )
        except FileNotFoundError as exc:
            raise GitRepositoryError("未找到 git 可执行程序。") from exc
        except (OSError, subprocess.CalledProcessError) as exc:
            stderr = getattr(exc, "stderr", "") or ""
            detail = stderr.strip() or str(exc)
            raise GitRepositoryError(f"git {' '.join(args)} 执行失败：{detail}") from exc
        return proc.stdout

    def validate(self) -> None:
        if not self.path.is_dir():
            raise GitRepositoryError(f"Linux 源码目录不存在：{self.path}")
        if self._run(["rev-parse", "--is-inside-work-tree"]).strip() != "true":
            raise GitRepositoryError(f"不是 Git 工作树：{self.path}")

    def resolve_hash(self, commit_hash: str) -> str:
        if not HASH_PATTERN.fullmatch(commit_hash):
            raise GitRepositoryError(f"不是合法的十六进制 commit hash：{commit_hash!r}")
        return self._run(
            ["rev-parse", "--verify", f"{commit_hash}^{{commit}}"]
        ).strip()

    def get_commit(
        self,
        requested_hash: str,
        max_diff_chars: int,
        *,
        include_diff: bool = True,
    ) -> CommitInfo:
        canonical_hash = self.resolve_hash(requested_hash)
        metadata = self._run(
            [
                "show",
                "-s",
                "--date=short",
                "--format=%H%x00%an%x00%ad%x00%B",
                canonical_hash,
            ]
        )
        parts = metadata.split("\x00", 3)
        if len(parts) != 4:
            raise GitRepositoryError(f"无法解析提交元数据：{requested_hash}")
        full_message = parts[3].strip()
        message_lines = full_message.splitlines()
        subject = message_lines[0].strip() if message_lines else ""
        body = "\n".join(message_lines[1:]).strip()

        files_raw = self._run(
            ["show", "--name-only", "--format=", "--no-ext-diff", canonical_hash]
        )
        files = tuple(line.strip() for line in files_raw.splitlines() if line.strip())
        full_diff = ""
        if include_diff:
            full_diff = self._run(
                [
                    "show",
                    "--format=",
                    "--find-renames",
                    "--find-copies",
                    "--unified=3",
                    "--no-ext-diff",
                    canonical_hash,
                ]
            ).strip()
        diff, truncated = truncate_diff(full_diff, max_diff_chars)
        return CommitInfo(
            requested_hash=requested_hash,
            hash=parts[0].strip(),
            author=parts[1].strip(),
            date=parts[2].strip(),
            subject=subject,
            body=body,
            files=files,
            diff=diff,
            diff_truncated=truncated,
            original_diff_chars=len(full_diff),
        )
