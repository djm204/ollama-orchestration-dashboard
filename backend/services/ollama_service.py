"""
Ollama Management Service
Handles all Ollama operations: models, training, modelfiles
"""
import httpx
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class OllamaService:
    """Service for managing Ollama models and operations"""
    
    @staticmethod
    async def _make_request(instance_url: str, endpoint: str, method: str = "GET", json_data: Optional[Dict] = None) -> Any:
        """Make HTTP request to Ollama API"""
        url = f"{instance_url}/api/{endpoint}"
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                if method == "GET":
                    response = await client.get(url)
                elif method == "POST":
                    response = await client.post(url, json=json_data)
                elif method == "DELETE":
                    response = await client.delete(url)
                else:
                    raise ValueError(f"Unsupported method: {method}")
                
                response.raise_for_status()
                return response.json() if response.content else {}
        except httpx.HTTPError as e:
            logger.error(f"Ollama API error: {e}")
            raise RuntimeError(f"Failed to communicate with Ollama: {str(e)}")
    
    @classmethod
    async def list_models(cls, instance_url: str) -> List[Dict[str, Any]]:
        """List all available models in Ollama instance"""
        try:
            data = await cls._make_request(instance_url, "tags")
            models = data.get("models", [])
            return [
                {
                    "name": model.get("name", ""),
                    "size": model.get("size", 0),
                    "modified_at": model.get("modified_at", ""),
                    "digest": model.get("digest", ""),
                }
                for model in models
            ]
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []
    
    @classmethod
    async def pull_model(cls, instance_url: str, model_name: str) -> Dict[str, Any]:
        """Pull a model from Ollama registry"""
        try:
            # Start pull request
            response = await cls._make_request(
                instance_url,
                "pull",
                method="POST",
                json_data={"name": model_name}
            )
            return {"status": "pulling", "model": model_name}
        except Exception as e:
            logger.error(f"Failed to pull model {model_name}: {e}")
            raise RuntimeError(f"Failed to pull model: {str(e)}")
    
    @classmethod
    async def pull_model_stream(cls, instance_url: str, model_name: str):
        """Stream pull progress from Ollama API"""
        import httpx
        import json
        url = f"{instance_url}/api/pull"
        
        async with httpx.AsyncClient(timeout=1800.0) as client:  # 30 minute timeout for large models
            async with client.stream(
                "POST",
                url,
                json={"name": model_name}
            ) as response:
                response.raise_for_status()
                total_size = 0
                completed_size = 0
                
                async for line in response.aiter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            
                            # Parse Ollama's progress format
                            # Ollama sends events like:
                            # {"status": "pulling manifest", ...}
                            # {"status": "downloading", "digest": "...", "total": 100, "completed": 50}
                            # {"status": "success"}
                            
                            progress_data = {
                                "status": data.get("status", "downloading"),
                                "digest": data.get("digest"),
                            }
                            
                            # Handle size progress
                            if "total" in data:
                                total_size = data.get("total", 0)
                                progress_data["total"] = total_size
                            
                            if "completed" in data:
                                completed_size = data.get("completed", 0)
                                progress_data["completed"] = completed_size
                            
                            # If we have accumulated totals, use them
                            if total_size > 0:
                                progress_data["total"] = total_size
                                progress_data["completed"] = completed_size
                            
                            yield progress_data
                            
                            # Check if complete
                            if data.get("status") == "success":
                                yield {"status": "success", "completed": total_size, "total": total_size}
                                break
                                
                        except json.JSONDecodeError:
                            continue
                        except Exception as e:
                            logger.error(f"Error parsing pull progress: {e}")
                            yield {"status": "error", "error": str(e)}
                            break
    
    @classmethod
    async def delete_model(cls, instance_url: str, model_name: str) -> bool:
        """Delete a model from Ollama instance"""
        try:
            await cls._make_request(
                instance_url,
                f"delete",
                method="DELETE",
                json_data={"name": model_name}
            )
            return True
        except Exception as e:
            logger.error(f"Failed to delete model {model_name}: {e}")
            raise RuntimeError(f"Failed to delete model: {str(e)}")
    
    @classmethod
    async def create_model(cls, instance_url: str, model_name: str, modelfile_content: str, base_model: Optional[str] = None) -> Dict[str, Any]:
        """Create a custom model using Modelfile"""
        try:
            # Create modelfile
            modelfile_data = {
                "name": model_name,
                "modelfile": modelfile_content
            }
            
            if base_model:
                modelfile_data["from"] = base_model
            
            response = await cls._make_request(
                instance_url,
                "create",
                method="POST",
                json_data=modelfile_data
            )
            return {"status": "created", "model": model_name}
        except Exception as e:
            logger.error(f"Failed to create model {model_name}: {e}")
            raise RuntimeError(f"Failed to create model: {str(e)}")
    
    @classmethod
    async def show_model(cls, instance_url: str, model_name: str) -> Dict[str, Any]:
        """Get model details and modelfile"""
        try:
            data = await cls._make_request(
                instance_url,
                "show",
                method="POST",
                json_data={"name": model_name}
            )
            return data
        except Exception as e:
            logger.error(f"Failed to show model {model_name}: {e}")
            raise RuntimeError(f"Failed to get model details: {str(e)}")
    
    @classmethod
    def get_instance_url(cls, instance_port: int) -> str:
        """Get Ollama API URL for an instance"""
        return f"http://localhost:{instance_port}"
