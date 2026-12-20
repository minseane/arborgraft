"""Offline CLI for registry, routing, preparation and evidence."""
import argparse
from base64 import b64encode
from dataclasses import asdict
import re
from pathlib import Path
from pprint import pprint
import sys
import unittest

from . import catalog
from .doctor import run_doctor, verify_core
from .host import adapter, inventory, resolve_host
from .layout import detect_layout, discover_repo_root
from .linter import lint
from .loader import load
from .models import Job
from .projects import PROJECT_TYPES, create_project, list_projects
from .paths import json_bytes, read_json, relative, safe_path, stable_read, strict_json_loads, within
from .router import route, search_skills
from .skills_sync import list_curated_sources, sync_curated_source
from .sync_capabilities import sync_capabilities

ROOT = discover_repo_root(__file__)
LAYOUT = detect_layout(ROOT)
HOSTS = ("antigravity", "claude-code", "codex", "opencode", "vscode", "cursor", "chatgpt")
CATALOG_ROOT = LAYOUT.local_catalog_dir
APPROVED_LOAD_ROOTS = (
    [f"{LAYOUT.skills_dir}/core", f"{LAYOUT.skills_dir}/third-party", CATALOG_ROOT]
    if LAYOUT.mode == "oss"
    else [CATALOG_ROOT, f"{LAYOUT.skills_dir}/third_party"]
)

def _scope(path, directory, suffix):
    rel = relative(path).as_posix()
    if rel == directory or not within(rel, [directory]) or not rel.endswith(suffix):
        raise ValueError(f"expected a {suffix} file under {directory}")
    return rel

def _registry_path(path):
    return _scope(path, LAYOUT.registry_dir, ".json")

def _index(path):
    value = read_json(ROOT, path)
    if value.get("schema_version") not in {1, 2} or value["exclusions"] != catalog.retired(ROOT):
        raise ValueError("index schema or exclusion list differs from source")
    return value


def _routing_context():
    valid_scopes = catalog.valid_project_scopes(ROOT, include_local=True)
    scope_aliases_path = f"{LAYOUT.config_dir}/scope_aliases.json"
    scope_aliases = (
        read_json(ROOT, scope_aliases_path).get("aliases")
        if (ROOT / scope_aliases_path).is_file()
        else None
    )
    return {
        "valid_scopes": valid_scopes,
        "scope_aliases": scope_aliases,
        "root": ROOT,
    }

def _bind_selection(item, original):
    if LAYOUT.mode == "oss":
        stable_read(ROOT, item["path"], item["sha256"])
        return
    if item.get("partition") == "third-party":
        from .loader import _core_third_party_reference_hashes
        rel_path = relative(item["path"])
        parts = rel_path.parts
        if (
            len(parts) != 5
            or parts[0] != "02_SKILL_LIBRARY"
            or parts[1] != "third_party"
            or parts[3] != item["id"]
            or parts[4] != "SKILL.md"
        ):
            raise ValueError(f"selection path is not a canonical third-party skill: {item['id']}")
        tp_hashes = _core_third_party_reference_hashes(ROOT)
        manifest_sha = tp_hashes.get(rel_path.as_posix())
        if not manifest_sha or manifest_sha != str(item["sha256"]).lower():
            raise ValueError(f"selection path/hash differs from third-party manifest: {item['id']}")
        stable_read(ROOT, rel_path.as_posix(), manifest_sha)
        return
    rel = relative(item["path"]).relative_to(CATALOG_ROOT).as_posix()
    expected = f"{item['partition']}/skills/{item['id']}/SKILL.md"
    if rel != expected or original.get(rel) != item["sha256"]:
        raise ValueError(f"selection path/hash differs from original manifest: {item['id']}")

def _selection(index, skill_id, host):
    selected = route(index, skill_id, host=host, root=ROOT)
    item = selected["primary"]
    if not item or item["id"].casefold() != skill_id.casefold():
        reason = next((r["reason"] for r in selected["rejected"]
                       if r["id"].casefold() == skill_id.casefold()), "UNKNOWN_SKILL_ID")
        raise ValueError(f"Skill unavailable for load: {skill_id} ({reason})")
    original = None if LAYOUT.mode == "oss" else catalog.sums(ROOT, catalog.SUMS)
    _bind_selection(item, original)
    return item

def _is_stage3_receipt_path(rel, layout):
    """Return True iff rel resides under <qa_runs_dir>/<project_id>/stage3/... (writable Stage 3 receipt dir)."""
    if not within(rel, [layout.qa_runs_dir]):
        return False
    rel_parts = relative(rel).parts
    qa_runs_len = len(relative(layout.qa_runs_dir).parts)
    sub_parts = rel_parts[qa_runs_len:]
    return len(sub_parts) >= 2 and sub_parts[1].casefold() == "stage3"


def _job(path):
    layout = detect_layout(ROOT)
    qa_dir = layout.qa_dir
    rel = _scope(path, qa_dir, ".json")
    if _is_stage3_receipt_path(rel, layout):
        raise ValueError("JOB contract must not reside inside writable stage3 directory")
    if not re.fullmatch(r"(?i)job(?:[-_][a-z0-9_.-]+)?\.json", Path(rel).name):
        raise ValueError(f"JOB contract must be stored under {qa_dir} with a JOB*.json filename")
    safe_path(ROOT, rel)
    raw_bytes, _ = stable_read(ROOT, rel)
    value = Job.from_dict(strict_json_loads(raw_bytes.decode("utf-8-sig")))
    if not value.allows(rel):
        raise ValueError("JOB must allow reading its own contract")
    return value

def _mapping(values):
    result = {}
    for value in values:
        key, sep, item = value.partition("=")
        if not sep or not key or not item:
            raise ValueError("expected ID=value")
        if key in result:
            raise ValueError(f"duplicate ID: {key}")
        else:
            result[key] = item
    return result

def _public(value, *, include_bytes=True):
    if isinstance(value, bytes):
        return {"encoding":"base64","data":b64encode(value).decode("ascii")}
    if isinstance(value, list):
        return [_public(item, include_bytes=include_bytes) for item in value]
    if isinstance(value, dict):
        return {key:_public(item, include_bytes=include_bytes) for key, item in value.items()
                if include_bytes or key != "bytes"}
    return value

def _add_routes(parser, *, include_support):
    parser.add_argument("query")
    parser.add_argument("--host", choices=HOSTS, default=None)
    parser.add_argument("--secondary", action="store_true", help="Restrict lexical search to Secondary")
    parser.add_argument("--project-scope", help="Filter routing to a registered project scope or CORE/GENERAL")
    parser.add_argument("--include-cold", action="store_true", help="Include COLD_ARCHIVE skills in lexical search")
    if include_support:
        parser.add_argument("--support", action="append", default=[], metavar="ID=REASON")

def parser():
    cli = argparse.ArgumentParser(description="Offline Workbench Core")
    cli.add_argument("--json", action="store_true", help="Emit JSON (place before the command)")
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("build-registry","validate","search","route","load"):
        sub = commands.add_parser(name)
        default_reg = LAYOUT.default_registry_v2 if name in {"search","route","load"} else LAYOUT.default_registry
        sub.add_argument("--registry", default=default_reg)
        if name == "validate":
            sub.add_argument("--portable", action="store_true",
                             help="Verify tracked manifests/SHA integrity without requiring local_catalog/")
        if name == "build-registry":
            sub.add_argument("--job")
            sub.add_argument("--gate")
        if name in {"search","route"}:
            _add_routes(sub, include_support=name == "route")
        if name == "load":
            sub.add_argument("skill_id")
            sub.add_argument("--ref", action="append", default=[])
            sub.add_argument("--host", choices=HOSTS, default=None)
    commands.add_parser("host").add_argument("host", choices=HOSTS)
    capability = commands.add_parser("capability")
    capability.add_argument("host", choices=HOSTS)
    capability.add_argument("name")
    commands.add_parser("inventory").add_argument("kind", choices=("plugin","mcp","cli"))
    commands.add_parser("eval")
    doctor_cmd = commands.add_parser("doctor")
    doctor_cmd.add_argument("--portable", action="store_true", default=None)
    doctor_cmd.add_argument("--check-update", action="store_true",
                            help="Opt-in read-only check for newer upstream GitHub releases")
    doctor_cmd.add_argument("--check-workspaces", action="store_true",
                            help="Inspect workspaces for active projects and additional worktrees")
    verify_core_cmd = commands.add_parser("verify-core")
    verify_core_cmd.add_argument("--portable", action="store_true")
    verify_core_cmd.add_argument("--check-bridges", action="store_true")
    verify_core_cmd.add_argument("--check-diff", action="store_true")
    verify_core_cmd.add_argument("--base-ref", help="Optional git base ref for L07 diff check")
    verify_core_cmd.add_argument("--allow-locked-job", action="store_true")
    verify_core_cmd.add_argument("--skip-tests", action="store_true")
    verify_core_cmd.add_argument(
        "--test-pattern",
        help="Optional unittest discovery glob (e.g. 'test_cli.py'); marks verification_scope=TARGETED_SUBSET (not valid for release/export certification)",
    )
    lint_cmd = commands.add_parser("lint")
    lint_cmd.add_argument("--portable", action="store_true")
    lint_cmd.add_argument("--check-bridges", action="store_true")
    lint_cmd.add_argument("--check-diff", action="store_true")
    lint_cmd.add_argument("--base-ref", help="Optional git base ref for L07 diff check")
    lint_cmd.add_argument("--allow-locked-job", action="store_true")
    sync_cmd = commands.add_parser("sync-capabilities")
    sync_cmd.add_argument("--dry-run", action="store_true")
    sync_cmd.add_argument("--include-utilities", action="store_true",
                          help="Also probe optional Non-AI domain_utility CLIs (e.g., nlm, pandoc, rg, ruff, ast-grep)")
    sync_cmd.add_argument("--job")
    sync_cmd.add_argument("--gate")
    skills_sync_cmd = commands.add_parser("skills-sync")
    skills_sync_cmd.add_argument("--list", action="store_true", help="List curated skill sources")
    skills_sync_cmd.add_argument("--source", help="Curated skill source ID to sync into local_catalog/")
    skills_sync_cmd.add_argument("--dry-run", action="store_true")

    lint_cmd.add_argument("--research", metavar="PROJECT", help="Check this project's research folder before sharing")
    project = commands.add_parser("project").add_subparsers(dest="action", required=True)
    project.add_parser("list")
    create = project.add_parser("create", help="Create a new offline project in an unused directory")
    create.add_argument("project_id")
    create.add_argument("--type", dest="project_type", choices=PROJECT_TYPES, default="software-tool")
    return cli


_HOST_FALLBACK_WARNING = {
    "id": "host",
    "reason": "HOST_FALLBACK_UNSPECIFIED",
    "detail": "No --host flag or ADE environment detected; fell back to 'codex'. Pass --host <ade> or set WORKBENCH_HOST explicitly.",
    "effect": "ADVISORY_ONLY",
}


def _attach_host_metadata(payload, host_source):
    if not host_source or not isinstance(payload, dict):
        return payload
    payload["host_source"] = host_source
    target = payload.get("routing") if isinstance(payload.get("routing"), dict) else payload
    if isinstance(payload.get("routing"), dict):
        payload["routing"]["host_source"] = host_source
    if host_source == "LEGACY_FALLBACK_UNSPECIFIED":
        warnings = target.setdefault("warnings", [])
        if isinstance(warnings, list) and _HOST_FALLBACK_WARNING not in warnings:
            warnings.append(dict(_HOST_FALLBACK_WARNING))
        plan = target.get("plan")
        if isinstance(plan, dict) and isinstance(plan.get("host_warnings"), list):
            if _HOST_FALLBACK_WARNING not in plan["host_warnings"]:
                plan["host_warnings"].append(dict(_HOST_FALLBACK_WARNING))
    return payload


def _authorize_write(contract, path, gate):
    if not contract.allows(path, write=True, gate=gate):
        raise ValueError(f"JOB scope or approval gate does not allow write: {path}")


def dispatch(args):
    command = args.command
    if hasattr(args, "host"):
        resolved_host, host_source = resolve_host(args.host)
        args.host = resolved_host
        args._host_source = host_source
    else:
        host_source = None
    if command == "project":
        if args.action == "list":
            return list_projects(ROOT), 0
        return create_project(ROOT, args.project_id, args.project_type), 0
    if hasattr(args, "registry"):
        index_path = _registry_path(args.registry)
    if command == "build-registry":
        if LAYOUT.mode == "oss":
            return {"path": index_path, "counts": catalog.write_oss_registry(ROOT, index_path)}, 0
        if not args.job or not args.gate:
            raise ValueError("build-registry requires --job and --gate")
        contract = _job(args.job)
        if contract.project != "PROJECT-WORKBENCH":
            raise ValueError("shared Skill registry mutation requires a parent Project Workbench JOB")
        _authorize_write(contract, index_path, args.gate)
        return {"path":index_path, "counts":catalog.write_registry(ROOT,index_path)}, 0
    if command == "validate":
        if LAYOUT.mode == "oss":
            inventory(ROOT, include_local=not args.portable)
            return {
                "path": index_path,
                "mode": "oss-portable" if args.portable else "oss",
                "counts": catalog.validate_oss(ROOT, index_path),
                "status": "PASS",
            }, 0
        if args.portable:
            inventory(ROOT, include_local=False)
            return {
                "path": index_path,
                "mode": "portable",
                "counts": catalog.validate_portable(ROOT, index_path),
                "status": "PASS",
            }, 0
        inventory(ROOT)
        return {"path": index_path, "mode": "full", "counts": catalog.validate(ROOT, index_path), "status": "PASS"}, 0
    if command in {"host","capability"}:
        host = adapter(args.host, root=ROOT)
        if command == "host":
            return asdict(host), 0
        return {"host":args.host, "name":args.name, "status":host.capability(args.name), "evidence":host.evidence}, 0
    if command == "inventory":
        return inventory(ROOT)[args.kind], 0
    if command == "eval":
        suite = unittest.defaultTestLoader.discover(str(ROOT / LAYOUT.tests_dir))
        result = unittest.TextTestRunner(stream=sys.stderr, verbosity=2).run(suite)
        ok = result.wasSuccessful() and result.testsRun > 0
        return {"tests":result.testsRun, "failures":len(result.failures), "errors":len(result.errors),
                "skipped":len(result.skipped), "status":"PASS" if ok else "FAIL"}, int(not ok)
    if command == "doctor":
        report = run_doctor(
            ROOT,
            portable=args.portable,
            check_update=args.check_update,
            check_workspaces=args.check_workspaces,
        )
        return report, 0 if report["status"] == "PASS" else 3
    if command == "verify-core":
        report = verify_core(
            ROOT,
            portable=args.portable,
            check_bridges=args.check_bridges,
            check_diff=args.check_diff,
            allow_locked_job=args.allow_locked_job,
            skip_tests=args.skip_tests,
            base_ref=args.base_ref,
            test_pattern=args.test_pattern,
        )
        return report, 0 if report["status"] == "PASS" else 3
    if command == "lint":
        report = lint(
            ROOT,
            research=args.research,
            check_bridges=args.check_bridges,
            check_diff=args.check_diff,
            allow_locked_job=args.allow_locked_job,
            portable=args.portable,
            base_ref=args.base_ref,
        )
        return report, 0 if report["status"] == "PASS" else 3
    if command == "skills-sync":
        if args.list or not args.source:
            return list_curated_sources(ROOT), 0
        return sync_curated_source(ROOT, args.source, dry_run=args.dry_run), 0
    if command == "sync-capabilities":
        if not args.dry_run:
            if not args.job or not args.gate:
                raise ValueError("sync-capabilities write mode requires --job and --gate (or pass --dry-run)")
            contract = _job(args.job)
            if contract.project != "PROJECT-WORKBENCH":
                raise ValueError("capability registry mutation requires a parent Project Workbench JOB")
            _authorize_write(contract, f"{LAYOUT.config_dir}/mcp_registry.local.json", args.gate)
            _authorize_write(contract, f"{LAYOUT.config_dir}/cli_registry.local.json", args.gate)
        return sync_capabilities(
            ROOT, dry_run=args.dry_run, target="local", include_utilities=args.include_utilities
        ), 0
    index = _index(index_path)
    if command == "load":
        item = _selection(index, args.skill_id, args.host)
        loaded = load(ROOT, item, approved_roots=APPROVED_LOAD_ROOTS, references=args.ref)
        return _attach_host_metadata(loaded, host_source), 0
    options = dict(host=args.host, secondary=args.secondary, project_scope=args.project_scope,
                   include_cold=args.include_cold, **_routing_context())
    if command == "search":
        routed = search_skills(index, args.query, **options)
    else:
        routed = route(index, args.query, supporting=_mapping(args.support), **options)
    return _attach_host_metadata(routed, host_source), 0

def main():
    args = parser().parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        result, code = dispatch(args)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"workbench_core: {exc}", file=sys.stderr)
        return 2
    view = _public(result, include_bytes=args.json)
    if args.json:
        sys.stdout.write(json_bytes(view).decode("utf-8"))
    else:
        pprint(view, sort_dicts=False)
    return code
