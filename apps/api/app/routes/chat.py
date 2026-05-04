from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.schemas.chat import ChatReply, ChatRequest
from app.services.chat_service import ChatService
from app.services.errors import ModelProviderError

router = APIRouter()


def get_chat_service() -> ChatService:
    from app.main import chat_service

    return chat_service


@router.post("/chat", response_model=ChatReply)
def create_chat_reply(
    payload: ChatRequest,
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> ChatReply:
    try:
        return service.reply(payload.message, thread_id=payload.thread_id)
    except ModelProviderError as exc:
        raise HTTPException(
            status_code=502,
            detail="Model provider unavailable.",
        ) from exc
