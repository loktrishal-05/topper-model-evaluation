# TOPPER frontend verification

Completed 13 October 2026. Preview: http://localhost:3011. Open **Sign in ? Explore the synthetic demo** to view the dashboard. The local FastAPI service runs on port 8001.

The delivered frontend includes a light, mineral/teal design system; three scroll-linked video chapters; a live HTML product preview; statement and workflow animation; poster-first, crossfading sign-in/access backgrounds; and an authenticated dashboard with linked filters, real stored metrics, slice comparisons, a workflow board, creation timeline, and an evidence drawer. The synthetic demonstration is visibly labeled. Existing experiment, review, governance, and reporting behavior remains connected to the backend.

## Tests actually run

| Check | Result | Evidence |
|---|---|---|
| Production build and TypeScript | PASS | `npm run build` and `npm run typecheck`; landing first-load JS 178 kB, workbench/sign-in 190 kB, sign-up 125 kB, as reported by Next.js |
| Frontend logic | PASS | `npm run test:frontend`: filters, execution/verdict separation, measured comparisons, missing/nonfinite values, and client directives |
| Backend regressions | PASS: 4 tests | `.venv\Scripts\python.exe -m pytest backend/tests/test_api.py backend/tests/test_governance.py -q`; one existing Starlette/AnyIO deprecation warning |
| Real Chrome browser checks | PASS: 45 assertions | [Main results](design-review/final/results.json), [supplementary results](design-review/final/access-results.json); scripts in `scripts/verify_frontend*.cjs` |
| Responsive layout | PASS at 360, 768, 1280, 1920 px | Landing, sign-in, authenticated dashboard, and team access have no horizontal page overflow; mobile navigation/tables scroll within their own containers |
| Auth and errors | PASS | Invalid credentials produce an inline alert; show/hide password works; demo login redirects to `/workbench`; [error-state screenshot](design-review/final/signin-1280.png) |
| Dashboard interactions | PASS | Execution filter, ROUGE-L/safety selection, chart table, workflow board, evidence drawer focus/Escape return, search shortcut, arrow-key comparison tabs |
| Keyboard-only auth | PASS | Actual Tab/Space pauses video; Tab/Enter activates demo sign-in; successful authenticated reload |
| Reduced motion | PASS | Actual browser preference: no video elements; three story beats readable in order; hero unpinned; [screenshot](design-review/final/reduced-motion.png) |
| Missing video | PASS | Aborted MP4/WebM requests retain a loaded poster and usable CTA; an additional test confirms chapter 2 still plays when only chapter 1 fails; [screenshot](design-review/final/missing-video.png). This implementation uses video chapters, so frame-sequence tests do not apply |
| Desktop performance | LCP 492 ms; CLS 0.018 | One local production Chrome run at 1280?900. This is a lab measurement, not field data or an INP measurement |
| Slow network | Readable; observed LCP 2,880 ms | CDP approximation: 400 ms latency, 50 KiB/s throughput, cache disabled. [Screenshot](design-review/final/slow-3g.png); loading/measurement is sampled, not a complete transfer benchmark |
| Console/runtime | PASS for successful landing and authenticated dashboard | Zero console errors in supplementary successful-flow checks; zero uncaught JavaScript errors throughout. Fault tests intentionally log 401 responses and blocked-media failures. The missing favicon was fixed; the final production build and both browser suites were rerun |
| Design token contrast | PASS for 22 documented opaque text pairs | Minimum 4.67:1 in [design direction](../DESIGN_DIRECTION.md). This is not a full screen-reader or rendered-state accessibility certification |
| Media preparation | PASS | Seven 8-second silent MP4/WebM pairs and seven JPG posters; 14 WebP brand assets; [source/output manifest](frontend-media-manifest.json). Original downloads preserved |
| Visual inspection and recording | Completed | Desktop/mobile landing, sign-in and dashboard screenshots inspected; mobile nav overflow and auth control overlay fixed. [Scroll GIF](design-review/final/hero-scroll.gif), [WebM](design-review/final/hero-scroll.webm) |

## Finished screenshots

- Landing: [360 px](design-review/final/landing-360.png), [768 px](design-review/final/landing-768.png), [1280 px](design-review/final/landing-1280.png), [1920 px](design-review/final/landing-1920.png).
- Dashboard: [mobile](design-review/final/dashboard-360.png), [desktop](design-review/final/dashboard-1280.png).
- Auth: [clean sign-in](design-review/final/signin-clean-1280.png), [mobile error state](design-review/final/signin-360.png), [team access](design-review/final/signup-1280.png).
- Sections: [statement](design-review/final/section-statement.png), [product preview](design-review/final/section-dashboard-reveal.png), [workflow](design-review/final/section-landing-flow.png), [features](design-review/final/section-landing-features.png), [closing](design-review/final/section-landing-closing.png).

## Suggested manual checks ? not run

| Check | Reason / remaining scope |
|---|---|
| Physical phones, Safari/Firefox, touch and battery behavior | Automated verification used desktop Chrome with viewport changes, not physical hardware or every browser |
| Full screen-reader review and every legacy workspace form | The delivered flows have targeted keyboard checks; exhaustive assistive-technology and role-by-role audits were not performed |
| Field performance and production deployment | Local measurements do not establish real-user INP, geographically remote loading or deployed service reliability |
| Native 1080p replacement footage | Some supplied auth clips are 360p and landing sources are 720p. No upscaling was used. Faint specimen markings remain in supplied footage; replacement prompts request no text, numbers, faces or watermark. Inspect the full source animation before public brand approval |

## Delivery constraints

Sign-up is an honest team-access page because this backend provisions users through workspace owners; it does not expose public registration. English copy is centralized, and a language picker was not added without translated languages. Workflow states are backend-controlled, so the board offers inspection actions rather than invented drag-to-change behavior. Charts use measured stored results; no fabricated growth series, schedules, or vanity counters were introduced.

The two extra Gemini clips are included in `signin-2` and `signup-2`. Dark footage, the faces clip, the duplicate WhatsApp clip, and superseded cumulative story versions were excluded from the light UI. Corner generator marks were cropped; six checkerboard-backed icons were cleaned into transparent source PNGs. The chosen hero is pinned video chapters, so canvas/frame extraction is unnecessary. Reference techniques are recorded in the design direction; no Figma source file was supplied.

The original frontend phase was verified locally. Subsequent repository publication and hosted deployment are documented in [backend deployment](BACKEND_DEPLOYMENT.md). The production browser run passed 18 assertions; [hosted results](design-review/final/hosted-app-results.json) distinguish the expected logged-out session probe from the error-free successful authentication/dashboard flow. The phase documents are [DESIGN_DIRECTION.md](../DESIGN_DIRECTION.md), [media prompts](GENERATION_PROMPTS.md), and [DESIGN.md](../DESIGN.md).
