"""
R.P. Saraf Collected Works — FastAPI Backend Application
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import volumes, articles, search, qa, collections, translations, audio, presentations


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    print("Starting R.P. Saraf Digital Platform API...")
    # Load search indices, connect to vector DB, etc.
    yield
    print("Shutting down...")


app = FastAPI(
    title="R.P. Saraf Collected Works API",
    description="Digital platform for the collected works of philosopher R.P. Saraf",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(volumes.router, prefix="/api/volumes", tags=["Volumes"])
app.include_router(articles.router, prefix="/api/articles", tags=["Articles"])
app.include_router(search.router, prefix="/api/search", tags=["Search"])
app.include_router(qa.router, prefix="/api/qa", tags=["Q&A"])
app.include_router(collections.router, prefix="/api/collections", tags=["Collections"])
app.include_router(translations.router, prefix="/api/translations", tags=["Translations"])
app.include_router(audio.router, prefix="/api/audio", tags=["Audio"])
app.include_router(presentations.router, prefix="/api/presentations", tags=["Presentations"])


@app.get("/")
async def root():
    return {
        "name": "R.P. Saraf Collected Works API",
        "version": "0.1.0",
        "docs": "/docs",
    }


@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}
