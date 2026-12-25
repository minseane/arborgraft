"""Scan the distribution only. Project research requires an explicit, separate request."""
import ast
import posixpath
from pathlib import Path
import re
from urllib.parse import unquote

from . import bridges, layout, skills, upgrade
from .paths import read_json, safe_path, stable_read, strict_json_loads

_SECRET_LEAK_RE = re.compile(
    r"gh[pousr]_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
    "\x2d----BEGIN [A-Z ]*PRIVATE KEY\x2d----|"
    r"(?i:(?:api[_-]?key|secret[_-]?key|access[_-]?token)\s*[:=]\s*[\"'][A-Za-z0-9_\-]{12,}[\"'])"
)
_MASKED_SECRET_PLACEHOLDER_RE = re.compile(r"^(?:[a-z]{1,8}-){0,2}[xX]{4,}$")
_QUOTED_SECRET_VALUE_RE = re.compile(r"[:=]\s*[\"']([^\"']+)[\"']\Z")
_HOME_PATH_RE = re.compile(
    r"(?:[A-Za-z]:[/\\]Users[/\\][^/\\\s\"'`<>]+|/(?:Users|home)/[^/\s\"'`<>]+)"
)

def compile_domain_terms_re(terms):
    """Compile escaped domain terms using edge-aware non-word boundaries (supports 'c++', '.internal', etc.)."""
    parts = []
    for raw in terms:
        if not isinstance(raw, str):
            continue
        term = raw.strip()
        if not term:
            continue
        body = r"\s+".join(re.escape(seg) for seg in term.split())
        prefix = r"(?<!\w)" if (term[0].isalnum() or term[0] == "_") else ""
        suffix = r"(?!\w)" if (term[-1].isalnum() or term[-1] == "_") else ""
        parts.append(f"{prefix}{body}{suffix}")
    return re.compile(r"(?i)(?:" + "|".join(parts) + r")") if parts else None


def compile_oss_private_re(terms):
    """Compile escaped OSS private terms as case-insensitive substring matches."""
    parts = [re.escape(t.strip()) for t in terms if isinstance(t, str) and t.strip()]
    return re.compile(r"(?i)(?:" + "|".join(parts) + r")") if parts else None


_LEAK_RULE_KEYS = ("domain_terms", "oss_private_terms", "protected_branches")


def _validate_leak_rules_object(data, label, *, require_all_keys=False):
    if not isinstance(data, dict):
        raise ValueError(f"{label} must be a JSON object")
    if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError(f"{label} must have integer schema_version 1")
    for key in _LEAK_RULE_KEYS:
        if require_all_keys and key not in data:
            raise ValueError(f"{label} missing required key: {key}")
        val = data.get(key, [])
        if not isinstance(val, list) or not all(isinstance(x, str) and x.strip() for x in val):
            raise ValueError(f"{label} {key} must be a list of non-empty strings")
    return data



def _real_home_path_hits(text):
    hits = []
    for match in _HOME_PATH_RE.findall(text):
        seg = re.split(r"[/\\]", match)[-1].rstrip(",;:)")
        if seg == "..." or seg.startswith(("<", "$", "%")):
            continue
        hits.append(match)
    return hits


def _has_secret_leak(text):
    for match in _SECRET_LEAK_RE.finditer(text):
        raw = match.group(0)
        if "=" in raw or ":" in raw:
            val_match = _QUOTED_SECRET_VALUE_RE.search(raw)
            if val_match:
                val = val_match.group(1)
                if _MASKED_SECRET_PLACEHOLDER_RE.fullmatch(val) and not _SECRET_LEAK_RE.search(val):
                    continue
        return True
    return False



def private_rules(root):
    data = read_json(root, "config/private_leak_rules.json")
    _validate_leak_rules_object(data, "private leak rules", require_all_keys=True)
    patterns = compile_domain_terms_re(data["domain_terms"]), compile_oss_private_re(data["oss_private_terms"])
    if not all(patterns):
        raise ValueError("Restore both private leak rule lists before exporting.")
    return patterns


def sensitive(text, patterns=()):
    if _real_home_path_hits(text) or _has_secret_leak(text) or any(p.search(text) for p in patterns):
        return True
    for hit in re.finditer(r"""(?i)["']?(?:api[_-]?key|private[_-]?key|secret[_-]?key|access[_-]?token|token|password)["']?\s*[:=]\s*["']?([a-z0-9+/_=-]{12,})""", text):
        if hit[1] not in {"PropertyMock", "your_api_key_here", "your_api_key"} and not _MASKED_SECRET_PLACEHOLDER_RE.fullmatch(hit[1]):
            return True
    return False


def snapshot(root):
    """Never descend into a project, a local catalog, or a historical tree."""
    fixed = upgrade.ROOT_FILES | {upgrade.MANIFEST, "tools/export_public.py"}
    files = {}
    for name in sorted(fixed):
        if safe_path(root, name).is_file():
            files[name] = stable_read(root, name)[0]
    if layout.is_core(root):
        files["OPTIONAL_SKILLS.md"] = stable_read(root, "OPTIONAL_SKILLS.md")[0]
    pending = [n.rstrip("/") for n in upgrade.PREFIXES]
    while pending:
        name = pending.pop()
        path = safe_path(root, name)
        if path.is_dir():
            pending.extend(name + "/" + child.name for child in path.iterdir()
                           if child.name not in {"__pycache__", "desktop.ini", ".DS_Store"})
        elif path.exists():
            files[name] = stable_read(root, name)[0]
    return files


def broken_links(name, text, files, core):
    # Ignore sample code and external URLs. Resolve relative targets inside the package.
    clean = re.sub(r"(?ms)^ *\x60{3}.*?^ *\x60{3}.*?$|\x60[^\n\x60]*\x60", "", text)
    for match in re.finditer(r"\[[^\]\n]*\]\(([^)\n]+)\)", clean):
        link = unquote(match[1].split("#")[0].strip().split(' "')[0].strip("<>"))
        if not link or re.match(r"^(?:https?://|mailto:)", link):
            continue
        target = posixpath.normpath(posixpath.join(posixpath.dirname(name), link))
        if core and target in {"00_GOVERNANCE/INDEX.md",
                              "00_GOVERNANCE/CEO_DECISION_USER_DOCUMENTATION_NO_LOSS_2026-12-16.md"}:
            continue
        if target not in files and not any(f.startswith(target + "/") for f in files):
            yield f"{name}: repair the link to {target}"


def check_public(files, *, core=False, patterns=()):
    errors = []
    required = {"AGENTS.md", "README.md", "pyproject.toml", "wb.py", "config/.gitkeep", "LICENSE",
                "presets/INDEX.md", "docs/qa-funnel.md", "tests/test_direct_path.py"}
    for key in sorted(required - files.keys()):
        errors.append("Restore " + key)
    try:
        upgrade._names(set(files) - {upgrade.MANIFEST} - ({"tools/export_public.py", "OPTIONAL_SKILLS.md"} if core else set()))
        skills.check(files)
        for key, expected in bridges.render(files[bridges.SOURCE]).items():
            if files.get(key) != expected:
                errors.append(key + ": compare the full bridge with the onboarding guide")
    except (ValueError, KeyError) as exc:
        errors.append("Restore package sources. " + str(exc))
    for index, (key, raw) in enumerate(files.items()):
        if sensitive(key, patterns):
            errors.append(f"Entry {index}: redact the filename")
            continue
        if key.endswith((".png", ".pdf")):
            if sensitive(raw.decode("latin-1"), patterns):
                errors.append(key + ": inspect embedded strings before sharing")
            if not raw.startswith(b"%PDF-" if key.endswith(".pdf") else b"\x89PNG\r\n\x1a\n"):
                errors.append(f"{key}: restore the original binary")
            continue
        try:
            text = raw.decode("utf-8-sig")
            if key.endswith(".json"):
                from json import dumps
                text += "\n" + dumps(strict_json_loads(text), ensure_ascii=False)
            if "\0" in text or sensitive(text, patterns):
                errors.append(key + ": redact sensitive content or remove binary data")
            if key.endswith(".md"):
                errors.extend(broken_links(key, text, files, core))
            if key.endswith(".py"):
                tree = ast.parse(text, key, feature_version=(3, 11))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Attribute) and node.attr in {"is_junction", "utcnow"}:
                        errors.append(f"{key}:{node.lineno}: use the portable path or UTC helper")
        except (ValueError, SyntaxError, RecursionError) as exc:
            errors.append(f"{key}: check UTF-8, JSON or Python 3.11 syntax ({type(exc).__name__})")
    return errors


def lint(root, research=None, archive=None):
    if research is not None:
        return scan_research(root, research)
    core = layout.is_core(root)
    patterns = private_rules(root) if core else ()
    if archive:
        path = Path(archive).absolute()
        data = stable_read(path.parent, path.name, max_bytes=64 * 1024 * 1024)[0]
        return check_public(upgrade.unpack(data), patterns=patterns)
    files = snapshot(root)
    if not core:
        upgrade.validate_manifest(files)
    return check_public(files, core=core, patterns=patterns)


def scan_research(root, project_id):
    """Inspect only the requested project. Never echo matches or private paths."""
    from .projects import project_prefix, archived
    findings = []
    try:
        prefix = project_prefix(root, project_id)
        if archived(root, prefix):
            return ["Inactive project"]
        patterns = private_rules(root) if layout.is_core(root) else ()
        pending = [prefix + "/research"]
        while pending:
            name = pending.pop()
            path = safe_path(root, name)
            if sensitive(name, patterns):
                findings.append("Redact sensitive name before sharing")
            if path.is_dir():
                pending.extend(name + "/" + child.name for child in path.iterdir())
            else:
                text = stable_read(root, name, max_bytes=8 * 1024 * 1024)[0].decode("utf-8-sig")
                if name.endswith(".json"):
                    text += str(strict_json_loads(text))
                if "\0" in text or sensitive(text, patterns):
                    findings.append("Redact sensitive or binary content before sharing")
    except (OSError, ValueError, RecursionError):
        findings.append("Research scan incomplete. Check the project, file type and access.")
    return findings
