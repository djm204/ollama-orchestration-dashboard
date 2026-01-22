"""
Ollama Orchestrator API
Main FastAPI application entry point
"""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from api import instances, health, models, training, metrics
from services.config_service import ConfigService
from services.orchestration_service import OrchestrationService
from services.training_service import TrainingService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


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

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(instances.router, prefix="/api/instances", tags=["instances"])
app.include_router(models.router, prefix="/api/models", tags=["models"])
app.include_router(training.router, prefix="/api/training", tags=["training"])
app.include_router(metrics.router, prefix="/api/metrics", tags=["metrics"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Ollama Orchestrator API", "version": "1.0.0"}
