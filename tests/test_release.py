import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("release", ROOT / "tools/release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "repo"
        (self.root / "dist").mkdir(parents=True)
        (self.root / "docs/roadmap").mkdir(parents=True)
        (self.root / "VERSION").write_text("0.2.0\n")
        (self.root / "dist/install_embercache.py").write_text("artifact\n")
        (self.root / "docs/roadmap/RELEASE-STATUS.md").write_text("BLOCKED\n")

    def test_prepare_writes_manifest_and_checksums(self):
        output = Path(self.temp.name) / "release"
        result = release.prepare(self.root, output)
        self.assertEqual(result["version"], "0.2.0")
        self.assertTrue((output / "RELEASE-MANIFEST.json").is_file())
        self.assertTrue((output / "SHA256SUMS").is_file())
        self.assertTrue((output / "install_embercache.py").is_file())

    def test_existing_output_is_refused(self):
        output = Path(self.temp.name) / "release"
        output.mkdir()
        with self.assertRaisesRegex(FileExistsError, "output"):
            release.prepare(self.root, output)


if __name__ == "__main__":
    unittest.main()
