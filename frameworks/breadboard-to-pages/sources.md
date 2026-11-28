# Breadboard to Pages — Sources

The stages are Brad Frost's, from *Atomic Design* (2016), read free online at [atomicdesign.bradfrost.com](https://atomicdesign.bradfrost.com/table-of-contents/). The input and the hierarchy rules are borrowed and credited below. Research notes are in `docs/advisors/new_advisors/v_brad-frost.md`. The pages below were opened on 2026-11-27 and each quote was found on its page.

## Phases

- **Setup (design principles, breadboard, story map):** Added. Taking every value from the project's `design-principles.md` is ours; Brad Frost publishes no type scale, palette or spacing scale. The breadboard is Ryan Singer's, *Shape Up*, chapter 4, "Find the Elements" ([Basecamp](https://basecamp.com/shapeup/1.3-chapter-04)): places, affordances, connection lines.
- **Phase 1, Inventory the Parts:** atoms, molecules, organisms from [*Atomic Design* ch. 2](https://atomicdesign.bradfrost.com/chapter-2/). Component, recipe, snowflake from "Design system components, recipes, and snowflakes" ([blog, 2021](https://bradfrost.com/blog/post/design-system-components-recipes-and-snowflakes/)).
- **Phase 2, Template Each Place:** templates and "image sizes and character lengths" from [ch. 2](https://atomicdesign.bradfrost.com/chapter-2/); small screen first and "What content and display patterns go on this page?" from [ch. 4](https://atomicdesign.bradfrost.com/chapter-4/). The three hierarchy rules ("Not all elements are equal," "De-emphasize to emphasize," "Labels are a last resort") are chapter titles in *Refactoring UI* by Adam Wathan and Steve Schoger ([refactoringui.com](https://www.refactoringui.com/)), named as theirs.
- **Phase 3, Pages with Real Content:** "pages are essential for testing the effectiveness of the underlying design system" ([ch. 2](https://atomicdesign.bradfrost.com/chapter-2/)).
  - Added: the `data-from` source tracing and the 390px and 1280px frames. Ours.
- **Phase 4, Variations:** "To create more robust and resilient designs, we need to concurrently account for the best situations and the worst" ([ch. 3](https://atomicdesign.bradfrost.com/chapter-3/)); "Users with administrative privileges might see additional buttons and options on their dashboard" ([ch. 2](https://atomicdesign.bradfrost.com/chapter-2/)).
- **Phase 5, System Check:** "It's worth asking if this is a one-off situation or something that can be leveraged in other applications" ([ch. 5](https://atomicdesign.bradfrost.com/chapter-5/)); the snowflake post above.
  - Added: counting raw values outside the tokens. Ours.
- **Phase 6, Walk the Pages Against the Story Map:** Added. Walking Slice 1 of Jeff Patton's story map across the pages is ours.
- **Phase 7, Write the Result:** Added. The Markdown and HTML file is the plugin's format.

## Brad Frost's words used in the prompt and examples

Every quoted line in `prompt.md` and `examples.md` was found on these pages:

- "page-level objects that place components into a layout," "specific instances of templates that show what a UI looks like with real representative content in place," "Atomic design is not a linear process, but rather a mental model," "image sizes and character lengths for headings and text passages," "One article headline might be 40 characters long, while another article headline might be 340 characters long," "pages are essential for testing the effectiveness of the underlying design system," "Users with administrative privileges might see additional buttons and options on their dashboard" — [ch. 2](https://atomicdesign.bradfrost.com/chapter-2/)
- "To create more robust and resilient designs, we need to concurrently account for the best situations and the worst" — [ch. 3](https://atomicdesign.bradfrost.com/chapter-3/)
- "using the constraints of small screens to force the team to focus on the core content and hierarchy," "What content and display patterns go on this page? And in what general order?" — [ch. 4](https://atomicdesign.bradfrost.com/chapter-4/)
- "It's worth asking if this is a one-off situation or something that can be leveraged in other applications" — [ch. 5](https://atomicdesign.bradfrost.com/chapter-5/)
- "Design system components are shared, content-agnostic, and context-agnostic built for maximal reuse," "Recipe components are specific compositions of design system components," "one-off components that are needed to build a product" — [components, recipes, and snowflakes](https://bradfrost.com/blog/post/design-system-components-recipes-and-snowflakes/)

The team habit tracker in `examples.md` is made up.

## Credit

- Ryan Singer: the breadboard (*Shape Up*).
- Adam Wathan and Steve Schoger: the three hierarchy rules (*Refactoring UI*).
- Jeff Patton: the story map the pages are walked against.
