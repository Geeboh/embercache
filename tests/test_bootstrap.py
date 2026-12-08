import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/Geeboh/embercache/archive/refs/heads/main.tar.gz"
spec = importlib.util.spec_from_file_location("install", ROOT / "install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.downloads = self.root / "download temp"
        self.downloads.mkdir()
        self.sentinel = self.downloads / "outside-sentinel"
        self.sentinel.write_text("keep\n", encoding="utf-8")
        self.agent = self.root / "agent directory with spaces"
        self.default_agent = self.home / ".omp" / "agent"
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.curl_marker = self.root / "curl-used"
        self.fixture_dir = self.root / "fixtures"
        self.fixture_dir.mkdir()
        self.base_archive = self.make_archive("base")
        self.changed_archive = self.make_archive("changed", "9.8.7-test", "\nChanged fixture.\n")
        self.missing_installer_archive = self.make_archive("missing-installer", include_installer=False)
        self.python_error_archive = self.make_archive("python-error", version_bytes=b"\xff\n")
        self.invalid_archive = self.fixture_dir / "invalid.tar.gz"
        self.invalid_archive.write_bytes(b"not a gzip tar archive")
        self.write_curl_stub()

        self.env = os.environ.copy()
        for name in ("OMP_PROFILE", "PI_PROFILE", "PI_CONFIG_DIR", "PI_CODING_AGENT_DIR"):
            self.env.pop(name, None)
        self.env.update({
            "HOME": str(self.home),
            "TMPDIR": str(self.downloads),
            "PATH": str(self.bin) + os.pathsep + self.env.get("PATH", ""),
            "BOOTSTRAP_TMPDIR": str(self.downloads),
            "BOOTSTRAP_CURL_MARKER": str(self.curl_marker),
        })

    def make_archive(self, name, version=None, skill_suffix=None, include_installer=True, version_bytes=None):
        checkout = self.fixture_dir / f"{name}-checkout"
        checkout.mkdir()
        if include_installer:
            shutil.copy2(ROOT / "install.py", checkout / "install.py")
        if version_bytes is None:
            checkout.joinpath("VERSION").write_text(
                version if version is not None else (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
                encoding="utf-8",
            )
        else:
            checkout.joinpath("VERSION").write_bytes(version_bytes)
        for relative, content in installer.payload().items():
            if relative == "SKILL.md" and skill_suffix is not None:
                content += skill_suffix
            target = checkout / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        archive = self.fixture_dir / f"{name}.tar.gz"
        with tarfile.open(archive, "w:gz") as bundle:
            bundle.add(checkout, arcname=f"{name}-enclosing-directory")
        return archive

    def write_curl_stub(self):
        curl = self.bin / "curl"
        curl.write_text(
            "#!/bin/sh\n"
            "if [ \"$#\" -ne 4 ] || [ \"$1\" != -fsSL ] || [ \"$2\" != -o ] ||\n"
            f"   [ \"$4\" != '{URL}' ]; then\n"
            "    printf '%s\\n' 'unexpected curl invocation' >&2\n"
            "    exit 91\n"
            "fi\n"
            "case \"$3\" in\n"
            "    \"$BOOTSTRAP_TMPDIR\"/embercache-install.*/archive.tar.gz) ;;\n"
            "    *) printf '%s\\n' 'unexpected curl output path' >&2; exit 92 ;;\n"
            "esac\n"
            ": > \"$BOOTSTRAP_CURL_MARKER\"\n"
            "if [ \"${BOOTSTRAP_CURL_MODE:-success}\" = fail ]; then\n"
            "    exit 22\n"
            "fi\n"
            "cp \"$BOOTSTRAP_FIXTURE\" \"$3\"\n",
            encoding="utf-8",
        )
        curl.chmod(0o755)

    def assert_download_cleanup(self):
        self.assertEqual(list(self.downloads.iterdir()), [self.sentinel])
        self.assertEqual(self.sentinel.read_text(encoding="utf-8"), "keep\n")

    def run_bootstrap(self, *args, fixture=None, curl_mode="success", extra_env=None):
        self.curl_marker.unlink(missing_ok=True)
        env = self.env.copy()
        env.update({
            "BOOTSTRAP_FIXTURE": str(fixture or self.base_archive),
            "BOOTSTRAP_CURL_MODE": curl_mode,
        })
        if extra_env:
            env.update(extra_env)
        result = subprocess.run(
            ["sh", "-s", "--", *(os.fspath(arg) for arg in args)],
            input=(ROOT / "install.sh").read_text(encoding="utf-8"),
            text=True,
            capture_output=True,
            cwd=ROOT,
            env=env,
        )
        self.assert_download_cleanup()
        return result

    def prepare_agent(self, agent):
        agent.mkdir(parents=True, exist_ok=True)
        (agent / "RULES.md").write_text("Unrelated rules\n", encoding="utf-8")
        (agent / "config.yml").write_text("models: untouched\n", encoding="utf-8")

    def assert_install_succeeded(self, result, agent):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["changed"])
        self.assertTrue((agent / "skills/embercache/SKILL.md").is_file())

    def test_default_and_explicit_install_preserve_rules_and_configuration(self):
        for agent, args in (
            (self.default_agent, ()),
            (self.agent, ("install", "--agent-dir", self.agent)),
        ):
            with self.subTest(agent=agent):
                self.prepare_agent(agent)
                result = self.run_bootstrap(*args)
                self.assert_install_succeeded(result, agent)
                self.assertEqual((agent / "RULES.md").read_text(encoding="utf-8").split("\n", 1)[0], "Unrelated rules")
                self.assertEqual((agent / "config.yml").read_text(encoding="utf-8"), "models: untouched\n")
                status = self.run_bootstrap("status", "--agent-dir", agent)
                self.assertEqual(status.returncode, 0, status.stderr)
                self.assertTrue(json.loads(status.stdout)["installed"])

    def test_update_installs_when_absent_and_identical_update_is_noop(self):
        first = self.run_bootstrap("update", "--agent-dir", self.agent)
        self.assert_install_succeeded(first, self.agent)
        backups = sorted((self.agent / "embercache-backups").iterdir())
        self.assertEqual(len(backups), 1)

        second = self.run_bootstrap("update", "--agent-dir", self.agent)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertFalse(json.loads(second.stdout)["changed"])
        self.assertEqual(sorted((self.agent / "embercache-backups").iterdir()), backups)

    def test_changed_update_replaces_managed_files_and_keeps_user_files(self):
        first = self.run_bootstrap("install", "--agent-dir", self.agent)
        self.assert_install_succeeded(first, self.agent)
        target = self.agent / "skills/embercache"
        old_skill = (target / "SKILL.md").read_text(encoding="utf-8")
        extra = target / "my-notes.txt"
        extra.write_text("user file\n", encoding="utf-8")

        changed = self.run_bootstrap("update", "--agent-dir", self.agent, fixture=self.changed_archive)
        self.assertEqual(changed.returncode, 0, changed.stderr)
        result = json.loads(changed.stdout)
        self.assertTrue(result["changed"])
        self.assertIn("Changed fixture.", (target / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(extra.read_text(encoding="utf-8"), "user file\n")
        backup_skill = Path(result["backup_dir"]) / "embercache/SKILL.md"
        self.assertEqual(backup_skill.read_text(encoding="utf-8"), old_skill)
        status = self.run_bootstrap("status", "--agent-dir", self.agent, fixture=self.changed_archive)
        self.assertEqual(json.loads(status.stdout)["version"], "9.8.7-test")

    def test_uninstall_keeps_user_data_and_second_uninstall_is_noop(self):
        self.prepare_agent(self.agent)
        cache = self.agent / "cache sentinel"
        cache.mkdir()
        (cache / "artifact").write_text("keep\n", encoding="utf-8")
        original_rules = (self.agent / "RULES.md").read_text(encoding="utf-8")
        installed = self.run_bootstrap("install", "--agent-dir", self.agent)
        self.assert_install_succeeded(installed, self.agent)

        removed = self.run_bootstrap("uninstall", "--agent-dir", self.agent)
        self.assertEqual(removed.returncode, 0, removed.stderr)
        result = json.loads(removed.stdout)
        self.assertTrue(result["changed"])
        self.assertFalse((self.agent / "skills/embercache").exists())
        rules_after = (self.agent / "RULES.md").read_text(encoding="utf-8")
        self.assertTrue(rules_after.startswith(original_rules))
        self.assertNotIn("<!-- embercache:begin -->", rules_after)
        self.assertEqual((self.agent / "config.yml").read_text(encoding="utf-8"), "models: untouched\n")
        self.assertEqual((cache / "artifact").read_text(encoding="utf-8"), "keep\n")
        self.assertTrue((Path(result["backup_dir"]) / "embercache/SKILL.md").is_file())
        backups = sorted((self.agent / "embercache-backups").iterdir())

        again = self.run_bootstrap("uninstall", "--agent-dir", self.agent)
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertFalse(json.loads(again.stdout)["changed"])
        self.assertEqual(sorted((self.agent / "embercache-backups").iterdir()), backups)

    def test_dry_run_creates_no_installation(self):
        result = self.run_bootstrap("install", "--agent-dir", self.agent, "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["dry_run"])
        self.assertFalse(self.agent.exists())

    def test_custom_profile_requires_explicit_spaced_agent_directory(self):
        result = self.run_bootstrap("install", extra_env={"OMP_PROFILE": "research"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("--agent-dir", result.stderr)
        self.assertFalse(self.default_agent.exists())

        explicit = self.run_bootstrap(
            "install", "--agent-dir", self.agent,
            extra_env={"OMP_PROFILE": "research"},
        )
        self.assert_install_succeeded(explicit, self.agent)

    def test_local_edits_block_update_and_uninstall_without_mutation(self):
        installed = self.run_bootstrap("install", "--agent-dir", self.agent)
        self.assert_install_succeeded(installed, self.agent)
        target = self.agent / "skills/embercache"
        edited = target / "SKILL.md"
        edited.write_text("local edit\n", encoding="utf-8")
        state_before = (target / ".embercache-install.json").read_bytes()
        rules_before = (self.agent / "RULES.md").read_bytes()
        backups_before = sorted((self.agent / "embercache-backups").iterdir())

        for action in ("update", "uninstall"):
            with self.subTest(action=action):
                result = self.run_bootstrap(action, "--agent-dir", self.agent)
                self.assertEqual(result.returncode, 2)
                self.assertIn("Locally edited", result.stderr)
                self.assertEqual(edited.read_text(encoding="utf-8"), "local edit\n")
                self.assertEqual((target / ".embercache-install.json").read_bytes(), state_before)
                self.assertEqual((self.agent / "RULES.md").read_bytes(), rules_before)
                self.assertEqual(sorted((self.agent / "embercache-backups").iterdir()), backups_before)

    def test_invalid_action_and_help_do_not_download(self):
        invalid = self.run_bootstrap("publish")
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("Usage:", invalid.stderr)
        self.assertFalse(self.curl_marker.exists())

        for option in ("-h", "--help"):
            with self.subTest(option=option):
                help_result = self.run_bootstrap(option)
                self.assertEqual(help_result.returncode, 0)
                self.assertIn("Usage:", help_result.stdout)
                self.assertFalse(self.curl_marker.exists())

    def test_download_archive_and_missing_installer_fail_without_installing(self):
        failed_download = self.run_bootstrap(
            "install", "--agent-dir", self.agent, curl_mode="fail",
        )
        self.assertEqual(failed_download.returncode, 22)
        self.assertTrue(self.curl_marker.exists())
        self.assertFalse(self.agent.exists())

        invalid_archive = self.run_bootstrap(
            "install", "--agent-dir", self.agent, fixture=self.invalid_archive,
        )
        self.assertNotEqual(invalid_archive.returncode, 0)
        self.assertTrue(self.curl_marker.exists())
        self.assertFalse(self.agent.exists())

        missing_installer = self.run_bootstrap(
            "install", "--agent-dir", self.agent, fixture=self.missing_installer_archive,
        )
        self.assertEqual(missing_installer.returncode, 1)
        self.assertIn("does not contain install.py", missing_installer.stderr)
        self.assertFalse(self.agent.exists())

    def test_real_installer_and_python_errors_keep_nonzero_status(self):
        installer_error = self.run_bootstrap("rollback", "--agent-dir", self.agent)
        self.assertEqual(installer_error.returncode, 2)
        self.assertIn("rollback requires --backup-dir", installer_error.stderr)
        self.assertFalse(self.agent.exists())

        python_error = self.run_bootstrap(
            "install", "--agent-dir", self.agent, fixture=self.python_error_archive,
        )
        self.assertEqual(python_error.returncode, 1)
        self.assertIn("UnicodeDecodeError", python_error.stderr)
        self.assertFalse(self.agent.exists())


if __name__ == "__main__":
    unittest.main()
