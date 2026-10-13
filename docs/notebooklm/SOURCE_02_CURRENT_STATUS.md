# TOPPER: implementation, verification and remaining acceptance

Status snapshot: 13 October 2026. Prefer this source and docs/FRONTEND_VERIFICATION.md for the latest frontend build/browser status. Earlier progress.md and PILOT_ACCEPTANCE.md entries describing Windows-blocked frontend checks are historical and were superseded by successful later checks. Their outstanding operational/scientific acceptance items remain relevant.

## Verified during the frontend work

- Production Next.js build passed, along with TypeScript and frontend logic checks.
- 45 real Chrome browser assertions passed: 33 main assertions and 12 supplementary assertions.
- Landing, sign-in, dashboard and team-access layout checks passed at 360, 768, 1280 and 1920 pixels without horizontal page overflow. Navigation and tables may scroll inside their own containers.
- Invalid sign-in shows an inline alert; password visibility works; synthetic-demo sign-in opens the authenticated workbench.
- Keyboard-only navigation can reach video pause and demo sign-in. Dashboard search, filters, drawer Escape/focus return and comparison-tab arrow navigation were checked.
- Actual reduced-motion emulation uses static media, readable story chapters and no sticky hero.
- Blocked videos preserve posters and actions. A separate fault test confirms chapter two still plays when chapter one fails.
- Successful landing and authenticated-dashboard checks showed zero console errors. No uncaught JavaScript errors occurred. Deliberate invalid authentication and blocked-video tests produced expected network errors.
- Four targeted backend regression tests passed during this frontend work. This count is not the size of the entire backend suite.
- One local production Chrome measurement observed LCP of 492 ms and CLS of approximately 0.018. A throttled-network approximation observed LCP of 2,880 ms with readable content. These are single lab observations, not promises about user devices or real-world performance.
- Seven silent eight-second MP4/WebM background pairs and JPG posters were prepared, along with 14 WebP brand assets. Originals were preserved.

## Existing broader implementation evidence

The project documentation records implementation of text/image evaluation, frozen human studies, evidence gates, report exports, worker recovery and operational tooling. It also records prior local CPU inference and PostgreSQL/Redis/Celery workflow checks. Those records are distinct from the latest frontend checks and must not be presented as fresh production certifications.

Synthetic tiny-model inference, synthetic judgments and sample benchmarks verify pipeline mechanics. They do not establish model quality, safety, scientific validity or suitability for a real application.

## Still required before production/scientific acceptance

- Deployment with HTTPS, secure sessions, private production credentials, appropriate workload sizing and operational acceptance.
- Live-service verification for the intended PostgreSQL/Redis environment and private S3 storage configuration.
- CUDA/device routing, memory and recovery acceptance on the target NVIDIA hardware.
- Real licensed benchmarks, suitable reference collections and independent human reviewers.
- Physical-phone and broader-browser testing, plus exhaustive assistive-technology and role-by-role review.
- Real-world field performance observations, including INP.

Some supplied video sources are 360p or 720p, limiting large-screen sharpness. Replacement prompts request native higher-resolution media without text or markings. Source specimen markings may remain in the supplied footage. No public deployment or Git commits were made during the frontend phase; this workspace was not a Git repository.

## Later publication update

A private GitHub repository and free Netlify frontend preview were subsequently created. The preview explicitly disables sign-in because no online Python backend is connected. The full backend rerun passed 25 tests with two service-dependent skips; 14 hosted-preview browser assertions passed. These counts are separate from the earlier 45 local application assertions. See docs/PUBLICATION.md for publication scope.

## What teammates should remember

The local product can demonstrate the full evidence workflow. The frontend work is finished. Production readiness and scientific acceptance are separate, incomplete steps. Public self-registration is not implemented; workspace owners provision accounts. Never describe the demo's scores as proof that a model is ready to release.
