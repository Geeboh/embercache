import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("graph", ROOT / "scripts/graph.py")
graph = importlib.util.module_from_spec(spec)
spec.loader.exec_module(graph)


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "pkg").mkdir()
        (self.root / "pkg/a.py").write_text("from pkg.b import value\n")
        (self.root / "pkg/b.py").write_text("from pkg.c import value\n")
        (self.root / "pkg/c.py").write_text("value = 1\n")
        (self.root / "requirements.lock").write_text("x==1\n")

    def test_transitive_python_closure_is_deterministic(self):
        result = graph.closure(self.root, ["pkg/a.py"])
        self.assertEqual(result, ["pkg/a.py", "pkg/b.py", "pkg/c.py", "requirements.lock"])

    def test_from_import_aliases_are_included(self):
        (self.root / "pkg/__init__.py").write_text("")
        (self.root / "pkg/a.py").write_text("from pkg import b\n")
        result = graph.closure(self.root, ["pkg/a.py"])
        self.assertIn("pkg/b.py", result)
        self.assertIn("pkg/c.py", result)

        (self.root / "pkg/a.py").write_text("from . import b\n")
        result = graph.closure(self.root, ["pkg/a.py"])
        self.assertIn("pkg/b.py", result)

    def test_unknown_seed_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "seed"):
            graph.closure(self.root, ["missing.py"])


if __name__ == "__main__":
    unittest.main()
