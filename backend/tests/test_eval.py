from app.eval.evaluate import evaluate


def test_extraction_quality_has_not_regressed():
    """Guard on the SYNTHETIC set only. High scores here do not prove real-world accuracy."""
    r = evaluate()
    assert r["resumes"] >= 50
    assert r["precision"] >= 0.97
    assert r["recall"] >= 0.97
    assert r["evidence_accuracy"] >= 0.97
