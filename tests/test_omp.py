import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("omp", ROOT / "scripts/omp.py")
omp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(omp)
install_spec = importlib.util.spec_from_file_location("install", ROOT / "install.py")
installer = importlib.util.module_from_spec(install_spec)
install_spec.loader.exec_module(installer)


class OmpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.agent = Path(self.temp.name) / "agent"

    def test_empty_agent_is_explicit(self):
        result = omp.discover(self.agent)
        self.assertEqual(result["schema_version"], "0.6-omp")
        self.assertFalse(result["installed"])
        self.assertFalse(result["rule_present"])

    def test_managed_install_is_discovered_without_config_scan(self):
        with patch.object(installer, "EMBEDDED_FILES", {"SKILL.md": "skill\n"}):
            installer.perform("install", self.agent)
        (self.agent / "config.yml").write_text("secret: do-not-read\n")
        result = omp.discover(self.agent)
        self.assertTrue(result["installed"])
        self.assertTrue(result["managed"])
        self.assertTrue(result["rule_present"])
        self.assertNotIn("secret", str(result))


if __name__ == "__main__":
    unittest.main()
