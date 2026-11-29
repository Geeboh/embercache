import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("report", ROOT / "scripts/report.py")
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.history = Path(self.temp.name) / "history.jsonl"

    def test_append_and_summary(self):
        report.append(self.history, {"median_seconds": 2, "label": "a"})
        report.append(self.history, {"median_seconds": 4, "label": "b"})
        records = report.load(self.history)
        summary = report.summary(records)
        self.assertEqual(summary["count"], 2)
        self.assertEqual(summary["median_seconds"], 3)
        self.assertEqual(summary["spread_seconds"], 2)

    def test_missing_measurements_are_explicit(self):
        self.assertEqual(report.summary([])["status"], "NO_DATA")

    def test_html_escapes_record_content(self):
        html = report.render_html([{"label": "<script>alert(1)</script>"}])
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_malformed_history_is_rejected(self):
        self.history.write_text("not json\n")
        with self.assertRaisesRegex(ValueError, "history"):
            report.load(self.history)


if __name__ == "__main__":
    unittest.main()
