# Security policy

## Never commit

`.env`, passwords, API keys, tokens, cookies, certificates, private keys, SQLite databases, caches, backups, captured bank pages, screenshots, browser profiles, virtual environments, logs, or personal information.

## Local configuration

Copy `.env.example` to `.env`, use a unique password, bind to `127.0.0.1`, and leave the source allow-list empty until permission has been confirmed. The included password gate is suitable for a personal local demonstration, not enterprise identity and access management.

## Reporting

Do not include live credentials or private data in an issue. If this repository becomes public, configure a private security-reporting channel in GitHub before inviting external reports.
