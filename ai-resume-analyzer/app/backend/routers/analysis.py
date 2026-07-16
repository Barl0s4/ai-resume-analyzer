"""Analysis endpoints — HTTP concerns only; logic lives in services."""

from fastapi import APIRouter, UploadFile

from app.backend.config import get_settings
from app.backend.schemas import Envelope, ResumeSection, ResumeUploadData
from app.backend.services import resume_service

router = APIRouter(tags=["analysis"])


@router.post("/resume/upload", response_model=Envelope[ResumeUploadData])
def upload_resume(file: UploadFile) -> Envelope[ResumeUploadData]:
    # Read one byte past the cap so oversized bodies are rejected without
    # ever buffering the full upload in memory.
    data = file.file.read(get_settings().max_upload_bytes + 1)
    parsed = resume_service.ingest_resume(file.filename or "", data)
    return Envelope(
        data=ResumeUploadData(
            document_id=parsed.document_id,
            sections=[
                ResumeSection(name=s.name, content=s.content) for s in parsed.sections
            ],
            skills=[],  # skill extraction lands in Phase 3
        )
    )
