
"""
RunPod GPU Manager - ITERATION 3: Complete Implementation
Implements RunPod API Integration, Worker Management, Health Monitoring,
Error Handling, und Integration Tests
"""

import asyncio
import logging
import time
import json
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set, Callable, Any
from enum import Enum
import threading
from collections import defaultdict
import requests
import base64
from datetime import datetime, timedelta

# Graceful fallback for missing dependencies
try:
    import py3nvml.py3nvml as nvml
    GPU_MONITORING_AVAILABLE = True
except ImportError:
    GPU_MONITORING_AVAILABLE = False
    nvml = None

try:
    from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, generate_latest
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    # Mock metrics
    class Counter:
        def __init__(self, *args, **kwargs): 
            self._value = 0
        def inc(self, *args, **kwargs): 
            self._value += 1
        def add(self, *args, **kwargs): 
            self._value += args[0] if args else 1
    
    class Histogram:
        def __init__(self, *args, **kwargs): pass
        def observe(self, *args, **kwargs): pass
    
    class Gauge:
        def __init__(self, *args, **kwargs): 
            self._value = 0
        def set(self, *args, **kwargs): 
            self._value = args[0] if args else 0
        def inc(self, *args, **kwargs): 
            self._value += 1
        def dec(self, *args, **kwargs): 
            self._value -= 1

# Logging Configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RunPodWorkerState(Enum):
    """RunPod GPU Worker States"""
    CREATING = "CREATING"
    ACTIVE = "ACTIVE"
    STOPPING = "STOPPING"
    STOPPED = "STOPPED"
    TERMINATING = "TERMINATING"
    TERMINATED = "TERMINATED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"

class RunPodGPUType(Enum):
    """Supported GPU Types"""
    RTX_4090 = "NVIDIA RTX 4090"
    RTX_4080 = "NVIDIA RTX 4080" 
    RTX_3090 = "NVIDIA RTX 3090"
    A100 = "NVIDIA A100"
    V100 = "NVIDIA V100"
    T4 = "NVIDIA T4"

@dataclass
class RunPodWorkerConfig:
    """RunPod GPU Worker Configuration"""
    worker_id: str
    gpu_type: RunPodGPUType
    image_name: str = "runpod/pytorch:2.0.1-py3.10-cuda11.7-devel"
    volume_in_gb: int = 100
    container_disk_in_gb: int = 50
    min_memory_gb: int = 24
    ports: str = "8888/http"
    env: List[Dict[str, str]] = field(default_factory=lambda: [
        {"key": "NVIDIA_VISIBLE_DEVICES", "value": "all"},
        {"key": "CUDA_VISIBLE_DEVICES", "value": "0"}
    ])
    health_check_url: Optional[str] = None

@dataclass
class RunPodWorkerStatus:
    """RunPod GPU Worker Status"""
    worker_id: str
    state: RunPodWorkerState
    gpu_type: str
    endpoint: Optional[str] = None
    uptime_seconds: int = 0
    last_health_check: Optional[datetime] = None
    health_status: str = "unknown"
    error_message: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)

@dataclass
class GPUJobRequest:
    """GPU Job Request for RunPod Workers"""
    job_id: str
    job_type: str
    prompt: str
    parameters: Dict[str, Any]
    priority: int = 5
    timeout_seconds: int = 1800
    callback_url: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

class RunPodAPIError(Exception):
    """RunPod API Error"""
    pass

class RunPodWorkerCreationError(RunPodAPIError):
    """RunPod Worker Creation Error"""
    pass

class RunPodWorkerHealthError(RunPodAPIError):
    """RunPod Worker Health Check Error"""
    pass

class RunPodAPIClient:
    """RunPod API Client with Error Handling"""
    
    def __init__(self, api_key: str, base_url: str = "https://api.runpod.ai/v2"):
        self.api_key = api_key
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        })
        self._rate_limit_remaining = 100
        self._rate_limit_reset = time.time()
        
        logger.info(f"Initialized RunPod API client: {base_url}")
    
    def _check_rate_limit(self):
        """Check and handle rate limiting"""
        if self._rate_limit_remaining <= 0:
            wait_time = max(0, self._rate_limit_reset - time.time())
            if wait_time > 0:
                logger.warning(f"RunPod API rate limit reached. Waiting {wait_time:.2f}s")
                time.sleep(wait_time)
                self._rate_limit_remaining = 100
                self._rate_limit_reset = time.time()
    
    def _update_rate_limit_info(self, response: requests.Response):
        """Update rate limit information from response headers"""
        if 'X-RateLimit-Remaining' in response.headers:
            self._rate_limit_remaining = int(response.headers['X-RateLimit-Remaining'])
        if 'X-RateLimit-Reset' in response.headers:
            self._rate_limit_reset = int(response.headers['X-RateLimit-Reset'])
    
    def _handle_api_error(self, response: requests.Response, operation: str):
        """Handle API errors with detailed logging"""
        if response.status_code >= 400:
            try:
                error_data = response.json()
                error_message = error_data.get('error', {}).get('message', 'Unknown error')
                logger.error(f"RunPod API {operation} failed: {response.status_code} - {error_message}")
                raise RunPodAPIError(f"RunPod API {operation} failed: {response.status_code} - {error_message}")
            except json.JSONDecodeError:
                logger.error(f"RunPod API {operation} failed: {response.status_code} - {response.text}")
                raise RunPodAPIError(f"RunPod API {operation} failed: {response.status_code} - {response.text}")
    
    def create_worker(self, config: RunPodWorkerConfig) -> Dict[str, Any]:
        """Create a new GPU worker"""
        self._check_rate_limit()
        
        worker_data = {
            "name": f"gpu-worker-{config.worker_id}",
            "imageName": config.image_name,
            "gpuType": config.gpu_type.value,
            "min_memory_gb": config.min_memory_gb,
            "volume_in_gb": config.volume_in_gb,
            "container_disk_in_gb": config.container_disk_in_gb,
            "ports": config.ports,
            "env": config.env
        }
        
        try:
            response = self.session.post(
                f"{self.base_url}/gpu_worker/request",
                json=worker_data,
                timeout=30
            )
            self._update_rate_limit_info(response)
            self._handle_api_error(response, "create worker")
            
            result = response.json()
            logger.info(f"Created RunPod worker: {config.worker_id}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"RunPod API request failed: {e}")
            raise RunPodAPIError(f"RunPod API request failed: {e}")
    
    def get_worker_status(self, worker_id: str) -> Dict[str, Any]:
        """Get worker status"""
        self._check_rate_limit()
        
        try:
            response = self.session.get(
                f"{self.base_url}/gpu_worker/{worker_id}",
                timeout=10
            )
            self._update_rate_limit_info(response)
            self._handle_api_error(response, "get worker status")
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"RunPod status request failed: {e}")
            raise RunPodAPIError(f"RunPod status request failed: {e}")
    
    def terminate_worker(self, worker_id: str) -> bool:
        """Terminate a GPU worker"""
        self._check_rate_limit()
        
        try:
            response = self.session.post(
                f"{self.base_url}/gpu_worker/{worker_id}/terminate",
                timeout=30
            )
            self._update_rate_limit_info(response)
            self._handle_api_error(response, "terminate worker")
            
            logger.info(f"Terminated RunPod worker: {worker_id}")
            return True
            
        except requests.exceptions.RequestException as e:
            logger.error(f"RunPod termination request failed: {e}")
            raise RunPodAPIError(f"RunPod termination request failed: {e}")
    
    def list_workers(self) -> List[Dict[str, Any]]:
        """List all workers"""
        self._check_rate_limit()
        
        try:
            response = self.session.get(
                f"{self.base_url}/gpu_worker/list",
                timeout=10
            )
            self._update_rate_limit_info(response)
            self._handle_api_error(response, "list workers")
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"RunPod list request failed: {e}")
            raise RunPodAPIError(f"RunPod list request failed: {e}")

class RunPodGPUManager:
    """RunPod GPU Worker Manager with Auto-scaling and Health Monitoring"""
    
    def __init__(self, 
                 api_key: str,
                 max_workers: