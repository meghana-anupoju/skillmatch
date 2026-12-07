"""Load role templates and check every skill exists in the taxonomy."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.services.taxonomy import get_taxonomy

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "roles.txt"


@dataclass(frozen=True)
class RoleTemplate:
    name: str
    description: str
    required: tuple[str, ...]
    preferred: tuple[str, ...]


@lru_cache
def get_role_templates() -> list[RoleTemplate]:
    tx = get_taxonomy()
    roles = []
    for line in DATA_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, desc, req, pref = [p.strip() for p in line.split("|")]
        required = tuple(s.strip() for s in req.split(";") if s.strip())
        preferred = tuple(s.strip() for s in pref.split(";") if s.strip())
        for s in required + preferred:
            if s.lower() not in tx.by_name:
                raise ValueError(f"Role '{name}' uses unknown skill '{s}'")
        roles.append(RoleTemplate(name, desc, required, preferred))
    return roles
