from __future__ import annotations

import sqlite3
from pathlib import Path

from app.schemas.retrieval import DocumentChunk


def open_connection(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS document_chunks (
          chunk_id TEXT PRIMARY KEY,
          doc_id TEXT NOT NULL,
          title TEXT NOT NULL,
          section TEXT NOT NULL,
          url TEXT NOT NULL,
          content TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS document_chunks_fts USING fts5(
          chunk_id UNINDEXED,
          title,
          section,
          content,
          tokenize = 'unicode61'
        )
        """
    )
    conn.commit()


def reset_index(conn: sqlite3.Connection) -> None:
    conn.execute("DROP TABLE IF EXISTS document_chunks")
    conn.execute("DROP TABLE IF EXISTS document_chunks_fts")
    create_tables(conn)


def insert_chunks(conn: sqlite3.Connection, chunks: list[DocumentChunk]) -> None:
    conn.executemany(
        """
        INSERT INTO document_chunks (chunk_id, doc_id, title, section, url, content)
        VALUES (:chunk_id, :doc_id, :title, :section, :url, :content)
        """,
        [chunk.model_dump() for chunk in chunks],
    )
    conn.executemany(
        """
        INSERT INTO document_chunks_fts (chunk_id, title, section, content)
        VALUES (:chunk_id, :title, :section, :content)
        """,
        [chunk.model_dump() for chunk in chunks],
    )
    conn.commit()
