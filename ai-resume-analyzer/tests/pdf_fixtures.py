"""Programmatic PDF fixtures — no binary files committed, no extra deps.

`build_pdf` hand-assembles a minimal valid PDF (Helvetica, one Tj per line)
because pypdf can write but not lay out text.
"""

from io import BytesIO

from pypdf import PdfWriter

PAGE_WIDTH = 612
PAGE_HEIGHT = 792

SAMPLE_RESUME = """\
Jane Doe
jane@example.com | 555-0100 | Springfield

Summary
Backend engineer with 5 years of experience building APIs.

Experience
Acme Corp - Senior Engineer (2021-2025)
- Built FastAPI services handling 10k requests per second.
- Led migration from monolith to services.

Education
B.S. Computer Science, State University (2020)

Skills
Python, FastAPI, PostgreSQL, Docker, AWS
"""


def _escape(text: str) -> str:
    return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def _content_stream(lines: list[str]) -> bytes:
    ops = ["BT", "/F1 11 Tf", "14 TL", "72 760 Td"]
    for i, line in enumerate(lines):
        if i:
            ops.append("T*")
        ops.append(f"({_escape(line)}) Tj")
    ops.append("ET")
    return "\n".join(ops).encode("latin-1", errors="replace")


def build_pdf(pages: list[str], javascript: str | None = None) -> bytes:
    """Build a minimal valid PDF with the given text, one string per page.

    When `javascript` is set, the catalog gets an /OpenAction JavaScript
    action (the shape upload validation must reject)."""
    objects: list[bytes] = []
    page_obj_nums = [4 + 2 * i for i in range(len(pages))]
    kids = " ".join(f"{n} 0 R" for n in page_obj_nums)
    js_obj_num = 4 + 2 * len(pages)

    catalog = b"<< /Type /Catalog /Pages 2 0 R >>"
    if javascript is not None:
        catalog = (
            f"<< /Type /Catalog /Pages 2 0 R /OpenAction {js_obj_num} 0 R >>".encode()
        )
    objects.append(catalog)
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode())
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    for i, page_text in enumerate(pages):
        content = _content_stream(page_text.splitlines() or [""])
        content_num = page_obj_nums[i] + 1
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R "
                f"/MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] "
                f"/Resources << /Font << /F1 3 0 R >> >> "
                f"/Contents {content_num} 0 R >>"
            ).encode()
        )
        objects.append(
            f"<< /Length {len(content)} >>\nstream\n".encode()
            + content
            + b"\nendstream"
        )

    if javascript is not None:
        objects.append(
            f"<< /Type /Action /S /JavaScript /JS ({_escape(javascript)}) >>".encode()
        )

    out = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = []
    for num, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{num} 0 obj\n".encode() + body + b"\nendobj\n"

    xref_pos = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode()
    return bytes(out)


def build_sample_resume_pdf() -> bytes:
    return build_pdf([SAMPLE_RESUME])


def build_blank_pdf() -> bytes:
    """A structurally valid PDF with no extractable text."""
    writer = PdfWriter()
    writer.add_blank_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def build_encrypted_pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
    writer.encrypt("secret")
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def build_empty_password_encrypted_pdf() -> bytes:
    """Encrypted with an empty user password — pdfminer auto-decrypts these."""
    writer = PdfWriter()
    writer.add_blank_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
    writer.encrypt(user_password="", owner_password="owner-secret")
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def build_js_pdf() -> bytes:
    return build_pdf(["Innocent looking resume"], javascript="app.alert(1)")


def build_corrupt_pdf() -> bytes:
    """Correct magic bytes, garbage body: passes validation, fails both parsers."""
    return b"%PDF-1.4\n" + bytes(range(256)) * 8 + b"\nnot really a pdf"
