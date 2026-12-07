# Project status

**Current phase:** 3 (Skill intelligence) - backend done. Phases 1 and 2 also done. Frontend not started.
**Last updated:** 6 December 2026

## Done
- Phase 1: FastAPI app, settings from environment, User model, Google ID-token login, JWT sessions, profile and consent, account deletion, Alembic 0001, Docker files, CI file.
- Phase 2: resume upload (PDF, DOCX, TXT) and paste, text extraction, consent first, private storage, list/get/delete, Alembic 0002.
- Phase 3: skill taxonomy (160 skills, aliases, ambiguous-word rules), classical NLP extractor (section detection, alias matching, typo matching, evidence level, confidence), skills and profile_skills tables (Alembic 0003), API: analyze a resume, list/confirm/reject skills, add a skill by hand, skill search.
- User choices are protected: confirmed stays confirmed, rejected is never resurrected, evidence can rise but never fall, no duplicates on re-analysis.
- 64 automated tests passing (includes 16 extractor tests, 15 skills API tests, 1 evaluation guard, 3 documented known-limitation tests).
- Deliberate code breaks (overwriting user choices, ambiguous words counted outside skills sections) made tests fail, so those tests do detect the faults.
- End-to-end run on a real SQLite file (migrations 0001-0003 up, down, up) with a real PDF resume through a live server: 19 skills found, correct evidence levels, no false hits on "R&D".

## Extraction quality (synthetic set: 60 generated resumes, baseline in docs/eval_baseline.json)
Precision 1.00, recall 1.00, evidence accuracy 1.00.
**These numbers are NOT real-world accuracy.** The test resumes were generated from the same skill list the extractor uses. They only guard against regressions. Real accuracy needs real, anonymized, hand-labeled resumes (see HUMAN_TASKS.md).

## Known limits (each has a test that documents it)
- Typos in short (6-letter) words such as "Pyhton" are not matched (precision over recall).
- Ambiguous skills (Excel, R, Go, C, Swift, Express, Spring) count only inside a skills section, so "dashboard in Excel" in a project is missed.
- A skill described but never named (for example REST described as "backend services over HTTP") is missed.
- Resumes with no headings get "listed" evidence only (conservative).
- Embedding similarity is NOT built (see DECISIONS.md).
- Scanned or image-only resumes are rejected (no OCR).

## UNVERIFIED (not proven to work)
- Live Google sign-in (mocked verifier only), docker-compose, PostgreSQL, GitHub Actions run.
- Real-world resumes: only generated resumes and one generated PDF were tested.
- rapidfuzz install on Python 3.13 (tested here on 3.12).
- Taxonomy quality: written by the AI, not yet reviewed by the owner.

## How to run
See README.md. New dependency: rapidfuzz. Run `pip install -r requirements-dev.txt`, `alembic upgrade head`, `pytest -q`. Evaluation: `python -m app.eval.evaluate`.

## Exact next step
Owner reviews the taxonomy (app/data/skills_taxonomy.txt) and sends 10 or more anonymized real resumes for a hand-labeled test set. Then Phase 4: role templates and the deterministic match engine (see scoring-engine rules in the brief, Section 7).
