"""
Training and model management data models
"""
from typing import Optional, Dict, Any, List
from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime


class TrainingJobStatus(str, Enum):
    """Training job status enumeration"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TrainingJob(BaseModel):
    """Training job model"""
    id: str = Field(..., description="Job ID")
    name: str = Field(..., description="Job name")
    instance_id: str = Field(..., description="Associated instance ID")
    base_model: str = Field(..., description="Base model name")
    dataset_id: Optional[str] = Field(default=None, description="Dataset ID")
    modelfile_content: Optional[str] = Field(default=None, description="Modelfile content")
    status: TrainingJobStatus = Field(..., description="Job status")
    progress: float = Field(default=0.0, description="Progress percentage (0-100)")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")
    output_model: Optional[str] = Field(default=None, description="Output model name")


class Dataset(BaseModel):
    """Dataset model"""
    id: str = Field(..., description="Dataset ID")
    name: str = Field(..., description="Dataset name")
    filename: str = Field(..., description="Original filename")
    size: int = Field(..., description="File size in bytes")
    format: str = Field(..., description="File format (jsonl, txt, csv)")
    created_at: str = Field(..., description="Creation timestamp")
    description: Optional[str] = Field(default=None, description="Dataset description")


class ModelInfo(BaseModel):
    """Model information model"""
    name: str = Field(..., description="Model name")
    size: int = Field(..., description="Model size in bytes")
    modified_at: str = Field(..., description="Last modified timestamp")
    digest: str = Field(..., description="Model digest")
    is_custom: bool = Field(default=False, description="Whether model is custom/trained")


class ModelfileCreate(BaseModel):
    """Request model for creating a modelfile-based model"""
    name: str = Field(..., description="Model name")
    base_model: Optional[str] = Field(default=None, description="Base model name")
    system_prompt: Optional[str] = Field(default=None, description="System prompt")
    temperature: Optional[float] = Field(default=None, description="Temperature")
    top_p: Optional[float] = Field(default=None, description="Top P")
    top_k: Optional[int] = Field(default=None, description="Top K")
    num_ctx: Optional[int] = Field(default=None, description="Context window size")
    custom_parameters: Optional[Dict[str, Any]] = Field(default=None, description="Custom parameters")


class TrainingJobCreate(BaseModel):
    """Request model for creating a training job"""
    name: str = Field(..., description="Job name")
    instance_id: str = Field(..., description="Instance ID")
    base_model: str = Field(..., description="Base model name")
    dataset_id: Optional[str] = Field(default=None, description="Dataset ID")
    modelfile_content: Optional[str] = Field(default=None, description="Modelfile content")


class ScrapingRequest(BaseModel):
    """Request model for creating a dataset via web scraping"""
    instance_id: str = Field(..., description="Instance ID to use for LLM interpretation")
    instructions: str = Field(..., description="Natural language instructions for scraping")
    dataset_name: str = Field(..., description="Name for the created dataset")
    model_name: Optional[str] = Field(default="llama3.2", description="Ollama model to use for interpretation")
    description: Optional[str] = Field(default=None, description="Optional description for the dataset")
