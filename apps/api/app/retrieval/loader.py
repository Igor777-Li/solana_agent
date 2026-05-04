from __future__ import annotations

from pathlib import Path

from app.schemas.retrieval import SourceDocument


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text

    _, remainder = text.split("---\n", maxsplit=1)
    metadata_block, body = remainder.split("\n---\n", maxsplit=1)
    metadata: dict[str, str] = {}
    for line in metadata_block.splitlines():
        if not line.strip():
            continue
        key, value = line.split(":", maxsplit=1)
        metadata[key.strip()] = value.strip()
    return metadata, body


def make_doc_id(path: Path) -> str:
    return path.stem.replace(" ", "-").lower()


def load_source_documents(raw_dir: Path) -> list[SourceDocument]:
    documents: list[SourceDocument] = []
    for path in sorted(raw_dir.glob("*.md")):
        metadata, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        documents.append(
            SourceDocument(
                doc_id=make_doc_id(path),
                title=metadata["title"],
                url=metadata["url"],
                section=metadata["section"],
                content=body.strip(),
            )
        )
    return documents
