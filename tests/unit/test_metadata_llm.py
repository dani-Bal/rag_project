"""Tests for optional LLM metadata enrichment (Phase 5)."""

from collections.abc import Callable
from typing import cast

import pytest

from rag_project.config import Settings, get_settings
from rag_project.database.metadata import Metadata
from rag_project.ingestion.metadata import llm
from rag_project.ingestion.metadata.llm import MetadataSuggestion, enrich_metadata

CONTENT = "Some document text about databases."


def _settings(**overrides: object) -> Settings:
    """Return the test settings with Phase 5 overrides applied."""
    defaults: dict[str, object] = {
        "metadata_llm_enabled": True,
        "metadata_llm_max_chars": 8000,
        "llm_model_name": "test-model",
    }
    defaults.update(overrides)
    return get_settings().model_copy(update=defaults)


@pytest.fixture
def use_settings(monkeypatch: pytest.MonkeyPatch) -> Callable[..., Settings]:
    """Patch the enrichment module's settings with ``_settings(**overrides)``."""

    def apply(**overrides: object) -> Settings:
        settings = _settings(**overrides)
        monkeypatch.setattr(llm, "get_settings", lambda: settings)
        return settings

    return apply


def _metadata(**overrides: object) -> Metadata:
    values: dict[str, object] = {"title": None, "sources": {}}
    values.update(overrides)
    return Metadata(**values)  # type: ignore[arg-type]


def _suggesting(suggestion: MetadataSuggestion) -> Callable[[str], MetadataSuggestion | None]:
    """Return a ``suggest_metadata`` stand-in that always answers ``suggestion``."""

    def suggest(content: str) -> MetadataSuggestion | None:
        return suggestion

    return suggest


def test_disabled_keeps_metadata_and_never_calls_model(
    use_settings: Callable[..., Settings], monkeypatch: pytest.MonkeyPatch
) -> None:
    use_settings(metadata_llm_enabled=False)

    def explode(content: str) -> MetadataSuggestion | None:
        raise AssertionError("suggest_metadata must not run when disabled")

    monkeypatch.setattr(llm, "suggest_metadata", explode)
    metadata = _metadata(title=None)

    result = enrich_metadata(metadata, CONTENT)

    assert result is metadata
    assert result.title is None
    assert result.sources == {}


def test_fills_missing_fields_with_llm_provenance(
    use_settings: Callable[..., Settings], monkeypatch: pytest.MonkeyPatch
) -> None:
    use_settings()
    monkeypatch.setattr(
        llm,
        "suggest_metadata",
        _suggesting(
            MetadataSuggestion(
                title="Database Systems", authors=["Alice", "Bob"], keywords=["sql", "index"]
            )
        ),
    )

    result = enrich_metadata(_metadata(), CONTENT)

    assert result.title == "Database Systems"
    assert result.author == "Alice, Bob"
    assert result.keywords == "sql, index"
    assert result.sources == {
        "title": "llm:test-model",
        "author": "llm:test-model",
        "keywords": "llm:test-model",
    }
    assert result.extra is not None
    raw_suggestion = cast("dict[str, object]", result.extra["llm"])
    assert raw_suggestion["title"] == "Database Systems"


def test_failed_suggestion_leaves_metadata_untouched(
    use_settings: Callable[..., Settings], monkeypatch: pytest.MonkeyPatch
) -> None:
    use_settings()
    monkeypatch.setattr(llm, "suggest_metadata", _suggesting(MetadataSuggestion()))
    metadata = _metadata(title="Filename Title", sources={"title": "filename"})

    result = enrich_metadata(metadata, CONTENT)

    assert result is metadata
    assert result.title == "Filename Title"
    assert result.sources == {"title": "filename"}
    assert result.extra is None


@pytest.mark.parametrize("source", ["xmp", "info", "outline"])
def test_native_sources_are_never_overwritten(
    use_settings: Callable[..., Settings], monkeypatch: pytest.MonkeyPatch, source: str
) -> None:
    use_settings()
    monkeypatch.setattr(
        llm, "suggest_metadata", _suggesting(MetadataSuggestion(title="Model Title"))
    )
    metadata = _metadata(title="Native Title", sources={"title": source})

    result = enrich_metadata(metadata, CONTENT)

    assert result.title == "Native Title"
    assert result.sources == {"title": source}


@pytest.mark.parametrize("source", ["filename", "first_page"])
def test_weak_sources_are_replaced_and_output_is_normalised(
    use_settings: Callable[..., Settings], monkeypatch: pytest.MonkeyPatch, source: str
) -> None:
    use_settings()
    monkeypatch.setattr(
        llm,
        "suggest_metadata",
        _suggesting(MetadataSuggestion(title="Model\x00  Title", authors=["Alice\nSmith"])),
    )
    metadata = _metadata(title="weak title", sources={"title": source})

    result = enrich_metadata(metadata, CONTENT)

    assert result.title == "Model Title"
    assert result.author == "Alice Smith"
    assert result.sources == {"title": "llm:test-model", "author": "llm:test-model"}


def test_unreachable_provider_degrades_silently(
    use_settings: Callable[..., Settings],
) -> None:
    """The real ``suggest_metadata`` swallows provider errors; no mock involved."""
    use_settings(
        llm_provider_url="http://127.0.0.1:1/v1",
        llm_api_key="test-key",
        metadata_llm_timeout_seconds=1,
    )
    metadata = _metadata(title="Filename Title", sources={"title": "filename"})

    result = enrich_metadata(metadata, CONTENT)

    assert result is metadata
    assert result.title == "Filename Title"
    assert result.sources == {"title": "filename"}


def test_missing_credentials_degrades_silently(
    use_settings: Callable[..., Settings],
) -> None:
    """Building the client can fail too (CI has no ``LLM_API_KEY``); must not raise."""
    use_settings(llm_api_key="")
    metadata = _metadata(title="Filename Title", sources={"title": "filename"})

    result = enrich_metadata(metadata, CONTENT)

    assert result is metadata
    assert result.title == "Filename Title"
    assert result.sources == {"title": "filename"}


def test_blank_content_skips_the_model(use_settings: Callable[..., Settings]) -> None:
    use_settings()

    # The guard returns before the agent is built, so no provider is needed.
    assert llm.suggest_metadata("") is None
    assert llm.suggest_metadata("   \n ") is None
