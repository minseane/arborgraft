<!-- GENERATED FROM docs/adapters/antigravity.md body_sha256=c401ed5310e627d9105e785f0b5f30781a4693f14bbe673ed4c539b5a9edbfd6 -->
# Using ArborGraft with Antigravity

Open the workbench root containing `AGENTS.md` and `wb.py`. If the host does not load local instructions automatically, point it at the file. Check which working directory, permissions and tools the active session actually has.

## Start with the task

Use `/arborgraft-new` if the host exposes the local skill, or describe the task directly. A missing slash command does not prevent ordinary use. Try “Show me a sample invoice report in chat” before granting permission to create files.

For a small offline tool, name a fresh workspace and the desired behavior. The agent can implement and test it in the same exchange. For an existing app, begin with a read-only inspection. A host planning screen is useful for a large redesign. Do not repeat an approval already granted for the same scope.

## Optional host features

- Verify the installed host's support for skills, hooks and subagents before relying on them. The local entry lives at `.agents/skills/arborgraft-new/SKILL.md`. Avoid duplicate copies of global skills.
- Choose a model appropriate to the task and the user's budget. Use the host's actual session information to identify it. If delegation is permitted, separate writers by directory and give the final merge to one person.
- Keep private files out of remote sessions and external tools unless specifically authorized. A local Python check cannot attest to a host's data policy.
- After a session reset, read the current output, decisions and unconfirmed side effects. If a task stopped midway, verify completion on disk before rerunning it.

## Diagnose independently

Run `python -B wb.py doctor` from the same working directory. If the terminal works but the host fails, compare Python versions, project roots and file permissions. Verify guide and skill paths before changing settings. Do not install an adapter, change global configuration or request broad access merely to open the project.
