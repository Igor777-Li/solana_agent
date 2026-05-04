from pydantic import BaseModel


class SourceDocument(BaseModel):
    doc_id: str
    title: str
    url: str
    section: str
    content: str


class DocumentChunk(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    section: str
    url: str
    content: str
