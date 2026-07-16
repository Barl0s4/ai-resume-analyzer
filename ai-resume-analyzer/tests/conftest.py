from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.backend.main import create_app
from app.backend.services import resume_service


@pytest.fixture(autouse=True)
def _isolated_document_store() -> Iterator[None]:
    """The store is module-global; keep tests from leaking state into each other."""
    yield
    resume_service.purge_all_documents()


@pytest.fixture()
def client() -> Iterator[TestClient]:
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture()
def tolerant_client() -> Iterator[TestClient]:
    """Client that returns 500 responses instead of re-raising server errors."""
    with TestClient(create_app(), raise_server_exceptions=False) as test_client:
        yield test_client
