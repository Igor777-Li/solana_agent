from __future__ import annotations

from app.schemas.chat import RetrievedSource
from app.schemas.retrieval import DocumentChunk

NO_CONTEXT_NOTICE = (
    "No official Solana documentation context was retrieved.\n"
    "State that clearly, answer cautiously, and do not imply official "
    "documentation support where none was found."
)


def build_prompt_context(chunks: list[DocumentChunk], max_chars: int = 3500) -> str:
    if not chunks:
        return NO_CONTEXT_NOTICE

    parts: list[str] = []
    remaining = max_chars

    for index, chunk in enumerate(chunks, start=1):
        block = (
            f"[Source {index}]\n"
            f"Title: {chunk.title}\n"
            f"Section: {chunk.section}\n"
            f"URL: {chunk.url}\n"
            f"Content:\n{chunk.content.strip()}\n"
        )
        if len(block) > remaining:
            break
        parts.append(block)
        remaining -= len(block)

    return "\n".join(parts)


def extract_sources(chunks: list[DocumentChunk]) -> list[RetrievedSource]:
    seen: set[tuple[str, str]] = set()
    sources: list[RetrievedSource] = []
    for chunk in chunks:
        key = (chunk.url, chunk.section)
        if key in seen:
            continue
        seen.add(key)
        sources.append(
            RetrievedSource(
                title=chunk.title,
                section=chunk.section,
                url=chunk.url,
            )
        )
    return sources
