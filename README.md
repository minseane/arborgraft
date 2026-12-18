<div align="center">

# ArborGraft — Governed, Self-Evolving Agentic Project Workbench

**ArborGraft — The Governed Self-Evolving Universal Agentic Project Workbench** *(formerly `APWU`)*
*"Borrow the best. Build the missing. Prune the excess. Evolve with evidence."*

*Describe the job, check the result locally and pick up where the last session left off. Five practical project guides and 89 open-source skills run alongside a standard-library Python core.*

[![CI](https://img.shields.io/github/actions/workflow/status/minseane/arborgraft/ci.yml?style=flat-square&label=CI)](https://github.com/minseane/arborgraft/actions/workflows/ci.yml)
![Python 3.11–3.15](https://img.shields.io/badge/Python-3.11%E2%80%933.15%20stdlib-3776AB?style=flat-square&logo=python&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-2EA44F?style=flat-square)
![Bundled Skills: 89](https://img.shields.io/badge/Verified%20Skills-89%20OSS-6F42C1?style=flat-square)
![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)

[Why ArborGraft](#why-arborgraft) · [Quick Start](#quick-start) · [Features](#features) · [CLI](#cli-reference) · [FAQ](#faq) · [User Guide](docs/user-guide.md) · [Tiếng Việt](docs/readme.vi.md)

</div>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/workflow-hero-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/workflow-hero.svg" />
    <img alt="Shared guidance, separate workspaces and a standalone product" src="docs/assets/workflow-hero.svg" width="100%" />
  </picture>
</p>

## Why ArborGraft

You ask for an offline checker. The assistant gives you a plan, forgets the meaning of an empty field on the next turn, then replaces a file you wanted to keep.

ArborGraft gives the assistant a place to put the result, a short record of the decisions that matter and examples of mistakes to check. The user sets the goal and decides what can change.

| Ask for | Expect |
|---|---|
| An answer | A direct explanation |
| An example | A sample in chat, with no new project |
| A small, authorized local tool | A working result and a real check in the same exchange |
| Work on an existing app | An inspection before edits, with open decisions grouped together |

## Quick Start

Use Python 3.11–3.15. Download an archive and open the extracted folder, or use Git.

```sh
git clone https://github.com/minseane/arborgraft.git
cd arborgraft
python -B wb.py doctor
```

Open this folder in your AI coding assistant. If needed, ask it to read [AGENTS.md](AGENTS.md).

> Show me which rows need review in a stock report. Keep this example in chat.

Then try an actual project.

> Create a new offline tool in stock-check. It should read a CSV, keep item codes as text, flag blank counts and leave the original untouched. Run it on sample data.

You can use `/arborgraft-new` when supported. Plain language works too.

### What a useful result looks like

| Code | Count | Interpretation |
|---|---:|---|
| 001 | 12 | Twelve units |
| 1 | 0 | A separate item with a verified zero |
| 012 | | The count is still missing |
| 013 | −3 | Ask whether these returns are already included |

If the checker combines the first two codes, a successful exit still leaves a stock error. Inspect its report alongside the input.

## Features

- **Local processing.** The built-in CLI runs without Docker, a paid API or extra Python packages.
- **Portable guidance.** Use your existing assistant. The [Antigravity guide](docs/adapters/antigravity.md) covers host-specific setup.
- **Skill discovery.** Look up a task in everyday language and check the selected skill's integrity before relying on it.
- **Project continuity.** Keep a brief state file and check the real output before continuing.
- **Review by impact.** Test a small change directly. Get independent criticism and owner approval for major designs.
- **Privacy.** Keep local preferences separate. Review the exact material and get permission before sending it outside.

### Choose a guide by the job

| Guide | Example |
|---|---|
| [Software tool](presets/software-tool.md) | Parse a CSV without losing leading zeros |
| [Automation](presets/automation.md) | Resume a file operation without duplicating results |
| [Desktop or web app](presets/desktop-web-app.md) | Recover an interrupted edit |
| [Research](presets/research.md) | Compare search quality on the same sample |
| [Domain workflow](presets/domain-workflow.md) | Preserve editorial exceptions across a batch |

### What the workbench creates

```text
workspaces/
└── stock-check/
    ├── STATE.md
    └── deliverables/
```

Creation sets up the folder. The assistant builds and tests the requested product in it. Keep local decisions in `STATE.md`. A recurring problem may warrant an example in `SCARS.md`.

For larger changes, use a reviewed plan and separate working areas. Check the [working rhythm](docs/execution-rhythm.md) and [project profile](docs/project-profile.md) for the reasoning behind these choices.

## CLI reference

Run these commands from the folder containing `wb.py`. Choose a fresh name for a new project.

| Command after `python -B wb.py` | Purpose |
|---|---|
| `doctor` | Diagnose the local setup |
| `doctor --check-workspaces` | Inspect workspace health when requested |
| `project list` | Find active projects |
| `project create stock-check --type software-tool` | Create a new workspace |
| `route "validate tabular data"` | Select `data-cleaning` for the stock table |
| `search "review"` | Compare available skills |
| `load qa-funnel` | Verify the hash and show the file path. JSON also includes Base64-encoded bytes |
| `lint --research stock-check` | Check for sensitive data only if `workspaces/stock-check/research/` already exists |
| `verify-core --portable` | Check this installation before distributing changes |

Put `--json` before the command to get structured output. For an assisted walkthrough see the [User Guide](docs/user-guide.md).

## Updates and contributions

Use the [upgrade guide](UPGRADE.md) to preserve local work and settings. See [what changed](CHANGELOG.md) before relying on an older command.

To contribute, share a minimal example that exposes a real problem. Remove personal paths and input data first. Read [Contributing](CONTRIBUTING.md), [extension guidance](docs/extension-guide.md) and [Security](SECURITY.md).

## FAQ

<details>
<summary><strong>Does offline processing mean my assistant stays offline?</strong></summary>

Your host may send context to a provider. Check its settings before opening confidential data. Local CLI operations and remote AI sessions have different privacy boundaries.
</details>

<details>
<summary><strong>Can I take over a project without starting over?</strong></summary>

Yes. Point the assistant to the existing directory and request an inspection first. Confirm the current output and any unresolved decisions. See [Taking over a project](docs/new-onboarding.md).
</details>

<details>
<summary><strong>Do I need a particular model, MCP server or API key?</strong></summary>

The core needs none. Individual integrations can have their own requirements and fees. Confirm them before use.
</details>

<details>
<summary><strong>Can I ship a private product?</strong></summary>

You can package your output independently. Check the terms for the source material, generated content, dependencies and any code you redistribute.
</details>

## Credits and license

ArborGraft is available under the [MIT License](LICENSE). The bundle includes three workbench skills and 86 third-party skills from 16 upstream repositories. See [Third-party credits and licenses](THIRD_PARTY_LICENSES.md).
