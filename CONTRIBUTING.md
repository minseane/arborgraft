# Contributing to ArborGraft

Thanks for helping improve **ArborGraft**! Keep changes focused, practical, verified, and zero-dependency. See the full maintainer/community workflow in [docs/publishing/github-publishing-and-community.md](docs/publishing/github-publishing-and-community.md) ([Hướng dẫn Tiếng Việt](docs/publishing/two-way-exchange-guide.vi.md)).

## Contribution Rules

1. **Zero external dependencies:** `src/workbench_core/` and `wb.py` must run strictly on the Python 3.11–3.15 standard library (`dependencies = []`).
2. **Permissive MIT-compatible licenses & `0` mandatory MCP deps only:** Any vendored code or third-party skill pack must carry an explicit permissive `LICENSE` / `LICENSE.txt` (`MIT`, `Apache-2.0`, or `BSD` — `AGPL-3.0`, `GPL-3.0`, `CC-BY-NC`, and unlicensed repos are strictly rejected) and declare zero mandatory `mcp:*` dependencies (**Zero-Orphan MCP-Skill Rule**).
3. **No personal paths, secrets, or internal telemetry:** Never commit `*.local.json`, personal workspaces, home paths, tokens, or internal sprint telemetry inside `README.md` / `docs/readme.vi.md`.
4. **Tests & Dual-Audience Doc-Sync:** Include deterministic `unittest` coverage for behavior changes, keep CLI docs/guides in sync (`README.md`, `docs/readme.vi.md`, `docs/user-guide*.md`). Run focused tests on your branch, for example `python -B -m unittest discover -s tests -p test_direct_path.py`. A modified tree will differ from its release manifest. Report that difference. After reviewing changes and exporting the final tree, maintainers run
   ```bash
   python -B wb.py --json verify --portable
   ```
5. Update [the map](skills/SKILLS_MAP.md), references, modification notices and licenses alongside any bundled guide. Check the full change, including companion files and translations. Regenerate the public manifest from the final export before distribution.
6. Log proven recurring patterns cleanly (`CSE` `Issue -> Lesson -> PR`) via `.github/ISSUE_TEMPLATE/` and `.github/pull_request_template.md`.
