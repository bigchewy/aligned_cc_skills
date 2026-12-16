---
name: find-potential-advisors
description: "Use when exploring a new domain for the Virtual Board, looking for real experts to model as advisors, or before running add-advisor on someone not yet chosen."
---

# Find Potential Advisors

Finds real experts for a domain, counts how much of their own material is public, and
recommends 2 or 3 finalists to turn into advisors with `/aligned:add-advisor`. Works for any
domain: trauma, leadership, design, growth, medicine, negotiation.

**Output:** one brief file, filled in from `report-template.md`, and a short summary in chat.

**The plugin checks this work.** The plugin runs the checks itself every time the session tries
to end its turn, and won't let the turn end while one fails. It checks the brief's quotes: the
brief needs a saved quote check result for its current content. Write the brief with the Write
or Edit tool, never with a shell command (sed, echo, a script), because the plugin only sees
Write and Edit. While the workflow runs in the background, the plugin does not check the brief. Once the workflow
finishes, the plugin checks the brief at the next stop.
After three blocks in a row the plugin lets the turn end. Then the reply must start with
`CHECK NOT PASSED: find-potential-advisors` and list what is unfinished.

**Pausing.** When you stop to ask the user something before the work is finished, put a line in
the reply that starts exactly `Still running find-potential-advisors:` and says what you are
waiting for. For example: `Still running find-potential-advisors: waiting for your answer on
which nearby advisors to stay away from.` That line lets the turn end. The Phase 1 interview
questions and the `too_few` question are pauses.

## The core rule

**Each phase is done by different agents, and every count and quote in the report has a URL.**

- The agent that picks a candidate is the worst one to grade them. So candidates are profiled
  by one agent and evaluated by another, which gets their names and nothing else.
- Search snippets are wrong often enough to matter. In one run, two snippets gave episode
  lengths that were 15 and 20 minutes off from the episode pages. Only opened pages count.
- A report from memory looks just like a researched one unless it shows its sources. So the
  report shows every URL, every sum, and what was skipped.

Eight runs in a row merged these phases and guessed the ratings. `anti-examples.md` shows how.
`examples.md` shows what the evidence should look like.

> **Path Resolution:** Resolve `{base-directory}` from the "Base directory for this skill:" line
> printed at skill load. If compressed, Glob `$HOME` for `**/.claude-plugin/plugin.json`, take the
> parent of the matched `.claude-plugin/` dir as the plugin root, and compute `{base-directory}`
> as `<plugin-root>/skills/find-potential-advisors/`. See `skills/_shared/resolve-skill-path.md`.

## Invocation

```
/aligned:find-potential-advisors                          # interview first
/aligned:find-potential-advisors docs/plans/my-brief.md   # use an existing brief
```

## Phase 1: Interview

The main session does this part. The brief it produces is the Brief section of
`report-template.md`.

If a brief path was given, read it and check every field in the template's Brief section.
Ask only for the fields that are missing.

Otherwise, go through these one at a time. Skip a question when you're highly confident of the
answer from what the user said or from files you've read. Don't skip one by guessing. Ask the
ones you can't answer with confidence.

1. What domain should this advisor cover?
2. Who will use the advisor, and what situation are they in?
3. Any contexts, groups of people or uses the research should focus on? (optional)
4. Any preference for the kind of approach, or should the research decide? (optional)
5. Anything else: cultural context, safety concerns, outcomes? (optional)
6. **Overlaps.** Read `skills/_shared/resolve-advisor-source.md` and follow it to get the
   merged advisor list. Find the advisors whose domains are near this one. Always do this
   lookup, even when you skip the question.
   - If the user already said which advisors to stay away from, or it's clear (for example,
     no one nearby), don't ask. Write your assumption in the brief and say it in one line when
     the search starts, so the user can correct it.
   - If there are nearby advisors and you can't tell which the user wants kept separate, name
     them, one line each, and ask: "Which of these should the new advisor stay away from, and
     is there anyone else?"
7. How many candidates? (default 10)

Then write the brief to `docs/plans/YYYY-MM-DD-find-advisor-<domain>-brief.md`. Include a
hypothetical situation for the voice samples and 3 to 5 research questions. Write both
yourself from the interview.

## Phases 2 to 6: Run the workflow

If the Workflow tool is available in this session, use it. It refuses a script that is outside the
project, and the plugin usually is. Copy `{base-directory}/workflow.js` into your scratchpad
directory with `cp`, or into the project's folder if you have no scratchpad. Then call the tool:

- `scriptPath`: the copy's absolute path
- `args`:
  - `brief_path`: the brief's absolute path
  - `skill_dir`: `{base-directory}`
  - `research_questions`: the questions from the brief
  - `candidate_count`: the number from the brief
  - `exclude`: every advisor named under "Advisors already on the board nearby", plus anyone
    else the user named

The script runs each phase with its own agents:
1. One research agent per question.
2. One agent picks the candidates.
3. Each candidate gets a profile agent. A different agent then evaluates them.
4. The script works out each rating from the counted items that have URLs.
5. One agent picks the finalists.
6. One agent writes the brief.
7. A fresh agent checks the brief, with one round of fixes.

With 10 candidates and 4 questions, that's about 30 agents.

It runs in the background. Tell the user in one or two sentences that it has started and
roughly how many agents it will use. Then carry on. If this skill was started from inside
another task, go back to that task while the workflow runs.

When the workflow finishes, first write the evidence file. Run
`node {base-directory}/evidence.js <output file> <brief path>`, where the output file is the one
named in the finish notice. It writes every source for every candidate to the brief's stem plus
`.evidence.md`, beside the brief. If the run failed before it had candidates, the script says
there is nothing to write. Skip it then.

Then read the result:

- **`done`:** read the brief. Run the quote check below. Then give the user its Chat summary
  section. If `problems` isn't empty, add each problem to the "What was skipped or not verified"
  list you show.
- **`too_few`:** fewer than 2 candidates rated High or Medium. Show the Chat summary, then ask
  which to do: widen the search, lower the bar, or go ahead with the best candidate.
- **`failed`:** say which step failed, from `skipped`. Offer to rerun with `resumeFromRunId`, so
  the finished agents aren't paid for twice.

**Quote check, after the brief is written.** The workflow script does not run it. The main
session does:

1. Run `python3 {base-directory}/../_shared/check_quotes.py <brief path>`. It fetches each
   quote's page and prints the counts `Found`, `Marked by hand` and `Missed`, then each miss.
2. Start the Check agent from `agent-prompts.md`. Give it the misses and the brief path. For
   each miss it reads the source, then either writes a line `- "<words>": <what it read>` into
   the marks file, or reports the quote for removal. The marks file is the brief's stem plus
   `.quote-marks.md`, for example `2026-11-27-find-advisor-pricing-brief.quote-marks.md` beside
   the brief. Only the Check agent writes the marks file. Remove each quote it reports.
3. Run `python3 {base-directory}/../_shared/check_quotes.py <brief path>` again. The saved
   quote result depends on the brief and its marks file, so any change to either one means this
   step runs again.
4. The Chat summary pastes the last output of that run, and gives the Found, Marked by hand and
   Missed counts.

If check_quotes exits 2, this machine can't fetch the quotes. The Chat summary starts with
`CHECK NOT PASSED: find-potential-advisors` and says the quotes couldn't be checked from this
machine.

## If the Workflow tool is not available

Run the same agents with the Agent tool. Every agent gets this line, then its inputs:
`Read {base-directory}/agent-prompts.md, the section "## <Section>", and follow it.`

Make a task list with one item per agent below. Check each item off when its agent returns.

1. **Research.** One agent per research question, all at once. Give each one the brief path and
   its question. Wait for all of them.
2. **Candidates.** One agent. Give it the brief path, the candidate count, the names to leave
   out, and all the research results.
3. **Profile, then evaluate.** Start one Profile agent per candidate, all at once. When one
   returns, start an Evaluate agent for the same person. The evaluator must be a different agent,
   and it gets the name only.
4. **Ratings.** Write the evaluations to a JSON file: an array with one object per candidate,
   holding `name`, `books`, `talks` (each with `minutes`) and `distinctive_terms`. Count only
   items with URLs. Run `node {base-directory}/rate.js <file>`. It prints each candidate with the
   counted books, talk minutes, hours, counted terms and the rating, sorted High to Low. Use
   those ratings as they are. The rubric under Evaluation in `report-template.md` says what each
   rating means.
5. **Too few?** If fewer than 2 candidates are High or Medium, start a Write agent for the
   sections up to Evaluation. Then stop and give the user the three choices.
6. **Finalists.** One agent. Give it the strong candidates, ranked, with their profiles and
   evaluations.
7. **Write.** Save all the results as one JSON file with the fields `research`, `candidates`,
   `profiles`, `evaluations` (as `rate.js` printed them) and `skipped`. Run
   `node {base-directory}/evidence.js <file> <brief path>`, which writes the evidence file beside
   the brief. Then start one Write agent. Give it the research, a line and the rating for each
   candidate, the full profiles and evaluations of the finalists only, the finalists, and the
   evidence file's path.
8. **Check.** A fresh agent with the brief path and the ratings from `rate.js`. If it finds
   problems, start a Fix agent, then a second Check agent.
9. **Quote check.** After the brief is written and checked, the main session runs
   `python3 {base-directory}/../_shared/check_quotes.py <brief path>`. A Check agent gets the
   misses and the brief path. For each miss it reads the source, then either writes a line
   `- "<words>": <what it read>` into the brief's stem plus `.quote-marks.md` beside the brief,
   or reports the quote for removal. Only that agent writes the marks file. Remove each quote it
   reports. Then run `check_quotes.py <brief path>` again. The saved quote result depends on the
   brief and its marks file, so any change to either one means this step runs again. The Chat
   summary pastes the last output and gives the Found, Marked by hand and Missed counts. If
   check_quotes exits 2, the Chat summary starts with `CHECK NOT PASSED: find-potential-advisors`
   and says the quotes couldn't be checked from this machine.

Then report the result the same way as in the workflow section above.

## Phase 7: The user picks

Give the user the brief's Chat summary. It has the recommendation, the finalists with their
counts, who was left out, **What was skipped or not verified**, the brief's path, and the
question of which to add.

When they pick, write the choice into the brief. Then tell them the next step is
`/aligned:add-advisor <name>` with the brief as its research file. The evidence file has more
sources for that person, and has them for anyone who wasn't a finalist.

## Red flags

If you catch yourself thinking any of these, stop and run the step as written:

| Thought | What's true |
|---------|-------------|
| "I'll merge research and candidate-finding into one agent to save time." | The agent that finds a candidate then grades them. That's how eight runs went wrong. |
| "The search snippet gives the episode length." | Snippets were off by 15 and 20 minutes from the pages. Open the page. |
| "I know he did that project, from memory." | It goes in "What was skipped or not verified," not in the recommendation. |
| "Four books and lots of talks. Clearly High." | High needs 5 counted hours with URLs. Count them. |
| "I'll guess which advisors to steer clear of." | If you can't tell, ask question 6. If you can, write the assumption in the brief and say it. |
| "I'll write the voice sample myself." | Build it from real quotes with URLs. |
| "The report looks fine, so I'll skip the check." | The check is how you find out. Run it. |
| "This is a side task. I'll keep it small." | The user builds an advisor on it. Run the workflow and go back to the main task. |
| "Nothing was skipped, so I'll leave that section out." | Write "Nothing." Leaving it out reads as hiding it. |

## Files

- `workflow.js`: the Workflow script for Phases 2 to 6.
- `evidence.js`: writes the evidence file from the run's saved result.
- `rate.js`: works out the ratings when the Workflow tool isn't available.
- `agent-prompts.md`: instructions for each agent. The script and the fallback both use it.
- `report-template.md`: the brief's sections, the rating rubric, and the Chat summary shape.
- `examples.md`: evidence done right, from a real run.
- `anti-examples.md`: the ways real runs went wrong.
