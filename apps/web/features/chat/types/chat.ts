export type RetrievedSource = {
  title: string;
  section: string;
  url: string;
};

export type ChatRoute =
  | "direct_answer"
  | "retrieve_answer"
  | "clarify_user"
  | "tool_reserved";

export type ChatMessage = {
  id: string;
  role: "assistant" | "user";
  content: string;
  sources?: RetrievedSource[];
  route?: ChatRoute;
};

export type ChatResponse = {
  answer: string;
  model: string;
  sources: RetrievedSource[];
  route: ChatRoute;
};
