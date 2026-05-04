from pathlib import Path

from app.retrieval.loader import load_source_documents, parse_frontmatter


def test_parse_frontmatter_separates_metadata_from_body() -> None:
    metadata, body = parse_frontmatter(
        """---
title: Accounts
url: https://solana.com/docs/core/accounts
section: Core Concepts > Accounts
---

Accounts store data.
"""
    )

    assert metadata == {
        "title": "Accounts",
        "url": "https://solana.com/docs/core/accounts",
        "section": "Core Concepts > Accounts",
    }
    assert body.strip() == "Accounts store data."


def test_load_source_documents_reads_markdown_files(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / "accounts.md").write_text(
        """---
title: Accounts
url: https://solana.com/docs/core/accounts
section: Core Concepts > Accounts
---

Accounts store data and lamports.
""",
        encoding="utf-8",
    )

    documents = load_source_documents(raw_dir)

    assert len(documents) == 1
    assert documents[0].doc_id == "accounts"
    assert documents[0].title == "Accounts"
    assert documents[0].section == "Core Concepts > Accounts"
    assert "lamports" in documents[0].content
