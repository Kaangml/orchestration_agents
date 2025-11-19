"""Main FastAPI application."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api import router
from src.config import settings
from src.config.logging_config import setup_logging, get_logger

# Setup logging
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("Starting Orchestration Agent API")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Default model: {settings.default_model_provider}/{settings.default_model_name}")
    
    # Ensure data directories exist
    settings.session_storage_dir.mkdir(parents=True, exist_ok=True)
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    
    yield
    
    logger.info("Shutting down Orchestration Agent API")


app = FastAPI(
    title="Orchestration Agent API",
    description="Multi-agent orchestration system for task planning and implementation",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router, prefix="/api/v1", tags=["orchestration"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Orchestration Agent API",
        "version": "0.1.0",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.environment == "development",
    )
