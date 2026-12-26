import logging
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from openai import OpenAI
from pydantic import BaseModel, Field
from pydantic_ai import Agent, Conversation
from pydantic_ai.conversation_store import ConversationStore
from sqlalchemy.orm import Session

from rag_project.agent.models import AgentContext
from rag_project.api.dependencies import (
    get_agent,
    get_conversation_store,
    get_embedding_client,
    get_session,
)
from rag_project.config import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/questions", tags=["Questions"])


class QuestionRequest(BaseModel):
    # ... bedeutet Pflichtfeld, min_length=1 bedeutet, dass die Frage mindestens 1 Zeichen lang sein muss
    question: str = Field(..., min_length=1)
    conversation_id: UUID | None = None  # None = neue Unterhaltung starten


class QuestionResponse(BaseModel):
    answer: str
    sources: list[str]
    conversation_id: UUID


@router.post(
    "",
    responses={
        500: {
            "description": "Verarbeitung der Frage fehlgeschlagen. Bitte versuchen Sie es erneut."
        }
    },
)
async def ask_question(
    request: QuestionRequest,
    session: Annotated[Session, Depends(get_session)],
    agent: Annotated[Agent, Depends(get_agent)],
    embedding_client: Annotated[OpenAI, Depends(get_embedding_client)],
    store: Annotated[ConversationStore, Depends(get_conversation_store)],
) -> QuestionResponse:
    settings = get_settings()
    conversation_id = str(request.conversation_id or uuid4())

    try:
        context = AgentContext(
            session=session,
            embedding_client=embedding_client,
            embedding_model_name=settings.embedding_model_name,
        )
        conversation = await store.load(
            conversation_id, limit=settings.chat_history_max_messages
        ) or Conversation(conversation_id=conversation_id)
        result = await agent.run(
            request.question,
            conversation=conversation,
            deps=context,
            model_settings={"timeout": settings.agent_timeout_seconds},
        )
        await store.save(result)

    except Exception as exc:
        logger.exception("Fehler beim beantworten der Frage")
        raise HTTPException(
            status_code=500,
            detail="Ein unerwarteter Fehler ist aufgetreten. Versuchen Sie es bitte später erneut.",
        ) from exc
    return QuestionResponse(answer=result.output, sources=[], conversation_id=UUID(conversation_id))
