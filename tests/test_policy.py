import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("policy", ROOT / "scripts/policy.py")
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


class PolicyTests(unittest.TestCase):
    def test_fixed_policy_is_default(self):
        result = policy.choose({})
        self.assertEqual(result["policy"], "fixed")
        self.assertFalse(result["adaptive"])

    def test_positive_measured_benefit_enables_adaptive(self):
        result = policy.choose({"adaptive": True, "baseline_seconds": 10, "candidate_seconds": 5,
                                "lookup_seconds": 1, "storage_seconds": 1, "transfer_seconds": 0, "maintenance_seconds": 0})
        self.assertTrue(result["adaptive"])
        self.assertGreater(result["net_benefit_seconds"], 0)

    def test_missing_measurement_falls_back(self):
        result = policy.choose({"adaptive": True, "baseline_seconds": 10})
        self.assertEqual(result["policy"], "fixed")
        self.assertEqual(result["reason"], "INCOMPLETE_MEASUREMENT")

    def test_negative_benefit_falls_back(self):
        result = policy.choose({"adaptive": True, "baseline_seconds": 10, "candidate_seconds": 9,
                                "lookup_seconds": 2, "storage_seconds": 1, "transfer_seconds": 0, "maintenance_seconds": 0})
        self.assertEqual(result["policy"], "fixed")
        self.assertEqual(result["reason"], "NO_NET_BENEFIT")


    def test_missing_maintenance_falls_back(self):
        result = policy.choose({"adaptive": True, "baseline_seconds": 10, "candidate_seconds": 5,
                                "lookup_seconds": 1, "storage_seconds": 1, "transfer_seconds": 0})
        self.assertEqual(result["reason"], "INCOMPLETE_MEASUREMENT")

    def test_maintenance_cost_can_disable_adaptive(self):
        result = policy.choose({"adaptive": True, "baseline_seconds": 10, "candidate_seconds": 5,
                                "lookup_seconds": 1, "storage_seconds": 1, "transfer_seconds": 0,
                                "maintenance_seconds": 4})
        self.assertEqual(result["policy"], "fixed")
        self.assertEqual(result["reason"], "NO_NET_BENEFIT")

if __name__ == "__main__":
    unittest.main()
