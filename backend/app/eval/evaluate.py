"""Measure extraction quality on the synthetic set.   python -m app.eval.evaluate"""
import json
import sys

from app.eval.synthetic import generate
from app.services.extraction_config import EXTRACTOR_VERSION
from app.services.skill_extractor import extract_skills


def evaluate(n: int = 60, seed: int = 1234) -> dict:
    tp = fp = fn = ev_ok = 0
    fp_examples, fn_examples = {}, {}
    for r in generate(n, seed):
        got = {e.name: e for e in extract_skills(r.text)}
        for name, evidence in r.gold.items():
            if name in got:
                tp += 1
                ev_ok += got[name].evidence_level == evidence
            else:
                fn += 1
                fn_examples[name] = fn_examples.get(name, 0) + 1
        for name in got:
            if name not in r.gold:
                fp += 1
                fp_examples[name] = fp_examples.get(name, 0) + 1
    return {
        "extractor_version": EXTRACTOR_VERSION, "resumes": n, "seed": seed,
        "precision": round(tp / (tp + fp), 4) if tp + fp else 0.0,
        "recall": round(tp / (tp + fn), 4) if tp + fn else 0.0,
        "evidence_accuracy": round(ev_ok / tp, 4) if tp else 0.0,
        "true_positives": tp, "false_positives": fp, "false_negatives": fn,
        "top_false_positives": dict(sorted(fp_examples.items(), key=lambda x: -x[1])[:8]),
        "top_false_negatives": dict(sorted(fn_examples.items(), key=lambda x: -x[1])[:8]),
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
    sys.exit(0)
