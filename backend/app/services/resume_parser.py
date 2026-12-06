"""Extract plain text from uploaded resumes. Resume text is never logged."""
import io
import re
import zipfile

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
_MAX_DOCX_UNCOMPRESSED = 25 * 1024 * 1024  # zip-bomb guard


class ParseError(Exception):
    """The file is not a valid resume of the claimed type. Message is safe to show the user."""


def normalize_text(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{4,}", "\n\n\n", text).strip()


def _parse_pdf(data: bytes) -> str:
    if not data.startswith(b"%PDF-"):
        raise ParseError("File content is not a PDF")
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ParseError("Password-protected PDFs are not supported")
        if len(reader.pages) > get_settings().max_pdf_pages:
            raise ParseError("PDF has too many pages for a resume")
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except ParseError:
        raise
    except (PyPdfError, ValueError, KeyError, OSError):
        raise ParseError("Could not read this PDF") from None


def _parse_docx(data: bytes) -> str:
    if not data.startswith(b"PK\x03\x04"):
        raise ParseError("File content is not a DOCX")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist()) > _MAX_DOCX_UNCOMPRESSED:
                raise ParseError("DOCX file is too large when unpacked")
            if "word/document.xml" not in z.namelist():
                raise ParseError("File content is not a DOCX")
        from docx import Document

        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.extend(cell.text for cell in row.cells)
        return "\n".join(parts)
    except ParseError:
        raise
    except Exception:  # corrupt zip or xml
        raise ParseError("Could not read this DOCX") from None


def _parse_txt(data: bytes) -> str:
    if b"\x00" in data:
        raise ParseError("File content is not plain text")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ParseError("Text files must be UTF-8 encoded") from None


def extract_text(extension: str, data: bytes) -> str:
    parsers = {".pdf": _parse_pdf, ".docx": _parse_docx, ".txt": _parse_txt}
    text = normalize_text(parsers[extension](data))
    validate_resume_text(text)
    return text


def validate_resume_text(text: str) -> None:
    s = get_settings()
    if len(text) < s.min_resume_chars:
        raise ParseError("No readable text found. Scanned or image-only files are not supported yet")
    if len(text) > s.max_resume_chars:
        raise ParseError("Resume text is too long")
