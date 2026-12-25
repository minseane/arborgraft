# Research the destination before designing the delivery

Check deployment early. The target dictates permissions, packaging, security headers, store policies, telemetry boundaries and upgrade paths.

## 1. Start with the target

1. Identify where the result will run and who may publish it. Show a sample in chat when that is all the user requests.
2. Verify **current official requirements** from primary documentation at build time (store policies, web host limits, or CLI flags change regularly — never rely on stale memory).
3. Keep essential constraints in `STATE.md`. Include credential boundaries, verification steps and recovery where applicable.

---

## 2. Design and verify for the actual platform

| Target Surface | Research and design | Verification and maintenance |
|---|---|---|
| **GitHub OSS Repo & Releases** | License compatibility (permissive `MIT`/`Apache-2.0`/`BSD` for `MIT` starters + clear Output Ownership), repo metadata (About, topics, `SECURITY.md`, `CONTRIBUTING.md`, Issue/PR templates), Human-First EN/VI README split (`README` vs `docs/`), 3-Second Front-Page Visual Craft (Light/Dark hero assets), git-ignored local user dirs | Tagged SemVer releases, live-width Light/Dark visual inspection, clean reproducible source ZIP + `SHA256SUMS.txt`, clean-env CI, **two-way `main <-> Users` exchange** ([GitHub Playbook](github-publishing-and-community.md)) |
| **Web App / SaaS** | Hosting model (static/edge vs container/DB), DNS/TLS/CORS/CSP headers, OAuth/session boundaries, PII & secret management, accessibility (`WCAG`) & Core Web Vitals (`LCP`), staging vs prod parity | Automated E2E + smoke tests against staging URL, cookie/auth header diagnostics, error/latency monitoring, zero-downtime DB migration & rollback plan |
| **Mobile App Stores (`Google Play` / `App Store`)** | Bundle format (`AAB`/`IPA`), app signing keys kept outside git, store privacy/data-safety disclosures, minimum SDK/OS targets, permission justification, offline/low-end device behavior | Internal/closed testing tracks before production rollout, crash-free rate tracking, store review rejection playbooks, phased rollout % (hotfix turnaround) |
| **Desktop & CLI Distribution (`PyPI` / `npm` / Installers)** | Target OS matrix (`Windows`, `macOS`, `Linux`), runtime/dependency isolation, code-signing/notarization expectations, CLI `--help` / exit codes / config migration guarantees | Cross-platform clean-env tests (`windows-latest`, `ubuntu-latest`, `macos-latest`), checksummed archives/wheels, clear `UPGRADE.md` breaking-change notes |
| **Scientific / Technical Reports** | Target journal/institution rubric, citation & data-availability rules, figure resolution/accessibility, reproducible seed/environment capture | Source-anchored claim audit (`claim_audit.csv`), bibliography/link verification, errata tracking & versioned data/code supplements after release |
| **Internal Enterprise / Private Ops** | Network/proxy/air-gapped constraints, SSO/RBAC boundaries, internal data-egress prohibitions, audit logging & Windows NTFS ACL / Linux permissions | Offline clean-room acceptance checks, operator runbook, backup/restore drill, post-incident review without leaking confidential data |

---

## 3. Post-launch support and community feedback

Shipping `v1.0` is **not** the end of maintenance:
1. Keep a deterministic bug-triage & reproduction path ready (Issue templates, sanitized debug info, failing test first).
2. Protect user state on upgrades so fixes never overwrite local configurations, workspaces, or production data.
3. Turn recurring failures into regression tests and update the affected guides. Keep project-specific lessons local.
4. For Vietnamese teams working on GitHub, see [two-way-exchange-guide.vi.md](two-way-exchange-guide.vi.md).
