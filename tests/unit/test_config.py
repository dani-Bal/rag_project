"""Tests for application configuration."""

import os
from pathlib import Path

import pytest

from rag_project.config import Settings, _get_config_path, get_settings


@pytest.fixture(autouse=True)
def mock_config_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mock the config related environment variables.

    Args:
        monkeypatch (pytest.MonkeyPatch): The monkeypatch helper for manipulating the current env.
    """
    monkeypatch.setattr(os, "environ", {})
    monkeypatch.setattr(Settings, "model_config", Settings.model_config | {"env_file": None})


def test_settings_defaults() -> None:
    """Settings provide safe defaults for local development."""
    settings = get_settings()

    assert settings.app_name == "rag-project"
    assert settings.debug is False
    assert settings.profile_name == "local_ollama"
    assert settings.db_host == "localhost"
    assert settings.db_name == "rag_project"
    assert settings.db_port == 5432
    assert settings.agent_timeout_seconds == 120
    assert settings.embedding_model_name.startswith("sentence-transformers/")
    assert settings.api_url_upload == "http://localhost:8000/documents/upload"


def test_profile_selection() -> None:
    """Test the explicit profile selection."""
    settings = get_settings(profile_name="gwdg")
    assert settings.profile_name == "gwdg"


def test_local_profile_is_usable_outside_docker() -> None:
    """The local profile points at host services and a repo-relative upload dir."""
    settings = get_settings(profile_name="local")

    assert settings.profile_name == "local"
    assert settings.db_host == "localhost"
    assert settings.llm_provider_url == "http://localhost:11434/v1"
    assert not settings.upload_dir.is_absolute()
    assert settings.api_url_questions == "http://localhost:8000/questions"


def test_docker_profile_uses_compose_service_names() -> None:
    """The docker profile addresses services on the compose network."""
    settings = get_settings(profile_name="docker")

    assert settings.profile_name == "docker"
    assert settings.db_host == "postgres"
    assert settings.llm_provider_url == "http://ollama:11434/v1"
    assert str(settings.upload_dir).startswith("/app/")
    assert settings.api_url_upload == "http://backend:8000/documents/upload"


def test_database_env_vars_override_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    """Database credentials from the environment take precedence over the profile."""
    monkeypatch.setenv("RAG_PROJECT_SETTINGS_PROFILE", "docker")
    monkeypatch.setenv("RAG_PROJECT_DB_PASSWORD", "from-env")

    settings = get_settings()

    assert settings.db_host == "postgres"
    assert settings.db_password == "from-env"


def test_config_loading_from_custom_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Test loading the config from a given path."""
    new_config_path = tmp_path / "new_config.toml"
    old_toml = _get_config_path().read_text()
    updated_toml = old_toml.replace(
        'app_name = "rag-project"', 'app_name = "new-app-name"', count=1
    )
    assert "new-app-name" in updated_toml
    new_config_path.write_text(updated_toml)
    new_settings = get_settings(config_path=str(new_config_path))
    assert new_settings.app_name == "new-app-name"


def test_settings_read_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings read values from the configured environment prefix."""
    monkeypatch.setenv("RAG_PROJECT_APP_NAME", "test-app")
    monkeypatch.setenv("RAG_PROJECT_DEBUG", "true")
    monkeypatch.setenv("RAG_PROJECT_SETTINGS_PROFILE", "gwdg")
    monkeypatch.setenv("RAG_PROJECT_LLM_PROVIDER_URL", "http://myprovider.com")
    monkeypatch.setenv("RAG_PROJECT_LLM_API_KEY", "mykey")
    monkeypatch.setenv("RAG_PROJECT_API_URL_UPLOAD", "http://myprovider.com/upload")

    settings = get_settings()

    assert settings.app_name == "test-app"
    assert settings.debug is True
    assert settings.llm_provider_url == "http://myprovider.com"
    assert settings.llm_api_key == "mykey"
    assert settings.api_url_upload == "http://myprovider.com/upload"


def test_load_setting_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAG_PROJECT_SETTINGS_PROFILE", "gwdg")
    settings = get_settings()
    assert settings.profile_name == "gwdg"
    assert settings.llm_provider_url == "https://chat-ai.academiccloud.de/v1"


def test_invalid_config_path_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(name="RAG_PROJECT_CONFIG_PATH", raising=False)
    nonexistent_path = tmp_path / "nonexistent.toml"
    assert not nonexistent_path.exists()
    with pytest.raises(FileNotFoundError):
        get_settings(config_path=str(nonexistent_path))


def test_invalid_profile_name_raises() -> None:
    with pytest.raises(ValueError):
        get_settings(profile_name="does_not_exist")
