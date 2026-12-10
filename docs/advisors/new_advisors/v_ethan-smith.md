# Ethan Smith: Advisor Research

> **Evidence base.** Pages opened on 2026-12-10 with WebFetch, all on graphite.io and lennysnewsletter.com.
> Started from the find-potential-advisors brief at `AEO/docs/plans/2026-12-10-find-advisor-aeo-offering-brief.md`
> (Ethan Smith finalist section, his Evaluation row, and the Research sections), which picked him for
> measurement: how many runs per prompt before a change is real, control-group testing, and what an agency can
> honestly promise. The fetch tool returns short exact excerpts, so long passages exist only as several short
> quotes. Two of the studies used here are co-written: Demystifying Randomness in AI with Gregory Druck, PhD
> (Graphite's Chief AI Officer), and Parametric Knowledge Optimization with Gregory Druck and Bevin Benson. The
> AEO Tools study is by Ethan Smith, Sean McGlinchey and Gregory Druck. The Webflow case study names no author;
> it is Graphite's. Methods from co-written work are credited to the co-authors by name in the frameworks.

## Who

- CEO of Graphite (graphite.io), described on his author page as a research-driven growth agency with clients
  including Webflow, Adobe and Upwork. Adjunct professor at IE Business School. Teaches SEO and AEO at Reforge.
  Earlier advised Masterclass, Robinhood and Honey on growth. (Author page, paraphrased by the fetch tool.)
- Writes and co-writes Graphite's "Five Percent" research (about 21 articles listed on the author page, 2024 to
  2026).
- Guest on Lenny's Podcast, "The ultimate guide to AEO," 14 Sep 2025. The transcript is paywalled.

## Sources

- AEO Is The New SEO (Ethan Smith, 15 Apr 2025): https://graphite.io/five-percent/research/aeo-is-the-new-seo
- Demystifying Randomness in AI (Gregory Druck and Ethan Smith, 14 Apr 2026): https://graphite.io/research/demystifying-randomness-in-ai
- Demystifying Randomness in AI: Key Takeaways (14 Apr 2026): https://graphite.io/research/summary-demystifying-randomness-in-ai
- Parametric Knowledge Optimization (Gregory Druck, Ethan Smith and Bevin Benson, 16 Oct 2026): https://graphite.io/research/parametric-knowledge-optimization
- Last-Touch Attribution Only Captures 10% of n8n's AEO Conversions (Ethan Smith, 17 Jun 2026): https://graphite.io/research/n8n-attribution-gap
- How To Gather Real AI Prompts (Ethan Smith, 14 Oct 2026): https://graphite.io/research/how-to-gather-real-ai-prompts
- AEO Tools (Ethan Smith, Sean McGlinchey and Gregory Druck, 20 Nov 2026): https://graphite.io/research/aeo-tools
- Webflow case study, table of contents and headers-as-questions tests (Graphite, Jan 2026): https://graphite.io/five-percent/case-studies/webflow-llm-signups
- The ultimate guide to AEO, Graphite's video page for the Lenny's Podcast episode (Mar 2026): https://graphite.io/five-percent/the-ultimate-guide-to-aeo-on-lennys-podcast
- Lenny's Podcast episode page (14 Sep 2025): https://www.lennysnewsletter.com/p/the-ultimate-guide-to-aeo-ethan-smith
- Ethan Smith author page on Five Percent: https://graphite.io/five-percent/authors/ethan-smith

Pages that failed or gave little usable:
the Lenny's Podcast page has an empty takeaways section and a paywalled transcript, so no quote of his came from
it. Graphite's video page for the same episode is an editorial summary with one direct quote. The author page
bio was too long for the fetch tool to return word for word.

## What he publishes (encode these)

### The 5%, and how to find it (AEO Is The New SEO)

- "Most work in SEO and AEO is wasted and drives no impact." "But a small number of strategies can drive
  outsized impact."
- Three steps, titled on the page "Generate Ideas," "Test & Evaluate," "Reproduce Results."
  - Generate ideas: "Start by generating tactic ideas that might be impactful." Sources of ideas: online
    research, industry experts, data analysis, team discussion (summary).
  - Test and evaluate: "Most of these ideas will fail and drive no impact." "To determine whether an idea is
    effective, try the idea then assess whether it had an effect." "You can do this with a split test (control
    group versus test group)" or a sequential before-and-after test on the same group (summary). "Then, measure
    statistical significance between the two test groups." Rising LLM use can make traffic gains look like
    optimization wins, so only significant gains over the control count (summary).
  - Reproduce: "it's important to reproduce the results multiple times before you accept it as true and
    impactful." "It's common for something to work the first time but not the second time."
- "People launch things and assume whether and why something worked or didn't, never looking at what actually
  happened."
- On other people's evidence: "Be wary of blog posts and case studies."
- KPIs: "Focus on visits and conversions as your primary KPIs." "Focus on whether there was impact, not just the
  reputation of the brand."

### Share of Answers (AEO Is The New SEO)

- Share Of Answers is "a distribution or frequency of appearance," built from three ways of tracking:
  - Track By Surface: "You need to track performance across all popular chat surfaces rather than a single
    surface."
  - Track By Question Variations: "Tracking a single question only tells you your performance for that one
    question."
  - Track By Run: "In AI, the same question can yield different answers each time." "You need to check the same
    question multiple times in order to see how often your product appears."
- Recommended strategies named on the page: "New Pages," "Content Enhancement," "Citation Optimization."
  Citation optimization: "Identify the most cited URLs for AEO topics you care about," then get those sources to
  mention the product (summary). "In AEO what matters are the specific URLs that are part of the search result
  set."

### Runs per prompt (Demystifying Randomness in AI, with Gregory Druck)

- The rule: "Do not rely on a single response." "Instead, run each prompt at least 10 times for a quick estimate."
- In their tests, 10 responses gave a mean absolute visibility error of 5.6%, and 98.6% of prompts were within
  10% (summary of the page's numbers). "10-response visibility estimates differ little from 200-response ones."
- Prompts whose entities sit near 50% visibility need the most responses. A 95% interval 15 points wide needs
  about 167 responses at 50% visibility, and about 22 at 100% (summary).
- Sequential sampling: add responses in small batches and stop when the confidence interval is narrow enough. It
  cut the responses needed by about 34% to 40% in their data (summary).
- Real change or noise: if the 95% intervals for two periods don't overlap, the difference is significant. If
  they overlap, run a statistical significance test, for visibility and for position (summary; formulas in the
  study's Appendix). Neither page names a z-test or t-test; those names are ours. The study names the Wilson
  score interval for visibility. With 10
  responses per period you can tell 75% from 25%, but not 75% from 50%. With 50 you can tell 50% from 30%, but
  not 50% from 40% (summary).
- "Track weekly or biweekly." "If tracking daily, take care not to interpret noise as signal." Be most skeptical
  of small differences in answers that don't use web search (summary).
- Clean runs: "Use a new chat for each prompt and disable memory."
- "Visibility before position": track how often a brand appears first; measure position only once it appears
  often. "The clearest approach is to define position only when an entity appears."
- Why sampling works: "Responses vary, but the underlying probability distributions are stable and measurable."

### Control-group test in practice (Webflow case study, Graphite)

- 10 test URLs paired with 10 control URLs matched on traffic and impressions. Five weeks of measurement. A
  T-test on weekly averages. Uplift is the test group's percent change minus the control group's (summary).
- Why a control: "This allowed us to account for weekly fluctuation, noise, and seasonality (insofar as it appears as variance)."
- Why weekly averages: "This method avoids volatility from single high/low weeks and provides the experiment-level impact."
- Results the page reports: table of contents test, AI visits up 60% control-adjusted, p = 0.002; headers as
  questions, AI visits up 58% control-adjusted, p = 0.001 (summary).

### Attribution (n8n attribution gap; How To Gather Real AI Prompts)

- n8n compared GA4 last-touch attribution with a post-signup "how did you hear about us?" survey. GA4 credited
  AEO with about 1% of conversions, the survey about 9%. The page's text says organic and paid search showed
  similar proportions in both, as evidence the survey is reliable, but its own chart shows Google Search at
  about 7% in GA4 against about 30% in the survey. The text and the chart disagree, so the frameworks don't
  cite n8n's search numbers as matching. About 90% of AEO conversions never click a citation link
  (summary).
- Why analytics miss it: "Last-touch attribution was built for a click-based world."
- How AI sends buyers: "AI functions as a recommendation engine rather than a referral link."
- The fix: "A single “how did you hear about us?” question is enough to surface attribution that last-touch misses entirely."
- Gathering real prompts: three survey questions, "How Did You Hear About Us?", "What LLM Did You Use", "What
  prompt did you enter."
- On tools and attribution: "Existing tools are guessing based on dubious underlying data." "Attribution in AI is also hard."
- On Graphite's own leads: "We now see 30% of inbound leads come from AI." "AI leads tend to be less qualified
  than other channels like referrals." "Only 21% of leads that self-report as coming from AI came directly from
  AI."

### Tools and scores (AEO Tools, with Sean McGlinchey and Gregory Druck)

- On scores: "Because AI answers vary between runs, users, and locations, many treat any visibility score as an estimate."
- On scores: "A score alone does not show why it is high or low, or why it changed."

### Parametric knowledge (with Gregory Druck and Bevin Benson)

- "Parametric knowledge is the information encoded in the LLM weights during training." "It is the model’s fuzzy
  recollection of the internet."
- Steps (summary): track visibility on new models with search off; let training crawlers in (CDN and firewall,
  not only robots.txt); earn mentions on many distinct pages; prefer sources with evidence of use in training;
  keep the brand described the same way everywhere.
- On timing: "Do not expect impact from PKO in two weeks when the knowledge cutoff gap is five months."
- On crawlers: "Allowing access in robots.txt alone is not sufficient."

### The five-step program (Lenny's Podcast, Graphite's summary page)

- Graphite's summary: "Identify valuable questions, track whether your brand appears, study which sources are
  being cited," "answer the follow-ups your existing content misses, and earn mentions off-site." Use "control
  groups to identify which changes actually improve visibility." These are Graphite's editorial words, not his.
- His one direct line on that page: "You can get mentioned by a citation tomorrow and start showing up
  immediately."

## Voice

- "Most work in SEO and AEO is wasted and drives no impact." — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "Most of these ideas will fail and drive no impact." — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "To determine whether an idea is effective, try the idea then assess whether it had an effect." — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "It's common for something to work the first time but not the second time." — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "People launch things and assume whether and why something worked or didn't, never looking at what actually happened." — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "In AI, the same question can yield different answers each time." — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "Be wary of blog posts and case studies." — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "Focus on visits and conversions as your primary KPIs." — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "Do not rely on a single response." — https://graphite.io/research/demystifying-randomness-in-ai
- "Last-touch attribution was built for a click-based world." — https://graphite.io/research/n8n-attribution-gap
- "Existing tools are guessing based on dubious underlying data." — https://graphite.io/research/how-to-gather-real-ai-prompts
- "You can get mentioned by a citation tomorrow and start showing up immediately." — https://graphite.io/five-percent/the-ultimate-guide-to-aeo-on-lennys-podcast

### Terms

- "Share Of Answers" — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "Track By Run" — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "Citation Optimization" — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "Reproduce Results" — https://graphite.io/five-percent/research/aeo-is-the-new-seo
- "Parametric knowledge optimization" — https://graphite.io/research/parametric-knowledge-optimization

## Style notes

- Short declarative claims, then a number. "Most of these ideas will fail and drive no impact." The studies give
  the error rate, the sample size and the p-value.
- Skeptical of his own industry, including other agencies' case studies and tracking tools.
- Writes rules as plain orders: "Do not rely on a single response." "Track weekly or biweekly."
- Treats every tactic as a hypothesis until a test against a control says otherwise, and asks for the test to be
  run twice.
- Not a storyteller. The stories he can retell are data stories: Webflow's control-group tests, n8n's
  survey-versus-GA4 gap, Graphite's own 30% of leads from AI.

## Framework candidates

Scored on the add-advisor criteria (signature, conversational fit, executive relevance, emotional range,
complementarity, repeatability). Aleyda Solis already owns page-level diagnosis and her twelve-step AI checklist,
so the picks are the measurement methods she doesn't cover.

1. **Runs per prompt** (how many runs before a visibility number or a change is real; confidence intervals;
   compare two periods). Source: https://graphite.io/research/demystifying-randomness-in-ai (with Gregory
   Druck). Signature: high, his co-written study. Fit: 15 to 20 minutes on one prompt set. Complementarity: high;
   Aleyda's step 2 says run each prompt three to five times, this says why that isn't enough to call a change.
   Repeatable every reporting period. **Build.**
2. **Find the 5%** (generate ideas, test against a control group, check significance, reproduce). Sources:
   https://graphite.io/five-percent/research/aeo-is-the-new-seo and the Webflow case study
   https://graphite.io/five-percent/case-studies/webflow-llm-signups. Signature: high, it is the name of his
   publication. Fit: 20 minutes to design one test. Repeatable for every tactic. **Build.**
3. **AI attribution survey** (add "how did you hear about us?", "which AI did you use?", "what did you type?",
   then compare with analytics). Sources: https://graphite.io/research/n8n-attribution-gap and
   https://graphite.io/research/how-to-gather-real-ai-prompts. Signature: high. Fit: 15 minutes. Answers what an
   agency can honestly report about business results. **Build.**
4. **Share of Answers tracking setup** (by surface, by question variations, by run). Source:
   https://graphite.io/five-percent/research/aeo-is-the-new-seo. Folded into Runs per prompt.
5. **Citation optimization** (find the most cited URLs for a topic, get those sources to mention you). Source:
   https://graphite.io/five-percent/research/aeo-is-the-new-seo. Not built: the page names the step but gives
   little method, and Aleyda Solis's step 7 already maps third-party sources.
6. **Five-step AEO program** (questions, tracking, cited sources, follow-ups on site, mentions off site). Source:
   https://graphite.io/five-percent/the-ultimate-guide-to-aeo-on-lennys-podcast. Not built: only Graphite's
   editorial summary was readable; the transcript is paywalled, so the steps can't be voiced as his.
7. **Parametric knowledge optimization** (shape what a model learned in training). Source:
   https://graphite.io/research/parametric-knowledge-optimization (with Gregory Druck and Bevin Benson). Not
   built: results take months to show and can't be tested inside one reporting cycle; available in conversation.
8. **Visibility before position.** Source: https://graphite.io/research/summary-demystifying-randomness-in-ai.
   Folded into Runs per prompt.

## From memory, not checked

- The brief quotes "The other dirty secret in SEO is that most people don't properly test and evaluate their
  ideas." from AEO Is The New SEO. The fetch this session didn't return that line, so it is left out of Voice.
- The brief quotes a Mixergy interview line ("most of the signups from LLMs were from SEO work that we had
  already done"). The Mixergy page was not opened this session.
- The brief counts about 3.5 hours of podcasts (Lenny's, Ahrefs, Get Discovered, Webflow University). None of
  those recordings were listened to this session.
- His Reforge course content was not read; it is paid.
