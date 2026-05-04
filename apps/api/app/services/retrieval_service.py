from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from app.retrieval.search import search_chunks
from app.schemas.retrieval import DocumentChunk


@dataclass(slots=True)
class RetrievalService:
    conn: sqlite3.Connection

    def retrieve(self, query: str, limit: int = 5) -> list[DocumentChunk]:
        return search_chunks(self.conn, query, limit=limit)
