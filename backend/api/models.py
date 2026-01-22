"""
Model management endpoints
"""
from fastapi import APIRouter, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from typing import List
import json

from models.training import ModelInfo
from services.ollama_service import OllamaService
from services.config_service import ConfigService
from models.instance import Instance

router = APIRouter()


@router.get("", response_model=List[ModelInfo])
async def list_models(instance_id: str = Query(..., description="Instance ID")):
    """List all models in an instance"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    if instance.status != "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Instance must be running to list models"
        )
    
    try:
        instance_url = OllamaService.get_instance_url(instance.config.port)
        models = await OllamaService.list_models(instance_url)
        return [ModelInfo(**model) for model in models]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list models: {str(e)}"
        )


@router.post("/pull")
async def pull_model(instance_id: str = Query(..., description="Instance ID"), model_name: str = Query(..., description="Model name")):
    """Pull a model from Ollama registry (streaming progress)"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    if instance.status != "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Instance must be running to pull models"
        )
    
    instance_url = OllamaService.get_instance_url(instance.config.port)
    
    async def generate():
        try:
            async for progress in OllamaService.pull_model_stream(instance_url, model_name):
                # Format as Server-Sent Events
                yield f"data: {json.dumps(progress)}\n\n"
        except Exception as e:
            error_data = {"error": str(e), "status": "error"}
            yield f"data: {json.dumps(error_data)}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")


@router.delete("/{model_name}")
async def delete_model(model_name: str, instance_id: str = Query(..., description="Instance ID")):
    """Delete a model from an instance"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    if instance.status != "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Instance must be running to delete models"
        )
    
    try:
        instance_url = OllamaService.get_instance_url(instance.config.port)
        await OllamaService.delete_model(instance_url, model_name)
        return {"status": "deleted", "model": model_name}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete model: {str(e)}"
        )


@router.get("/{model_name}/show")
async def show_model(model_name: str, instance_id: str = Query(..., description="Instance ID")):
    """Get model details and modelfile"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    if instance.status != "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Instance must be running to show model details"
        )
    
    try:
        instance_url = OllamaService.get_instance_url(instance.config.port)
        details = await OllamaService.show_model(instance_url, model_name)
        return details
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get model details: {str(e)}"
        )
