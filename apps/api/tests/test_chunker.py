from app.retrieval.chunker import chunk_document
from app.schemas.retrieval import SourceDocument


def test_chunk_document_splits_markdown_sections() -> None:
    document = SourceDocument(
        doc_id="pda",
        title="Program Derived Address",
        url="https://solana.com/docs/core/pda",
        section="Core Concepts > PDA",
        content="""
# Program Derived Address

Program derived addresses are deterministic.

## Why it matters

PDAs let programs sign in specific flows.
""".strip(),
    )

    chunks = chunk_document(document)

    assert len(chunks) == 2
    assert chunks[0].chunk_id == "pda-0"
    assert chunks[0].section == "Core Concepts > PDA > Program Derived Address"
    assert "deterministic" in chunks[0].content
    assert chunks[1].section == "Core Concepts > PDA > Why it matters"
