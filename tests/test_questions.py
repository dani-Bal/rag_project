from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic_ai import Agent, ModelMessage, ModelRequest, ModelResponse, TextPart, UserPromptPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from rag_project.api import questions
from rag_project.api.dependencies import get_agent, get_embedding_client, get_session
from rag_project.main import app

client = TestClient(app)
ANSWER = "Dies ist eine TESTAntwort auf die Frage."


class FakeStore:
    """In-memory replacement for load_history/save_turn."""

    def __init__(self) -> None:
        self.turns: dict[UUID, list[list[ModelMessage]]] = {}

    def load_history(
        self, session: object, conversation_id: UUID, max_turns: int
    ) -> list[ModelMessage]:
        return [m for turn in self.turns.get(conversation_id, [])[-max_turns:] for m in turn]

    def save_turn(
        self, session: object, conversation_id: UUID, messages: list[ModelMessage]
    ) -> None:
        self.turns.setdefault(conversation_id, []).append(list(messages))


received: list[list[ModelMessage]] = []


def answer(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    received.append(messages)
    return ModelResponse(parts=[TextPart(ANSWER)])


def fail(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    raise RuntimeError("Simulierter TESTFehler beim Beantworten der Frage.")


@pytest.fixture
def store(monkeypatch: pytest.MonkeyPatch) -> FakeStore:
    fake = FakeStore()
    monkeypatch.setattr(questions, "load_history", fake.load_history)
    monkeypatch.setattr(questions, "save_turn", fake.save_turn)
    return fake


@pytest.fixture(autouse=True)
def override_dependencies(store: FakeStore) -> Iterator[None]:
    received.clear()
    app.dependency_overrides[get_session] = lambda: None
    app.dependency_overrides[get_embedding_client] = lambda: None
    app.dependency_overrides[get_agent] = lambda: Agent(FunctionModel(answer), instructions="x")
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


def test_new_conversation_is_saved(store: FakeStore) -> None:
    body = client.post("/questions", json={"question": "Frage 1"}).json()
    conversation_id = UUID(body["conversation_id"])
    assert list(store.turns) == [conversation_id]
    assert user_prompts(store.turns[conversation_id][0]) == ["Frage 1"]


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


def test_returns_500_on_agent_error(store: FakeStore) -> None:
    app.dependency_overrides[get_agent] = lambda: Agent(FunctionModel(fail))
    response = client.post("/questions", json={"question": "Warum ist die Banane krumm?"})
    assert response.status_code == 500
    assert (
        response.json()["detail"]
        == "Ein unerwarteter Fehler ist aufgetreten. Versuchen Sie es bitte später erneut."
    )
    assert store.turns == {}
