# Security Policy

## Reporting a Vulnerability

If you discover a path-traversal issue, symlink escape, secret leak, or unsafe command invocation bug in **ArborGraft** (`workbench_core`), please report it privately via GitHub Security Advisories (`Security -> Advisories -> Report a vulnerability`) rather than opening a public issue.

## Built-In Hardening

- Project operations check paths, reject escapes and unsupported links, and keep archived projects out of active work. A state update checks the expected digest under lock. External editors do not participate in that lock.
- Portable checks inspect distributed guides, references, license information, generated host files and common leak patterns. Opening a guide directly does not verify its digest. Compare suspicious files with a trusted release before using any scripts.
- ZIP upgrades require a verified source, checksum and manifest. Inspect the preview before authorizing replacement or retirement. Keep recovery files private. See [upgrades](UPGRADE.md).
- Workspaces are organizational boundaries. Check actual host access and cloud settings before opening private information. A clean scan cannot authorize sending files. Remove personal paths, credentials and identifying examples from reports.
