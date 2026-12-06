import hashlib
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("share", ROOT / "scripts/share.py")
share = importlib.util.module_from_spec(spec)
spec.loader.exec_module(share)


class ShareTests(unittest.TestCase):
    def test_bearer_authentication_fails_closed(self):
        with self.assertRaisesRegex(PermissionError, "authorized"):
            share.authorize(None, "secret")
        with self.assertRaisesRegex(PermissionError, "authorized"):
            share.authorize("Bearer wrong", "secret")
        self.assertTrue(share.authorize("Bearer secret", "secret"))

    def test_object_digest_and_size_are_verified(self):
        content = b"object"
        digest = hashlib.sha256(content).hexdigest()
        self.assertEqual(share.validate_object(content, digest), digest)
        with self.assertRaisesRegex(ValueError, "digest"):
            share.validate_object(content, "0" * 64)
        with self.assertRaisesRegex(ValueError, "size"):
            share.validate_object(b"x" * (share.MAX_OBJECT_BYTES + 1), hashlib.sha256(b"x").hexdigest())

    def test_default_bind_is_localhost(self):
        config = share.ShareConfig("secret")
        self.assertEqual(config.host, "127.0.0.1")
        self.assertEqual(config.port, 8766)

    def test_non_loopback_bind_is_rejected(self):
        for host in ("0.0.0.0", "192.0.2.1", "::", "localhost"):
            with self.subTest(host=host):
                with self.assertRaisesRegex(ValueError, "loopback"):
                    share.ShareConfig("secret", host=host)


if __name__ == "__main__":
    unittest.main()
