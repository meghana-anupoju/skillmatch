# Project status

**Current phase:** 6 (Verification) - backend done. Phases 1-5 also done. Frontend not started.
**Last updated:** 8 December 2026

## Done
- Phase 1: FastAPI app, settings from environment, Google ID-token login, JWT sessions, profile and consent, account deletion, Alembic 0001, Docker files, CI file.
- Phase 2: resume upload (PDF, DOCX, TXT) and paste, text extraction, consent first, private storage, Alembic 0002.
- Phase 3: skill taxonomy (160 skills), classical NLP extractor, profile skills API, evaluation script, Alembic 0003.
- Phase 4: 6 role templates, deterministic match score, job-description matching, explanations, match history, Alembic 0004.
- Phase 5: study roadmap per match, 114-entry resource library (links checked by the owner: 56 of 56 open), step progress, Alembic 0005.
- Phase 6: skill verification, Alembic 0006.
  - 120 questions: 30 each for Python, SQL, JavaScript and Machine Learning, in plain-text files (data/questions_*.txt).
  - **98 answer keys are machine-checked**: the tests run every Python snippet, every SQL query (on a throwaway SQLite database) and every JavaScript snippet (with Node.js) and compare the real output with the marked answer. This includes 8 numeric ML questions. No wrong key exists today, and a test proves a wrong key would be caught.
  - **22 conceptual Machine Learning questions cannot be machine-checked.** They need careful human review.
  - Attempt: 5 random questions from the pool, options shuffled per attempt, 10 minutes (+20 seconds grace), pass mark 4 of 5.
  - The answer key stays on the server. Before submission the student receives only the question text, code and options.
  - Starting again while an attempt is open returns the same attempt, so questions cannot be re-rolled.
  - After a fail or an expired attempt: 24-hour cooldown per skill (HTTP 429 with Retry-After).
  - Passing sets the skill to confirmed + verified (credit 1.0 in the score), even if it was rejected before. Re-analysing a resume never downgrades it. A verified skill cannot be retaken.
  - After submission, explanations and correct answers are shown only for questions answered wrong or skipped.
  - **Only reviewed questions are served.** All 120 start as unreviewed, so in production the feature answers "not available yet" until the owner reviews questions. Development only: VERIFICATION_ALLOW_UNREVIEWED=true.
  - Review tool: `python -m app.eval.review_questions summary | export | mark`.
  - Code is never executed on the server: Python/SQL/JavaScript snippets run only in tests and the checker, from files we wrote.
- 162 automated tests passing. Eleven deliberate code breaks in this phase (pass mark, answer key position, key leaking to students, cooldown, late submissions, serving unreviewed questions, ownership, re-rolling, badge not awarded, double submission, a wrong answer key in the Python bank) each made a test fail.
- Live run on a real SQLite database with migrations 0001-0006 (up, down, up): production mode refused to start a check with unreviewed questions; development mode ran a full attempt, awarded the badge, showed the skill as verified in the profile, and refused a retake.

## Known limits
- **Honest framing is required in the app:** this is a practice-based check, not an official certification.
- Cheating cannot be fully prevented: no proctoring, so a student can look things up, use another tool, or share screenshots. Pool of 30 and a random draw of 5 only limit it. Revealing the correct answer for wrong questions leaks the bank slowly.
- Machine-checking proves the answer key, NOT that a question is fair, clear or at the right level. Wording, difficulty and distractors still need a human.
- The 22 conceptual ML questions are unchecked.
- Small pool (30 per skill): repeated attempts will see repeats.
- Only four skills can be verified. No short-answer or coding tasks.
- Verified status never expires.
- Role template, taxonomy, extraction and resource-library limits from earlier phases still apply. Extraction accuracy numbers are from synthetic data only.
- No free-tier limits on matches, roadmaps or attempts yet (planned for Phase 9).

## UNVERIFIED (not proven to work)
- Live Google sign-in (mocked verifier only), docker-compose, PostgreSQL, GitHub Actions run.
- Real resumes and real job posts.
- Taxonomy, role templates, resources and ALL 120 questions: not yet reviewed by the owner.
- JavaScript answers are machine-checked only where Node.js is installed.

## How to run
See README.md. No new dependencies. `alembic upgrade head`, then `pytest -q` (expect 162 passed; the JavaScript check needs Node.js).
To try verification locally before reviewing questions: set VERIFICATION_ALLOW_UNREVIEWED=true (development only).

## Exact next step
Owner reviews the questions (start with the 22 conceptual ML ones: `python -m app.eval.review_questions export --skill "Machine Learning" > ml_review.md`), then marks them reviewed. After that, Phase 7: the PWA frontend (React + TypeScript) against this API.
