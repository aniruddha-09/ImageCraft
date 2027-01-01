"""FastAPI entry point for ImageCraft."""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from backend.app.core.config import settings
from backend.app.core.database import init_db
from backend.app.api.routes import router
from backend.app.utils.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database and create directories on startup."""
    logger.info("Starting ImageCraft API server")
    await init_db()
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(settings.generated_dir, exist_ok=True)
    os.makedirs(settings.thumbnail_dir, exist_ok=True)
    logger.info("Database initialized, directories ready")
    yield
    logger.info("Shutting down ImageCraft API server")


# Rate limiter
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="ImageCraft API",
    description="AI-powered image generation, editing, and management platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routes
app.include_router(router, prefix="/api")


@app.get("/")
async def root():
    return {
        "name": "ImageCraft",
        "version": "1.0.0",
        "description": "AI Image Generator & Editor",
        "docs": "/docs",
    }
