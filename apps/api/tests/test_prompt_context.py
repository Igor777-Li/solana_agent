from app.retrieval.prompt_context import (
    NO_CONTEXT_NOTICE,
    build_prompt_context,
    extract_sources,
)
from app.schemas.chat import RetrievedSource
from app.schemas.retrieval import DocumentChunk


def test_prompt_context_formats_sources_for_model_input() -> None:
    chunks = [
        DocumentChunk(
            chunk_id="pda-0",
            doc_id="pda",
            title="Program Derived Address",
            section="Core Concepts > PDA",
            url="https://solana.com/docs/core/pda",
            content="Program derived addresses are deterministic.",
        )
    ]

    context = build_prompt_context(chunks)

    assert "[Source 1]" in context
    assert "Title: Program Derived Address" in context
    assert "URL: https://solana.com/docs/core/pda" in context


def test_extract_sources_deduplicates_by_url_and_section() -> None:
    chunks = [
        DocumentChunk(
            chunk_id="pda-0",
            doc_id="pda",
            title="Program Derived Address",
            section="Core Concepts > PDA",
            url="https://solana.com/docs/core/pda",
            content="Program derived addresses are deterministic.",
        ),
        DocumentChunk(
            chunk_id="pda-1",
            doc_id="pda",
            title="Program Derived Address",
            section="Core Concepts > PDA",
            url="https://solana.com/docs/core/pda",
            content="Programs can derive them.",
        ),
    ]

    sources = extract_sources(chunks)

    assert sources == [
        RetrievedSource(
            title="Program Derived Address",
            section="Core Concepts > PDA",
            url="https://solana.com/docs/core/pda",
        )
    ]


def test_prompt_context_returns_guardrail_notice_when_no_chunks() -> None:
    assert build_prompt_context([]) == NO_CONTEXT_NOTICE
