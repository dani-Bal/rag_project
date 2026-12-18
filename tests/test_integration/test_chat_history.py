import os
from collections.abc import AsyncIterator
from uuid import uuid4

import asyncpg
import pytest
from pydantic_ai import Agent, Conversation, ModelMessage, ModelRequest, UserPromptPart
from pydantic_ai.models.test import TestModel
from pydantic_ai_harness.conversation_store import PostgresConversationStore

pytestmark = [pytest.mark.integration, pytest.mark.anyio]

agent = Agent(TestModel(custom_output_text="Antwort"), instructions="x")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def store() -> AsyncIterator[PostgresConversationStore]:
    async with asyncpg.create_pool(
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        database=os.environ["DB_NAME"],
    ) as pool:
        yield PostgresConversationStore(pool, table="chat")  # pyright: ignore[reportArgumentType]


async def ask(store: PostgresConversationStore, conversation_id: str, question: str) -> None:
    conversation = await store.load(conversation_id, limit=2) or Conversation(
        conversation_id=conversation_id
    )
    await store.save(await agent.run(question, conversation=conversation))


def user_prompts(messages: list[ModelMessage]) -> list[str]:
    return [
        str(part.content)
        for message in messages
        if isinstance(message, ModelRequest)
        for part in message.parts
        if isinstance(part, UserPromptPart)
    ]


async def test_round_trip(store: PostgresConversationStore) -> None:
    result = await agent.run("Frage 1")
    await store.save(result)
    loaded = await store.load(result.conversation.conversation_id)
    assert loaded is not None
    assert loaded.messages == result.all_messages()


async def test_limit_returns_last_messages_but_keeps_all(store: PostgresConversationStore) -> None:
    conversation_id = str(uuid4())
    for question in ["Frage 1", "Frage 2", "Frage 3"]:
        await ask(store, conversation_id, question)

    recent = await store.load(conversation_id, limit=2)
    everything = await store.load(conversation_id)

    assert recent is not None and everything is not None
    assert user_prompts(recent.messages) == ["Frage 3"]
    assert user_prompts(everything.messages) == ["Frage 1", "Frage 2", "Frage 3"]


async def test_unknown_conversation_is_none(store: PostgresConversationStore) -> None:
    await ask(store, str(uuid4()), "Frage 1")
    assert await store.load(str(uuid4())) is None
