"""Portable workspace paths and cooperative local readback primitives.

Note: path checks provide cooperative local confinement (rejecting traversal,
symlinks, junctions, unrecognized hard-link aliases, and non-regular files)
rather than an OS-kernel sandbox.
"""
import errno
from contextlib import contextmanager
import hashlib
from itertools import chain
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import time

HEX = re.compile(r"[0-9a-fA-F]{64}\Z")
_TEMP_ALIAS_SUFFIXES = (".tmp", ".integrating")
JSON_MISSING = object()
_ASCII_LOWER_TABLE = str.maketrans(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "abcdefghijklmnopqrstuvwxyz",
)


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def strict_json_loads(text):
    """Parse JSON while rejecting duplicate object keys at any nesting level."""
    def invalid(value):
        raise ValueError("Non-finite JSON number: " + value)
    return json.loads(text, object_pairs_hook=_unique_object, parse_constant=invalid)


def is_junction(path):
    """Return True if path is a Windows directory junction (Python 3.11+ compatible)."""
    candidate = Path(path)
    check = getattr(candidate, "is_junction", None)
    if check:
        return check()
    if os.name == "nt":
        try:
            info = candidate.lstat()
        except OSError:
            return False
        return bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT) and not stat.S_ISLNK(info.st_mode)
    return False


_DRIVE_TRANSIENT_DIRS = (".tmp.driveupload", ".tmp.drivedownload")


def _publication_prefix(path):
    # Bind scratch names to one destination, including names near NAME_MAX.
    return ".wb-" + hashlib.sha256(os.fsencode(path.name)).hexdigest()[:24] + "-"


def _known_temporary_alias(path):
    """Read-only check for reserved atomic-publication and Google Drive Desktop transient aliases."""
    candidates = [path.with_name(path.name + suffix) for suffix in _TEMP_ALIAS_SUFFIXES]
    for suffix in _TEMP_ALIAS_SUFFIXES:
        if path.name.endswith(suffix) and len(path.name) > len(suffix):
            candidates.append(path.with_name(path.name[:-len(suffix)]))
    # A crash after POSIX link() can leave the same inode under its staging name.
    staged = path.parent.glob(_publication_prefix(path) + "*.tmp")
    for alias in chain(candidates, staged):
        try:
            info = alias.lstat()
        except FileNotFoundError:
            continue
        if (stat.S_ISREG(info.st_mode)
                and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            try:
                if os.path.samefile(path, alias):
                    return True
            except FileNotFoundError:
                continue
    # Google Drive for Desktop creates a transient NTFS hard-link inside <workspace_root>/.tmp.driveupload/<id>
    # while uploading newly written files. Verify exact inode equality while strictly bounding the search to the
    # active workspace root (never scanning outside the workspace or filesystem roots like C:\) and requiring
    # Drive's numeric/hex temp ID naming.
    try:
        path.lstat()
    except OSError:
        return False
    _WS_MARKERS = ("AGENTS.md", ".git", "pyproject.toml", "wb.py")
    for depth, ancestor in enumerate(path.parents):
        if depth > 6 or ancestor.parent == ancestor:
            break
        for dname in _DRIVE_TRANSIENT_DIRS:
            tdir = ancestor / dname
            try:
                dinfo = tdir.lstat()
            except OSError:
                continue
            if (not stat.S_ISDIR(dinfo.st_mode)
                    or stat.S_ISLNK(dinfo.st_mode)
                    or getattr(dinfo, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                continue
            try:
                with os.scandir(tdir) as entries:
                    for ent in entries:
                        if not re.fullmatch(r"[0-9A-Fa-f_-]{1,64}", ent.name):
                            continue
                        try:
                            einfo = ent.stat(follow_symlinks=False)
                        except OSError:
                            continue
                        if (stat.S_ISREG(einfo.st_mode)
                                and not getattr(einfo, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                            try:
                                if os.path.samefile(path, ent.path):
                                    return True
                            except OSError:
                                continue
            except OSError:
                continue
        # Stop at the workspace root boundary — never cross outside the repository/workspace!
        if any((ancestor / marker).exists() for marker in _WS_MARKERS):
            break
    return False


def _safe_link_count(path, info):
    if info.st_nlink == 1:
        return True
    if info.st_nlink != 2:
        return False
    if _known_temporary_alias(path):
        return True
    # The writer may have removed the alias while this read was inspecting it.
    try:
        return path.lstat().st_nlink == 1
    except FileNotFoundError:
        return False


def digest(data):
    return hashlib.sha256(data).hexdigest()


def relative(value):
    if not isinstance(value, str) or not value:
        raise ValueError("expected a workspace-relative path")
    value = value.replace("\\", "/")
    parts = value.split("/")
    if any(
        not part or part in {".", ".."} or part.endswith((" ", "."))
        or re.search(r'[:<>|"*?\x00-\x1f]', part)
        or re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³])(?:\..*)?", part)
        for part in parts
    ):
        raise ValueError(f"unsafe relative path: {value!r}")
    return PurePosixPath(*parts)


def within(path, roots, *, case_insensitive=None):
    path = relative(path)
    normalized_roots = [relative(root) for root in roots]
    fold = (os.name == "nt") if case_insensitive is None else case_insensitive
    if fold:
        # ASCII-only 1-to-1 folding avoids multi-character Unicode casefold collisions (e.g. 'ß' -> 'ss').
        path = PurePosixPath(path.as_posix().translate(_ASCII_LOWER_TABLE))
        normalized_roots = [PurePosixPath(root.as_posix().translate(_ASCII_LOWER_TABLE)) for root in normalized_roots]
    return any(path.is_relative_to(root) for root in normalized_roots)


def _normalize_resolved_win_path(path):
    """Strip Win32 extended-length prefix left by ntpath.realpath under concurrent WinError 32."""
    if os.name != "nt":
        return path
    text = str(path)
    if text.startswith("\\\\?\\UNC\\"):
        return Path("\\\\" + text[8:])
    if len(text) >= 7 and text.startswith("\\\\?\\") and text[5:7] == ":\\":
        return Path(text[4:])
    return path


def safe_path(root, path):
    root = _normalize_resolved_win_path(Path(root).resolve(strict=True))
    cursor = root
    missing = False
    for part in relative(path).parts:
        cursor = cursor / part
        if missing:
            continue
        try:
            info = cursor.lstat()
        except FileNotFoundError:
            missing = True
            continue
        if (cursor.is_symlink()
                or stat.S_ISLNK(info.st_mode)
                or is_junction(cursor)
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError(f"symlink or junction rejected: {path}")
        if stat.S_ISDIR(info.st_mode):
            continue
        if stat.S_ISREG(info.st_mode):
            if not _safe_link_count(cursor, info):
                raise ValueError(f"unrecognized hard-link alias rejected: {path}")
            continue
        raise ValueError(f"non-regular file rejected: {path}")
    if not _normalize_resolved_win_path(cursor.resolve()).is_relative_to(root):
        raise ValueError(f"path escapes workspace: {path}")
    return cursor


def _read_regular_snapshot(root, path, *, max_bytes=None):
    if max_bytes is not None and (isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 0):
        raise ValueError("max_bytes must be a non-negative integer")
    target = safe_path(root, path)
    before = target.lstat()
    if (stat.S_ISLNK(before.st_mode)
            or getattr(before, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError(f"symlink or junction rejected: {path}")
    if not stat.S_ISREG(before.st_mode):
        raise ValueError(f"expected a regular file: {path}")
    if not _safe_link_count(target, before):
        raise ValueError(f"unrecognized hard-link alias rejected: {path}")
    if max_bytes is not None and before.st_size > max_bytes:
        raise ValueError(f"file exceeds {max_bytes} byte read cap: {path}")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    fd = os.open(target, flags)
    try:
        finfo = os.fstat(fd)
        if not stat.S_ISREG(finfo.st_mode):
            raise ValueError(f"expected a regular file: {path}")
        if not os.path.samestat(before, finfo):
            raise ValueError(f"file drift during read: {path}")
        if not _safe_link_count(target, finfo):
            raise ValueError(f"unrecognized hard-link alias rejected: {path}")
        if max_bytes is not None and finfo.st_size > max_bytes:
            raise ValueError(f"file exceeds {max_bytes} byte read cap: {path}")
        with os.fdopen(fd, "rb") as stream:
            fd = None
            data = stream.read(max_bytes + 1) if max_bytes is not None else stream.read()
            if max_bytes is not None and len(data) > max_bytes:
                raise ValueError(f"file exceeds {max_bytes} byte read cap: {path}")
            after = os.fstat(stream.fileno())
    finally:
        if fd is not None:
            os.close(fd)
    after_lstat = target.lstat()
    if (not stat.S_ISREG(after_lstat.st_mode)
            or getattr(after_lstat, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not _safe_link_count(target, after)
            or not _safe_link_count(target, after_lstat)
            or not os.path.samestat(finfo, after)
            or not os.path.samestat(after, after_lstat)):
        raise ValueError(f"file drift during read: {path}")
    return data, finfo


def _read_regular_bytes(root, path):
    return _read_regular_snapshot(root, path)[0]


def stable_read(root, path, expected=None, *, max_bytes=None):
    first, first_stat = _read_regular_snapshot(root, path, max_bytes=max_bytes)
    checksum = digest(first)
    if expected is not None and (not HEX.fullmatch(expected) or checksum != expected.lower()):
        raise ValueError(f"hash mismatch: {path}")
    second, second_stat = _read_regular_snapshot(root, path, max_bytes=max_bytes)
    if second != first or not os.path.samestat(first_stat, second_stat):
        raise ValueError(f"hash drift during read: {path}")
    return second, checksum


def read_json(root, path):
    data, _ = stable_read(root, path)
    return strict_json_loads(data.decode("utf-8-sig"))


def read_optional_json(root, path, default=JSON_MISSING):
    """Read an optional JSON file; only FileNotFoundError returns default (distinguishing JSON null)."""
    try:
        return read_json(root, path)
    except FileNotFoundError:
        return default


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def atomic_replace_with_retry(src, dst, *, replace_fn=None, retries=4, delay_s=0.025, os_name=None):
    """Replace dst with src, retrying briefly on transient Windows read-lock errors (WinError 5/32)."""
    if type(retries) is not int or retries < 0:
        raise ValueError(f"retries must be a non-negative integer, got {retries!r}")
    fn = os.replace if replace_fn is None else replace_fn
    target_os = os.name if os_name is None else os_name
    dst_str = os.fspath(dst)
    for attempt in range(retries + 1):
        try:
            fn(src, dst)
            return
        except OSError as exc:
            winerr = getattr(exc, "winerror", None)
            is_transient_lock = (
                (isinstance(exc, PermissionError) and winerr in {None, 5, 32})
                or winerr in {5, 32}
            )
            if target_os == "nt" and is_transient_lock and attempt < retries and not os.path.isdir(dst_str):
                time.sleep(delay_s)
                continue
            raise


SENSITIVE = re.compile(
    r"(?i)(?:(?:api[-_]?key|secret(?:[-_]?key)?|password|access[-_]?token|private[-_]?key)[\"']?\s*[:=]\s*\S+|"
    r"\bbearer\s+(?:(?=[A-Za-z0-9._\-+/=]*[0-9._\-+/=])[A-Za-z0-9._\-+/=]{8,}|[A-Za-z0-9._\-+/=]{16,})|"
    r"gh[pousr]_[A-Za-z0-9_]{8,}|sk-[A-Za-z0-9]{8,}|"
    r"AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)

def _win_lock_helpers():
    import ctypes
    import ctypes.wintypes as wt

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class _Offset(ctypes.Structure):
        _fields_ = [("Offset", wt.DWORD), ("OffsetHigh", wt.DWORD)]

    class _OffsetUnion(ctypes.Union):
        _fields_ = [("s", _Offset), ("Pointer", ctypes.c_void_p)]

    class _Overlapped(ctypes.Structure):
        _anonymous_ = ("u",)
        _fields_ = [
            ("Internal", ctypes.c_void_p),
            ("InternalHigh", ctypes.c_void_p),
            ("u", _OffsetUnion),
            ("hEvent", wt.HANDLE),
        ]

    k32.LockFileEx.argtypes = [wt.HANDLE, wt.DWORD, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.POINTER(_Overlapped)]
    k32.LockFileEx.restype = wt.BOOL
    k32.UnlockFileEx.argtypes = [wt.HANDLE, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.POINTER(_Overlapped)]
    k32.UnlockFileEx.restype = wt.BOOL
    return ctypes, k32, _Overlapped


_WIN_LOCK = _win_lock_helpers() if os.name == "nt" else None


@contextmanager
def _lock(stream, *, shared=False, path=None):
    info = os.fstat(stream.fileno())
    lock_path = Path(path) if path is not None else (
        Path(stream.name) if isinstance(getattr(stream, "name", None), (str, os.PathLike)) else None
    )
    link_ok = _safe_link_count(lock_path, info) if lock_path is not None else (info.st_nlink == 1)
    if not stat.S_ISREG(info.st_mode) or not link_ok:
        raise ValueError("lock requires a regular file without hardlink aliases")
    if os.name == "nt":
        import msvcrt
        ctypes_mod, k32, overlapped_cls = _WIN_LOCK
        handle = msvcrt.get_osfhandle(stream.fileno())
        flags = 0x1 if shared else 0x3  # LOCKFILE_FAIL_IMMEDIATELY [| LOCKFILE_EXCLUSIVE_LOCK]
        for attempt in range(100):
            ov = overlapped_cls()
            if k32.LockFileEx(handle, flags, 0, 1, 0, ctypes_mod.byref(ov)):
                break
            winerr = ctypes_mod.get_last_error()
            if winerr not in {32, 33}:
                raise ctypes_mod.WinError(winerr)
            if attempt == 99:
                raise TimeoutError("timed out acquiring file lock") from ctypes_mod.WinError(winerr)
            time.sleep(0.05)
        try:
            yield
        finally:
            ov_u = overlapped_cls()
            k32.UnlockFileEx(handle, 0, 1, 0, ctypes_mod.byref(ov_u))
    else:
        import fcntl
        lock_mode = (fcntl.LOCK_SH if shared else fcntl.LOCK_EX) | fcntl.LOCK_NB
        for attempt in range(100):
            try:
                fcntl.flock(stream, lock_mode)
                break
            except OSError as exc:
                if exc.errno not in {errno.EACCES, errno.EAGAIN}:
                    raise
                if attempt == 99:
                    raise TimeoutError("timed out acquiring file lock") from exc
                time.sleep(0.05)
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def atomic_write_bytes(root, path, data, *, expected=None):
    """Create exclusively or replace a known version under the caller's lock."""
    import tempfile
    path = str(path)
    dst = safe_path(root, path)
    checksum = digest(data)
    with tempfile.NamedTemporaryFile(dir=dst.parent, prefix=_publication_prefix(dst), suffix=".tmp", delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        stable_read(root, tmp.relative_to(Path(root).resolve()).as_posix(), checksum)
        if safe_path(root, path) != dst:
            raise ValueError("Target moved. Inspect it before retrying.")
        if expected is None:
            if os.name == "nt":
                atomic_replace_with_retry(tmp, dst, replace_fn=os.rename)
            else:
                os.link(tmp, dst)
                tmp.unlink()
        else:
            def replace_current(source, target):
                stable_read(root, path, expected)  # Recheck after each sharing violation.
                os.replace(source, target)
            atomic_replace_with_retry(tmp, dst, replace_fn=replace_current)
        if os.name == "posix":
            fd = os.open(dst.parent, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        return stable_read(root, path, checksum)[1]
    finally:
        tmp.unlink(missing_ok=True)


def run_python(root, *args, timeout=60):
    """Run a local Python entry point without shell lookup or inherited imports."""
    import sys
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "PYTHONWARNINGS")
           if k in os.environ}
    env.update(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run([sys.executable, "-B", *args], cwd=root, env=env,
                          stdin=subprocess.DEVNULL, timeout=timeout, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
