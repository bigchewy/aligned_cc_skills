# Close the Loop — Sources

The name "Close the Loop" is ours. The steps come from Boris Cherny's two published threads of tips and his Lenny's Podcast interview. Research notes are in `docs/advisors/new_advisors/v_boris-cherny.md`. Pages opened on 2026-11-27:

- Thread A, his own setup, 2 January 2026: [twitter-thread.com](https://twitter-thread.com/t/2007179832300581177) (original [x.com](https://x.com/bcherny/status/2007179832300581177))
- Thread B, his team's tips, 31 January 2026: [twitter-thread.com](https://twitter-thread.com/t/2017742741636321619) (original [x.com](https://x.com/bcherny/status/2017742741636321619))
- [Lenny's Podcast, "Head of Claude Code: What happens after coding is solved,"](https://www.lennysnewsletter.com/p/head-of-claude-code-what-happens) 19 February 2026

## Phases

- **Phase 0, What's New in How to Work:** Added. The freshness check exists because the tips date from early 2026. It follows the "Check What's New First" section of `advisors/prompts/boris-cherny.md`.
- **Phase 1, The Work and the Mistake:** Added. Picking one kind of work and one mistake is ours. "There is no one correct way to use Claude Code" and "surprisingly vanilla" ([Thread A](https://twitter-thread.com/t/2007179832300581177)) are why it starts from the user's own mistake rather than a feature tour.
- **Phase 2, How Claude Checks Its Work:** "give Claude a way to verify its work. If Claude has that feedback loop, it will 2-3x the quality of the final result" and "Verification looks different for each domain" ([Thread A](https://twitter-thread.com/t/2007179832300581177)).
- **Phase 3, The Plan:** "Most sessions start in Plan mode" ([Thread A](https://twitter-thread.com/t/2007179832300581177)); "Pour your energy into the plan so Claude can 1-shot the implementation" and "switch back to plan mode and re-plan" ([Thread B](https://twitter-thread.com/t/2017742741636321619)).
- **Phase 4, The Rule:** "Anytime we see Claude do something incorrectly we add it to the CLAUDE.md, so Claude knows not to do it next time" ([Thread A](https://twitter-thread.com/t/2007179832300581177)); "Update your CLAUDE.md so you don't make that mistake again" ([Thread B](https://twitter-thread.com/t/2017742741636321619)).
  - Added: trimming a long CLAUDE.md to the lines Claude has actually broken. Ours.
- **Phase 5, The Repeated Steps:** "If you do something more than once a day, turn it into a skill or command" ([Thread B](https://twitter-thread.com/t/2017742741636321619)); subagents and a permissions hook ([Thread B](https://twitter-thread.com/t/2017742741636321619)).
  - Added: pre-allowing safe commands in shared project settings. Thread B describes a hook that auto-approves safe requests; the settings form is ours, checked against the current docs at run time.
- **Phase 6, The Change List:** Added. Five changes at most, verification first, is the plugin's close.

## Boris's words used in the prompt and examples

Every quoted line in `prompt.md` is listed above with its thread. The examples put only coaching lines in his mouth, not quotes from his posts. An earlier version of the Phase 0 and Phase 6 examples described a specific Threads post about browser checks; no such post was confirmed, so those now use placeholders that a real run fills from its search. The Next.js developer in `examples.md` is made up.

## Credit

- Cat Wu, head of product for Claude Code: one of the sources Phase 0 checks for newer practice.
