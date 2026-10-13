# TOPPER: proposed design direction

Status: IMPLEMENTED. The user supplied the assets and explicitly instructed implementation on 13 October 2026. See DESIGN.md and docs/FRONTEND_VERIFICATION.md for the delivered system and actual checks.
Prepared 13 October 2026 from PRODUCT.md, DESIGN.md, current frontend/types/auth routes, the supplied master prompt, three supplied videos, and six browser reference captures.

## Project brief and design read

- App: TOPPER, a model-evaluation workbench.
- Purpose: turn versioned datasets and model outputs into reproducible comparisons, blinded judgments, and evidence-linked release decisions.
- Users: ML engineers and evaluation reviewers. Desktop is the primary work surface; phones must support reading evidence and reviewing cases.
- Audience assumption: a product demo for technical judges and stakeholders. No deadline or demo duration supplied.
- Domain: measurement laboratories, paired samples, calibration, provenance and scientific review.
- Existing stack: Next.js 15, React 19, TypeScript, native CSS, Phosphor icons; FastAPI backend. GSAP, Lenis and Recharts are installed for the delivered frontend.
- Languages: English initially. Centralize all frontend strings in an i18n dictionary; add a language picker only for languages actually translated.
- Anti-reference: the example P2E Bridge navy/violet, Manrope/Inter and frame-sequence hero. The incumbent TOPPER small Public Sans/green workbench needs a more expressive redesign.
- Modes: landing persuades, auth establishes trust, workbench supports frequent operations.

Reading this as a technical product landing and evaluation dashboard with cinematic laboratory imagery, light mineral surfaces and evidence-first interactions.
Design dials: landing variance 7, motion 7, density 3; workbench variance 4, motion 3, density 6.
This is a custom TOPPER design, not a reproduction of Microsoft Power BI or its design system.

## 1. Domain metaphor

Scattered evaluation samples align into paired comparisons, then settle into a traceable evidence stack.
Physical media depicts blank specimen tiles and optical alignment. Actual scores, confidence intervals and decisions belong in accessible HTML, never generated footage.
The visual transition must not imply that alignment itself proves a model passed.

## 2. Three adjectives

Precise. Luminous. Assured.

## 3. Palette

Mineral laboratory surfaces, smoked instrument ink, petrol calibration marks and restrained status pigments.

| Token | Value | Use |
|---|---|---|
| --ground | #F3F6F4 | Page ground |
| --surface | #E5EFEC | Tinted panels and diagram fields |
| --paper | #FAFCFB | Forms, tables and raised surfaces |
| --ink | #183337 | Headings and primary text |
| --muted | #50666A | Secondary text |
| --accent | #126B62 | The single brand accent and primary actions |
| --success | #236B45 | Semantic success only |
| --warning | #815417 | Semantic warnings only |
| --negative | #A44338 | Semantic failures only |
| --chart-blue | #346F91 | Baseline data series only, not a second brand accent |

Shadows: rgba(24,51,55,0.10). Elevated surfaces use restrained shadows, not glass on every card.
Use mint, petrol and muted blue chart fills with labels/patterns. Warning/failure colors retain their meanings.
Thin decorative separators may be low contrast; interactive boundaries must use the accent or another verified 3:1 boundary.
The same palette applies to every section and auth screen. No dark theme is proposed.

### Calculated WCAG text contrast

Computed using sRGB relative luminance and (Llighter + 0.05)/(Ldarker + 0.05). These are opaque token pairs, not a claim about video or a finished UI.
All proposed text pairs exceed 4.5:1 for normal text.

| Foreground | Background | Ratio |
|---|---|---|
| --ink | --ground | 12.31:1 |
| --ink | --surface | 11.41:1 |
| --ink | --paper | 13.00:1 |
| --muted | --ground | 5.59:1 |
| --muted | --surface | 5.19:1 |
| --muted | --paper | 5.91:1 |
| --accent | --ground | 5.84:1 |
| --accent | --surface | 5.41:1 |
| --accent | --paper | 6.17:1 |
| --success | --ground | 5.92:1 |
| --success | --surface | 5.49:1 |
| --success | --paper | 6.25:1 |
| --warning | --ground | 6.00:1 |
| --warning | --surface | 5.57:1 |
| --warning | --paper | 6.34:1 |
| --negative | --ground | 5.61:1 |
| --negative | --surface | 5.20:1 |
| --negative | --paper | 5.93:1 |
| --chartBlue | --ground | 5.04:1 |
| --chartBlue | --surface | 4.67:1 |
| --chartBlue | --paper | 5.32:1 |
| --paper | --accent | 6.17:1 |

Text over media must sit on an opaque paper text plate or fully opaque form surface. A translucent veil alone cannot guarantee these ratios.
Use an accent focus ring with offset; chart distinctions use both color and marks/labels.

## 4. Type pairing

Display: **Bricolage Grotesque**, 600/700. Its compact, distinctive shapes give the landing a recognizable voice without suggesting luxury fashion.
Text: **IBM Plex Sans**, 400/500/600. Technical clarity and robust labels fit model evaluation and repeated evidence reading.
Load through next/font with local/self-hosted fallback when the build cannot fetch font assets.
Keep hashes in the existing monospace stack; use tabular numbers in KPIs and charts.

Landing display: clamp(44px, 6.5vw, 96px), line-height 1.02, tracking -0.045em.
Workbench titles: 28–36px; body 14–16px. Essential evidence remains at least 14px on phones.
Use a 12-column desktop grid, 24–48px gutters, max width 1440px; single column below 768px.
Surface radius 16px, controls 10px, small badges 6px; pill geometry is reserved for navigation/filter chips.

## 5. Hero archetype and page structure

Primary: **(b) pinned video chapters crossfading with scroll**.
It tells three clear acts, uses the supplied 8-second clip workflow and distinguishes this app from the previous frame-sequence hero.
Scroll selects chapters; video plays within the current chapter. This is not frame-perfect video seeking.
On desktop use about 3.5 viewport heights with one pinned viewport; on phones use three normal-flow poster-led chapters.

First viewport: oversized left-aligned headline, short lede and two actions on the left; luminous specimen geometry on the right.
Proposed headline: "Make your next model decision defensible."
Lede: "Compare model outputs, inspect uncertainty, and publish the evidence behind each release decision."
Actions: "Open workbench" and "See how it works". Avoid invented customer logos or performance claims.

Three beats remain in DOM order with numbered markers required by the brief:
- 22%: "01 / Freeze the comparison" — fix datasets, outputs and model revisions.
- 47%: "02 / Inspect the difference" — compare paired results, slices and human judgments.
- 72%: "03 / Keep the evidence" — inspect checks and publish a traceable report.

Secondary moments, only three:
1. A short word-reveal statement: "A score is only the beginning."
2. A real dashboard reveal: tilt 58 degrees / scale .72 to flat, then reveal measured evidence.
3. An SVG alignment path connecting Freeze → Compare → Review → Publish.

Closing CTA reuses the resolved clip with a light veil and opaque copy area.
Floating light nav: How it works, Evidence, Workbench, Sign in. Keep a visible skip link.
The dashboard preview reuses actual components/data with a visible synthetic-demo label when appropriate.
If there is no data, show a useful empty state; do not fill in invented charts.

## 6. Motion signature

- Entry easing: expo.out for landing headline; power3.out for content.
- Scroll blends: power3.inOut, scrub smoothing .65.
- Micro-interactions: cubic-bezier(.22,1,.36,1), 140–220ms.
- Section entries: 450–650ms, stagger 70ms, maximum 28px translation.
- Headline exception: 700ms, 60px entrance, brief blur up to 18px only on initial load.
- Auth crossfade: 1.2s, transform scale 1.06 → 1.
- Lenis lerp .09, smoothWheel, one loop driven by gsap.ticker.
- No continuous React state updates from scroll. Scope GSAP with context and revert; remove ticker callbacks and destroy Lenis on unmount.
- Dashboard changes remain quick. Count-up only on first measured-data entry, never each six-second workspace refresh.
- Reduced motion: no Lenis smoothing, pinning, scrubbing, parallax, count-up or autoplay. All content stays visible in document order.
- Native scrolling remains available; provide pause controls for decorative video.

Signature interaction: **select a slice, follow its evidence**.
Clicking a slice bar filters the paired evidence table and updates the visible count; keyboard selection does the same. A detail drawer exposes the corresponding records, metric status and uncertainty.
Landing alignment imagery resolves into this same comparison grammar, connecting the cinematic story to a useful action.

## 7. Reference board

Opened and captured six source pages in Chrome DevTools on 13 October 2026. These are reference observations, not copied layouts or licensed asset imports.
The browser tool refused saving captures into this workspace because its configured roots differ; viewport screenshots are present in the tool conversation, not committed PNG files.

| Reference | Observed technique to adapt | What TOPPER takes |
|---|---|---|
| [Landbook](https://land-book.com/) | Pip thumbnail's large compact type; Cofactr's physical-world product imagery | Decisive typography and real domain material rather than a generic gradient |
| [GSAP Showcase](https://gsap.com/showcase/) | Large central showcase stage and pale sculptural objects in the visible example | A generous media stage and restrained chapter choreography; no dark palette |
| [ThreeUI](https://threeui.com/browse) | Oblo's bold type/object composition and Sketchbook's pale material field | Distinct placement of a tactile object on a light ground; no WebGL dependency |
| [Magic UI](https://magicui.design/) | Strong display/body hierarchy and clear primary/secondary actions | Clear CTA hierarchy; omit purple glows and centered template structure |
| [React Bits](https://reactbits.dev/) | Working component preview beside concise explanatory copy | Make product demonstrations interactive; omit particle backgrounds |
| [Awwwards](https://www.awwwards.com/websites/) | Neutomni's confident type and Bearplus's product-as-object thumbnail | Bold scale and a deliberate physical framing for the real dashboard |

Godly's web fetch redirected to an inaccessible destination; it was not used as evidence.
Figma/Stitch MCP tools are not exposed in this session, and no Figma file was supplied. Chrome DevTools is available and was used.
No claim of an award or guaranteed award outcome is made.

## 8. Media plan

See docs/GENERATION_PROMPTS.md for seven video prompts, full logo and mark prompts, and a consistent twelve-icon family.
No assistant/chat capability exists in the inspected frontend; omit a chatbot avatar for now.

### Supplied video inspection

| Supplied file in Downloads | Technical probe | Visual inspection | Proposed disposition |
|---|---|---|---|
| Generated Video October 13, 2026 - 6_51PM.mp4 | 8s, 1280×720, 24fps, audio stream | Dark crystalline radial form with blue highlights | Motion reference only; replace with daylight act 1 |
| Generated Video October 13, 2026 - 6_52PM.mp4 | 8s, 1280×720, 24fps, audio stream | Dark glass twist with prominent electric lightning | Motion reference only; replace with daylight act 2 |
| Generated Video October 13, 2026 - 6_54PM.mp4 | 8s, 1280×720, 24fps, audio stream | Two people in a photography studio, faces visible | Exclude from no-faces media plan; replace with act 3 |

Contact sheets at docs/design-review/6_51PM.jpg, 6_52PM.jpg, 6_54PM.jpg sample 0/2/4/6 seconds.
Full playback, first/last-frame loop matching and flash detection have not been verified.
The supplied 720p footage is below the requested 1080p source specification. Upscaling cannot recover missing detail.
Do not lighten these clips and pretend they were generated in daylight. The new prompts change the lighting and material story at source.

After approval and suitable sources: MP4 H.264 + WebM VP9, strip audio, JPEG poster, WEBP logos/icons.
Target 1080p sources; use 720p mobile variants if measured performance warrants them.
Only the first hero clip gets preload auto; subsequent clips and below-fold media load on demand.
Poster/copy paint first, so LCP does not wait for video.
No frame sequence is required for archetype (b); the 200–260 frame requirement applies only if (a) is later chosen.

## 9. Workbench design and scope

Reuse current components and backend contracts. Retain owner/reviewer permissions, auth/session expiry, import validation, synthetic labels and unavailable metric explanations.

### Data-backed dashboard
- KPI strip: experiment count, measured evidence coverage, pending reviews and run status, each derived from available data with its scope labeled.
- Experiment timeline: created_at and status, not invented completion timestamps.
- Comparison: paired baseline/candidate bars with 95% confidence intervals where present; metrics with different units get separate scales.
- Breakdown: slice counts and selected metric deltas. Cross-filter by slice, metric and experiment.
- Human review: vote distribution and disagreements, with denominators and unavailable agreement shown honestly.
- A heatmap is conditional on comparable, complete slice data; show unavailable cells explicitly.
- No invented trend line when historical measurements are absent.
- All charts have accessible text/table equivalents, units, labels and non-color distinctions.

### Workflow and interaction
Use existing experiment states for a board with filters and detail drawers. Backend job states are system controlled; dragging a card must not mutate execution status.
For a supported user-editable workflow, add drag-and-drop with keyboard move controls only after confirming its actual backend transitions.
No Gantt chart without start/end schedule data. The available creation/run timeline is the truthful alternative.
Retain Ctrl/Command+K search, breadcrumbs and role-filtered navigation; add route/view transitions of 140–180ms.
Tables keep sticky headers and mobile-local horizontal scrolling. The overall page must not scroll horizontally.
Reuse current loading/error/empty states, strengthen retry actions and alert semantics where needed.
Use optimistic updates and undo only for reversible actions whose APIs support them. Publishing/freeze operations must not pretend to be undoable.
No new assistant/chat feature is proposed.

### Auth and sign-up boundary
Login already exists in components/workbench.tsx with /api/auth/login and demo gating.
No public self-registration endpoint was found. Sign-up visuals can support a truthful request-access/onboarding screen; a working registration service needs separate backend scope.
Keep actual demo disclosure and credentials gating; use a show/hide password control, labels, inline alerts and busy states.

### Change reach after approval
- app/page.tsx, app/layout.tsx, app/globals.css: landing entry, fonts and shared tokens.
- Existing workbench/login caller and new landing/auth components: routing, session checks and return-to-workbench behavior.
- components/ui.tsx and all workbench views: consistent controls, states and evidence typography.
- components/comparison.tsx, evidence-records.tsx, human-review.tsx: charts, filtering and detail inspection.
- lib/types.ts and lib/api.ts: reuse existing contracts; change only where a verified UI need requires it.
- New i18n dictionary: migrate user-facing strings, preserve backend facts and errors.
- public/media, public/brand: approved assets and posters.
- package.json/package-lock.json: GSAP, Lenis and one chart library only if used.
- Relevant frontend checks/fixtures: missing media, reduced motion, chart filtering and auth transitions.
- DESIGN.md becomes the approved system only after sign-off; existing product truth stays authoritative.

Proposed added dependencies after approval: gsap, lenis, recharts. No Motion library in addition to GSAP, no Three.js, no UI-kit migration.
Budget targets (gzip, to measure after build): GSAP + ScrollTrigger ≤50KB, Lenis ≤8KB, chart chunk ≤120KB and deferred off the initial landing route.

## 10. Quality gates and actual verification

| Check | Actually run in this phase | Result / evidence | Later check |
|---|---|---|---|
| Product/stack/auth/data audit | Yes | Existing Next.js app and model-evaluation contracts inspected; no public registration found | Regression through owner/reviewer views |
| Supplied media probe | Yes | All three are 8s, 720p, 24fps, with audio streams | Validate replacement clips and strip audio |
| Supplied media contact sheets | Yes | Three JPEG strips inspected | Full playback and loop seam |
| Six source references | Yes | Browser viewport captures inspected | Optional deeper motion comparison |
| Proposed text contrast | Yes | 22 opaque pairs, minimum 4.67:1 | Actual rendered text, focus and chart boundaries |
| 360/768/1280/1920px layout | No, proposal only | No frontend changes yet | Screenshots, overflow checks and form layouts |
| Missing video/frame | No | Hero (b) uses no frames | Block media requests; poster and copy must remain usable |
| Reduced motion | No | Specified static fallback | Emulate preference; verify no autoplay/pin/scrub |
| Keyboard-only | No | Specified focus, labels, chart/table alternatives | Complete navigation, auth, filters and drawer |
| Slow 3G | No | Poster-first media plan | Throttle and record actual LCP/transfer sizes |
| Console errors | No | Reference captures do not establish app health | Inspect all app routes, errors and media failures |
| Hero GIF and section screenshots | No | Build requires approval | Record after approved implementation |
| Typecheck/build/API regression | No | Documentation-only work | Run relevant checks after code changes |

LCP <2.5s, INP <200ms and CLS <0.1 are targets, not measured results.
Commit requested per phase: this workspace is not a Git repository (git status failed). Do not initialize one or claim a commit without addressing that separately.

## Implementation authorization

User instruction: "Show me DESIGN_DIRECTION.md and the media prompts first. Build only after I approve."
Satisfied: the user delivered replacement media and instructed us to view, edit, fix and build the frontend, then to continue the process. The phase-A verification table above is the historical proposal audit; actual implementation results are recorded in docs/FRONTEND_VERIFICATION.md.
