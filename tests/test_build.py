import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class StandaloneBuildTests(unittest.TestCase):
    def test_deterministic_installer_works_without_source_checkout(self):
        build = [sys.executable, str(ROOT / "tools/build_installer.py")]
        subprocess.run(build, check=True, capture_output=True)
        artifact = ROOT / "dist/install_embercache.py"
        first = hashlib.sha256(artifact.read_bytes()).hexdigest()
        subprocess.run(build, check=True, capture_output=True)
        self.assertEqual(first, hashlib.sha256(artifact.read_bytes()).hexdigest())
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            standalone = root / "installer.py"
            shutil.copy2(artifact, standalone)
            agent = root / "omp-agent"
            command = [sys.executable, str(standalone), "install", "--agent-dir", str(agent)]
            result = subprocess.run(command, cwd=root, check=True, text=True, capture_output=True)
            self.assertTrue(json.loads(result.stdout)["changed"])
            skill = agent / "skills/embercache"
            self.assertTrue((skill / "references/install-tooling.md").is_file())
            self.assertFalse((skill / "integrations").exists())
            self.assertTrue((skill / "scripts/benchmark.py").is_file())
            self.assertTrue((skill / "scripts/fingerprint.py").is_file())
            self.assertTrue((skill / "scripts/store.py").is_file())
            self.assertTrue((skill / "scripts/memo.py").is_file())
            self.assertTrue((skill / "scripts/policy.py").is_file())
            self.assertTrue((skill / "scripts/dashboard.py").is_file())
            self.assertTrue((skill / "dashboard/index.html").is_file())
            self.assertTrue((skill / "scripts/share.py").is_file())
            self.assertTrue((skill / "scripts/report.py").is_file())
            self.assertTrue((skill / "scripts/correctness.py").is_file())
            self.assertTrue((skill / "scripts/omp.py").is_file())
            self.assertTrue((skill / "scripts/config.py").is_file())
            self.assertTrue((skill / "scripts/graph.py").is_file())
            benchmark = subprocess.run(
                [sys.executable, str(skill / "scripts/benchmark.py"), "--project", str(root),
                 "--timeout", "5", "--", sys.executable, "-c", "print('ok')"],
                cwd=root, check=True, text=True, capture_output=True)
            self.assertEqual(json.loads(benchmark.stdout)["schema_version"], "0.3")
            detect = subprocess.run([sys.executable, str(skill / "scripts/cachectl.py"), "detect", "--project", str(root)],
                                    cwd=root, check=True, text=True, capture_output=True)
            self.assertEqual(json.loads(detect.stdout)["project"], str(root))
            again = subprocess.run(command, cwd=root, check=True, text=True, capture_output=True)
            self.assertFalse(json.loads(again.stdout)["changed"])

    def test_source_and_standalone_versions_match(self):
        expected = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        subprocess.run([sys.executable, str(ROOT / "tools/build_installer.py")], check=True, capture_output=True)
        namespace = {}
        exec(compile((ROOT / "dist/install_embercache.py").read_text(encoding="utf-8"),
                     "dist/install_embercache.py", "exec"), namespace)
        self.assertEqual(namespace["VERSION"], expected)



if __name__ == "__main__":
    unittest.main()
