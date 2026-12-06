import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("store", ROOT / "scripts/store.py")
store = importlib.util.module_from_spec(spec)
spec.loader.exec_module(store)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "cache"

    def test_put_and_get_verify_digest(self):
        content = b"hello\n"
        digest = store.put(self.root, content)
        self.assertEqual(digest, hashlib.sha256(content).hexdigest())
        self.assertEqual(store.get(self.root, digest), content)
        self.assertTrue((self.root / "objects" / digest[:2] / digest).is_file())

    def test_corruption_fails_closed(self):
        digest = store.put(self.root, b"hello\n")
        (self.root / "objects" / digest[:2] / digest).write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "corrupt"):
            store.get(self.root, digest)

    def test_invalid_digest_and_path_traversal_fail(self):
        with self.assertRaisesRegex(ValueError, "digest"):
            store.get(self.root, "../secret")
        with self.assertRaisesRegex(ValueError, "digest"):
            store.get(self.root, "not-a-digest")

    def test_manifest_keeps_referenced_objects_and_gc_removes_unreferenced(self):
        keep = store.put(self.root, b"keep")
        remove = store.put(self.root, b"remove")
        store.write_manifest(self.root, "run.json", [keep])
        removed = store.gc(self.root)
        self.assertEqual(removed, [remove])
        self.assertEqual(store.get(self.root, keep), b"keep")
        self.assertFalse((self.root / "objects" / remove[:2] / remove).exists())
        self.assertEqual(json.loads((self.root / "manifests/run.json").read_text())["objects"], [keep])
    def test_usage_and_quota_are_explicit(self):
        store.put(self.root, b"keep")
        self.assertEqual(store.usage(self.root), 4)
        with self.assertRaisesRegex(ValueError, "quota"):
            store.put(self.root, b"more", quota_bytes=4)

    def test_atomic_write_closes_temporary_descriptor(self):
        opened = []
        original = store.tempfile.mkstemp

        def capture(*args, **kwargs):
            fd, name = original(*args, **kwargs)
            opened.append(fd)
            return fd, name

        path = self.root / "objects" / "aa" / "object"
        with patch.object(store.tempfile, "mkstemp", side_effect=capture):
            store._write_atomic(path, b"data")
        self.assertEqual(path.read_bytes(), b"data")
        with self.assertRaises(OSError):
            os.fstat(opened[0])

    def test_mutation_lock_is_materialized(self):
        with store.locked(self.root):
            self.assertTrue((self.root / ".lock").is_file())


    def test_manifest_name_is_confined(self):
        with self.assertRaisesRegex(ValueError, "manifest"):
            store.write_manifest(self.root, "../bad.json", [])


if __name__ == "__main__":
    unittest.main()
