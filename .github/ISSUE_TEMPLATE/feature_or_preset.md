---
name: Preset, Skill, or Workflow Proposal
about: Propose a new preset, audited OSS skill pack, IDE projection, or workflow refinement
title: "[Proposal]: "
labels: enhancement
---

## Target Surface
- [ ] Project guide (`presets/*.md`)
- [ ] Audited Permissive OSS Skill Pack (`MIT` / `Apache-2.0` / `BSD` with explicit `LICENSE`, `0` mandatory `mcp:*` deps)
- [ ] Host integration tested in a real session
- [ ] Documentation / Localization (`docs/`, `README`)

## Real Observed Pain & Benefit
Describe the concrete workflow pain (observed across >= 2 project uses if proposing a general preset/rule change) and why it stays lean without adding runtime dependencies.

## Upstream Compatibility Check
- Zero third-party dependencies in `src/workbench_core/`?
- Verified OSS license?
- Target CLI / Preset documentation synced?
- For a bundled guide, what result should lead someone to it via `skills/SKILLS_MAP.md`? Give a nearby task that should use a different guide.
