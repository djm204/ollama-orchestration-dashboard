"""
Health check endpoints
"""
from fastapi import APIRouter
from services.orchestration_service import OrchestrationService

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    docker_available = OrchestrationService.is_available()
    
    return {
        "status": "healthy" if docker_available else "degraded",
        "docker": "available" if docker_available else "unavailable",
        "message": "Docker is required for container operations" if not docker_available else None
    }
