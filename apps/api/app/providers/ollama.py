from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.schemas.chat import ChatReply
from app.services.errors import ModelProviderError


@dataclass(slots=True)
class OllamaConfig:
    base_url: str
    model: str
    timeout_seconds: float


class OllamaChatProvider:
    def __init__(
        self,
        *,
        config: OllamaConfig,
        client: httpx.Client | None = None,
    ) -> None:
        self._config = config
        self._client = client or httpx.Client(timeout=config.timeout_seconds)

    def generate_reply(self, message: str, context: str | None = None) -> ChatReply:
        return self._send_prompt(
            self._build_single_turn_prompt(message=message, context=context)
        )

    def generate_reply_from_history(
        self,
        messages: list[tuple[str, str]],
        context: str | None = None,
    ) -> ChatReply:
        return self._send_prompt(
            self._build_history_prompt(messages=messages, context=context)
        )

    def _build_single_turn_prompt(
        self,
        *,
        message: str,
        context: str | None,
    ) -> str:
        prompt_message = message
        if context:
            prompt_message = (
                "You are a Solana development assistant.\n"
                "Use the provided documentation context when answering.\n"
                "If the context is insufficient, say so clearly.\n"
                "Do not invent sources or claim documentation support "
                "that is not present.\n\n"
                f"User question:\n{message}\n\n"
                f"Documentation context:\n{context}"
            )
        return prompt_message

    def _build_history_prompt(
        self,
        *,
        messages: list[tuple[str, str]],
        context: str | None,
    ) -> str:
        history = "\n".join(
            f"{role.title()}: {content}"
            for role, content in messages
            if content.strip()
        )
        prompt_message = (
            "You are a Solana development assistant.\n"
            "Use the conversation history to resolve short-term references.\n"
            "Use the provided documentation context when answering.\n"
            "If the context is insufficient, say so clearly.\n"
            "Do not invent sources or claim documentation support "
            "that is not present.\n"
        )
        if context:
            prompt_message += f"\nDocumentation context:\n{context}\n"
        prompt_message += f"\nConversation history:\n{history}"
        return prompt_message

    def _send_prompt(self, prompt_message: str) -> ChatReply:
        try:
            response = self._client.post(
                f"{self._config.base_url}/api/chat",
                json={
                    "model": self._config.model,
                    "messages": [{"role": "user", "content": prompt_message}],
                    "stream": False,
                },
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ModelProviderError("ollama request failed") from exc

        payload = response.json()
        content = payload.get("message", {}).get("content")
        if not isinstance(content, str) or not content.strip():
            raise ModelProviderError("ollama returned an empty response")

        return ChatReply(
            answer=content.strip(),
            model=str(payload.get("model", self._config.model)),
            sources=[],
            route="retrieve_answer",
        )
