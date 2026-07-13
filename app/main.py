from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes.chat import router as chat_router
from app.api.routes.documents import router as documents_router
from app.api.routes.health import router as health_router
from app.api.routes.demo import router as demo_router
from app.api.routes.search import router as search_router
from app.api.routes.security import router as security_router
from app.api.routes.metrics import router as metrics_router
from app.web.routes import router as web_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    await init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    description="Corporate AI assistant on GigaChat with RAG and prompt-injection protection.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/web/static"), name="static")

app.include_router(web_router)
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(documents_router)
app.include_router(metrics_router)
app.include_router(demo_router)
app.include_router(search_router)
app.include_router(security_router)
