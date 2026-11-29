import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("dashboard", ROOT / "scripts/dashboard.py")
dashboard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dashboard)


class DashboardTests(unittest.TestCase):
    def test_status_options_runs_and_event_are_local(self):
        state = dashboard.DashboardState("0.2.0", [{"elapsed_seconds": 1.25}])
        status = state.status()
        self.assertEqual(status["version"], "0.2.0")
        self.assertEqual(status["state"], "ready")
        self.assertEqual(state.options()["refresh_ms"], 5000)
        self.assertEqual(state.runs()[0]["elapsed_seconds"], 1.25)
        event = json.loads(state.event())
        self.assertEqual(event["type"], "snapshot")
        self.assertEqual(event["data"]["status"]["state"], "ready")

    def test_options_are_bounded(self):
        state = dashboard.DashboardState("0.2.0", [])
        state.set_options({"refresh_ms": 1000})
        self.assertEqual(state.options()["refresh_ms"], 1000)
        with self.assertRaisesRegex(ValueError, "refresh_ms"):
            state.set_options({"refresh_ms": 10})


if __name__ == "__main__":
    unittest.main()
