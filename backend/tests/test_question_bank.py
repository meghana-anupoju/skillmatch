import shutil
from pathlib import Path

import pytest

from app.eval.verify_questions import run_check
from app.services.question_bank import VERIFIABLE_SKILLS, get_bank, get_setups, parse_files


def test_each_skill_has_at_least_30_well_formed_questions():
    bank = get_bank()
    for skill in VERIFIABLE_SKILLS:
        qs = [q for q in bank if q.skill == skill]
        assert len(qs) >= 30, skill
        for q in qs:
            assert len(q.options) == 4 and len(set(q.options)) == 4 and 0 <= q.correct < 4
            assert q.why and q.text


def test_ids_are_unique_and_nothing_is_marked_reviewed_until_the_owner_reviews_it():
    bank = get_bank()
    assert len({q.id for q in bank}) == len(bank)
    assert not any(q.reviewed for q in bank)


@pytest.mark.slow
def test_every_code_question_answer_key_matches_what_the_code_really_does():
    """Runs Python, SQL and (if installed) JavaScript for every code question."""
    setups, wrong, ran = get_setups(), [], 0
    for q in get_bank():
        ok, actual = run_check(q, setups)
        if ok is None:
            continue
        ran += 1
        if not ok:
            wrong.append(f"{q.id}: marked {q.options[q.correct]!r}, code gives {actual!r}")
    assert not wrong, "\n".join(wrong)
    if not shutil.which("node"):
        pytest.skip("Node.js not installed: JavaScript answers were not machine-checked")
    assert ran >= 98


def test_conceptual_questions_are_counted_so_nobody_forgets_they_need_human_review():
    conceptual = [q for q in get_bank() if q.verify is None]
    assert len(conceptual) == 22 and {q.skill for q in conceptual} == {"Machine Learning"}


GOOD = """@q t-1 | Python | easy | no
Q: What?
OPTIONS:
* a
- b
- c
- d
WHY: because
@end
"""


def parse(tmp_path: Path, text: str):
    p = tmp_path / "questions_x.txt"
    p.write_text(text)
    return parse_files([p])


def test_parser_accepts_a_good_question(tmp_path):
    _, qs = parse(tmp_path, GOOD)
    assert qs[0].options == ("a", "b", "c", "d") and qs[0].correct == 0


@pytest.mark.parametrize("bad", [
    GOOD.replace("@end\n", ""),                                        # missing @end
    GOOD.replace("- b", "* b"),                                        # two correct options
    GOOD.replace("* a", "- a"),                                        # no correct option
    GOOD.replace("- c", "- b"),                                        # duplicate options
    GOOD.replace("- d\n", ""),                                         # only three options
    GOOD.replace("Python", "Docker"),                                  # not a verifiable skill
    GOOD.replace("easy", "impossible"),                                # bad level
    GOOD.replace("WHY: because\n", ""),                                # no explanation
    GOOD.replace("WHY: because", "WHY: because\nVERIFY: sql"),         # sql without a setup
    GOOD.replace("t-1 | Python | easy | no", "t-1 | Python | easy"),   # short header
])
def test_parser_rejects_bad_questions(tmp_path, bad):
    with pytest.raises(ValueError):
        parse(tmp_path, bad)


def test_parser_rejects_duplicate_ids_and_duplicate_questions(tmp_path):
    with pytest.raises(ValueError):
        parse(tmp_path, GOOD + GOOD)
    with pytest.raises(ValueError):
        parse(tmp_path, GOOD + GOOD.replace("t-1", "t-2"))
