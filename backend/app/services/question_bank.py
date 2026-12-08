"""Load the verification question banks (data/questions_*.txt).

File format (plain text, easy to review):

    @setup emp                       (SQL only: a named, shared table setup)
    DESC: text shown to the student, added in front of the question
    SQL:
    CREATE TABLE ...;
    @end

    @q py-001 | Python | easy | no   (id | skill | level | reviewed yes/no)
    Q: question text
    SETUP: emp                       (optional, SQL)
    CODE:                            (optional, shown to the student)
    print(1 + 1)
    OPTIONS:
    * 2                              (* marks the single correct option)
    - 3
    - 4
    - 5
    WHY: explanation shown after a wrong answer
    VERIFY: python | js | sql        (optional: tests run the code and compare with the correct option)
    CHECK:                           (optional hidden code to run instead of CODE, for numeric questions)
    print(1 + 1)
    @end
"""
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.services.taxonomy import get_taxonomy

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
VERIFIABLE_SKILLS = ("Python", "SQL", "JavaScript", "Machine Learning")
LEVELS = {"easy", "medium", "hard"}
_KEY = re.compile(r"^(Q|CODE|OPTIONS|WHY|VERIFY|CHECK|SETUP|DESC|SQL):\s*(.*)$")
_SINGLE = {"Q", "WHY", "VERIFY", "SETUP", "DESC"}


@dataclass(frozen=True)
class Question:
    id: str
    skill: str
    level: str
    reviewed: bool
    text: str
    code: str
    options: tuple[str, ...]
    correct: int
    why: str
    verify: str | None
    check: str | None
    setup: str | None


def _blocks(path: Path):
    """Yield (kind, header, lines, first_line_number) for each @setup / @q block."""
    kind = header = None
    lines: list[str] = []
    start = 0
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if kind is None:
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("@setup "):
                kind, header, lines, start = "setup", s[7:].strip(), [], n
            elif s.startswith("@q "):
                kind, header, lines, start = "q", s[3:].strip(), [], n
            else:
                raise ValueError(f"{path.name}:{n}: unexpected line outside a block")
        elif raw.strip() == "@end":
            yield kind, header, lines, start
            kind = None
        else:
            lines.append(raw)
    if kind is not None:
        raise ValueError(f"{path.name}:{start}: block is missing @end")


def _fields(lines: list[str], where: str) -> dict[str, list[str]]:
    fields: dict[str, list[str]] = {}
    current = None
    for raw in lines:
        m = _KEY.match(raw)
        if m:
            current = m.group(1)
            fields[current] = [m.group(2)] if m.group(2) else []
        elif current is None:
            if raw.strip():
                raise ValueError(f"{where}: text before the first key")
        else:
            fields[current].append(raw)
    return fields


@lru_cache
def _load() -> tuple[dict[str, str], tuple[Question, ...]]:
    return parse_files(sorted(DATA_DIR.glob("questions_*.txt")))


def parse_files(paths: list[Path]) -> tuple[dict[str, str], tuple[Question, ...]]:
    tx = get_taxonomy()
    setups: dict[str, tuple[str, str]] = {}   # name -> (description, sql)
    raw_questions = []
    for path in paths:
        for kind, header, lines, start in _blocks(path):
            where = f"{path.name}:{start}"
            f = _fields(lines, where)
            if kind == "setup":
                setups[header] = (" ".join(f.get("DESC", [])).strip(), "\n".join(f.get("SQL", [])).strip())
            else:
                raw_questions.append((where, header, f))
    questions, seen_ids, seen_texts = [], set(), set()
    for where, header, f in raw_questions:
        parts = [p.strip() for p in header.split("|")]
        if len(parts) != 4:
            raise ValueError(f"{where}: header must be 'id | skill | level | reviewed'")
        qid, skill, level, reviewed = parts
        sd = tx.resolve(skill)
        if sd is None or sd.name not in VERIFIABLE_SKILLS:
            raise ValueError(f"{where}: skill '{skill}' is not verifiable")
        if level not in LEVELS or reviewed not in ("yes", "no"):
            raise ValueError(f"{where}: bad level or reviewed flag")
        if qid in seen_ids:
            raise ValueError(f"{where}: duplicate id {qid}")
        seen_ids.add(qid)
        opts = [o for o in f.get("OPTIONS", []) if o.strip()]
        if len(opts) != 4 or any(o[:2] not in ("* ", "- ") for o in opts):
            raise ValueError(f"{where}: need exactly 4 options starting with '* ' or '- '")
        texts = [o[2:].strip() for o in opts]
        stars = [i for i, o in enumerate(opts) if o.startswith("* ")]
        if len(stars) != 1 or len(set(texts)) != 4:
            raise ValueError(f"{where}: need exactly one * option and four different options")
        q_text = " ".join(f.get("Q", [])).strip()
        setup_name = " ".join(f.get("SETUP", [])).strip() or None
        if setup_name:
            if setup_name not in setups:
                raise ValueError(f"{where}: unknown setup {setup_name}")
            q_text = f"{setups[setup_name][0]} {q_text}".strip()
        code = "\n".join(f.get("CODE", [])).strip("\n")
        why = " ".join(f.get("WHY", [])).strip()
        verify = " ".join(f.get("VERIFY", [])).strip() or None
        if not q_text or not why:
            raise ValueError(f"{where}: Q and WHY are required")
        if verify not in (None, "python", "js", "sql"):
            raise ValueError(f"{where}: bad VERIFY")
        if verify == "sql" and not setup_name:
            raise ValueError(f"{where}: sql questions need SETUP")
        key = (q_text, code)
        if key in seen_texts:
            raise ValueError(f"{where}: duplicate question")
        seen_texts.add(key)
        questions.append(Question(qid, sd.name, level, reviewed == "yes", q_text, code, tuple(texts),
                                  stars[0], why, verify, "\n".join(f.get("CHECK", [])).strip("\n") or None,
                                  setup_name))
    return {k: v[1] for k, v in setups.items()}, tuple(questions)


def get_bank() -> list[Question]:
    return list(_load()[1])


def get_setups() -> dict[str, str]:
    return dict(_load()[0])


def pool_for(skill: str, allow_unreviewed: bool) -> list[Question]:
    return [q for q in get_bank() if q.skill == skill and (q.reviewed or allow_unreviewed)]
