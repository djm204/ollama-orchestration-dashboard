"""
Rate limiting middleware
"""
import os
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request

# Initialize rate limiter
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=os.getenv("RATE_LIMIT_DEFAULT", "100/hour").split(","),
    storage_uri=os.getenv("RATE_LIMIT_STORAGE", "memory://")  # Use Redis in production
)

def setup_rate_limiting(app):
    """Setup rate limiting for the FastAPI app"""
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    return limiter
