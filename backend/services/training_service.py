"""
Training Service
Manages training jobs and datasets
"""
import json
import os
import uuid
from pathlib import Path
from typing import Dict, Optional, List, Any
from datetime import datetime
import aiofiles
import shutil

from models.training import TrainingJob, TrainingJobStatus, Dataset, ModelfileCreate
from services.ollama_service import OllamaService
from services.config_service import ConfigService
from models.instance import Instance


class TrainingService:
    """Service for managing training jobs and datasets"""
    
    _data_dir: Path = Path.home() / ".ollama-orchestrator" / "training"
    _datasets_dir: Path = _data_dir / "datasets"
    _jobs_file: Path = _data_dir / "jobs.json"
    _datasets_file: Path = _data_dir / "datasets.json"
    _initialized: bool = False
    
    @classmethod
    def initialize(cls):
        """Initialize the training service"""
        if cls._initialized:
            return
        
        cls._data_dir.mkdir(parents=True, exist_ok=True)
        cls._datasets_dir.mkdir(parents=True, exist_ok=True)
        
        if not cls._jobs_file.exists():
            cls._jobs_file.write_text(json.dumps({}, indent=2))
        
        if not cls._datasets_file.exists():
            cls._datasets_file.write_text(json.dumps({}, indent=2))
        
        cls._initialized = True
    
    # Training Jobs
    @classmethod
    async def _load_jobs(cls) -> Dict[str, dict]:
        """Load training jobs from storage"""
        if not cls._jobs_file.exists():
            return {}
        
        async with aiofiles.open(cls._jobs_file, 'r') as f:
            content = await f.read()
            return json.loads(content) if content else {}
    
    @classmethod
    async def _save_jobs(cls, jobs: Dict[str, dict]):
        """Save training jobs to storage"""
        async with aiofiles.open(cls._jobs_file, 'w') as f:
            await f.write(json.dumps(jobs, indent=2))
    
    @classmethod
    async def create_training_job(cls, job_data: Dict) -> TrainingJob:
        """Create a new training job"""
        now = datetime.utcnow().isoformat()
        
        job = TrainingJob(
            id=f"job_{uuid.uuid4().hex[:12]}",
            name=job_data["name"],
            instance_id=job_data["instance_id"],
            base_model=job_data["base_model"],
            dataset_id=job_data.get("dataset_id"),
            modelfile_content=job_data.get("modelfile_content"),
            status=TrainingJobStatus.PENDING,
            created_at=now,
            updated_at=now
        )
        
        jobs = await cls._load_jobs()
        jobs[job.id] = job.model_dump()
        await cls._save_jobs(jobs)
        
        return job
    
    @classmethod
    async def get_training_job(cls, job_id: str) -> Optional[TrainingJob]:
        """Get a training job by ID"""
        jobs = await cls._load_jobs()
        job_data = jobs.get(job_id)
        
        if job_data:
            return TrainingJob(**job_data)
        return None
    
    @classmethod
    async def get_all_training_jobs(cls) -> List[TrainingJob]:
        """Get all training jobs"""
        jobs = await cls._load_jobs()
        return [TrainingJob(**data) for data in jobs.values()]
    
    @classmethod
    async def update_training_job(cls, job: TrainingJob) -> TrainingJob:
        """Update a training job"""
        jobs = await cls._load_jobs()
        
        if job.id not in jobs:
            raise ValueError(f"Job '{job.id}' not found")
        
        job.updated_at = datetime.utcnow().isoformat()
        jobs[job.id] = job.model_dump()
        await cls._save_jobs(jobs)
        
        return job
    
    @classmethod
    async def delete_training_job(cls, job_id: str) -> bool:
        """Delete a training job"""
        jobs = await cls._load_jobs()
        
        if job_id not in jobs:
            return False
        
        del jobs[job_id]
        await cls._save_jobs(jobs)
        
        return True
    
    # Datasets
    @classmethod
    async def _load_datasets(cls) -> Dict[str, dict]:
        """Load datasets from storage"""
        if not cls._datasets_file.exists():
            return {}
        
        async with aiofiles.open(cls._datasets_file, 'r') as f:
            content = await f.read()
            return json.loads(content) if content else {}
    
    @classmethod
    async def _save_datasets(cls, datasets: Dict[str, dict]):
        """Save datasets to storage"""
        async with aiofiles.open(cls._datasets_file, 'w') as f:
            await f.write(json.dumps(datasets, indent=2))
    
    @classmethod
    async def create_dataset(cls, name: str, filename: str, file_content: bytes, description: Optional[str] = None) -> Dataset:
        """Create a new dataset"""
        now = datetime.utcnow().isoformat()
        dataset_id = f"ds_{uuid.uuid4().hex[:12]}"
        
        # Determine format from filename
        format_type = filename.split('.')[-1].lower() if '.' in filename else "txt"
        
        # Save file
        file_path = cls._datasets_dir / f"{dataset_id}_{filename}"
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(file_content)
        
        dataset = Dataset(
            id=dataset_id,
            name=name,
            filename=filename,
            size=len(file_content),
            format=format_type,
            created_at=now,
            description=description
        )
        
        datasets = await cls._load_datasets()
        datasets[dataset_id] = dataset.model_dump()
        await cls._save_datasets(datasets)
        
        return dataset
    
    @classmethod
    async def get_dataset(cls, dataset_id: str) -> Optional[Dataset]:
        """Get a dataset by ID"""
        datasets = await cls._load_datasets()
        dataset_data = datasets.get(dataset_id)
        
        if dataset_data:
            return Dataset(**dataset_data)
        return None
    
    @classmethod
    async def get_all_datasets(cls) -> List[Dataset]:
        """Get all datasets"""
        datasets = await cls._load_datasets()
        return [Dataset(**data) for data in datasets.values()]
    
    @classmethod
    async def delete_dataset(cls, dataset_id: str) -> bool:
        """Delete a dataset"""
        datasets = await cls._load_datasets()
        dataset_data = datasets.get(dataset_id)
        
        if not dataset_data:
            return False
        
        # Delete file
        filename = dataset_data.get("filename", "")
        file_path = cls._datasets_dir / f"{dataset_id}_{filename}"
        if file_path.exists():
            file_path.unlink()
        
        del datasets[dataset_id]
        await cls._save_datasets(datasets)
        
        return True
    
    @classmethod
    async def get_dataset_file_path(cls, dataset_id: str) -> Optional[Path]:
        """Get the file path for a dataset"""
        datasets = await cls._load_datasets()
        dataset_data = datasets.get(dataset_id)
        
        if not dataset_data:
            return None
        
        filename = dataset_data.get("filename", "")
        file_path = cls._datasets_dir / f"{dataset_id}_{filename}"
        
        if file_path.exists():
            return file_path
        return None
    
    @classmethod
    async def create_model_from_modelfile(cls, instance: Instance, modelfile_data: ModelfileCreate) -> Dict[str, Any]:
        """Create a model from modelfile configuration"""
        instance_url = OllamaService.get_instance_url(instance.config.port)
        
        # Build modelfile content
        modelfile_lines = []
        
        if modelfile_data.base_model:
            modelfile_lines.append(f"FROM {modelfile_data.base_model}")
        
        if modelfile_data.system_prompt:
            modelfile_lines.append(f'SYSTEM """{modelfile_data.system_prompt}"""')
        
        if modelfile_data.temperature is not None:
            modelfile_lines.append(f"PARAMETER temperature {modelfile_data.temperature}")
        
        if modelfile_data.top_p is not None:
            modelfile_lines.append(f"PARAMETER top_p {modelfile_data.top_p}")
        
        if modelfile_data.top_k is not None:
            modelfile_lines.append(f"PARAMETER top_k {modelfile_data.top_k}")
        
        if modelfile_data.num_ctx is not None:
            modelfile_lines.append(f"PARAMETER num_ctx {modelfile_data.num_ctx}")
        
        if modelfile_data.custom_parameters:
            for key, value in modelfile_data.custom_parameters.items():
                modelfile_lines.append(f"PARAMETER {key} {value}")
        
        modelfile_content = "\n".join(modelfile_lines)
        
        # Create model via Ollama API
        result = await OllamaService.create_model(
            instance_url,
            modelfile_data.name,
            modelfile_content,
            modelfile_data.base_model
        )
        
        return result
