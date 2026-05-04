from pydantic import BaseModel


class ToolSearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    source_type: str
