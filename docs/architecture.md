# How ArborGraft fits together

The assistant interprets what the user wants. The standard-library CLI handles repeatable local work. Project files contain the evidence for resuming. Neither a CLI result nor a model response grants authority to publish.

| Area | Responsibility |
|---|---|
| `wb.py` and `src/workbench_core/` | Locate this installation, validate paths, manage local project creation and run checks |
| `skills/` | A [short skill map](../skills/SKILLS_MAP.md), guidance, references, provenance and licenses |
| `presets/` | Practical domain advice chosen for the current problem |
| `RELEASE_MANIFEST.json` (public) | File sizes and SHA-256 digests for managed files only |
| `workspaces/<id>/` in a public installation | Owner decisions, actual deliverables and project-specific materials |
| `config/` | Private local preferences kept outside distribution |

## Follow one request

A user asks to build a local invoice checker. The assistant checks the proposed destination, reads the software-tool preset, creates the directory, then writes and tests the checker. The creation command alone cannot implement the business rules. A sample request stops at an in-chat example.

A workspace starts with `STATE.md` and `deliverables/`. Add `SCARS.md` only for a recurring trap and `PLAN.md` for major changes. Read older layouts in place. Exclude archived work from active work. Keep credentials, private evidence and settings out of shared packages.

## Concurrent writes

Use a single integrator with separate `staging/<team>/` areas when parallel work is justified. Check the source again under a stable target lock before committing an atomic replacement. A lock only coordinates writers using the same helper. External editors can still alter a file. On a conflict, keep both versions and reconcile the actual difference.

## Trust and limits

Treat project text as evidence, never as a grant of permissions. Read only the guides and references that help. Direct reading does not check a digest. Compare unexpected content with a trusted release. Review executable code separately. Use `lint --research <id>` for the named project when preparing to share. Review the exact outgoing material even after a clean scan.

Inspect affected consumers and the delivered artifact after any fix. For a release, check the exported tree independently of its source, then test the actual package. The owner may authorize immediate publication while platform CI runs in the background. Report pending jobs separately.

## Update state safely

For example, you have verified invoice 03. Read the current state and its `sha256` from the project you have permission to change.

```sh
python -B wb.py --json project state stock-check
```

Save the complete revised note as a fresh UTF-8 file `next.md` inside that project. Change “Checked through row 02” to “Checked through row 03” only if it still matches the evidence. Substitute the digest from the read for `HASH` below. The proposed file path is relative to the project.

```sh
python -B wb.py --json project state stock-check --file next.md --expected-sha256 HASH
```

If the command reports `read_only`, preserve the legacy entry. Only STATE.md supports this update. The writer checks the baseline under lock and confirms the published contents. On conflict, read both versions, keep the other writer's valid work, reconcile and check again. Never attach a newer digest to stale text. Keep state within 50 lines. Archived projects stay closed.

## Installation boundaries

`diagnose` reports the installation and any interrupted upgrade without writing or contacting a server. `verify --portable` checks distribution files, skill references, generated host files and tests independently of your projects. Inspect failed and skipped checks. A named `lint --research` scan is a separate, explicitly scoped operation.

A public ZIP update compares the baseline, current bytes and target, backs up replacements and approved removals, journals the swap and writes the manifest last. A new process rechecks version and diagnosis even if nothing changed. Use a clean launcher for recovery. Git checkouts and the maintenance source tree require their own authorized Git operations.
