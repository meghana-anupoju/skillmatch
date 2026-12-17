# Project status

**Current phase:** 7 (PWA frontend) - built and tested without a real browser. Phases 1-6 backend also done.
**Last updated:** 13 December 2026

## Done
- Phases 1-6 (backend): login and consent, resumes, skill extraction, match score, study plans, skill verification. 168 backend tests.
- Owner's review edits to the 22 conceptual Machine Learning questions applied (they were already in the working copy when this session started, apparently made by the owner's builder tool); one extra distractor in ml-016 replaced because "the model reveals private data" could be argued to be "data leakage". Answer keys re-checked by running the code: 98 of 98 correct.
- Slow tests: the test that runs every code question is marked slow and runs with `--runslow` (CI does this).
- Phase 7, the app screens (frontend/): React + TypeScript + Vite, plain CSS, installable PWA.
  - Screens: login (Google button + a test login for development), consent, home with a "next step" card, resume (upload or paste, analyze, delete), skills (confirm, remove, add by search), pick a role or paste a job post, match result (score ring, explanation, what you have, what is missing, gaps, make a plan), study plan (weekly steps with status, progress, estimates), verification list, timed quiz (one question at a time, countdown, auto-submit when time is up, review of wrong answers), me (role and year, badges, install button, sign out, delete account with two taps).
  - Backend addition: `POST /auth/dev-login`, a test login that answers 404 unless DEV_LOGIN_ENABLED=true AND ENVIRONMENT=development. The app refuses to start if DEV_LOGIN_ENABLED is set in any other environment (tested).
  - Backend fix: the quiz expiry time is always sent with a timezone (SQLite drops it, which would have shifted the timer by 5.5 hours in India). The frontend also reads timezone-less times as UTC. Tests run in India's timezone so a regression shows.
  - Offline: the app files are cached by a service worker (never the API). The last successful result of each list is saved per user and shown with an "offline" notice. Everything is erased on sign out. Login token is kept in localStorage.
  - Mobile first: 380 px layout, bottom tab bar, safe-area padding, light and dark mode, 44 px touch targets, labels and roles for screen readers.
- Tests: 36 frontend tests (API client, routing and consent rules, each screen's main actions, the quiz timer, offline fallback) plus 1 live test that runs the whole student journey with the real API client against the real backend (it passed against a real server). TypeScript strict mode, production build, and a build checker for the manifest, icons, viewport and service worker all pass.
- Deliberate code breaks: 13 in the frontend (timezone, double submit, sign-out cleanup, consent bypass, wrong 401 handling, wrong button action, test login always visible, no offline fallback, link safety, wrong score text, frozen timer) - all caught after two test gaps were fixed.

## NOT verified (important)
- **Nobody has looked at the screens.** The build environment has no browser, so layout, colours, spacing, dark mode, the tab bar on a real phone, and the look of the score ring are untested. Run it and send screenshots.
- Google sign-in button and the real Google login: not tested (needs your OAuth client ID; see docs/GOOGLE_SIGNIN_SETUP.md).
- Service worker, offline behaviour and "Add to home screen" in a real browser; Lighthouse PWA audit; accessibility audit with a screen reader; iOS Safari.
- Live Google sign-in on the backend, docker-compose, PostgreSQL, GitHub Actions (including the new frontend job).
- Taxonomy, role templates, resource library, Python/SQL/JavaScript questions: owner review pending.

## Known limits
- No progress timeline or share card yet (Phase 8). No free-tier limits yet (Phase 9).
- Tab icons are emoji and the app icon is a plain letter S: placeholders until you have a logo.
- Routes use the address style `/#/skills` (hash routing) so any static host works.
- Verification questions are practice checks, not certification; there is no proctoring.
- Extraction accuracy numbers come from synthetic data only.

## How to run
See README.md ("Run everything on your computer"). Backend: `pytest -q --runslow` (168). Frontend: `npm test`, `npm run build`.

## Exact next step
Owner runs the app, tries the whole journey on a phone-sized window, and sends screenshots plus a list of anything confusing. Then Phase 8 (progress timeline and share card) or fixes from that feedback.
