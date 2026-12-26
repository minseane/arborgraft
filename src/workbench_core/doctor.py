"""Local diagnosis never opens projects, inspects tools or writes state."""
import json
import os
from pathlib import Path
import sys
import unittest

from . import layout, linter, paths, upgrade


def diagnose(root):
    return dict(ok=True, root=str(root), version=layout.version(root), python=sys.version.split()[0],
                edition="core" if layout.is_core(root) else "public",
                module=str(Path(__file__).resolve()), pending=paths.safe_path(root, upgrade.PENDING).exists(),
                warnings=["Consider a shorter Windows installation path."] if os.name == "nt" and len(str(root)) > 130 else [])


def verify(root):
    try:
        findings = linter.lint(root)
    except (ValueError, OSError, KeyError) as exc:
        findings = [str(exc)]
    if findings:
        return dict(ok=False, findings=findings, ran=0, failed=0, skipped=0,
                    skipped_checks=["Tests withheld until distribution integrity is restored."])
    child = paths.run_python(
        root, "-c", "import sys;sys.path.insert(0,'src');from workbench_core.doctor import suite;suite()", timeout=300)
    if child.returncode:
        raise ValueError("Could not run the local tests. " + child.stderr[-1800:])
    return json.loads(child.stdout)


def suite():
    import io
    output = io.StringIO()
    tests = unittest.defaultTestLoader.discover(str(layout.ROOT / "tests"))
    result = unittest.TextTestRunner(stream=output).run(tests)
    details = dict(ok=result.wasSuccessful() and result.testsRun > len(result.skipped),
                   ran=result.testsRun, failed=len(result.errors)+len(result.failures)+len(result.unexpectedSuccesses),
                   skipped=len(result.skipped), skipped_checks=[f"{t}: {reason}" for t, reason in result.skipped])
    if not details["ok"]:
        details["details"] = output.getvalue()[-4800:]
    print(json.dumps(details))
