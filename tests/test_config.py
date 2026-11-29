import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("config", ROOT / "scripts/config.py")
config = importlib.util.module_from_spec(spec)
spec.loader.exec_module(config)


class ConfigTests(unittest.TestCase):
    def test_precedence_and_explainability(self):
        result = config.resolve({"refresh_ms": 5000, "mode": "fixed"}, {"mode": "user"},
                                {"mode": "project"}, {"mode": "cli"})
        self.assertEqual(result["config"]["mode"], "cli")
        self.assertEqual(result["sources"]["mode"], "cli")

    def test_migration_preserves_unknown_fields(self):
        result = config.migrate({"schema_version": 1, "cache_dir": "old", "custom": 3})
        self.assertEqual(result["schema_version"], 2)
        self.assertEqual(result["store_root"], "old")
        self.assertEqual(result["custom"], 3)

    def test_unsupported_version_rejected(self):
        with self.assertRaisesRegex(ValueError, "schema"):
            config.migrate({"schema_version": 99})


if __name__ == "__main__":
    unittest.main()
