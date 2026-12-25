"""The release asset can actually be opened, including in a non-ASCII location."""
import json
from pathlib import Path
import tempfile
import unittest

from workbench_core import layout, paths, upgrade


class Starter(unittest.TestCase):
    def test_installation(self):
        self.assertFalse(layout.is_core(layout.ROOT))
        self.assertEqual(layout.detect_layout(layout.ROOT).projects_dir, "workspaces")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "Bản thử"
            result = paths.run_python(layout.ROOT, "tools/package_release.py",
                                      "v" + layout.version(layout.ROOT), str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            meta = json.loads(result.stdout)
            raw = (out / meta["asset"]).read_bytes()
            self.assertEqual(paths.digest(raw), meta["sha256"])
            self.assertTrue(meta["diagnose"]["ok"])
            self.assertFalse(any(n.startswith("workspaces/") for n in upgrade.unpack(raw)))
