"""Regression tests shared by both layouts, using synthetic isolated projects."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "src"))
from workbench_core import projects, linter, paths



class DirectPath(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve(strict=True) / "Dự án"
        self.dir = self.root / "workspaces"
        self.dir.mkdir(parents=True)

    def test_edit_during_windows_retry(self):
        dst = self.root / "a"
        dst.write_bytes(b"base")
        replace = os.replace

        def busy(src, target):
            if dst.read_bytes() == b"base":
                dst.write_bytes(b"owner")
                raise PermissionError("sharing violation")
            replace(src, target)

        retry = paths.atomic_replace_with_retry
        with patch.object(os, "replace", busy), patch.object(
                paths, "atomic_replace_with_retry", lambda *a, **kw: retry(*a, **kw, os_name="nt", delay_s=0)):
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                paths.atomic_write_bytes(self.root, "a", b"new", expected=paths.digest(b"base"))
        self.assertEqual(dst.read_bytes(), b"owner")

    def test_only_requested_workspace(self):
        for kind in projects.PROJECT_TYPES:
            created = projects.create_project(self.root, kind, kind)
            self.assertTrue((self.root / created["deliverables"]).is_dir())
            self.assertEqual({p.name for p in (self.dir / kind).iterdir()}, {"STATE.md", "deliverables"})
            with self.assertRaises(FileExistsError):
                projects.create_project(self.root, kind)
        for name in ("../bad", "qa", "x/y", "CON", "nul", "a.b", "foo ", "c:temp"):
            with self.assertRaises(ValueError):
                projects.create_project(self.root, name)
        self.assertEqual(len(projects.list_projects(self.root)), len(projects.PROJECT_TYPES))

    def test_resume_and_retire(self):
        old = self.dir / "legacy"
        (old / "_project").mkdir(parents=True)
        (old / "_project/state.md").write_bytes(b"done")
        self.assertEqual(projects.list_projects(self.root)[0]["project_id"], "legacy")
        (old / "PROJECT.json").write_bytes(b"{")
        self.assertEqual(projects.list_projects(self.root), [])
        (old / "PROJECT.json").write_bytes(b'{"project_id":"legacy"}')
        self.assertEqual(len(projects.list_projects(self.root)), 1)
        (old / "state").mkdir()
        (old / "state/lifecycle.json").write_bytes(b'{"status":"CLOSED"}')
        self.assertFalse(projects.list_projects(self.root))
        (old / "state/lifecycle.json").write_bytes(b"[]")
        self.assertFalse(projects.list_projects(self.root))
        (old / "state/lifecycle.json").write_bytes(b"{")
        self.assertFalse(projects.list_projects(self.root))
        history = {"project_id": "legacy", "schema_version": 1, "status": "ACTIVE", "events": {}}
        log = old / "state/lifecycle.json"
        log.write_bytes(paths.json_bytes(history))
        self.assertFalse(projects.list_projects(self.root))
        event = {"previous_hash": None, "from": None, "to": "ACTIVE", "actor": "builder",
                 "at": "2026-12-01T00:00:00+00:00"}
        event["hash"] = paths.digest(paths.json_bytes(event))
        history["events"] = [event]
        (old / "PROJECT.json").write_bytes(paths.json_bytes({"project_id": "legacy", "integrator": "builder"}))
        log.write_bytes(paths.json_bytes(history))
        self.assertEqual(len(projects.list_projects(self.root)), 1)
        event["actor"] = "other"
        log.write_bytes(paths.json_bytes(history))
        self.assertFalse(projects.list_projects(self.root))
        new = self.root / projects.create_project(self.root, "new")["entry"]
        (new.parent / "ARCHIVED.md").touch()
        self.assertFalse(projects.list_projects(self.root))
        with self.assertRaises(ValueError):
            projects.update_state(self.root, "new", "x", expected_sha256=paths.digest(new.read_bytes()))

        self.assertFalse((new.parent / ".state.lock").exists())

    def test_writers_share_one_base(self):
        target = self.root / projects.create_project(self.root, "one")["entry"]
        old = target.read_bytes()
        base = paths.digest(old)
        with patch.object(paths, "atomic_replace_with_retry", side_effect=OSError("busy")):
            with self.assertRaises(OSError):
                projects.update_state(self.root, "one", "update", expected_sha256=base)
        self.assertEqual(target.read_bytes(), old)
        code = """
from workbench_core.projects import update_state
import sys
from pathlib import Path
sys.stdin.read(1)
try:
    update_state(Path.cwd(), "one", sys.argv[1], expected_sha256=sys.argv[2])
except ValueError as e:
    if "hash mismatch" not in str(e):
        raise
    sys.exit(12)
"""
        env = dict(os.environ, PYTHONPATH=str(BASE / "src"))
        def writer_env(value):
            tmp = self.root / value
            tmp.mkdir()
            return dict(env, TMP=str(tmp), TEMP=str(tmp), TMPDIR=str(tmp))

        procs = [subprocess.Popen([sys.executable, "-B", "-c", code, value, base],
                                  cwd=self.root, env=writer_env(value), stdin=subprocess.PIPE)
                 for value in ("left", "right")]
        for proc in procs:
            proc.stdin.close()
        self.assertEqual(sorted(proc.wait(timeout=30) for proc in procs), [0, 12])
        self.assertTrue((target.parent / ".state.lock").is_file())
        self.assertIn(target.read_bytes(), (b"left", b"right"))

    def test_research_is_targeted_redacted_and_fails_closed(self):
        for name in ("publish", "other"):
            (self.dir / name / "research").mkdir(parents=True)
        file = self.dir / "publish/research/example.md"
        for raw in (b"ghp_" + b"a" * 32, b"C:/" + b"Users/Example/work", b"\xff"):
            file.write_bytes(raw)
            errors = linter.scan_research(self.root, "publish")
            self.assertTrue(errors)
            self.assertNotIn("Example/work", str(errors))
            self.assertNotIn("aaaaa", str(errors))
            self.assertFalse(linter.scan_research(self.root, "other"))
        file.write_bytes(b"public example")
        private = file.with_name("ghp_" + "b" * 32)
        private.write_bytes(b"ordinary content")
        errors = linter.scan_research(self.root, "publish")
        self.assertTrue(any("sensitive name" in item for item in errors))
        self.assertNotIn(private.name, str(errors))
        private.unlink()
        self.assertFalse(linter.scan_research(self.root, "publish"))
        self.assertTrue(linter.scan_research(self.root, "../publish"))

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



    def test_partial_create_is_never_adopted(self):
        with patch.object(os, "fsync", side_effect=OSError("disk full")), self.assertRaises(OSError):
            projects.create_project(self.root, "sample")
        self.assertEqual(projects.list_projects(self.root), [])
        self.assertFalse((self.dir / "sample/STATE.md").exists())
        with self.assertRaisesRegex(FileExistsError, "sample"):
            projects.create_project(self.root, "sample")

    def test_invalid_inputs_and_transient_retry(self):
        for name in ("../bad", "a/../../b", "c:bad", "con.txt", "a/NUL", "a/aux", "b.", "//server/x"):
            with self.assertRaises(ValueError):
                paths.safe_path(self.root, name)
        with self.assertRaises(ValueError):
            paths.strict_json_loads('{"x":{"z":1,"z":2}}')
        self.assertTrue(paths.within("ABC/z", ["abc"], case_insensitive=True))
        for code in (5, 32):
            busy = PermissionError()
            busy.winerror = code
            from unittest.mock import Mock
            fn = Mock(side_effect=[busy, None])
            paths.atomic_replace_with_retry("a", "b", os_name="nt", replace_fn=fn, delay_s=0)
            self.assertEqual(fn.call_count, 2)

    def test_directory_alias(self):
        alias = self.root / "alias"
        if os.name == "nt":
            # Create an actual NTFS junction without requiring developer mode.
            command = Path(os.environ["SYSTEMROOT"]) / "System32/cmd.exe"
            subprocess.run([command, "/d", "/c", "mklink", "/J", "alias", "workspaces"],
                           check=True, cwd=self.root, capture_output=True)
        else:
            alias.symlink_to(self.dir, target_is_directory=True)
        with self.assertRaises(ValueError):
            paths.safe_path(self.root, "alias/test")
