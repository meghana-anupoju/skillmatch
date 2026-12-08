import random

from app.engine.verification import draw, grade, public_view
from app.services.question_bank import pool_for

POOL = pool_for("Python", allow_unreviewed=True)


def test_draw_picks_different_questions_and_keeps_every_option():
    entries = draw(POOL, 5, random.Random(1))
    assert len({e["qid"] for e in entries}) == 5
    by_id = {q.id: q for q in POOL}
    for e in entries:
        q = by_id[e["qid"]]
        assert sorted(e["options"]) == sorted(q.options)
        assert e["options"][e["correct_pos"]] == q.options[q.correct]   # key points at the right text


def test_draw_is_repeatable_with_a_seed_and_varies_between_seeds():
    assert draw(POOL, 5, random.Random(7)) == draw(POOL, 5, random.Random(7))
    assert len({tuple(e["qid"] for e in draw(POOL, 5, random.Random(s))) for s in range(20)}) > 1


def test_correct_answers_land_in_every_position():
    seen = {e["correct_pos"] for s in range(200) for e in draw(POOL, 5, random.Random(s))}
    assert seen == {0, 1, 2, 3}


def test_the_student_view_leaks_nothing():
    view = public_view(draw(POOL, 5, random.Random(3)))
    assert [v["number"] for v in view] == [1, 2, 3, 4, 5]
    for v in view:
        assert set(v) == {"number", "text", "code", "options"}


def entries5():
    return draw(POOL, 5, random.Random(11))


def answers(entries, n_correct):
    return {i: (e["correct_pos"] if i <= n_correct else (e["correct_pos"] + 1) % 4)
            for i, e in enumerate(entries, start=1)}


def test_pass_mark_is_exactly_four_of_five():
    e = entries5()
    assert grade(e, answers(e, 5), 4)["passed"] is True
    assert grade(e, answers(e, 4), 4)["passed"] is True
    r = grade(e, answers(e, 3), 4)
    assert r["passed"] is False and r["correct"] == 3 and r["total"] == 5


def test_missing_answers_count_as_wrong_and_review_shows_only_misses():
    e = entries5()
    r = grade(e, {1: e[0]["correct_pos"], 2: e[1]["correct_pos"]}, 4)
    assert r["correct"] == 2 and [x["number"] for x in r["review"]] == [3, 4, 5]
    assert all(x["your_answer"] is None and x["correct_answer"] and x["why"] for x in r["review"])


def test_review_names_the_chosen_and_the_correct_option():
    e = entries5()
    r = grade(e, answers(e, 0), 4)
    first = r["review"][0]
    assert first["your_answer"] == e[0]["options"][(e[0]["correct_pos"] + 1) % 4]
    assert first["correct_answer"] == e[0]["options"][e[0]["correct_pos"]]
