import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("documenter", ROOT / "tools/documenter.py")
documenter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(documenter)


class DocumenterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "repo"
        (self.root / "scripts").mkdir(parents=True)
        (self.root / "tests").mkdir()
        (self.root / "VERSION").write_text("9.9.9\n")
        (self.root / "scripts/example.py").write_text("print('example')\n")
        (self.root / "tests/test_example.py").write_text("pass\n")

    def test_generate_writes_fresh_reference_docs(self):
        output = Path(self.temp.name) / "docs-out"
        result = documenter.generate(self.root, output)
        self.assertEqual(result["version"], "9.9.9")
        self.assertTrue((output / "README.md").is_file())
        self.assertTrue((output / "REFERENCE.md").is_file())
        self.assertIn("scripts/example.py", (output / "REFERENCE.md").read_text())

    def test_existing_output_requires_explicit_replace(self):
        output = Path(self.temp.name) / "docs-out"
        output.mkdir()
        (output / "owned.md").write_text("keep\n")
        with self.assertRaisesRegex(FileExistsError, "output"):
            documenter.generate(self.root, output)
        self.assertEqual((output / "owned.md").read_text(), "keep\n")


if __name__ == "__main__":
    unittest.main()
