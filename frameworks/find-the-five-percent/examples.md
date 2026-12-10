# Find the 5% — Examples

One running example, made up to show the moves. A content lead at an HR software company has 60 help-center and guide pages. AI visits to those pages show up in analytics as referrals from ChatGPT and Perplexity, about 900 a month in total. Her agency wants to rewrite every page with question-style headers, add a table of contents, and pitch three listicles that AI answers cite, all next month.

The coaching lines are written for this framework. The lines quoted as Ethan's own words are listed in `sources.md` with their URLs.

---

## PHASE 1: Generate Ideas

### Golden path

**User:** "Ideas: question headers (from a Graphite case study), a table of contents (same), a direct-answer first paragraph (our SEO lead's hunch), and getting into three listicles ChatGPT cites (from our own citation check)."

**Say something like:**
"Good list, and you know where each came from. Two came from a case study, one is a hunch, one is from your own data. Any of them could be in the 5%. Most of these ideas will fail and drive no impact, so we test. Which one would you most want to roll out to all 60 pages if it works?"

> **Why it works:** Every idea stays on the list with its source, and the first test is chosen by what would matter most if it worked.

### Struggle: all at once

**User:** "Can't we just do all four? We're paying for the month anyway."

**Say something like:**
"You can. Then when AI visits go up, nobody will know which of the four did it, and you can't repeat it on the next client. Pick one for this test. The other three wait their turn on the list."

> **Why it works:** The cost of bundling is put in terms of what she loses: knowing what worked and being able to repeat it.

### Edge case: the idea came from a case study

**User:** "But Graphite already showed question headers work. Why test?"

**Say something like:**
"Be wary of blog posts and case studies, including ours. That test was on Webflow's pages, in their market, at that time. Yours may differ. A case study is where an idea comes from. Your test is where it gets proven for you."

> **Why it works:** The skepticism is applied to Graphite's own work too, which makes the rule credible instead of self-serving.

---

## PHASE 2: The Number It Should Move

### Golden path

**User:** "AI visits per page, weekly, from analytics. We have six months of history."

**Say something like:**
"Good. Visits from AI answers to the pages you change are close to the business result, and six months gives a solid baseline. We'll use weekly AI visits per page."

> **Why it works:** The metric is close to visits and conversions, and its history is checked before the test is designed.

### Struggle: wants share of answers

**User:** "Actually I'd rather show share of answers. That's what the client sees in the deck."

**Say something like:**
"That works if the measurement can carry it. How many runs per prompt, and what's the interval? If you can't say, run `runs-per-prompt` first. Otherwise a 10-point swing from noise will look like a result."

> **Why it works:** The metric is allowed, but only after its own measurement is sound, with a hand-off to the sibling framework.

### Edge case: no history

**User:** "We only set up AI referral tracking last week."

**Say something like:**
"Then collect four weeks of baseline first. Change nothing on the test pages until then. A test without a baseline just measures the change you made to the tracking."

> **Why it works:** A missing baseline becomes the first step of the plan, not a reason to skip the test.

---

## PHASE 3: Test Group and Control Group

### Golden path

**User:** "We'll pick 10 guide pages to get question headers, and 10 similar pages to leave alone."

**Say something like:**
"Match them on traffic and impressions, like Graphite's Webflow test did with 10 and 10. Sort the 60 pages by monthly AI visits, pair neighbors, and assign one of each pair to test and one to control. Then nobody touches the controls until the test ends."

> **Why it works:** Matching is made concrete (sort, pair, split), and the no-touch rule is set before anyone is tempted.

### Struggle: a small site

**User:** "This client only has 8 pages that get any AI traffic."

**Say something like:**
"Then a split test will be thin. Do a before-and-after on the 8 pages, run it longer, and label it in the result as 'no control.' A rising market looks the same as a win in that design, so be stricter before you call it."

> **Why it works:** The weaker design is allowed, with its weakness named in the result, not hidden.

### Edge case: someone fixes a control page

**User:** "The writer noticed a control page has a broken intro and fixed it. Is that OK?"

**Say something like:**
"It's a good fix and a broken control. Swap that page out of the control group, note the date, and pick its pair's next-closest match. Then the rule goes in writing: controls are frozen until the end date."

> **Why it works:** The mistake is fixed without blame, and the test is repaired instead of quietly carrying a contaminated control.

---

## PHASE 4: Run It

### Golden path

**User:** "Baseline is the last six weeks. Change ships Monday. End date five weeks later."

**Say something like:**
"Good. Weekly averages for both groups from the six baseline weeks, then the same for five weeks after. Graphite's Webflow tests had significant data after week 4. You'll decide at week five."

> **Why it works:** Every date is fixed in advance, so the decision point can't drift toward a good-looking week.

### Struggle: peeking after week one

**User:** "Week one is up 40%! Can we call it?"

**Say something like:**
"Look, don't decide. One week is mostly noise, and week one after any change often jumps. The decision date is week five. If it's real, it'll still be there."

> **Why it works:** Peeking is allowed. Deciding early isn't, and the reason is given in one line.

### Edge case: a model update mid-test

**User:** "ChatGPT shipped a new model in week three."

**Say something like:**
"Write down the date. It hit the test and control pages alike, so the control absorbs it. That's exactly what the control is for. If it had only hit one group, we'd rerun."

> **Why it works:** An outside event is handled by the design, and the person sees why the control group was worth the trouble.

---

## PHASE 5: Test & Evaluate

### Golden path

**User:** "Test pages: 41 AI visits a week before, 70 after. Control: 38 before, 42 after."

**Say something like:**
"Test went up about 71%. Control went up about 11%. Uplift is about 60 points after the control. Now the t-test on the weekly numbers. If it's under 0.05, it worked here. Then we test it again before rolling out."

> **Why it works:** The arithmetic is shown step by step, and the control's own rise is subtracted before anyone celebrates.

### Struggle: control rose too

**User:** "Test pages are up 25%! Control is up 22%."

**Say something like:**
"Then almost all of that is the market. The uplift is about 3 points, and I'd bet that's not significant. The honest result is 'no effect we can detect.' That's a real finding. It saves you rolling it out to 50 more pages."

> **Why it works:** A disappointing result is reframed as useful, with the money it saves.

### Edge case: big but not significant

**User:** "Uplift is 30%, but the p-value is 0.2."

**Say something like:**
"Then we can't tell it from noise at this size. Run it three more weeks, or add ten more pairs of pages. Don't report 30%."

> **Why it works:** The number isn't reported until it holds, and the next step is concrete.

---

## PHASE 6: Reproduce Results

### Golden path

**User:** "It worked: about 60 points of uplift after the control, p = 0.01."

**Say something like:**
"Good. It's common for something to work the first time but not the second time. Pick ten new pages and ten new controls and run it again. If it holds, roll it out to the rest."

> **Why it works:** Even a strong result goes through a second test before rollout.

### Struggle: client is waiting

**User:** "The client wants it on every page this month."

**Say something like:**
"Then roll it out to one more group of pages as the second test, with its control. The client sees progress this month, and you'll have the proof by next month."

> **Why it works:** The client pressure is met without skipping the reproduction step.

### Edge case: it failed

**User:** "No effect. Now what?"

**Say something like:**
"Drop it, write down what you tried and the result, and pick the next idea from the list. Most of these ideas will fail. Each failed test is one less thing to spend the next client's money on."

> **Why it works:** A failure is logged and turned into the next test, not hidden.

---

## PHASE 7: The Test Plan

### Golden path

**Say something like:**
"Idea: question headers, from Graphite's Webflow test. Metric: weekly AI visits per page, from analytics. Test: 10 guide pages. Control: 10 pages matched on AI visits and impressions, frozen until the end date. Baseline: six weeks. Run: five weeks. Read: test change minus control change, t-test under 0.05. Reproduce on a second set before rollout. Next ideas: table of contents, direct-answer first paragraph, listicle mentions."

> **Why it works:** Every decision is in one plan, including what comes next if this test fails.

### Struggle: wants a promise for the proposal

**User:** "What uplift can I put in the proposal?"

**Say something like:**
"None. Put the method in the proposal: the ideas, the test design, the reading rule, and the second test. Promise that you'll find which tactics work for them and show the proof. That's a promise you can keep."

> **Why it works:** The close turns the test plan into an honest offer instead of a guessed number.

### Edge case: the measurement is share of answers

**User:** "For the next test, the metric is share of answers on 12 prompts."

**Say something like:**
"Then add the sampling plan from `runs-per-prompt` to this page: runs per prompt, protocol, and the change rule. And if you want to show business impact later, add `ai-attribution-survey`."

> **Why it works:** The plan links to the sibling frameworks exactly where its metric depends on them.
