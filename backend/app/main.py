from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, matches, resumes, roadmaps, skills, verification
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get("/health")
    def health():
        return {"status": "ok"}

    app.include_router(auth.router)
    app.include_router(resumes.router)
    app.include_router(skills.router)
    app.include_router(matches.router)
    app.include_router(roadmaps.router)
    app.include_router(verification.router)
    return app


app = create_app()
