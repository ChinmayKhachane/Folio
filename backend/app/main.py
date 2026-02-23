"""
Application factory — assembles the FastAPI app.

Startup: initializes database tables.
Registers all routers with their prefixed paths.
Configures CORS middleware.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .routers import (
    uploads_router,
    holdings_router,
    portfolio_router,
    export_router,
    samples_router,
    robinhood_router
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — runs DB init on startup."""
    await init_db()
    yield


def create_app() -> FastAPI:
    """Build and return the configured FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers
    app.include_router(uploads_router)
    app.include_router(holdings_router)
    app.include_router(portfolio_router)
    app.include_router(export_router)
    app.include_router(samples_router)

    app.include_router(robinhood_router)

    @app.get("/", tags=["health"])
    def health_check():
        return {
            "status": "ok",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
        }

    return app


app = create_app()
