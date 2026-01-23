"""
Instance data models
"""
from typing import Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator


class InstanceStatus(str, Enum):
    """Instance status enumeration"""
    RUNNING = "running"
    STOPPED = "stopped"
    STARTING = "starting"
    STOPPING = "stopping"
    ERROR = "error"


class InstanceConfig(BaseModel):
    """Instance configuration model"""
    name: str = Field(..., min_length=1, max_length=50, description="Unique instance name")
    model: str = Field(default="llama2", description="Ollama model to use")
    port: int = Field(default=11434, ge=1024, le=65535, description="Port for Ollama API")
    gpu: bool = Field(default=False, description="Enable GPU support")
    memory_limit: Optional[str] = Field(default=None, description="Memory limit (e.g., '4g')")
    environment: Dict[str, str] = Field(default_factory=dict, description="Environment variables")
    volumes: Dict[str, str] = Field(default_factory=dict, description="Volume mappings")
    custom_storage_path: Optional[str] = Field(default=None, description="Custom path for storing Ollama models on host (default: ~/.ollama-orchestrator/models/{name})")
    
    @validator('name')
    def validate_name(cls, v):
        """Validate instance name - alphanumeric with dashes/underscores only"""
        if not v:
            raise ValueError('Instance name cannot be empty')
        # Allow alphanumeric, dashes, underscores
        if not all(c.isalnum() or c in '-_' for c in v):
            raise ValueError('Instance name must contain only alphanumeric characters, dashes, and underscores')
        return v.lower()
    
    @validator('port')
    def validate_port(cls, v):
        """Validate port is in safe range"""
        if v < 1024 or v > 65535:
            raise ValueError('Port must be between 1024 and 65535')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "my-ollama-instance",
                "model": "llama2",
                "port": 11434,
                "gpu": False,
                "memory_limit": "4g",
                "environment": {},
                "volumes": {}
            }
        }


class Instance(BaseModel):
    """Instance model with status"""
    id: str = Field(..., description="Instance ID")
    config: InstanceConfig = Field(..., description="Instance configuration")
    status: InstanceStatus = Field(..., description="Current instance status")
    container_id: Optional[str] = Field(default=None, description="Docker container ID")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "inst_123",
                "config": {
                    "name": "my-ollama-instance",
                    "model": "llama2",
                    "port": 11434,
                    "gpu": False
                },
                "status": "running",
                "container_id": "abc123",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }


class InstanceCreate(BaseModel):
    """Request model for creating an instance"""
    config: InstanceConfig = Field(..., description="Instance configuration")


class InstanceUpdate(BaseModel):
    """Request model for updating an instance"""
    config: Optional[InstanceConfig] = Field(default=None, description="Updated configuration")
