"""Small offline projects. Existing folders are never adopted implicitly."""
from datetime import datetime
import re

from .layout import detect_layout
from .paths import (
    SENSITIVE, _lock, atomic_write_bytes, digest, is_junction,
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


def validate_project_slug(value, layout=None):
    identifier(value)
    if value.casefold() in RESERVED_PROJECT_SLUGS:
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
        manifest = prefix + "/PROJECT.json"
        if not safe_path(root, manifest).exists():
            return False
        try:
            data = read_json(root, manifest)
            return not isinstance(data, dict) or data.get("project_id") != prefix.rsplit("/", 1)[-1]
        except (ValueError, OSError):
            return True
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
        if child.is_symlink() or is_junction(child) or not child.is_dir():
            continue
        try:
            prefix = project_prefix(root, child.name)
        except ValueError:
            continue
        try:
            if archived(root, prefix):
                continue
            for name in ("STATE.md", "_project/state.md", "PROJECT.json"):
                path = f"{prefix}/{name}"
                if safe_path(root, path).is_file():
                    results.append({"project_id": child.name, "entry": path})
                    break
        except (ValueError, OSError):
            continue  # One unreadable folder cannot authorize access or hide other active projects.
    return results



def create_project(root, project_id, project_type="software-tool"):
    prefix = project_prefix(root, project_id)
    if project_type not in PROJECT_TYPES:
        raise ValueError("Choose a type from presets/INDEX.md")
    parent = safe_path(root, detect_layout(root).projects_dir)
    parent.mkdir(exist_ok=True)
    if any(q.name.casefold() == project_id for q in parent.iterdir()):
        raise FileExistsError(f"{prefix} already exists. Inspect it or choose another name.")
    folder = safe_path(root, prefix)
    folder.mkdir()
    entry = prefix + "/STATE.md"
    try:
        (folder / "deliverables").mkdir()
        payload = f"# {project_id}\n\nProject type: {project_type}\n".encode()
        checksum = atomic_write_bytes(root, entry, payload)
    except (OSError, ValueError) as exc:
        raise OSError(f"Creation interrupted. Inspect {prefix} before retrying. {exc}") from exc
    return dict(status="CREATED", project_id=project_id, type=project_type,
                deliverables=prefix + "/deliverables", entry=entry, sha256=checksum)


def update_state(root, project_id, text, *, expected_sha256):
    prefix = project_prefix(root, project_id)
    rel = prefix + "/STATE.md"
    if not expected_sha256 or not text.strip() or len(text.splitlines()) > 50:
        raise ValueError("Supply the base SHA-256 and 1–50 lines of project state.")
    if archived(root, prefix):
        raise ValueError("Inactive project")
    stable_read(root, rel, expected_sha256)
    lock = safe_path(root, prefix + "/.state.lock")
    with lock.open("a+b") as stream, _lock(stream, path=lock):
        if archived(root, prefix):
            raise ValueError("Inactive project")
        return atomic_write_bytes(root, rel, text.encode(), expected=expected_sha256)


def state(root, project_id, file=None, expected=None):
    prefix = project_prefix(root, project_id)
    if archived(root, prefix):
        raise ValueError("Inactive project")
    if file is not None:
        data, _ = stable_read(root, prefix + "/" + str(relative(file)), max_bytes=1024*1024)
        return {"sha256": update_state(root, project_id, data.decode("utf-8-sig"), expected_sha256=expected)}
    if expected is not None:
        raise ValueError("Supply --file and --expected-sha256 together.")
    for name in ("STATE.md", "_project/state.md", "PROJECT.json"):
        path = prefix + "/" + name
        if safe_path(root, path).is_file():
            data, checksum = stable_read(root, path)
            return dict(entry=path, text=data.decode("utf-8-sig"), sha256=checksum, read_only=name!="STATE.md")
    raise ValueError("No project state. Check the selected project.")
