# Verification record / 验证记录

## Claims kept separate

1. **User acceptance:** the project owner previously confirmed 15/15 local acceptance checks. The itemised checklist and dated evidence were not present in the audited source, so this is recorded as a user-confirmed result, not an independently reproduced result.
2. **Source test report:** `TEST_REPORT.txt` records a 2026-12-01 verification where Docker was unavailable and no live-bank or public-network test was performed.
3. **Release-candidate audit (2026-12-02):** Python compilation succeeded; `test_regression_v30.py` passed 7/7 after secrets/runtime artefacts were excluded; `test_regression_v26.py --offline` passed its reported checks; Compose configuration validated using `.env.example`. Docker containers and live-bank collection were not started during this audit.
4. **Public-release preparation (2026-12-03):** removed the dependency with undeclared licence metadata; rebuilt the Docker image from the public candidate; started the web container with an empty data volume and no allowed sources; verified its health endpoint; generated privacy-safe desktop and mobile screenshots; reran V3 and V2.6 offline checks. No live-bank collection was performed.

## Honest product labels

- Local Docker deployment: supported by project configuration and user-reported local acceptance; not rerun during this release audit.
- Public deployment: not implemented or claimed.
- AI-assisted development: yes.
- LLM/Agent functionality: no.
- Real-bank data authorisation: no documentary evidence found; all sources default to disabled.
