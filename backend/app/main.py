"""FastAPI application entry point."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings, settings
from app.core.database import init_db, close_db, check_db_connection
from app.core.exceptions import register_exception_handlers
from app.core.middleware import setup_middleware
from app.api.v1 import (
    auth_router,
    users_router,
    plans_router,
    stores_router,
    categories_router,
    products_router,
    orders_router,
    payments_router,
    super_admin_router,
    webhooks_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    if settings.ENVIRONMENT != "production" or settings.DEBUG:
        await init_db()
    
    # Initialize Redis, etc.
    
    yield
    
    # Shutdown
    await close_db()


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        description=settings.APP_DESCRIPTION,
        version=settings.APP_VERSION,
        docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
        redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
        openapi_url="/openapi.json" if settings.ENVIRONMENT != "production" else None,
        lifespan=lifespan,
    )
    
    # Setup middleware
    setup_middleware(app, settings)
    
    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Register exception handlers
    register_exception_handlers(app)
    
    # Health check
    @app.get("/health")
    async def health_check():
        db_healthy = await check_db_connection()
        return {
            "status": "healthy" if db_healthy else "degraded",
            "database": "connected" if db_healthy else "disconnected",
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
        }
    
    # API routes
    api_prefix = settings.API_V1_PREFIX
    app.include_router(auth_router, prefix=api_prefix)
    app.include_router(users_router, prefix=api_prefix)
    app.include_router(plans_router, prefix=api_prefix)
    app.include_router(stores_router, prefix=api_prefix)
    app.include_router(categories_router, prefix=api_prefix)
    app.include_router(products_router, prefix=api_prefix)
    app.include_router(orders_router, prefix=api_prefix)
    app.include_router(payments_router, prefix=api_prefix)
    app.include_router(super_admin_router, prefix=api_prefix)
    app.include_router(webhooks_router, prefix=api_prefix)
    
    # Root endpoint
    @app.get("/")
    async def root():
        return {
            "name": settings.APP_NAME,
            "description": settings.APP_DESCRIPTION,
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "health": "/health",
        }
    
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )