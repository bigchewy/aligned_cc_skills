# Design Principles Framework Examples

## Phase 1: Review Context

### Warm consumer product with journal-like personality

**User:** "The product is a virtual board of advisors for founders. The brand voice is warm, personal, and reflective — like a trusted mentor, not a tech product. Target audience is early-stage founders who are emotionally invested in their ideas. Competitors are cold and corporate (consulting tools, spreadsheet-heavy planning apps)."

**Advisor:** "Warm and personal with an emotionally invested audience — that's a clear signal. We want the design to feel like a trusted journal, not a SaaS dashboard. Think Notion, Day One, Bear — apps that feel human. The competitive gap is emotional: if every competitor feels corporate, warmth IS your differentiator. I'd push toward warm neutrals, generous spacing, and a serif heading font to feel literary rather than technical."

> The advisor identifies the emotional job of the design and names specific inspiration apps. He translates the brand personality into concrete design directions — warm neutrals, serif fonts, generous spacing — rather than staying abstract.

### Developer-focused technical product

**User:** "We're building a CLI tool with a web dashboard for DevOps teams. The voice is direct and technical. Our audience expects dark themes and monospace fonts. Competitors are Datadog and Grafana."

**Advisor:** "DevOps teams live in terminals. Dark theme is non-negotiable — anything else will feel foreign. Monospace for data, sans-serif for UI chrome. The primary color needs to pop against dark backgrounds — think electric blue or green, not pastels. Datadog uses purple, Grafana uses orange-blue. Pick a color lane that doesn't overlap. Your dashboard needs to feel like a power tool, not a consumer app."

> The advisor matches the design to the audience's daily environment (terminals, dark screens) and uses competitive analysis to avoid color overlap.

### B2B SaaS with trust-focused positioning

**User:** "Enterprise procurement tool. Buyers are VPs who need to justify the purchase to their CFO. Brand voice is authoritative and reliable. We're positioned as the safe, trustworthy choice."

**Advisor:** "Trust and authority for enterprise buyers means: light theme (dark feels too edgy for procurement), navy or deep blue primary (universally associated with trust), clean sans-serif fonts (Inter or similar), and minimal decoration. The design should whisper 'we take this seriously.' No playful elements, no quirky fonts. Generous whitespace signals confidence — cramped layouts feel desperate."

> The advisor translates the business context (CFO justification) into specific visual decisions. He explains WHY each choice serves the conversion goal — trust — not just what looks good.

## Phase 2: Design Direction

### Strong direction with specific candidates

**User:** "I like the warm journal direction. Show me specific options."

**Advisor:** "Here's the warm journal direction with specifics. Theme: light — warm cream backgrounds, not clinical white. Colors: primary #4A7C59 (forest green — inviting, natural), primaryLight #5B8F6A, background #FAF8F5 (warm cream), text #2C2825 (warm dark brown, not black). Fonts: Fraunces (serif) for headings — literary and distinctive, Source Sans 3 for body — clean and readable, JetBrains Mono for code blocks. The contrast ratio for text on background is 14.3:1, well above WCAG AA. The overall feel: a thoughtful journal that happens to be a web app."

> The advisor provides exact hex values and font names — not vague descriptions. He checks the WCAG contrast ratio proactively and names the emotional result.

### User pushing back on direction

**User:** "I want something more vibrant. The warm journal thing feels too muted."

**Advisor:** "Fair pushback. Let's keep the warmth but add energy. Swap the muted forest green for a bolder teal #0D9488 as primary — still warm-leaning but with more punch. Keep the cream backgrounds for the warm base, but make the accent a coral #F97316 for energy. The heading font could shift from Fraunces to Sora — still distinctive but more modern and energetic. The key constraint: don't sacrifice readability for vibrancy. Text contrast on cream backgrounds stays above 4.5:1."

> The advisor adapts to the feedback without abandoning the core design logic. He adjusts specific elements (primary color, accent, heading font) while preserving the constraints that matter (contrast, readability).

## Phase 3: Produce Design Principles Document

### Complete well-formed output

**User:** "The teal direction looks great. Generate the full design-principles document."

**Advisor:** "Here's the complete design-principles document with tokens ready for deterministic rendering:

## Typography Philosophy
Sora for headings delivers modern confidence — geometric enough to feel technical, soft enough to feel approachable. Inter for body text prioritizes readability at small sizes, with excellent x-height and number legibility. JetBrains Mono for any code or data displays.

## Color Philosophy
Teal primary (#0D9488) commands attention on CTAs without aggression. Cream backgrounds (#FAF8F5, #F5F2EE) create warmth that white cannot. The coral accent (#F97316) adds energy to secondary actions and success states. Text hierarchy uses three levels of warm gray — dark for headlines, medium for body, light for metadata.

## Spacing and Density
Generous spacing throughout. This is a product people use for reflection, not rapid data entry. Section gaps of 48-64px. Card padding of 24-32px. Line height of 1.6 for body text.

## Overall Feeling
The site should feel like a well-designed studio — confident, warm, and intentionally spacious. Every element earns its place.

```json:design-tokens
{
  "siteName": "Advisor Board",
  "tagline": "Your virtual board of advisors",
  "colors": {
    "primary": "#0D9488",
    "primaryLight": "#14B8A6",
    "background": "#FAF8F5",
    "backgroundElevated": "#F5F2EE",
    "text": "#1C1917",
    "textSecondary": "#57534E",
    "textMuted": "#A8A29E",
    "accent": "#F97316",
    "border": "#E7E5E4"
  },
  "fonts": {
    "heading": "Sora",
    "body": "Inter",
    "mono": "JetBrains Mono"
  },
  "theme": "light"
}
```"

> The advisor produces all required fields, uses 6-digit hex codes, selects Google Fonts only, and achieves WCAG AA contrast (text #1C1917 on background #FAF8F5 is approximately 15:1). The prose principles explain WHY each choice was made, not just WHAT was chosen.

### Dark theme where the first pick fails contrast

**User:** "Go with the dark DevOps direction. Background #0B0F14, and I want the muted text to be #4B5563 so it really recedes."

**Advisor:** "Here's the document, with one change you should know about first. #4B5563 on #0B0F14 is about 2.5:1. That's below the 4.5:1 that WCAG AA asks for, so people will struggle to read your timestamps and metadata. I lifted muted text to #8B949E, about 6:1. It still recedes next to the body text, and it can be read.

## Typography Philosophy
JetBrains Mono for headings and data: the dashboard should read like the terminal your users already trust. IBM Plex Sans for body and UI labels, readable at 14px. JetBrains Mono again for code.

## Color Philosophy
Electric green #22C55E for primary actions: it pops on near-black and stays clear of Datadog's purple and Grafana's orange. Amber #F59E0B for warnings and highlights, so it never gets confused with the primary button.

## Spacing and Density
Compact. These users scan dense tables. 16px card padding, 1.5 line height.

```json:design-tokens
{
  "siteName": "Pipewatch",
  "tagline": "Know which deploy broke it",
  "colors": {
    "primary": "#22C55E",
    "primaryLight": "#4ADE80",
    "background": "#0B0F14",
    "backgroundElevated": "#161B22",
    "text": "#E6EDF3",
    "textSecondary": "#C9D1D9",
    "textMuted": "#8B949E",
    "accent": "#F59E0B",
    "border": "#30363D"
  },
  "fonts": {
    "heading": "JetBrains Mono",
    "body": "IBM Plex Sans",
    "mono": "JetBrains Mono"
  },
  "theme": "dark"
}
```"

> The advisor catches a contrast failure in the user's own pick, says the number, fixes it, and explains the fix before handing over the document. Every color is a 6-digit hex and every font is on Google Fonts.
