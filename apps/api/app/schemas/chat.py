from typing import Literal

from pydantic import BaseModel, Field, field_validator

ChatRoute = Literal[
    "direct_answer",
    "retrieve_answer",
    "clarify_user",
    "tool_reserved",
]


class ChatRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=4000)

    @field_validator("thread_id")
    @classmethod
    def validate_thread_id(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("thread_id cannot be blank")
        return stripped

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("message cannot be blank")
        return stripped


class RetrievedSource(BaseModel):
    title: str
    section: str
    url: str


class ChatReply(BaseModel):
    answer: str
    model: str
    sources: list[RetrievedSource]
    route: ChatRoute
