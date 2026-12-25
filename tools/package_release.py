"""Make the exact Public source asset. This script never publishes anything."""
import argparse
import json
from pathlib import Path
import re
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from workbench_core import layout, linter, paths, upgrade


def package(tag, out):
    version = layout.version(ROOT)
    if tag != "v" + version or not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("Tag does not match the package")
    files = linter.snapshot(ROOT)
    upgrade.validate_manifest(files)
    heading = re.search(r"^## \[([^\]]+)\]", files["CHANGELOG.md"].decode(), re.M)
    if not heading or heading[1] != version:
        raise ValueError("Missing matching changelog entry")
    out.mkdir(exist_ok=False)
    artifact = out / f"arborgraft-{tag}-source.zip"
    with zipfile.ZipFile(artifact, "x") as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    issues = linter.lint(ROOT, archive=artifact)
    if issues:
        raise ValueError(issues)
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(artifact) as archive:
            archive.extractall(tmp)
        for args in [("--version",), ("--json", "diagnose")]:
            result = paths.run_python(tmp, "wb.py", *args)
            if result.returncode or version not in result.stdout:
                raise ValueError("Extracted launcher failed. " + result.stderr)
        diagnosis = json.loads(result.stdout)
        if not diagnosis["ok"] or diagnosis["version"] != version or Path(diagnosis["root"]) != Path(tmp).resolve():
            raise ValueError("Wrong installation after extraction")
        upgrade.validate_manifest(linter.snapshot(Path(tmp)))
    checksum = paths.digest(artifact.read_bytes())
    (out / "SHA256SUMS.txt").write_bytes(f"{checksum}  {artifact.name}\n".encode())
    return {"asset": artifact.name, "sha256": checksum, "diagnose": diagnosis, "files": len(files)}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    print(json.dumps(package(args.tag, args.out)))
