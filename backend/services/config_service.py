"""
Configuration Service
Manages instance configurations and persistence
"""
import json
import os
from pathlib import Path
from typing import Dict, Optional, List
from datetime import datetime
import aiofiles

from models.instance import Instance, InstanceConfig, InstanceStatus


class ConfigService:
    """Service for managing instance configurations"""
    
    _config_dir: Path = Path.home() / ".ollama-orchestrator"
    _instances_file: Path = _config_dir / "instances.json"
    _initialized: bool = False
    
    @classmethod
    def initialize(cls):
        """Initialize the configuration service"""
        if cls._initialized:
            return
        
        cls._config_dir.mkdir(exist_ok=True)
        if not cls._instances_file.exists():
            cls._instances_file.write_text(json.dumps({}, indent=2))
        
        cls._initialized = True
    
    @classmethod
    async def _load_instances(cls) -> Dict[str, dict]:
        """Load instances from storage"""
        if not cls._instances_file.exists():
            return {}
        
        async with aiofiles.open(cls._instances_file, 'r') as f:
            content = await f.read()
            return json.loads(content) if content else {}
    
    @classmethod
    async def _save_instances(cls, instances: Dict[str, dict]):
        """Save instances to storage"""
        async with aiofiles.open(cls._instances_file, 'w') as f:
            await f.write(json.dumps(instances, indent=2))
    
    @classmethod
    async def create_instance(cls, instance: Instance) -> Instance:
        """Create a new instance configuration"""
        instances = await cls._load_instances()
        
        # Check for duplicate name
        for inst_data in instances.values():
            if inst_data['config']['name'] == instance.config.name:
                raise ValueError(f"Instance with name '{instance.config.name}' already exists")
        
        instances[instance.id] = instance.model_dump()
        await cls._save_instances(instances)
        
        return instance
    
    @classmethod
    async def get_instance(cls, instance_id: str) -> Optional[Instance]:
        """Get an instance by ID"""
        instances = await cls._load_instances()
        instance_data = instances.get(instance_id)
        
        if instance_data:
            return Instance(**instance_data)
        return None
    
    @classmethod
    async def get_all_instances(cls) -> List[Instance]:
        """Get all instances"""
        instances = await cls._load_instances()
        return [Instance(**data) for data in instances.values()]
    
    @classmethod
    async def update_instance(cls, instance: Instance) -> Instance:
        """Update an instance configuration"""
        instances = await cls._load_instances()
        
        if instance.id not in instances:
            raise ValueError(f"Instance '{instance.id}' not found")
        
        # Check for duplicate name (excluding current instance)
        for inst_id, inst_data in instances.items():
            if inst_id != instance.id and inst_data['config']['name'] == instance.config.name:
                raise ValueError(f"Instance with name '{instance.config.name}' already exists")
        
        instances[instance.id] = instance.model_dump()
        await cls._save_instances(instances)
        
        return instance
    
    @classmethod
    async def delete_instance(cls, instance_id: str) -> bool:
        """Delete an instance configuration"""
        instances = await cls._load_instances()
        
        if instance_id not in instances:
            return False
        
        del instances[instance_id]
        await cls._save_instances(instances)
        
        return True
    
    @classmethod
    async def get_instance_by_name(cls, name: str) -> Optional[Instance]:
        """Get an instance by name"""
        instances = await cls._load_instances()
        
        for instance_data in instances.values():
            if instance_data['config']['name'] == name:
                return Instance(**instance_data)
        
        return None
