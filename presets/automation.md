# Automate a repeated operation

Automation makes one bad assumption expensive. Begin with the work a person would do to one item. Identify what proves the item is complete, which actions can repeat safely and which would cause a second charge, delivery or edit.

## Example — organize incoming invoices

A folder contains `A/April.pdf` and `B/April.pdf`. A rule that copies only the basename will collide. A rule that prefixes the supplier may still collide on a case-insensitive disk.

Preview a few source and proposed destination pairs, then count new items, identical targets, conflicts and unreadable inputs separately. Confirm the exact source, destination, inclusion rules, exclusions and permitted effects before changing a collection. A conflict is a decision about two real files. Keep both intact.

| Observation | Safe treatment |
|---|---|
| Same name, different content | Preserve both and propose distinct names |
| Same bytes, different business ID | Keep both records until their meaning is clear |
| Target exists from a failed attempt | Verify its content before deciding to skip |
| File changes after preview | Recompute the affected preview |
| Link points outside the input directory | Exclude and report the boundary |

## Design for interruptions

Read the minimum source set. Keep outputs outside the enumeration or explicitly exclude them. Otherwise the second run may process its own work. Use stable ordering and identifiers that survive a restart. Check the destination again immediately before committing each result.

Test interruption just before and just after a write. On restart, distinguish a completed item from an incomplete write by reading the actual destination. Record only what is needed to reconcile a partial run. Protect that record like the source material.

For remote effects, require authorization for the destination, content and cost. If a request times out after submission, check the service for a matching result before retrying. Use an idempotency key when supported. Bound retries, respect rate limits and stop on authorization failures. Never simulate success when the provider is unavailable.

## Check the run

- Confirm the preview does not create target data. Exercise a test directory with Unicode, spaces, long names, case differences and a full or read-only destination.
- Run a small authorized subset. Check file contents against the source, then run the same subset again. A repeat should produce no extra effects unless repeats are explicitly intended.
- Reconcile attempted, completed, skipped, failed and unresolved counts. Explain partial success and identify the next safe item. Keep secrets and personal paths out of shared logs.
- Before scheduling unattended work, verify the runtime account, working directory, time zone, overlap protection and stop procedure. Daylight-saving changes can trigger a job twice.

For a reversible rollout, retain original files until the approved retention point. A backup is credible after a sample restore and an integrity comparison. For a destructive action, verify every affected item and stop on any mismatch.

Reconcile each result by supplier, invoice and source path. Compare the final file list and all changed sidecars with the preview, including items outside the sample. If one destination differs unexpectedly, stop that operation and review the exception.
