from pathlib import Path

from app.retrieval.search import normalize_query, search_chunks
from app.retrieval.store import create_tables, insert_chunks, open_connection
from app.schemas.retrieval import DocumentChunk


def test_normalize_query_expands_known_aliases() -> None:
    normalized = normalize_query("What is an ATA and CPI on Solana?")

    assert "ata" in normalized
    assert "associated" in normalized
    assert "token" in normalized
    assert "cpi" in normalized
    assert "cross" in normalized


def test_normalize_query_strips_punctuation() -> None:
    normalized = normalize_query("Explain CPI on Solana.")

    assert "." not in normalized
    assert "cpi" in normalized


def test_search_chunks_returns_relevant_results(tmp_path: Path) -> None:
    db_path = tmp_path / "solana_docs.db"
    conn = open_connection(db_path)
    create_tables(conn)
    insert_chunks(
        conn,
        [
            DocumentChunk(
                chunk_id="pda-0",
                doc_id="pda",
                title="Program Derived Address",
                section="Core Concepts > PDA",
                url="https://solana.com/docs/core/pda",
                content=(
                    "Program derived addresses are deterministic account " "addresses."
                ),
            ),
            DocumentChunk(
                chunk_id="accounts-0",
                doc_id="accounts",
                title="Accounts",
                section="Core Concepts > Accounts",
                url="https://solana.com/docs/core/accounts",
                content="Accounts store data and lamports on chain.",
            ),
        ],
    )

    matches = search_chunks(conn, "What is a PDA?", limit=2)

    assert matches[0].doc_id == "pda"
    assert len(matches) >= 1


def test_search_chunks_reranks_title_match_above_body_match(tmp_path: Path) -> None:
    db_path = tmp_path / "solana_docs.db"
    conn = open_connection(db_path)
    create_tables(conn)
    insert_chunks(
        conn,
        [
            DocumentChunk(
                chunk_id="ata-0",
                doc_id="ata",
                title="Associated Token Account",
                section="Token Extensions > ATA",
                url="https://solana.com/docs/tokens/ata",
                content=(
                    "An associated token account is the canonical token account "
                    "for a wallet and mint pair."
                ),
            ),
            DocumentChunk(
                chunk_id="token-0",
                doc_id="spl-token",
                title="SPL Token Basics",
                section="Tokens > Basics",
                url="https://solana.com/docs/tokens/basics",
                content=(
                    "A token workflow often creates an associated token account "
                    "before transfers."
                ),
            ),
        ],
    )

    matches = search_chunks(conn, "What is an ATA?", limit=2)

    assert matches[0].doc_id == "ata"


def test_search_chunks_prefers_acronym_topic_over_broad_term_match(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "solana_docs.db"
    conn = open_connection(db_path)
    create_tables(conn)
    insert_chunks(
        conn,
        [
            DocumentChunk(
                chunk_id="rpc-0",
                doc_id="rpc",
                title="RPC Basics",
                section="Networking > RPC",
                url="https://solana.com/docs/rpc",
                content="RPC methods let clients fetch accounts and transactions.",
            ),
            DocumentChunk(
                chunk_id="tx-0",
                doc_id="transactions",
                title="Transactions",
                section="Core Concepts > Transactions",
                url="https://solana.com/docs/core/transactions",
                content=(
                    "Transactions include account metadata, account locks, "
                    "recent blockhashes, and transaction signatures."
                ),
            ),
        ],
    )

    matches = search_chunks(conn, "Explain RPC on Solana.", limit=2)

    assert matches[0].doc_id == "rpc"
    assert [match.doc_id for match in matches] == ["rpc"]
