from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterable

from app.schemas.retrieval import DocumentChunk

STOPWORDS = {
    "a",
    "an",
    "and",
    "do",
    "does",
    "explain",
    "for",
    "how",
    "in",
    "is",
    "me",
    "of",
    "on",
    "solana",
    "tell",
    "the",
    "to",
    "what",
    "when",
    "where",
    "why",
}

ALIASES = {
    "ata": ["associated", "token", "account"],
    "cpi": ["cross", "program", "invocation"],
    "pda": ["program", "derived", "address"],
    "rpc": ["rpc", "account", "transaction"],
}


def extract_query_terms(query: str) -> list[str]:
    return [
        token
        for token in re.findall(r"[a-z0-9_]+", query.lower())
        if token and token not in STOPWORDS
    ]


def normalize_query(query: str) -> str:
    tokens = extract_query_terms(query)
    expanded_tokens: list[str] = []
    for token in tokens:
        expanded_tokens.append(token)
        expanded_tokens.extend(ALIASES.get(token, []))

    deduped_tokens = list(dict.fromkeys(expanded_tokens))
    return " OR ".join(deduped_tokens)


def _contains_term(text: str, term: str) -> bool:
    return re.search(rf"\b{re.escape(term)}\b", text) is not None


def score_chunk(chunk: DocumentChunk, query_terms: list[str]) -> int:
    score = 0
    title = chunk.title.lower()
    section = chunk.section.lower()
    content = chunk.content.lower()

    for term in query_terms:
        if _contains_term(title, term):
            score += 12
        if _contains_term(section, term):
            score += 9
        if _contains_term(content, term):
            score += 3

        alias_terms = ALIASES.get(term, [])
        if alias_terms and all(alias in title for alias in alias_terms):
            score += 10
        if alias_terms and all(alias in section for alias in alias_terms):
            score += 7

    return score


def dedupe_chunks(chunks: Iterable[DocumentChunk]) -> list[DocumentChunk]:
    seen: set[str] = set()
    deduped: list[DocumentChunk] = []
    for chunk in chunks:
        if chunk.chunk_id in seen:
            continue
        seen.add(chunk.chunk_id)
        deduped.append(chunk)
    return deduped


def search_chunks(
    conn: sqlite3.Connection,
    query: str,
    limit: int = 5,
) -> list[DocumentChunk]:
    query_terms = extract_query_terms(query)
    normalized = normalize_query(query)
    if not normalized:
        return []

    rows = conn.execute(
        """
        SELECT
            dc.chunk_id,
            dc.doc_id,
            dc.title,
            dc.section,
            dc.url,
            dc.content,
            bm25(document_chunks_fts) AS rank
        FROM document_chunks_fts fts
        JOIN document_chunks dc ON dc.chunk_id = fts.chunk_id
        WHERE document_chunks_fts MATCH ?
        ORDER BY rank
        LIMIT ?
        """,
        (normalized, max(limit * 4, 10)),
    ).fetchall()

    ranked_chunks = sorted(
        (
            (
                score_chunk(
                    chunk := DocumentChunk.model_validate(dict(row)), query_terms
                ),
                float(row["rank"]),
                chunk,
            )
            for row in rows
        ),
        key=lambda item: (-item[0], item[1]),
    )

    if any(score > 0 for score, _, _ in ranked_chunks):
        ranked_chunks = [item for item in ranked_chunks if item[0] > 0]
        top_score = ranked_chunks[0][0]
        min_score = max(3, int(top_score * 0.5))
        ranked_chunks = [item for item in ranked_chunks if item[0] >= min_score]

    return dedupe_chunks([chunk for _, _, chunk in ranked_chunks])[:limit]
