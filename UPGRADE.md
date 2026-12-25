# Upgrade and recover ArborGraft

ArborGraft makes **no silent network calls**. A local diagnosis never checks GitHub. A user or assistant must explicitly request an online check. Reminders are off by default.

[GitHub guide](docs/publishing/github-publishing-and-community.md) · [Tiếng Việt](docs/publishing/two-way-exchange-guide.vi.md)

## Choose the right installation

| Starting point | Safe route |
|---|---|
| A public v3 release ZIP with an intact `RELEASE_MANIFEST.json` | **A.** Preview a verified ZIP and apply only the approved changes in place. |
| A Git clone, worktree or maintenance source tree | **B.** Review Git separately. Never apply a ZIP over it. |
| Any 2.0.0 installation moving to v3, an older copy, an uncertain baseline or missing manifest | **C.** Open v3 alongside the existing installation. |

Before switching, stop other writers. Back up projects, private settings, custom skills and old local catalogs outside the installation. Compare file counts and SHA-256 digests and test restoring a representative item. Keep your local decisions even when a shared guide changes.

## C. First move from 2.0.0 to 3.0.0

The old launcher has no upgrade command. Keep the original installation intact, including unpublished changes. Use this route once even if your old version number appears current.

1. Get `arborgraft-v3.0.0-source.zip` and `SHA256SUMS.txt` from the [official release](https://github.com/minseane/arborgraft/releases/tag/v3.0.0). Avoid the generic GitHub source archives. Confirm the release and compare the SHA-256 of the ZIP with its published entry. On Windows use `Get-FileHash -Algorithm SHA256 arborgraft-v3.0.0-source.zip`. On macOS use `shasum -a 256` with the filename, or on Linux `sha256sum`.
2. Extract into a new sibling folder. In the directory containing `wb.py`, run `python -B wb.py --json diagnose` and `python -B wb.py --json verify --portable`. Review failures and skipped checks.
3. Try a **copy** of one representative project under `workspaces/` in the new installation. Read existing deliverables, `STATE.md` or `_project/state.md`, `PROJECT.json` and `state/lifecycle.json` when present. Check active projects with `python -B wb.py project list`. An archived project stays closed. Resolve incomplete history with the owner.
4. After the trial, copy only approved workspaces and selected settings from `config/user_preferences.local.json`, preserving both sides of any collision. Check the files before switching editors. Do not carry over the old engine, generated index, templates or managed guides. Custom guides and old catalogs remain available in the old folder for deliberate review.
5. If the comparison fails, return to the original folder. Keep any new outputs separate until you reconcile them.

### Update automation from 2.0.0 to 3.0.0

| Earlier call | Replacement |
|---|---|
| `route`, `search`, `load` | Read the [skill map](skills/SKILLS_MAP.md) and open the relevant guide and references. Direct reads do not verify a hash. Compare unexpected material with a trusted copy. |
| `build-registry`, `validate`, `verify-core` | `python -B wb.py --json verify --portable` checks distribution files and runs tests. Inspect `ran`, `failed`, `skipped` and `skipped_checks`. |
| `doctor` | `python -B wb.py --json diagnose` for local installation status. Inspect only the selected project in place of `--check-workspaces`. Use the authorized online preview below in place of `--check-update`. |
| `sync-capabilities`, `skills-sync` | Remove calls. Assess optional tools manually for permission, source and prerequisites. Never auto-enable a local catalog. |
| Custom project templates | Keep them as reference. `project create` now creates `STATE.md` and `deliverables/` directly. See [safe state updates](docs/architecture.md#update-state-safely). |

## A. In-place updates from a v3 ZIP installation

For an offline preview, place the official source ZIP and its matching `SHA256SUMS.txt` together, outside the installation. Verify their origin first. A checksum from an untrusted sender offers no assurance of origin. Substitute the actual filename and version in the example.

```sh
python -B wb.py --json upgrade --zip ../arborgraft-v3.0.0-source.zip --check-only
```

Alternatively, with permission to contact GitHub and download the release for inspection, run `python -B wb.py --json upgrade --latest --check-only`. Both previews leave the installation unchanged. Inspect the version, package digest (`pin`), file changes and removals. For the same release with the same bytes, expect no content change. Do not proceed on an unexpected difference.

**Only after approval**, repeat the same command replacing `--check-only` with `--pin HASH`. Substitute the exact digest from the preview. If the package changes, review it again. Both paths require `--allow-retire` for approved removals. Never add it solely to clear an error.

The updater compares the original release, current files and new release. A local edit or deletion can block the change even if the new release left that file alone. A new name colliding with an unowned file stops the update even when the bytes match. Preserve your changes, compare versions and use route C if you cannot establish a safe baseline. Private workspaces, preferences and local skills stay outside the update.

Replaced or retired files and the earlier manifest are backed up in `.arborgraft_backups/`. The target manifest is written last. Version and diagnosis run from the destination in fresh processes even when no file needs replacing. Check the outcome before reopening projects.

### If an update stops

Keep the backups and journal intact. Stop other writers. From a separate, verified clean installation, substitute the interrupted installation's directory for `../interrupted`.

```sh
python -B wb.py --json upgrade --recover ../interrupted
```

If the destination launcher is intact, `python -B wb.py --json upgrade --recover` there can also recover the pending transaction. If someone changed a file after interruption, keep both versions and resolve the difference before proceeding. Do not delete a lock or pending journal to force progress. Recheck diagnosis, the actual files and a representative project. Recovery can be retried.

### Optional seven-day reminder

For v3 ZIP installations only, with permission, set `"upgrade_reminder": true` in `config/user_preferences.local.json`, preserving other settings. `python -B wb.py --json upgrade --check-reminder --check-only` checks whether a reminder is due locally. When authorized to use the network and write the attempt time, run it without `--check-only`. A check can query release information at most once in seven days. A failed attempt is not evidence of an update. No package is installed. Set the preference to false to disable it.

## B. Git and maintenance trees

Review the current branch, commit, changes including untracked files and the intended revision. Agree separately on any Git operation. Preserve local work. Never auto-pull, switch branches, stash or reset as an update shortcut. After an authorized change, run diagnosis and portable verification on the actual revision and test a representative project copy.

## Historical transition from 1.5.2 to 2.0.0

These notes explain old installations and scripts. For v3 use route C above. Commands in this table refer only to their named versions.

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
