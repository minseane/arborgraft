# Check the result in its destination

A check should answer a question about the result someone will use. Start small. Expand the review when a failure could affect multiple users, expose private data or break recovery.

## A small tool

For an invoice checker, try two suppliers issuing the same invoice number. Add a repeated number for the same supplier, a zero amount and an empty amount. Check the reported conflicts against the source and verify the original bytes. Run the tool again with an existing output to expose accidental overwrites.

Report what ran and which cases remain uncertain. A passing help command proves little about the parser.

## A change to the workbench

1. Reproduce the failure and test the fix plus a nearby valid case. Follow shared code into other commands, templates and both user guides. Verify the actual result after the final edit.
2. In the target installation run `python -B wb.py --json verify-core --portable`. Inspect failures, warnings and skipped cases. A successful test in a temporary tree cannot certify another checkout.
3. For consequential changes, give an independent reviewer the request, exact scope, constraints and diff without the builder's conclusions. Ask for the most damaging plausible failure, a reproducible example and its location. Recheck each finding.
4. Distinguish a second look by the same author, a fresh context and an independent model. If the reviewer is unavailable, disclose the missing review. Avoid sending a private diff to a remote reviewer without explicit authorization.

## Distribution

Verify the intended files, licenses, clean installation, documentation links and the rendered diagrams in both themes. Compare SHA-256 digests against the actual stored bytes, preserving binary data and the repository's LF rules. A Git object ID has a different purpose.

Require authorization for external actions, then verify every required GitHub Actions job on the exact revision before tagging. Test a clean extraction and compare the published checksum before announcing a usable package.
