import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("install", ROOT / "install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.agent = Path(self.temp.name) / "agent"
        self.sample = {"SKILL.md": "---\nname: embercache\ndescription: test\n---\n", "references/one.md": "one\n"}
        self.mock = patch.object(installer, "EMBEDDED_FILES", self.sample)
        self.mock.start()
        self.addCleanup(self.mock.stop)

    def test_dry_run_creates_nothing(self):
        plan = installer.perform("install", self.agent, True)
        self.assertTrue(plan["dry_run"])
        self.assertFalse(self.agent.exists())

    def test_install_preserves_rules_and_unrelated_configuration(self):
        self.agent.mkdir()
        (self.agent / "RULES.md").write_text("Existing rules\n")
        (self.agent / "config.yml").write_text("models: untouched\n")
        result = installer.perform("install", self.agent)
        self.assertTrue((self.agent / "RULES.md").read_text().startswith("Existing rules\n"))
        self.assertEqual((self.agent / "config.yml").read_text(), "models: untouched\n")
        self.assertEqual((Path(result["backup_dir"]) / "RULES.md").read_text(), "Existing rules\n")
        self.assertTrue(installer.perform("status", self.agent)["installed"])

    def test_second_install_is_noop(self):
        installer.perform("install", self.agent)
        before = list((self.agent / "embercache-backups").iterdir())
        result = installer.perform("install", self.agent)
        self.assertFalse(result["changed"])
        self.assertEqual(before, list((self.agent / "embercache-backups").iterdir()))
        self.assertEqual((self.agent / "RULES.md").read_text().count(installer.BEGIN), 1)

    def test_unmanaged_skill_refused(self):
        target = self.agent / "skills/embercache"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("My authored skill\n")
        with self.assertRaisesRegex(ValueError, "not managed"):
            installer.perform("install", self.agent)
        self.assertEqual((target / "SKILL.md").read_text(), "My authored skill\n")

    def test_local_edits_refused_and_survive(self):
        installer.perform("install", self.agent)
        path = self.agent / "skills/embercache/references/one.md"
        path.write_text("User edit\n")
        with self.assertRaisesRegex(ValueError, "Locally edited"):
            installer.perform("install", self.agent)
        self.assertEqual(path.read_text(), "User edit\n")
        self.assertEqual(installer.perform("status", self.agent)["edited_files"], ["references/one.md"])

    def test_upgrade_preserves_extra_user_files_and_backs_up(self):
        installer.perform("install", self.agent)
        target = self.agent / "skills/embercache"
        (target / "local-note.txt").write_text("keep")
        self.sample["references/one.md"] = "updated\n"
        result = installer.perform("install", self.agent)
        self.assertEqual((target / "local-note.txt").read_text(), "keep")
        self.assertEqual((target / "references/one.md").read_text(), "updated\n")
        self.assertEqual((Path(result["backup_dir"]) / "embercache/references/one.md").read_text(), "one\n")

    def test_rollback_restores_previous_install(self):
        installer.perform("install", self.agent)
        self.sample["references/one.md"] = "updated\n"
        result = installer.perform("install", self.agent)
        rollback = installer.perform("rollback", self.agent, backup_dir=Path(result["backup_dir"]))
        self.assertTrue(rollback["changed"])
        self.assertEqual((self.agent / "skills/embercache/references/one.md").read_text(), "one\n")

    def test_rollback_refuses_edited_current_files(self):
        installer.perform("install", self.agent)
        self.sample["references/one.md"] = "updated\n"
        result = installer.perform("install", self.agent)
        (self.agent / "skills/embercache/references/one.md").write_text("User edit\n")
        with self.assertRaisesRegex(ValueError, "Locally edited"):
            installer.perform("rollback", self.agent, backup_dir=Path(result["backup_dir"]))

    def test_rollback_dry_run_writes_nothing(self):
        installer.perform("install", self.agent)
        self.sample["references/one.md"] = "updated\n"
        result = installer.perform("install", self.agent)
        before = (self.agent / "skills/embercache/references/one.md").read_text()
        plan = installer.perform("rollback", self.agent, True, Path(result["backup_dir"]))
        self.assertTrue(plan["dry_run"])
        self.assertEqual((self.agent / "skills/embercache/references/one.md").read_text(), before)

    def test_rollback_rejects_backup_outside_root(self):
        with self.assertRaisesRegex(ValueError, "backup"):
            installer.perform("rollback", self.agent, backup_dir=self.temp.name)

    def test_uninstall_keeps_cache_and_configuration(self):
        installer.perform("install", self.agent)
        cache = self.agent / "example-cache"
        cache.mkdir()
        (cache / "artifact").write_text("cached")
        result = installer.perform("uninstall", self.agent)
        self.assertFalse((self.agent / "skills/embercache").exists())
        self.assertNotIn(installer.BEGIN, (self.agent / "RULES.md").read_text())
        self.assertEqual((cache / "artifact").read_text(), "cached")
        self.assertTrue((Path(result["backup_dir"]) / "embercache/SKILL.md").exists())

    def test_failed_stage_does_not_delete_existing_install(self):
        installer.perform("install", self.agent)
        self.sample["references/one.md"] = "updated\n"
        with patch.object(installer.shutil, "copytree", side_effect=OSError("failure during staging")):
            with self.assertRaises(OSError):
                installer.perform("install", self.agent)
        self.assertEqual((self.agent / "skills/embercache/references/one.md").read_text(), "one\n")

    def test_upgrade_refuses_new_path_collision_with_user_file(self):
        installer.perform("install", self.agent)
        path = self.agent / "skills/embercache/references/local.md"
        path.write_text("User content\n")
        self.sample["references/local.md"] = "New upstream content\n"
        with self.assertRaisesRegex(ValueError, "unmanaged local file"):
            installer.perform("install", self.agent)
        self.assertEqual(path.read_text(), "User content\n")

    def test_failed_rule_write_restores_existing_skill(self):
        installer.perform("install", self.agent)
        old_rules = (self.agent / "RULES.md").read_text()
        self.sample["references/one.md"] = "updated\n"
        with patch.object(installer, "atomic_text", side_effect=OSError("failed rules write")):
            with self.assertRaises(OSError):
                installer.perform("install", self.agent)
        self.assertEqual((self.agent / "skills/embercache/references/one.md").read_text(), "one\n")
        self.assertEqual((self.agent / "RULES.md").read_text(), old_rules)

    def test_symlinked_skill_refused(self):
        real = Path(self.temp.name) / "real"
        real.mkdir()
        (self.agent / "skills").mkdir(parents=True)
        (self.agent / "skills/embercache").symlink_to(real, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symlinked"):
            installer.perform("install", self.agent)

    def test_malformed_or_edited_rule_refused(self):
        self.agent.mkdir()
        (self.agent / "RULES.md").write_text(installer.END + installer.BEGIN)
        with self.assertRaisesRegex(ValueError, "Reversed"):
            installer.perform("install", self.agent)

    def test_custom_profile_requires_explicit_directory(self):
        with patch.dict(os.environ, {"OMP_PROFILE": "research"}):
            with self.assertRaisesRegex(ValueError, "--agent-dir"):
                installer.agent_directory(None)
            self.assertEqual(installer.agent_directory(self.agent), self.agent)


if __name__ == "__main__":
    unittest.main()
