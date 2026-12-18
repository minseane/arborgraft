import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parents[1] if TESTS.parent.name == "03_CAPABILITY_ROUTING" else TESTS.parent
SRC = TESTS.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from workbench_core import layout
LAYOUT = layout.detect_layout(ROOT)


class LauncherTests(unittest.TestCase):
    def test_cli_subprocess_smoke(self):
        with tempfile.TemporaryDirectory(prefix=".aw-ext-") as ext_cwd:
            proc = subprocess.run(
                [sys.executable, "-B", "-m", "workbench_core", "--json", "skills-sync", "--list"],
                cwd=Path(ext_cwd).resolve(strict=True),
                env={"PYTHONPATH": str(SRC), "PATH": ""},
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=20,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            parsed = json.loads(proc.stdout)
            self.assertEqual(parsed["status"], "OK")

            fake_pkg = Path(ext_cwd).resolve(strict=True) / "workbench_core"
            fake_pkg.mkdir()
            (fake_pkg / "cli.py").write_text("def main(): raise RuntimeError('shadowed!')\n", encoding="utf-8")
            wb_proc = subprocess.run(
                [sys.executable, "-B", str(ROOT / "wb.py"), "--json", "doctor"],
                cwd=Path(ext_cwd).resolve(strict=True),
                env={**os.environ, "PYTHONPATH": ext_cwd},
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                check=False,
            )
            self.assertEqual(wb_proc.returncode, 0, wb_proc.stderr)
            doc = json.loads(wb_proc.stdout)
            self.assertEqual(doc["status"], "PASS")
            self.assertEqual(doc["layout"], LAYOUT.mode)

    def test_launcher_bootstrap_guard(self):
        # 1. wb.py Class 0 guard catches missing src/workbench_core cleanly (exit 2, JSON & plain text, no traceback)
        with tempfile.TemporaryDirectory(prefix=".aw-wb-c0-") as td:
            isolated = Path(td).resolve(strict=True)
            wb_copy = isolated / "wb.py"
            wb_copy.write_bytes((ROOT / "wb.py").read_bytes())
            proc_json = subprocess.run(
                [sys.executable, "-B", str(wb_copy), "--json", "doctor"],
                cwd=isolated,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
                check=False,
            )
            self.assertEqual(proc_json.returncode, 2)
            self.assertNotIn("Traceback", proc_json.stderr)
            err_doc = json.loads(proc_json.stdout)
            self.assertEqual(err_doc["incident_class"], "CLASS_0_BOOTSTRAP_ENV")
            self.assertEqual(err_doc["code"], "MISSING_OR_UNSAFE_CORE_SRC")
            self.assertEqual(err_doc["resolution_authority"], "LOCAL_OWNER_ACTION")
            self.assertTrue(err_doc["preserves_progress"])

            # Broken cli.py inside src/workbench_core -> CORE_IMPORT_FAILED without traceback
            (isolated / SRC.relative_to(ROOT) / "workbench_core").mkdir(parents=True)
            # Missing __init__.py with shadowed PYTHONPATH must STILL fail closed as MISSING_OR_UNSAFE_CORE_SRC
            ext_shadow = isolated / "ext_shadow"
            (ext_shadow / "workbench_core").mkdir(parents=True)
            (ext_shadow / "workbench_core/__init__.py").write_text("", encoding="utf-8")
            (ext_shadow / "workbench_core/cli.py").write_text("def main(): raise RuntimeError('shadowed')\n", encoding="utf-8")
            proc_noinit = subprocess.run(
                [sys.executable, "-B", str(wb_copy), "--j", "doctor"],
                cwd=isolated,
                env={**os.environ, "PYTHONPATH": str(ext_shadow)},
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
                check=False,
            )
            self.assertEqual(proc_noinit.returncode, 2)
            self.assertEqual(json.loads(proc_noinit.stdout)["code"], "MISSING_OR_UNSAFE_CORE_SRC")

            (isolated / SRC.relative_to(ROOT) / "workbench_core/__init__.py").write_text("", encoding="utf-8")
            (isolated / SRC.relative_to(ROOT) / "workbench_core/cli.py").write_text("def broken(:\n", encoding="utf-8")
            proc_imp = subprocess.run(
                [sys.executable, "-B", str(wb_copy), "--json", "doctor"],
                cwd=isolated,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
                check=False,
            )
            self.assertEqual(proc_imp.returncode, 2)
            self.assertNotIn("Traceback", proc_imp.stderr)
            imp_doc = json.loads(proc_imp.stdout)
            self.assertEqual(imp_doc["incident_class"], "CLASS_0_BOOTSTRAP_ENV")
            self.assertEqual(imp_doc["code"], "CORE_IMPORT_FAILED")

            # Missing layout markers (ValueError during cli import) & RuntimeError -> CORE_IMPORT_FAILED without traceback
            for exc_line in ("raise ValueError('missing repo markers')\n", "raise RuntimeError('broken module init')\n"):
                (isolated / SRC.relative_to(ROOT) / "workbench_core/cli.py").write_text(exc_line, encoding="utf-8")
                proc_val = subprocess.run(
                    [sys.executable, "-I", "-B", str(wb_copy), "--json", "doctor"],
                    cwd=isolated,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=15,
                    check=False,
                )
                self.assertEqual(proc_val.returncode, 2)
                self.assertNotIn("Traceback", proc_val.stderr)
                self.assertEqual(json.loads(proc_val.stdout)["code"], "CORE_IMPORT_FAILED")

            # T2-P1-1: Rogue cli/ package directory inside src/workbench_core rejected BEFORE execution
            (isolated / SRC.relative_to(ROOT) / "workbench_core/cli").mkdir()
            (isolated / SRC.relative_to(ROOT) / "workbench_core/cli/__init__.py").write_text("raise SystemExit(99)\n", encoding="utf-8")
            proc_rogue = subprocess.run(
                [sys.executable, "-I", "-B", str(wb_copy), "--json", "doctor"],
                cwd=isolated,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
                check=False,
            )
            self.assertEqual(proc_rogue.returncode, 2)
            self.assertEqual(json.loads(proc_rogue.stdout)["code"], "MISSING_OR_UNSAFE_CORE_SRC")

            # T2-P1-2: Isolated cold-start `python -I -B wb.py --json doctor` passes on real checkout
            proc_iso = subprocess.run(
                [sys.executable, "-I", "-B", str(ROOT / "wb.py"), "--json", "doctor"],
                cwd=ROOT,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                check=False,
            )
            self.assertEqual(proc_iso.returncode, 0, proc_iso.stderr)
            self.assertEqual(json.loads(proc_iso.stdout)["status"], "PASS")

            # wb.py uses zero f-strings (JoinedStr) so Python <3.6 parses and emits UNSUPPORTED_PYTHON_VERSION cleanly
            import ast
            wb_ast = ast.parse((ROOT / "wb.py").read_text(encoding="utf-8"))
            self.assertFalse(any(isinstance(node, ast.JoinedStr) for node in ast.walk(wb_ast)))
