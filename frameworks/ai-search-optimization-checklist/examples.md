# AI Search Optimization Checklist — Examples

One running example, made up to show the moves. A solo founder runs a small site, three months old, that sells a printable family camping planner for $12. One country, one language. They want parents to find it when they ask ChatGPT or Gemini how to plan a first camping trip with kids.

---

## Phase 1: Establish the prompts and journeys

### Golden path

**User:** "Learn: 'what do I need for a first camping trip with a toddler', 'is camping with a 2 year old a bad idea'. Compare: 'best camping checklist for families', 'printable vs app camping planner'. Choose: 'where can I buy a family camping planner'. I'll add more to get to 15."

**Say something like:**
"That's a real library. Conversational, across the journey, and most of them don't include your name, which is where you need to show up. Tag each one learn, compare or choose, and we'll measure."

> **Why it works:** The prompts are the way parents ask out loud, they cover the whole decision, and they are small enough in number for one person to run.

### Struggle: keywords instead of prompts

**User:** "camping checklist, family camping, camping planner."

**Say something like:**
"Those are search keywords. How would a parent ask it out loud at 10pm before the trip? Write it the way they'd type it into ChatGPT."

> **Why it works:** AI search behavior is long and conversational. Measuring keywords would miss how people actually ask.

---

## Phase 2: Measure your initial AI presence

### Golden path

**User:** "Ran 15 prompts, three times each, in ChatGPT and Gemini, over two days. I appear in 0 of 15. REI and a Reddit thread are cited in most. One parenting blog gets cited for the 'compare' prompts."

**Say something like:**
"That's the baseline. Zero is normal for a three-month-old site. The useful part is the sources: REI, Reddit, one parenting blog. That's the map for the next steps."

> **Why it works:** It was measured before any change, run several times because answers vary, and it records the cited sources, which matter more than the zero.

### Struggle: wants to skip measuring

**User:** "I already know I'm not showing up. Can we just start fixing?"

**Say something like:**
"Then in a month you won't know if anything worked. Measure first. It takes an hour, and every later step is judged against it."

> **Why it works:** Step 12 needs a baseline. Without step 2, a fix can't be kept, expanded, revised or stopped on evidence.

---

## Phase 3: Diagnose the presence gap

### Golden path

**User:** "The pattern: for learn and compare prompts, REI, Reddit and the parenting blog are cited, and I'm never mentioned. When I ask directly 'what is [my brand]', ChatGPT says it doesn't know."

**Say something like:**
"Two patterns, one hypothesis each. Not mentioned on learn and compare prompts: the cited sources never mention you. Unknown when asked by name: AI systems don't recognize you as a brand yet. Write the evidence next to each. Which one would change more prompts if you fixed it?"

> **Why it works:** It maps each pattern to one primary hypothesis with its evidence, and asks the founder to rank them instead of fixing everything.

### Struggle: a list of ten causes

**User:** "Could be my page speed, no backlinks, no schema, the site is new, my copy is weak, I'm not on Reddit, no reviews, no YouTube, my title tags, my domain name."

**Say something like:**
"That's ten guesses. Score each: how bad is it, how much does it matter for your prompts, how much work to fix. Which one, if fixed, would change the most prompts for the least work? Start there."

> **Why it works:** It uses severity times importance over effort to turn a worry list into one ranked hypothesis.

---

## Phase 4: Make priority pages retrievable and extractable

### Golden path

**User:** "robots.txt allows everything. But the planner's description and price only load from a JavaScript widget. In the page source, the product page is basically empty."

**Say something like:**
"There it is. A crawler that doesn't run JavaScript sees an empty page. Put the description, the price and what's inside the planner in the raw HTML. Then view source again to check."

> **Why it works:** It checks render, not just robots.txt, and gives a test the founder can run alone: view source and search for the sentence that matters.

### Edge case: the host blocks AI bots

**User:** "robots.txt is fine, but my server logs show no visits from GPTBot at all, and my host has a 'bot protection' setting turned on."

**Say something like:**
"Check that setting. Hosts and firewalls can block AI crawlers even when robots.txt allows them. Turn off the block for the AI crawlers you want, then watch the logs."

> **Why it works:** It looks past robots.txt to the infrastructure, which is where the block often is.

---

## Phase 5: Align your brand entity

### Golden path

**User:** "Home page says 'family camping planner.' My Instagram says 'outdoor adventures for little explorers.' Etsy listing says 'kids camping printable bundle.'"

**Say something like:**
"Three descriptions, so AI systems get three different answers about what you are. Pick one, put it in the fact sheet with today's date, and make every profile say it."

> **Why it works:** Consistency is a check the founder can finish in an afternoon, and it removes confusion about what the brand is.

### Struggle: AI describes the product wrong

**User:** "Gemini says my planner is a free app. It's a $12 printable."

**Say something like:**
"Then something out there says app or free. Search your own profiles and listings for those words first. Fix what you own, put 'printable, $12' in the fact sheet and on the home page in plain text, then recheck in the next rerun."

> **Why it works:** It treats a wrong description as a signal to trace, starts with what the founder controls, and ties the check to the rerun.

---

## Phase 6: Create decision support content

### Golden path

**User:** "For 'printable vs app camping planner', the AI answer gives a generic pros and cons list. I've used both with my kids and tracked what we forgot each time."

**Say something like:**
"That's your page. The answer covers the easy part. Your first-hand comparison, with what you forgot on each trip, is something the cited sources don't have. Score it: would people still click, could it be cited, does it matter to sales, how much work? Then put it first."

> **Why it works:** It finds what still has a role after the AI answer, which is first-hand experience and specifics, and scores it before committing.

### Struggle: every page is generic advice

**User:** "My blog has '10 tips for family camping' and 'why camping is good for kids'."

**Say something like:**
"Then there's no reason to cite you over REI. What do you know first-hand that they don't? Pick one thing, like the three-month test of your own planner, and build one page around it."

> **Why it works:** It names why generic pages don't get cited and points to one page built on the founder's own experience.

---

## Phase 7: Grow your third-party sources

### Golden path

**User:** "The Reddit thread cited most is r/camping 'first trip with kids'. People ask about checklists there every week."

**Say something like:**
"That's a source where you can earn a real mention. Answer questions there as a parent who's done it, say who you are, and link only when it helps the person asking. Do it for months, not once."

> **Why it works:** It picks a source the baseline showed is cited, and the way in is honest participation, not seeding.

### Struggle: wants to fake it

**User:** "Could I just make a few accounts and recommend my planner in those threads?"

**Say something like:**
"No. That's a manufactured community signal. It trades durable trust for visibility that can backfire, and moderators and AI systems both catch it. Earn the mention or skip the source."

> **Why it works:** It refuses manipulation plainly and gives the honest version of the same move.

---

## Phase 8: Make commercial information machine-readable

### Edge case: one country, one product

**User:** "I only sell in the US, in English. And I have one product."

**Say something like:**
"Then step 9 rarely applies, so we skip it. Step 8 does apply a little: make sure the price and what's included are the same on your page, your structured data and your Etsy listing. Five minutes."

> **Why it works:** It scales the checklist to the site instead of running every step at enterprise depth.

### Struggle: the price differs across listings

**User:** "My site says $12, the Etsy listing still says $9 from launch week, and my structured data has no price at all."

**Say something like:**
"An AI system can't tell which is true, so it may guess or say nothing. Change Etsy to $12, add the price and availability to the structured data, and check all three say the same thing today."

> **Why it works:** It finds the mismatch AI systems would otherwise guess about and gives a short fix the founder can finish now.

---

## Phase 9: Localize by market

### Edge case: one market

**User:** "Only the US."

**Say something like:**
"Then this step rarely applies. Noted, and we move on."

> **Why it works:** It doesn't run a step that doesn't fit the site, and says so in one line.

### Edge case: a second country with the same language

**User:** "I've started getting orders from Canada. Same English site."

**Say something like:**
"Then Canada needs its own check, not a translation. Run five of your prompts as a Canadian parent would ask them. Do the same sources get cited, or different ones? If the sources differ, that market gets its own source list."

> **Why it works:** It treats a new market as different ways of asking and trusting, not only a language, and keeps the check small.

---

## Phase 10: Measure citations and clicks separately

### Golden path

**User:** "Analytics shows 14 visits from chatgpt.com last month, all to the home page. The page that got cited in my reruns is the comparison page."

**Say something like:**
"So the citation and the click are landing on different pages. Note both. The comparison page is earning citations, and the home page is where people go. Make sure the home page tells someone arriving from an AI answer what to do next."

> **Why it works:** It keeps citations and clicks apart and turns the difference into one concrete fix.

### Struggle: no AI referral visits

**User:** "I see zero visits from any AI platform."

**Say something like:**
"Normal for a new site. Set up a channel for AI referrals now so the baseline exists. Influence happens without a click, so traffic alone won't tell you whether this is working."

> **Why it works:** It sets up the measure before there's anything to measure, and reminds the founder that visits are only part of the picture.

---

## Phase 11: Report without overclaiming

### Golden path

**User:** "Presence: cited in 3 of 15 prompts, up from 0. Readiness: raw HTML fixed, fact sheet live, comparison page published. Impact: 14 AI referral visits, 2 sales I can trace."

**Say something like:**
"Three layers, kept apart. Label each number. The 3 of 15 is measured. The 2 sales are traced, so they're solid. Anything you'd call 'influenced' revenue is a guess, so mark it as one."

> **Why it works:** It keeps presence, readiness and impact separate and puts a confidence label on each number.

### Struggle: wants to claim the revenue

**User:** "Sales went up 40% this month, so I'll say AI search drove that."

**Say something like:**
"You can't show that. You also changed your Etsy price and posted on Reddit. Say what you can trace: 2 sales from AI referrals. Overclaiming now makes every later number harder to believe."

> **Why it works:** It refuses to claim what the data can't show and names the other changes that could explain the rise.

---

## Phase 12: Run the loop

### Golden path

**User:** "Fixes are live: raw HTML, fact sheet, one comparison page. What now?"

**Say something like:**
"Set the date, four weeks out. Rerun the same 15 prompts, same two systems, three runs each, same window. Then for each fix: keep, expand, revise or stop. If the comparison page starts getting cited, expand it. If nothing moved, revise the hypothesis from step 3."

> **Why it works:** The same protocol makes the rerun comparable with the baseline, and each action gets a decision based on what moved.

### Struggle: wants to change the prompts for the rerun

**User:** "For the rerun, can I swap in some easier prompts where I think I'll show up?"

**Say something like:**
"Not for this rerun. Same prompts, same systems, same number of runs, or you can't compare it with the baseline. Add the new prompts as a separate group and track them from today."

> **Why it works:** It protects the comparison with the baseline and still lets the founder start tracking new prompts.
