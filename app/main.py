from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.routers import workflows
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title=settings.app_name,
    description=(
        "Define multi-step LLM-powered automation workflows. "
        "Each step calls an LLM with a configurable prompt, then executes a tool "
        "(summarize, classify, extract, notify, route). Context flows between steps."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(workflows.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": settings.app_name}
