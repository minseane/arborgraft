# Choose by outcome
Read core/ID/SKILL.md or third-party/PACK/ID/SKILL.md under skills/.
Respect exclusions and permissions. Skip skills for routine work. Start with one guide. Open another only for a distinct need. Never auto-run scripts.
## Frame the question
mattpocock-skills/grilling | clarify one decisive gap, skip known answers
mattpocock-skills/to-questionnaire | ask a third party for missing facts, draft only
everything-claude-code/research-ops | separate dated primary evidence from inference
tronghieu-agent-skills/deep-reader | locate passages in long works, cite the edition
tronghieu-agent-skills/critical-thinking | test a claim against its evidence
osipchuk-agent-skills/steelman-then-break | defend then challenge an option
radarist-analytic-skills/analysis-of-competing-hypotheses | eliminate rival explanations by contrary data
jurgendn-agent-skills/cross-domain-analogy-finder | test a borrowed mechanism and its limits
radarist-analytic-skills/quantitative-sanity-check | recompute figures and units
magnus919-agent-skills/data-cleaning | preserve IDs and reconcile rows
## Design
mattpocock-skills/domain-modeling | settle ambiguous business terms
mattpocock-skills/codebase-design | hide behavior behind a small interface
addyosmani-agent-skills/planning-and-task-breakdown | order deliverable slices by dependency
context-engineering-skills/project-development | prove a model suits the work with a manual sample
osipchuk-agent-skills/adr-capture | record a costly decision once
poka-yoke/poka-yoke | prevent a measurable misuse, preserve valid cases
addyosmani-agent-skills/security-and-hardening | trace trust boundaries and protect data
everything-claude-code/change-impact | find readers before changing writers
## Troubleshoot and test
tronghieu-agent-skills/problem-solver | turn a vague symptom into a checkable question
mattpocock-skills/diagnosing-bugs | find a reproducible signal for timing or flaky bugs
obra-superpowers/systematic-debugging | isolate one cause of a reproducible failure
inanna-malick-agent-skills/root-and-branch | find siblings of a confirmed defect
everything-claude-code/python-testing | exercise Python fixtures and failures
inanna-malick-agent-skills/proptest-praxis | compare generated cases to an independent model
inanna-malick-agent-skills/mutation-challenger | try one plausible wrong change
everything-claude-code/ai-regression-testing | catch tests that copied the implementation
everything-claude-code/benchmark-optimization-loop | compare like workloads with quality held
mattpocock-skills/code-review | inspect a bounded diff
obra-superpowers/receiving-code-review | reproduce before accepting advice
core/qa-funnel | inspect the delivered result independently
## Operate
everything-claude-code/git-workflow | select a safe branch and commit strategy
obra-superpowers/using-git-worktrees | isolate concurrent edits when needed
everything-claude-code/github-ops | inspect a PR or issue, get approval to publish
core/release-hygiene | check the actual distribution before release
## Communicate
awesome-copilot/docs-sync-audit | compare live behavior to examples
tronghieu-agent-skills/diataxis-writer | choose tutorial, task, reference or explanation
anthropic-skills/anthropic-pdf | check page layout or forms, tools optional
mattpocock-skills/writing-for-agents | deliver the rule at the point of use
## Agents
anthropic-skills/skill-creator | build and trial a reusable skill
anthropic-skills/mcp-builder | design a tool integration
everything-claude-code/agent-architecture-audit | trace request to payload to outcome
context-engineering-skills/context-optimization | cut measured redundant input
context-engineering-skills/context-compression | preserve decisions across a long session
context-engineering-skills/multi-agent-patterns | split independent work and reconcile
For repeated bugs, systematic-debugging → root-and-branch → poka-yoke.
