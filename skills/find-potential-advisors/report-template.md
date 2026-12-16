# Report Template for Find Potential Advisors

The brief file uses this template. Phase 1 writes the Brief section. The Write agent adds the
rest, in this order. Every section is required. A field with nothing in it says why it's empty.
It is never left out.

The brief holds what the user needs to choose a finalist. Aim for about 20 KB
after the Brief section. Every source, quote and gap for every candidate goes in the evidence file beside it,
`<brief stem>.evidence.md`, which `evidence.js` writes from the run data.

---

## Brief

- **Domain:**
- **Who will use the advisor, and what situation they're in:**
- **Research angles:** (or "none given")
- **Approach preferences:** (or "let the research decide")
- **Other requirements:** (or "none given")
- **Advisors already on the board nearby:** each name, with one line on what they cover
- **Overlaps to avoid (the user's answer):** the user's own words
- **Number of candidates:** (default 10)
- **Hypothetical situation for voice samples:** one concrete situation a user of this advisor
  would bring, in 2 or 3 sentences
- **Research questions:** 3 to 5, one line each

## Research

One subsection per research question:

### <Question>

- What the best sources agree on, in 2 or 3 bullets of one or two sentences. Each bullet ends with
  its URL.
- Where sources disagree, if they do, in one bullet.

## Candidates

A table with one row per candidate. Each cell is one short sentence, with no URLs:

| Name | Approach | Fit for this brief |
|------|----------|--------------------|

## Evaluation

How the rating is worked out. Only items with a URL count:

| Rating | Rule |
|--------|------|
| High | 2+ books AND 5+ hours of talks or podcasts AND 3+ distinctive terms |
| Medium | (1+ book OR 2+ hours) AND 1+ distinctive term |
| Low | anything less |

One row per candidate, sorted High, then Medium, then Low. Numbers only, copied from the computed
ratings. The hours are the sum of the counted minutes:

| Name | Books | Hours of talks | Terms | Rating |
|------|-------|----------------|-------|--------|

Under the table, write: "Counting stops at 2 hours for anyone with fewer than 2 books, because
High needs 2 books. Each source is in the evidence file." Finalists' sources are under Finalists.

**Quote line format.** Every quote in the brief is one line in exactly this form, under each voice
sample: `- "the quoted words, exactly" — https://example.com/page`. The dash is the
one em dash this brief keeps. `check_quotes.py` reads these lines and fetches each page.

## Finalists

One subsection per finalist (2 or 3):

### <Name>

- **Who they are:** 2 or 3 sentences.
- **How they differ from the board:** one line for each nearby advisor named in the Brief.
- **Frameworks we could build:** 1 to 3, each with the source it would come from.
- **Voice sample:** their answer to the Brief's hypothetical situation, 3 to 5 sentences. Built
  from their real quotes and terms. Every phrase in quotation marks is a real quote. List each
  quote used below the sample, one line each, in the quote line format
  (quote, then its URL).
- **Trade-offs:** what they're good and bad at compared with the other finalists.
- **Evidence:** the counted books, talks (with minutes) and distinctive terms, each with its URL.
  Then one line on what is free and what is behind a paywall.

## Recommendation

The recommended finalist and the reason, in one or two sentences.

## What was skipped or not verified

One bullet per item, one line each. Pull them from three places:
- agents that failed, and what was lost because of it, for any candidate,
- facts in the finalists' profiles marked "From memory, not checked:",
- items the finalists' evaluators couldn't find or open (`not_found`).

Keep an item when it could change the choice or the rating. Write "Nothing" only when all three
are empty. End with: "The full list, for every candidate, is in `<evidence file name>`."

## Run record

- Research agents: <n> (one per question)
- Candidate agent: 1
- Profile agents: <n>. Evaluation agents: <n>. The two are different agents.
- Finalists agent: 1. Write agent: 1. Check agents: <n>. Fix agents: <n>.
- Pages opened by research agents: <n>
- Problems the check found and whether they were fixed: one line each, or "none found"

## Chat summary

What the main session says to the user, in this order:

1. The recommendation and the reason, in one sentence.
2. The finalists, one short paragraph each: who they are, why they fit, the rating with its
   counts ("2 books, 6.1 hours, 4 terms"), and their biggest weakness.
3. Strong candidates who were left out, one line each with the reason.
4. **What was skipped or not verified:** the items from that section, or "Nothing."
5. The brief's path and the evidence file's path.
6. The question: which finalist to add.
