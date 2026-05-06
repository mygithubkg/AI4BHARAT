from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.db import mongodb, indexes
from app.services.embedder import EmbedderService
from app.routers import health, ingest

@asynccontextmanager
async def lifespan(app: FastAPI):
    await mongodb.connect()
    EmbedderService.get_instance()
    await indexes.create_all_indexes(mongodb.get_database())
    yield
    await mongodb.disconnect()

app = FastAPI(
    title="NyaayaSetu API",
    description="Court judgment compliance pipeline",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/health", tags=["health"])
app.include_router(ingest.router, prefix="/api/v1/ingest", tags=["ingest"])
