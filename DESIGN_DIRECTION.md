# MatchIQ — Frontend Redesign Direction

**Status:** Proposal for approval — no code changes until signed off  
**Author:** Senior UI/UX Designer (Claude)  
**Date:** 2026-12-06

---

## 1. Current Design Audit — Generic SaaS Patterns to Eliminate

The existing frontend (React 19, Tailwind v4, Lucide) is functional but visually undifferentiated. It clusters around **five tell-tale defaults** that appear regardless of subject matter:

| Pattern | Current Manifestation | Why It Reads as Template |
|---------|----------------------|--------------------------|
| **Near-black + acid accent** | `#09090B` bg, `emerald-500` primary, zinc grayscale | The "developer dark mode" default; no connection to entity resolution |
| **ALL-CAPS eyebrow labels** | `"PIPELINE EXECUTION"`, `"ATTRIBUTE DIFF"`, `"SIMILARITY VECTOR"` with `tracking-wider` | Mechanical hierarchy marker; used on every heading regardless of content |
| **Monospace everywhere** | `font-mono` on IDs, probabilities, labels, body text, buttons | Treats all text as code; removes typographic personality |
| **Middle-dot meta strings** | `"A · B · C"` in summaries, `p = 99.4% · MATCH` | Generic data-label convention; no semantic meaning |
| **Identical rounded cards** | `rounded-lg border border-zinc-800 bg-[#111113]` on every panel | Zero visual hierarchy; everything same elevation, same radius, same shadow |

**Additional template tells:**
- Hairline `border-zinc-800` on every container (zero weight variation)
- `text-zinc-500`/`text-zinc-400`/`text-zinc-200` as the only text scale
- Gradient washes (`bg-emerald-500/10`, `bg-rose-500/10`) as sole decoration
- Spaced em-dash labels: `"WORD — fragment"` pattern
- Tinted near-black (`#111113`, `#0c0c0e`) standing in for true black/white

**Result:** The UI feels like a generic admin dashboard, not a precision entity-resolution workbench.

---

## 2. Subject Matter as Design Anchor

**Product:** MatchIQ — Entity Resolution / Record Linkage platform  
**Core Job:** Take two messy datasets → find who matches whom → assign honest confidence → separate borderline cases for human review → export merged CSV  
**Key Metaphors:** *Signal from noise*, *convergence*, *threading/stitching*, *calibrated probability*, *1-to-1 resolution*  
**Audience:** Data engineers, ML engineers, data scientists, analysts — people who live in precision  
**Primary Values:** Precision, confidence, clarity under ambiguity, technical honesty

**Design Opportunity:** Visual language of **matching, linking, probability, thresholds** — not generic "data tables."

---

## 3. Proposed Design Direction

### 3.1 Typography — One Distinctive Pair

| Role | Typeface | Rationale |
|------|----------|-----------|
| **Display / Headlines / Hero Numbers** | **Fraunces** (variable, semi-condensed, optical size aware) | Distinctive serif with engineered feel — slight wedge serifs suggest precision instruments; optical sizing means it works at 48px and 14px. Not a default choice. |
| **UI / Body / Data / Code** | **IBM Plex Sans** (variable, 400/500/600) | Technical sans with genuine personality — designed for code + UI, open-source, excellent numerals (`tabular-nums` built-in), clear distinction from Fraunces. |

**Type Scale (clamp-based, fluid):**

| Token | Size (clamp) | Weight | Line Height | Use |
|-------|--------------|--------|-------------|-----|
| `--text-display` | `clamp(2.5rem, 5vw, 4rem)` | 600 | 1.1 | Landing hero, KPI hero numbers |
| `--text-h1` | `clamp(1.75rem, 3vw, 2.25rem)` | 600 | 1.2 | Page titles, section heads |
| `--text-h2` | `clamp(1.25rem, 2vw, 1.5rem)` | 500 | 1.3 | Card titles, inspector headers |
| `--text-body` | `1rem` | 400 | 1.6 | Body copy, descriptions |
| `--text-sm` | `0.875rem` | 400 | 1.5 | Secondary UI, metadata |
| `--text-xs` | `0.75rem` | 400 | 1.5 | Labels, badges, timestamps |
| `--text-data` | `0.875rem` | 500 | 1.4 | Probabilities, IDs, counts (tabular-nums) |
| `--text-mono` | `0.75rem` | 400 | 1.5 | Raw field values, code snippets only |

**No ALL-CAPS eyebrows.** No tracking-wider on headings. Hierarchy via **size, weight, color, space** — not mechanical markers.

---

### 3.2 Color Palette — 6 Named Tokens, Semantic Roles

Rooted in **signal (match) vs noise (non-match) vs uncertainty (review)** — not generic "primary/secondary."

| Token | Hex | Role | Why |
|-------|-----|------|-----|
| `--ink` | `#0B1220` | Deep base (not black) | Blue-black suggests depth/precision; warmer than `#000`, cooler than `#09090B` |
| `--paper` | `#FDFBF7` | Primary surface | Warm off-white (paper), not cool gray; reduces eye strain in long sessions |
| `--paper-muted` | `#F2EFE9` | Secondary surface | Subtle elevation step |
| `--signal` | `#C8962E` | **Match / Accept / High confidence** | Warm gold — value, confidence, "gold standard"; not acid green |
| `--signal-soft` | `#F5E9D0` | Match backgrounds, hover | 12% opacity of signal on paper |
| `--uncertain` | `#D4A843` | **Review / Borderline** | Amber-gold — attention, consideration; distinct from signal |
| `--uncertain-soft` | `#FDF3E7` | Review backgrounds |
| `--noise` | `#5B6B7A` | **Non-match / Reject / Low confidence** | Cool slate — recedes, separates; not rose/red (avoids "error" connotation) |
| `--noise-soft` | `#E8EBEF` | Non-match backgrounds |
| `--line` | `#D0D5DD` | Borders, dividers, rules | Single border token — weight varies by context, not color |
| `--text-primary` | `#181D27` | Primary text on paper | Near-black with warmth |
| `--text-secondary` | `#475467` | Secondary text | Clear step down |
| `--text-muted` | `#8A94A6` | Metadata, placeholders | — |

**Dark mode:** Inverted with same semantic tokens (signal stays gold, noise stays slate). Not a priority for v1 but tokens support it.

**No gradient washes.** No tinted near-blacks. Color = meaning.

---

### 3.3 Layout Concept — Asymmetric Precision Workbench

**Core principle:** *One bold focal element per view; everything else quiet and purposeful.*

#### Landing / Trace Inspector (View 1)
```
┌─────────────────────────────────────────────────────────────┐
│  MatchIQ                                    [GitHub] [Demo] │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│     ┌─────────────────────────────────────────────────┐     │
│     │  ENTITY RESOLUTION                              │     │
│     │  Precision matching at scale                    │     │
│     └─────────────────────────────────────────────────┘     │
│                                                             │
│     ┌─────────────────────────────────────────────────┐     │
│     │  ▸  Trace Inspector  —  Explore how the model   │     │
│     │      reasons about real pairs                   │     │
│     └─────────────────────────────────────────────────┘     │
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Typo +      │  │  No Phone    │  │  Hard Neg.   │      │
│  │  Alias       │  │  (0.968)     │  │  Family      │      │
│  │  0.994  ▸    │  │      ▸       │  │  0.042   ▸   │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Verified: 5-fold CV F1 0.996 · Brier 0.00021       │   │
│  │  50k × 55k resolved in 13.4s · 99.996% pairs pruned │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```
- **Left-aligned**, generous vertical rhythm
- Hero = the *concept* (entity resolution), not a metric strip
- Trace cases as **invitations**, not table rows — click to expand inline
- Benchmarks as a single quiet footer line, not a dense table

#### Workspace / Ingestion (View 2)
```
┌─────────────────────────────────────────────────────────────┐
│  MatchIQ                                    Step 1 of 4     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│     New Matching Job                                        │
│     Upload two CSVs or choose a curated preset              │
│                                                             │
│  ┌──────────────────────────┐  ┌──────────────────────────┐ │
│  │  DATASET A (Primary)     │  │  DATASET B (Candidate)   │ │
│  │                          │  │                          │ │
│  │  [ Drag .csv here ]      │  │  [ Drag .csv here ]      │ │
│  │  or browse               │  │  or browse               │ │
│  │                          │  │                          │ │
│  │  ─── or ───              │  │  ─── or ───              │ │
│  │  [ Load Preset ▼ ]       │  │  [ Load Preset ▼ ]       │ │
│  └──────────────────────────┘  └──────────────────────────┘ │
│                                                             │
│     [ Continue to Schema Mapping → ]                        │
└─────────────────────────────────────────────────────────────┘
```
- Two **asymmetric panels** (A primary, B candidate) — visual hierarchy matches domain
- Drop zones as **deliberate surfaces**, not generic dotted boxes
- Preset loader integrated, not modal
- Single primary CTA at bottom

#### Schema Mapping (View 3)
```
┌─────────────────────────────────────────────────────────────┐
│  MatchIQ                                    Step 2 of 4     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│     Map Columns to Canonical Fields                         │
│     Stitch multiple source columns → one semantic bucket    │
│                                                             │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  Canonical Field          │  Dataset A        │  B     │ │
│  ├───────────────────────────┼───────────────────┼───────┤ │
│  │  name                     │  given_name  +    │  full_ │ │
│  │       ████████████        │  surname          │  name  │ │
│  │       ░░░░░░░░░░░░        │  [John] [Smith]   │  [J S] │ │
│  ├───────────────────────────┼───────────────────┼───────┤ │
│  │  phone                    │  mobile_no        │  phone │ │
│  │       ████████            │  [9876543210]     │  [+91] │ │
│  ├───────────────────────────┼───────────────────┼───────┤ │
│  │  email                    │  email_id         │  email │ │
│  │       ████████            │  [john@co.com]    │  [js@] │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                             │
│     [ ← Back ]                    [ Run Matching Job → ]    │
└─────────────────────────────────────────────────────────────┘
```
- **Mapping as visual stitching** — connector lines between source columns and canonical field
- Preview values inline (not separate modal)
- Density appropriate for spreadsheet task; no card wrapper

#### Pipeline Progress (View 4)
```
┌─────────────────────────────────────────────────────────────┐
│  MatchIQ                                    Step 3 of 4     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│     Running: Synthetic India Hard Mode                      │
│     Job: 7f3a2e1c-9d4b...                                   │
│                                                             │
│     ┌────────────────────────────────────────────────────┐  │
│     │  ████████████████████████████░░░░░░░░░░░░░░░░░░░░  │  │
│     │  68%  ·  Scoring  ·  12.3s                          │  │
│     └────────────────────────────────────────────────────┘  │
│                                                             │
│     Ingest & Index          ▸  done   0.8s                  │
│     Normalize Fields        ▸  done   2.1s                  │
│     Block Candidates        ▸  done   4.3s                  │
│     Compute Features        ▸  done   7.9s                  │
│     ▸ Score with LightGBM      running  12.3s               │
│     Resolve 1-to-1          ○  queued                       │
│                                                             │
│     [ Cancel ]                                              │
└─────────────────────────────────────────────────────────────┘
```
- **Single dominant progress bar** (not 2px hairline) — the hero of this view
- Stage list as quiet companion, not equal partner
- Active stage visually emphasized (not just spinner)
- Time per stage shown — precision workbench feel

#### Results / Review (View 5) — Split Pane Redesigned
```
┌─────────────────────────────────────────────────────────────┐
│  MatchIQ                                    Step 4 of 4     │
├─────────────────────────────────────────────────────────────┤
│  Resolution Results                    [Export ▼] [Hist ▼]  │
│  1-to-1 resolved pairs · inspect diffs, triage review       │
│                                                             │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────┐  │
│  │  12,847  │  11,234  │  1,423   │  190     │  13.4s   │  │
│  │ Resolved │  Match   │  Review  │  Reject  │  Runtime │  │
│  └──────────┴──────────┴──────────┴──────────┴──────────┘  │
│                                                             │
│  ┌──────────────────────────────────────┬────────────────┐  │
│  │  TABLE (70%)                         │  INSPECTOR (30%) │  │
│  │  ┌────────────────────────────────┐  │  ┌────────────┐  │  │
│  │  │ A: 7f3a2e  │ B: 9d4b1c  │ 99.4% │  │  │ A ↔ B       │  │  │
│  │  │ John Smith   │ J. Smith   │ ●●●●● │  │  │ p = 99.4%  │  │  │
│  │  ├────────────────────────────────┤  │  │  ├────────────┤  │  │
│  │  │ A: 1a2b3c  │ B: 4d5e6f  │ 67.2% │  │  │  name   ●●●│  │  │
│  │  │ Acme Corp    │ Acme Inc   │ ●●○○○ │  │  │  phone  ●●●│  │  │
│  │  ├────────────────────────────────┤  │  │  │  email  ○○○│  │  │
│  │  │ A: 9z8y7x  │ B: 3w2v1u  │ 12.1% │  │  │  city   ●●●│  │  │
│  │  │ Metro Hosp   │ City Clinic│ ●○○○○ │  │  │  missing:  │  │  │
│  │  └────────────────────────────────┘  │  │  └────────────┘  │  │
│  └──────────────────────────────────────┴────────────────┘  │
│                                                             │
│  [← Prev]  Page 1 of 18  (12,847)  [Next →]                │
└─────────────────────────────────────────────────────────────┘
```
- **KPI strip as 5 equal tiles** — no hairline grid, no ALL-CAPS labels
- Table: **probability as visual weight** (bar + number), decision as colored dot + label
- Inspector: **feature vector as horizontal bars** (not vertical cards) — faster scanning
- Triage mode: full-width inspector with A/R/N shortcuts visible

---

### 3.4 Principles — High-Level Guidance

1. **Precision over density** — Show what matters for the decision at hand; hide the rest. The 28 features don't all need equal billing.

2. **Confidence made visible** — Probability is the hero metric. It gets visual weight (bar, size, color), not just a number in a cell.

3. **Matching as visual metaphor** — Connectors, stitching, convergence lines appear where mapping happens. Not decoration — structural.

4. **One bold choice per view** — Landing: the hero statement. Progress: the bar. Results: the KPI strip. Everything else recedes.

5. **Semantic color, not decorative** — Gold = match/accept, Slate = reject/separate, Amber = review/consider. No "primary blue."

6. **Type as interface** — Fraunces for moments that matter; IBM Plex Sans for everything else. No monospace unless showing code/raw values.

7. **Respect the work** — Loading, empty, and error states explain *what to do next*, not just *what happened*. No spinners without context.

8. **Restraint** — No gradient washes, no soft shadows on every card, no hover transitions on static elements. Motion only on user action (expand, confirm, navigate).

---

## 4. Component-Level Token Mapping (for implementation)

| Current Pattern | New Token | Notes |
|-----------------|-----------|-------|
| `bg-[#09090B]` | `bg-[var(--ink)]` | Base background |
| `bg-[#111113]` | `bg-[var(--paper-muted)]` | Card/surface |
| `border-zinc-800` | `border-[var(--line)]` | Single border token |
| `text-zinc-100` | `text-[var(--text-primary)]` | Primary text |
| `text-zinc-400` | `text-[var(--text-secondary)]` | Secondary |
| `text-zinc-500` | `text-[var(--text-muted)]` | Muted |
| `text-emerald-400` | `text-[var(--signal)]` | Match/accept |
| `bg-emerald-500/10` | `bg-[var(--signal-soft)]` | Match bg |
| `text-amber-400` | `text-[var(--uncertain)]` | Review |
| `bg-amber-500/10` | `bg-[var(--uncertain-soft)]` | Review bg |
| `text-rose-400` | `text-[var(--noise)]` | Reject |
| `bg-rose-500/10` | `bg-[var(--noise-soft)]` | Reject bg |
| `font-mono` | `font-sans` (Plex) / `font-serif` (Fraunces) | Context-dependent |
| `text-[10px] uppercase tracking-wider` | `text-xs font-medium` | No mechanical eyebrows |
| `rounded-lg` | `rounded-md` (8px) / `rounded-lg` (12px) | Two radii only |

---

## 5. Review Against Brief

| Brief Requirement | Addressed? | How |
|-------------------|------------|-----|
| Distinctive visual identity (not generic SaaS) | ✅ | Fraunces + Plex Sans, signal/noise palette, asymmetric layouts |
| Excellent typography | ✅ | Variable fonts, optical sizing, clear scale, no ALL-CAPS |
| Carefully chosen color palette | ✅ | 6 semantic tokens rooted in domain metaphors |
| Beautiful layouts, strong hierarchy | ✅ | One bold element per view, asymmetric precision workbench |
| Thoughtful spacing/proportions | ✅ | Fluid type scale, generous vertical rhythm, clamp-based |
| Subtle meaningful animations | ✅ | Only on user action (expand, confirm, navigate) |
| Responsive layouts | ✅ | Clamp-based tokens, grid/flex with breakpoints |
| Consistent design language | ✅ | Token system, two typefaces, semantic color |
| Polished loading/empty/error states | ✅ | Principle #7 — directional, not mood |
| Do not modify until approved | ✅ | This is the proposal |

---

## 6. Next Steps (Upon Approval)

1. **Create token CSS file** — `:root` with all `--tokens` above
2. **Add fonts** — `@import` Fraunces (Google Fonts) + IBM Plex Sans (self-hosted or CDN)
3. **Build component library** — Button, Card, Badge, Input, Table, Inspector, ProgressBar, KPIStrip
4. **Refactor views in order:** Landing → Workspace → Mapping → Progress → Results
5. **Preserve all API contracts** — Zero backend changes; only frontend presentation layer
6. **Verify keyboard shortcuts (A/R/N)** still work in triage mode
7. **Test responsive breakpoints** (mobile: stacked; tablet: split; desktop: full)

---

**Approval needed:** Please review the direction above. Specific feedback on:
- Typeface pair (Fraunces + IBM Plex Sans) — alternative: Syne + Space Grotesk
- Signal gold (`#C8962E`) vs. warmer/cooler — alternative: `#B8860B` (darker) or `#D4A017` (brighter)
- Asymmetric landing vs. centered — I recommend left-aligned for precision feel
- Dark mode priority (can defer to v2)

Once approved, I'll begin implementation with the token system and component primitives.