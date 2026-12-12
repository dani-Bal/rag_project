"""Application configuration loaded from environment variables."""

import os
import tomllib
from contextvars import ContextVar
from pathlib import Path
from typing import Any, Final

from pydantic import Field, PositiveInt, SecretStr
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

_PROFILE_KEY_NAME: Final[str] = "profiles"
_DEFAULT_PROFILE_KEY_NAME: Final[str] = "default_profile"

_requested_profile: ContextVar[str | None] = ContextVar("requested_profile", default=None)
_config_path: ContextVar[str | None] = ContextVar("config_path", default=None)


class Settings(BaseSettings):
    """Typed settings for the application scaffold."""

    model_config = SettingsConfigDict(
        env_prefix="RAG_PROJECT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    profile_name: str = Field(description="The name of the profile that is used.")
    vector_length: PositiveInt = Field(description="Number of elements in the vector")
    app_name: str = "rag-project"
    debug: bool = False

    api_url_upload: str = Field(default="http://backend:8000/documents/upload")
    api_url_questions: str = Field(default="http://backend:8000/questions")

    db_host: str = Field(default="localhost")
    db_port: int = Field(default=5432)
    db_name: str = Field(default="postgres")
    db_user: str = Field(default="postgres")
    db_password: str = Field(default="postgres_password")

    upload_dir: Path = Path("data/local/uploads")
    max_file_size: int = 20 * 1024 * 1024  # 20 MB

    llm_provider_url: str = Field(
        default="https://chat-ai.academiccloud.de/v1/",
    )

    llm_api_key: str = Field(
        default="",
    )

    llm_model_name: str = Field(
        default="gpt-3.5-turbo",
    )

    embedding_model_provider_url: str = Field(
        default="https://your-name-r-resource.cognitiveservices.azure.com/openai/v1/",
    )

    embedding_model_name: str = Field(
        default="your-selected-model-name",
    )

    embedding_model_api_key: SecretStr = Field(
        default=SecretStr(""),
    )

    agent_timeout_seconds: PositiveInt = Field(
        description="Wie lange darf der Agent maximal auf eine Antwort warten", default=120
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ):
        toml_source = CustomProfileTomlSource(
            settings_cls,
        )
        return init_settings, env_settings, dotenv_settings, toml_source


def get_settings(profile_name: str | None = None, config_path: str | None = None) -> Settings:
    """Return application settings loaded from the current environment."""
    profile_token = _requested_profile.set(profile_name)
    config_path_token = _config_path.set(config_path)
    try:
        return Settings()  # pyright: ignore[reportCallIssue]
    finally:
        _requested_profile.reset(profile_token)
        _config_path.reset(config_path_token)


def _get_config_path() -> Path:
    if (config_path := _config_path.get()) is not None:
        return Path(config_path)

    config_path = os.getenv("RAG_PROJECT_CONFIG_PATH")
    if config_path is not None:
        return Path(config_path)

    return Path(__file__).parent.parent.parent / "settings.toml"


def load_config(config_path: str | Path, profile_name: str | None = None) -> Settings:
    config_path = Path(config_path)
    config_raw = tomllib.loads(config_path.read_text())
    profile_name = _requested_profile.get()
    profile_name = (
        profile_name if profile_name is not None else config_raw[_DEFAULT_PROFILE_KEY_NAME]
    )
    if not isinstance(profile_name, str):
        raise TypeError(f"Profile name must be of type str but is of type {type(profile_name)}")
    profile = load_profile(profile_name=profile_name, config_raw=config_raw)
    common_config = {
        config_name: config_val
        for config_name, config_val in config_raw.items()
        if config_name != _PROFILE_KEY_NAME
    }
    merged_config = common_config | profile
    return Settings(**merged_config, profile_name=profile_name)


def load_profile(profile_name: str, config_raw: dict[str, Any]) -> dict[str, Any]:
    profile = config_raw["profiles"].get(profile_name)
    if profile is None:
        existing_profiles = ", ".join(config_raw["profiles"])
        raise ValueError(
            f"Profile {profile_name} does not exist! Existing profiles are {existing_profiles}"
        )
    return profile


class CustomProfileTomlSource(PydanticBaseSettingsSource):
    def __init__(self, settings_cls: type[BaseSettings]):
        super().__init__(settings_cls)

    def get_field_value(self, field: Any, field_name: str) -> tuple[Any, str, bool]:
        # placeholder to satisfy the interface requirements
        raise NotImplementedError

    def __call__(self) -> dict[str, Any]:
        config_path = _get_config_path()
        config_raw = tomllib.loads(config_path.read_text())
        _profile_name = _requested_profile.get()
        profile_name = (
            _profile_name
            if _profile_name is not None
            else os.getenv("RAG_PROJECT_SETTINGS_PROFILE")
        )
        profile_name = (
            profile_name if profile_name is not None else config_raw[_DEFAULT_PROFILE_KEY_NAME]
        )
        if not isinstance(profile_name, str):
            raise TypeError(f"Profile name must be of type str but is of type {type(profile_name)}")
        profile = load_profile(profile_name=profile_name, config_raw=config_raw)
        common_config = {
            config_name: config_val
            for config_name, config_val in config_raw.items()
            if config_name != _PROFILE_KEY_NAME
        }
        # Profile values override shared TOML values.
        merged_config = common_config | profile | {"profile_name": profile_name}

        return merged_config
