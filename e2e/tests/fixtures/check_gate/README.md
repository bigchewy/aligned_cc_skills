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

The fallback runs a Python start on every Write, Edit and stop in every session where the plugin is enabled. 100 runs of a script that reads stdin, checks for a missing marker file and exits, under the system `python3` (3.9.6), on a Mac: median 27.5 ms, 90th percentile 33.0 ms, min 22.8 ms, max 37.0 ms (the numbers include the harness's own process start). A node or shell hook was not measured.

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

Run on 2026-11-27 in a scratch project (a git repo with a README and a comment-header `advisors/registry.yaml` and `frameworks/registry.yaml`), with `env -u CLAUDE_PID claude -p ... --plugin-dir <this worktree> --model sonnet --permission-mode bypassPermissions --output-format stream-json --verbose`.

Evals: none of the changed files appear in `e2e/trigger-map.yaml`, and no scenario mentions add-advisor, add-framework or find-potential-advisors, so the selection was empty (0 calls).

- Run 1, `/aligned:add-advisor Kent Beck. Build one framework only.` (58 turns, max 150): the session built the advisor, one framework (3X) and committed. The gate blocked 3 times, then let the turn end. The final reply started `CHECK NOT PASSED: add-advisor`. Every block gave the same reason: "Problems: 1 - No quote check result for the current content of docs/advisors/new_advisors/v_kent-beck.md. Run: python3 <plugin>/skills/_shared/check_quotes.py docs/advisors/new_advisors/v_kent-beck.md". Running `check_advisor.py kent-beck --root <scratch> --offline` afterward printed `Quotes: found 16, marked by hand 0, missed 0` and `Problems: none`.
- Why it blocked: this is a bug in the plugin. `check_quotes.py` ran in the model's Bash tool, where `CLAUDE_PLUGIN_DATA` is not set, so `state_dir()` fell back to `~/.cache/aligned/check-gate/` and saved the result there. The Stop hook has `CLAUDE_PLUGIN_DATA` set, so it looked in `~/.claude/plugins/data/aligned-inline/check-gate/` and found nothing. The offline check run by hand from a plain shell reads the fallback folder, so it passed. The model could not clear the block.
- Run 2, the same advisor told to skip Step 10 and end after Step 9 (26 turns, max 40): the gate blocked 3 times, then let the turn end. The final reply started `CHECK NOT PASSED: add-advisor`. The block reason was the same missing quote check result. This run shows the gate fires after a skipped Step 10, but the reason shown is the state folder mismatch, so it does not prove the gate catches a skipped step on its own.
- State landed in `~/.claude/plugins/data/aligned-inline/check-gate/<session>/` (`started-add-advisor`, `started-add-framework`, `main.jsonl`). The run 1 `main.jsonl` logged 15 writes.
