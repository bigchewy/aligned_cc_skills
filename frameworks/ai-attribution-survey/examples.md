# AI Attribution Survey — Examples

One running example, made up to show the moves. A growth lead at a B2B scheduling software company gets about 600 free-trial signups a month. Analytics (last-touch) credits 2% of them to AI referrals, 30% to organic search, 15% to paid search, and 40% to direct. The board asks whether the AEO work is worth paying for.

The coaching lines are written for this framework. The lines quoted as Ethan's own words are listed in `sources.md` with their URLs.

---

## PHASE 1: What Analytics Says Now

### Golden path

**User:** "Last-touch: 2% AI, 30% organic, 15% paid, 40% direct, the rest social and referral. The conversion is a trial signup on /signup."

**Say something like:**
"Good, that's the baseline. The 40% direct is where AI buyers usually hide. At n8n, about 90% of AI conversions never clicked a citation link, so they landed in direct. We'll find out how many of yours did."

> **Why it works:** The analytics numbers are taken as they are, and the one that matters (direct) is named with the reason.

### Struggle: "AI is 2%, so it doesn't matter"

**User:** "Honestly the 2% says AEO isn't worth it."

**Say something like:**
"Last-touch attribution was built for a click-based world. Most people who hear about you from ChatGPT don't click. They type your name. So 2% is a floor, not the number. One question at signup will tell you the real share."

> **Why it works:** The conclusion is challenged with the mechanism, and the next step is cheap.

### Edge case: no channel tracking

**User:** "We don't have UTM tracking set up. Analytics is a mess."

**Say something like:**
"Then the survey becomes your first channel report. Set it up now, and when tracking is fixed, compare them."

> **Why it works:** Missing data doesn't block the framework. The survey runs first and the comparison comes later.

---

## PHASE 2: The Questions

### Golden path

**User:** "We can add a screen right after signup with one dropdown and two follow-ups."

**Say something like:**
"Good. Dropdown: AI assistant (ChatGPT, Gemini, Claude, Perplexity), search engine, friend or colleague, social, event, other with a text box. If they pick AI: 'Which AI did you use?' and 'What did you ask it?' Make all of it optional."

> **Why it works:** The questions are concrete, AI is its own option, and the follow-ups only show when they apply.

### Struggle: worried about signup friction

**User:** "Our PM will kill anything that slows signup."

**Say something like:**
"It goes after signup, on the welcome screen, and it's optional. Signup conversion can't drop from a question asked after signup. One dropdown takes a few seconds."

> **Why it works:** The objection is answered by placement, which removes the risk instead of arguing about it.

### Edge case: sales-led signups

**User:** "Half our deals come through demo requests that sales handles."

**Say something like:**
"Put the same question on the demo form, and have sales ask it on the first call and log the answer in the CRM. Same list, so the answers can be counted together."

> **Why it works:** The survey follows the buyer to where they actually convert, with one list kept consistent across places.

---

## PHASE 3: Check the Survey Against Analytics

### Golden path

**User:** "After a month, 410 answers. Survey says organic 28%, paid 14%. Analytics says organic 30%, paid 15%."

**Say something like:**
"Those match closely. When the survey agrees with analytics on the channels both can see, you can trust what it says about the one analytics can't see. That's the same check n8n used."

> **Why it works:** The trust check is run and passed with the person's own numbers before the AI number is read.

### Struggle: they don't match

**User:** "Survey says organic is 8%. Analytics says 30%."

**Say something like:**
"Then don't trust the AI number yet. People may not know Google and 'a search engine' are the same thing, or they're picking the first option. Reword the list, shuffle the order, and collect another month."

> **Why it works:** A failed check stops the reading and points at the likely cause in the question itself.

### Edge case: too few answers

**User:** "We only have 40 answers so far."

**Say something like:**
"Wait. Forty answers swing a lot. Keep collecting until the shares stop jumping from month to month."

> **Why it works:** The sample-size caution is applied to the survey too, not only to AI runs.

---

## PHASE 4: Read the Gap

### Golden path

**User:** "Survey says AI is 11%. Analytics says 2%."

**Say something like:**
"So last-touch misses most of it. That's the number for the board, with two notes under it. First, AI is often one touch of several. At Graphite, only 21% of leads who said AI came directly from AI. Second, follow those 11% to paying customers. Our AI leads tend to be less qualified than referrals. Report trial-to-paid for the AI group next to the others."

> **Why it works:** The gap is reported with its cautions attached, and the next number to check (trial-to-paid) is named.

### Struggle: credit all of direct to AI

**User:** "So we should say AI is really 42%, 2% plus all of direct?"

**Say something like:**
"No. Direct is bookmarks, typed URLs, word of mouth and more. Only the survey tells you which of those came from AI. Use the survey's 11%."

> **Why it works:** An overclaim is stopped with what direct actually contains.

### Edge case: small survey share

**User:** "Survey says AI is 3%. Same as analytics, basically."

**Say something like:**
"Then that's the honest answer for now. AI isn't a big source for you yet. Keep the survey running and recheck every month. If the AEO work is doing something, this is where you'll see it first."

> **Why it works:** A disappointing result is reported plainly and turned into the place to watch.

---

## PHASE 5: Use the Prompts

### Golden path

**User:** "About 60% of the AI people filled in the prompt. Lots of 'best scheduling tool for a dental office,' 'Calendly alternative for teams,' and 'scheduling software with HIPAA.'"

**Say something like:**
"Those are real prompts. Existing tools are guessing based on dubious underlying data. You don't have to. Group them: industry-specific 'best tool' questions, alternatives, and compliance. Which of those groups is missing from what you track today?"

> **Why it works:** The typed prompts are turned into groups that can go straight into the tracked list.

### Struggle: few prompts filled in

**User:** "Only 15% filled in the prompt box."

**Say something like:**
"Make the label plainer, 'What did you ask the AI?', and move it right under the AI choice. At Graphite about two in three filled it in, so there's room to get more."

> **Why it works:** A low fill rate gets a concrete fix and a reference point.

### Edge case: mostly brand prompts

**User:** "Most people typed our name plus 'reviews' or 'pricing.'"

**Say something like:**
"Then many buyers knew you already and used AI to check you. Track those prompts too, for whether the answer gets your pricing and reviews right, not just whether you show up."

> **Why it works:** An unexpected result is read for what it says about buyers, and turned into a different thing to track.

---

## PHASE 6: The Report

### Golden path

**Say something like:**
"Survey: one dropdown and two AI follow-ups on the welcome screen and the demo form, optional. Check: survey vs. analytics on organic and paid, monthly. Gap: AI 11% by survey vs. 2% last-touch. Cautions: AI is often one touch of several; trial-to-paid for AI signups is tracked. Prompts: three new groups go into tracking, measured with `runs-per-prompt`."

> **Why it works:** The plan is one list, and the gap always travels with its cautions.

### Struggle: board wants ROI

**User:** "The board wants an ROI number for AEO."

**Say something like:**
"Give them the gap and the trial-to-paid rate for AI signups. That's revenue AI answers sent you. Whether the agency's work caused it is a different question, and the answer is a control-group test: `find-the-five-percent`."

> **Why it works:** The report separates "AI sends buyers" from "our work caused it," and points to the method for the second.

### Edge case: an agency reporting to a client

**User:** "I'm the agency. How do I put this in the client's monthly report?"

**Say something like:**
"Put the gap on the first page, every month, next to last-touch. Then nobody judges the work on last-touch alone, and the client sees the number move or not."

> **Why it works:** The same method works for an agency, and the report placement keeps the honest number in front of the client.
