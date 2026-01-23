"""
Ollama Orchestrator API
Main FastAPI application entry point
"""
import os
import logging
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from contextlib import asynccontextmanager

from api import instances, health, models, training, metrics, auth
from services.config_service import ConfigService
from services.orchestration_service import OrchestrationService
from services.training_service import TrainingService
from middleware.rate_limit import setup_rate_limiting

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Initialize services on startup
    ConfigService.initialize()
    OrchestrationService.initialize()
    TrainingService.initialize()
    yield
    # Cleanup on shutdown
    OrchestrationService.cleanup()


app = FastAPI(
    title="Ollama Orchestrator API",
    description="API for managing Ollama instances",
    version="1.0.0",
    lifespan=lifespan
)

# Setup rate limiting
limiter = setup_rate_limiting(app)

# Make limiter available to routers
from api import instances, models, training, metrics
if hasattr(instances, 'router'):
    instances.limiter = limiter
if hasattr(models, 'router'):
    models.limiter = limiter
if hasattr(training, 'router'):
    training.limiter = limiter
if hasattr(metrics, 'router'):
    metrics.limiter = limiter

# CORS middleware - configurable via environment variables
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://localhost:3000"
).split(",")

ALLOWED_METHODS = os.getenv(
    "ALLOWED_METHODS",
    "GET,POST,PUT,DELETE,OPTIONS"
).split(",")

ALLOWED_HEADERS = os.getenv(
    "ALLOWED_HEADERS",
    "Content-Type,Authorization"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=ALLOWED_METHODS,
    allow_headers=ALLOWED_HEADERS,
)

# Security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add security headers to all responses"""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    
    # Only add HSTS if HTTPS is enabled
    if os.getenv("HTTPS_ENABLED", "false").lower() == "true":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    
    # Content Security Policy
    csp = os.getenv(
        "CSP_HEADER",
        "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'"
    )
    response.headers["Content-Security-Policy"] = csp
    
    return response

# Request size limit middleware
MAX_REQUEST_SIZE = int(os.getenv("MAX_REQUEST_SIZE_BYTES", str(10 * 1024 * 1024)))  # 10MB default

@app.middleware("http")
async def limit_request_size(request: Request, call_next):
    """Limit request body size"""
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            size = int(content_length)
            if size > MAX_REQUEST_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"Request too large. Maximum size: {MAX_REQUEST_SIZE} bytes"
                )
        except ValueError:
            pass  # Invalid content-length, let it proceed
    
    response = await call_next(request)
    return response

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["authentication"])
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(instances.router, prefix="/api/instances", tags=["instances"])
app.include_router(models.router, prefix="/api/models", tags=["models"])
app.include_router(training.router, prefix="/api/training", tags=["training"])
app.include_router(metrics.router, prefix="/api/metrics", tags=["metrics"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Ollama Orchestrator API", "version": "1.0.0"}
