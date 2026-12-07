import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from app.eval.check_links import check_url
from app.services.resources_data import get_library
from app.services.roles_data import get_role_templates


def test_library_is_well_formed():
    lib = get_library()
    seen = set()
    for skill, entries in lib.items():
        for e in entries:
            assert e.kind in ("learn", "project") and 1 <= e.hours <= 20
            assert e.url == "" or e.url.startswith("https://"), e
            if e.kind == "project":
                assert "Done when:" in e.description, f"{skill}: project needs a checkable finish"
            assert (skill, e.title) not in seen
            seen.add((skill, e.title))


def test_every_role_skill_has_a_learning_step_and_a_project():
    lib = get_library()
    for role in get_role_templates():
        for s in role.required + role.preferred:
            kinds = {e.kind for e in lib.get(s, [])}
            assert kinds == {"learn", "project"}, f"{role.name}: {s} has {kinds}"


def test_nothing_is_marked_reviewed_until_the_owner_reviews_it():
    assert not any(e.reviewed for es in get_library().values() for e in es)


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(404 if self.path == "/missing" else 200)
        self.end_headers()

    def do_HEAD(self):
        self.send_response(405 if self.path == "/nohead" else 404 if self.path == "/missing" else 200)
        self.end_headers()


def test_link_checker_detects_good_bad_and_head_refusing_links():
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        assert check_url(base + "/ok")[0] is True
        assert check_url(base + "/nohead")[0] is True        # falls back to GET
        ok, code, _ = check_url(base + "/missing")
        assert ok is False and code == 404
        assert check_url("http://127.0.0.1:1/", timeout=2)[0] is False   # nothing listening
    finally:
        srv.shutdown()
