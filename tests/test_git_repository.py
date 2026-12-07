from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from linux_bug_analyze.git_repository import (
    GitRepositoryError,
    read_hashes,
    truncate_diff,
    truncate_text_lines,
)


class HashFileTests(TestCase):
    def test_reads_comments_and_deduplicates(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "hashes.txt"
            path.write_text("# comment\nAbCd\n\nabcd\n1234\n", encoding="utf-8")
            self.assertEqual(read_hashes(path), ["AbCd", "1234"])

    def test_rejects_non_hash_revision(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "hashes.txt"
            path.write_text("HEAD\n", encoding="utf-8")
            with self.assertRaises(GitRepositoryError):
                read_hashes(path)


class TruncateDiffTests(TestCase):
    def test_zero_keeps_complete_diff(self) -> None:
        self.assertEqual(truncate_diff("abcdef", 0), ("abcdef", False))

    def test_truncation_keeps_both_ends_and_limit(self) -> None:
        diff = "A" * 500 + "B" * 500
        result, truncated = truncate_diff(diff, 200)
        self.assertTrue(truncated)
        self.assertLessEqual(len(result), 200)
        self.assertTrue(result.startswith("A"))
        self.assertTrue(result.endswith("B"))
        self.assertIn("diff 已截断", result)

    def test_smart_diff_prioritizes_middle_boundary_code_over_docs_and_selftests(self) -> None:
        docs_block = (
            "diff --git a/Documentation/foo.rst b/Documentation/foo.rst\n"
            "index 1111111..2222222 100644\n"
            "--- a/Documentation/foo.rst\n+++ b/Documentation/foo.rst\n"
            "@@ -1,3 +1,30 @@\n" + "".join(f"+doc filler line {i}\n" for i in range(60))
        )
        core_block = (
            "diff --git a/include/linux/sched.h b/include/linux/sched.h\n"
            "index 3333333..4444444 100644\n"
            "--- a/include/linux/sched.h\n+++ b/include/linux/sched.h\n"
            "@@ -10,2 +10,3 @@\n"
            "-int copy_sighand(unsigned long clone_flags);\n"
            "+int copy_sighand(u64 clone_flags);\n"
        )
        test_block = (
            "diff --git a/tools/testing/selftests/foo.c b/tools/testing/selftests/foo.c\n"
            "index 5555555..6666666 100644\n"
            "--- a/tools/testing/selftests/foo.c\n+++ b/tools/testing/selftests/foo.c\n"
            "@@ -1,3 +1,30 @@\n" + "".join(f"+selftest line {i}\n" for i in range(60))
        )
        full_diff = "\n".join([docs_block, core_block, test_block])
        result, truncated = truncate_diff(full_diff, 900)
        self.assertTrue(truncated)
        self.assertLessEqual(len(result), 900)
        self.assertIn("include/linux/sched.h", result)
        self.assertIn("+int copy_sighand(u64 clone_flags);", result)
        self.assertIn("diff 已截断", result)

    def test_truncate_text_lines_preserves_trailing_fixes_tag_and_whole_lines(self) -> None:
        lines = ["Problem summary on 32-bit arch"] + [f"stack frame #{i}: 0xffff0000" for i in range(80)] + [
            "Root cause: unsigned long truncated 64-bit flag.",
            'Fixes: 1234567890ab ("introduce clone3")',
        ]
        clipped, shortened = truncate_text_lines("\n".join(lines), 400)
        self.assertTrue(shortened)
        self.assertLessEqual(len(clipped), 400)
        self.assertIn("Problem summary on 32-bit arch", clipped)
        self.assertIn('Fixes: 1234567890ab ("introduce clone3")', clipped)
