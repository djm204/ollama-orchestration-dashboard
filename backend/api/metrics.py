"""
Metrics endpoints
"""
from fastapi import APIRouter, HTTPException, status, Query
from typing import List, Optional

from services.metrics_service import MetricsService
from services.config_service import ConfigService

router = APIRouter()


@router.get("/instance/{instance_id}")
async def get_instance_metrics(instance_id: str):
    """Get metrics for a specific instance"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    try:
        metrics = await MetricsService.get_instance_metrics(instance)
        return metrics
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get metrics: {str(e)}"
        )


@router.get("/instances")
async def get_all_instances_metrics():
    """Get metrics for all instances"""
    try:
        instances = await ConfigService.get_all_instances()
        metrics = await MetricsService.get_all_instances_metrics(instances)
        return metrics
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get metrics: {str(e)}"
        )


@router.get("/system")
async def get_system_resources():
    """Get system resource availability"""
    try:
        resources = await MetricsService.get_system_resources()
        return resources
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get system resources: {str(e)}"
        )
