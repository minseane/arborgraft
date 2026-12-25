# Build a command-line tool or library

Use this guide for a repeatable transformation with a defined input and output. An offline invoice checker is a good first example. A clerk must be able to tell which rows need attention without reading a traceback.

## Define a useful result

Start with an ordinary input, one awkward but valid record, and one invalid record. Show what the user should see for each. Keep the difference between “no problems found” and “could not read the file” visible in the result and the exit status.

For a CSV checker, confirm the business definition of a duplicate. Two rows for the same customer may be two legitimate sales. If invoice numbers repeat across suppliers, compare the supplier and invoice together. Keep identifiers as text. Do not infer numbers, dates or currency units from appearance.

| Input | Expected behavior |
|---|---|
| `001` and `1` | Distinct unless the user's rule explicitly equates them |
| Same invoice, different amounts | Flag a conflict and retain both source rows |
| Quoted comma or newline | Parse one logical field using the format's parser |
| Last line blank | Distinguish an empty record from an invoice with a missing amount |
| Amount `0` | Preserve zero, report a missing value separately |

## Keep the interface stable

- For a CLI, document the working directory, arguments, defaults, exit codes and example output. Include a help example with a real filename containing spaces. Keep diagnostics off machine-readable stdout.
- For a library, separate input validation from the pure operation. State return types, error cases and compatibility requirements. Add a caller test alongside the function test.
- Prefer the platform's parser to hand-written splitting. Open CSV with deliberate encoding and newline handling. Detect headers, BOM, delimiters, duplicate columns and inconsistent row widths. Explain an ambiguous encoding before guessing.
- For money, preserve decimal precision and define rounding at the correct business boundary. A total rounded once can differ from the sum of rounded lines.
- Reject an output path that aliases the input. Fail safely on a collision. A temporary output is only useful if failure leaves the previous result intact.

## Try a real invocation

Run from outside the source tree with only documented dependencies. Include a filename with accents and a terminal that cannot print them. Verify the output bytes independently of what appears on screen. Check a missing input, a read-only destination, invalid encoding and an interrupted write.

For small files, compare exact rows and totals against a hand-calculated answer. For large ones, measure memory, verify order and test a duplicate spanning chunks. Keep a regression case near the parser when you fix a subtle distinction.

## Package the tool

Include a short example that the intended user can run from a fresh directory. Explain where results appear and how to rerun without losing work. Keep sample data anonymous. If shipping binaries, check the actual target platform and tell the user which combinations remain untested.

Use a verb that says what will happen, such as `check` or `export`. On the first run show a usable example. On failure identify the file, field and next safe action. For example, “Missing supplier in row 3. Add the supplier before comparing invoice IDs.” Match each output to its complete key and input, then review the full set of changed files including examples, tests and package metadata.
