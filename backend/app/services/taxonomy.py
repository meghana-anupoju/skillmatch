"""Loads the skill taxonomy and builds the matching regexes once."""
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "skills_taxonomy.txt"
_BOUNDARY_BEFORE = r"(?<![\w+#])"
_BOUNDARY_AFTER = r"(?![\w+#])"
_CS_BEFORE = r"(?<![\w+#.])"
_CS_AFTER = r"(?!(?:[\w+#\-]|\.\w))"


@dataclass(frozen=True)
class SkillDef:
    name: str
    category: str
    aliases: tuple[str, ...]        # case-insensitive, any section (includes the name)
    cs_any: tuple[str, ...]         # case-sensitive, any section        (suffix !)
    cs_skills_only: tuple[str, ...]  # case-sensitive, skills sections only (suffix *)


class Taxonomy:
    def __init__(self, skills: list[SkillDef]):
        self.skills = skills
        self.by_name = {s.name.lower(): s for s in skills}
        self.alias_map: dict[str, SkillDef] = {}
        self.cs_any_map: dict[str, SkillDef] = {}
        self.cs_skills_map: dict[str, SkillDef] = {}
        for s in skills:
            for a in s.aliases:
                self.alias_map.setdefault(a.lower(), s)
            for a in s.cs_any:
                self.cs_any_map.setdefault(a, s)
            for a in s.cs_skills_only:
                self.cs_skills_map.setdefault(a, s)
        self.alias_re = self._compile(self.alias_map, _BOUNDARY_BEFORE, _BOUNDARY_AFTER, re.I)
        self.cs_any_re = self._compile(self.cs_any_map, _CS_BEFORE, _CS_AFTER, 0)
        self.cs_skills_re = self._compile(self.cs_skills_map, _CS_BEFORE, _CS_AFTER, 0)
        # Single-word aliases eligible for fuzzy (typo) matching.
        self.fuzzy_vocab = {a: s for a, s in self.alias_map.items()
                            if re.fullmatch(r"[a-z][a-z0-9]+", a) and len(a) >= 6}
        # Ambiguous everyday words (Express, Spring, Excel, Swift...) must never be fuzzy-matched.
        self._ci_cs = {a.lower(): s for a, s in {**self.cs_any_map, **self.cs_skills_map}.items()}
        self.never_fuzzy = {a.lower() for a in list(self.cs_any_map) + list(self.cs_skills_map)}

    @staticmethod
    def _compile(mapping, before, after, flags):
        if not mapping:
            return None
        alts = "|".join(re.escape(a) for a in sorted(mapping, key=len, reverse=True))
        return re.compile(f"{before}({alts}){after}", flags)

    def resolve(self, text: str) -> SkillDef | None:
        """Resolve a user-typed skill name (canonical name or alias) to a skill."""
        t = text.strip()
        if not t:
            return None
        low = t.lower()
        # Manual input is explicit, so case-sensitive aliases are matched case-insensitively here.
        return (self.by_name.get(low) or self.alias_map.get(low)
                or self._ci_cs.get(low))

    def search(self, query: str, limit: int = 10) -> list[SkillDef]:
        q = query.strip().lower()
        if not q:
            return []
        starts = [s for s in self.skills if s.name.lower().startswith(q)]
        contains = [s for s in self.skills if q in s.name.lower() and s not in starts]
        via_alias = [s for s in self.skills if s not in starts and s not in contains
                     and any(a.lower().startswith(q) for a in s.aliases)]
        return (starts + contains + via_alias)[:limit]


def _parse_line(line: str) -> SkillDef:
    parts = line.split("|")
    category, name = parts[0].strip(), parts[1].strip()
    raw = [a.strip() for a in (parts[2].split(";") if len(parts) > 2 else []) if a.strip()]
    normal, cs_any, cs_sk = [], [], []
    for a in raw:
        if a.endswith("*"):
            cs_sk.append(a[:-1])
        elif a.endswith("!"):
            cs_any.append(a[:-1])
        else:
            normal.append(a)
    covered = {a.lower() for a in normal + cs_any + cs_sk}
    if name.lower() not in covered:
        normal.insert(0, name)
    return SkillDef(name, category, tuple(normal), tuple(cs_any), tuple(cs_sk))


@lru_cache
def get_taxonomy() -> Taxonomy:
    skills = []
    for line in DATA_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            skills.append(_parse_line(line))
    names = [s.name.lower() for s in skills]
    assert len(names) == len(set(names)), "duplicate skill names in taxonomy"
    return Taxonomy(skills)
