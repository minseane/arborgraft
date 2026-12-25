<div align="center">

<p align="center">
  <img alt="ArborGraft — Turn your AI coding assistant into a reliable local project workbench" src="docs/assets/arborgraft-cover-banner.png" width="100%" />
</p>

# ArborGraft

**Turn your AI coding assistant into a reliable local project workbench — plain language, real file checks, and zero lock-in.**

*Open-source · Local-first · Pure Python standard library (zero extra packages) · Use with Antigravity, Codex, Claude Code, Cursor & OpenCode.*

[![CI](https://img.shields.io/github/actions/workflow/status/minseane/arborgraft/ci.yml?style=flat-square&label=CI)](https://github.com/minseane/arborgraft/actions/workflows/ci.yml)
![Python 3.11–3.15](https://img.shields.io/badge/Python-3.11%E2%80%933.15%20stdlib-0F7652?style=flat-square&logo=python&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-15803D?style=flat-square)
![Bundled Skills: 44](https://img.shields.io/badge/Verified%20Skills-44%20OSS-0F766E?style=flat-square)
![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)

[Why ArborGraft](#-why-arborgraft) · [Before & After](#-before--after--what-changes-immediately) · [Quick Start](#-quick-start-in-60-seconds) · [Features](#-key-features) · [How It Works](#-how-arborgraft-works) · [Important Notes](#-important-notes--safety-boundaries) · [FAQ](#-faq) · [Guide (PDF EN)](docs/QUICK_START_EN.pdf) · [PDF VI](docs/QUICK_START_VI.pdf) · [Tiếng Việt](docs/readme.vi.md)

> 📘 **Quick Start Guide (PDF):** [English (`docs/QUICK_START_EN.pdf`)](docs/QUICK_START_EN.pdf) · [Tiếng Việt (`docs/QUICK_START_VI.pdf`)](docs/QUICK_START_VI.pdf) — read right on GitHub, or download and drop straight into your AI chat for step-by-step guidance.

</div>

---

## 💡 Why ArborGraft

Asking an AI assistant to answer a quick question is easy. Getting it to build a trustworthy local tool — or carry a real project across multiple chats — usually breaks down in the same four ways:

- **It guesses rules on messy data:** Item code `001` gets turned into `1`, a verified `0` gets treated as blank, and negative returns get subtracted twice.
- **It creates clutter when you only wanted an idea:** You ask for a quick example and end up with a half-finished folder full of extra scripts.
- **It forgets yesterday’s decisions:** Open a fresh chat next week and the assistant silently undoes an exception you already approved — or overwrites your original file.
- **Heavy frameworks get in the way of small jobs:** Simple offline tasks shouldn’t require endless approval gates, extra tracking files, or a new platform to learn.

**ArborGraft** keeps things calm and practical: ask in everyday language, right-size the work automatically, test on real files, and keep only a short note of decisions that matter.

---

## ⚡ Before & After — What Changes Immediately

| ❌ Without ArborGraft | ✅ With ArborGraft |
| :--- | :--- |
| **Silent data bugs:** Merges item `001` and `1`, fills blank counts with `0`, reports “Done!” while the numbers are wrong. | **Real-world checks first:** Flags leading zeros, verified zeros, blanks, and returns so you inspect actual output beside the input. |
| **Overwritten originals or stray folders:** Creates files when you just asked a question, or replaces source data without asking. | **Clear boundaries:** Questions stay in chat. Output lives in its own clean folder. Overwrite, delete, or upload always pauses for your yes. |
| **Context lost between chats:** Next session forgets decisions or replays outdated plans from memory. | **Short, honest resume:** Checks your actual saved files first, then reads short project memory and continues right where you stopped. |
| **Heavy ceremony for tiny tools:** Endless approvals and bloated workflows before you get a 30-line helper. | **Right-sized speed:** Small authorized offline jobs are built, tested, and delivered in **one turn**. Big changes get independent review first. |

---

## 🚀 Quick Start in 60 Seconds

### 1. Ask your AI to check Python and download ArborGraft

Open **Antigravity, Codex, Claude Code, Cursor, or OpenCode** and paste this message:

> Check if my computer has Python 3.11–3.15. Download the ZIP and SHA256SUMS.txt from <https://github.com/minseane/arborgraft/releases/latest>, verify SHA-256, extract into a clean folder and check the installation.

<details>
<summary><strong>Prefer downloading by ZIP or Git yourself?</strong></summary>

Download the latest `arborgraft-v*-source.zip` from [GitHub Releases](https://github.com/minseane/arborgraft/releases/latest) along with `SHA256SUMS.txt`. Verify SHA-256 before extracting it to a short folder like `arborgraft`, and open that folder in your AI assistant. Or clone with Git:

```sh
git clone https://github.com/minseane/arborgraft.git
cd arborgraft
python -B wb.py --json diagnose
```

</details>

Open the folder containing `wb.py` in your AI assistant and describe what you want in plain language. If needed, ask it to read [AGENTS.md](AGENTS.md). Shortcut availability varies by host.

### 2. Start or take over a project with `NEW` (`/arborgraft-new` or plain chat)

You never need to remember project categories — **your AI picks the closest project guide automatically**. Share only what you know; reversible details get safe defaults:

- **Starting a new project:** state the goal and output, a small sample input (if any), device/format limits, and rules that must not be broken. Small authorized offline jobs are built, tested, and delivered in **one turn** (no double approval).
- **Taking over an existing project:** point to the folder, mention existing notes or rules to keep, and state what already works or is published. Your AI inspects read-only first and shares **one short plain summary** before editing.

**Try a sample in chat first (no folder created):**

> Show me which rows need review in a stock report. Keep item codes as text, treat 0 as verified, blank as uncounted, and -3 as returns. Keep this example in chat.

**Start a real offline tool in one turn:**

> `/arborgraft-new` stock-check: offline CSV checker. Read a CSV, keep item codes as text, flag blank counts and returns, leave the original untouched, and run it on sample data.

**Or take over an existing folder safely:**

> Inspect my existing `invoice-check` folder first. Keep the current supplier-code rule and report layout, then summarize your plan to add a blank-line check before editing.

*Tip: Plain sentences work everywhere — `/arborgraft-new` is optional.*

### What a good result catches

| Code | Count | What it really means |
| :--- | ---: | :--- |
| `001` | `12` | Twelve units of item `001` |
| `1` | `0` | A **different** item with a verified zero |
| `012` | *(blank)* | Not counted yet — needs a check |
| `013` | `−3` | Returns — ask whether they are already included before summing |

If a script merges the first two rows, a “successful” run still hides a stock error. Always compare the report alongside the input.

---

## ✨ Key Features

- **100% pure Python core — zero extra packages:** Local checks run offline without Docker, paid APIs, or extra Python libraries.
- **Works with the AI editor you already love:** Open the folder in Antigravity, Codex, Claude Code, Cursor, and OpenCode.
- **44 verified open-source skills included:** Permissive licenses (`MIT` / `Apache-2.0`), zero mandatory plugins or external servers. Your assistant can skip guides for simple tasks or use the [skill map](skills/SKILLS_MAP.md) to read a specialist guide directly. Direct reads do not verify hashes. Some optional scripts have additional requirements.
- **Plain-language updates:** Clear results, real limits, and grouped questions — no confusing technical codes dumped in chat.
- **Clean resume across chats:** Come back days later, open a fresh chat, and your assistant checks actual saved files first so finished work is never redone.
- **100% output ownership:** Everything built for you runs independently — ship privately or commercially with zero lock-in.

### Five Built-in Project Guides

| Guide | Best for | Classic mistake it prevents |
| :--- | :--- | :--- |
| [Software tool](presets/software-tool.md) | Command utilities, CSV/data scripts | Losing leading zeros in IDs or overwriting inputs |
| [Automation](presets/automation.md) | Batch pipelines, recurring file jobs | Duplicating outputs when resuming after an error |
| [Desktop or web app](presets/desktop-web-app.md) | Local UIs & web apps | Losing unsaved edits during an interrupted save |
| [Research](presets/research.md) | Benchmarks & comparisons | Comparing two options on mismatched samples |
| [Domain workflow](presets/domain-workflow.md) | Editorial & specialist rules | Applying one client’s exceptions blindly to another |

---

## 🔄 How ArborGraft Works

Start clearly with **`NEW`** (`/arborgraft-new` or plain chat). Questions stay in chat, small clear offline jobs finish in **one turn**, and real or high-impact projects follow **five streamlined steps**:

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/workflow-hero-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/workflow-hero.svg" />
    <img alt="ArborGraft workflow: shared core, NEW onboarding strip (chat, 1-turn small job, or 5 streamlined steps), and 3 output guarantees" src="docs/assets/workflow-hero.svg" width="100%" />
  </picture>
</p>

| Step | What happens | When it pauses |
| :--- | :--- | :--- |
| **1. Inspect & Sample** | Read actual inputs, goal, and limits; try a small real sample before choosing a design. | Only if key facts are missing. |
| **2. Plan & Critique** | For big changes, outline options, failure cases, and rollback, then run an independent review. | Skipped for tiny jobs. Big changes wait for your 1 approval. |
| **3. Build Cleanly** | Work in bounded slices. Parallel work uses separate work areas; one integrator merges. | Never overwrites originals silently. |
| **4. Verify Real Output** | Test on real data, a counterexample, and affected parts — compare output beside the input. | Reports honest limits if a tool is missing. |
| **5. Handoff & Learn** | Explain results plainly. Keep key decisions in short memory and save only recurring traps. | External upload, publish, or release waits for your yes. |

---

## ⚠️ Important Notes & Safety Boundaries

- **Privacy — local engine vs cloud AI:** Local checks run offline. Online update checks require permission. Your AI editor may send chat context to its cloud provider. Review your editor’s privacy settings before opening confidential files.
- **Real risks always ask first:** Overwriting originals, deleting data, installing packages, spending money, major redesigns, or sending anything outside always pauses for explicit permission.
- **One active edit per project:** Avoid running two chats that edit the exact same project folder at the same time. Working on separate projects in parallel is completely fine.
- **Safe upgrades:** From 2.0.0, keep the old installation and test a project copy in a fresh v3 folder alongside it. From a v3 release ZIP, preview in-place changes before approval. Git checkouts use Git separately. Back up important work first and see the [upgrade guide](UPGRADE.md).
- **100% output ownership:** Finished tools and files belong completely to you — private or commercial, with no ArborGraft runtime needed.

---

## ❓ FAQ

<details>
<summary><strong>Does running locally mean my AI assistant stays offline?</strong></summary>

No. Local checks run offline. Online update checks require permission. Your AI editor may send chat context to its cloud provider. Check your editor’s privacy settings before opening confidential files.
</details>

<details>
<summary><strong>Do I need to know how to code or remember commands?</strong></summary>

No. Describe what you want in plain language. Your assistant handles folder creation, file checks, and testing behind the scenes.
</details>

<details>
<summary><strong>Can I take over an older project without starting over?</strong></summary>

Yes. Point your assistant at the existing folder and ask for a read-only inspection first. Existing projects stay intact on disk and are never automatically rewritten.
</details>

<details>
<summary><strong>Do I need a specific model, plugin, or paid API key?</strong></summary>

No. The core requires none of these. Optional third-party integrations or skills may have their own prerequisites and fees — confirm them before use.
</details>

<details>
<summary><strong>Can I ship a private or commercial product built with ArborGraft?</strong></summary>

Yes. Outputs built with ArborGraft are 100% yours to package and distribute independently. Just check the licenses of your own inputs, content, and any external libraries you choose to include.
</details>

---

<details>
<summary><strong>🛠️ For Developers &amp; Power Users (CLI Reference, Technical Docs &amp; Verification)</strong></summary>

### CLI Reference

Run these commands from the folder containing `wb.py`. Put `--json` before a command for structured output.

| Command after `python -B wb.py` | Purpose |
| :--- | :--- |
| `diagnose` | Inspect the installation, version and any pending upgrade |
| `project list` | Find active projects including valid 1.x folders |
| `project create stock-check --type software-tool` | Create a fresh workspace with starter files |
| `project state stock-check` | Read the current note and digest before a [guarded update](docs/architecture.md#update-state-safely) |
| `upgrade --zip package.zip --check-only` | Preview on a v3 ZIP installation. Substitute the official filename and keep `SHA256SUMS.txt` alongside it |
| `lint --research stock-check` | Scan `workspaces/stock-check/research/` for leaks if it exists |
| `verify --portable` | Check the distribution before sharing changes |

- **Technical documentation:** [AGENTS.md](AGENTS.md) · [User Guide](docs/user-guide.md) · [Working Rhythm](docs/execution-rhythm.md) · [Onboarding Spec](docs/new-onboarding.md) · [Project Profile](docs/project-profile.md) · [Antigravity Adapter](docs/adapters/antigravity.md)
- **Maintenance & contributing:** [UPGRADE.md](UPGRADE.md) · [CHANGELOG.md](CHANGELOG.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [Extension Guide](docs/extension-guide.md) · [SECURITY.md](SECURITY.md)

</details>

---

## 📄 License & Output Ownership

ArborGraft is released under the [MIT License](LICENSE). The bundle includes 2 workbench skills and 42 third-party open-source skills from 14 packs. See [Third-party credits and licenses](THIRD_PARTY_LICENSES.md).

Outputs built with ArborGraft belong solely to you — with no ArborGraft runtime dependency or lock-in.
