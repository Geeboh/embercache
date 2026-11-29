import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("cachectl", ROOT / "scripts/cachectl.py")
cachectl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cachectl)


class DetectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)

    def test_conflicting_lockfiles_reported_without_selecting_manager(self):
        (self.project / "package.json").write_text('{"packageManager":"pnpm@10.0.0"}')
        (self.project / "package-lock.json").touch()
        (self.project / "pnpm-lock.yaml").touch()
        result = cachectl.detect(self.project)
        self.assertEqual(result["package_manager_hint"], "pnpm@10.0.0")
        self.assertEqual(result["lockfile_managers"], ["npm", "pnpm"])
        self.assertTrue(result["warnings"])

    def test_detect_does_not_execute_project_code_or_recurse_dependencies(self):
        (self.project / "package.json").write_text('{"scripts":{"preinstall":"exit 99"}}')
        (self.project / "node_modules/dependency").mkdir(parents=True)
        (self.project / "node_modules/dependency/Cargo.toml").touch()
        with patch.object(cachectl.subprocess, "run", side_effect=AssertionError("must not execute")):
            result = cachectl.detect(self.project)
        self.assertNotIn("rust", result["manifests"])
        self.assertIn("node_modules", result["local_state_present"])

    def test_missing_probe_is_reported(self):
        with patch.object(cachectl.shutil, "which", return_value=None):
            result = cachectl.probe(["missing-tool", "--version"], self.project)
        self.assertEqual(result["status"], "missing")

    def test_invalid_package_json_is_reported(self):
        (self.project / "package.json").write_text("invalid")
        self.assertTrue(cachectl.detect(self.project)["warnings"])

    def test_probes_disable_automatic_toolchain_downloads(self):
        completed = cachectl.subprocess.CompletedProcess([], 0, "version\n", "")
        with patch.object(cachectl.shutil, "which", return_value="/usr/bin/example"):
            with patch.object(cachectl.subprocess, "run", return_value=completed) as run:
                result = cachectl.probe(["example", "--version"], self.project)
        self.assertEqual(result["status"], "ok")
        env = run.call_args.kwargs["env"]
        self.assertEqual(env["RUSTUP_AUTO_INSTALL"], "0")
        self.assertEqual(env["COREPACK_ENABLE_NETWORK"], "0")
        self.assertEqual(env["GOTOOLCHAIN"], "local")
        self.assertEqual(env["pnpm_config_pm_on_fail"], "error")
        self.assertEqual(env["npm_config_manage_package_manager_versions"], "false")

    def test_pip_probe_uses_isolated_python(self):
        (self.project / "pyproject.toml").touch()
        seen = []
        def record(command, project):
            seen.append(command)
            return {"command": command, "status": "mocked"}
        with patch.object(cachectl, "probe", side_effect=record):
            cachectl.doctor(self.project)
        pip = next(command for command in seen if "pip" in command)
        self.assertEqual(pip[1:4], ["-I", "-m", "pip"])

    def test_relative_path_executable_is_fixed_before_changing_cwd(self):
        completed = cachectl.subprocess.CompletedProcess([], 0, "version\n", "")
        with patch.object(cachectl.shutil, "which", return_value="bin/example"):
            with patch.object(cachectl.subprocess, "run", return_value=completed) as run:
                cachectl.probe(["example", "--version"], self.project)
        self.assertEqual(run.call_args.args[0][0], str(Path.cwd() / "bin/example"))

    def test_detect_adds_versioned_envelope_without_moving_legacy_fields(self):
        result = cachectl.detect(self.project)
        self.assertEqual(result["schema_version"], "0.2")
        self.assertEqual(result["command"], "detect")
        self.assertEqual(result["outcome"], "ok")
        self.assertTrue(result["timestamp"].endswith("Z"))
        self.assertEqual(result["project"], str(self.project.resolve()))
        self.assertIn("manifests", result)

    def test_doctor_adds_versioned_envelope_and_preserves_probe_statuses(self):
        result = cachectl.doctor(self.project)
        self.assertEqual(result["schema_version"], "0.2")
        self.assertEqual(result["command"], "doctor")
        self.assertEqual(result["outcome"], "ok")
        self.assertIn("probes", result)

    def test_invalid_project_emits_stable_error(self):
        output = []
        errors = []
        with patch("sys.stdout", new_callable=lambda: _Capture(output)):
            with patch("sys.stderr", new_callable=lambda: _Capture(errors)):
                code = cachectl.main(["detect", "--project", str(self.project / "missing")])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(errors[0])["error_code"], "invalid_project")

    def test_standalone_contract_fields_are_machine_readable(self):
        output = []
        with patch("sys.stdout", new_callable=lambda: _Capture(output)):
            self.assertEqual(cachectl.main(["detect", "--project", str(self.project)]), 0)
        result = json.loads(output[0])
        self.assertEqual(result["schema_version"], "0.2")
        self.assertEqual(result["outcome"], "ok")


class _Capture:
    def __init__(self, output):
        self.output = output

    def write(self, text):
        self.output.append(text)

    def flush(self):
        pass


if __name__ == "__main__":
    unittest.main()
