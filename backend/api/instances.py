"""
Instance management endpoints
"""
from fastapi import APIRouter, HTTPException, status, Depends
from typing import List
import uuid
from datetime import datetime

from models.instance import Instance, InstanceCreate, InstanceUpdate, InstanceStatus
from services.config_service import ConfigService
from services.orchestration_service import OrchestrationService
from services.auth_service import get_current_user, AUTH_ENABLED
from utils.error_handler import sanitize_error, create_safe_http_exception
from slowapi import Limiter
from slowapi.util import get_remote_address

router = APIRouter()

# Rate limiter (will be set by main.py)
limiter: Limiter = None


@router.get("", response_model=List[Instance])
async def list_instances(
    current_user: dict = Depends(get_current_user) if AUTH_ENABLED else None
):
    """List all instances"""
    try:
        instances = await ConfigService.get_all_instances()
        
        # Sync status with actual containers
        synced_instances = []
        for instance in instances:
            try:
                synced = await OrchestrationService.sync_instance_status(instance)
                await ConfigService.update_instance(synced)
                synced_instances.append(synced)
            except Exception as e:
                # Log the error but still return the instance
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(f"Failed to sync status for instance {instance.id}: {e}")
                synced_instances.append(instance)
        
        return synced_instances
    except Exception as e:
        raise create_safe_http_exception(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Failed to list instances",
            debug_detail=str(e),
            log_error=e
        )


@router.get("/{instance_id}", response_model=Instance)
async def get_instance(instance_id: str):
    """Get a specific instance"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    # Sync status
    synced = await OrchestrationService.sync_instance_status(instance)
    await ConfigService.update_instance(synced)
    
    return synced


@router.post("", response_model=Instance, status_code=status.HTTP_201_CREATED)
async def create_instance(
    create_request: InstanceCreate,
    current_user: dict = Depends(get_current_user) if AUTH_ENABLED else None
):
    """Create a new instance"""
    now = datetime.utcnow().isoformat()
    
    instance = Instance(
        id=f"inst_{uuid.uuid4().hex[:12]}",
        config=create_request.config,
        status=InstanceStatus.STOPPED,
        created_at=now,
        updated_at=now
    )
    
    try:
        created = await ConfigService.create_instance(instance)
        return created
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)  # Validation errors are safe to expose
        )
    except Exception as e:
        raise create_safe_http_exception(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Failed to create instance",
            debug_detail=str(e),
            log_error=e
        )


@router.put("/{instance_id}", response_model=Instance)
async def update_instance(instance_id: str, update_request: InstanceUpdate):
    """Update an instance configuration"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    # Only allow updates when stopped
    if instance.status == InstanceStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot update a running instance. Stop it first."
        )
    
    if update_request.config:
        instance.config = update_request.config
    
    instance.updated_at = datetime.utcnow().isoformat()
    
    try:
        updated = await ConfigService.update_instance(instance)
        return updated
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{instance_id}/start", response_model=Instance)
async def start_instance(instance_id: str):
    """Start an instance"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    try:
        instance.status = InstanceStatus.STARTING
        await ConfigService.update_instance(instance)
        
        started = await OrchestrationService.start_instance(instance)
        
        # Sync status immediately after start to ensure accuracy
        synced = await OrchestrationService.sync_instance_status(started)
        await ConfigService.update_instance(synced)
        
        return synced
    except Exception as e:
        instance.status = InstanceStatus.ERROR
        await ConfigService.update_instance(instance)
        raise create_safe_http_exception(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Failed to start instance",
            debug_detail=f"Failed to start instance: {str(e)}",
            log_error=e
        )


@router.post("/{instance_id}/stop", response_model=Instance)
async def stop_instance(instance_id: str):
    """Stop an instance"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    try:
        instance.status = InstanceStatus.STOPPING
        await ConfigService.update_instance(instance)
        
        stopped = await OrchestrationService.stop_instance(instance)
        
        # Sync status immediately after stop to ensure accuracy
        synced = await OrchestrationService.sync_instance_status(stopped)
        await ConfigService.update_instance(synced)
        
        return synced
    except Exception as e:
        instance.status = InstanceStatus.ERROR
        await ConfigService.update_instance(instance)
        raise create_safe_http_exception(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Failed to stop instance",
            debug_detail=f"Failed to stop instance: {str(e)}",
            log_error=e
        )


@router.get("/{instance_id}/logs")
async def get_instance_logs(instance_id: str, tail: int = 100):
    """Get logs for an instance"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    try:
        logs = await OrchestrationService.get_instance_logs(instance, tail=tail)
        return {"logs": logs}
    except Exception as e:
        raise create_safe_http_exception(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Failed to get logs",
            debug_detail=f"Failed to get logs: {str(e)}",
            log_error=e
        )


@router.delete("/{instance_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_instance(instance_id: str):
    """Delete an instance"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    # Stop and remove container if running
    if instance.status == InstanceStatus.RUNNING:
        try:
            await OrchestrationService.stop_instance(instance)
            await OrchestrationService.delete_instance(instance)
        except Exception:
            pass  # Continue with deletion even if container removal fails
    
    # Remove configuration
    deleted = await ConfigService.delete_instance(instance_id)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
