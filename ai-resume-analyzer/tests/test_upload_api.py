"""Integration tests for POST /api/v1/resume/upload via TestClient."""

from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.backend.services import resume_service
from tests.pdf_fixtures import (
    build_corrupt_pdf,
    build_encrypted_pdf,
    build_js_pdf,
    build_pdf,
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


def test_javascript_pdf_is_rejected(client: TestClient) -> None:
    response = upload(client, "resume.pdf", build_js_pdf())
    assert_error(response, 400, "javascript_pdf")


def test_pdf_over_page_limit_is_rejected(client: TestClient) -> None:
    over_limit = build_pdf([f"Page {n}" for n in range(101)])
    response = upload(client, "resume.pdf", over_limit)
    assert_error(response, 400, "page_limit_exceeded")


def test_uppercase_pdf_extension_is_accepted(client: TestClient) -> None:
    response = upload(client, "RESUME.PDF", build_sample_resume_pdf())
    assert response.status_code == 200


def test_missing_file_field_returns_envelope_422(client: TestClient) -> None:
    response = client.post(UPLOAD_URL)
    assert_error(response, 422, "request_validation_error")
    assert "body.file" in response.json()["error"]["message"]


def test_unknown_route_returns_envelope_404(client: TestClient) -> None:
    response = client.get("/api/v1/nope")
    assert_error(response, 404, "not_found")


def test_wrong_method_returns_envelope_405(client: TestClient) -> None:
    response = client.get(UPLOAD_URL)
    assert_error(response, 405, "method_not_allowed")


def test_unhandled_exception_returns_envelope_500(
    tolerant_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(filename: str, data: bytes) -> None:
        raise RuntimeError("simulated crash")

    monkeypatch.setattr(resume_service, "ingest_resume", boom)
    response = upload(tolerant_client, "resume.pdf", build_sample_resume_pdf())
    assert_error(response, 500, "internal_error")


def test_health_endpoint_uses_envelope(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "data": {"status": "ok", "components": {}},
        "error": None,
    }
