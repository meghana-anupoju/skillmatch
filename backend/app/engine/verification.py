"""Drawing and grading verification attempts. Pure code: the caller supplies the random generator."""
import random
from collections.abc import Sequence

from app.services.question_bank import Question


def draw(pool: Sequence[Question], n: int, rng: random.Random) -> list[dict]:
    """Pick n different questions and shuffle each one's options. Entries are stored server-side."""
    if len(pool) < n:
        raise ValueError("Not enough questions in the pool")
    entries = []
    for q in rng.sample(list(pool), n):
        order = rng.sample(range(4), 4)  # order[k] = which original option is shown at position k
        entries.append({"qid": q.id, "text": q.text, "code": q.code,
                        "options": [q.options[i] for i in order],
                        "correct_pos": order.index(q.correct), "why": q.why})
    return entries


def public_view(entries: list[dict]) -> list[dict]:
    """What the student may see: no answer key and no explanation."""
    return [{"number": i + 1, "text": e["text"], "code": e["code"] or None, "options": e["options"]}
            for i, e in enumerate(entries)]


def grade(entries: list[dict], answers: dict[int, int], pass_correct: int) -> dict:
    """answers maps a question number (1-based) to the chosen option position (0-3)."""
    correct, review = 0, []
    for i, e in enumerate(entries, start=1):
        chosen = answers.get(i)
        if chosen == e["correct_pos"]:
            correct += 1
        else:  # explanations are shown for wrong or missing answers only
            review.append({"number": i, "your_answer": e["options"][chosen] if chosen is not None else None,
                           "correct_answer": e["options"][e["correct_pos"]], "why": e["why"]})
    return {"correct": correct, "total": len(entries), "passed": correct >= pass_correct, "review": review}
