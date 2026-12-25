"""Verified ZIP installs. Only named distribution files can enter a transaction."""
import argparse
from contextlib import contextmanager
from http.client import HTTPException
import io
import os
from pathlib import Path
import re
import stat
import subprocess
import time
import tomllib
from urllib import request
from urllib.parse import urlsplit
import uuid
import zipfile

from . import layout
from .paths import (
    _lock, atomic_write_bytes, digest, is_junction, json_bytes, read_optional_json,
    relative, run_python, safe_path, stable_read, strict_json_loads,
)

MANIFEST = "RELEASE_MANIFEST.json"
STORE = ".arborgraft_backups"
PENDING = STORE + "/pending.json"
LOCK = STORE + "/upgrade.lock"
REMINDER = STORE + "/reminder.json"
REPO = "minseane/arborgraft"
API = "https://api.github.com/repos/" + REPO + "/releases/latest"
MIB = 1024 * 1024
ANCHOR = re.compile(rb"(?m)^PUBLIC_TREE_SHA256 = '[0-9a-f]{0,64}'(?=\r?$)")
ROOT_FILES = {
    ".gitattributes", ".gitignore", "AGENTS.md", "CHANGELOG.md", "CLAUDE.md",
    "CONTRIBUTING.md", "LICENSE", "README.md", "SECURITY.md", "THIRD_PARTY_LICENSES.md",
    "UPGRADE.md", "pyproject.toml", "wb.py", "config/.gitkeep", "tools/package_release.py",
    ".agents/skills/arborgraft-new/SKILL.md", ".opencode/commands/arborgraft-new.md",
    "skills/SKILLS_MAP.md", "skills/curated_skill_sources.json",
}
PREFIXES = (".github/", "docs/", "presets/", "skills/core/", "skills/third-party/",
            "src/workbench_core/", "tests/")


def _version(text):
    if not isinstance(text, str) or not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", text):
        raise ValueError("Expected a stable X.Y.Z release")
    parsed = tuple(map(int, text.split(".")))
    if parsed < (3, 0, 0):
        raise ValueError("Use a separate installation for pre-3.0.0 releases")
    return parsed


def _names(names):
    seen = {}
    files = set(names)
    for name in files:
        path = relative(name)
        if (str(path) != name or (name not in ROOT_FILES and not name.startswith(PREFIXES))
                or any(x.casefold() in {".git", "local_catalog", "workspaces", "10_projects", STORE}
                       or x.lower().endswith((".local.json", ".lock", ".tmp", ".bak"))
                       for x in path.parts)):
            raise ValueError(f"Unmanaged distribution path: {name}")
        for node in (path, *path.parents):
            spelling = str(node)
            if (seen.setdefault(spelling.casefold(), spelling) != spelling
                    or (node != path and spelling in files)):
                raise ValueError(f"Conflicting distribution paths: {name}")


def _record(data):
    return {"size": len(data), "sha256": digest(data)}


def _anchor(records, version):
    # Exclude the launcher from its own seal. Its final bytes are in the manifest.
    body = {k: v for k, v in records.items() if k != "wb.py"}
    value = digest(json_bytes({"version": version, "files": body}))
    return f"PUBLIC_TREE_SHA256 = '{value}'".encode("ascii")


def make_manifest(files, version):
    """Render the public launcher seal in-place and return the final manifest bytes."""
    _version(version)
    records = {k: _record(v) for k, v in files.items()
               if k not in (MANIFEST, "workspaces/.gitkeep", "wb.py")}
    _names(records)
    launcher, count = ANCHOR.subn(_anchor(records, version), files["wb.py"])
    if count != 1:
        raise ValueError("Expected one launcher seal in wb.py")
    files["wb.py"] = launcher
    records["wb.py"] = _record(launcher)
    return json_bytes({"product": "arborgraft", "version": version, "files": records})


def _parse(raw, launcher):
    if len(raw) > 2 * MIB or len(launcher) > MIB:
        raise ValueError("Oversized release manifest or launcher")
    doc = strict_json_loads(raw.decode("utf-8"))
    if (not isinstance(doc, dict) or set(doc) != {"product", "version", "files"}
            or doc["product"] != "arborgraft" or json_bytes(doc) != raw):
        raise ValueError("Invalid ArborGraft release manifest")
    _version(doc["version"])
    records = doc["files"]
    if not isinstance(records, dict) or not {"wb.py", "pyproject.toml"} <= records.keys():
        raise ValueError("Incomplete release manifest")
    _names(records)
    matches = ANCHOR.findall(launcher)
    if records["wb.py"] != _record(launcher) or matches != [_anchor(records, doc["version"])]:
        raise ValueError("UPGRADE_LOCAL_CONFLICT: manifest and launcher seal disagree. Use a clean sibling install.")
    return doc


def validate_manifest(files):
    """Verify the entire managed set, including the exact launcher used by the CLI."""
    doc = _parse(files.get(MANIFEST, b""), files.get("wb.py", b""))
    if files.get("workspaces/.gitkeep", b""):
        raise ValueError("Workspace data in distribution")
    actual = {k: _record(v) for k, v in files.items() if k not in {MANIFEST, "workspaces/.gitkeep"}}
    if actual != doc["files"]:
        changed = sorted(k for k in actual.keys() | doc["files"].keys() if actual.get(k) != doc["files"].get(k))
        raise ValueError(f"Distribution differs from manifest: {changed[:5]}")
    project = tomllib.loads(files["pyproject.toml"].decode("utf-8")).get("project", {})
    if project.get("name") != "arborgraft" or project.get("version") != doc["version"]:
        raise ValueError("Package identity and release manifest disagree")


def unpack(data):
    """Read a flat distribution without extracting any member to disk."""
    if len(data) > 64 * MIB:
        raise ValueError("Release ZIP exceeds 64 MiB")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            items = z.infolist()
            if len(items) > 4096 or sum(i.file_size for i in items) > 128 * MIB:
                raise ValueError("Unpacked distribution is too large")
            for i in items:
                if (i.filename != i.orig_filename or i.is_dir() or i.flag_bits & 1
                        or stat.S_IFMT(i.external_attr >> 16) not in (0, stat.S_IFREG)
                        or i.external_attr & 0x400 or i.file_size > 32 * MIB):
                    raise ValueError(f"Unsafe ZIP member: {i.filename}")
            if len(set(z.namelist())) != len(items):
                raise ValueError("Duplicate ZIP member")
            _names(n for n in z.namelist() if n != MANIFEST)
            files = {i.filename: z.read(i) for i in items}
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, EOFError) as exc:
        raise ValueError("Unreadable release ZIP") from exc
    validate_manifest(files)
    return files


class _GitHub(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parts = urlsplit(newurl)
        if parts.scheme != "https" or parts.netloc not in {
            "release-assets.githubusercontent.com", "objects.githubusercontent.com"
        }:
            raise ValueError("Unexpected release redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _fetch(url, limit, timeout=20):
    try:
        with request.build_opener(_GitHub).open(url, timeout=timeout) as response:
            data = response.read(limit + 1)
    except HTTPException as exc:
        raise ValueError("Incomplete GitHub response") from exc
    if len(data) > limit:
        raise ValueError("Release download exceeds size limit")
    return data


def _latest(timeout=5):
    release = strict_json_loads(_fetch(API, MIB, timeout).decode("utf-8"))
    if not isinstance(release, dict):
        raise ValueError("Invalid GitHub release metadata")
    tag = release.get("tag_name")
    if release.get("draft") is not False or release.get("prerelease") is not False or not str(tag).startswith("v"):
        raise ValueError("Expected a published, stable release")
    _version(tag[1:])
    return tag


def _release(args):
    from . import linter
    if args.latest:
        tag = _latest()
        name = f"arborgraft-{tag}-source.zip"
        base = f"https://github.com/{REPO}/releases/download/{tag}/"
        sums = _fetch(base + "SHA256SUMS.txt", 65536)
        data = _fetch(base + name, 64 * MIB)
    else:
        path = Path(args.zip).absolute()
        name = path.name
        sums = stable_read(path.parent, "SHA256SUMS.txt", max_bytes=65536)[0]
        data = stable_read(path.parent, name, max_bytes=64 * MIB)[0]
    checksum = digest(data)
    if not re.fullmatch(re.escape(checksum) + r"[ \t]+\*?" + re.escape(name), sums.decode("ascii").strip()):
        raise ValueError("Check SHA256SUMS.txt and the official release filename")
    if args.pin and args.pin != checksum:
        raise ValueError("Release changed. Repeat --check-only and review the new pin.")
    files = unpack(data)
    version = strict_json_loads(files[MANIFEST])["version"]
    if name != f"arborgraft-v{version}-source.zip":
        raise ValueError("Release tag and package version disagree")
    problems = linter.check_public(files)
    if problems:
        raise ValueError(f"Invalid release: {problems[:3]}")
    return files, version, checksum


def _decision(base, local, target):
    if base is None:
        if target is None:
            return "keep"
        return "add" if local is None else "conflict"
    if local == target:
        return "keep"
    if local != base:
        return "conflict"
    return "retire" if target is None else "replace"


def _local(root, name):
    try:
        return _record(stable_read(root, name, max_bytes=32 * MIB)[0])
    except FileNotFoundError:
        return None


def _plan(root, files, version):
    raw = stable_read(root, MANIFEST, max_bytes=2 * MIB)[0]
    old = _parse(raw, stable_read(root, "wb.py", max_bytes=MIB)[0])
    base = old["files"]
    if _version(old["version"]) > _version(version):
        raise ValueError("Refusing downgrade. Use a separate installation.")
    if old["version"] == version and raw != files[MANIFEST]:
        raise ValueError("Different content under the same release tag")
    target = strict_json_loads(files[MANIFEST])["files"]
    names = base.keys() | target.keys()
    _names(names)
    plan = {"replace": [], "add": [], "retire": [], "conflict": []}
    for name in sorted(names):
        if name in base:
            current = _local(root, name)
        else:
            # A collision is a conflict even when the bytes happen to match.
            current = {} if safe_path(root, name).exists() else None
        action = _decision(base.get(name), current, target.get(name))
        if action != "keep":
            plan[action].append(name)
    if plan["conflict"]:
        raise ValueError(f"UPGRADE_LOCAL_CONFLICT: {plan['conflict']}")
    return old, plan


def _idle(root):
    if safe_path(root, PENDING).exists():
        raise ValueError("Unfinished upgrade. Run upgrade --recover first.")
    try:
        if stable_read(root, LOCK, max_bytes=8)[0]:
            raise ValueError("Upgrade in progress. If interrupted, run upgrade --recover.")
    except FileNotFoundError:
        pass


@contextmanager
def _writer(root, recovering=False):
    lock = safe_path(root, LOCK)
    lock.parent.mkdir(exist_ok=True)
    with lock.open("a+b", buffering=0) as stream, _lock(stream, path=lock):
        if not recovering and safe_path(root, PENDING).exists():
            raise ValueError("Unfinished upgrade. Run upgrade --recover first.")
        stream.seek(0)
        if stream.read(2) not in (b"", b"1"):
            raise ValueError("Unexpected upgrade lock content. Inspect the installation.")
        # Readers can detect an active writer without acquiring a lock.
        stream.truncate(0)
        stream.write(b"1")
        try:
            yield
        finally:
            stream.truncate(0)


def _set_file(root, name, before, data):
    """Publish or retire only while the destination still matches the plan."""
    path = safe_path(root, name)
    if data is None:
        stable_read(root, name, before["sha256"])
        path.unlink()
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_bytes(root, name, data, expected=before["sha256"] if before else None)
        stable_read(root, name, digest(data))
    if data is None and os.name == "posix":
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _post_check(root, version):
    command = run_python(root, "wb.py", "--version")
    if command.returncode or not re.search(r"(?<![\d.])" + re.escape(version) + r"(?![\d.])", command.stdout):
        raise ValueError("New launcher version failed. Use upgrade --recover.")
    command = run_python(root, "wb.py", "--json", "diagnose")
    if command.returncode:
        raise ValueError("New launcher diagnosis failed. Use upgrade --recover.")
    result = strict_json_loads(command.stdout)
    if (not isinstance(result, dict) or result.get("version") != version or result.get("ok") is not True
            or not result.get("root") or Path(result["root"]).resolve() != root):
        raise ValueError("Installed product failed diagnosis. Use upgrade --recover.")


def _swap(root, old, plan, files, version):
    previous = json_bytes(old)
    if previous == files[MANIFEST]:
        _post_check(root, version)
        return {"status": "NOOP", "post_check": True}

    names = plan["replace"] + plan["add"] + plan["retire"]
    journal = json_bytes({"id": uuid.uuid4().hex, "changes": names, "base": digest(previous),
                          "target": strict_json_loads(files[MANIFEST]), "launcher": files["wb.py"].decode("utf-8")})
    # A damaged journal cannot select a subset of files from an existing backup.
    folder = STORE + "/" + digest(journal)[:32]
    safe_path(root, folder).mkdir()
    base = old["files"] | {MANIFEST: _record(previous)}
    for name in plan["replace"] + plan["retire"] + [MANIFEST]:
        data = stable_read(root, name, base[name]["sha256"])[0]
        _set_file(root, f"{folder}/{name}", None, data)
    # The manifest changes last. The journal remains visible through post-check.
    _set_file(root, PENDING, None, journal)
    for name in names + [MANIFEST]:
        _set_file(root, name, base.get(name), files.get(name))
    for name, data in files.items():
        stable_read(root, name, digest(data))
    for name in plan["retire"]:
        if safe_path(root, name).exists():
            raise ValueError(f"Retired file reappeared: {name}")
    _post_check(root, version)
    _set_file(root, PENDING, _record(journal), None)
    return {"status": "UPGRADED", "backup": folder, "post_check": True}


def _recover(root):
    pending = safe_path(root, PENDING)
    if not pending.exists():
        # A crash during backup may have left a busy mark but no transaction.
        lock = safe_path(root, LOCK)
        if lock.exists() and lock.stat().st_size and safe_path(root, MANIFEST).exists():
            with _writer(root):
                pass
        return {"status": "NOTHING_TO_RECOVER"}
    with _writer(root, recovering=True):
        raw = stable_read(root, PENDING, max_bytes=5 * MIB)[0]
        folder = STORE + "/" + digest(raw)[:32]
        if not safe_path(root, folder).is_dir():
            raise ValueError("Journal changed or backup missing. Inspect the original backup before recovery.")
        entry = strict_json_loads(raw)
        previous = stable_read(root, f"{folder}/{MANIFEST}", entry["base"], max_bytes=2 * MIB)[0]
        launcher = stable_read(root, f"{folder}/wb.py", max_bytes=MIB)[0]
        base = _parse(previous, launcher)["files"] | {MANIFEST: _record(previous)}
        following = json_bytes(entry["target"])
        target = _parse(following, entry["launcher"].encode())["files"] | {MANIFEST: _record(following)}
        names = entry["changes"]
        if (not isinstance(names, list) or len(set(names)) != len(names) or "wb.py" not in names
                or any(n == MANIFEST or base.get(n) == target.get(n) for n in names)):
            raise ValueError("Invalid upgrade journal")
        restore = {}
        conflicts = []
        for name in list(reversed(names)) + [MANIFEST]:
            data = (stable_read(root, f"{folder}/{name}", base[name]["sha256"])[0]
                    if name in base else None)
            local = _local(root, name)
            if local == base.get(name):
                continue  # Never applied, or already recovered.
            if local != target.get(name):
                conflicts.append(name)
                continue
            restore[name] = data
        if conflicts:
            raise ValueError(f"Edited since interruption: {conflicts}. Compare with {folder} before recovery.")
        for name, data in restore.items():
            _set_file(root, name, target.get(name), data)
        _set_file(root, PENDING, _record(raw), None)
        return {"status": "RECOVERED", "backup": folder, "restored": list(restore)}


def _reminder(root, check_only):
    prefs = read_optional_json(root, "config/user_preferences.local.json", {})
    if not isinstance(prefs, dict) or prefs.get("upgrade_reminder") is not True:
        return {"status": "DISABLED"}

    def due():
        info = read_optional_json(root, REMINDER, {})
        return time.time() - info.get("last_attempt", 0) >= 7 * 86400

    _idle(root)
    if not due():
        return {"status": "NOT_DUE"}
    if check_only:
        return {"status": "DUE"}
    with _writer(root):
        if not due():
            return {"status": "NOT_DUE"}
        info = read_optional_json(root, REMINDER, {})
        info["last_attempt"] = time.time()
        _set_file(root, REMINDER, _local(root, REMINDER), json_bytes(info))
        try:
            tag = _latest(timeout=3)
        except (ValueError, OSError, TypeError, AttributeError):
            return {"status": "UNREACHABLE"}
        info["latest"] = tag
        info["last_success"] = time.time()
        _set_file(root, REMINDER, _local(root, REMINDER), json_bytes(info))
        return {"status": "CHECKED", "latest": tag,
                "update_available": _version(tag[1:]) > _version(layout.version(root))}


def _git_details(root):
    def query(*args):
        try:
            result = subprocess.run(
                ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
                cwd=root, timeout=5, capture_output=True, text=True, encoding="utf-8",
                errors="replace", stdin=subprocess.DEVNULL,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
        return "unknown"

    return {"branch": query("rev-parse", "--abbrev-ref", "HEAD"), "commit": query("rev-parse", "HEAD"),
            "tracked_changes": query("status", "--porcelain", "-uno", "--ignore-submodules=all",
                                     "--", ".", ":(exclude)10_PROJECTS", ":(exclude)workspaces")}


def add_arguments(parser: argparse.ArgumentParser):
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--zip", metavar="FILE", help="Official ZIP beside its SHA256SUMS.txt")
    mode.add_argument("--latest", action="store_true", help="Check the official GitHub release online")
    mode.add_argument("--recover", nargs="?", const=True, metavar="INSTALL", help="Undo an interrupted upgrade")
    mode.add_argument("--check-reminder", action="store_true", help="Opt-in weekly version check")
    parser.add_argument("--check-only", action="store_true", help="Preview without writing or locking")
    parser.add_argument("--allow-retire", action="store_true", help="Approve removal of listed managed files")
    parser.add_argument("--pin", metavar="SHA256", help="Apply only the release SHA-256 returned by preview")


def run(root, args):
    root = Path(root).resolve(strict=True)
    if args.recover is not None:
        if args.pin or args.check_only or args.allow_retire:
            raise ValueError("Use --recover [INSTALL] on its own")
        if args.recover is not True:
            path = Path(args.recover).absolute()
            if any(n.is_symlink() or is_junction(n) for n in (path, *path.parents)):
                raise ValueError("Point recovery directly to the installation")
            root = path.resolve(strict=True)
    git = os.path.lexists(root / ".git")
    if git or layout.is_core(root):
        return {"status": "PATH_B", "root": str(root), "target": args.zip or "latest",
                "next": "Review untracked files separately. Use authorized Git maintenance. No ZIP changes.",
                **(_git_details(root) if git else {})}
    if args.recover is not None:
        return _recover(root)
    if not safe_path(root, MANIFEST).exists():
        return {"status": "PATH_C", "next": "Verify and unpack a new release beside this installation."}
    if args.check_reminder:
        if args.pin or args.allow_retire:
            raise ValueError("Reminder accepts --check-only only")
        return _reminder(root, args.check_only)
    _idle(root)
    files, version, checksum = _release(args)
    old, plan = _plan(root, files, version)
    result = {"tag": "v" + version, "version": version, "pin": checksum, **plan}
    if args.check_only:
        _idle(root)
        return {"status": "PREVIEW", **result}
    if not args.pin:
        raise ValueError("Review --check-only first and pass its --pin SHA256")
    if plan["retire"] and not args.allow_retire:
        raise ValueError("Review the retired files and confirm with --allow-retire")
    with _writer(root):
        if _plan(root, files, version) != (old, plan):
            raise ValueError("Install changed. Run --check-only again.")
        return {**result, **_swap(root, old, plan, files, version)}
