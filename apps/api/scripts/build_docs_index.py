from __future__ import annotations

from app.retrieval.chunker import chunk_document
from app.retrieval.loader import load_source_documents
from app.retrieval.store import insert_chunks, open_connection, reset_index
from app.settings import Settings


def main() -> None:
    settings = Settings()
    documents = load_source_documents(settings.docs_raw_dir)
    chunks = [chunk for document in documents for chunk in chunk_document(document)]

    conn = open_connection(settings.docs_db_path)
    reset_index(conn)
    insert_chunks(conn, chunks)

    print(f"Loaded {len(documents)} documents from {settings.docs_raw_dir}")
    print(f"Generated {len(chunks)} chunks")
    print(f"Rebuilt SQLite FTS index at {settings.docs_db_path}")


if __name__ == "__main__":
    main()
