# Reverse-Engineered Brand — Sources

Pages opened on 2026-11-28.

April Dunford never described this build. It is a pipeline we wrote: it reads a company's public site and local files, runs the plugin's brand frameworks in parallel without stopping for answers, and writes a `brand/` folder plus a review page of open questions. Dunford is the advisor because positioning is the slice everything else depends on.

## Phases

- Phase 0, Intake: Added: ours. The one place the build stops to ask for the URL, the source folder, the write target and the org name.
- Phase 1, Extract (and 1.5, Competitor Research): Added: ours. Treating what customers did before (spreadsheets, a custom build) as alternatives alongside named competitors follows Dunford's positioning method, in which competitive alternatives come first. Her book *Obviously Awesome* (2019) teaches "How to break positioning down into five component pieces": https://www.aprildunford.com/books
- Phase 2, Auto-Framework Dispatch: Added: ours. Each slice is written by the plugin framework that owns it (5-components-positioning, strategic-narrative, messaging-distillation, buyer-persona, competitive-battle-card and others), run in auto mode. Each of those frameworks has its own sources.md for the method it uses.
- Phase 3, Load: Added: ours. The open-question cards, the `review.html` page and the paste-back step are the plugin's own design.

## Lines quoted as Dunford's own words

None. The prompt, examples.md and anti-examples.md put no quotes or stories in her mouth. The running example's company, Fieldline, is made up. Its competitor names (DispatchTrack, RouteMaster) are used across this folder's examples and test fixtures as stand-ins; nothing in the examples describes those real-world companies.

## Credit to others

- The owners of each framework the build dispatches, as listed in `frameworks/registry.yaml`.
