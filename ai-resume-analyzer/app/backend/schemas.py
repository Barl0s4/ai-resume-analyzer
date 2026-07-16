"""Pydantic request/response models — single source of truth for the API."""

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

DataT = TypeVar("DataT")


class ErrorDetail(BaseModel):
    code: str
    message: str


class Envelope(BaseModel, Generic[DataT]):
    """Standard response envelope: every endpoint returns {"data": ..., "error": ...}."""

    data: DataT | None = None
    error: ErrorDetail | None = None


class ResumeSection(BaseModel):
    name: str
    content: str


class ResumeUploadData(BaseModel):
    document_id: str
    sections: list[ResumeSection]
    skills: list[str] = Field(default_factory=list)  # populated in Phase 3


class HealthData(BaseModel):
    status: str = "ok"
    components: dict[str, str] = Field(default_factory=dict)  # model/store in Phase 3
