# Project status

**Current phase:** 2 (Resume intake) - backend done. Phase 1 backend also done. Frontend not started.
**Last updated:** 6 December 2026

## Done
- Phase 1: FastAPI app, settings from environment, User model, Google ID-token login, JWT sessions, profile and consent, account deletion, Alembic 0001, Docker files, CI file.
- Phase 2: resume upload (PDF, DOCX, TXT) and pasted text; text extraction with pypdf and python-docx; consent required before any resume action; private storage under uploads/<user_id>/ with generated file names; list, get and delete endpoints; account deletion now removes all resumes and files; Alembic 0002.
- Safety checks: extension allow-list plus content check (magic bytes), 5 MB size limit, 15-page PDF limit, DOCX zip-bomb guard, password-protected and image-only files rejected with clear messages, 10 resumes per user, other users' resumes return 404.
- 30 automated tests passing. Three deliberate code breaks (consent check, file deletion, zip-bomb guard) each made a test fail, so those tests do detect the faults.
- End-to-end run on a real SQLite file with migrations 0001 and 0002 (up, down, up) and a real uvicorn server: upload, list, delete, and file removed from disk.

## UNVERIFIED (not proven to work)
- Live Google sign-in: only tested with a mocked verifier. Needs a real GOOGLE_CLIENT_ID.
- docker-compose startup and PostgreSQL: Docker is not available where this was built.
- GitHub Actions CI: confirm the run is green on GitHub.
- Real-world PDFs: tested with generated PDFs only. Try your own resume PDF and a few from friends (two-column layouts and tables may extract in odd order).
- Scanned or image-only resumes are rejected (OCR is not built).
- Uploaded files are stored on local disk. A hosted server needs persistent storage or object storage (decide in Phase 9).
- SQLite drops timezone info on timestamps (cosmetic); PostgreSQL keeps it.

## How to run
See README.md. New dependencies: python-multipart, pypdf, python-docx (dev: reportlab). Run `pip install -r requirements-dev.txt` again, then `alembic upgrade head`.

## Exact next step
Phase 3: skill intelligence with classical NLP (taxonomy and aliases, matching pipeline, evidence detection, confidence, user confirm or reject, evaluation set). Before starting, review the taxonomy approach with the owner. Check spaCy and embedding packages install on the owner's Python version.
