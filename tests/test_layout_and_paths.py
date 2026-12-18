"""Unit tests for layout discovery, WORKBENCH_ROOT/CWD fallback, and path confinement."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / "src"
ROOT = SRC.parents[1] if SRC.parent.name == "03_CAPABILITY_ROUTING" else SRC.parent
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from workbench_core import linter
from workbench_core.layout import CORE_LAYOUT, OSS_LAYOUT, detect_layout, discover_repo_root  # noqa: E402
from workbench_core.linter import _has_secret_leak  # noqa: E402
from workbench_core.paths import is_junction, relative, safe_path, within  # noqa: E402


class LayoutAndPathsTests(unittest.TestCase):
    def test_detect_layout_and_strict_mode(self):
        self.assertEqual(detect_layout(ROOT).mode, CORE_LAYOUT.mode if SRC.parent.name == "03_CAPABILITY_ROUTING" else OSS_LAYOUT.mode)
        with tempfile.TemporaryDirectory(prefix=".aw-layout-") as td:
            tmp = Path(td).resolve(strict=True)
            self.assertEqual(detect_layout(tmp).mode, CORE_LAYOUT.mode)
            with self.assertRaises(ValueError):
                detect_layout(tmp, strict=True)
            (tmp / "03_CAPABILITY_ROUTING/config").mkdir(parents=True)
            self.assertEqual(detect_layout(tmp, strict=True).mode, CORE_LAYOUT.mode)

    def test_discover_repo_root_falls_back_to_env_and_cwd(self):
        with tempfile.TemporaryDirectory(prefix=".aw-inst-") as td:
            fake_site = Path(td).resolve(strict=True) / "site-packages/workbench_core/cli.py"
            fake_site.parent.mkdir(parents=True)
            fake_site.write_text("# installed package stub\n", encoding="utf-8")

            with patch.dict(os.environ, {"WORKBENCH_ROOT": str(ROOT)}):
                self.assertEqual(discover_repo_root(fake_site), ROOT.resolve())

            with patch.dict(os.environ, {"WORKBENCH_ROOT": str(Path(td).resolve(strict=True) / "missing-root")}):
                with self.assertRaisesRegex(ValueError, "invalid WORKBENCH_ROOT"):
                    discover_repo_root(fake_site)

            env_no_root = {k: v for k, v in os.environ.items() if k != "WORKBENCH_ROOT"}
            with patch.dict(os.environ, env_no_root, clear=True), \
                    patch("workbench_core.layout.Path.cwd", return_value=ROOT / "skills"):
                self.assertEqual(discover_repo_root(fake_site), ROOT.resolve())

    def test_relative_within_and_safe_path_reject_escapes(self):
        self.assertEqual(relative("skills/core/workbench-router/SKILL.md").as_posix(),
                         "skills/core/workbench-router/SKILL.md")
        for bad in ("", "../secret.txt", "/etc/passwd", "skills/../../outside", "a\x00b"):
            with self.assertRaises(ValueError):
                relative(bad)

        self.assertTrue(within("skills/core/a.md", ["skills/core"]))
        self.assertFalse(within("skills/core-extra/a.md", ["skills/core"]))
        self.assertFalse(is_junction(ROOT))

        target = safe_path(ROOT, "wb.py")
        self.assertTrue(target.is_file())
        with self.assertRaises(ValueError):
            safe_path(ROOT, "../outside.txt")

    def test_masked_secret_placeholder_handling(self):
        self.assertFalse(_has_secret_leak('const apiKey = "sk-proj-xxxxx"'))
        self.assertTrue(_has_secret_leak('const api' + 'Key = "real_prod_' + 'secret_9876"'))
        self.assertTrue(_has_secret_leak('const api' + 'Key = "sk-proj-' + 'livekey12345"'))
        self.assertTrue(_has_secret_leak("sk-" + ("a" * 24)))
        self.assertTrue(_has_secret_leak('const apiKey = "sk-' + ("x" * 20) + '"'))
        self.assertTrue(_has_secret_leak('const apiKey = "sk-proj-xxxxx"\nconst live = "sk-' + ("a" * 24) + '"'))


class TestPathGuards(unittest.TestCase):
    def test_invalid_base_ref_fails_even_without_git_directory(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve(strict=True)
            # No .git folder exists here; invalid base_ref must still FAIL closed (never SKIP)
            status, findings, _ = linter._check_locked_surface_diff(root, base_ref="--evil-flag")
            self.assertEqual(status, "FAIL")
            self.assertTrue(any("invalid base_ref" in f for f in findings))

            status2, _, _ = linter._check_locked_surface_diff(root, base_ref="HEAD")
            self.assertEqual(status2, "SKIP")

    def test_google_drive_transient_hardlink_allowed_while_external_hardlink_rejected(self) -> None:
        import os
        from workbench_core import paths

        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve(strict=True)
            ws = base / "ws"
            ws.mkdir()
            target = ws / "job.json"
            target.write_text('{"ok": true}\n', encoding="utf-8")
            drive_tmp = ws / ".tmp.driveupload"
            drive_tmp.mkdir()
            drive_alias = drive_tmp / "123456"
            try:
                os.link(target, drive_alias)
            except OSError as exc:
                self.skipTest(f"hardlinks unavailable: {exc}")
            try:
                self.assertEqual(paths.read_json(ws, "job.json"), {"ok": True})
            finally:
                drive_alias.unlink(missing_ok=True)

            # Arbitrary external hardlink MUST still be rejected
            outside = base / "secret.json"
            outside.write_text('{"secret": 1}\n', encoding="utf-8")
            bad = ws / "evil.json"
            os.link(outside, bad)
            try:
                with self.assertRaisesRegex(ValueError, "hard-link"):
                    paths.read_json(ws, "evil.json")
            finally:
                bad.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
