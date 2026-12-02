"""Tests for application configuration."""

import logging
from unittest.mock import MagicMock, patch

import pytest
from pydantic_ai import Agent
from sqlalchemy import create_engine

from rag_project.config import Settings


@pytest.fixture(autouse=True)
def mock_config_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mock the config related environment variables.

    Args:
        monkeypatch (pytest.MonkeyPatch): The monkeypatch helper for manipulating the current env.
    """
    monkeypatch.setenv("DB_NAME", "test_database")
    monkeypatch.setenv("DB_USER", "test_user")
    monkeypatch.setenv("DB_PASSWORD", "test_password")
    monkeypatch.setenv("RAG_PROJECT_VECTOR_LENGTH", "384")
    monkeypatch.setenv("RAG_PROJECT_LLM_PROVIDER_URL", "http://mock.llm.prover.com")
    monkeypatch.setenv("RAG_PROJECT_LLM_MODEL_NAME", "mock_model")
    monkeypatch.setenv(
        "RAG_PROJECT_DATABASE_URL", "postgresql://rag_user:rag_password@postgres:5432/rag_project"
    )
    monkeypatch.setenv("RAG_PROJECT_EMBEDDING_MODEL_NAME", "mock_embedding_model")

    # disable loading settings from .env file to isolate tests from local developer's .env file
    # and make any inconsistencies visible as early as possible
    monkeypatch.setattr(Settings, "model_config", Settings.model_config | {"env_file": None})


def test_settings_defaults() -> None:
    """Settings provide safe defaults for local development."""
    settings = Settings()  # pyright: ignore[reportCallIssue]

    assert settings.app_name == "rag-project"
    assert settings.debug is False


def test_settings_read_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings read values from the configured environment prefix."""
    monkeypatch.setenv("RAG_PROJECT_APP_NAME", "test-app")
    monkeypatch.setenv("RAG_PROJECT_DEBUG", "true")

    settings = Settings()  # pyright: ignore[reportCallIssue]

    assert settings.app_name == "test-app"
    assert settings.debug is True


def test_settings_agent_timeout_default() -> None:
    settings = Settings()  # pyright: ignore[reportCallIssue]
    assert settings.agent_timeout_seconds == 120


def test_settings_agent_timeout_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAG_PROJECT_AGENT_TIMEOUT_SECONDS", "30")
    settings = Settings()  # pyright: ignore[reportCallIssue]
    assert settings.agent_timeout_seconds == 30


def test_main_logs_startup(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The application entry point logs its startup configuration."""
    import rag_project.main as rag_project_main

    with (
        patch.object(rag_project_main, "create_engine") as mocked_db_engine_factory,
        patch.object(rag_project_main, "build_agent") as mocked_agent_factory,
    ):
        caplog.set_level(logging.INFO, logger="rag_project.main")
        mocked_db_engine_factory.return_value = create_engine("sqlite:///:memory:")
        mocked_agent = MagicMock(spec=Agent)
        mocked_agent_factory.return_value = mocked_agent
        mocked_agent.run_sync.return_value = "Mocked answer by mocked agent"

        with patch("builtins.input") as mocked_input:
            mocked_input.side_effect = KeyboardInterrupt
            with pytest.raises(KeyboardInterrupt):
                rag_project_main.main()

        assert "Starting rag-project (debug=False)" in caplog.text
