"""Classical NLP skill extraction: sections, alias matching, fuzzy typos, evidence, confidence.

Deterministic: the same text always gives the same output. No LLM, no network.
Embedding similarity is intentionally NOT included yet (see DECISIONS.md).
"""
import re
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from app.services import extraction_config as cfg
from app.services.taxonomy import Taxonomy, get_taxonomy

EVIDENCE_RANK = {"listed": 1, "project_backed": 2, "verified": 3}

_HEADINGS = {
    "skills": ["skills", "technical skills", "key skills", "core skills", "core competencies",
               "technologies", "tech stack", "tools", "tools and technologies", "technical proficiency",
               "programming languages", "languages"],
    "projects": ["projects", "academic projects", "personal projects", "project work", "key projects"],
    "experience": ["experience", "work experience", "professional experience", "internships",
                   "internship", "internship experience", "employment", "work history"],
    "education": ["education", "academics", "academic background", "coursework"],
    "certifications": ["certifications", "certificates", "courses", "achievements",
                       "licenses and certifications", "training"],
    "summary": ["summary", "objective", "profile", "about me", "career objective",
                "professional summary"],
}
_HEADING_TO_SECTION = {h: sec for sec, hs in _HEADINGS.items() for h in hs}
_HEADING_RE = re.compile(
    r"^\s*(?P<h>[A-Za-z][A-Za-z &/]{2,40}?)\s*(?:[:\-–—]\s*(?P<rest>.*))?$")
_EVIDENCE_SECTIONS = {"projects", "experience"}
_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9]{5,}")


@dataclass
class ExtractedSkill:
    name: str
    category: str
    match_type: str          # exact | alias | fuzzy
    evidence_level: str      # listed | project_backed
    confidence: float
    sections: list[str] = field(default_factory=list)
    matched_text: str = ""
    mentions: int = 1


def _clean(text: str) -> str:
    text = text.replace("–", "-").replace("—", "-").replace("\u00a0", " ")
    return re.sub(r"[ \t]+", " ", text)


def _heading(line: str):
    """Return (section, rest_of_line) if the line is a section heading, else None."""
    m = _HEADING_RE.match(line)
    if not m:
        return None
    sec = _HEADING_TO_SECTION.get(m.group("h").strip().lower())
    if sec is None:
        return None
    rest = (m.group("rest") or "").strip()
    return sec, rest


def extract_skills(text: str, taxonomy: Taxonomy | None = None,
                   default_section: str = "other") -> list[ExtractedSkill]:
    tx = taxonomy or get_taxonomy()
    found: dict[str, ExtractedSkill] = {}
    section = default_section

    def record(skill, match_type, matched, sec):
        e = found.get(skill.name)
        evidence = "project_backed" if sec in _EVIDENCE_SECTIONS else "listed"
        if e is None:
            found[skill.name] = ExtractedSkill(skill.name, skill.category, match_type, evidence,
                                               0.0, [sec], matched, 1)
            return
        e.mentions += 1
        if sec not in e.sections:
            e.sections.append(sec)
        if EVIDENCE_RANK[evidence] > EVIDENCE_RANK[e.evidence_level]:
            e.evidence_level = evidence
        if e.match_type == "fuzzy" and match_type != "fuzzy":
            e.match_type, e.matched_text = match_type, matched

    for raw in _clean(text).split("\n"):
        line = raw.strip()
        if not line:
            continue
        h = _heading(line)
        if h is not None:
            section, line = h[0], h[1]
            if not line:
                continue
        spans: list[tuple[int, int]] = []
        for m in tx.alias_re.finditer(line):
            skill = tx.alias_map[m.group(1).lower()]
            kind = "exact" if m.group(1).lower() == skill.name.lower() else "alias"
            record(skill, kind, m.group(1), section)
            spans.append(m.span(1))
        for rx, mapping, skills_only in ((tx.cs_any_re, tx.cs_any_map, False),
                                         (tx.cs_skills_re, tx.cs_skills_map, True)):
            if rx is None or (skills_only and section != "skills"):
                continue
            for m in rx.finditer(line):
                if any(a < m.end(1) and m.start(1) < b for a, b in spans):
                    continue  # already part of a longer match (e.g. "Gen AI")
                record(mapping[m.group(1)], "alias", m.group(1), section)
                spans.append(m.span(1))
        # Fuzzy: typo matching on words not already explained by an exact/alias match.
        for m in _TOKEN_RE.finditer(line):
            if any(s <= m.start() < e for s, e in spans):
                continue
            tok = m.group(0).lower()
            if tok in tx.alias_map or tok in tx.never_fuzzy or tok in cfg.FUZZY_STOPWORDS:
                continue
            best = _best_fuzzy(tok, tx)
            if best is not None:
                record(best, "fuzzy", m.group(0), section)

    results = []
    for e in found.values():
        if e.match_type == "fuzzy":
            conf = cfg.CONF_FUZZY
        elif e.match_type == "alias":
            conf = cfg.CONF_ALIAS
        else:
            conf = cfg.CONF_EXACT_SKILLS_SECTION if "skills" in e.sections else cfg.CONF_EXACT_OTHER
        if e.mentions >= 2:
            conf += cfg.CONF_REPEAT_BONUS
        e.confidence = round(min(conf, cfg.CONF_CAP), 2)
        results.append(e)
    results.sort(key=lambda e: (-EVIDENCE_RANK[e.evidence_level], -e.confidence, e.name))
    return results


def _best_fuzzy(tok: str, tx: Taxonomy):
    if len(tok) < cfg.FUZZY_MIN_LEN:
        return None
    best, best_score = None, 0.0
    for alias, skill in tx.fuzzy_vocab.items():
        if alias[0] != tok[0] or abs(len(alias) - len(tok)) > cfg.FUZZY_MAX_LEN_DIFF:
            continue
        score = fuzz.ratio(tok, alias)
        need = cfg.FUZZY_SCORE_LEN6 if len(tok) == cfg.FUZZY_MIN_LEN else cfg.FUZZY_SCORE_LONGER
        if score >= need and score > best_score:
            best, best_score = skill, score
    return best
