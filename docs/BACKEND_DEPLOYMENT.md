# Backend-connected deployment

Render CLI authorization succeeded. The free Python-service blueprint passed Render semantic validation. A dedicated TOPPER PostgreSQL database was provisioned through the existing Netlify Free account and a real TLS connection was verified. The account has a hard credit limit with auto top-up disabled; no paid plan was enabled.

## Hosting layout

- Netlify: the existing frontend, with the Next.js adapter and same-origin API proxy after cutover.
- Render: a free Python 3.11 service running FastAPI and the local CPU evaluator.
- Netlify PostgreSQL: persistent accounts, experiment evidence, reports and bounded private artifact objects.

The `database` artifact backend stores validated, checksum-protected objects in `artifact_objects` using additive migration `0007_artifact_objects`. It preserves the 8 MB limit, private owner/project authorization, account-bound download tickets, and rejection of overwrites. Application restarts do not depend on files on the temporary Render disk. Existing local and S3 backends remain available.

For this small deployment, database artifacts avoid another storage account. For large image collections or sustained artifact traffic, select private S3 storage and migrate the objects explicitly. PostgreSQL backups now include database-stored objects; the local SQLite artifact bundle continues to support local filesystem objects only. Do not change storage backends without migrating existing artifacts.

## Private configuration

Runtime database credentials, the random initial owner password and artifact-signing key are stored only in ignored `.cache/hosted/` files and supplied privately to the hosting service. No credentials are printed, committed, included in frontend variables or copied into team-video sources. The local CLI token remains in Render's user configuration, outside the repository.

`python -m backend.deploy` validates non-demo mode, secure cookies, exact HTTPS origin, persistent PostgreSQL/TLS, database or private S3 artifacts, private bootstrap/signing values and valid ports. The free profile uses local CPU execution with optional heavyweight ML disabled. Imported-output BLEU/ROUGE evaluation and human evidence remain supported; unavailable required metrics cannot pass release gates.

The declarative `render.yaml` prompts for the database URL and owner email and generates secrets when used as a Blueprint. CLI deployment supplies the equivalent private configuration. It creates only a free web service, with no paid disk or expiring Render Postgres instance.

## Cutover

1. Confirm `/api/ready` returns 200 with the current schema and private storage ready.
2. Set the Netlify build `API_URL` to the HTTPS Render backend origin.
3. Use `netlify.full.toml` with the preview flag disabled and the Next.js adapter enabled.
4. Test a draft: owner sign-in/cookies, workspace, an explicitly labeled synthetic verification benchmark, evaluation, artifact upload/download and report export.
5. Promote only the verified backend-connected build. Keep the current static preview online until then.

No online-completion claim is made until the actual hosted workflow passes. No existing local database, private artifacts or demo accounts are uploaded.

## Checks

The initial deployment guards passed 16 tests. The added database artifact checks verify persistence across reconnects, content validation, overwrite/path rejection, cleanup, signed downloads and reviewer restrictions. Migration and targeted storage/deployment tests passed. The complete backend suite and real hosted acceptance are reported after each subsequent run; these local assertions alone do not certify deployment.

## Free-plan limits

Render can sleep after inactivity. Netlify database compute, bandwidth and hosting share the account's free credit budget; quota exhaustion can pause the site. Continuous use is not an unlimited free hosting commitment. Model weights and GPU inference are not deployed on the free service. Real licensed benchmarks, target hardware and independent review remain separate scientific acceptance work.

Provider references checked 13 October 2026:

- https://render.com/docs/free
- https://render.com/docs/blueprint-spec
- https://render.com/docs/your-first-deploy
- https://docs.netlify.com/build/data-and-storage/netlify-database/api/
- https://docs.netlify.com/build/data-and-storage/netlify-database/billing-and-usage/
- https://docs.netlify.com/build/frameworks/framework-setup-guides/nextjs/overview/
