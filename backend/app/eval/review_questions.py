"""Help the owner review the question banks.

    python -m app.eval.review_questions summary
    python -m app.eval.review_questions export [--skill Python] > review.md
    python -m app.eval.review_questions mark --ids py-001,py-002
    python -m app.eval.review_questions mark --skill SQL        (only after you have read them all)

Questions are served to students only when marked reviewed (unless VERIFICATION_ALLOW_UNREVIEWED=true,
which is for development only)."""
import argparse
import re
import sys
from pathlib import Path

from app.services.question_bank import DATA_DIR, Question, get_bank, get_setups
from app.eval.verify_questions import run_check


def summary(bank: list[Question]) -> str:
    lines = ["skill               total  reviewed  machine-checked  needs-human-check"]
    for skill in sorted({q.skill for q in bank}):
        qs = [q for q in bank if q.skill == skill]
        lines.append(f"{skill:18} {len(qs):6} {sum(q.reviewed for q in qs):9} "
                     f"{sum(q.verify is not None for q in qs):16} {sum(q.verify is None for q in qs):18}")
    return "\n".join(lines)


def export_markdown(bank: list[Question]) -> str:
    setups, out = get_setups(), []
    for q in bank:
        ok, actual = run_check(q, setups)
        status = ("answer machine-checked: OK" if ok else
                  "ANSWER MISMATCH - " + actual if ok is False else
                  "NOT machine-checked: read this one carefully")
        out.append(f"### {q.id} ({q.skill}, {q.level}) {'REVIEWED' if q.reviewed else 'not reviewed'}")
        out.append(q.text)
        if q.code:
            out += ["", "```", q.code, "```"]
        out.append("")
        out += [f"- {'**[correct]** ' if i == q.correct else ''}{o}" for i, o in enumerate(q.options)]
        out += ["", f"Why: {q.why}", f"_{status}_", ""]
    return "\n".join(out)


def mark_reviewed(ids: set[str], data_dir: Path = DATA_DIR) -> int:
    """Change '| no' to '| yes' in the header of each given question. Returns how many changed."""
    changed = 0
    for path in sorted(data_dir.glob("questions_*.txt")):
        lines = path.read_text(encoding="utf-8").split("\n")
        for i, line in enumerate(lines):
            m = re.match(r"^(@q\s+(\S+)\s*\|[^|]*\|[^|]*\|\s*)no\s*$", line)
            if m and m.group(2) in ids:
                lines[i] = m.group(1) + "yes"
                changed += 1
        path.write_text("\n".join(lines), encoding="utf-8")
    return changed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["summary", "export", "mark"])
    ap.add_argument("--skill")
    ap.add_argument("--ids")
    a = ap.parse_args(argv)
    bank = get_bank()
    if a.skill:
        bank = [q for q in bank if q.skill.lower() == a.skill.lower()]
    if a.command == "summary":
        print(summary(get_bank()))
    elif a.command == "export":
        print(export_markdown(bank))
    else:
        ids = set(a.ids.split(",")) if a.ids else {q.id for q in bank} if a.skill else set()
        if not ids:
            print("Give --ids or --skill")
            return 2
        unknown = ids - {q.id for q in get_bank()}
        if unknown:
            print("Unknown ids:", ", ".join(sorted(unknown)))
            return 2
        print(f"Marked {mark_reviewed(ids)} question(s) as reviewed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
