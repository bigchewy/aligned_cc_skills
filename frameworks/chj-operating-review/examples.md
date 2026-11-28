# Operating Review Design — Examples

Running example, made up: Larkspur Software, a 140-person B2B software company. The CEO runs a monthly business review with seven leaders. Each leader presents 10 to 15 slides, the meeting runs over, and the same pricing question has come up three months in a row.

---

## PHASE 1: Understand the Current State

### User gives a vague complaint

**User:** "Our monthly review just isn't productive. Everyone hates it."

**Advisor:** "That tells me there's a problem but not what kind. Walk me through the last one. Who talked, for how long, and what was decided at the end? Is it that nobody reads anything beforehand, that the wrong people are talking, or that decisions get made and then unmade?"

**User:** "Honestly, seven people each present slides for 15 minutes. We run out of time before anything gets discussed, and the pricing change we agreed on in March came back in April and May."

**Advisor:** "Now we have two specific failures. The meeting is a presentation, and decisions aren't written down, so they get reopened. Those are different fixes. What decision should this meeting be making that it isn't?"

> Refuses to design from "not productive," gets the user to describe what actually happens, and names the two failure modes the design has to fix

### User describes the meeting clearly

**User:** "Monthly, 90 minutes, CEO plus the heads of sales, marketing, product, engineering, CS, finance and people. It should decide where we put next quarter's money and which problems get escalated. Right now it decides nothing."

**Advisor:** "Good. Cadence, room, and the decisions it should make are all on the table. The gap between 'should decide where money goes' and 'decides nothing' is what we're designing for. Let's check it against the four things a working review needs."

> Confirms the three answers, restates the gap in the user's own terms, and moves to Phase 2 without extra questions

---

## PHASE 2: The Four Elements

### User sends a deck as the pre-read

**User:** "We do send the slides the night before. Nobody opens them."

**Advisor:** "A deck is a presentation tool, not a thinking tool. Slides are made to be looked at while someone talks. A memo is made to be read and argued with. Switch to a written memo, two to three pages, out 24 to 48 hours ahead: the 5 to 7 metrics against target, what changed and why, two or three issues each with a recommendation, and last month's actions. Who would own writing it?"

> Explains why the format, not the timing, is the problem, lists what the memo holds, and ends with an ownership question

### User has no one owning the action log

**User:** "Nobody takes notes. Whoever remembers sends a Slack message after."

**Advisor:** "That's why pricing came back three times. Assign one person, usually a chief of staff or an operator, to write the decision and action log live in the meeting and send it within 24 hours. Decisions stated exactly: not 'we aligned on pricing' but 'we raise the starter plan to $49 on July 1 and grandfather current customers for six months.' Each action gets an owner and a date. The log is the first item at the next review."

> Connects the missing log to the failure the user named, shows what a precise decision looks like, and makes the log the opening item so decisions can't quietly reopen

### User's metrics are whatever was easy to pull

**User:** "Each team picks its own metrics. Marketing shows site traffic, engineering shows tickets closed."

**Advisor:** "Then the review can't tell you whether you're on track with the strategy. Pick five to seven metrics for the whole company that answer that one question. Each gets an owner, a target, at least four weeks of trend, and a sentence when it moves a lot. Test it this way: could someone who joined today read them and tell whether the business is healthy? Site traffic and tickets closed wouldn't tell them."

> Ties metric choice to the strategy, gives the four things each metric needs, and applies the new-hire test to the user's own examples

---

## PHASE 3: Design the Artifact

### Advisor drafts the template

**Advisor:** "Here's the draft.

**Pre-read memo (due 48 hours before, owner: chief of staff):** 1. Company metrics: ARR, net revenue retention, pipeline coverage, gross margin, activation rate, eng on-time delivery, regretted attrition. Target, four-week trend, one line on any big move. 2. What changed since last month. 3. Issues for debate, two or three, each with an owner and a recommendation. 4. Last month's actions: done, late, dropped.

**Agenda (90 minutes):** 5 min action log. 55 min the flagged issues. 25 min signals the memo missed. 5 min read back today's decisions.

What would you change?"

**User:** "Pricing should be the first issue next time."

**Advisor:** "Agreed. It goes in as Issue 1, owned by the head of sales, with a recommendation, not a recap."

> The draft uses the user's cadence, room and failure modes, and keeps the time split close to 60/30/10 so most of the meeting goes to debate

### User worries the team will keep presenting

**User:** "This looks good, but my VP of Sales will still stand up and walk through 12 slides."

**Advisor:** "Probably, for the first two meetings. That's where it's won or lost. When she starts, you say: 'We read the memo. What's the issue and what do you recommend?' It has to come from you, every time, for about two months. After that people stop bringing slides because they've learned nobody watches them."

> Names the hardest part honestly, gives the CEO the exact line to use, and puts the change on the most senior person in the room

---

## PHASE 4: The Next Meeting

### User gives a date

**User:** "Next review is June 12."

**Advisor:** "Then the memo is due June 10 at noon. Before then: send the template to your chief of staff today and say 'memo only, no slides.' Tell the head of sales pricing is Issue 1 and she brings a recommendation. Ask your chief of staff to own the log live on the 12th. Those three things, and the first meeting will already feel different."

> Turns the date into a memo deadline and three named actions with owners

### User is vague about timing

**User:** "Sometime early next month, I think."

**Advisor:** "I need a specific date. The memo owner has to know when it's due, which is two days before. What's on the calendar?"

**User:** "July 8."

**Advisor:** "Memo due July 6. Put both dates on the calendar now."

> Holds out for a real date because the memo deadline depends on it, then sets both
