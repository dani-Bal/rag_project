"""Application configuration loaded from environment variables."""

from pathlib import Path

from pydantic import Field, PositiveInt, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed settings for the application scaffold."""

    vector_length: PositiveInt = Field(description="Number of elements in the vector")
    app_name: str = "rag-project"
    debug: bool = False

    API_URL_upload: str = Field(default="http://backend:8000/documents/upload")
    API_URL_questions: str = Field(default="http://backend:8000/questions")

    db_host: str = Field("localhost", validation_alias="DB_HOST")
    db_port: int = Field(5432, validation_alias="DB_PORT")
    db_name: str = Field(validation_alias="DB_NAME")
    db_user: str = Field(validation_alias="DB_USER")
    db_password: str = Field(validation_alias="DB_PASSWORD")

    upload_dir: Path = Path("data/local/uploads")
    max_file_size: int = 20 * 1024 * 1024  # 20 MB

    model_config = SettingsConfigDict(
        env_prefix="RAG_PROJECT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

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
    phoenix_collector_endpoint: str | None = Field(
        None,
        description="Basisadresse von Phoenix, z.B. http://phoenix:6006. Wenn nicht gesetzt, ist das Tracing aus.",
    )

    phoenix_project_name: str = Field(
        "rag-project",
        description="Name des Projekts in der Phoenix-Oberfläche, unter dem die Traces erscheinen",
    )

    metadata_llm_enabled: bool = Field(
        default=False,
        description="PDF-Metadaten optional per LLM ergänzen (deaktiviert: nur native PDF-Metadaten)",
    )
    metadata_llm_max_chars: int = Field(
        default=8000,
        description="Maximale Anzahl Zeichen des Dokumenttexts, die dem LLM übergeben werden",
    )
    metadata_llm_timeout_seconds: PositiveInt = Field(
        default=30,
        description="Maximale Wartezeit auf die LLM-Metadaten-Anreicherung",
    )


def get_settings() -> Settings:
    """Return application settings loaded from the current environment."""
    return Settings()  # pyright: ignore[reportCallIssue]
