"""Run every code-based question and check that the marked answer is what the code really prints.
    python -m app.eval.verify_questions        (JavaScript checks need Node.js installed)
Questions without VERIFY (conceptual ones) cannot be checked by a machine and need human review."""
import shutil
import sqlite3
import subprocess
import sys

from app.services.question_bank import Question, get_bank, get_setups


def run_check(q: Question, setups: dict[str, str]) -> tuple[bool | None, str]:
    """Return (True/False, actual output) or (None, reason) when the check cannot run here."""
    if q.verify is None:
        return None, "conceptual"
    code = q.check or q.code
    if q.verify == "sql":
        con = sqlite3.connect(":memory:")
        con.executescript(setups[q.setup])
        rows = con.execute(code).fetchall()
        actual = ", ".join(str(v) for row in rows for v in row)
    else:
        cmd = [sys.executable, "-I", "-c", code] if q.verify == "python" else [shutil.which("node") or "", "-e", code]
        if q.verify == "js" and not shutil.which("node"):
            return None, "node not installed"
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if p.returncode != 0:
            return False, f"code failed: {p.stderr.strip()[:120]}"
        actual = p.stdout.strip()
    return actual == q.options[q.correct], actual


def main() -> int:
    setups, failed, ok, skipped, human = get_setups(), 0, 0, 0, 0
    for q in get_bank():
        result, actual = run_check(q, setups)
        if result is None:
            if actual == "conceptual":
                human += 1
            else:
                skipped += 1
        elif result:
            ok += 1
        else:
            failed += 1
            print(f"MISMATCH {q.id}: marked '{q.options[q.correct]}' but the code gives '{actual}'")
    print(f"machine-verified correct: {ok} | wrong: {failed} | skipped: {skipped} | need human review: {human}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
