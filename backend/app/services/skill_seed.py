"""Keep the skills table in sync with the taxonomy file (idempotent)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.skill import Skill
from app.services.taxonomy import get_taxonomy


def seed_skills(db: Session) -> dict[str, Skill]:
    existing = {s.name: s for s in db.scalars(select(Skill)).all()}
    changed = False
    for sd in get_taxonomy().skills:
        row = existing.get(sd.name)
        if row is None:
            row = Skill(name=sd.name, category=sd.category)
            db.add(row)
            existing[sd.name] = row
            changed = True
        elif row.category != sd.category:
            row.category = sd.category
            changed = True
    if changed:
        db.commit()
    return existing


if __name__ == "__main__":  # python -m app.services.skill_seed
    from app.db import SessionLocal

    with SessionLocal() as session:
        print(f"{len(seed_skills(session))} skills in database")
