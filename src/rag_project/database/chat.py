"""Persist and load the chat history of a conversation."""

from uuid import UUID

from pydantic_ai import ModelMessage, ModelMessagesTypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from rag_project.database.models import ChatTurn


def load_history(session: Session, conversation_id: UUID, max_turns: int) -> list[ModelMessage]:
    """Return the messages of the last ``max_turns`` turns, oldest first."""
    rows = session.scalars(
        select(ChatTurn.messages)
        .where(ChatTurn.conversation_id == conversation_id)
        .order_by(ChatTurn.id.desc())
        .limit(max_turns)
    ).all()
    return ModelMessagesTypeAdapter.validate_python([m for row in reversed(rows) for m in row])


def save_turn(session: Session, conversation_id: UUID, messages: list[ModelMessage]) -> None:
    """Store the messages of one agent run as a new turn."""
    payload = ModelMessagesTypeAdapter.dump_python(messages, mode="json")
    session.add(ChatTurn(conversation_id=conversation_id, messages=payload))
    session.commit()
