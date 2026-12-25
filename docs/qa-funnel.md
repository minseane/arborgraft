# Check the result in its destination

A check should answer a question about the result someone will use. Start small. Expand the review when a failure could affect multiple users, expose private data or break recovery.

## A small tool

For an invoice checker, try two suppliers issuing the same invoice number. Add a repeated number for the same supplier, a zero amount and an empty amount. Check the reported conflicts against the source and verify the original bytes. Run the tool again with an existing output to expose accidental overwrites.

Report what ran and which cases remain uncertain. A passing help command proves little about the parser.

## A change to the workbench

1. Reproduce the failure and test the fix plus a nearby valid case. Follow shared code into other commands, presets and both user guides. Verify the actual result after the final edit.
2. In the target installation run `python -B wb.py --json verify --portable`. Inspect failures, warnings and skipped cases. A successful test in a temporary tree cannot certify another checkout.
3. For consequential changes, give an independent reviewer the request, exact scope, constraints and diff without the builder's conclusions. Ask for the most damaging plausible failure, a reproducible example and its location. Recheck each finding.
4. Distinguish a second look by the same author, a fresh context and an independent model. If the reviewer is unavailable, disclose the missing review. Avoid sending a private diff to a remote reviewer without explicit authorization.

## Check what actually changed

Match the full key and the source. Invoices `001` from two suppliers may be different purchases. Two rows from the same supplier might still differ in amount or currency. Inspect the proposed final version across every changed package, including tests, instructions and companion files.

Combine known corrections, then compare the net change against the original and the requested scope. Give an independent reviewer the actual inputs without hinting at the hidden fault. A separate model review may be omitted for a narrowly prescribed mechanical edit only when a deterministic whole-file comparison proves exactly that substitution across every affected file. One unexpected byte, a different package, or any change to meaning or permissions cancels the exception. Correct and recheck as the risk warrants.

## Distribution

Verify the intended files, licenses, clean installation, documentation links and the rendered diagrams in both themes. Compare SHA-256 digests against the actual stored bytes, preserving binary data and the repository's LF rules. A Git object ID has a different purpose.

After explicit authorization for the exact revision, the public tag workflow can publish while platform CI runs in the background. Test a clean extraction and compare the published checksum before announcing a usable package. Report any pending, skipped or failed checks separately. Do not create a second release by hand.
