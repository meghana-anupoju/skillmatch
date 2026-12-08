import shutil

from app.eval import review_questions as rq
from app.services.question_bank import DATA_DIR, get_bank, parse_files


def copy_data(tmp_path):
    for f in DATA_DIR.glob("questions_*.txt"):
        shutil.copy(f, tmp_path / f.name)
    return tmp_path


def test_mark_reviewed_changes_only_the_named_questions(tmp_path):
    d = copy_data(tmp_path)
    assert rq.mark_reviewed({"py-001", "ml-030"}, d) == 2
    _, qs = parse_files(sorted(d.glob("questions_*.txt")))
    reviewed = {q.id for q in qs if q.reviewed}
    assert reviewed == {"py-001", "ml-030"} and len(qs) == 120
    assert rq.mark_reviewed({"py-001"}, d) == 0          # already reviewed: nothing to change
    assert not any(q.reviewed for q in get_bank())       # the real data files were not touched


def test_mark_reviewed_keeps_questions_otherwise_identical(tmp_path):
    d = copy_data(tmp_path)
    before = {q.id: q for q in parse_files(sorted(d.glob("questions_*.txt")))[1]}
    rq.mark_reviewed({q for q in before}, d)
    after = {q.id: q for q in parse_files(sorted(d.glob("questions_*.txt")))[1]}
    for qid, q in before.items():
        a = after[qid]
        assert (a.text, a.code, a.options, a.correct, a.why, a.verify) == (q.text, q.code, q.options, q.correct, q.why, q.verify)
        assert a.reviewed is True


def test_summary_and_export(capsys):
    s = rq.summary(get_bank())
    assert "Python" in s and "Machine Learning" in s
    md = rq.export_markdown([q for q in get_bank() if q.id in ("py-001", "ml-009")])
    assert "answer machine-checked: OK" in md and "NOT machine-checked" in md and "**[correct]**" in md
