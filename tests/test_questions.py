from collections.abc import Iterator
from uuid import UUID, uuid4

import anyio
import pytest
from fastapi.testclient import TestClient
from pydantic_ai import Agent, ModelMessage, ModelRequest, ModelResponse, TextPart, UserPromptPart
from pydantic_ai.conversation_store import InMemoryConversationStore
from pydantic_ai.models.function import AgentInfo, FunctionModel

from rag_project.api.dependencies import (
    get_agent,
    get_conversation_store,
    get_embedding_client,
    get_session,
)
from rag_project.main import app

client = TestClient(app)
ANSWER = "Dies ist eine TESTAntwort auf die Frage."

received: list[list[ModelMessage]] = []


def answer(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    received.append(messages)
    return ModelResponse(parts=[TextPart(ANSWER)])


def fail(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    raise RuntimeError("Simulierter TESTFehler beim Beantworten der Frage.")


@pytest.fixture
def store() -> InMemoryConversationStore:
    return InMemoryConversationStore()


@pytest.fixture(autouse=True)
def override_dependencies(store: InMemoryConversationStore) -> Iterator[None]:
    received.clear()
    app.dependency_overrides[get_session] = lambda: None
    app.dependency_overrides[get_embedding_client] = lambda: None
    app.dependency_overrides[get_agent] = lambda: Agent(FunctionModel(answer), instructions="x")
    app.dependency_overrides[get_conversation_store] = lambda: store
    yield
    app.dependency_overrides.clear()


def user_prompts(messages: list[ModelMessage]) -> list[str]:
    return [
        str(part.content)
        for message in messages
        if isinstance(message, ModelRequest)
        for part in message.parts
        if isinstance(part, UserPromptPart)
    ]


def test_valid_question() -> None:
    response = client.post("/questions", json={"question": "Warum ist die Banane krumm?"})
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == ANSWER
    assert body["sources"] == []
    UUID(body["conversation_id"])


def test_new_conversation_is_saved(store: InMemoryConversationStore) -> None:
    body = client.post("/questions", json={"question": "Frage 1"}).json()
    conversation = anyio.run(store.load, body["conversation_id"])
    assert conversation is not None
    assert user_prompts(conversation.messages) == ["Frage 1"]


def test_follow_up_question_receives_history() -> None:
    first = client.post("/questions", json={"question": "Frage 1"}).json()
    second = client.post(
        "/questions", json={"question": "Frage 2", "conversation_id": first["conversation_id"]}
    ).json()
    assert second["conversation_id"] == first["conversation_id"]
    assert user_prompts(received[-1]) == ["Frage 1", "Frage 2"]


def test_conversations_are_separate() -> None:
    client.post("/questions", json={"question": "Frage 1"})
    client.post("/questions", json={"question": "Frage 2", "conversation_id": str(uuid4())})
    assert user_prompts(received[-1]) == ["Frage 2"]


def test_rejects_empty_question() -> None:
    response = client.post("/questions", json={"question": ""})
    assert response.status_code == 422


def test_rejects_invalid_conversation_id() -> None:
    response = client.post("/questions", json={"question": "Frage", "conversation_id": "abc"})
    assert response.status_code == 422


def test_returns_500_on_agent_error(store: InMemoryConversationStore) -> None:
    app.dependency_overrides[get_agent] = lambda: Agent(FunctionModel(fail))
    response = client.post("/questions", json={"question": "Warum ist die Banane krumm?"})
    assert response.status_code == 500
    assert (
        response.json()["detail"]
        == "Ein unerwarteter Fehler ist aufgetreten. Versuchen Sie es bitte später erneut."
    )
    assert anyio.run(store.list_conversations) == []
