# Third-party licenses

ArborGraft ships 44 skills. The two original skills in `skills/core/` use the [project MIT license](LICENSE). The 42 selected third-party skills retain their upstream licenses. Each pack includes the original license file. No skill requires an MCP server to be installed. Optional examples can require other software.

## Bundled packs

| Directory | Upstream Repository | License | Copyright / Holder | Skill Count |
|---|---|---|---|---:|
| `skills/third-party/obra-superpowers` | `https://github.com/obra/superpowers` | MIT | Jesse Vincent | 3 |
| `skills/third-party/mattpocock-skills` | `https://github.com/mattpocock/skills` | MIT | Matt Pocock | 7 |
| `skills/third-party/everything-claude-code` | `https://github.com/affaan-m/everything-claude-code` | MIT | Affaan Mustafa | 8 |
| `skills/third-party/context-engineering-skills` | `https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering` | MIT | Context Engineering Agent Skills Contributors | 4 |
| `skills/third-party/tronghieu-agent-skills` | `https://github.com/tronghieu/agent-skills` | MIT | Hieu T. Luu | 4 |
| `skills/third-party/addyosmani-agent-skills` | `https://github.com/addyosmani/agent-skills` | MIT | Addy Osmani | 2 |
| `skills/third-party/inanna-malick-agent-skills` | `https://github.com/inanna-malick/agent-skills` | MIT | Inanna Malick | 3 |
| `skills/third-party/osipchuk-agent-skills` | `https://github.com/Osipchuk/agent-skills` | MIT | Evgenii Osipchuk | 2 |
| `skills/third-party/radarist-analytic-skills` | `https://github.com/radarist/structured-analytic-skills` | MIT | Claudio Babelis | 2 |
| `skills/third-party/awesome-copilot` | `https://github.com/github/awesome-copilot` | MIT | GitHub, Inc. | 1 |
| `skills/third-party/jurgendn-agent-skills` | `https://github.com/jurgendn/agent-skills` | MIT | jurgendn | 1 |
| `skills/third-party/magnus919-agent-skills` | `https://github.com/magnus919/agent-skills` | MIT | Magnus Hedemark | 1 |
| `skills/third-party/poka-yoke` | `https://github.com/rainmanjam/poka-yoke` | MIT | rainmanjam | 1 |
| `skills/third-party/anthropic-skills` | `https://github.com/anthropics/skills` | Apache-2.0 | Anthropic | 3 |

## Provenance and adaptations

The pack revisions below come from the v2 distribution's source inventory at `1149e79`. They identify upstream sources for comparison. The shipped files include local adaptations. Use the release manifest for distributed byte hashes. If provenance or integrity is in doubt, compare the file and its references with a verified release and the named upstream source before executing anything.

- `obra-superpowers` at `22f0b463e7a5e579904dd6211a520321035526f7`
- `mattpocock-skills` at `fe3b143d813e0d9f0b22531e4e4c5f239745d643`
- `everything-claude-code` at `4adeee6732a12d1540f49a4d50a38ce8c97f9a53`
- `context-engineering-skills` at `9f062cad10b9d2d46c0aa4206b025be6bb5a85b1`
- `tronghieu-agent-skills` at `2ff973772abce5763a2ac4a94b178433d3c67ebd`
- `addyosmani-agent-skills` at `e997ac5b9a74eab332d5e9793bb38a38c8cfdd74`
- `awesome-copilot` at `248b8a4c2574212218cf6b219c9d8c6eca1eefca`
- `osipchuk-agent-skills` at `bd8e278ed7f79a0ab51b73a0ad6ef0c542a93201`
- `poka-yoke` at `726a575e3d48d07d908abfcbb192cae09671fff2`
- `anthropic-skills` at `6e83444ffacecd38b93d1be8381967de84a427f6`
- `inanna-malick-agent-skills` at `e148f75e91f240f6715d96e8994288c736eb4e8f`
- `jurgendn-agent-skills` at `8d1a8469e8426b373de2ed4d8a9b6ef2d750c7af`
- `magnus919-agent-skills` at `987cb938b3872d93393bf16eee5d7400f932e3de`
- `radarist-analytic-skills` at `d503ff5b164a6bed567a9c48214fd0517cad64dd`

- The radarist subset retains its [third-party notices](skills/third-party/radarist-analytic-skills/THIRD-PARTY-NOTICES.md). The jurgendn subset excludes upstream test preparation material. The magnus919 subset uses LICENSE.md.
- The Apache-2.0 pack retains LICENSE.txt. The skill-creator subtree here adapts [OpenAI Skills](https://github.com/openai/skills/tree/49f948faa9258a0c61caceaf225e179651397431/skills/.system/skill-creator) (OpenAI, Apache-2.0), retained under the historical pack path. The PDF directory uses the local name `anthropic-pdf`. Its skill authoring example and helpers target Codex and OpenAI metadata. The inherited directory name identifies packaging, not an endorsement. The optional evaluation client now requires an explicit model.
- ArborGraft adapts selection guidance, scope, references, examples, test and recovery advice. The map and review guides combine practical lessons about checking a source, a counterexample, permissions and the complete delivered change. Original tool examples describe their own ecosystems. The map identifies which skills are installed.

## Before using a helper

Read only the relevant guidance first. Check the script, required tools and permitted inputs and outputs. The workbench never runs these examples as part of opening a skill. Do not install, send, publish or invoke an external service on the strength of a sample command.

- CSV profiling and reconciliation, hypothesis and arithmetic checks, and the hazard scanner use the Python standard library. Other templates can require a project-specific runtime.
- The shell helpers require Bash and common Unix tools such as awk, sed and grep. Source conversion can need pdftotext or Pandoc. Repository examples may require Git or the GitHub CLI.
- PDF scripts use pypdf, pdfplumber, Pillow or pdf2image with Poppler. Skill authoring helpers use PyYAML. The optional MCP evaluator needs the dependencies in its requirements file and an authorized network service, even with a local test server.
