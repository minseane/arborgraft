---
name: qa-funnel
description: Test a change in its intended environment and arrange independent review when the impact warrants it.
license: MIT
---

# Review a change

Start with a result the user can observe. Reproduce the failure on a safe fixture, exercise the fix and check a nearby failure case. Verify the original data is unchanged.

For a workbench change, inspect the diff for accidental edits, omissions in help and both language guides, and tests that check wording instead of behavior. Run `python -B wb.py verify-core --portable` in the target copy.

For consequential changes, give an independent reviewer the requirements, scope and actual diff without the builder's conclusions. Ask for a counterexample with a path, reproduction and impact. Recheck findings before changing anything. Keep private inputs local.

Report which checks ran and which did not. Distinguish self-review, a fresh session and an actual independent model run. An unavailable reviewer is an open check.
