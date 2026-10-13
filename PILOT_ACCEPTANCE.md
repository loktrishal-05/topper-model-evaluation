# TOPPER production-pilot acceptance

Last reviewed: 2026-10-13. Pilot implementation is delivered; operational and scientific acceptance is incomplete. Synthetic judgments and benchmarks verify mechanics, not model quality.

| Requirement | Evidence / remaining acceptance |
|---|---|
| Authentication, projects and lifecycle | Implemented; fresh permission/governance tests pass |
| Immutable inputs and reports | Implemented; fresh integrity, migration and workflow tests pass |
| Distributed delivery and recovery | Implemented; existing execution-7d729fb2b4 real-service evidence; repeat blocked by Docker permissions |
| CPU/GPU routing | Implemented; existing CPU inference evidence; CUDA hardware acceptance outstanding |
| BLEU/ROUGE and paired analysis | Implemented; fresh backend tests pass; real benchmark acceptance outstanding |
| BERTScore and local text/image generation | Implemented; fresh offline ml-7b0aff6e70 CPU inference/export check passed; downloading new checkpoints remains restricted |
| Image manifests, CLIP/FID/IS and caches | Implemented; fresh offline synthetic inference/replay passed; real reference collections outstanding |
| Frozen studies, corrections and adjudication | Implemented with UI; fresh governance tests pass; independent human pilot outstanding |
| Evidence gates and exceptions | Implemented; fresh bypass and snapshot tests pass |
| HTML/PDF/JSON | Implemented; fresh ML HTML/PDF/JSON export and integrity checks passed; browser/PDF visual inspection outstanding |
| Artifacts and restore | Local integrity/backup tests pass; live S3 acceptance outstanding |
| PostgreSQL/Compose | Existing deployment-85b74f7358 workflow evidence; repeat blocked by Docker access |
| Python and TypeScript | Fresh retry: 25 passed, 2 service-dependent skips; TypeScript passed |
| Production build/browser | Later normal/static builds and 45 local application browser checks passed; Netlify frontend preview passed 14 checks. Earlier restricted retry is superseded. See docs/PUBLICATION.md |
| Public deployment | HTTPS, secure cookies, private credentials, workload sizing and operational acceptance outstanding |

Evidence directories are private local artifacts. Prior successful runs are distinguished from the current retry. No report or synthetic judgment is changed to certify release quality. See progress.md and README.md for details.
