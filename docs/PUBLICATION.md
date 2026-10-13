# GitHub publication and hosted frontend preview

Prepared 13 October 2026 after the local frontend phase.

- Repository: https://github.com/loktrishal-05/topper-model-evaluation (private).
- Hosted frontend: https://topper-model-evaluation.netlify.app.
- Netlify deploy: `6ace646b4cd07f89551e3a14`.
- The existing Netlify account was verified as Free, with auto-top-up disabled. No paid plan or compute upgrade was enabled.

## Repository preparation

Included frontend/backend source, migration revisions, tests, optional inference requirements, deployment files, web media/fonts, individual cleaned icons, dependency tarballs, design documentation, team-video guides and selected frontend verification evidence.

Excluded local environments, installed dependencies, generated Next.js files, `.env` variants, databases, uploads, model caches, backups, Netlify/tool state, test caches/logs, duplicate NotebookLM exports and intermediate media contact sheets. Local private data was preserved rather than deleted. Required converted media and icon sources remain available in the repository.

README now contains product capabilities, a workflow flowchart, system architecture, a sequence diagram, conceptual evidence relationships, screenshots, setup, configuration, deployment scope and acceptance limits. Detailed operational instructions are preserved in OPERATIONS.md. GitHub Actions checks frontend installation/builds/logic and backend tests.

The frontend Dockerfile now includes vendored dependencies and public assets. The lockfile was regenerated to include the previously missing cross-platform Sharp entries. Generated `next-env.d.ts` is recreated by Next.js rather than published with a machine-specific generated-route reference.

## Checks actually run

| Check | Result |
|---|---|
| Fresh `npm ci` in an isolated directory | Passed; no reuse of the application node_modules directory |
| Linux SWC/Sharp lock entries and portable dependency paths | Verified |
| TypeScript and frontend logic | Passed |
| Normal Next.js production build | Passed |
| Static frontend preview build | Passed |
| Full backend test rerun | 25 passed, 2 service-dependent skips; one third-party deprecation warning |
| Worker recovery fixture | Passed in isolation and in the full rerun; initial concurrent run timed out; recovery fixture now has a bounded 60-second deadline and retains its process-kill/checkpoint/integrity assertions |
| Hosted Chrome preview | 14 passed; routes return 200, posters load, preview auth cannot submit, no API requests, no console or uncaught errors |
| Staged-file credential-pattern scan | No detected private keys, common service-token patterns, credential-bearing HTTP URLs or excluded private/runtime files |
| README local links | Verified |

The earlier 45 local application browser assertions remain documented in FRONTEND_VERIFICATION.md. They are distinct from the 14 hosted-preview checks. The latest hosted results are in design-review/final/hosted-results.json. GitHub CI is independently reported by the README badge and workflow runs.

## Hosting scope and next step

This is a frontend preview, not a deployed evaluation backend. `/sign-in` and `/workbench` explicitly disclose that scope, disable credential submission and avoid backend requests. The interactive landing preview and auth/access visuals are available online. The complete dashboard and evaluation workflow remain available in the full local application.

Working online authentication and evaluations require a separately hosted FastAPI service, durable database/private artifact storage, HTTPS configuration and private production credentials. No authenticated Render deployment or existing HTTPS backend was available during publication. Hugging Face was signed in on a non-Pro account; current official documentation requires a paid subscription to create Docker compute Spaces, so that route was not used for a free deployment.

For a backend-connected Netlify deployment, use the normal `npm run build` with the HTTPS `API_URL`, the Next.js adapter, and the exact backend `FRONTEND_ORIGIN`. Disable demo mode and use a separate production database. Do not upload `.env`, databases, artifacts or local demo credentials. The static preview's `netlify.toml` must be replaced with backend-connected build settings when that backend is ready.

Provider references checked during publication:

- https://docs.netlify.com/build/frameworks/framework-setup-guides/nextjs/overview/
- https://www.netlify.com/knowledge-base/how-to-deploy-nextjs-astro-nuxt-or-sveltekit-to-netlify/
- https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/credit-based-pricing-plans/
- https://huggingface.co/docs/hub/spaces-overview
- https://render.com/docs/free

Production infrastructure acceptance, full Docker image execution, target CUDA, physical devices and independent real-benchmark acceptance are not certified by this publication.
