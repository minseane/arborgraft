"""Exercise the CLI and challenge a real distribution with small, independent mutations."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from workbench_core import bridges, doctor, layout, linter, paths, skills

ROOT = layout.ROOT


class Distribution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = linter.snapshot(ROOT)

    def test_skill_damage(self):
        index = "skills/SKILLS_MAP.md"
        name = "skills/core/qa-funnel/SKILL.md"
        license = "skills/third-party/radarist-analytic-skills/LICENSE"
        for key, value in ((index, self.files[index].replace(b"core/qa-funnel", b"core/wrong")),
                           (name, b""), (name, b"---\nname: example\ndescription: Test\nallowed-tools: mcp:other\n---\nText\n"),
                           (license, b"GPL-3.0"), (license, b"AGPL"), (license, b"CC-BY-NC"),
                           (license, b"proprietary")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                skills.check({**self.files, key: value})
        for key in (license, "skills/third-party/radarist-analytic-skills/THIRD-PARTY-NOTICES.md",
                    "skills/third-party/osipchuk-agent-skills/adr-capture/references/adr-template.md",
                    "skills/third-party/radarist-analytic-skills/quantitative-sanity-check/scripts/sanity.py"):
            self.assertIn(key, self.files)
            with self.assertRaises(ValueError):
                skills.check({k: v for k, v in self.files.items() if k != key})

    def test_bridge_and_reference(self):
        bad = self.files[bridges.AGENT] + b"new body\n"
        errors = linter.check_public({**self.files, bridges.AGENT: bad,
            "docs/sample.md": b"[example](missing-reference.md)\n",
            "docs/example.py": b"type T = int\n"}, core=layout.is_core(ROOT))
        for needle in ("missing-reference.md", "full bridge", "example.py"):
            self.assertIn(needle, str(errors))
        with tempfile.TemporaryDirectory() as tmp:
            for key, data in ((bridges.SOURCE, self.files[bridges.SOURCE]), (bridges.AGENT, bad)):
                file = Path(tmp) / key
                file.parent.mkdir(parents=True)
                file.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "local edits"):
                bridges.sync(Path(tmp), previous=self.files[bridges.SOURCE])
            self.assertEqual(file.read_bytes(), bad)

    def test_portable_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            forbidden = Path(tmp).resolve() / "unavailable"
            forbidden.mkdir()
            env = dict(HOME=str(forbidden), USERPROFILE=str(forbidden),
                       WORKBENCH_LIBRARY_ROOT=str(forbidden), PATH=str(forbidden))
            real = paths.safe_path
            def guard(root, name):
                self.assertNotIn(str(name).split("/")[0], {"10_PROJECTS", "workspaces", "local_catalog"})
                return real(root, name)
            with patch.dict(os.environ, env), patch.object(Path, "home", side_effect=AssertionError), \
                 patch.object(shutil, "which", side_effect=AssertionError), \
                 patch.object(linter, "safe_path", guard), patch.object(paths, "safe_path", guard), \
                 patch.object(paths, "run_python") as child:
                child.return_value.returncode = 0
                child.return_value.stdout = '{"ok":true}'
                self.assertTrue(doctor.verify(ROOT)["ok"])
                child.assert_called_once()
        with patch.object(paths, "_lock", side_effect=AssertionError), \
             patch.object(paths, "atomic_write_bytes", side_effect=AssertionError), \
             patch("socket.socket", side_effect=AssertionError):
            self.assertTrue(doctor.diagnose(ROOT)["ok"])

    def test_bootstrap_and_state_cli(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            for key, data in self.files.items():
                if key.startswith("src/") or key in ("wb.py", "pyproject.toml"):
                    path = root / key
                    path.parent.mkdir(exist_ok=True, parents=True)
                    path.write_bytes(data)
            def call(*args, ok=True):
                result = paths.run_python(root, "wb.py", "--json", *args)
                self.assertEqual(result.returncode == 0, ok, result.stderr + result.stdout)
                return json.loads(result.stdout)
            self.assertTrue(call("diagnose")["ok"])
            call("project", "create", "stock")
            old = call("project", "state", "stock")
            (root / "workspaces/stock/change.md").write_bytes(b"Checked")
            args = ("project", "state", "stock", "--file", "change.md", "--expected-sha256", old["sha256"])
            call(*args)
            call(*args, ok=False)
            self.assertEqual(call("project", "state", "stock")["text"], "Checked")
            pkg = root / "src/workbench_core"
            (pkg / "cli.py").unlink()
            self.assertIn("clean", call("diagnose", ok=False)["error"])
            for folder in (root / "site-packages", root / "wrong"):
                folder.mkdir()
                shutil.copy(root / "wb.py", folder)
                self.assertNotEqual(paths.run_python(folder, "wb.py", "diagnose").returncode, 0)
            code = "import sys,runpy;sys.version_info=(3,10);runpy.run_path('wb.py',run_name='__main__')"
            self.assertIn("3.11", paths.run_python(root, "-c", code).stderr)

    def test_child_warnings(self):
        if os.environ.get("PYTHONWARNINGS") == "error::DeprecationWarning":
            result = paths.run_python(ROOT, "-c", "import warnings;warnings.warn('sample', DeprecationWarning)")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("DeprecationWarning", result.stderr)
