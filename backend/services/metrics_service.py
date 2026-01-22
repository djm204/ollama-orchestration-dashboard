"""
Metrics Service
Collects metrics from Ollama instances and system resources
"""
import httpx
import psutil
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import docker

from services.ollama_service import OllamaService
from models.instance import Instance

logger = logging.getLogger(__name__)


class MetricsService:
    """Service for collecting metrics from Ollama instances and system"""
    
    @classmethod
    async def get_instance_metrics(cls, instance: Instance) -> Dict[str, Any]:
        """Get comprehensive metrics for an Ollama instance"""
        if instance.status != "running":
            return {
                "status": "stopped",
                "error": "Instance is not running"
            }
        
        instance_url = OllamaService.get_instance_url(instance.config.port)
        metrics = {
            "instance_id": instance.id,
            "instance_name": instance.config.name,
            "timestamp": datetime.utcnow().isoformat(),
            "status": "running"
        }
        
        try:
            # Get container metrics
            container_metrics = await cls._get_container_metrics(instance)
            metrics.update(container_metrics)
            
            # Get Ollama API metrics
            ollama_metrics = await cls._get_ollama_metrics(instance_url)
            metrics.update(ollama_metrics)
            
            # Get model usage metrics
            model_metrics = await cls._get_model_metrics(instance_url)
            metrics["models"] = model_metrics
            
        except Exception as e:
            logger.error(f"Failed to collect metrics for instance {instance.id}: {e}")
            metrics["error"] = str(e)
        
        return metrics
    
    @classmethod
    async def _get_container_metrics(cls, instance: Instance) -> Dict[str, Any]:
        """Get Docker container resource metrics"""
        try:
            from services.orchestration_service import OrchestrationService
            if not OrchestrationService.is_available():
                return {"container": {"error": "Docker not available"}}
            
            # Access the Docker client from OrchestrationService
            client = OrchestrationService._client
            if not client:
                return {"container": {"error": "Docker client not initialized"}}
            
            container_name = f"ollama-{instance.config.name}"
            
            try:
                container = client.containers.get(container_name)
                stats = container.stats(stream=False)
                
                # Calculate CPU usage
                cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - stats['precpu_stats']['cpu_usage']['total_usage']
                system_delta = stats['cpu_stats']['system_cpu_usage'] - stats['precpu_stats']['system_cpu_usage']
                cpu_percent = 0.0
                if system_delta > 0:
                    cpu_percent = (cpu_delta / system_delta) * len(stats['cpu_stats']['cpu_usage']['percpu_usage']) * 100
                
                # Memory usage
                memory_usage = stats['memory_stats'].get('usage', 0)
                memory_limit = stats['memory_stats'].get('limit', 0)
                memory_percent = (memory_usage / memory_limit * 100) if memory_limit > 0 else 0
                
                # Network stats
                networks = stats.get('networks', {})
                network_rx = sum(net.get('rx_bytes', 0) for net in networks.values())
                network_tx = sum(net.get('tx_bytes', 0) for net in networks.values())
                
                # Block I/O
                io_stats = stats.get('blkio_stats', {}).get('io_service_bytes_recursive', [])
                read_bytes = sum(item.get('value', 0) for item in io_stats if item.get('op') == 'Read')
                write_bytes = sum(item.get('value', 0) for item in io_stats if item.get('op') == 'Write')
                
                return {
                    "container": {
                        "cpu_percent": round(cpu_percent, 2),
                        "memory_usage_bytes": memory_usage,
                        "memory_limit_bytes": memory_limit,
                        "memory_percent": round(memory_percent, 2),
                        "network_rx_bytes": network_rx,
                        "network_tx_bytes": network_tx,
                        "disk_read_bytes": read_bytes,
                        "disk_write_bytes": write_bytes,
                        "pids": stats.get('pids_stats', {}).get('current', 0)
                    }
                }
            except docker.errors.NotFound:
                return {"container": {"error": "Container not found"}}
        except Exception as e:
            logger.error(f"Failed to get container metrics: {e}")
            return {"container": {"error": str(e)}}
    
    @classmethod
    async def _get_ollama_metrics(cls, instance_url: str) -> Dict[str, Any]:
        """Get metrics from Ollama API"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                # Try to get version info
                try:
                    version_response = await client.get(f"{instance_url}/api/version")
                    if version_response.status_code == 200:
                        version_data = version_response.json()
                        return {
                            "ollama": {
                                "version": version_data.get("version", "unknown"),
                                "modelfile_version": version_data.get("modelfile_version", "unknown")
                            }
                        }
                except:
                    pass
                
                return {"ollama": {"version": "unknown"}}
        except Exception as e:
            logger.error(f"Failed to get Ollama metrics: {e}")
            return {"ollama": {"error": str(e)}}
    
    @classmethod
    async def _get_model_metrics(cls, instance_url: str) -> List[Dict[str, Any]]:
        """Get metrics about models in the instance"""
        try:
            models = await OllamaService.list_models(instance_url)
            return [
                {
                    "name": model.get("name", ""),
                    "size_bytes": model.get("size", 0),
                    "modified_at": model.get("modified_at", "")
                }
                for model in models
            ]
        except Exception as e:
            logger.error(f"Failed to get model metrics: {e}")
            return []
    
    @classmethod
    def _is_wsl2(cls) -> bool:
        """Detect if running in WSL2"""
        try:
            import platform
            # Check kernel version
            if 'microsoft' in platform.uname().release.lower() or 'wsl' in platform.uname().release.lower():
                return True
            # Check /proc/version
            try:
                with open('/proc/version', 'r') as f:
                    version = f.read().lower()
                    if 'microsoft' in version or 'wsl' in version:
                        return True
            except:
                pass
            return False
        except:
            return False
    
    @classmethod
    def _get_all_disks(cls) -> List[Dict[str, Any]]:
        """Get disk usage for all mounted filesystems"""
        disks = []
        try:
            partitions = psutil.disk_partitions()
            for partition in partitions:
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    disks.append({
                        "device": partition.device,
                        "mountpoint": partition.mountpoint,
                        "fstype": partition.fstype,
                        "total_bytes": usage.total,
                        "used_bytes": usage.used,
                        "free_bytes": usage.free,
                        "percent": round(usage.percent, 2)
                    })
                except PermissionError:
                    # Skip partitions we can't access
                    continue
        except Exception as e:
            logger.debug(f"Failed to get all disks: {e}")
        return disks
    
    @classmethod
    async def get_system_resources(cls) -> Dict[str, Any]:
        """Get system resource availability"""
        try:
            is_wsl2 = cls._is_wsl2()
            
            # CPU
            cpu_percent = psutil.cpu_percent(interval=0.1)
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()
            
            # Memory
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Get all disks (including Windows drives if in WSL2)
            all_disks = cls._get_all_disks()
            # Primary disk (root filesystem)
            primary_disk = psutil.disk_usage('/')
            
            # Network
            net_io = psutil.net_io_counters()
            
            # GPU (if available)
            gpu_info = cls._get_gpu_info()
            
            # Try to get WSL2 memory limit if in WSL2
            wsl2_memory_limit = None
            if is_wsl2:
                try:
                    # Check .wslconfig or try to get from /proc/meminfo
                    # WSL2 might show host memory in some cases, but usually limited
                    # Try to read from Windows if possible
                    import subprocess
                    # Try wsl.exe to get host info (if available)
                    try:
                        result = subprocess.run(
                            ['wsl.exe', '--', 'cat', '/proc/meminfo'],
                            capture_output=True,
                            text=True,
                            timeout=2
                        )
                    except:
                        # Try reading /proc/meminfo directly
                        with open('/proc/meminfo', 'r') as f:
                            meminfo = f.read()
                            # Look for MemTotal
                            for line in meminfo.split('\n'):
                                if line.startswith('MemTotal:'):
                                    # This is usually the WSL2 allocated memory
                                    parts = line.split()
                                    if len(parts) >= 2:
                                        wsl2_memory_limit = int(parts[1]) * 1024  # Convert from KB to bytes
                except:
                    pass
            
            result = {
                "timestamp": datetime.utcnow().isoformat(),
                "is_wsl2": is_wsl2,
                "cpu": {
                    "percent": round(cpu_percent, 2),
                    "count": cpu_count,
                    "frequency_mhz": round(cpu_freq.current, 2) if cpu_freq else None,
                    "available_percent": round(100 - cpu_percent, 2)
                },
                "memory": {
                    "total_bytes": memory.total,
                    "available_bytes": memory.available,
                    "used_bytes": memory.used,
                    "percent": round(memory.percent, 2),
                    "available_percent": round(100 - memory.percent, 2),
                    "wsl2_limit_bytes": wsl2_memory_limit
                },
                "swap": {
                    "total_bytes": swap.total,
                    "used_bytes": swap.used,
                    "percent": round(swap.percent, 2),
                    "available_bytes": swap.total - swap.used
                },
                "disk": {
                    "total_bytes": primary_disk.total,
                    "used_bytes": primary_disk.used,
                    "free_bytes": primary_disk.free,
                    "percent": round(primary_disk.percent, 2),
                    "available_percent": round(100 - primary_disk.percent, 2),
                    "mountpoint": "/"
                },
                "all_disks": all_disks,
                "network": {
                    "bytes_sent": net_io.bytes_sent,
                    "bytes_recv": net_io.bytes_recv,
                    "packets_sent": net_io.packets_sent,
                    "packets_recv": net_io.packets_recv
                },
                "gpu": gpu_info
            }
            
            return result
        except Exception as e:
            logger.error(f"Failed to get system resources: {e}")
            return {"error": str(e)}
    
    @classmethod
    def _get_gpu_info(cls) -> Dict[str, Any]:
        """Get GPU information if available"""
        try:
            import subprocess
            # Try nvidia-smi
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu', 
                 '--format=csv,noheader,nounits'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                gpus = []
                for line in result.stdout.strip().split('\n'):
                    if line:
                        parts = [p.strip() for p in line.split(',')]
                        if len(parts) >= 6:
                            gpus.append({
                                "name": parts[0],
                                "memory_total_mb": int(parts[1]) if parts[1].isdigit() else 0,
                                "memory_used_mb": int(parts[2]) if parts[2].isdigit() else 0,
                                "memory_free_mb": int(parts[3]) if parts[3].isdigit() else 0,
                                "utilization_percent": int(parts[4]) if parts[4].isdigit() else 0,
                                "temperature_c": int(parts[5]) if parts[5].isdigit() else 0
                            })
                return {"available": True, "count": len(gpus), "gpus": gpus}
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
        except Exception as e:
            logger.debug(f"GPU detection failed: {e}")
        
        return {"available": False, "count": 0, "gpus": []}
    
    @classmethod
    async def get_all_instances_metrics(cls, instances: List[Instance]) -> List[Dict[str, Any]]:
        """Get metrics for all instances"""
        import asyncio
        tasks = [cls.get_instance_metrics(instance) for instance in instances]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        metrics_list = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Error collecting metrics: {result}")
                metrics_list.append({"error": str(result)})
            else:
                metrics_list.append(result)
        
        return metrics_list
