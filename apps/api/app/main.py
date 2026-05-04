import sqlite3

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver

from app.graph.chat_graph import build_chat_graph
from app.providers.ollama import OllamaChatProvider
from app.providers.summary_model import build_summarization_model
from app.providers.tavily import TavilyConfig, TavilySearchProvider
from app.retrieval.store import create_tables, open_connection
from app.routes.chat import router as chat_router
from app.routes.debug import router as debug_router
from app.services.chat_service import ChatService
from app.services.retrieval_service import RetrievalService
from app.services.router_service import RouterService
from app.services.search_tool_service import SearchToolService
from app.settings import Settings

app = FastAPI(title="Solana Agent API")
settings = Settings()
retrieval_conn = open_connection(settings.docs_db_path)
create_tables(retrieval_conn)
settings.checkpoints_root.mkdir(parents=True, exist_ok=True)
checkpoint_conn = sqlite3.connect(
    settings.langgraph_checkpoints_path,
    check_same_thread=False,
)
checkpointer = SqliteSaver(
    checkpoint_conn,
    serde=JsonPlusSerializer(
        allowed_msgpack_modules=[
            ("langmem.short_term.summarization", "RunningSummary"),
        ]
    ),
)
checkpointer.setup()
retrieval_service = RetrievalService(conn=retrieval_conn)
router_service = RouterService()
provider = OllamaChatProvider(config=settings.ollama_config())
tavily_provider = TavilySearchProvider(
    config=TavilyConfig(
        api_key=settings.tavily_api_key,
        max_results=settings.tavily_max_results,
    )
)
search_tool_service = SearchToolService(provider=tavily_provider)
summarization_model = build_summarization_model(settings)
chat_service = ChatService(
    provider=provider,
    retrieval_service=retrieval_service,
    graph=build_chat_graph(
        provider=provider,
        retrieval_service=retrieval_service,
        router_service=router_service,
        checkpointer=checkpointer,
        summarization_model=summarization_model,
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.cors_origin, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(chat_router)
app.include_router(debug_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
