"""Small host-specific entry points, rendered from the shared onboarding guide."""
from .paths import atomic_write_bytes, digest, stable_read, safe_path

SOURCE = "docs/new-onboarding.md"
AGENT = ".agents/skills/arborgraft-new/SKILL.md"
COMMAND = ".opencode/commands/arborgraft-new.md"


def render(source):
    marker = "# GENERATED FROM " + SOURCE + " sha256=" + digest(source)
    description = "description: Start an ArborGraft project or safely adopt existing work.\n---\n"
    body = description + marker + """

Follow AGENTS.md and read docs/new-onboarding.md before starting.
Answer questions and examples in chat. Choose the preset by the requested result.
Complete small authorized offline work in one pass and verify the output.
For existing or high-impact work, inspect first and group consequential choices.
Preserve originals. Require permission for risky actions and external transfers.
"""
    return {AGENT: ("---\nname: arborgraft-new\nlicense: MIT\n" + body).encode(),
            COMMAND: ("---\n" + body).encode(), "CLAUDE.md": b"@AGENTS.md\n"}


def sync(root, *, previous=None):
    """Maintenance only. A trusted prior rendering is required to replace any existing bridge."""
    old = render(previous) if previous is not None else {}
    updates = []
    for key, data in render(stable_read(root, SOURCE)[0]).items():
        try:
            current, base = stable_read(root, key)
        except FileNotFoundError:
            base = None
        else:
            if current == data:
                continue
            if current != old.get(key):
                raise ValueError("Preserve local edits. Review " + key)
        updates.append((key, data, base))
    for key, data, base in updates:
        safe_path(root, key).parent.mkdir(parents=True, exist_ok=True)
        atomic_write_bytes(root, key, data, expected=base)
