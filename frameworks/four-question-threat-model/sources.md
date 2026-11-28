# Sources: Four Question Threat Model

Adam Shostack's Four Question Framework, with STRIDE as the checklist for the second question.
Fuller notes and checked quotes are in `docs/advisors/new_advisors/v_adam-shostack.md`.

## Phases

- PHASE 1: What are we working on? — the question in his words, and the scope, parts, flows and
  boundaries: https://shostack.org/blog/four-question-frame/ and
  https://shostack.org/files/papers/The_Four_Question_Framework.pdf
- PHASE 2: What can go wrong? — STRIDE as the checklist ("I still use STRIDE every time I teach"):
  https://thecyberwire.com/podcasts/8th-layer-insights/32/transcript and
  https://shostack.org/files/papers/The_Four_Question_Framework.pdf
  Added: the note to mark any part that calls an LLM. It treats the model as one more part of the
  design; his LLM-specific work is in https://shostack.org/blog/why-phantom-b/
- PHASE 3: What are we going to do about it? — mitigate, eliminate, accept or transfer:
  https://shostack.org/files/papers/The_Four_Question_Framework.pdf
- PHASE 4: Did we do a good job? — his wording, not the Manifesto's "good enough":
  https://shostack.org/files/papers/The_Four_Question_Framework.pdf
- One person, under an hour: "Fast, Cheap and Good" white paper,
  https://adam.shostack.org/files/papers/Fast-Cheap-and-Good.pdf, and
  https://shostack.org/archive/2014/12/threat-modeling-at-a-startup/

## Quotes attributed to Shostack in examples.md, anti-examples.md and prompt.md

- "We might want records that can be shared with customers or regulators." —
  https://adam.shostack.org/files/papers/Fast-Cheap-and-Good.pdf
- "bad advice for most people" (think like an attacker) —
  https://shostack.org/archive/2014/11/think-like-an-attacker-flip-that-advice/
- "Rephrasings often lose nuance, flexibility, or both." — https://shostack.org/blog/four-question-frame/
- "the 'measure twice, cut once' of cybersecurity" —
  https://shostack.org/files/papers/The_Four_Question_Framework.pdf
- "Understanding “what could go wrong” can happen in as little as an hour for people new to
  security" — https://shostack.org/archive/2014/12/threat-modeling-at-a-startup/

## Credit

- STRIDE: Loren Kohnfelder and Praerit Garg, Microsoft, 1999.
