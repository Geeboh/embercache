import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("memo", ROOT / "scripts/memo.py")
memo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(memo)


class MemoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "memo"
        self.cwd = Path(self.temp.name)

    def command(self):
        return [sys.executable, "-c", "print('memo')"]

    def test_read_only_execution_then_verified_hit(self):
        first = memo.execute(self.root, self.command(), self.cwd, {"CC": "cc"}, "tool-1", read_only=True)
        self.assertFalse(first["hit"])
        self.assertEqual(first["provenance"]["tool_version"], "tool-1")
        with patch.object(memo.subprocess, "run", side_effect=AssertionError("hit executed command")):
            second = memo.execute(self.root, self.command(), self.cwd, {"CC": "cc"}, "tool-1", read_only=True)
        self.assertTrue(second["hit"])
        self.assertEqual(second["stdout"], "memo\n")
        self.assertEqual(second["key"], first["key"])

    def test_key_changes_with_environment_tool_version_and_working_directory(self):
        base = memo.key(self.command(), self.cwd, {"CC": "cc"}, "tool-1")
        self.assertNotEqual(base, memo.key(self.command(), self.cwd, {"CC": "clang"}, "tool-1"))
        self.assertNotEqual(base, memo.key(self.command(), self.cwd, {"CC": "cc"}, "tool-2"))
        other = Path(self.temp.name) / "other"
        other.mkdir()
        self.assertNotEqual(base, memo.key(self.command(), other, {"CC": "cc"}, "tool-1"))

    def test_side_effecting_execution_is_rejected(self):
        with self.assertRaisesRegex(PermissionError, "read-only"):
            memo.execute(self.root, self.command(), self.cwd, {}, "tool-1")


if __name__ == "__main__":
    unittest.main()
