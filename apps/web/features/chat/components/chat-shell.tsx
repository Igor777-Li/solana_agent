"use client";

import { FormEvent, useState } from "react";

import { sendChat } from "@/features/chat/api/send-chat";
import type {
  ChatMessage,
  ChatRoute,
  RetrievedSource,
} from "@/features/chat/types/chat";

const STARTER_MESSAGE: ChatMessage = {
  id: "welcome",
  role: "assistant",
  content: "Ask a Solana development question.",
};

const THREAD_ID_STORAGE_KEY = "solana-agent-thread-id";

function createThreadId(): string {
  return crypto.randomUUID();
}

function getOrCreateThreadId(): string | null {
  if (typeof window === "undefined") {
    return null;
  }

  const existingThreadId = window.localStorage.getItem(THREAD_ID_STORAGE_KEY);
  if (existingThreadId) {
    return existingThreadId;
  }

  const nextThreadId = createThreadId();
  window.localStorage.setItem(THREAD_ID_STORAGE_KEY, nextThreadId);
  return nextThreadId;
}

function createMessage(
  role: ChatMessage["role"],
  content: string,
  suffix: string,
  sources?: RetrievedSource[],
  route?: ChatRoute,
): ChatMessage {
  return {
    id: `${role}-${Date.now()}-${suffix}`,
    role,
    content,
    sources,
    route,
  };
}

function formatRouteLabel(route: ChatRoute): string {
  return route;
}

export function ChatShell() {
  const [messages, setMessages] = useState<ChatMessage[]>([STARTER_MESSAGE]);
  const [input, setInput] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeModel, setActiveModel] = useState<string>("gemma3:4b");
  const [threadId, setThreadId] = useState<string | null>(() =>
    getOrCreateThreadId(),
  );

  function resetConversation() {
    const nextThreadId = createThreadId();
    window.localStorage.setItem(THREAD_ID_STORAGE_KEY, nextThreadId);
    setThreadId(nextThreadId);
    setMessages([STARTER_MESSAGE]);
    setInput("");
    setError(null);
    setActiveModel("gemma3:4b");
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const trimmed = input.trim();
    if (!trimmed || isSubmitting || !threadId) {
      return;
    }

    const userMessage = createMessage("user", trimmed, "user");
    setMessages((current) => [...current, userMessage]);
    setInput("");
    setError(null);
    setIsSubmitting(true);

    try {
      const response = await sendChat(trimmed, threadId);
      setActiveModel(response.model);
      setMessages((current) => [
        ...current,
        createMessage(
          "assistant",
          response.answer,
          "assistant",
          response.sources,
          response.route,
        ),
      ]);
    } catch {
      setError(
        "The backend chat request failed. Confirm FastAPI is running and Ollama is available.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="h-screen overflow-hidden px-3 py-3 text-stone-50 sm:px-5 sm:py-5">
      <section className="mx-auto flex h-full max-w-4xl flex-col overflow-hidden rounded-[1.75rem] bg-[rgba(7,9,11,0.82)] shadow-[0_32px_120px_rgba(0,0,0,0.55)] backdrop-blur-xl">
        <header className="flex items-center justify-between px-5 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <p className="text-[11px] font-medium tracking-[0.32em] text-emerald-200/85 uppercase">
              Solana Agent
            </p>
            <button
              className="rounded-full bg-white/5 px-3 py-1.5 text-[11px] font-medium tracking-[0.18em] text-stone-400 uppercase transition hover:bg-white/8 hover:text-stone-200"
              onClick={resetConversation}
              type="button"
            >
              New chat
            </button>
          </div>
          <p className="font-mono text-xs text-stone-500">{activeModel}</p>
        </header>

        <div className="flex min-h-0 flex-1 flex-col px-3 pb-3 sm:px-5 sm:pb-5">
          <div className="scrollbar-hidden min-h-0 flex-1 overflow-y-auto px-1 py-2 sm:px-2">
            <div className="mx-auto flex max-w-3xl flex-col gap-4">
              {messages.map((message) => (
                <article
                  key={message.id}
                  className={`max-w-3xl px-5 py-4 text-sm leading-7 ${
                    message.role === "user"
                      ? "ml-auto rounded-[1.5rem] bg-[linear-gradient(180deg,rgba(155,239,194,0.92),rgba(113,197,153,0.92))] text-stone-950"
                      : "rounded-[1.35rem] bg-[rgba(255,255,255,0.03)] text-stone-100"
                  }`}
                >
                  {message.role === "assistant" ? (
                    <div className="mb-3 flex items-center gap-2">
                      <p className="font-mono text-[11px] tracking-[0.26em] text-stone-500 uppercase">
                        assistant
                      </p>
                      {message.route ? (
                        <span className="rounded-full bg-white/5 px-2.5 py-1 font-mono text-[10px] tracking-[0.12em] text-stone-400">
                          {formatRouteLabel(message.route)}
                        </span>
                      ) : null}
                    </div>
                  ) : null}
                  <p className="whitespace-pre-wrap">{message.content}</p>
                  {message.role === "assistant" && message.sources?.length ? (
                    <div className="mt-4 flex flex-wrap gap-2">
                      {message.sources.map((source) => (
                        <a
                          key={`${source.url}-${source.section}`}
                          className="rounded-full bg-white/4 px-3 py-1.5 text-xs text-stone-400 transition hover:bg-white/8 hover:text-stone-200"
                          href={source.url}
                          rel="noreferrer"
                          target="_blank"
                        >
                          {source.title}
                        </a>
                      ))}
                    </div>
                  ) : null}
                </article>
              ))}

              {isSubmitting ? (
                <article className="max-w-md rounded-[1.35rem] bg-[rgba(255,255,255,0.03)] px-5 py-4 text-sm text-stone-300">
                  <p className="mb-3 font-mono text-[11px] tracking-[0.26em] text-stone-500 uppercase">
                    assistant
                  </p>
                  <div className="flex items-center gap-2 text-stone-400">
                    <span className="h-2 w-2 rounded-full bg-emerald-200/80" />
                    <span className="h-2 w-2 rounded-full bg-emerald-200/55" />
                    <span className="h-2 w-2 rounded-full bg-emerald-200/30" />
                    <p className="ml-2">Thinking…</p>
                  </div>
                </article>
              ) : null}
            </div>
          </div>

          <div className="mt-3 shrink-0">
            {error ? (
              <div className="mx-auto mb-3 max-w-3xl rounded-2xl bg-rose-500/10 px-4 py-3 text-sm text-rose-100">
                {error}
              </div>
            ) : null}

            <form
              className="mx-auto max-w-3xl rounded-[1.5rem] bg-[rgba(255,255,255,0.04)] p-3"
              onSubmit={handleSubmit}
            >
              <label className="sr-only" htmlFor="chat-input">
                Ask a Solana question
              </label>
              <textarea
                id="chat-input"
                className="scrollbar-hidden min-h-32 w-full resize-none rounded-[1.2rem] bg-[rgba(5,7,8,0.72)] px-4 py-4 text-[15px] leading-8 text-stone-50 transition outline-none placeholder:text-stone-500 focus:shadow-[0_0_0_1px_rgba(159,243,197,0.22)]"
                onChange={(event) => setInput(event.target.value)}
                placeholder="Ask something like: What is a PDA in Solana and when would I use one?"
                value={input}
              />

              <div className="mt-3 flex items-center justify-end">
                <button
                  className="rounded-full bg-[linear-gradient(180deg,#b5ffd6,#79d6a8)] px-5 py-3 text-sm font-semibold text-stone-950 transition hover:translate-y-[-1px] hover:shadow-[0_10px_30px_rgba(159,243,197,0.2)] disabled:cursor-not-allowed disabled:bg-stone-700 disabled:text-stone-300 disabled:shadow-none"
                  disabled={
                    isSubmitting ||
                    input.trim().length === 0 ||
                    threadId === null
                  }
                  type="submit"
                >
                  {isSubmitting ? "Sending..." : "Send"}
                </button>
              </div>
            </form>
          </div>
        </div>
      </section>
    </main>
  );
}
