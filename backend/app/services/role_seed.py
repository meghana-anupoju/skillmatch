"""Keep roles and role_skills in sync with data/roles.txt (idempotent)."""
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.role import Role, RoleSkill
from app.services.roles_data import get_role_templates
from app.services.skill_seed import seed_skills


def seed_roles(db: Session) -> list[Role]:
    skills = seed_skills(db)
    existing = {r.name: r for r in db.scalars(select(Role)).all()}
    for t in get_role_templates():
        role = existing.get(t.name)
        if role is None:
            role = Role(name=t.name, description=t.description, is_template=True)
            db.add(role)
            db.flush()
            existing[t.name] = role
        else:
            role.description, role.is_template = t.description, True
        wanted = {(skills[n].id, "required") for n in t.required} | {(skills[n].id, "preferred") for n in t.preferred}
        have = {(rs.skill_id, rs.importance) for rs in db.scalars(select(RoleSkill).where(RoleSkill.role_id == role.id))}
        if wanted != have:
            db.execute(delete(RoleSkill).where(RoleSkill.role_id == role.id))
            for sid, imp in sorted(wanted):
                db.add(RoleSkill(role_id=role.id, skill_id=sid, importance=imp))
    db.commit()
    return sorted(existing.values(), key=lambda r: r.id)
