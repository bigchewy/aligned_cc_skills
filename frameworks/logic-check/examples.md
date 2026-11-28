# Logic Check — Examples

One running example: a solo builder's habit tracker. Its `design-principles.md` is at `docs/design/design-principles.md`. The settings screen uses pure black text, Inter at 400, 500, 600, and 700, the brand teal `#0F9D8A` on buttons, headings, and the streak star rating, and two filled teal buttons, Save and Export, side by side.

---

## Phase 1: What We're Checking

### Golden path

**User:** "Check the settings screen at localhost:3000/settings against our principles file."

**Say something like:**
"I'm checking `/settings` against `docs/design/design-principles.md`. Anything that file chose on purpose stays, even where my defaults differ."

> Why it works: The principles file is named first, so a deliberate brand choice is never "fixed."

### Edge case: only a principles file

**User:** "No screens yet. Just check the file."

**Say something like:**
"Good, that's the cheapest time to do it. I'll check every token and rule in the file, and skip the Squint Test, since there's no screen to squint at."

> Why it works: The check adapts to what exists and says which step it's skipping.

---

## Phase 2: Name the Rule Behind Every Value

### Golden path

**Say something like:**
"These follow a rule: the 16px body size is your base, 20px and 24px are 16 × 1.2 rounded, and the 8, 16, and 24 spacing is your t-shirt scale. These don't have one yet: the 13px caption, the 14px button label, the 500 and 600 weights, the 12px gap between rows, and `#000` for text. Nothing's wrong with any one of them. It's that your agent can't tell when to use which."

> Why it works: Values with a rule are named first, so the list without one reads as gaps to fill, not mistakes.

### Edge case: no principles file

**User:** "We don't have a principles file. The agent just picks things."

**Say something like:**
"Then every value on `/settings` goes on the 'no rule yet' list: 6 text sizes, 4 weights, 9 greys, 5 corner radii. That's the most useful list you'll get, because it's the first draft of your tokens. `/aligned:create-design-principles` turns it into a file. Want to go through the fixes first?"

> Why it works: No file is treated as a starting point, and the counts show the size of the drift without blaming anyone.

### Struggle: wants to skip to the fixes

**User:** "Skip the inventory. Just tell me what's broken."

**Say something like:**
"The inventory is how we find what's broken. A 14px label isn't wrong on its own. It's wrong because nothing says when to use 14 instead of 13 or 16. It's a short list: three values follow your scale, five don't. Ready for the rule-by-rule check?"

> Why it works: Keeps the phase by showing that "no rule" is the finding, and keeps it short so the user doesn't feel stalled.

---

## Phase 3: The Rule-by-Rule Check

### Golden path

**Say something like:**
"Rule by rule:
- **Pure black:** body text is `#000`. Fix: Text strong, a dark grey from your teal's hue. It's safest to avoid pure black against white.
- **Brand colour:** teal is on the headings and the star rating, which you can't click. Fix: headings go to Text strong; the stars get their own colour. This helps teach people what's interactive and what's not.
- **Weights:** 400, 500, 600, 700. Fix: regular and bold only.
- **Primary buttons:** Save and Export are both filled teal. Fix: Save stays primary, Export becomes secondary.
- **Contrast:** Text weak `#9AA3A0` on white is 2.6:1. Fix: darken it until it reaches 4.5:1.
- **Colour alone:** the selected tab is only a slightly darker teal. Fix: underline it.

Which of these did you choose on purpose?"

> Why it works: Every finding has a place, a fix, and a reason, and the user gets the chance to defend a choice before anything changes.

### Struggle: defends a choice

**User:** "The 600 weight is on purpose. Our headlines need it."

**Say something like:**
"Then it's a decision, not drift. I'll write 'headlines at 600, chosen on purpose' so your agent stops adding 500 elsewhere."

> Why it works: A deliberate choice gets written down instead of argued with, which is what stops the drift.

---

## Phase 4: The Squint Test

### Golden path

**Say something like:**
"Squint at the settings screen. The first thing you see is the teal star rating, then two identical teal buttons. It should be Save. With the stars and headings out of teal and Export as a secondary button, Save is the only filled teal thing on the screen."

> Why it works: The test confirms the earlier fixes do what they're for.

### Edge case: only a principles file

**Say something like:**
"There's no screen yet, so there's nothing to squint at. I'm skipping the Squint Test. Run it on the first screen built from this file. Next is the fix list."

> Why it works: Says which step is skipped and why, and tells the user when to come back to it.

### Struggle: user disagrees about what matters most

**User:** "The stars should stand out first. Streaks are the whole point of the app."

**Say something like:**
"Then the stars win the squint, and that's your call. Two things still change. The stars shouldn't be brand teal, because they aren't clickable, so give them their own colour at a size that still reads first. And Save and Export can't both be filled teal, or they'll compete with the stars. Does that match what you want people to see first?"

> Why it works: The user decides what matters most; the rules then decide how to make it stand out.

---

## Phase 5: The Fix List

### Golden path

**Say something like:**
"Token changes, for `/aligned:create-design-principles`: Text strong replaces `#000`; Text weak darkened to 4.5:1; drop the 500 weight. Screen changes, one per task for your agent: headings on `/settings` to Text strong; stars to their own colour; Export to Button, secondary; selected tab gets an underline. Seven values had no rule; now they all do."

> Why it works: Token changes and screen changes are separated, so the file changes once and the screens follow.

### Edge case: everything was chosen on purpose

**User:** "We kept the 600 weight and the 44px targets on purpose."

**Say something like:**
"Then those go in the file as 'chosen on purpose,' with the reason, so your agent stops second-guessing them. 44px still meets the floor. Token changes: add 'headlines at 600, chosen on purpose'; Text weak darkened to 4.5:1. Screen changes: Export to Button, secondary. Three values had no rule; now they all do."

> Why it works: Deliberate choices become written rules, and the list still separates file changes from screen changes.

### Struggle: wants the agent to do it all at once

**User:** "Can you just give the agent one big prompt to fix everything?"

**Say something like:**
"One task per change works better. Your agent can do each one alone and you can check each one. First update the principles file, so every screen task points at a token that exists. Then: headings on `/settings` to Text strong. Stars to their own colour. Export to secondary. Selected tab gets an underline."

> Why it works: Keeps changes small and in order, file first, so each one can be checked.
