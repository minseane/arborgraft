---
name: release-hygiene
description: Check a local ArborGraft candidate before an approved public release.
license: MIT
---

# Check a public candidate

- Identify the revision and intended audience. Describe breaking CLI or workspace changes and a reversible migration before assigning a version. Review the change log and both language guides.
- Inspect the exact files to be distributed. Exclude private paths, workspaces, secrets, local preferences, credentials and machine-specific defaults. Verify the licenses and attribution of all included skills against `THIRD_PARTY_LICENSES.md`.
- Match every entry in `skills/SKILLS_MAP.md` to its skill and check references, tools and licenses. Regenerate the release manifest after the last edit. Confirm the tag, project version, change log and manifest agree.
- Run `python -B wb.py --json verify --portable` in the candidate. Inspect skipped checks. Scan the actual ZIP, extract it in a clean location and try the published quick start. Compare the archive digest with the checksum file.
- Get explicit approval for the revision, push, tag and publication. The tag workflow alone publishes. If immediate release is authorized, report the CI matrix as pending while it runs in the background. Never replace an existing release. Verify the published files before sharing.
