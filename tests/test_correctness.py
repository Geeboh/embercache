import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("correctness", ROOT / "scripts/correctness.py")
correctness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(correctness)


class CorrectnessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.clean = Path(self.temp.name) / "clean"
        self.cached = Path(self.temp.name) / "cached"
        self.clean.mkdir()
        self.cached.mkdir()
        (self.clean / "output.txt").write_text("same\n")
        (self.cached / "output.txt").write_text("same\n")

    def test_equivalent_trees_pass(self):
        result = correctness.compare(self.clean, self.cached)
        self.assertTrue(result["equivalent"])
        self.assertEqual(result["mismatches"], [])

    def test_changed_file_is_reported(self):
        (self.cached / "output.txt").write_text("changed\n")
        result = correctness.compare(self.clean, self.cached)
        self.assertFalse(result["equivalent"])
        self.assertEqual(result["mismatches"][0]["reason"], "CONTENT_CHANGED")

    def test_missing_and_extra_files_are_reported(self):
        (self.clean / "missing.txt").write_text("x")
        (self.cached / "extra.txt").write_text("x")
        result = correctness.compare(self.clean, self.cached)
        self.assertEqual({item["reason"] for item in result["mismatches"]}, {"MISSING_OUTPUT", "EXTRA_OUTPUT"})


if __name__ == "__main__":
    unittest.main()
