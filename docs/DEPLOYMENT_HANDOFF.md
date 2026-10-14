# Deployment handoff history

Saved 14 October 2026, Asia/Kolkata, when the owner requested a pause. The owner subsequently resumed deployment. The corrected runtime draft was verified and promoted; production Chrome passed 18 assertions. Current results are in [backend deployment](BACKEND_DEPLOYMENT.md). The notes below preserve the checkpoint and do not describe current blockers.

## Completed

- Private source repository: https://github.com/loktrishal-05/topper-model-evaluation
- Pushed commit: `d0d13e8d160f8f618eaaee398fd365bd0ccf6104`.
- GitHub CI run `38445535086` passed.
- Render free backend `srv-db77bhl9fdbs73d61f60` is live at https://topper-api.onrender.com.
- Successful deploy: `dep-db77hft9fdbs739s6eqg`.
- `/api/ready` returned HTTP 200 and schema `0007_artifact_objects`.
- Initial read-only connection was replaced using the supported Netlify `getSiteDatabase` API parameter `role=netlifydb_owner`. A temporary-table write probe passed before updating Render.
- Hosted workflow passed: authentication, project isolation, corpus evaluation, blinded immutable synthetic review, reviewer restrictions, private artifact download, report integrity and HTML/PDF/JSON export.
- Synthetic verification evidence is in ignored `data/verification/hosted-render-20261014/`.
- Latest frontend unit checks and TypeScript checks passed.

## Public site and drafts

The public site https://topper-model-evaluation.netlify.app still serves the static frontend preview. It has not been promoted to the backend-connected build.

The first full draft `6ace79642269e94eecd46857` returned 404: automatic adapter detection did not enable the Next.js runtime. Explicit `@netlify/plugin-nextjs` installation and plugin configuration were added.

The corrected draft finished uploading just as work was paused:

https://6ace7a0c01a7a3c7a8a76f37--topper-model-evaluation.netlify.app

Deploy ID: `6ace7a0c01a7a3c7a8a76f37`. Its runtime, routing and authentication have not yet been verified. There are no outstanding local draft-build sessions.

## Resume steps

1. Check corrected draft landing, auth assets and `/api/ready`. Check explicit runtime adapter functions were deployed.
2. Test the draft's API proxy using the configured production Origin and private owner credentials. Browser writes from a draft origin should be rejected by the exact-origin policy; do not weaken the policy to bypass this.
3. After draft routing checks pass, promote the existing validated build without another build, then run `scripts/verify_hosted_app.cjs` against the production URL. Roll back to the static preview if production authentication fails.
4. Set `NODE_PATH` to the installed Playwright CLI's `node_modules` when running the browser script. It reads owner credentials from the ignored private JSON file and does not print them.
5. Update README and backend deployment documentation with actual hosted results, free-plan limitations and screenshot links. Audit staged files for private data, commit/push the remaining source/configuration changes and check CI.

## Local changes and private configuration

Uncommitted changes include `netlify.toml`, `netlify.full.toml`, `netlify.preview.toml`, package manifests, this handoff and `scripts/verify_hosted_app.cjs`.

`netlify.toml` now selects the normal Next.js build and explicit adapter. `netlify.preview.toml` preserves the static deployment configuration. Netlify API_URL was set to the public backend in builds/functions scope.

Secrets remain only in ignored `.cache/hosted/` and provider configuration. The owner login is in `.cache/hosted/owner-login.txt`; never print or commit it. The current private environment is in `.cache/hosted/backend-environment.json` and `backend.env`. Netlify/Render CLI authentication remains on this computer. Database credential responses and deploy logs are ignored too.

The package audit reported existing Next.js/PostCSS advisories (one moderate and one high); no forced major upgrade was performed during deployment. Record and address these separately after determining the compatible patch/override.

The free backend can sleep and take time to wake. Database compute and frontend usage share Netlify's capped free credit budget; automatic paid top-up remains disabled. No existing local user database or private artifact collection was uploaded.
