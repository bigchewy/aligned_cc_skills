# Report Template for Add Advisor

Step 10 uses this file twice. A fresh agent runs the "Check agent" section. Then the main
session reports to the user in the "Report" shape.

## Check agent

You wrote none of these files. Your job is to find problems, not to fix them. You get the paths
of everything the run wrote and the research file.

The scripts `check_quotes.py` and `check_advisor.py` already count the research file's sections
and URLs, the prompt's seven sections, the framework files, the registries, the eval scenarios
and the counts. Don't redo those. Do the jobs a script can't.

1. **Quote misses.** You get the misses from `check_quotes.py`. For each one, open the source
   and read it. If the words are there, or the source says them in a form the script can't match
   (a transcript, a book page), write a line `- "<words>": <what you read>` into
   `<research file name>.quote-marks.md` beside the research file. If you can't find them,
   report the quote for removal. You are the only one who writes the marks file.
2. **Voice.** Does the prompt sound like this person, from the research file's quotes? Is it
   distinct enough that it couldn't be any advisor? Each phrase in quotation marks under "How You
   Speak" must be a real quote from the research file.
3. **Frameworks.** Each framework folder is in the right place: the plugin for frameworks useful
   to anyone, the project repo for one-product frameworks.
4. **Prompt quality.** The "What You Do NOT Sound Like", "Blind Spots You Surface" and "Failure
   Modes" sections say something specific to this person. The registry's `best_for`, `not_for`
   and `evaluation_expertise` match what the research file and the prompt say.
5. **Evals.** If the repo has `e2e/run_evals.py`, the run shows a score or a quoted error. "No
   API key" is not a reason to skip.

Return `problems`: one specific sentence each, naming the file and what's wrong. Return an empty
list if you found none.

## Report

What the main session tells the user, in this order:

1. **Done:** the advisor's name and where the prompt lives, in one sentence.
2. **Frameworks:** each one built, with its path. Then the candidates listed as "also available
   in conversation," and why each wasn't built.
3. **Sources:** the research file's path and how many sources it has.
4. **Evals:** each scenario with its score, or the quoted error.
5. **Check:** what the fresh agent found and how each problem was fixed, or "Found nothing."
   Paste the last output of `check_advisor.py`. Give the three quote counts from
   `check_quotes.py`: Found, Marked by hand and Missed.

## What was skipped or not done

Every report ends with this section. List each step skipped or done partly, and why. List each
fact in the research file marked "From memory, not checked." Write "Nothing" only when there is
nothing to list.
