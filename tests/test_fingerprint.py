import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("fingerprint", ROOT / "scripts/fingerprint.py")
fingerprint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fingerprint)


class FingerprintTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        (self.project / "src").mkdir()
        (self.project / "src/main.py").write_text("print('ok')\n")
        (self.project / "requirements.lock").write_text("example==1\n")

    def test_digest_is_stable_for_same_inputs(self):
        first = fingerprint.capture(self.project, {"CC": "cc", "UNRELATED": "ignored"})
        second = fingerprint.capture(self.project, {"CC": "cc", "UNRELATED": "ignored"})
        self.assertEqual(first["digest"], second["digest"])
        self.assertEqual(first["files"], second["files"])
        self.assertNotIn("UNRELATED", first["environment"])

    def test_source_change_is_input_changed(self):
        before = fingerprint.capture(self.project, {"CC": "cc"})
        (self.project / "src/main.py").write_text("print('changed')\n")
        after = fingerprint.capture(self.project, {"CC": "cc"})
        result = fingerprint.compare(before, after)
        self.assertEqual(result["outcome"], "changed")
        self.assertIn("INPUT_CHANGED", result["reason_codes"])
        self.assertEqual(result["changed_files"], ["src/main.py"])

    def test_environment_change_is_input_changed(self):
        before = fingerprint.capture(self.project, {"CC": "cc"})
        after = fingerprint.capture(self.project, {"CC": "clang"})
        result = fingerprint.compare(before, after)
        self.assertIn("INPUT_CHANGED", result["reason_codes"])
        self.assertEqual(result["changed_environment"], ["CC"])

    def test_toolchain_change_is_toolchain_changed(self):
        before = fingerprint.capture(self.project, {})
        after = json.loads(json.dumps(before))
        after["toolchain"]["python"] = "other"
        after["digest"] = "different"
        result = fingerprint.compare(before, after)
        self.assertEqual(result["reason_codes"], ["TOOLCHAIN_CHANGED"])

    def test_same_inputs_are_unchanged(self):
        before = fingerprint.capture(self.project, {})
        result = fingerprint.compare(before, fingerprint.capture(self.project, {}))
        self.assertEqual(result, {"outcome": "unchanged", "reason_codes": [], "changed_files": [], "changed_environment": []})


if __name__ == "__main__":
    unittest.main()
