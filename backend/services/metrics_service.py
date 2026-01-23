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
        """Get Docker container resource metrics with accurate calculations"""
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
                
                # Calculate CPU usage - improved accuracy
                cpu_percent = 0.0
                try:
                    cpu_stats = stats.get('cpu_stats', {})
                    precpu_stats = stats.get('precpu_stats', {})
                    
                    cpu_usage = cpu_stats.get('cpu_usage', {})
                    precpu_usage = precpu_stats.get('cpu_usage', {})
                    
                    # Get CPU deltas
                    cpu_delta = cpu_usage.get('total_usage', 0) - precpu_usage.get('total_usage', 0)
                    system_cpu_usage = cpu_stats.get('system_cpu_usage', 0)
                    presystem_cpu_usage = precpu_stats.get('system_cpu_usage', 0)
                    system_delta = system_cpu_usage - presystem_cpu_usage
                    
                    # Get number of CPUs
                    # Try to get from online_cpus first (more accurate)
                    num_cpus = cpu_stats.get('online_cpus', 0)
                    if num_cpus == 0:
                        # Fall back to counting per-CPU usage array
                        percpu_usage = cpu_usage.get('percpu_usage', [])
                        if percpu_usage:
                            num_cpus = len(percpu_usage)
                        else:
                            # Last resort: use system CPU count
                            num_cpus = psutil.cpu_count() or 1
                    
                    # Calculate CPU percentage
                    if system_delta > 0 and num_cpus > 0:
                        cpu_percent = (cpu_delta / system_delta) * num_cpus * 100.0
                        # Ensure CPU percent is within bounds
                        cpu_percent = max(0.0, min(100.0, cpu_percent))
                except (KeyError, TypeError, ZeroDivisionError) as e:
                    logger.warning(f"Failed to calculate CPU usage: {e}")
                    cpu_percent = 0.0
                
                # Memory usage - with validation
                memory_stats = stats.get('memory_stats', {})
                memory_usage = memory_stats.get('usage', 0)
                memory_limit = memory_stats.get('limit', 0)
                
                # Handle cases where limit might be 0 (unlimited)
                if memory_limit == 0:
                    # Try to get from host memory
                    try:
                        memory_limit = psutil.virtual_memory().total
                    except:
                        memory_limit = 0
                
                memory_percent = 0.0
                if memory_limit > 0:
                    memory_percent = (memory_usage / memory_limit) * 100.0
                    memory_percent = max(0.0, min(100.0, memory_percent))
                
                # Network stats - handle missing networks gracefully
                network_rx = 0
                network_tx = 0
                try:
                    networks = stats.get('networks', {})
                    if networks:
                        network_rx = sum(int(net.get('rx_bytes', 0)) for net in networks.values())
                        network_tx = sum(int(net.get('tx_bytes', 0)) for net in networks.values())
                except (KeyError, TypeError, ValueError) as e:
                    logger.debug(f"Failed to get network stats: {e}")
                
                # Block I/O - improved handling
                read_bytes = 0
                write_bytes = 0
                try:
                    blkio_stats = stats.get('blkio_stats', {})
                    io_service_bytes = blkio_stats.get('io_service_bytes_recursive', [])
                    
                    for item in io_service_bytes:
                        op = item.get('op', '')
                        value = item.get('value', 0)
                        if op == 'Read':
                            read_bytes += int(value)
                        elif op == 'Write':
                            write_bytes += int(value)
                except (KeyError, TypeError, ValueError) as e:
                    logger.debug(f"Failed to get I/O stats: {e}")
                
                # Process count
                pids = 0
                try:
                    pids_stats = stats.get('pids_stats', {})
                    pids = int(pids_stats.get('current', 0))
                except (KeyError, TypeError, ValueError):
                    pass
                
                return {
                    "container": {
                        "cpu_percent": round(cpu_percent, 2),
                        "memory_usage_bytes": int(memory_usage),
                        "memory_limit_bytes": int(memory_limit),
                        "memory_percent": round(memory_percent, 2),
                        "network_rx_bytes": int(network_rx),
                        "network_tx_bytes": int(network_tx),
                        "disk_read_bytes": int(read_bytes),
                        "disk_write_bytes": int(write_bytes),
                        "pids": pids
                    }
                }
            except docker.errors.NotFound:
                return {"container": {"error": "Container not found"}}
        except Exception as e:
            logger.error(f"Failed to get container metrics: {e}", exc_info=True)
            return {"container": {"error": str(e)}}
    
    @classmethod
    async def _get_ollama_metrics(cls, instance_url: str) -> Dict[str, Any]:
        """Get metrics from Ollama API with improved error handling"""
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
                    else:
                        logger.debug(f"Ollama version endpoint returned status {version_response.status_code}")
                except httpx.TimeoutException:
                    logger.debug(f"Timeout connecting to Ollama at {instance_url}")
                except httpx.ConnectError:
                    logger.debug(f"Connection error to Ollama at {instance_url}")
                except Exception as e:
                    logger.debug(f"Failed to get Ollama version: {e}")
                
                return {"ollama": {"version": "unknown", "status": "unreachable"}}
        except Exception as e:
            logger.error(f"Failed to get Ollama metrics: {e}")
            return {"ollama": {"error": str(e)}}
    
    @classmethod
    async def _get_model_metrics(cls, instance_url: str) -> List[Dict[str, Any]]:
        """Get metrics about models in the instance with validation"""
        try:
            models = await OllamaService.list_models(instance_url)
            model_metrics = []
            for model in models:
                try:
                    name = model.get("name", "")
                    size = model.get("size", 0)
                    modified_at = model.get("modified_at", "")
                    
                    # Validate and convert size to int
                    if isinstance(size, str):
                        try:
                            size = int(size)
                        except ValueError:
                            size = 0
                    else:
                        size = int(size) if size else 0
                    
                    if name:  # Only include models with valid names
                        model_metrics.append({
                            "name": name,
                            "size_bytes": max(0, size),  # Ensure non-negative
                            "modified_at": modified_at or ""
                        })
                except (KeyError, TypeError, ValueError) as e:
                    logger.debug(f"Failed to parse model data: {e}")
                    continue
            
            return model_metrics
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
        """Get system resource availability with accurate metrics"""
        try:
            is_wsl2 = cls._is_wsl2()
            
            # CPU - use proper interval for accurate measurement
            cpu_percent = 0.0
            cpu_count = 0
            cpu_freq_mhz = None
            try:
                # First call returns None, second call gives accurate reading
                psutil.cpu_percent(interval=0.1)
                cpu_percent = psutil.cpu_percent(interval=0.1)
                cpu_percent = max(0.0, min(100.0, cpu_percent))  # Ensure bounds
                
                cpu_count = psutil.cpu_count(logical=True) or 1
                cpu_freq = psutil.cpu_freq()
                if cpu_freq and cpu_freq.current:
                    cpu_freq_mhz = round(cpu_freq.current, 2)
            except Exception as e:
                logger.warning(f"Failed to get CPU metrics: {e}")
            
            # Memory - with validation
            memory_total = 0
            memory_available = 0
            memory_used = 0
            memory_percent = 0.0
            try:
                memory = psutil.virtual_memory()
                memory_total = int(memory.total)
                memory_available = int(memory.available)
                memory_used = int(memory.used)
                memory_percent = max(0.0, min(100.0, memory.percent))
            except Exception as e:
                logger.warning(f"Failed to get memory metrics: {e}")
            
            # Swap - with validation
            swap_total = 0
            swap_used = 0
            swap_percent = 0.0
            try:
                swap = psutil.swap_memory()
                swap_total = int(swap.total)
                swap_used = int(swap.used)
                swap_percent = max(0.0, min(100.0, swap.percent))
            except Exception as e:
                logger.warning(f"Failed to get swap metrics: {e}")
            
            # Get all disks (including Windows drives if in WSL2)
            all_disks = cls._get_all_disks()
            
            # Primary disk (root filesystem) - with error handling
            primary_disk_total = 0
            primary_disk_used = 0
            primary_disk_free = 0
            primary_disk_percent = 0.0
            try:
                primary_disk = psutil.disk_usage('/')
                primary_disk_total = int(primary_disk.total)
                primary_disk_used = int(primary_disk.used)
                primary_disk_free = int(primary_disk.free)
                primary_disk_percent = max(0.0, min(100.0, primary_disk.percent))
            except Exception as e:
                logger.warning(f"Failed to get primary disk metrics: {e}")
            
            # Network - with validation
            network_bytes_sent = 0
            network_bytes_recv = 0
            network_packets_sent = 0
            network_packets_recv = 0
            try:
                net_io = psutil.net_io_counters()
                if net_io:
                    network_bytes_sent = int(net_io.bytes_sent)
                    network_bytes_recv = int(net_io.bytes_recv)
                    network_packets_sent = int(net_io.packets_sent)
                    network_packets_recv = int(net_io.packets_recv)
            except Exception as e:
                logger.warning(f"Failed to get network metrics: {e}")
            
            # GPU (if available)
            gpu_info = cls._get_gpu_info()
            
            # Try to get WSL2 memory limit if in WSL2
            wsl2_memory_limit = None
            if is_wsl2:
                try:
                    # Try reading /proc/meminfo directly
                    with open('/proc/meminfo', 'r') as f:
                        meminfo = f.read()
                        # Look for MemTotal
                        for line in meminfo.split('\n'):
                            if line.startswith('MemTotal:'):
                                # This is usually the WSL2 allocated memory
                                parts = line.split()
                                if len(parts) >= 2:
                                    try:
                                        wsl2_memory_limit = int(parts[1]) * 1024  # Convert from KB to bytes
                                    except ValueError:
                                        pass
                                break
                except (FileNotFoundError, PermissionError, ValueError) as e:
                    logger.debug(f"Could not read WSL2 memory limit: {e}")
            
            result = {
                "timestamp": datetime.utcnow().isoformat(),
                "is_wsl2": is_wsl2,
                "cpu": {
                    "percent": round(cpu_percent, 2),
                    "count": cpu_count,
                    "frequency_mhz": cpu_freq_mhz,
                    "available_percent": round(max(0.0, 100.0 - cpu_percent), 2)
                },
                "memory": {
                    "total_bytes": memory_total,
                    "available_bytes": memory_available,
                    "used_bytes": memory_used,
                    "percent": round(memory_percent, 2),
                    "available_percent": round(max(0.0, 100.0 - memory_percent), 2),
                    "wsl2_limit_bytes": wsl2_memory_limit
                },
                "swap": {
                    "total_bytes": swap_total,
                    "used_bytes": swap_used,
                    "percent": round(swap_percent, 2),
                    "available_bytes": max(0, swap_total - swap_used)
                },
                "disk": {
                    "total_bytes": primary_disk_total,
                    "used_bytes": primary_disk_used,
                    "free_bytes": primary_disk_free,
                    "percent": round(primary_disk_percent, 2),
                    "available_percent": round(max(0.0, 100.0 - primary_disk_percent), 2),
                    "mountpoint": "/"
                },
                "all_disks": all_disks,
                "network": {
                    "bytes_sent": network_bytes_sent,
                    "bytes_recv": network_bytes_recv,
                    "packets_sent": network_packets_sent,
                    "packets_recv": network_packets_recv
                },
                "gpu": gpu_info
            }
            
            return result
        except Exception as e:
            logger.error(f"Failed to get system resources: {e}", exc_info=True)
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    @classmethod
    def _get_gpu_info(cls) -> Dict[str, Any]:
        """Get GPU information if available with improved parsing"""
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
            
            if result.returncode == 0 and result.stdout:
                gpus = []
                for line in result.stdout.strip().split('\n'):
                    if line and line.strip():
                        parts = [p.strip() for p in line.split(',')]
                        if len(parts) >= 6:
                            try:
                                # Parse numeric values more robustly
                                def safe_int(value: str) -> int:
                                    """Safely parse integer, handling various formats"""
                                    try:
                                        # Remove any non-numeric characters except minus
                                        cleaned = ''.join(c for c in value if c.isdigit() or c == '-')
                                        return int(cleaned) if cleaned else 0
                                    except (ValueError, TypeError):
                                        return 0
                                
                                gpus.append({
                                    "name": parts[0] or "Unknown GPU",
                                    "memory_total_mb": safe_int(parts[1]),
                                    "memory_used_mb": safe_int(parts[2]),
                                    "memory_free_mb": safe_int(parts[3]),
                                    "utilization_percent": max(0, min(100, safe_int(parts[4]))),  # Bound 0-100
                                    "temperature_c": safe_int(parts[5])
                                })
                            except (ValueError, IndexError) as e:
                                logger.debug(f"Failed to parse GPU line '{line}': {e}")
                                continue
                
                if gpus:
                    return {"available": True, "count": len(gpus), "gpus": gpus}
        except FileNotFoundError:
            # nvidia-smi not found, no GPUs available
            pass
        except subprocess.TimeoutExpired:
            logger.debug("GPU detection timed out")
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
