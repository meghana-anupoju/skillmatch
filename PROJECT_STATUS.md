# Project status

**Current phase:** 5 (Gap analysis and roadmap) - backend done. Phases 1-4 also done. Frontend not started.
**Last updated:** 7 December 2026

## Done
- Phase 1: FastAPI app, settings from environment, Google ID-token login, JWT sessions, profile and consent, account deletion, Alembic 0001, Docker files, CI file.
- Phase 2: resume upload (PDF, DOCX, TXT) and paste, text extraction, consent first, private storage, list/get/delete, Alembic 0002.
- Phase 3: skill taxonomy (160 skills), classical NLP extractor, profile skills API, evaluation script, Alembic 0003.
- Phase 4: 6 role templates, deterministic match score, job-description matching, template explanations, match history (immutable snapshots), Alembic 0004.
- Phase 5: study roadmap for a match, Alembic 0005.
  - Plan covers the top 3 gaps by priority. Missing skills get a learning step then a mini-project; skills the user already lists get a project only; skills already project-backed are reported as `verify_only` (need verification, Phase 6).
  - Weeks = cumulative hours divided by the user's hours per week (1-40, default 6), rounded up.
  - Per skill: estimated gain if the skill becomes project-backed and if it becomes verified (computed with the real scoring engine).
  - Finishing a step does NOT change the score (a test proves it). The score rises only when the skill is backed by a project in the resume (add, re-analyze, confirm) or verified.
  - One roadmap per match; asking again returns the same plan. Steps are copies, so editing the library never changes a saved plan.
  - Skills without library entries are listed as `uncovered`; if all top gaps are uncovered the API says so (422) instead of inventing steps.
  - Library: 57 skills x (1 learning resource + 1 mini-project) = 114 entries, covering every skill used by the 6 role templates. Mini-projects each have a checkable "Done when:" line.
  - Step progress (todo, in_progress, done) and a progress percentage.
- 116 automated tests passing. Seven deliberate code breaks in this phase (weeks rounding, learning step for listed skills, ownership check, duplicate plans, link-checker fallback, project-backed handling, progress saving) each made a test fail.
- Live run on a real SQLite database with migrations 0001-0005 (up, down, up): sample profile scored 20 for Data Analyst, plan of 42 hours over 6 weeks at 8 hours a week, and the score stayed 20 after finishing a step.

## Extraction quality
Synthetic set only (60 generated resumes): precision 1.00, recall 1.00. NOT real-world accuracy.

## Known limits
- **Every learning resource is UNREVIEWED.** Links were written from memory and have NOT been checked, and course quality is not judged. Run `python -m app.eval.check_links` on your own computer (needs internet) and review each entry. The API shows `reviewed: false` until you add a 7th column `yes` to a line in data/resources.txt.
- One learning resource and one project per skill (the first of each kind is used). No alternatives yet.
- Only the 57 role skills have resources; other skills show as `uncovered`.
- Hour estimates are rough guesses.
- Role templates, taxonomy and job-description parsing limits from earlier phases still apply.
- Until Phase 6 (verification) exists, no skill can reach "verified", so the "verified" gains are shown but cannot be reached yet.
- No free-tier limit on matches or roadmaps yet (planned for Phase 9).

## UNVERIFIED (not proven to work)
- Live Google sign-in (mocked verifier only), docker-compose, PostgreSQL, GitHub Actions run.
- Real resumes, real job posts, and the web links in the resource library.
- Taxonomy, role templates and resource library: not yet reviewed by the owner.

## How to run
See README.md. No new dependencies. `alembic upgrade head`, then `pytest -q` (expect 116 passed). Link check: `python -m app.eval.check_links`.

## Exact next step
Owner runs the link checker and reviews the resource library. Then Phase 6: verification (question banks for Python, SQL, JavaScript, basic ML; attempts with random draw and time limits; code grading; badges that feed the score). Every question must be reviewed by the owner before it is marked reviewed.
