"""
Training and dataset management endpoints
"""
from fastapi import APIRouter, HTTPException, status, UploadFile, File, Form
from typing import List, Optional
import uuid
from datetime import datetime

from models.training import (
    TrainingJob, TrainingJobStatus, Dataset, ModelfileCreate, TrainingJobCreate, ScrapingRequest
)
from services.training_service import TrainingService
from services.config_service import ConfigService
from services.ollama_service import OllamaService
from services.scraping_service import ScrapingService

router = APIRouter()


# Training Jobs
@router.get("/jobs", response_model=List[TrainingJob])
async def list_training_jobs():
    """List all training jobs"""
    jobs = await TrainingService.get_all_training_jobs()
    return jobs


@router.get("/jobs/{job_id}", response_model=TrainingJob)
async def get_training_job(job_id: str):
    """Get a specific training job"""
    job = await TrainingService.get_training_job(job_id)
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Training job '{job_id}' not found"
        )
    
    return job


@router.post("/jobs", response_model=TrainingJob, status_code=status.HTTP_201_CREATED)
async def create_training_job(job_data: TrainingJobCreate):
    """Create a new training job"""
    try:
        job = await TrainingService.create_training_job(job_data.model_dump())
        return job
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create training job: {str(e)}"
        )


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_training_job(job_id: str):
    """Delete a training job"""
    deleted = await TrainingService.delete_training_job(job_id)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Training job '{job_id}' not found"
        )


# Datasets
@router.get("/datasets", response_model=List[Dataset])
async def list_datasets():
    """List all datasets"""
    datasets = await TrainingService.get_all_datasets()
    return datasets


@router.get("/datasets/{dataset_id}", response_model=Dataset)
async def get_dataset(dataset_id: str):
    """Get a specific dataset"""
    dataset = await TrainingService.get_dataset(dataset_id)
    
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found"
        )
    
    return dataset


@router.post("/datasets", response_model=Dataset, status_code=status.HTTP_201_CREATED)
async def create_dataset(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    file: UploadFile = File(...)
):
    """Upload a new dataset"""
    try:
        file_content = await file.read()
        dataset = await TrainingService.create_dataset(
            name=name,
            filename=file.filename or "dataset.txt",
            file_content=file_content,
            description=description
        )
        return dataset
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload dataset: {str(e)}"
        )


@router.delete("/datasets/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(dataset_id: str):
    """Delete a dataset"""
    deleted = await TrainingService.delete_dataset(dataset_id)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found"
        )


# Modelfile Creation
@router.post("/modelfile/create")
async def create_model_from_modelfile(instance_id: str, modelfile_data: ModelfileCreate):
    """Create a model from modelfile configuration"""
    instance = await ConfigService.get_instance(instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{instance_id}' not found"
        )
    
    if instance.status != "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Instance must be running to create models"
        )
    
    try:
        result = await TrainingService.create_model_from_modelfile(instance, modelfile_data)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create model: {str(e)}"
        )


# Web Scraping for Dataset Creation
@router.post("/datasets/scrape", response_model=Dataset, status_code=status.HTTP_201_CREATED)
async def create_dataset_from_scraping(scraping_request: ScrapingRequest):
    """Create a dataset by scraping public web data using natural language instructions"""
    instance = await ConfigService.get_instance(scraping_request.instance_id)
    
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Instance '{scraping_request.instance_id}' not found"
        )
    
    if instance.status != "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Instance must be running to interpret scraping instructions"
        )
    
    try:
        result = await ScrapingService.create_dataset_from_scraping(
            instance=instance,
            instructions=scraping_request.instructions,
            dataset_name=scraping_request.dataset_name,
            model_name=scraping_request.model_name or "llama3.2",
            description=scraping_request.description
        )
        return result["dataset"]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create dataset from scraping: {str(e)}"
        )
