# SkillMatch

AI career coach for engineering freshers: match a resume to a role, see exactly why you match or not, get a gap roadmap, verify skills, track progress. Mobile-first PWA for Google Play.

## Run the backend locally (Phase 1)
```
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
export JWT_SECRET="a-random-string-of-at-least-32-characters"
alembic upgrade head
uvicorn app.main:app --reload
pytest -q
```
API docs: http://localhost:8000/docs

## Endpoints so far
`GET /health`, `POST /auth/google`, `GET /auth/me`, `PATCH /auth/me`, `DELETE /account`
`POST /resumes` (file upload), `POST /resumes/text`, `GET /resumes`, `GET /resumes/{id}`, `DELETE /resumes/{id}`

`POST /resumes/{id}/analyze`, `GET /profile/skills` (optional `?status=`), `PATCH /profile/skills/{id}`, `POST /profile/skills`, `GET /skills/search?q=`

`GET /roles`, `GET /roles/{id}`, `POST /matches` (send `role_id` or `job_description`), `GET /matches`, `GET /matches/{id}`

`POST /matches/{id}/roadmap` (body `{"hours_per_week": 6}`), `GET /roadmaps`, `GET /roadmaps/{id}`, `PATCH /roadmap-steps/{id}`, `GET /resources?skill=`

`GET /verification/skills`, `POST /verification/start`, `POST /verification/{id}/submit`, `GET /verification/badges`

Uploads need consent first: call `PATCH /auth/me` with `{"consent": true}`.

## Skill extraction quality
`python -m app.eval.evaluate` runs the synthetic evaluation (regression guard, not real accuracy). The skill list is `backend/app/data/skills_taxonomy.txt`.

## Learning resources
The library is `backend/app/data/resources.txt`. All entries are unreviewed. Check the links with `python -m app.eval.check_links`.

## Verification questions
Questions live in `backend/app/data/questions_*.txt` and are served only when marked reviewed. Tools: `python -m app.eval.verify_questions` (checks answer keys by running the code) and `python -m app.eval.review_questions summary|export|mark`. For local testing only: set `VERIFICATION_ALLOW_UNREVIEWED=true`.

## Run everything on your computer (Windows PowerShell)

Terminal 1, the backend:
```
cd backend
.\.venv\Scripts\activate
$env:JWT_SECRET="a-random-string-of-at-least-32-characters"
$env:ENVIRONMENT="development"
$env:DEV_LOGIN_ENABLED="true"
$env:VERIFICATION_ALLOW_UNREVIEWED="true"
alembic upgrade head
uvicorn app.main:app --reload
```
Terminal 2, the app screens:
```
cd frontend
copy .env.example .env.local
npm install
npm run dev
```
Open http://localhost:5173 and use the "Test login". The three DEV and ENVIRONMENT settings above are for your own computer only. The backend refuses to start with DEV_LOGIN_ENABLED outside development.

Tests: `cd frontend && npm test` (36 tests), `npm run build` (type check, build, and PWA check). To test against the real backend: start it as above, then `$env:SMOKE_API_URL="http://localhost:8000"; npx vitest run smoke`.

Google sign-in: see docs/GOOGLE_SIGNIN_SETUP.md.
