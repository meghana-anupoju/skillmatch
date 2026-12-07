"""Check that every URL in the resource library still opens.   python -m app.eval.check_links
Run this on YOUR computer (it needs internet). Exit code 1 if any link fails."""
import sys
import urllib.error
import urllib.request

from app.services.resources_data import get_library

_HEADERS = {"User-Agent": "Mozilla/5.0 (SkillMatch link checker)"}


def check_url(url: str, timeout: float = 10.0) -> tuple[bool, int | None, str]:
    for method in ("HEAD", "GET"):  # some sites refuse HEAD
        try:
            req = urllib.request.Request(url, method=method, headers=_HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return 200 <= r.status < 400, r.status, "ok"
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 404, 405, 501):
                continue
            return False, e.code, e.reason
        except Exception as e:  # DNS failure, timeout, TLS error...
            return False, None, type(e).__name__
    return False, None, "failed"


def main() -> int:
    bad = 0
    for skill, entries in sorted(get_library().items()):
        for e in entries:
            if not e.url:
                continue
            ok, code, why = check_url(e.url)
            print(f"{'OK  ' if ok else 'FAIL'} {skill:28} {code or '-':>4}  {e.url}  {'' if ok else why}")
            bad += not ok
    print(f"\n{bad} link(s) failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
