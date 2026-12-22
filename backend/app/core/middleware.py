"""Custom middleware for the application."""
import time
import uuid
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

import structlog

logger = structlog.get_logger()


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log all incoming requests with timing."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = str(uuid.uuid4())[:8]
        start_time = time.time()
        
        # Add request ID to request state
        request.state.request_id = request_id
        
        # Log request
        logger.info(
            "request_started",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            query_params=dict(request.query_params),
            client_ip=request.client.host if request.client else None,
        )
        
        try:
            response = await call_next(request)
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Log response
            logger.info(
                "request_completed",
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=round(duration * 1000, 2),
            )
            
            # Add headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Response-Time"] = f"{duration:.3f}s"
            
            return response
            
        except Exception as exc:
            duration = time.time() - start_time
            logger.exception(
                "request_failed",
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                duration_ms=round(duration * 1000, 2),
                error=str(exc),
            )
            raise


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        
        # HSTS (only in production with HTTPS)
        # response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        # CSP would be added here based on needs
        # response.headers["Content-Security-Policy"] = "..."
        
        return response


class MaintenanceModeMiddleware(BaseHTTPMiddleware):
    """Check for maintenance mode."""
    
    def __init__(self, app: ASGIApp, maintenance_mode: bool = False, allowed_paths: list = None):
        super().__init__(app)
        self.maintenance_mode = maintenance_mode
        self.allowed_paths = allowed_paths or [
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json",
        ]
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if self.maintenance_mode and request.url.path not in self.allowed_paths:
            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=503,
                content={
                    "error": {
                        "code": "MAINTENANCE_MODE",
                        "message": "System is under maintenance. Please try again later.",
                        "details": {},
                    }
                },
            )
        return await call_next(request)


# Tenant identification middleware (for subdomain routing on API)
class TenantIdentificationMiddleware(BaseHTTPMiddleware):
    """Identify tenant from subdomain or custom domain."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        host = request.headers.get("host", "")
        
        # Extract subdomain from host
        # Format: subdomain.domain.com or subdomain.localhost:3000
        if host:
            hostname = host.split(":")[0]
            parts = hostname.split(".")
            
            if len(parts) >= 3:
                # subdomain.domain.tld
                subdomain = parts[0]
                request.state.subdomain = subdomain
            elif len(parts) == 2 and parts[0] != "www":
                # subdomain.localhost
                request.state.subdomain = parts[0]
        
        return await call_next(request)


def setup_middleware(app, settings) -> None:
    """Setup all middleware for the application."""
    # Order matters - first added is outermost
    
    # Maintenance mode (check first)
    app.add_middleware(MaintenanceModeMiddleware, maintenance_mode=settings.MAINTENANCE_MODE)
    
    # Security headers
    app.add_middleware(SecurityHeadersMiddleware)
    
    # Request logging
    app.add_middleware(RequestLoggingMiddleware)
    
    # Tenant identification
    app.add_middleware(TenantIdentificationMiddleware)