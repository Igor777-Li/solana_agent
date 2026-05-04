import type { ChatResponse } from "@/features/chat/types/chat";

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

export async function sendChat(
  message: string,
  threadId: string,
): Promise<ChatResponse> {
  const response = await fetch(
    `${process.env.NEXT_PUBLIC_API_BASE_URL ?? DEFAULT_API_BASE_URL}/chat`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ message, thread_id: threadId }),
    },
  );

  if (!response.ok) {
    throw new Error("Chat request failed.");
  }

  return (await response.json()) as ChatResponse;
}
