# Project status

**Current phase:** 4 (Match engine and roles) - backend done. Phases 1-3 also done. Frontend not started.
**Last updated:** 7 December 2026

## Done
- Phase 1: FastAPI app, settings from environment, User model, Google ID-token login, JWT sessions, profile and consent, account deletion, Alembic 0001, Docker files, CI file.
- Phase 2: resume upload (PDF, DOCX, TXT) and paste, text extraction, consent first, private storage, list/get/delete, Alembic 0002.
- Phase 3: skill taxonomy (160 skills), classical NLP extractor, profile skills API (suggest, confirm, reject, manual add, search), evaluation script, Alembic 0003.
- Phase 4: 6 role templates, deterministic match engine, job-description parser, explanations built only from the score breakdown, match API, Alembic 0004.
  - Score = 100 x sum(weight x credit) / sum(weight). Required weight 3, preferred 1. Credit: verified 1.0, project-backed 0.8, listed 0.6, missing 0. Exact fractions, rounded half-up, `formula_version` stored with every result.
  - Only CONFIRMED skills count. Suggested skills do not, and are reported as `unconfirmed` so the user knows what to confirm.
  - Job descriptions: required/preferred from headings and cue words ("must have", "nice to have", "is a plus"); About Us / Benefits sections ignored; ambiguous words need a skills context.
  - A saved match is an immutable snapshot; later profile changes do not alter it.
  - Roles are labelled `is_template` with a note that they are not live job listings.
- 95 automated tests passing. Six deliberate code breaks (rounding, counting suggested skills, ignoring About/Benefits sections, changing the credit value, letting users read others' matches, required-vs-preferred rule) each made a test fail.
- Two scores were worked out by hand and match the code (23 and 18). A live run on a real SQLite database with migrations 0001-0004 (up, down, up) gave 31 for a sample profile, which also matches a hand calculation (7.4 of 24 points).

## Extraction quality
Synthetic set only (60 generated resumes, docs/eval_baseline.json): precision 1.00, recall 1.00. NOT real-world accuracy (see HUMAN_TASKS.md).

## Known limits
- Role templates are the AI's best guess of typical requirements, not taken from real postings. They need your review.
- Job-description parsing relies on headings and cue words; unusual layouts may mislabel required vs preferred.
- Skills not in the taxonomy are invisible to matching.
- Phase 3 limits still apply (short-word typos, ambiguous words outside skills sections, skills described but not named).
- No free-tier limit on matches yet (planned for Phase 9).
- Verification (Phase 6) will add the "verified" evidence level; until then scores top out at 80 unless skills are project-backed everywhere (max credit 0.8).

## UNVERIFIED (not proven to work)
- Live Google sign-in (mocked verifier only), docker-compose, PostgreSQL, GitHub Actions run.
- Real resumes and real job posts: only generated text and one sample job post were tested.
- Taxonomy and role templates: not yet reviewed by the owner.

## How to run
See README.md. No new dependencies. Run `alembic upgrade head` then `pytest -q` (expect 95 passed).

## Exact next step
Owner reviews role templates (backend/app/data/roles.txt) and tries 3 real job posts. Then Phase 5: gap analysis and roadmap (ranked gaps already come from the match result; add the curated resource library, roadmap steps and step status).
