"""
Custom middleware for the trading platform.
"""
import time
import uuid
from typing import Dict, Optional
from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.config import settings
from app.core.logging import log_request, log_response, log_error
from app.core.exceptions import RateLimitException


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for request/response logging."""

    async def dispatch(self, request: Request, call_next):
        # Generate request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # Log incoming request
        start_time = time.time()
        log_request(
            request_id=request_id,
            method=request.method,
            url=request.url,
            headers=dict(request.headers),
            client_ip=request.client.host if request.client else None
        )

        try:
            # Process request
            response = await call_next(request)

            # Log successful response
            duration = time.time() - start_time
            log_response(
                request_id=request_id,
                status_code=response.status_code,
                duration=duration,
                response_headers=dict(response.headers)
            )

            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id

            return response

        except Exception as exc:
            # Log error
            duration = time.time() - start_time
            log_error(
                request_id=request_id,
                error=exc,
                duration=duration
            )
            raise


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware for adding security headers."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "connect-src 'self' wss: https:; "
            "font-src 'self'; "
            "object-src 'none'; "
            "media-src 'self'; "
            "frame-src 'none';"
        )

        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for rate limiting."""

    def __init__(self, app, requests_per_minute: int = None, window_seconds: int = None):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute or settings.RATE_LIMIT_REQUESTS
        self.window_seconds = window_seconds or settings.RATE_LIMIT_WINDOW
        self.clients: Dict[str, list] = defaultdict(list)

    def _get_client_id(self, request: Request) -> str:
        """Get client identifier for rate limiting."""
        # Use IP address as client identifier
        # In production, you might want to use user ID for authenticated requests
        return request.client.host if request.client else "unknown"

    def _is_rate_limited(self, client_id: str) -> bool:
        """Check if client is rate limited."""
        now = datetime.now()
        window_start = now - timedelta(seconds=self.window_seconds)

        # Clean old requests
        self.clients[client_id] = [
            req_time for req_time in self.clients[client_id]
            if req_time > window_start
        ]

        # Check if rate limit exceeded
        if len(self.clients[client_id]) >= self.requests_per_minute:
            return True

        # Add current request
        self.clients[client_id].append(now)
        return False

    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks and metrics
        if request.url.path in ["/health", "/metrics"]:
            return await call_next(request)

        client_id = self._get_client_id(request)

        if self._is_rate_limited(client_id):
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": f"Rate limit exceeded. Maximum {self.requests_per_minute} requests per {self.window_seconds} seconds.",
                        "details": {
                            "limit": self.requests_per_minute,
                            "window": self.window_seconds,
                            "retry_after": self.window_seconds
                        }
                    },
                    "timestamp": datetime.now().isoformat(),
                    "path": request.url.path
                },
                headers={"Retry-After": str(self.window_seconds)}
            )

        return await call_next(request)


class CacheControlMiddleware(BaseHTTPMiddleware):
    """Middleware for cache control headers."""

    def __init__(self, app, cache_control: Optional[str] = None):
        super().__init__(app)
        self.cache_control = cache_control or "no-cache, no-store, must-revalidate"

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Add cache control headers for API responses
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = self.cache_control
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"

        return response