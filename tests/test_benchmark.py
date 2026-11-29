import hashlib
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("benchmark", ROOT / "scripts/benchmark.py")
benchmark = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchmark)


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)

    def test_success_records_samples_and_output_digests(self):
        result = benchmark.run([sys.executable, "-c", "print('ok')"], self.project, repeat=2, timeout=5)
        self.assertEqual(result["schema_version"], "0.3")
        self.assertEqual(result["outcome"], "ok")
        self.assertEqual(result["repetitions"], 2)
        self.assertEqual(len(result["samples"]), 2)
        self.assertTrue(all(sample["status"] == "ok" for sample in result["samples"]))
        self.assertGreaterEqual(result["median_seconds"], 0)
        self.assertGreaterEqual(result["spread_seconds"], 0)
        self.assertEqual(result["samples"][0]["stdout_sha256"], hashlib.sha256(b"ok\n").hexdigest())

    def test_arguments_are_not_interpreted_by_a_shell(self):
        result = benchmark.run(["/bin/echo", "$HOME"], self.project, timeout=5)
        self.assertEqual(result["samples"][0]["stdout_sha256"], hashlib.sha256(b"$HOME\n").hexdigest())

    def test_failed_command_is_reported_without_fake_timing(self):
        result = benchmark.run([sys.executable, "-c", "raise SystemExit(3)"], self.project, timeout=5)
        self.assertEqual(result["outcome"], "failed")
        self.assertEqual(result["samples"][0]["status"], "failed")
        self.assertEqual(result["samples"][0]["returncode"], 3)

    def test_timeout_is_reported(self):
        result = benchmark.run([sys.executable, "-c", "import time; time.sleep(1)"], self.project, timeout=0.01)
        self.assertEqual(result["outcome"], "timeout")
        self.assertEqual(result["samples"][0]["status"], "timeout")

    def test_limits_are_validated(self):
        with self.assertRaisesRegex(ValueError, "repeat"):
            benchmark.run([sys.executable, "-c", "pass"], self.project, repeat=0)
        with self.assertRaisesRegex(ValueError, "timeout"):
            benchmark.run([sys.executable, "-c", "pass"], self.project, timeout=0)


if __name__ == "__main__":
    unittest.main()
