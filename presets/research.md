# Investigate a decision

Begin with a decision someone will make. “Which indexing strategy should we use for ten thousand invoices on an offline laptop?” is more useful than “research search engines”. Confirm constraints that could reverse the recommendation, including privacy, operating system, language, budget and maintenance time.

## Define a fair comparison

Use the same corpus, machine, expected answers and failure cases for all candidates. Include the current method as a baseline. Decide how to judge relevance before seeing results. A fast search that drops leading zeros in invoice numbers can be unusable.

| Question | Evidence worth collecting |
|---|---|
| Can staff find a known invoice? | Exact identifiers, ambiguous prefixes, punctuation |
| Does search work in the user's language? | Accents, alternate spellings and normalization |
| What does it cost to keep current? | Initial build, incremental updates and disk use |
| What fails offline? | Actual disconnected run or an explicit untested limitation |

## Trace claims to sources

Prefer the specification or observed behavior for the version under review. Keep the relevant title, author, date, edition or revision, and exact section with a consequential claim. Distinguish direct observation, reported evidence, inference and a proposed experiment.

Two articles repeating the same press release are one source of evidence. Look for the strongest independent objection. When sources disagree, compare dates, population, measurement units and exclusions before averaging anything. A vendor benchmark can identify a candidate without predicting performance on the user's data.

Use local sources first when work is offline. Ask before sending queries containing private terms or transferring files. Remove identifiers from examples. Record a gap explicitly when a source is missing or cannot be examined.

## Test what could change the answer

Measure correctness before cost and speed. Separate a cold start from repeated queries. Include failed runs in the analysis, note the sample size and explain environmental limits. For a tiny sample, show raw observations rather than reporting an unwarranted precision.

Try one counterexample to the preferred option. Imagine the input doubles, the network disappears or the maintainer leaves. Identify the point at which a simpler alternative becomes preferable. Avoid turning a plausible scenario into an observed result.

## Deliver a recommendation

Give the choice, its strongest reason, the strongest reason against it and what would change your mind. Provide a compact comparison that readers can verify. Link methods or reproduction details close to the claims they support. Keep raw evidence available within its permitted boundary.

For example, a local search may match every exact ID but miss accented names. Recommend it only for the workflows supported by that evidence. Offer a small test on names before extending the recommendation. Do not imply that accuracy on invoices covers contracts or scanned handwriting.

Before sharing, inspect the selected material for secrets, local paths, private samples and restricted excerpts. A clean automated scan leaves the content review and permission decision with their owners.

Match each comparison to its source, edition and sample ID. Before handoff, inspect every changed result, linked appendix and table. A missing appendix limits the claims it supports. For long analysis save the evidence once in the selected project’s staging area and link it from the summary.
