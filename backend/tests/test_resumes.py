import io
import os
import zipfile

from docx import Document
from reportlab.pdfgen import canvas

from tests.conftest import UPLOAD_ROOT, login, login_with_consent

RESUME = ("Meghana A. Skills: Python, SQL, FastAPI, React. Projects: built a resume "
          "analyzer with Python and spaCy. Internship: AI/ML intern, 2026.")


def make_pdf(text: str | None) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    if text:
        y = 800
        for line in [text[i:i + 80] for i in range(0, len(text), 80)]:
            c.drawString(40, y, line)
            y -= 14
    c.showPage()
    c.save()
    return buf.getvalue()


def make_docx(text: str) -> bytes:
    d = Document()
    d.add_paragraph(text)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def upload(client, h, name, data, ctype="application/octet-stream"):
    return client.post("/resumes", headers=h, files={"file": (name, data, ctype)})


def stored_files():
    return [os.path.join(d, f) for d, _, fs in os.walk(UPLOAD_ROOT) for f in fs]


# ---- success paths
def test_upload_txt(client):
    h = login_with_consent(client)
    r = upload(client, h, "cv.txt", RESUME.encode())
    assert r.status_code == 201
    assert "FastAPI" in r.json()["text"] and r.json()["source"] == "upload"
    assert len(stored_files()) == 1


def test_upload_pdf(client):
    h = login_with_consent(client)
    r = upload(client, h, "cv.pdf", make_pdf(RESUME))
    assert r.status_code == 201, r.text
    assert "FastAPI" in r.json()["text"]


def test_upload_docx(client):
    h = login_with_consent(client)
    r = upload(client, h, "cv.docx", make_docx(RESUME))
    assert r.status_code == 201, r.text
    assert "spaCy" in r.json()["text"]


def test_paste_text(client):
    h = login_with_consent(client)
    r = client.post("/resumes/text", headers=h, json={"text": RESUME})
    assert r.status_code == 201
    assert r.json()["source"] == "paste" and stored_files() == []


# ---- access control
def test_requires_auth(client):
    assert client.get("/resumes").status_code == 401
    assert client.post("/resumes/text", json={"text": RESUME}).status_code == 401


def test_requires_consent(client):
    h = login(client)  # signed in but no consent
    assert client.post("/resumes/text", headers=h, json={"text": RESUME}).status_code == 403
    assert upload(client, h, "cv.txt", RESUME.encode()).status_code == 403
    assert stored_files() == []


# ---- bad input
def test_rejects_wrong_extension(client):
    h = login_with_consent(client)
    assert upload(client, h, "cv.exe", b"MZ" + b"x" * 100).status_code == 415
    assert upload(client, h, "cv", RESUME.encode()).status_code == 415


def test_rejects_content_that_does_not_match_extension(client):
    h = login_with_consent(client)
    assert upload(client, h, "fake.pdf", RESUME.encode()).status_code == 422
    assert upload(client, h, "fake.docx", RESUME.encode()).status_code == 422
    assert upload(client, h, "bin.txt", b"hello\x00world" * 20).status_code == 422
    assert stored_files() == []


def test_rejects_oversized_file(client):
    h = login_with_consent(client)
    big = b"a" * (5 * 1024 * 1024 + 1)
    assert upload(client, h, "big.txt", big).status_code == 413
    assert stored_files() == []


def test_rejects_too_short_or_image_only(client):
    h = login_with_consent(client)
    assert upload(client, h, "tiny.txt", b"hi").status_code == 422
    assert upload(client, h, "blank.pdf", make_pdf(None)).status_code == 422
    assert client.post("/resumes/text", headers=h, json={"text": "too short"}).status_code == 422


def test_rejects_corrupt_pdf_and_docx(client):
    h = login_with_consent(client)
    assert upload(client, h, "bad.pdf", b"%PDF-1.4 garbage garbage").status_code == 422
    assert upload(client, h, "bad.docx", b"PK\x03\x04 not really a zip").status_code == 422


def test_rejects_docx_zip_bomb(client):
    h = login_with_consent(client)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", b"0" * (30 * 1024 * 1024))
    assert len(buf.getvalue()) < 5 * 1024 * 1024
    r = upload(client, h, "bomb.docx", buf.getvalue())
    assert r.status_code == 422 and "too large" in r.json()["detail"]


def test_resume_limit(client):
    h = login_with_consent(client)
    for _ in range(10):
        assert client.post("/resumes/text", headers=h, json={"text": RESUME}).status_code == 201
    assert client.post("/resumes/text", headers=h, json={"text": RESUME}).status_code == 409


# ---- storage safety
def test_user_filename_never_used_on_disk(client):
    h = login_with_consent(client)
    r = upload(client, h, "../../evil.txt", RESUME.encode())
    assert r.status_code == 201
    assert r.json()["filename"] == "evil.txt"
    files = stored_files()
    assert len(files) == 1 and "evil" not in files[0]
    assert os.path.realpath(files[0]).startswith(os.path.realpath(UPLOAD_ROOT))


# ---- ownership
def test_users_cannot_see_or_delete_each_others_resumes(client):
    ha = login_with_consent(client, "token-alice-0001")
    hb = login_with_consent(client, "token-bob-000001")
    rid = client.post("/resumes/text", headers=ha, json={"text": RESUME}).json()["id"]
    assert client.get("/resumes", headers=hb).json() == []
    assert client.get(f"/resumes/{rid}", headers=hb).status_code == 404
    assert client.delete(f"/resumes/{rid}", headers=hb).status_code == 404
    assert client.get(f"/resumes/{rid}", headers=ha).status_code == 200  # still there


def test_list_has_no_text_field(client):
    h = login_with_consent(client)
    client.post("/resumes/text", headers=h, json={"text": RESUME})
    item = client.get("/resumes", headers=h).json()[0]
    assert "text" not in item


# ---- deletion
def test_delete_resume_removes_row_and_file(client):
    h = login_with_consent(client)
    rid = upload(client, h, "cv.txt", RESUME.encode()).json()["id"]
    assert len(stored_files()) == 1
    assert client.delete(f"/resumes/{rid}", headers=h).status_code == 204
    assert stored_files() == []
    assert client.get(f"/resumes/{rid}", headers=h).status_code == 404


def test_delete_account_removes_all_resumes_and_files(client):
    ha = login_with_consent(client, "token-alice-0001")
    hb = login_with_consent(client, "token-bob-000001")
    upload(client, ha, "a1.txt", RESUME.encode())
    upload(client, ha, "a2.pdf", make_pdf(RESUME))
    client.post("/resumes/text", headers=ha, json={"text": RESUME})
    upload(client, hb, "b1.txt", RESUME.encode())
    assert len(stored_files()) == 3
    assert client.delete("/account", headers=ha).status_code == 204
    files = stored_files()
    assert len(files) == 1  # only Bob's file remains
    assert len(client.get("/resumes", headers=hb).json()) == 1
