# Decisions
- 2026-12-06: Build phase by phase directly in Claude chat (Antigravity dropped).
- 2026-12-06: JWT_SECRET has no default so the app cannot start with a guessable secret.
- 2026-12-06: Login failures return one generic 401 so callers cannot learn why verification failed.
- 2026-12-06: Google verifier is injected as a dependency so tests never call Google.
- 2026-12-06: AI design is classical NLP first; a deterministic engine scores (brief Sections 7 and 20).
