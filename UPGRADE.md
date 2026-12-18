# Upgrade & Two-Way Sync Guide (`main -> Users`)

**ArborGraft** *(formerly `APWU`)* has no hidden background auto-updater and makes **zero silent network calls**. When you want to check for a newer release or upgrade cleanly (including from `APWU v1.4.x` to `ArborGraft v1.5.0`) without losing projects or local settings, use either path below (see also [GitHub Playbook](docs/publishing/github-publishing-and-community.md) · [Tiếng Việt](docs/publishing/two-way-exchange-guide.vi.md)).

## 1. Check for a New Version (Terminal or AI Chat)

Run read-only update detection (or ask your AI assistant *"Check for ArborGraft updates"*):
```bash
python -B wb.py --json doctor --check-update
```
- Reads local version + upstream repo from `pyproject.toml` and checks GitHub's latest release API read-only (`0` local edits, `"auto_applied": false`), seamlessly handling same-owner GitHub repository renames (`minseane/agentic-project-workbench-unified` <-> `minseane/arborgraft`).
- Automatically detects whether your folder is a **`git_clone`** or a **`zip_extract`** and outputs exact safe upgrade steps (`UPDATE_AVAILABLE`, `UP_TO_DATE`, `OFFLINE_OR_UNREACHABLE`, `NOT_CONFIGURED` if local `pyproject.toml` lacks valid version/GitHub repo metadata, or `NO_RELEASE_PUBLISHED` if GitHub returns HTTP 404).

## 2. Keep local work safe

Back up workspaces, local configuration and skills/local_catalog outside the installation.
Compare counts and content hashes before switching. Install into a new directory.
For Git, use a clean clone and check the intended revision. For a ZIP, verify the published SHA-256 before extraction.
Review local changes separately. Do not copy private settings or workspaces into a distribution.

## 3. Migration from 1.5.2 to 2.0.0

Keep your original installation intact. In a fresh 2.0.0 installation, try a copy of a representative project and update any automation you rely on before switching.

| In 1.5.2 | In 2.0.0 |
|---|---|
| `/apwu-new` | Use plain language or `/arborgraft-new` where supported. |
| `project create` with owner, integrator, objective, name and preset flags | Use `python -B wb.py project create stock-check --type software-tool` with an unused name. Give the assistant the objective and constraints in plain language. |
| Custom `templates/*/PROJECT.json` files | Start from the new template for that project type. Keep `schema_version` at 2, `directories` as `["deliverables"]` and the sole file `STATE.md` with its `{{project_id}}` placeholder. Changing the number alone will fail. |
| Existing project manifests, registers and `_project/state.md` | Leave them intact. Check the latest output against the old notes. Only new templates require version 2. |
| `project ready`, `lock-plan`, `set-status`, `reopen`, task, ledger and checkpoint commands | Remove those calls. For substantial changes, review the plan separately. Keep current decisions in project notes and final work in `deliverables/`. A project with an `ARCHIVED.md` marker stays out of the active list. |
| `search` scripts expecting a selected skill | Read `candidates` when status is `MATCHES`. Both `primary` and `plan` are null. For selection use `route`, which retains `--support`. Check the status even when the command exits successfully. |
| `evolution-*`, `skill-ablation`, `pack-context`, `ingest-return`, `workflow` and `verify` | Retire these calls from automation. Check the actual deliverable and test the relevant workflow. Use `verify-core --portable` to check the workbench installation itself. |

The untagged 1.5.3 checkpoint also had local experiments such as `context-budget` and `tool-check`. They were absent from the 1.5.2 release.

## 4. Resume deliberately

Open the old workspace read-only and compare the latest output with STATE.md or the legacy _project/state.md.
Older files remain useful evidence. No automatic conversion or reactivation takes place.
Check active projects with `python -B wb.py project list`. Archived folders stay on disk.
Keep local overrides private and compare changed presets before borrowing new advice.
Run `python -B wb.py --json verify-core --portable` at the new root, then test a copy of a representative project.
Keep the old installation until the copy works. Restore it if the comparison fails.
