"""
Orchestration Service
Handles Docker container management for Ollama instances
"""
import os
import docker
from docker.errors import DockerException, NotFound, APIError
from typing import Optional, Dict, Any
from datetime import datetime
import logging

from models.instance import Instance, InstanceStatus

logger = logging.getLogger(__name__)


class OrchestrationService:
    """Service for orchestrating Docker containers"""
    
    _client: Optional[docker.DockerClient] = None
    _initialized: bool = False
    _available: bool = False
    
    @classmethod
    def initialize(cls):
        """Initialize the Docker client"""
        if cls._initialized:
            return
        
        # Try to connect to Docker with multiple methods
        cls._available = False
        
        # Check for problematic DOCKER_HOST environment variable
        docker_host = os.environ.get('DOCKER_HOST', '')
        if docker_host and ('http+docker' in docker_host or docker_host.startswith('http+docker')):
            logger.warning(f"Invalid DOCKER_HOST detected: {docker_host}")
            logger.warning("This may be from a Docker context. Attempting direct socket connection...")
            # Temporarily unset it
            original_host = os.environ.pop('DOCKER_HOST', None)
        else:
            original_host = None
        
        # Try connection methods in order of preference
        # Prioritize direct socket connections to avoid environment/config issues
        connection_methods = [
            ("unix socket (direct)", lambda: docker.DockerClient(base_url='unix:///var/run/docker.sock')),
            ("unix socket (npipe for Windows)", lambda: docker.DockerClient(base_url='npipe:////./pipe/docker_engine')),
        ]
        
        # Only try from_env if we haven't removed DOCKER_HOST and it's not problematic
        if original_host is None and (not docker_host or 'http+docker' not in docker_host):
            connection_methods.append(("default environment", lambda: docker.from_env()))
        
        for method_name, method_func in connection_methods:
            try:
                logger.info(f"Attempting Docker connection via {method_name}...")
                cls._client = method_func()
                cls._client.ping()  # Test connection
                cls._available = True
                cls._initialized = True
                logger.info(f"Successfully connected to Docker via {method_name}")
                # Restore original_host if we removed it (for other processes)
                if original_host:
                    os.environ['DOCKER_HOST'] = original_host
                return
            except (DockerException, Exception) as e:
                logger.warning(f"Failed to connect via {method_name}: {str(e)}")
                continue
        
        # Restore original_host if we removed it
        if original_host:
            os.environ['DOCKER_HOST'] = original_host
        
        # If all methods fail, allow app to start but mark Docker as unavailable
        logger.error("Could not connect to Docker. The application will start, but container operations will be unavailable.")
        logger.error("Please ensure Docker is running and accessible.")
        logger.error("You may need to check your Docker context: 'docker context ls'")
        cls._initialized = True
        cls._available = False
    
    @classmethod
    def cleanup(cls):
        """Cleanup Docker client"""
        if cls._client:
            cls._client.close()
            cls._client = None
        cls._initialized = False
    
    @classmethod
    def _get_container_name(cls, instance: Instance) -> str:
        """Generate container name from instance"""
        return f"ollama-{instance.config.name}"
    
    @classmethod
    def _build_container_config(cls, instance: Instance) -> Dict[str, Any]:
        """Build Docker container configuration"""
        container_name = cls._get_container_name(instance)
        
        # Base configuration with security hardening
        config = {
            "image": "ollama/ollama:latest",
            "name": container_name,
            "detach": True,
            "ports": {f"{instance.config.port}/tcp": instance.config.port},
            "environment": {
                "OLLAMA_HOST": f"0.0.0.0:{instance.config.port}",
                **instance.config.environment
            },
            "restart_policy": {"Name": "unless-stopped"},
            # Security: Run as non-root user (if image supports it)
            # Note: Ollama image may require root, so this is optional
            # "user": "1000:1000",
            # Security: Drop all capabilities and add only what's needed
            "cap_drop": ["ALL"],
            # Security: Prevent privilege escalation
            "security_opt": ["no-new-privileges:true"],
        }
        
        # Add memory limit if specified
        if instance.config.memory_limit:
            config["mem_limit"] = instance.config.memory_limit
        
        # Add CPU limits for resource protection
        # Default: 50% of one CPU core
        config["cpu_quota"] = 50000  # 50% of CPU
        config["cpu_period"] = 100000
        
        # Add volumes if specified, otherwise use default or custom model persistence
        from pathlib import Path
        
        # Safe base directory for storage
        SAFE_BASE_DIR = Path.home() / ".ollama-orchestrator"
        SAFE_BASE_DIR = SAFE_BASE_DIR.resolve()
        
        if instance.config.volumes:
            # User-specified volumes (format: list of "host_path:container_path" strings)
            # or dict format {host_path: {bind: container_path, mode: "rw"}}
            # Note: Volume validation should be added here in production
            if isinstance(instance.config.volumes, list):
                config["volumes"] = instance.config.volumes
            else:
                config["volumes"] = instance.config.volumes
        else:
            # Use custom storage path if specified, otherwise use default
            if instance.config.custom_storage_path:
                user_path = Path(instance.config.custom_storage_path).expanduser().resolve()
                
                # Security: Ensure path is within safe base directory to prevent path traversal
                try:
                    # Check if resolved path is within safe base directory
                    user_path.relative_to(SAFE_BASE_DIR)
                except ValueError:
                    # Path is outside safe directory - use default instead
                    logger.warning(
                        f"Custom storage path '{instance.config.custom_storage_path}' is outside safe directory. "
                        f"Using default path instead."
                    )
                    model_storage = SAFE_BASE_DIR / "models" / instance.config.name
                else:
                    model_storage = user_path
            else:
                # Default: persist models to host filesystem
                # Models are stored in ~/.ollama-orchestrator/models/{instance_name}/
                model_storage = SAFE_BASE_DIR / "models" / instance.config.name
            
            model_storage.mkdir(parents=True, exist_ok=True)
            
            # Mount the models directory to persist across container restarts
            # Docker SDK format for bind mounts: {host_path: {bind: container_path, mode: "rw"}}
            config["volumes"] = {
                str(model_storage): {
                    "bind": "/root/.ollama",
                    "mode": "rw"
                }
            }
        
        # GPU support
        if instance.config.gpu:
            config["device_requests"] = [
                docker.types.DeviceRequest(count=-1, capabilities=[["gpu"]])
            ]
        
        return config
    
    @classmethod
    def is_available(cls) -> bool:
        """Check if Docker is available"""
        return cls._available and cls._client is not None
    
    @classmethod
    async def start_instance(cls, instance: Instance) -> Instance:
        """Start an Ollama instance container"""
        if not cls.is_available():
            raise RuntimeError(
                "Docker is not available. Please ensure Docker is running and accessible. "
                "Check the logs for connection details."
            )
        
        container_name = cls._get_container_name(instance)
        
        try:
            # Check if container already exists
            try:
                container = cls._client.containers.get(container_name)
                
                if container.status == "running":
                    instance.status = InstanceStatus.RUNNING
                    instance.container_id = container.id
                    return instance
                
                # Start existing container
                container.start()
                instance.status = InstanceStatus.RUNNING
                instance.container_id = container.id
                instance.updated_at = datetime.utcnow().isoformat()
                return instance
            
            except NotFound:
                # Create new container
                config = cls._build_container_config(instance)
                container = cls._client.containers.run(**config)
                
                instance.status = InstanceStatus.RUNNING
                instance.container_id = container.id
                instance.updated_at = datetime.utcnow().isoformat()
                return instance
        
        except APIError as e:
            instance.status = InstanceStatus.ERROR
            raise RuntimeError(f"Failed to start container: {str(e)}")
    
    @classmethod
    async def stop_instance(cls, instance: Instance) -> Instance:
        """Stop an Ollama instance container"""
        if not cls.is_available():
            raise RuntimeError(
                "Docker is not available. Please ensure Docker is running and accessible."
            )
        
        container_name = cls._get_container_name(instance)
        
        try:
            container = cls._client.containers.get(container_name)
            container.stop()
            
            instance.status = InstanceStatus.STOPPED
            instance.updated_at = datetime.utcnow().isoformat()
            return instance
        
        except NotFound:
            instance.status = InstanceStatus.STOPPED
            return instance
        
        except APIError as e:
            instance.status = InstanceStatus.ERROR
            raise RuntimeError(f"Failed to stop container: {str(e)}")
    
    @classmethod
    async def delete_instance(cls, instance: Instance) -> bool:
        """Delete an Ollama instance container"""
        if not cls.is_available():
            raise RuntimeError(
                "Docker is not available. Please ensure Docker is running and accessible."
            )
        
        container_name = cls._get_container_name(instance)
        
        try:
            container = cls._client.containers.get(container_name)
            container.remove(force=True)
            return True
        
        except NotFound:
            return True  # Already deleted
        
        except APIError as e:
            raise RuntimeError(f"Failed to delete container: {str(e)}")
    
    @classmethod
    async def get_instance_status(cls, instance: Instance) -> InstanceStatus:
        """Get the current status of an instance container"""
        if not cls.is_available():
            return InstanceStatus.ERROR
        
        container_name = cls._get_container_name(instance)
        
        try:
            container = cls._client.containers.get(container_name)
            container.reload()
            
            # Check actual container state
            if container.status == "running":
                return InstanceStatus.RUNNING
            elif container.status in ["exited", "stopped", "paused"]:
                return InstanceStatus.STOPPED
            else:
                # Container exists but in unknown state
                logger.warning(f"Container {container_name} in unknown state: {container.status}")
                return InstanceStatus.STOPPED
        
        except NotFound:
            # Container doesn't exist - check if it might be running with a different name
            # This can happen if container was started manually
            try:
                # Try to find by instance name pattern
                all_containers = cls._client.containers.list(all=True)
                for cont in all_containers:
                    if cont.name == container_name or instance.config.name in cont.name:
                        cont.reload()
                        if cont.status == "running":
                            logger.info(f"Found container {cont.name} matching instance {instance.config.name}")
                            return InstanceStatus.RUNNING
            except Exception as e:
                logger.debug(f"Error searching for containers: {e}")
            
            return InstanceStatus.STOPPED
        
        except APIError as e:
            logger.error(f"API error getting container status: {e}")
            return InstanceStatus.ERROR
    
    @classmethod
    async def sync_instance_status(cls, instance: Instance) -> Instance:
        """Sync instance status with actual container status"""
        if not cls.is_available():
            # If Docker is not available, keep existing status
            return instance
        
        status = await cls.get_instance_status(instance)
        instance.status = status
        instance.updated_at = datetime.utcnow().isoformat()
        
        if status == InstanceStatus.RUNNING and cls._client:
            container_name = cls._get_container_name(instance)
            try:
                # Try to get by expected name first
                container = cls._client.containers.get(container_name)
                instance.container_id = container.id
            except NotFound:
                # If not found, search for matching container
                try:
                    all_containers = cls._client.containers.list(all=True, filters={"status": "running"})
                    for cont in all_containers:
                        if cont.name == container_name or instance.config.name in cont.name:
                            cont.reload()
                            if cont.status == "running":
                                instance.container_id = cont.id
                                logger.info(f"Synced container ID for instance {instance.config.name}: {cont.id}")
                                break
                except Exception as e:
                    logger.debug(f"Error finding container for sync: {e}")
        
        return instance
    
    @classmethod
    async def get_instance_logs(cls, instance: Instance, tail: int = 100, follow: bool = False) -> str:
        """Get container logs for an instance"""
        if not cls.is_available():
            raise RuntimeError(
                "Docker is not available. Please ensure Docker is running and accessible."
            )
        
        container_name = cls._get_container_name(instance)
        
        try:
            container = cls._client.containers.get(container_name)
            logs_bytes = container.logs(tail=tail, follow=follow, timestamps=True)
            
            # Handle empty logs
            if not logs_bytes:
                return ""
            
            # Decode with error handling
            try:
                logs = logs_bytes.decode('utf-8')
            except UnicodeDecodeError:
                # Fallback to latin-1 if utf-8 fails
                logs = logs_bytes.decode('latin-1', errors='replace')
            
            return logs
        except NotFound:
            raise RuntimeError(f"Container '{container_name}' not found. The instance may not be running.")
        except APIError as e:
            raise RuntimeError(f"Failed to get logs: {str(e)}")
