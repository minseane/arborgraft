---
name: qa-funnel
description: Test a change in its intended environment and arrange independent review when the impact warrants it.
license: MIT
---

# Review the delivered result

Start with an observable requirement and the exact target revision. Reproduce the failure on a safe fixture. Try a nearby valid case that must still pass. Compare with the original source by identity **and origin**. Invoice 001 from vendor A can coexist with invoice 001 from vendor B. Preserve leading zeros, blanks, zeros and negative signs until a business rule says otherwise.

Review the entire net change, including secondary packages, generated files, help, examples, translated guides, tests, additions and removals. A one-line request can still hide a second edit. Verify original inputs and out-of-scope bytes. For a workbench distribution, run `python -B wb.py --json verify --portable` in the candidate and inspect skipped checks.

For consequential work, give a fresh independent reviewer the request, accepted decisions, baseline and actual output. Keep the builder's explanation and proposed answers out of the first pass. Ask for the strongest counterexample with a location, reproduction and impact. Recheck findings, combine known corrections, then compare the full final result again. The narrow mechanical exemption applies only when a machine confirms every byte against the exact requested transformation. One extra byte, a changed meaning, permission or package ends that exemption.

Report what ran, the result and what remains uncertain. Distinguish self-review from independent review. A missing reviewer stays an open check. Keep private inputs local.
