---
name: TOPPER
description: A luminous laboratory world for model-evaluation evidence.
colors:
  ground: "#F3F6F4"
  surface: "#E5EFEC"
  paper: "#FAFCFB"
  ink: "#183337"
  muted: "#50666A"
  accent: "#126B62"
  accent-hover: "#0E554E"
  success: "#236B45"
  warning: "#815417"
  negative: "#A44338"
  chart-blue: "#346F91"
  line: "#D4E0DB"
typography:
  display:
    fontFamily: "Bricolage Grotesque, sans-serif"
    fontSize: "clamp(48px,6.6vw,92px)"
    fontWeight: 650
    lineHeight: 1.015
    letterSpacing: "-.04em"
  body:
    fontFamily: "IBM Plex Sans, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.7
  title:
    fontFamily: "Bricolage Grotesque, sans-serif"
    fontSize: "36px"
    fontWeight: 550
    lineHeight: 1.12
  label:
    fontFamily: "IBM Plex Sans, sans-serif"
    fontSize: "12px"
    fontWeight: 500
    lineHeight: 1.55
  evidence-mobile:
    fontFamily: "IBM Plex Sans, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.7
rounded:
  surface: "14px"
  hero-preview: "18px"
  control: "10px"
  field: "8px"
  badge: "6px"
---

# TOPPER visual system

Approved for implementation by the user's asset delivery and instruction to build on 13 October 2026.
The fuller rationale and contrast calculations are in DESIGN_DIRECTION.md. PRODUCT.md remains the authority for product truth.

The world is a daylight measurement laboratory: scattered specimen tiles align into paired comparisons and a traceable evidence stack.
The landing persuades with cinematic material imagery; the authenticated workbench supports repeatable operations and evidence reading.
The same light ground, petrol ink, teal actions, and fonts join both surfaces.

## Surface map

- /: three scroll-selected video chapters, word reveal, interactive HTML product preview, alignment path, feature imagery and resolved-state CTA.
- /sign-in: quiet video crossfades, opaque light form, password visibility, inline alert errors, busy state and a health-gated demo action that fills the public demo credentials.
- /sign-up: truthful team-access guidance with the welcoming video pair. Public registration is not implemented by the existing backend.
- /workbench: data-derived KPIs, execution/verdict charts, single-metric paired comparison, slice heatmap, filters, accessible table alternatives, workflow board, creation timeline and evidence drawer. Existing account, comparison, review, import, artifact and report views remain available.

## Typography and layout

Self-hosted Bricolage Grotesque and IBM Plex Sans, Latin subsets; font licenses are stored beside the fonts.
Display type is left-aligned with tight tracking and generous separation. The shorter-height desktop rule reduces headline size so controls do not overlap.
Body text uses 14–17px on normal surfaces; essential comparison evidence stays at least 14px on phones.
Ancillary metadata uses 10–12px. Real numbers use tabular numerals; hashes retain the existing monospace stack.

The landing uses a 1360px container with 56px desktop gutters and 22px phone gutters.
The workbench uses a fixed desktop sidebar and a horizontally scrollable navigation row on phones.
At <768px, cinematic pinned content becomes normal-flow chapters. The whole page must not scroll horizontally; evidence tables can scroll within their own regions.
Opacity, transform and limited initial blur supply motion. GSAP and Lenis own one landing ticker, with scoped cleanup.

## Color and chart meaning

Teal is the brand accent; blue distinguishes baseline data. Green, ochre and brick are reserved for semantic states.
Every chart has labels and values; a result is never conveyed by color alone.
Select one metric at a time to avoid combining incompatible units.
The backend's signed delta is expressed as improvement. A positive delta is favorable, including lower-is-better collection metrics.
Zero change is neutral. Missing, incomplete, unsupported or nonfinite values remain unavailable rather than becoming zero.
Synthetic evidence is explicitly labeled, including at narrow widths. A completed job is not release approval.

Tinted mint, blue-gray and mineral panels supply variation without making every surface glass.
Elevations use ink-tinted shadows. Form cards are opaque; veils keep media quiet behind the copy.
The logo mark and original transparent icons are reused. Six checkerboard-backed images were cleaned with imagegen; generated sources are retained in assets/brand-sources.

## Motion and accessibility

Reduced motion disables Lenis, scrub timelines, parallax, count-ups and autoplay; static posters and all story text remain accessible.
Video playback pauses offscreen and when the page is hidden. The active chapter alone plays.
Pause/resume controls explicitly name video playback.
Keyboard alternatives exist for chart filters, tables and the board. The drawer is a nonmodal region and supports Escape with focus return.
Interactive control targets are at least 44px high; utility icon buttons are at least 44px square.
The backend controls job-state transitions, so workflow cards do not invent drag-to-change-status behavior.

## Source and implementation boundaries

app/globals.css retains the house components' structural styles. app/cinematic.css owns the approved palette, fonts, surfaces and responsive/motion refinements.
New copy is in lib/i18n.ts; inherited workbench copy is in lib/ui-strings.ts.
Backend evidence, user-authored names and server errors retain their original content. Only English ships; there is no fake language picker.

Preserve validation, session expiry, owner/reviewer separation, synthetic labels, immutable experiment contracts, uncertainty and safety vetoes.
Do not add unsupported schedules, historical trends, fictional proof counters or an assistant without actual product data/capabilities.
See docs/FRONTEND_VERIFICATION.md for checks actually run and remaining device/performance checks.
