"""Small offline projects. Existing folders are never adopted implicitly."""
from datetime import datetime
import os
from pathlib import Path
import re
import tempfile

from .layout import detect_layout
from .paths import (
    SENSITIVE, _lock, atomic_replace_with_retry, digest, is_junction,
    json_bytes, read_json, relative, safe_path, stable_read,
)

PROJECT_TYPES = ("software-tool", "desktop-web-app", "automation", "research", "domain-workflow")
RESERVED_PROJECT_SLUGS = frozenset({
    "qa", "local_catalog", "config", "skills", "presets", "templates", "src", "tests", "docs",
})
IDENTIFIER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}\Z")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")

def identifier(value):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value) or SENSITIVE.search(value):
        raise ValueError("invalid identifier")
    return relative(value).as_posix()


def slug(value):
    identifier(value)
    if not SLUG.fullmatch(value):
        raise ValueError("expected a lowercase slug")
    return value


def reserved_project_slugs(layout=None):
    reserved = set(RESERVED_PROJECT_SLUGS)
    if layout is not None:
        proj_prefix = layout.projects_dir.rstrip("/") + "/"
        for candidate_dir in (layout.qa_dir, layout.qa_runs_dir):
            norm = candidate_dir.replace("\\", "/")
            if norm.startswith(proj_prefix):
                first = norm[len(proj_prefix):].split("/", 1)[0]
                if first:
                    reserved.add(first.casefold())
    return frozenset(reserved)


def validate_project_slug(value, layout=None):
    identifier(value)
    if value.casefold() in reserved_project_slugs(layout):
        raise ValueError(f"reserved project slug is not allowed: {value!r}")
    if not SLUG.fullmatch(value):
        raise ValueError("expected a lowercase slug")
    return value


def project_prefix(root, project_id):
    layout = detect_layout(root)
    return f"{layout.projects_dir}/{validate_project_slug(project_id, layout)}"


def archived(root, prefix):
    # An archive marker overrides legacy metadata that once described a live project.
    if safe_path(root, f"{prefix}/ARCHIVED.md").exists():
        return True
    legacy = f"{prefix}/state/lifecycle.json"
    if not safe_path(root, legacy).exists():
        return False
    # A damaged history cannot authorize a write or take unrelated projects offline.
    try:
        value = read_json(root, legacy)
        return not _valid_legacy_history(root, prefix, value)
    except (ValueError, OSError, TypeError, KeyError):
        return True


def _valid_legacy_history(root, prefix, value):
    """Read-only compatibility. New projects never create or append old event logs."""
    project_id = prefix.rsplit("/", 1)[-1]
    if (not isinstance(value, dict) or value.get("status") != "ACTIVE"
            or value.get("project_id") != project_id or type(value.get("schema_version")) is not int
            or value["schema_version"] != 1 or not isinstance(value.get("events"), list)
            or not value["events"]):
        return False
    manifest = read_json(root, f"{prefix}/PROJECT.json")
    if not isinstance(manifest, dict) or manifest.get("project_id") != project_id:
        return False
    previous = current = None
    for event in value["events"]:
        if not isinstance(event, dict) or set(event) != {"previous_hash", "from", "to", "actor", "at", "hash"}:
            return False
        expected = digest(json_bytes({k: v for k, v in event.items() if k != "hash"}))
        if (event["previous_hash"] != previous or event["hash"] != expected
                or event["from"] != current or (current is None and event["actor"] != manifest.get("integrator"))
                or event["to"] != ("SUSPENDED" if current == "ACTIVE" else "ACTIVE")):
            return False
        datetime.fromisoformat(event["at"])
        identifier(event["actor"])
        previous, current = expected, event["to"]
    return current == "ACTIVE"


def list_projects(root):
    folder = safe_path(root, detect_layout(root).projects_dir)
    if not folder.exists():
        return []
    results = []
    for child in sorted(folder.iterdir()):
        if not child.is_dir() or child.is_symlink() or is_junction(child):
            continue
        try:
            prefix = project_prefix(root, child.name)
        except ValueError:
            continue
        if archived(root, prefix):
            continue
        for name in ("STATE.md", "_project/state.md", "PROJECT.json"):
            path = f"{prefix}/{name}"
            if safe_path(root, path).is_file():
                results.append({"project_id": child.name, "entry": path})
                break
    return results


def create_project(root, project_id, project_type="software-tool"):
    """Create only in a fresh directory, with the selected template as the source."""
    layout = detect_layout(root)
    prefix = project_prefix(root, project_id)
    if project_type not in PROJECT_TYPES:
        raise ValueError("Unknown project type")
    spec = read_json(root, f"{layout.templates_dir}/{project_type}/PROJECT.json")
    if (not isinstance(spec, dict) or set(spec) != {"schema_version", "project_type", "directories", "files"}
            or type(spec["schema_version"]) is not int or spec["schema_version"] != 2
            or spec.get("directories") != ["deliverables"] or not isinstance(spec["files"], dict)
            or set(spec["files"]) != {"STATE.md"} or not isinstance(spec["files"]["STATE.md"], str)
            or "{{project_id}}" not in spec["files"]["STATE.md"]
            or spec.get("project_type") != project_type):
        raise ValueError("Invalid project template")
    text = spec["files"]["STATE.md"].replace("{{project_id}}", project_id)
    if not text.strip() or "{{" in text or len(text.splitlines()) > 50:
        raise ValueError("Incomplete or oversized initial state")
    parent = safe_path(root, layout.projects_dir)
    parent.mkdir(exist_ok=True)
    folder = safe_path(root, prefix)
    if any(p.name.casefold() == project_id.casefold() for p in parent.iterdir()):
        raise FileExistsError("Choose a fresh project directory or inspect the existing project")
    folder.mkdir()  # Exclusive reservation even when two processes arrive together.
    output = folder / "deliverables"
    state = folder / "STATE.md"
    payload = text.encode("utf-8")
    try:
        output.mkdir()
        with state.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        stable_read(root, f"{prefix}/STATE.md", digest(payload))
    except BaseException:
        # Never remove a concurrent writer's content, even during recovery.
        for directory in (output, folder):
            try:
                directory.rmdir()
            except OSError:
                pass
        raise
    return {"status": "CREATED", "project_id": project_id, "type": project_type,
            "deliverables": f"{prefix}/deliverables", "entry": f"{prefix}/STATE.md"}


def update_state(root, project_id, text, *, expected_sha256):
    """One integrator, optimistic concurrency across reads and a bounded OS lock at commit."""
    prefix = project_prefix(root, project_id)
    rel = f"{prefix}/STATE.md"
    if not expected_sha256 or not text.strip() or len(text.splitlines()) > 50:
        raise ValueError("Expected a base hash and 1–50 lines of project state")
    path = safe_path(root, rel)
    payload = text.encode("utf-8")
    # Lock a stable name, not the inode replaced by os.replace.
    # Writers may have different TEMP directories. Keep one persistent lock beside the state.
    lock = safe_path(root, f"{prefix}/.state.lock")
    with lock.open("a+b") as stream, _lock(stream, path=lock):
        if archived(root, prefix):
            raise ValueError("Inactive project")
        stable_read(root, rel, expected_sha256)
        scratch = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                scratch = Path(f.name)
                f.write(payload)
                f.flush()
                os.fsync(f.fileno())
            stable_read(root, rel, expected_sha256)
            atomic_replace_with_retry(scratch, path)
            return stable_read(root, rel, digest(payload))[1]
        finally:
            if scratch is not None:
                scratch.unlink(missing_ok=True)
