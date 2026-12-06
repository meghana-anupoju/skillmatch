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

Uploads need consent first: call `PATCH /auth/me` with `{"consent": true}`.
