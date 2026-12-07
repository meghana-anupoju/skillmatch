"""Load the curated learning library (data/resources.txt)."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.services.taxonomy import get_taxonomy

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "resources.txt"
KINDS = {"learn", "project"}


@dataclass(frozen=True)
class ResourceEntry:
    skill: str
    kind: str          # learn | project
    hours: int
    title: str
    url: str           # may be empty
    description: str
    reviewed: bool     # True only when the owner has added a 7th column "yes"


@lru_cache
def get_library() -> dict[str, list[ResourceEntry]]:
    tx = get_taxonomy()
    out: dict[str, list[ResourceEntry]] = {}
    for line in DATA_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) not in (6, 7):
            raise ValueError(f"Bad resource line: {line[:60]}")
        skill, kind, hours, title, url, desc = parts[:6]
        if skill.lower() not in tx.by_name:
            raise ValueError(f"Resource uses unknown skill '{skill}'")
        if kind not in KINDS:
            raise ValueError(f"Bad kind '{kind}' for {skill}")
        reviewed = len(parts) == 7 and parts[6].lower() == "yes"
        canonical = tx.by_name[skill.lower()].name
        out.setdefault(canonical, []).append(
            ResourceEntry(canonical, kind, int(hours), title, url, desc, reviewed))
    return out
