# Runs Per Prompt — Sources

All pages opened on 2026-12-10. Research file: `docs/advisors/new_advisors/v_ethan-smith.md`.

## Whose method this is

Demystifying Randomness in AI, by Gregory Druck, PhD (Graphite's Chief AI Officer) and Ethan Smith, 14 Apr 2026. The prompt credits Druck by name. https://graphite.io/research/demystifying-randomness-in-ai and its takeaways page https://graphite.io/research/summary-demystifying-randomness-in-ai

## Phases

- Phase 1, The Prompts and the Question: Track By Surface, Track By Question Variations and Share Of Answers, from AEO Is The New SEO (Ethan Smith). https://graphite.io/five-percent/research/aeo-is-the-new-seo. Real prompts over guessed ones: How To Gather Real AI Prompts. https://graphite.io/research/how-to-gather-real-ai-prompts
- Phase 2, Clean Runs: "Use a new chat for each prompt and disable memory," and extra doubt for answers without web search, from Demystifying Randomness in AI. The line "A score alone does not show why it is high or low, or why it changed." is from AEO Tools (Ethan Smith, Sean McGlinchey, Gregory Druck), https://graphite.io/research/aeo-tools, and is used only as that line.
- Added: asking a tool vendor how many runs it makes per prompt, which surfaces it checks, and whether it reports intervals. The AEO Tools page doesn't give that advice; the questions are ours, built from the study's rules.
- Phase 3, How Many Runs: at least 10 runs; 5.6% mean error and 98.6% within 10 points at 10 runs; about 167 responses at 50% and 22 at 100% for a 15-point interval; sequential sampling saving about 34% to 40%. Demystifying Randomness in AI. The interval is the study's own: "We can compute a confidence interval for our estimate of p using the Wilson score interval (formula in the Appendix)." (Visibility Confidence Intervals section).
- Phase 4, Read the Number: visibility before position; position defined only when the entity appears. Demystifying Randomness in AI and its takeaways page.
- Phase 5, Real or Noise: "If the confidence intervals do not overlap, the difference is statistically significant"; otherwise "a statistical significance test" for visibility and for position (Tracking Over Time section, formulas in the Appendix); 10 runs tells 75% from 25% but not from 50%, 50 runs tells 50% from 30% but not from 40%; track weekly or biweekly; daily tracking risks reading noise as signal. Demystifying Randomness in AI.
- Phase 6, The Tracking Plan: Added: the plan collects the decisions from Phases 1 to 5 into one list someone can run each period.
- Added: Phase 1's opener for someone who arrives with a change already ("Don't call it yet"), and asking for run counts in Phase 1. It follows from "Do not rely on a single response"; the wording and "a few runs can swing 10 points" are ours (five runs at 60% spans about 23% to 88%, worked out below).
- Added: the test names "z-test" for visibility and "t-test" for position. The study says to run a significance test and gives the standard-error formulas in its Appendix, but doesn't name either test; the names are ours.
- Added: "cut prompts, not runs" when the budget is short. It follows from the study's finding that 10 runs is the floor, but the line is ours.
- Added: the five-runs-at-60% interval (about 23% to 88%), worked out with the Wilson formula to show why a few runs can't support a claim.
- Added: pooling appearances across a topic's prompts for a topic number. The study estimates per prompt; pooling is a simplification for reporting.
- Added: "Promise the method and the measurement, not a number." Ethan's pages publish error rates, not promises; the line is ours.

## Lines quoted as Ethan's own words

- "Do not rely on a single response." — https://graphite.io/research/demystifying-randomness-in-ai (co-written with Gregory Druck)
- "In AI, the same question can yield different answers each time." — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "Existing tools are guessing based on dubious underlying data." — https://graphite.io/research/how-to-gather-real-ai-prompts
- Used as plain guidance, not quoted: "Tracking a single question only tells you your performance for that one question." (https://graphite.io/five-percent/research/aeo-is-the-new-seo), "Track weekly or biweekly." and "If tracking daily, take care not to interpret noise as signal." (https://graphite.io/research/demystifying-randomness-in-ai), "A score alone does not show why it is high or low, or why it changed." (https://graphite.io/research/aeo-tools)

## Credit to others

- Gregory Druck, PhD: co-author of Demystifying Randomness in AI.
- Sean McGlinchey and Gregory Druck: co-authors of AEO Tools.

## Kept out

The research file's "From memory, not checked" lines (the "dirty secret" line, the Mixergy line, the podcast hours, Reforge content) are not used in this framework.
