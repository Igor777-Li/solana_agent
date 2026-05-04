from __future__ import annotations

from langchain_ollama import ChatOllama

from app.settings import Settings


def build_summarization_model(settings: Settings) -> ChatOllama:
    return ChatOllama(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        temperature=0,
        num_predict=192,
    )
