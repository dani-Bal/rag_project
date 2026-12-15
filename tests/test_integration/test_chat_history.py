import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from pydantic_ai import Agent, ModelRequest, UserPromptPart
from pydantic_ai.models.test import TestModel
from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.orm import Session

from rag_project.database.chat import load_history, save_turn
from rag_project.database.database import bootstrap_database

pytestmark = pytest.mark.integration

agent = Agent(TestModel(custom_output_text="Antwort"), instructions="x")


@pytest.fixture(scope="module")
def engine_for_testing() -> Iterator[Engine]:
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        database=os.environ["DB_NAME"],
    )
    engine = create_engine(url=database_url)
    bootstrap_database(engine=engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine_for_testing: Engine) -> Iterator[Session]:
    with Session(engine_for_testing) as session:
        yield session


def test_round_trip(session: Session) -> None:
    conversation_id = uuid4()
    messages = agent.run_sync("Frage 1").new_messages()
    save_turn(session, conversation_id, messages)
    assert load_history(session, conversation_id, max_turns=10) == messages


def test_keeps_only_last_turns(session: Session) -> None:
    conversation_id = uuid4()
    for question in ["Frage 1", "Frage 2", "Frage 3"]:
        save_turn(session, conversation_id, agent.run_sync(question).new_messages())

    history = load_history(session, conversation_id, max_turns=2)

    prompts = [
        p.content
        for m in history
        if isinstance(m, ModelRequest)
        for p in m.parts
        if isinstance(p, UserPromptPart)
    ]
    assert prompts == ["Frage 2", "Frage 3"]
    assert isinstance(history[0], ModelRequest)


def test_conversations_are_separate(session: Session) -> None:
    first, second = uuid4(), uuid4()
    save_turn(session, first, agent.run_sync("Frage 1").new_messages())
    assert load_history(session, second, max_turns=10) == []
