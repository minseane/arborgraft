"""Public commands. Keep options local to the operation they authorize."""
import argparse
import json
import subprocess
import sys

from . import doctor, layout, linter, projects, upgrade


def parser():
    cli = argparse.ArgumentParser(prog="wb.py", allow_abbrev=False)
    cli.add_argument("--json", action="store_true", help="Place before the command for JSON output")
    cli.add_argument("--version", action="version", version="ArborGraft " + layout.version(layout.ROOT))
    cmds = cli.add_subparsers(dest="command", required=True)
    project = cmds.add_parser("project").add_subparsers(dest="action", required=True)
    project.add_parser("list")
    new = project.add_parser("create")
    new.add_argument("id")
    new.add_argument("--type", choices=projects.PROJECT_TYPES, default="software-tool")
    state = project.add_parser("state", help="Read state, or replace it from a file inside this project")
    state.add_argument("id")
    state.add_argument("--file", help="Path relative to this project")
    state.add_argument("--expected-sha256")
    cmds.add_parser("diagnose", help="Read local installation status")
    cmds.add_parser("verify", help="Check the distribution and run its tests").add_argument("--portable", action="store_true")
    lint = cmds.add_parser("lint").add_mutually_exclusive_group()
    lint.add_argument("--portable", action="store_true")
    lint.add_argument("--research", metavar="PROJECT")
    lint.add_argument("--scan-archive", metavar="ZIP")
    upgrade.add_arguments(cmds.add_parser("upgrade", allow_abbrev=False))
    return cli


def dispatch(args):
    root = layout.ROOT
    if args.command == "project":
        if args.action == "list":
            return projects.list_projects(root)
        if args.action == "create":
            return projects.create_project(root, args.id, args.type)
        return projects.state(root, args.id, args.file, args.expected_sha256)
    if args.command == "diagnose":
        return doctor.diagnose(root)
    if args.command == "upgrade":
        return upgrade.run(root, args)
    if args.command == "lint":
        errors = linter.lint(root, args.research, args.scan_archive)
        return {"ok": not errors, "findings": errors}
    return doctor.verify(root)


def main():
    try:
        args = parser().parse_args()
        result = dispatch(args)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        result = {"ok": False, "error": str(exc)}
    print(json.dumps(result, ensure_ascii=False, indent=None if "--json" in sys.argv else 2))
    return 1 if isinstance(result, dict) and result.get("ok") is False else 0
