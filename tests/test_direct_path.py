"""Regression tests shared by both layouts, using synthetic isolated projects."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parent if BASE.name == "03_CAPABILITY_ROUTING" else BASE
sys.path.insert(0, str(BASE / "src"))
from workbench_core import projects, linter, paths
from workbench_core.layout import detect_layout

LAYOUT = detect_layout(ROOT)


class DirectPath(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve(strict=True) / "Dự án"
        for name in (LAYOUT.config_dir, LAYOUT.skills_dir, LAYOUT.projects_dir):
            (self.root / name).mkdir(parents=True)
        shutil.copytree(ROOT / LAYOUT.templates_dir, self.root / LAYOUT.templates_dir)
        self.dir = self.root / LAYOUT.projects_dir

    def test_template_version_is_separate_from_legacy_history(self):
        spec = self.root / LAYOUT.templates_dir / "software-tool/PROJECT.json"
        data = json.loads(spec.read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], 2)
        schema = ROOT / ("templates" if LAYOUT.mode == "oss" else "04_PROJECT_FACTORY/schemas")
        rule = json.loads((schema / "project-manifest.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(rule["properties"]["schema_version"]["const"], 2)
        # A v1 number must fail even if every other field already has the new shape.
        data["schema_version"] = 1
        spec.write_bytes(paths.json_bytes(data))
        with self.assertRaisesRegex(ValueError, "Invalid project template"):
            projects.create_project(self.root, "old")
        self.assertFalse((self.dir / "old").exists())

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

    def test_writers_share_one_base(self):
        target = self.root / projects.create_project(self.root, "one")["entry"]
        old = target.read_bytes()
        base = paths.digest(old)
        with patch.object(projects, "atomic_replace_with_retry", side_effect=OSError("busy")):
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
        private = file.with_name("ghp_" + "b" * 32)
        private.write_bytes(b"ordinary content")
        errors = linter.scan_research(self.root, "publish")
        self.assertTrue(any("sensitive name" in item for item in errors))
        self.assertNotIn(private.name, str(errors))
        private.unlink()
        file.write_bytes(b"public example")
        self.assertFalse(linter.scan_research(self.root, "publish"))
        self.assertTrue(linter.scan_research(self.root, "../publish"))

    def test_scoped_surfaces(self):
        surfaces = json.loads((ROOT / LAYOUT.surfaces_path).read_text(encoding="utf-8"))["surfaces"]
        self.assertIn(f"{LAYOUT.projects_dir}/*/STATE.md", surfaces["EDITABLE"])
        self.assertFalse(any("WORK.json" in p or "ledger" in p for group in surfaces.values() for p in group))

    def test_public_id_set_matches_distribution(self):
        registry = json.loads((ROOT / LAYOUT.default_registry).read_text(encoding="utf-8"))
        ids = sorted(row["id"] for row in registry["canonical"])
        self.assertEqual(len(ids), 89)
        self.assertEqual(hashlib.sha256("\n".join(ids).encode()).hexdigest(),
                         "a5f29009d03fa89a3dafe62543adfbdb1e9d3b6ee9f1f5819b7c16c6505e8467")
