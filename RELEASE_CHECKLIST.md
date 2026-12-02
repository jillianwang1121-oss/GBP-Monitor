# Private GitHub release checklist

- [x] Release candidate created outside the original project.
- [x] `.env`, `.env.bak`, databases, caches, backups, virtual environments, debug HTML/screenshots, certificates, and personal runtime data excluded.
- [x] Source compiles and offline regression checks pass in the release candidate.
- [x] README states local Docker, AI-assisted development, no LLM Agent, and no public deployment.
- [x] Data-source authorisation is not claimed; source allow-list is empty by default.
- [ ] Manually review the Git diff before the first commit.
- [ ] Resolve `streamlit-option-menu` licensing or replace/remove it.
- [ ] Choose the project source-code licence, or intentionally keep all rights reserved.
- [ ] Confirm the itemised 15-point acceptance evidence if it will be published.
- [ ] User explicitly approves uploading to the existing **private** repository.
- [ ] Run a final secret scan immediately before push.
- [ ] Keep repository private until a separate public-release review is complete.
