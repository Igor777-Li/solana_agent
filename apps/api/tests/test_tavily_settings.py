import pytest
from pydantic import ValidationError

from app.settings import Settings
from app.schemas.tools import ToolSearchResult


def test_settings_reads_tavily_values_from_env(monkeypatch) -> None:
    monkeypatch.setenv("TAVILY_API_KEY", "test-tavily-key")
    monkeypatch.setenv("TAVILY_MAX_RESULTS", "9")

    settings = Settings()

    assert settings.tavily_api_key == "test-tavily-key"
    assert settings.tavily_max_results == 9


def test_tool_search_result_preserves_source_type() -> None:
    result = ToolSearchResult(
        title="Solana status",
        url="https://status.solana.com",
        snippet="Network status page.",
        source_type="tavily_search",
    )

    assert result.source_type == "tavily_search"


def test_tool_search_result_rejects_blank_source_type() -> None:
    with pytest.raises(ValidationError):
        ToolSearchResult(
            title="Solana status",
            url="https://status.solana.com",
            snippet="Network status page.",
            source_type="   ",
        )
