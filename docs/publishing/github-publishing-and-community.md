# GitHub Publishing, Releases & Two-Way Exchange Playbook

> Practical maintainer and contributor workflow for **ArborGraft** projects shipped on GitHub — covering repo settings, Human-First presentation, SemVer ZIP releases, and **bidirectional `main <-> Users` synchronization**.

---

## 1. Repository Settings & Front-Page Setup

Before announcing a public repository or cutting a release:
1. **About & Topics (`Tags`):** Set a concise user-facing description (< 200 chars), homepage/docs URL if applicable, and **8–15 accurate lowercase Topics** covering architecture, language, AI tools, QA, and license (e.g., `ai-agents`, `agentic-workflow`, `python`, `zero-dependencies`, `qa-automation`, `claude-code`, `codex`, `cursor`, `mit`).
2. **Governance & Community Files:** Keep root `LICENSE`, `THIRD_PARTY_LICENSES.md`, `SECURITY.md`, `CONTRIBUTING.md`, `UPGRADE.md`, and `.github/ISSUE_TEMPLATE/` current.
3. **Human-First README Discipline (3-Surface Rule):**
   - Root `README.md` (and optional `docs/readme.vi.md`) speaks strictly to **GitHub visitors**: core pain solved, practical examples, `< 60s` Quick Start, presets, CLI summary, two-way upgrade/contribute paths, and FAQ.
   - **Zero internal sprint telemetry** (`Cycle`, `Wave`, internal Q/R tags, raw handoff/QA paths) belongs in `README.md`; detailed operational mechanics live in `docs/`.
4. **Front-Page Visual Craft & First-Impression Standard (3-Second Rule):**
   - **3-Second Above-the-Fold Clarity:** Every GitHub repo front page must communicate *what it solves*, *how it works visually*, and *engineering polish* within 3 seconds without scrolling or zooming (clean centered header, restrained badges, high-contrast hero visual, and concrete terminal/UI proof — never a wall of text).
   - **Bespoke 0-Bloat Hero Visuals & Light/Dark Parity:** Prefer lightweight pure-XML `.svg` architecture diagrams (`0` embedded bitmaps, `0` external fonts, safe system font stacks, semantic color coding, spacious layout readable at GitHub's `~880px` column width) — or crisp real UI screenshots/GIFs for GUI apps — over wide horizontal `mermaid` diagrams that GitHub shrinks and covers with pan/zoom buttons. Always support both GitHub Light & Dark themes via `<picture>` (`prefers-color-scheme: dark/light`) paired with internal SVG `@media (prefers-color-scheme: dark)`.
   - **Scannable Rhythm & Restraint:** Use generous whitespace, scannable comparison tables, concrete `Before -> After` or real workspace/output showcases, consistent visual hierarchy, and restrained iconography.
   - **Mandatory Live-Width Visual Verification:** Never ship hero SVGs or screenshots blind from code — render at GitHub reading width (`~880px`) on BOTH Light (`#FFFFFF`) and Dark (`#0D1117`) backgrounds and visually inspect for text overflow, clipped diacritics (`EN`/`VI`/i18n), overlapping labels, and contrast before pushing or tagging.
5. **Clean Branch & Ignore Rules:** Protect `main`, honor configured checks before merge, and ensure local workspaces (`workspaces/`) and machine overrides (`config/*.local.json`, `skills/local_catalog/`) stay git-ignored.

---

## 2. Releases, SemVer Tags, Clean ZIPs & SHA-256

Use a patch for compatible fixes, a minor version for compatible new capability and a major version for a breaking contract such as removed CLI commands. Group related edits into a tested release. Preserve earlier changelog entries.

1. Check the approved public commit. Confirm `pyproject.toml`, `CHANGELOG.md` and `RELEASE_MANIFEST.json` agree. Compare the actual exported files with the intended contents, including the EN and VI guides. Run `python -B wb.py --json verify --portable`. Review skipped checks, unresolved risks and the independent review.
2. Obtain explicit authority for the exact commit and release. Push only the approved revision and its single `vX.Y.Z` tag. Confirm that the tag resolves to that commit. The tag push triggers **one publisher**, `.github/workflows/release.yml`. The owner may authorize immediate publication while platform CI runs in the background. Report pending jobs honestly without polling.
3. The workflow checks version agreement, verifies the source, packages `arborgraft-vX.Y.Z-source.zip` with `SHA256SUMS.txt`, scans the archive and exercises `--version` and `diagnose` on a clean extraction. Exclude Git data, workspaces, settings, temporary files and private evidence. Compare existing assets and stop if the tag already has a release. Never replace a published asset.
4. Compare the published bytes with the intended release. On Windows use `Get-FileHash -Algorithm SHA256` with the filename. Explain what changed, practical limitations and the upgrade route. A manual fallback requires a confirmed Actions outage and separate authorization. Ensure no queued publisher can race the fallback and repeat the same checks.

## 3. Exchange improvements with users

### 3.1 Updating safely

Use [the upgrade guide](../../UPGRADE.md). From v2, test a representative project copy in a separate v3 installation. A v3 release ZIP can preview the next update with `python -B wb.py --json upgrade --latest --check-only` when authorized to download it. Use the official ZIP and matching checksum offline if preferred. No automatic updates or silent network calls. Git changes require a separate decision. Compare shared guidance with decisions still in force in each project.

### 3.2 Upstream: Users -> Maintainer (`CSE` -> Issues / PRs)
1. Capture a real example and its practical consequence. Keep private material out of public issues.
2. **Two-Way Community Intake:** Use `.github/ISSUE_TEMPLATE/` (`bug_report.md`, `feature_or_preset.md`) and `.github/pull_request_template.md` with exact reproduction steps, anonymized logs, and `python -B wb.py --json diagnose` output (never include secrets or personal home paths).
3. **PR Acceptance Bar:**
   - Pure Python `3.11–3.15` standard library (`dependencies = []`) for engine changes.
   - `>= 1` concrete regression test on the branch. After re-export, require a clean `python -B wb.py --json verify --portable` pass.
   - Any vendored skills carry verified permissive compatible licenses (`MIT`, `Apache-2.0`, or `BSD`) with `0` mandatory `mcp:*` dependencies (**Zero-Orphan MCP-Skill Rule**), listed in `skills/SKILLS_MAP.md`.

---

## 4. Dual-Track Repository Boundary (Maintainer Internal vs Public OSS)

- Maintain **one clean outward direction** from a private maintainer workspace to the Public OSS repository using an allowlisted exporter (`0` private project data, no private settings, local catalogs or internal routing policies).
- Promote community PRs or field lessons back upstream **selectively** only when generally reusable (`>= 2` project families, zero bloat, verified tests). For Vietnamese instructions, see [two-way-exchange-guide.vi.md](two-way-exchange-guide.vi.md).
