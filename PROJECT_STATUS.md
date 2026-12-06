# Project status

**Current phase:** 1 (Foundation) - backend done, frontend not started.
**Last updated:** 6 December 2026

## Done
- FastAPI app, settings from environment (app refuses to start without JWT_SECRET)
- SQLAlchemy User model and Alembic migration 0001 (upgrade and downgrade verified on SQLite)
- Google ID-token login endpoint with server-side verifier, JWT sessions, profile update with consent, account deletion
- 12 automated tests passing (auth, token expiry and forgery, validation, user isolation, deletion)
- Dockerfile, docker-compose.yml, GitHub Actions CI file, .env.example

## UNVERIFIED (not proven to work)
- Live Google sign-in: only tested with a mocked verifier. Needs a real GOOGLE_CLIENT_ID.
- docker-compose startup: Docker is not available in the build environment.
- PostgreSQL: only SQLite was exercised.
- GitHub Actions CI: not run yet (repo not pushed).

## How to run
See README.md.

## Exact next step
Phase 2: resume intake (upload and parse PDF, DOCX, TXT; pasted text; owner-only storage; delete endpoint) with ownership and file-deletion tests.
