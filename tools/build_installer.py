#!/usr/bin/env python3
"""Build a deterministic, stdlib-only Embercache installer from this checkout."""
from pathlib import Path
import importlib.util
import json

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("embercache_install", ROOT / "install.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
source = (ROOT / "install.py").read_text(encoding="utf-8")
marker = "EMBEDDED_FILES = None"
assert source.count(marker) == 1, "Expected one payload insertion marker"
version_marker = "VERSION = version_from_checkout()"
assert source.count(version_marker) == 1, "Expected one version insertion marker"
source = source.replace(version_marker, "VERSION = " + repr(module.VERSION))
packed = json.dumps(module.payload(), sort_keys=True, ensure_ascii=True)
source = source.replace(marker, "EMBEDDED_FILES = json.loads(" + repr(packed) + ")")
output = ROOT / "dist/install_embercache.py"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(source, encoding="utf-8", newline="")
output.chmod(0o755)
print(output)
