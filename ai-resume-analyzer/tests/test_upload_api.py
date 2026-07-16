"""Integration tests for POST /api/v1/resume/upload via TestClient."""

from typing import Any

import httpx
from fastapi.testclient import TestClient

from tests.pdf_fixtures import (
    build_corrupt_pdf,
    build_encrypted_pdf,
    build_sample_resume_pdf,
)

UPLOAD_URL = "/api/v1/resume/upload"


def upload(client: TestClient, filename: str, content: bytes) -> httpx.Response:
    return client.post(
        UPLOAD_URL, files={"file": (filename, content, "application/pdf")}
    )


def assert_error(response: httpx.Response, status: int, code: str) -> None:
    assert response.status_code == status
    body: dict[str, Any] = response.json()
    assert body["data"] is None
    assert body["error"]["code"] == code


def test_valid_pdf_returns_sectioned_document(client: TestClient) -> None:
    response = upload(client, "resume.pdf", build_sample_resume_pdf())

    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None

    data = body["data"]
    assert data["document_id"]
    assert data["skills"] == []
    names = [section["name"] for section in data["sections"]]
    assert names == ["header", "summary", "experience", "education", "skills"]
    skills_section = data["sections"][-1]
    assert "Python" in skills_section["content"]


def test_corrupt_pdf_returns_parse_error(client: TestClient) -> None:
    response = upload(client, "resume.pdf", build_corrupt_pdf())
    assert_error(response, 422, "parse_error")


def test_empty_file_returns_validation_error(client: TestClient) -> None:
    response = upload(client, "resume.pdf", b"")
    assert_error(response, 400, "validation_error")


def test_oversized_file_returns_413(client: TestClient) -> None:
    oversized = b"%PDF-1.4\n" + b"0" * (10 * 1024 * 1024)
    response = upload(client, "resume.pdf", oversized)
    assert_error(response, 413, "file_too_large")


def test_non_pdf_extension_returns_415(client: TestClient) -> None:
    response = upload(client, "resume.docx", build_sample_resume_pdf())
    assert_error(response, 415, "unsupported_file_type")


def test_pdf_extension_with_wrong_magic_bytes_returns_415(
    client: TestClient,
) -> None:
    response = upload(client, "resume.pdf", b"PK\x03\x04 definitely a zip")
    assert_error(response, 415, "unsupported_file_type")


def test_encrypted_pdf_is_rejected(client: TestClient) -> None:
    response = upload(client, "resume.pdf", build_encrypted_pdf())
    assert_error(response, 400, "encrypted_pdf")


def test_health_endpoint_uses_envelope(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"data": {"status": "ok"}, "error": None}
