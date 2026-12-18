---
name: release-hygiene
description: Check a local ArborGraft candidate before an approved public release.
license: MIT
---

# Check a public candidate

- Identify the revision and intended audience. Describe breaking CLI or workspace changes and a reversible migration before assigning a version. Review the change log and both language guides.
- Inspect the exact files to be distributed. Exclude private paths, workspaces, secrets, local preferences, credentials and machine-specific defaults. Verify the licenses and attribution of all included skills against `THIRD_PARTY_LICENSES.md`.
- Check that bundled skills have no mandatory MCP dependencies. When skill content changes, refresh the public index and compact catalog from the distributed files. Verify the digests again in the candidate.
- In the destination directory run `python -B wb.py verify-core --portable`. Try the published quick start on a clean copy. Record any untested platforms.
- Get explicit authorization before pushing, tagging or publishing. Require green GitHub Actions for the exact release revision. Check the archive contents and SHA-256 before sharing.
