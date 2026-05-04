from __future__ import annotations

from app.schemas.retrieval import DocumentChunk, SourceDocument


def build_chunk_id(doc_id: str, index: int) -> str:
    return f"{doc_id}-{index}"


def split_large_section(text: str, max_chars: int = 900) -> list[str]:
    paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
    if not paragraphs:
        return []

    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidate = paragraph if not current else f"{current}\n\n{paragraph}"
        if len(candidate) <= max_chars:
            current = candidate
            continue
        if current:
            chunks.append(current)
        current = paragraph
    if current:
        chunks.append(current)
    return chunks


def split_by_headings(content: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_heading: str | None = None
    current_lines: list[str] = []

    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            if current_heading is not None and current_lines:
                sections.append((current_heading, "\n".join(current_lines).strip()))
            current_heading = stripped.lstrip("#").strip()
            current_lines = []
            continue
        current_lines.append(line)

    if current_heading is not None and current_lines:
        sections.append((current_heading, "\n".join(current_lines).strip()))
    elif not sections:
        sections.append(("", content.strip()))
    return sections


def chunk_document(document: SourceDocument) -> list[DocumentChunk]:
    sections = split_by_headings(document.content)
    chunks: list[DocumentChunk] = []

    for section_title, section_body in sections:
        full_section = document.section
        if section_title:
            full_section = f"{document.section} > {section_title}"

        for body in split_large_section(section_body):
            chunks.append(
                DocumentChunk(
                    chunk_id=build_chunk_id(document.doc_id, len(chunks)),
                    doc_id=document.doc_id,
                    title=document.title,
                    section=full_section,
                    url=document.url,
                    content=body,
                )
            )
    return chunks
