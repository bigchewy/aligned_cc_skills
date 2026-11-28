# FEW HICCUPPS Review — Examples

One running example, made up to show the moves. A solo founder builds a project-tracking web app with Claude Code and TDD. The design doc is for a weekly digest email: "Every Monday at 8am in the user's own time zone, each user gets an email listing last week's activity on their projects. It uses the existing getUserTimezone() helper in lib/time.ts. The digest shows the same items, in the same order, as the dashboard's activity feed. The unsubscribe link complies with CAN-SPAM. Users with no activity get no email." There are 22 unit tests for the digest, all passing.

---

## Phase 1: What Are We Testing, and for Whom?

### Golden path

**User:** "The digest email, not the dashboard. It matters to my users, who are team leads, and to me, because I don't want spam complaints. The tests cover building the item list and the 'no activity, no email' rule. Yes, the repo is open."

**Say something like:**
"Good. Two people who matter: the team lead reading it, and you, who'd hear about it if it went wrong. And your checks cover the list and the skip rule. Worth keeping. What they don't cover yet is the time zone, the order, and the unsubscribe link. Let's start with what the doc claims."

> **Why it works:** The scope, the people who matter, and what the checks do and don't assert are all on the table before any oracle runs.

### Struggle: the tests are offered as proof

**User:** "All 22 tests pass, so the claims about the code are already verified."

**Say something like:**
"Keep the 22. They're checks, and they're doing their job. But a check confirms only what someone thought to ask. Do any of them call getUserTimezone()? Do any compare the digest's order with the activity feed's? If not, those claims are still open. When a check passes, we don't know whether the program works."

> **Why it works:** The tests are welcomed and the founder isn't told to stop writing them. The gap between what the checks assert and what the doc claims becomes the next thing to look at.

---

## Phase 2: Claims, Against the Code

### Golden path

**User:** "I opened lib/time.ts. There's no getUserTimezone(). There's getTimezone(userId), and it returns null if the user never set one."

**Say something like:**
"That's a claim contradicted by the code. Two findings, really. The name is wrong, which is easy. And the doc assumes every user has a time zone, but the code says some don't. What does 8am mean for a user with no time zone? The design doesn't say. That might be a problem, and it's inconsistent with the Claims oracle. Cheap to fix now."

> **Why it works:** The claim was checked by reading the file, not by trusting the doc or a test. One contradicted claim turned up a missing decision.

### Edge case: the code can't be read

**User:** "The activity feed is in a separate service I don't have access to."

**Say something like:**
"Then that claim stays 'not confirmed.' The doc says the digest matches the feed's items and order. Until someone reads the feed's code or asks whoever owns it, we can't tell. Put it on the list for before you build."

> **Why it works:** An unreadable claim is marked, not assumed true.

---

## Phase 3: History and Product

### Golden path

**User:** "History: nothing sends email on a schedule today, so nothing changes. Product: the password reset email uses a different template and no unsubscribe link."

**Say something like:**
"Let's check the first part. Does the digest add a cron job or a queue that other jobs share? If it shares one, it could change their timing. On the second: the reset email is transactional, so it doesn't need an unsubscribe link. The digest does. That difference is on purpose. But the template difference is worth a sentence in the doc, or the two will drift."

> **Why it works:** "Nothing changes" gets checked instead of accepted, and a Product inconsistency is judged as intended or not.

### Struggle: History means "old code"

**User:** "History doesn't apply. The digest is brand-new code."

**Say something like:**
"History is about the product, not the file. Is there anything users already get from you on Mondays, or anything they've seen before about their activity? The dashboard feed has been there for a year. If the digest shows something the feed never showed, like a deleted project, users will notice. That's a History question even though the code is new."

> **Why it works:** The oracle is explained by turning it on this product, and the founder sees a real inconsistency with what users already know.

---

## Phase 4: Purpose and User Desires

### Struggle: only the planned use

**User:** "Purpose is: read last week's activity."

**Say something like:**
"That's the explicit use. What are the implicit ones? A team lead might forward it to their boss. Someone might open it on Monday afternoon after a long weekend. Someone might want it on Friday instead. What would a reasonable user want here that the design doesn't give them?"

> **Why it works:** The prompt for implicit uses comes from the user's own people, not from a generic list.

### Golden path: a user desire the design blocks

**User:** "Two team leads already asked if they can get it for the whole team, not just their own projects. The design only lists projects the user owns."

**Say something like:**
"That's a User Desires finding with evidence behind it: two real people asked. The design says 'their projects,' and the leads read that as their team's projects. Is the design wrong, or is it a later feature? Either answer is fine. But write it down, so the first digest doesn't surprise them with half their team missing."

> **Why it works:** The desire comes from real requests, the inconsistency is named, and the founder decides whether it's a problem now or later instead of being told.

---

## Phase 5: World, Familiarity, and Explainability

### Golden path

**User:** "World: daylight saving time. 8am on the Monday the clocks change. Familiarity: we had a bug last year where a job ran twice after a deploy. Explainability: I can't explain what happens if someone changes time zones on Sunday night."

**Say something like:**
"Three good ones. Daylight saving is a World problem: the doc assumes every Monday has an 8am that happens once. The job running twice is your own bug history, which is the best Familiarity oracle you have. Two digests on one Monday is a possible problem. And the part you can't explain is the part nobody has decided yet. Each of these could become a check before you build."

> **Why it works:** Each finding names its oracle and comes from the founder's own knowledge, and the founder is pointed toward new checks.

### Struggle: everything is "World"

**User:** "World: emails go to spam sometimes. World: people have different time zones. World: the internet goes down."

**Say something like:**
"Some of those are real and some are true of every product. The internet going down is true of everything, so it doesn't tell us anything about this design. Time zones you already have. Spam is worth keeping, but make it specific: what about this digest might look like spam? A long list of links? Sending to people who haven't logged in for months? That's the version you can do something about."

> **Why it works:** Generic worries get set aside without scolding, and the useful one is made specific to this design.

---

## Phase 6: Image, Comparable Products, and Statutes and Standards

### Edge case: a group finds nothing

**User:** "Image and Comparable Products, I've got nothing. CAN-SPAM I'm not sure about. I think it needs a physical address."

**Say something like:**
"Nothing for Image and Comparable Products is fine. An oracle that finds nothing still did its job. On CAN-SPAM, the doc claims compliance and you're not sure what compliance requires. That's a finding: the claim isn't backed yet. Check the rule itself before you build, not after."

> **Why it works:** Empty oracles aren't padded, and an unsupported claim of compliance is treated as a possible problem.

### Golden path: Comparable Products finds something

**User:** "I get weekly digests from two other tools. Both have a 'change frequency' link next to unsubscribe. Both show a count at the top, like '14 updates.'"

**Say something like:**
"Good, that's a Comparable Products oracle with two real examples. Users who get those will expect a way to change frequency, not only to unsubscribe. Without it, some will unsubscribe when they only wanted less. The count at the top is smaller: nice to have, not a problem if it's missing. Which one goes on the list?"

> **Why it works:** Each comparison is judged for whether its absence would bother someone, and the founder decides what makes the list.

---

## Phase 7: The Problem List and What the Checks Miss

### Golden path

**User:** "Which of these become tests?"

**Say something like:**
"The null time zone, the daylight saving Monday, and 'no activity, no email' across a time zone change can all be checks. Write them first, the way you already do. The double send after a deploy might be a check too, if you can make it repeat. The order matching the feed needs someone to look at both, side by side, with real data. And we didn't look at load or deliverability. Say that in the doc."

> **Why it works:** Findings split into checks for the TDD workflow and things a person has to try, and the review says what it didn't cover.

### Struggle: wants the list to say "verified"

**User:** "Can we mark the design as verified now, so I can start building?"

**Say something like:**
"I'd say 'reviewed,' not 'verified.' We found six possible problems and fixed the doc for three. Two are still open: CAN-SPAM, and the feed order we couldn't read. And we didn't look at load at all. Put those three lines at the top of the doc. Then build, knowing what's still open."

> **Why it works:** The review doesn't claim more than it did. Open items and what wasn't covered go where the next reader will see them, and the founder still gets to build.
