from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.deps import set_store
from api.routes import eval, feedback, insights
from database import init_db
from pipelines.ingestion import run_ingestion_pipeline
from rag.store import VectorStore


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    store = VectorStore()
    set_store(store)
    if store.load():
        print(f"[startup] loaded {store.total} vectors from disk cache", flush=True)
        # still run pipeline to pick up any new unembedded items
        await run_ingestion_pipeline(store)
        store.save()
    else:
        print("[startup] no disk cache found — rebuilding FAISS from DB (one-time, slow)...", flush=True)
        await run_ingestion_pipeline(store)
        store.save()
        print(f"[startup] indexed {store.total} items and saved to disk", flush=True)
    yield


app = FastAPI(
    title="FeedbackIntel",
    description=(
        "AI-powered product feedback intelligence. "
        "Ingest user reviews, NPS comments, and support tickets. "
        "Ask product questions and get structured insight reports backed by real user quotes. "
        "Fully offline with Llama3 + nomic-embed-text via Ollama."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

class NgrokBypassMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["ngrok-skip-browser-warning"] = "true"
        return response

app.add_middleware(NgrokBypassMiddleware)

app.include_router(feedback.router)
app.include_router(insights.router)
app.include_router(eval.router)


@app.get("/health")
async def health():
    from api.deps import get_store
    return {"status": "ok", "feedback_indexed": get_store().total}
