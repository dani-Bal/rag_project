import logging
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel
from pypdf.errors import PdfReadError
from sqlalchemy.orm import Session

from rag_project.api.dependencies import get_session
from rag_project.config import get_settings
from rag_project.database.database import ChunkingStrategy, insert_document
from rag_project.database.process_pdf import process_pdf
from rag_project.ingestion.metadata.llm import enrich_metadata

logger = logging.getLogger(__name__)
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".markdown"}

router = APIRouter(prefix="/documents", tags=["Documents"])


class UploadResponse(BaseModel):
    document_id: str
    filename: str | None
    size_bytes: int


@router.post(
    "/upload",
    status_code=201,
    responses={
        400: {"description": "Die hochgeladene Datei ist leer"},
        413: {"description": "Die Datei ist größer als 20 MB"},
        415: {
            "description": "Dateityp nicht zulässig. Zulässige Dateitypen sind: PDF, DOCX, TXT und Markdown"
        },
        422: {
            "description": "Die Datei konnte nicht verarbeitet werden. Beispielsweise, weil sie beschädigt ist oder Text nicht lesbar ist."
        },
        500: {
            "description": "Bei der Verarbeitung der Datei ist ein unerwarteter Fehler aufgetreten. Versuchen Sie es später erneut.",
        },
    },
)
def upload_document(
    file: UploadFile, session: Annotated[Session, Depends(get_session)]
) -> UploadResponse:
    settings = get_settings()
    extension = Path(file.filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Der hochgeladene Dateityp ist unzulässig. Zulässige Dateitypen sind: PDF, DOCX, TXT und MARKDOWN {sorted(ALLOWED_EXTENSIONS)}",
        )
    content = file.file.read(settings.max_file_size + 1)
    if not content:
        raise HTTPException(
            status_code=400,
            detail="Die hochgeladene Datei ist leer. Bitte laden Sie eine Datei mit Inhalt hoch",
        )
    if len(content) > settings.max_file_size:
        raise HTTPException(
            status_code=413,
            detail=f"Die hochgeladene Datei ist zu groß. Bitte laden Sie eine kleinere Datei hoch {settings.max_file_size // (1024 * 1024)} MB",
        )
    if extension == ".pdf":
        try:
            processed_document = process_pdf(content, filename=file.filename)
            processed_document.metadata = enrich_metadata(
                processed_document.metadata, processed_document.content
            )
            insert_document(
                session=session,
                document=processed_document,
                strategy=ChunkingStrategy.FIXED_SIZE,
                document_name=file.filename or "",
            )
            session.commit()
        except (ValueError, PdfReadError) as exc:
            raise HTTPException(
                status_code=422,
                detail="Die Datei konnte nicht verarbeitet werden, da sie keinen lesbaren Text enthält oder die Datei beschädigt ist. Versuchen Sie eine andere Datei hochzuladen!",
            ) from exc
        except Exception as exc:
            logger.exception("Beim Verarbeiten des Uploads ist ein Fehler aufgetreten.")
            raise HTTPException(
                status_code=500,
                detail="Es ist ein unerwarteter Fehler aufgetreten. Bitte versuchen Sie es später erneut",
            ) from exc
    document_id = str(uuid4())
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    target = settings.upload_dir / f"{document_id}{extension}"
    target.write_bytes(content)
    return UploadResponse(document_id=document_id, filename=file.filename, size_bytes=len(content))
