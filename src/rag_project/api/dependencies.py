from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from functools import lru_cache

import asyncpg
from fastapi import FastAPI, Request
from openai import OpenAI
from pydantic_ai import Agent
from pydantic_ai.conversation_store import ConversationStore
from pydantic_ai_harness.conversation_store import PostgresConversationStore
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session, sessionmaker

from rag_project.agent.agent import build_agent
from rag_project.config import get_settings
from rag_project.database.database import bootstrap_database


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    settings = get_settings()
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
    )
    engine = create_engine(database_url)
    bootstrap_database(engine)
    return sessionmaker(engine)


def get_session() -> Iterator[Session]:
    factory = get_session_factory()
    with factory() as session:
        yield session


@lru_cache
def get_agent() -> Agent:
    return build_agent()


@lru_cache
def get_embedding_client() -> OpenAI:
    settings = get_settings()
    return OpenAI(base_url=settings.llm_provider_url, api_key=settings.llm_api_key)


@asynccontextmanager
async def conversation_store_lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Open the asyncpg pool for the conversation store for the lifetime of the app."""
    settings = get_settings()
    async with asyncpg.create_pool(
        user=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
    ) as pool:
        # Creates the tables chat_conv_* on first use, no migration needed.
        # asyncpg's type stubs don't match the store's pool protocol, hence the ignore.
        store = PostgresConversationStore(pool, table="chat")  # pyright: ignore[reportArgumentType]
        app.state.conversation_store = store
        yield


def get_conversation_store(request: Request) -> ConversationStore:
    return request.app.state.conversation_store
