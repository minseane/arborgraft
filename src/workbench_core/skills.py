"""Validate the shipped map and its skill packs from one package snapshot."""
import re
from . import frontmatter

APPROVED_OSS_LICENSES = frozenset({"MIT", "Apache-2.0", "BSD"})
_DISALLOWED_LICENSES_RE = re.compile(
    r"(?i)CC[- ]?BY[- ]?(?:NC|SA)|CREATIVE\s+COMMONS[^\n]*NON[- ]?COMMERCIAL|\bNON[- ]?COMMERCIAL\b|"
    r"GNU\s+(?:AFFERO\s+|LESSER\s+)?GENERAL\s+PUBLIC\s+LICENSE|"
    r"\b(?:AGPL|GPL|LGPL|MPL|EUPL|CDDL|EPL|SSPL|OSL|CPAL)(?:v?\d(?:\.\d)?(?:-(?:only|or-later))?)?\b"
)


def _classify_license_text(text, label):
    header = text[:800]
    if re.search(r"(?im)^\s*GNU\s+AFFERO\s+GENERAL\s+PUBLIC\s+LICENSE\b[\s\r\n]*Version\s+3\b", header) and re.search(
        r"(?i)\bTERMS AND CONDITIONS\b", text
    ):
        raise ValueError(f"disallowed copyleft license (AGPL-3.0) in {label}; Public OSS requires MIT/Apache-2.0/BSD")
    if re.search(r"(?im)^\s*GNU\s+GENERAL\s+PUBLIC\s+LICENSE\b[\s\r\n]*Version\s+3\b", header) and re.search(
        r"(?i)\bTERMS AND CONDITIONS\b", text
    ):
        raise ValueError(f"disallowed copyleft license (GPL-3.0) in {label}; Public OSS requires MIT/Apache-2.0/BSD")
    if _DISALLOWED_LICENSES_RE.search(text):
        raise ValueError(f"disallowed or unsupported license terms in {label}")
    if re.search(r"(?im)^\s*Apache\s+License\b[\s\r\n]*(?:\bVersion\s+)?2\.0\b", header) and re.search(
        r"(?i)TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION", text
    ):
        return "Apache-2.0"
    if (
        re.search(r"(?im)^\s*MIT\s+License\b", header)
        and re.search(r"(?i)Permission\s+is\s+hereby\s+granted,\s+free\s+of\s+charge", text)
        and re.search(r"(?i)THE\s+SOFTWARE\s+IS\s+PROVIDED", text)
    ):
        return "MIT"
    if re.search(r"(?i)Redistribution\s+and\s+use\s+in\s+source\s+and\s+binary\s+forms", header) and re.search(
        r"(?i)THIS\s+SOFTWARE\s+IS\s+PROVIDED", text
    ):
        return "BSD"
    raise ValueError(f"missing approved OSS permissive license (MIT/Apache-2.0/BSD) in {label}")


def _validate_third_party_skill_license(skill_lic, upstream_spdx, label):
    """Ensure optional per-skill SKILL.md frontmatter license is compatible with upstream permissive SPDX."""
    if skill_lic is None:
        return
    if not isinstance(skill_lic, str):
        raise ValueError(f"invalid frontmatter license value in {label}: {skill_lic!r}")
    text = skill_lic.strip()
    if not text:
        return
    if _DISALLOWED_LICENSES_RE.search(text) or re.search(r"(?i)\b(?:proprietary|all\s+rights\s+reserved)\b", text):
        raise ValueError(f"disallowed skill frontmatter license {text!r} in {label}")
    if text in APPROVED_OSS_LICENSES:
        if text != upstream_spdx:
            raise ValueError(
                f"conflicting skill frontmatter license {text!r} in {label} (upstream pack is {upstream_spdx!r})"
            )
        return
    if re.search(r"(?i)\bLICENSE(?:\.(?:txt|md))?\b", text):
        return
    raise ValueError(
        f"unrecognized or unapproved skill frontmatter license {text!r} in {label} "
        f"(expected {upstream_spdx!r} or LICENSE file reference)"
    )



def verify_upstream_license(files, prefix):
    """Require one consistent permissive grant across the whole pack, including nested notices."""
    grants = set()
    main = False
    for name, raw in files.items():
        if not name.startswith(prefix + "/"):
            continue
        leaf = name.rsplit("/", 1)[1].upper()
        notice = leaf.startswith(("NOTICE", "THIRD-PARTY-NOTICE", "THIRD_PARTY_NOTICE"))
        if not notice and not leaf.startswith(("LICENSE", "COPYING")):
            continue
        text = raw.decode("utf-8-sig")
        if not text.strip() or _DISALLOWED_LICENSES_RE.search(text) or re.search(r"(?i)\bproprietary\b", text):
            raise ValueError("Invalid license notice in " + name)
        if not notice:
            grants.add(_classify_license_text(text, name))
            main |= name in [prefix + "/" + n for n in ("LICENSE", "LICENSE.txt", "LICENSE.md")]
    if not main or len(grants) != 1:
        raise ValueError("Restore the pack's original permissive license in " + prefix)
    return grants.pop()


def check(files):
    index = files["skills/SKILLS_MAP.md"]
    rows = re.findall(r"^([a-z0-9-]+)/([a-z0-9-]+) \| \S.+$", index.decode(), re.M)
    if not rows or len(index) >= 4000 or len({name for _, name in rows}) != len(rows):
        raise ValueError("SKILLS_MAP.md needs distinct skill IDs and must stay under 4 KB")
    expected = {("skills/" if pack == "core" else "skills/third-party/") +
                pack + "/" + name + "/SKILL.md" for pack, name in rows}
    actual = {n for n in files if n.startswith("skills/") and n.endswith("/SKILL.md")}
    if expected != actual:
        raise ValueError(f"Reconcile the skill map with {sorted(expected ^ actual)[:3]}")
    summary = files["THIRD_PARTY_LICENSES.md"].decode()
    licenses = {}
    for pack in {pack for pack, _ in rows} - {"core"}:
        prefix = "skills/third-party/" + pack
        spdx = licenses[pack] = verify_upstream_license(files, prefix)
        count = sum(p == pack for p, _ in rows)
        if not any(prefix + chr(96) in row and spdx in row and row.endswith(f"| {count} |")
                   for row in summary.splitlines()):
            raise ValueError("Correct the notice and count for " + prefix)
        if pack == "radarist-analytic-skills" and prefix + "/THIRD-PARTY-NOTICES.md" not in files:
            raise ValueError("Restore third-party notices for " + prefix)
    for key in sorted(expected):
        raw = files[key]
        meta = frontmatter.parse(raw)
        if (any(not i.startswith("missing:") for i in meta["issues"]) or meta["name"] != key.split("/")[-2]
                or not meta["description"] or not raw.split(b"---", 2)[-1].strip()
                or re.search(rb"(?i)\bmcp:", raw.split(b"---", 2)[1])):
            raise ValueError("Check metadata, dependencies and instructions in " + key)
        # Skill prose also refers to bundled assets as inline code or plain paths.
        for line in raw.decode().splitlines():
            if key.endswith("/skill-creator/SKILL.md") and ("**Example" in line or "would be helpful to store" in line):
                continue
            for ref in re.findall(r"\b(?:scripts|references?|templates|agents)/[\w.\-/]+\.(?:py|md|sh|ts|json|yaml|csv|xml|jsonl|txt)\b", line):
                if key.rsplit("/", 1)[0] + "/" + ref not in files:
                    raise ValueError(f"{key}: restore {ref}")
        pack = key.split("/")[-3]
        _validate_third_party_skill_license(meta["license"], licenses.get(pack, "MIT"), key)
