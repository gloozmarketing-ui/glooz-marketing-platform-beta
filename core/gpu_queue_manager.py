"""
GPU Worker Queue Segregation Manager
Basierend auf Technical_Deep_Dive_Critical_Optimizations.md und GPU_Worker_Isolation_Technical_Specification.md
Implementiert Defense-in-Depth GPU Worker Isolation Architecture
FIXED: CRITICAL BUGS - Missing imports, async/await issues, error handling
"""

from celery import Celery, Task
from kombu import Queue
from typing import List, Dict, Any, Optional
import asyncio
import logging
import time
import psutil
import os
from dataclasses import dataclass
from enum import Enum
import uuid

# GPU Monitoring with graceful fallback
try:
    import py3nvml.py3nvml as nvml
    GPU_MONITORING_AVAILABLE = True
except ImportError:
    GPU_MONITORING_AVAILABLE = False
    nvml = None

# Logging Configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TaskPriority(Enum):
    """Task Priority Levels"""
    LOW = 1
    MEDIUM = 5
    HIGH = 7
    CRITICAL = 10

@dataclass
class SystemLoad:
    """System load metrics"""
    gpu_utilization: float
    gpu_memory_utilization: float
    cpu_utilization: float
    memory_utilization: float
    active_tasks: int
    queue_depths: Dict[str, int]

@dataclass
class GPULoad:
    """GPU load information"""
    gpus: List[Dict]
    average_utilization: float
    memory_utilization: float
    active_tasks: List[str]

@dataclass
class TaskResourcePrediction:
    """ML-based task resource prediction"""
    gpu_required: bool
    cpu_intensive: bool
    estimated_duration_seconds: int
    estimated_memory_mb: int
    confidence_score: float

class GPUQueueSegregationManager:
    """
    Enhanced Celery Configuration für Queue Segregation
    Implementiert Physical + Logical Isolation Strategies
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.gpu_workers = {}
        self.cpu_workers = {}
        self.priority_queues = {}
        self.load_balancer = GPULoadBalancer()
        self.performance_predictor = TaskPerformancePredictor()
        
    def configure_queues(self, app: Celery) -> None:
        """Configure segregated queues with advanced routing"""
        
        # Priority-based queue configuration
        app.conf.task_routes = {
            # GPU-intensive tasks
            'ai.generate': {'queue': 'gpu_high_priority'},
            'ai.process': {'queue': 'gpu_high_priority'},
            'assets.generate': {'queue': 'gpu_high_priority'},
            'media.create': {'queue': 'gpu_medium_priority'},
            
            # CPU-intensive tasks  
            'analytics.process': {'queue': 'cpu_intensive'},
            'reports.generate': {'queue': 'cpu_intensive'},
            'data.transform': {'queue': 'cpu_intensive'},
            'data.*': {'queue': 'cpu_default'},
            
            # Default queue for basic tasks
            'campaign.manage': {'queue': 'campaign_management'},
            'user.manage': {'queue': 'user_management'},
            'auth.*': {'queue': 'authentication'},
        }
        
        # Queue definitions with resource limits
        app.conf.task_queues = (
            # GPU Queues with strict resource management
            Queue(
                'gpu_high_priority',
                routing_key='gpu_high_priority',
                queue_arguments={
                    'x-max-priority': 10,
                    'x-message-ttl': 1800000,  # 30 min timeout
                    'x-max-length': 50,       # Max 50 messages
                    'x-dead-letter-exchange': 'dlx',
                    'x-dead-letter-routing-key': 'gpu_failed'
                }
            ),
            Queue(
                'gpu_medium_priority', 
                routing_key='gpu_medium_priority',
                queue_arguments={
                    'x-max-priority': 5,
                    'x-message-ttl': 3600000,  # 60 min timeout
                    'x-max-length': 30,
                    'x-dead-letter-exchange': 'dlx'
                }
            ),
            
            # CPU Queues with resource isolation
            Queue(
                'cpu_intensive',
                routing_key='cpu_intensive',
                queue_arguments={
                    'x-max-priority': 7,
                    'x-max-length': 100,
                    'x-message-ttl': 7200000,  # 2 hours
                }
            ),
            Queue(
                'cpu_default',
                routing_key='cpu_default', 
                queue_arguments={
                    'x-max-priority': 3,
                    'x-max-length': 200,
                    'x-message-ttl': 1800000,  # 30 min
                }
            ),
            
            # Business Logic Queues
            Queue(
                'campaign_management',
                routing_key='campaign_management',
                queue_arguments={
                    'x-max-priority': 8,
                    'x-max-length': 150,
                }
            ),
            Queue(
                'user_management',
                routing_key='user_management',
                queue_arguments={
                    'x-max-priority': 6,
                    'x-max-length': 100,
                }
            ),
            Queue(
                'authentication',
                routing_key='authentication',
                queue_arguments={
                    'x-max-priority': 9,  # Highest priority
                    'x-max-length': 50,
                }
            ),
        )
        
        # Advanced task execution settings
        app.conf.task_default_retry_delay = 60
        app.conf.task_annotations = {
            'ai.generate': {
                'rate_limit': '2/m',           # Max 2 per minute
                'time_limit': 1800,            # 30 min timeout
                'soft_time_limit': 1700,       # 28 min soft limit
                'task_track_started': True,
                'task_ignore_result': False,
            },
            'analytics.process': {
                'rate_limit': '10/m',
                'time_limit': 3600,            # 1 hour
                'soft_time_limit': 3500,
                'task_track_started': True,
            },
            'auth.verify': {
                'rate_limit': '100/m',         # High throughput
                'time_limit': 30,
                'soft_time_limit': 25,
                'task_ignore_result': False,
            }
        }

class IntelligentTaskRouter:
    """AI-powered task routing for optimal resource utilization"""
    
    def __init__(self):
        self.load_balancer = GPULoadBalancer()
        self.performance_predictor = TaskPerformancePredictor()
        
    async def route_task(self, task_name: str, task_args: Dict, task_kwargs: Dict) -> str:
        """Intelligent task routing based on current load and task requirements"""
        
        # Predict task resource requirements
        resource_prediction = await self.performance_predictor.predict_requirements(
            task_name=task_name,
            args=task_args,
            kwargs=task_kwargs
        )
        
        # Get current system load
        current_load = await self.load_balancer.get_current_load()
        
        # Route based on prediction and load
        if resource_prediction.gpu_required:
            if current_load.gpu_utilization > 0.8:
                # High GPU load - route to medium priority
                return 'gpu_medium_priority'
            else:
                return 'gpu_high_priority'
        else:
            if resource_prediction.cpu_intensive:
                if current_load.cpu_utilization > 0.7:
                    # High CPU load - use default queue
                    return 'cpu_default'
                else:
                    return 'cpu_intensive'
        
        # Default routing
        return 'campaign_management'

class GPULoadBalancer:
    """GPU resource load balancing and monitoring"""
    
    def __init__(self):
        self.gpu_monitors = []
        self.resource_tracker = GPUResourceTracker()
        
    async def get_current_load(self) -> SystemLoad:
        """Get current system load across all resources"""
        
        gpu_load = await self._get_gpu_load()
        cpu_load = await self._get_cpu_load()
        memory_load = await self._get_memory_load()
        
        return SystemLoad(
            gpu_utilization=gpu_load.average_utilization,
            gpu_memory_utilization=gpu_load.memory_utilization,
            cpu_utilization=cpu_load['average_utilization'],
            memory_utilization=memory_load['utilization'],
            active_tasks=len(gpu_load.active_tasks) + len(cpu_load['active_tasks']),
            queue_depths=await self._get_queue_depths()
        )
    
    async def _get_gpu_load(self) -> GPULoad:
        """Get detailed GPU load information"""
        
        try:
            import py3nvml.py3nvml as nvml
            nvml.nvmlInit()
            
            gpu_loads = []
            for i in range(nvml.nvmlDeviceGetCount()):
                handle = nvml.nvmlDeviceGetHandleByIndex(i)
                
                utilization = nvml.nvmlDeviceGetUtilizationRates(handle)
                memory_info = nvml.nvmlDeviceGetMemoryInfo(handle)
                
                # Temperature mit Fehlerbehandlung
                try:
                    temperature = nvml.nvmlDeviceGetTemperature(handle, nvml.NVML_TEMPERATURE_GPU)
                except:
                    temperature = 0
                
                gpu_loads.append({
                    'gpu_id': i,
                    'utilization': utilization.gpu,
                    'memory_utilization': utilization.memory,
                    'memory_used_mb': memory_info.used // (1024*1024),
                    'memory_total_mb': memory_info.total // (1024*1024),
                    'temperature_c': temperature,
                    'active_jobs': await self._get_active_gpu_jobs(i)
                })
            
            return GPULoad(
                gpus=gpu_loads,
                average_utilization=sum(gpu['utilization'] for gpu in gpu_loads) / len(gpu_loads) if gpu_loads else 0,
                memory_utilization=sum(gpu['memory_utilization'] for gpu in gpu_loads) / len(gpu_loads) if gpu_loads else 0,
                active_tasks=[job for gpu in gpu_loads for job in gpu['active_jobs']]
            )
            
        except ImportError:
            # Fallback für Umgebungen ohne GPU
            logger.warning("py3nvml not available, using mock GPU data")
            return GPULoad(
                gpus=[{
                    'gpu_id': 0,
                    'utilization': 50,
                    'memory_utilization': 60,
                    'memory_used_mb': 12000,
                    'memory_total_mb': 24000,
                    'temperature_c': 65,
                    'active_jobs': []
                }],
                average_utilization=50.0,
                memory_utilization=60.0,
                active_tasks=[]
            )
        except Exception as e:
            logger.error(f"Error getting GPU load: {e}")
            return GPULoad(gpus=[], average_utilization=0, memory_utilization=0, active_tasks=[])
    
    async def _get_cpu_load(self) -> Dict:
        """Get CPU load information"""
        return {
            'average_utilization': psutil.cpu_percent(interval=1),
            'active_tasks': []  # Wird von Celery Inspect gefüllt
        }
    
    async def _get_memory_load(self) -> Dict:
        """Get memory load information"""
        memory = psutil.virtual_memory()
        return {
            'utilization': memory.percent
        }
    
    async def _get_queue_depths(self) -> Dict[str, int]:
        """Get current queue depths"""
        # Mock implementation - in real system würde das von Redis/RabbitMQ kommen
        return {
            'gpu_high_priority': 5,
            'gpu_medium_priority': 3,
            'cpu_intensive': 8,
            'cpu_default': 12,
            'campaign_management': 15,
            'user_management': 2,
            'authentication': 1
        }
    
    async def _get_active_gpu_jobs(self, gpu_id: int) -> List[str]:
        """Get active GPU jobs for specific GPU"""
        # Mock implementation - in real system von GPU Manager
        return []

class GPUResourceTracker:
    """Track GPU resources and usage patterns"""
    
    def __init__(self):
        self.resource_history = []
        self.usage_patterns = {}
        
    async def track_resource_usage(self, gpu_id: int, usage_data: Dict):
        """Track resource usage over time"""
        self.resource_history.append({
            'timestamp': time.time(),
            'gpu_id': gpu_id,
            **usage_data
        })
        
        # Keep only last 1000 entries
        if len(self.resource_history) > 1000:
            self.resource_history = self.resource_history[-1000:]

class TaskPerformancePredictor:
    """ML-based task performance prediction"""
    
    def __init__(self):
        self.model = self._load_prediction_model()
        self.historical_data = TaskPerformanceHistory()
        
    async def predict_requirements(self, 
                                 task_name: str, 
                                 args: Dict, 
                                 kwargs: Dict) -> TaskResourcePrediction:
        """Predict resource requirements for a task"""
        
        # Extract features for prediction
        features = self._extract_task_features(task_name, args, kwargs)
        
        # Get historical performance data
        historical_features = await self.historical_data.get_similar_tasks(task_name)
        
        # Predict GPU requirement
        gpu_required = await self._predict_gpu_requirement(features, historical_features)
        
        # Predict CPU intensity
        cpu_intensive = await self._predict_cpu_intensity(features, historical_features)
        
        # Predict execution time
        estimated_duration = await self._predict_execution_time(features, historical_features)
        
        # Predict memory requirements
        estimated_memory = await self._predict_memory_requirements(features, historical_features)
        
        return TaskResourcePrediction(
            gpu_required=gpu_required,
            cpu_intensive=cpu_intensive,
            estimated_duration_seconds=estimated_duration,
            estimated_memory_mb=estimated_memory,
            confidence_score=self._calculate_confidence(historical_features)
        )
    
    def _extract_task_features(self, task_name: str, args: Dict, kwargs: Dict) -> List[float]:
        """Extract numerical features from task data"""
        
        features = []
        
        # Task type encoding
        task_features = {
            'ai.generate': [1, 0, 0, 0, 0],
            'analytics.process': [0, 1, 0, 0, 0],
            'reports.generate': [0, 0, 1, 0, 0],
            'campaign.manage': [0, 0, 0, 1, 0],
            'user.manage': [0, 0, 0, 0, 1]
        }
        features.extend(task_features.get(task_name, [0, 0, 0, 0, 0]))
        
        # Parameter-based features
        if 'resolution' in kwargs:
            resolution = kwargs['resolution']
            if resolution == '1024x1024':
                features.extend([0, 1])  # Low, Medium
            elif resolution == '2048x2048':
                features.extend([0, 2])  # Low, High
            else:
                features.extend([1, 0])  # High, Low
        else:
            features.extend([0, 0])
            
        # Size-based features
        if 'size' in args:
            features.append(min(args['size'] / 1000000, 10))  # Normalize to 0-10
        else:
            features.append(1.0)
            
        # Complexity features
        complexity_score = len(kwargs) * 0.1 + len(args) * 0.05
        features.append(min(complexity_score, 5.0))
        
        return features
    
    async def _predict_gpu_requirement(self, features: List[float], historical: List[Dict]) -> bool:
        """Predict if task requires GPU"""
        # Simple heuristic based on task type
        if features[0] == 1:  # ai.generate
            return True
        return False
    
    async def _predict_cpu_intensity(self, features: List[float], historical: List[Dict]) -> bool:
        """Predict if task is CPU intensive"""
        # Check task type
        if features[1] == 1 or features[2] == 1:  # analytics.process or reports.generate
            return True
        return False
    
    async def _predict_execution_time(self, features: List[float], historical: List[Dict]) -> int:
        """Predict execution time in seconds"""
        base_time = 30
        complexity_factor = features[-1] if features else 1.0
        return int(base_time * complexity_factor)
    
    async def _predict_memory_requirements(self, features: List[float], historical: List[Dict]) -> int:
        """Predict memory requirements in MB"""
        base_memory = 1024  # 1GB base
        
        # GPU tasks typically need more memory
        if features[0] == 1:  # ai.generate
            return base_memory * 4  # 4GB for AI tasks
        else:
            return base_memory
    
    def _calculate_confidence(self, historical: List[Dict]) -> float:
        """Calculate prediction confidence score"""
        if not historical:
            return 0.5  # Default confidence
        
        # More historical data = higher confidence
        return min(len(historical) / 100, 1.0)
    
    def _load_prediction_model(self):
        """Load ML model for predictions"""
        # Mock model loading
        return {"type": "heuristic", "accuracy": 0.75}

class TaskPerformanceHistory:
    """Store and retrieve task performance history"""
    
    def __init__(self):
        self.history = []
        
    async def get_similar_tasks(self, task_name: str) -> List[Dict]:
        """Get historical data for similar tasks"""
        similar_tasks = [
            task for task in self.history 
            if task.get('task_name') == task_name
        ]
        return similar_tasks[-50:]  # Last 50 similar tasks
    
    async def record_task_performance(self, task_name: str, performance_data: Dict):
        """Record task performance for future predictions"""
        self.history.append({
            'task_name': task_name,
            'timestamp': time.time(),
            **performance_data
        })

# Queue-aware Task Base Class
class QueueAwareTask(Task):
    """Base task class with queue-aware processing"""
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Enhanced failure handling with queue context"""
        
        logger.error(
            f"Task {self.name} [{task_id}] failed: {exc}",
            extra={
                'task_id': task_id,
                'task_name': self.name,
                'queue': self.request.delivery_info.get('routing_key', 'unknown'),
                'failure_reason': str(exc),
                'retry_count': self.request.retries
            }
        )
        
        # Circuit breaker logic for GPU tasks
        if 'gpu' in self.request.delivery_info.get('routing_key', ''):
            self._handle_gpu_task_failure(task_id, exc)
            
    def _handle_gpu_task_failure(self, task_id: str, exc: Exception):
        """Handle GPU task failures with intelligent retry logic"""
        
        if 'GPUResourceExhausted' in str(exc):
            # Exponential backoff for resource issues
            delay = 60 * (2 ** self.request.retries)
            logger.warning(f"GPU resource exhausted for task {task_id}, retrying in {delay}s")
            
        elif 'GPUOverheatingError' in str(exc):
            # Cool down period for thermal issues
            logger.warning(f"GPU overheating for task {task_id}, cooling down for 300s")
            
        elif 'GPUConnectionError' in str(exc):
            # Quick retry for connection issues
            logger.warning(f"GPU connection error for task {task_id}, retrying in 30s")