# Build a specialist workflow

Use this guide when correctness depends on a profession, a local convention or an editorial decision. Ask a practitioner which mistake would be most expensive to discover after delivery. Work backwards from a real example of that mistake.

## Separate facts from conventions

A count of zero can be verified, a blank cell can mean “not counted yet”, and a negative quantity can represent a return. Converting all three to zero makes a sheet look tidy while changing the stock total.

| Source row | Meaning supported by evidence | What to preserve |
|---|---|---|
| 03 · `0` | Count completed | Keep the value and identifier |
| 04 · empty | No recorded quantity | Leave unresolved unless the owner has a rule |
| 05 · `−3` | Three returned items | Check whether returns are already in the total |

If another warehouse deducts returns at receipt, that rule belongs to that warehouse. Reuse the distinction between zero and missing data across projects. Keep the local accounting decision with its owner.

## Locate the source of truth

Identify who can settle exceptions. A signed specification, a correction from the current owner and an old worked example may disagree. Note which applies to the batch in hand. Preserve the original with a stable reference to the affected row, passage or page.

For editorial work, compare a source passage, the agreed terms and the intended reader's version. A term may name a person in one paragraph and a title in another. Review adjacent passages before making a global substitution. Keep quoted wording, footnotes and deliberate punctuation intact where the brief requires fidelity.

For a form or ledger, separate display formatting from the stored value. Check units, decimal conventions, dates and identifiers with leading zeros. Include a known exception from the same organization in the acceptance sample.

## Exercise the whole path

Follow one item through import, transformation, specialist review and the final format. Verify the user's actual reading surface. A table may look right in the editor yet clip a column in print. A footnote may survive the text conversion but lose its reference.

1. Compare an ordinary item, a valid exception and one unresolved input against their sources.
2. Check neighboring items and downstream totals after every rule change. Report differences in the user's vocabulary.
3. Match counts, ordering, units and provenance after export. Check missing and duplicated items separately because their counts can cancel out.
4. On resumption inspect the latest output and current decisions before applying a previous correction. Never replay a rule withdrawn by the owner.

## Improve the next run

Attach a regression example to a recurring error. Explain when the fix is appropriate and when it would be harmful. Keep sensitive examples local. A shared lesson should still make sense on anonymized data in a different project.

Before a handoff, point to the finished result, identify unresolved cases precisely and recommend a choice with its practical consequence. Permission to prepare material does not authorize publication.

Match the record key together with the exact source. A repeated page number in another edition is a different reference. Inspect the full revision across the deliverable and companion materials, including glossaries, indices and exported formats.
