# What Claude Code sends to hooks: spike findings

Run on 2026-11-27 with Claude Code 2.1.332, `claude -p` (print mode), model Haiku, a throwaway plugin loaded with `--plugin-dir`. The fixtures in this folder are the real payloads with paths, ids and names replaced by placeholders (`/ROOT/...`, `SESSION`, `AGENT`, `PROMPT`, `TOOLUSE`, `TASK`).

Decision: hooks.json fallback

Frontmatter hooks work in the main session. They do not see anything a subagent or a Workflow agent does. The design needs those writes, so the gate uses `hooks/hooks.json`.

## 1. Do frontmatter hooks in a plugin skill run?

Yes, in the session that invoked the skill. No, for any other agent.

- Typed `/spike:spike-skill`: a PostToolUse entry for the Write and a Stop entry were logged.
- Skill tool call (`Invoke the skill ... using the Skill tool`): same result.
- The skill ran inside a subagent (the subagent called the Skill tool and wrote the file): nothing was logged. No PostToolUse for its Write, no Stop, no SubagentStop.
- The skill ran in the main session and a subagent then wrote `sub.txt`: only the main session's own Write was logged. The subagent's Write was not.
- The skill ran in the main session and a one-agent Workflow then wrote `wf.txt`: the Workflow agent's Write was not logged.

The same hooks declared in `hooks/hooks.json` saw all three: the main Write, the subagent's Write (with `agent_id` and `agent_type: general-purpose`) and the Workflow agent's Write (with `agent_id` and `agent_type: workflow-subagent`).

Consequence: the spec says writes from Step 10's fresh agent, the fallback's Fix agents and the find-potential-advisors workflow count at the Stop. Frontmatter hooks cannot do that.

## 2. Is Stop allowed in skill frontmatter, and what happens in a subagent?

Allowed and honored in the main session. It fired at the end of each turn (twice in one run where a background Workflow finished after the first stop). A block was honored: the model got the reason, answered again, and the hook ran a second time with `stop_hook_active: true` (see `stop_hook_active.json`).

Inside a subagent that invoked the skill, the Stop hook did not fire, and neither did SubagentStop. The main session's Stop fired once, as a plain Stop with no `agent_id`.

From `hooks/hooks.json`, SubagentStop fires for a subagent and for a Workflow agent, with `agent_id`, `agent_type`, `agent_transcript_path`, `last_assistant_message` and `background_tasks` (see `subagent_stop.json`).

## 3. Does `${CLAUDE_PLUGIN_ROOT}` substitute in the hook command?

Yes, in both frontmatter and `hooks.json`. The command `python3 "${CLAUDE_PLUGIN_ROOT}/log.py" post` ran, and the env var `CLAUDE_PLUGIN_ROOT` was also set in the hook's environment, pointing at the `--plugin-dir` folder.

One difference: `CLAUDE_PLUGIN_DATA` was set for `hooks.json` hooks (`~/.claude/plugins/data/<name>-inline` for a `--plugin-dir` plugin) and was not set for frontmatter hooks. It is also not set for the model's Bash tool. So the gate does not use it: the state dir is `ALIGNED_CHECK_STATE_DIR` when set, else `~/.cache/aligned/check-gate`, for the hook and the check scripts alike.

## 4. Is a Stop hook's `systemMessage` shown to the user?

Only in structured output. With `--output-format stream-json --verbose`, the hook's `{"decision":"block","reason":"spike","systemMessage":"spike message"}` produced a stream event `{"type":"system","subtype":"informational","content":"Stop says: spike message","level":"notice"}`. In default text `-p` output nothing about it was printed. The model got the `reason` (it reported "a stop hook ... feedback that only says spike"). Whether an interactive session shows it was not tested (`-p` only).

Note that `systemMessage` is shown on a block here. A pass with a `systemMessage` and no block was not tested.

## 5. Do hooks fire inside Workflow-tool agents?

Frontmatter hooks: no (see 1). `hooks.json` hooks: yes. The `Workflow` tool is reachable from `-p` (it is in the init tool list and a one-agent workflow ran). A PostToolUse for the agent's Write arrived with `agent_id` and `agent_type: workflow-subagent` (`post_write_workflow_agent.json`), then SubagentStop for the same agent.

## Other findings the design can use

- A Stop that arrives while a workflow still runs carries `background_tasks: [{"id", "type": "workflow", "status": "running", "description", "name"}]` (`stop_with_background.json`). The Workflow agent's own SubagentStop carried the same list. A later Stop had `background_tasks: []`.
- Write payload: `tool_input.file_path` and `content`. Edit payload: `tool_input.file_path`, `old_string`, `new_string`, `replace_all`. Both carry `session_id`, `cwd`, `tool_use_id`. Only subagent and Workflow-agent calls carry `agent_id` and `agent_type`; the main session's payload has neither key.
- The Stop payload has `stop_hook_active`, `last_assistant_message`, `background_tasks`, `session_crons`, `transcript_path`. No `agent_id` in the main session's Stop.
- `cwd` in the payload is the folder `claude` was started in.

## Cost of the fallback

The fallback runs a hook on every Skill call, prompt expansion, Write, Edit and stop in every session where the plugin is enabled.

The first version ran `python3` for each one. 100 runs of a script that reads stdin, checks for a missing marker file and exits, under the system `python3` (3.9.6), on a Mac: median 27.5 ms, 90th percentile 33.0 ms, min 22.8 ms, max 37.0 ms (the numbers include the harness's own process start).

Every hook now runs `sh hooks/check_gate.sh <start|record|stop>`. For `record` and `stop`, the script pulls `session_id` out of the input with grep and sed and exits when that session has no `started-*` marker, so Python never starts. For `start`, Python starts only when the input names add-framework, add-advisor or find-potential-advisors. 100 runs of `record` with no marker, on the same Mac: median 5.3 ms, 90th percentile 5.8 ms, min 5.0 ms, max 6.5 ms.

## Python

The check gate needs Python 3.9 or newer, as `python3` or `python`. `check_gate.sh` looks for one only in a session that started a gated skill, and checks that it really runs, so a Windows Store stub or a missing interpreter counts as none. On a Mac without the Command Line Tools, running `/usr/bin/python3` can open an install dialog; this now happens only in a session that started a gated skill, never in other sessions. Without a working Python, `start` prints a `systemMessage` that the gate can't run on this machine, `record` does nothing, and the first `stop` blocks once with CHECK NOT VERIFIED and writes a `no-python` file in the session folder. Every later stop in that session is allowed.

## Not tested

- Whether a PostToolUse hook on `Skill` or a UserPromptExpansion hook (the spec's marker-file fallback) fires, and what its payload holds. This task only tested Write, Edit, Stop and SubagentStop. The plan's marker step needs its own check.
- Whether `systemMessage` shows in an interactive session.
- Whether a Stop block from `hooks.json` inside a subagent (SubagentStop block) is honored. Only logging was tested.
- Other Claude Code versions. Hook behavior for skills may change; the test file should detect this.

## Task 7 real runs

Run on 2026-11-27 with `claude -p --model haiku --plugin-dir <this worktree> --permission-mode bypassPermissions --output-format stream-json --verbose`, `CLAUDE_PID` unset, with the real `hooks/hooks.json`. No `hooks` field was needed in `.claude-plugin/plugin.json`: `hooks/hooks.json` loaded on its own. The state dir at that time was `~/.claude/plugins/data/aligned-inline/check-gate/<session_id>/` (`CLAUDE_PLUGIN_DATA` plus `check-gate`). It is now `~/.cache/aligned/check-gate/<session_id>/` (see the Task 13 section).

- a. Typed `/aligned:add-framework` (told to stop after loading the skill): `started-add-framework` appeared in the session's folder. The UserPromptExpansion hook matched the real payload, so `check_gate.py` needed no change.
- b. A prompt asking for the Skill tool to load `aligned:add-framework`: `started-add-framework` appeared. The PostToolUse `Skill` hook matched the real payload, so no change here either.
- c. In a scratch project, load the skill, then Write only `frameworks/demo/prompt.md` (`# Demo`) and end the turn: `record` logged the write to `main.jsonl`, and the Stop hook blocked three times in a row. Each block's reason started "The check gate found problems in what add-framework made, so this turn can't end yet." and the model's replies showed it reading the five problems. The fourth stop was allowed with the `systemMessage` "CHECK NOT PASSED: add-framework. The check gate blocked 3 times in a row and now lets the turn end.", which matches the cap of 3. The model's final reply started "CHECK NOT PASSED: add-framework".

Because both start paths matched, no new fixture or hook change came out of these runs. The scratch session folders were deleted afterward.

## Real runs (Task 13)

Run on 2026-11-27 with `env -u CLAUDE_PID claude -p ... --plugin-dir <this worktree> --model sonnet --permission-mode bypassPermissions --output-format stream-json --verbose`, in scratch git projects.

The first runs found a bug: `check_quotes.py` ran in the model's Bash tool, where `CLAUDE_PLUGIN_DATA` is not set, so it saved its result in `~/.cache/aligned/check-gate/`. The Stop hook had `CLAUDE_PLUGIN_DATA` set and looked in a different folder, so the session could never clear the gate. The state folder is now `ALIGNED_CHECK_STATE_DIR` or `~/.cache/aligned/check-gate` for both. The runs below are the reruns after the fix.

- Run 1, a fresh empty project (a README and comment-header advisor and framework registries), `/aligned:add-advisor Kent Beck. Build one framework only.` (45 turns, max 150): the session built the advisor and one framework (3X) and committed. The gate never blocked. The Stop hook's message was "Checked: framework 3x-explore-expand-extract, advisor kent-beck. Problems: none." The final reply did not start `CHECK NOT PASSED`.
- Run 2, a copy of that project with Kent Beck's files already saved and a passing quote check saved for the research file. The session was told to add one Voice quote line with Edit and end without running any check. The gate blocked at that stop. The reason named two problems: the Voice section had 13 quote lines (limit 8 to 12), and "No quote check result for the current content of docs/advisors/new_advisors/v_kent-beck.md". The session answered with a `Still running add-advisor:` line, which the gate accepts, and the turn ended. The gate caught the changed file on its own, and the old saved result did not count.
- The old plugin-data folder stayed empty. The hook state (`started-add-advisor`, `main.jsonl`, `quote-checks/`) landed in `~/.cache/aligned/check-gate/`. These folders were deleted afterward.
