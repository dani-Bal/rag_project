from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy.orm import Session

from rag_project.database.database import engine
from rag_project.database.models import Document

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


class DocumentResponse(BaseModel):
    id: int
    filename: str


@router.get("/", response_model=list[DocumentResponse])
async def get_documents() -> list[DocumentResponse]:

    with Session(engine) as session:
        documents = session.query(Document).all()

        return [
            DocumentResponse(
                id=document.id,
                filename=document.filename,
            )
            for document in documents
        ]
