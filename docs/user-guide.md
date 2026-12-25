# ArborGraft user guide

[Overview](../README.md) · [Tiếng Việt](user-guide.vi.md) · [Upgrade](../UPGRADE.md)

Two suppliers both use invoice number 001. A report comparing numbers alone would flag two legitimate purchases. Before making a tool, show the assistant an example of what should count as a duplicate.

## 1. Open a clean installation

Use Python 3.11–3.15. Extract a verified release archive into a new directory or use Git.

```sh
git clone https://github.com/minseane/arborgraft.git
cd arborgraft
python -B wb.py --json diagnose
python -B wb.py --json verify --portable
```

With an archive, start at the two Python commands in the extracted directory. On Windows, try `py -3.11` if `python` points to a different installation. On macOS or Linux use `python3` if needed. Check the selected interpreter with `--version`.

`diagnose` reports setup problems. The portable check is useful on a new installation or after upgrading. For daily work focus on the result you are changing.

Open the folder containing `wb.py` and [AGENTS.md](../AGENTS.md) in your assistant. Codex, Claude Code, Cursor, OpenCode and [Antigravity](adapters/antigravity.md) can differ in how they load local instructions. Ask the assistant to read the root instructions if necessary.

## 2. Test your example in chat

> Check these records for duplicate invoices. Compare supplier and invoice number together. Keep the example in chat.

```csv
supplier,invoice,amount
Oak,001,24.00
Pine,001,24.00
Oak,1,0.00
Oak,001,29.00
```

The first and last records need attention. The differing amounts are a conflict worth showing to the clerk. Keep both source rows. Pine is a different supplier, and invoice `1` is distinct from `001`. A zero amount is a real value.

If you need a sample only, you can stop here. No new folder is required.

## 3. Build a small utility

> Create invoice-check in a new workspace. Build a local CSV checker using the rule above. Preserve the original file. Include a sample, a short run command and a test for a blank final line. Run the test and show the result.

The assistant can create, build and test in the same exchange. It can choose reversible defaults such as the report filename. If a decision would change the matches, it should group the remaining questions together and recommend an option.

The optional shortcut is `/arborgraft-new`. Some hosts reserve `/new` for a fresh chat. See [starting or taking over a project](new-onboarding.md).

### If you prefer the terminal

The last command reads the current project note. The second command creates the project. Skip it if the assistant already created it.

```sh
python -B wb.py project list
python -B wb.py project create invoice-check --type software-tool
python -B wb.py --json project state invoice-check
```

`project create` only sets up the project. Confirm the application and usage example appear under `workspaces/invoice-check/deliverables/` after implementation. Compare the report with the four original rows, then try a second run where the target already exists.

When useful, consult the [skill map](../skills/SKILLS_MAP.md). Try `data-cleaning` for a tricky table or `qa-funnel` to check the result. A simple task may need neither. Direct file reads do not verify hashes. Put `--json` before a command for automation. See the [five project guides](../presets/INDEX.md) for app design, automation, research, specialist workflows and software tools.

## 4. Organize PDF invoices safely

> Preview how to organize these invoice PDFs by supplier and month on Windows. Keep the source files intact. Show collisions before creating any copies.

Try `A/April.pdf` and `B/April.pdf` from two suppliers. Keeping only the basename can replace the first invoice with the second. Check the proposed source, destination, count, exclusions and how the assistant will handle unreadable PDFs. Try a small approved subset before processing the full collection.

A PDF parser can extract embedded text. A scanned invoice may need optical character recognition. Verify invoice numbers and amounts against the page before using them as filenames.

## 5. Resume after a session change

Keep a concise `STATE.md` recording the outcome, decisions still in force, remaining limits and next action. If the note stops at record 02 but the actual report contains a verified 03, continue at 04. Recheck an uncertain external action before repeating it.

If a trap recurs, keep a short `SCARS.md` entry covering when it happens, the trap, the fix and where the fix would be wrong. Preserving invoice numbers as text is essential. Applying the same rule to a money column could break arithmetic.

Use a distinct directory for each customer. On an older project, inspect existing files and decisions before introducing changes. Do not reuse another customer's duplicate rule without evidence.

For a redesign that changes storage or security, ask for alternatives, failure cases and a recovery route in `PLAN.md`. Have someone independently review the proposal before you approve it. Give parallel writers distinct staging areas and let one integrator merge changes.

## 6. Costs, optional tools and privacy

The Python core requires no extra packages. The 44 bundled skills require no mandatory MCP server. Some activities use Git, ripgrep, Pandoc or Playwright. Check availability, source and installation rights first.

Your AI provider may charge for usage. Use deterministic code for repetitive checks and stronger reasoning for ambiguous cases. Compare quality before comparing cost or speed.

Keep local preferences in `config/user_preferences.local.json` if needed. Keep credentials out of repository files. Review host permissions before sharing a project. If `workspaces/invoice-check/research/` already exists, `python -B wb.py lint --research invoice-check` checks that selected area. Review the actual outgoing material manually and approve its recipient separately.

## 7. Troubleshooting and handoff

| Symptom | Next step |
|---|---|
| Python cannot find `wb.py` | Open the workbench root and inspect the interpreter version |
| A name already exists | Inspect the project or choose a fresh destination |
| A skill fails its integrity check | Stop using that copy and compare with the trusted source |
| A report is empty | Check encoding, delimiters, headers and source row counts |
| A file changed in another window | Re-read both versions before merging |
| A workspace looks incomplete | Open only the selected project and compare the note with actual files and appendices |

Package the result separately from internal notes. Check the terms for your inputs and dependencies. See the [MIT License](../LICENSE), [third-party licenses](../THIRD_PARTY_LICENSES.md), [quality checks](qa-funnel.md) and [publishing guidance](publishing/INDEX.md).

From 2.0.0, keep the current installation intact and test a project copy in a new sibling v3 folder. From a v3 ZIP installation, with permission to download from GitHub, run `python -B wb.py --json upgrade --latest --check-only` for a preview. Git users should review the branch, changes and intended revision before any separately authorized Git operation. See [upgrade, backup and recovery](../UPGRADE.md).
