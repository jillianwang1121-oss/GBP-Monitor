# Private GitHub release checklist

- [x] Release candidate created outside the original project.
- [x] `.env`, `.env.bak`, databases, caches, backups, virtual environments, debug HTML/screenshots, certificates, and personal runtime data excluded.
- [x] Source compiles and offline regression checks pass in the release candidate.
- [x] README states local Docker, AI-assisted development, no LLM Agent, and no public deployment.
- [x] Data-source authorisation is not claimed; source allow-list is empty by default.
- [x] Reviewed the Git diff before each release commit.
- [x] Removed the dependency whose published metadata did not declare a licence.
- [x] Intentionally retained all rights; no open-source licence is granted.
- [x] Published the 15/15 result only as user-confirmed; itemised evidence is explicitly unavailable.
- [x] User explicitly approved uploading to the existing **private** repository.
- [x] Ran a final secret scan immediately before the private push.
- [x] Kept repository private throughout the separate public-release review.
- [x] Built and health-checked the final Docker candidate with all sources disabled.
- [x] Added desktop and mobile screenshots made from an empty local data volume.
- [ ] Change repository visibility to Public only after final action-time confirmation.
