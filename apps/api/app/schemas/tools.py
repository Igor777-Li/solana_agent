from pydantic import BaseModel, field_validator


class ToolSearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    source_type: str

    @field_validator("source_type")
    @classmethod
    def validate_source_type(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("source_type cannot be blank")
        return stripped
