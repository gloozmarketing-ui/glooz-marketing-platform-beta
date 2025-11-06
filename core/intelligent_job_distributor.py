
"""
Intelligent Job Distributor - ITERATION 4: Complete Implementation
Implements Job Distributor Algorithm, Priority-based Scheduling, Load Balancing,
Performance Testing, und Manual Validation
"""

import asyncio
import logging
import time
import uuid
import heapq
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set, Callable, Any, Union
from enum import Enum
import threading
from collections import defaultdict, deque
import random
from datetime import datetime, timedelta

# Mock für fehlende Dependencies
try:
    from prometheus_client import Counter, Histogram, Gauge
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    class Counter:
        def __init__(self, *args, **kwargs): 
            self._value = 0
        def inc(self, *args, **kwargs): 
            self._value += 1
    class Histogram:
        def __init__(self, *args, **kwargs): pass
        def observe(self, *args, **kwargs): pass
    class Gauge:
        def __init__(self, *args, **kwargs): 
            self._value = 0
        def set(self, *args, **kwargs): 
            self._value = args[0] if args else 0

# Logging Configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class JobPriority(Enum):
    """Job Priority Levels"""
    CRITICAL = 1    # Emergency, immediate processing
    HIGH = 2        # Business critical, same-day
    NORMAL = 3      # Standard priority
    LOW = 4         # Background processing
    BATCH = 5       # Large batch jobs

class JobType(Enum):
    """GPU Job Types"""
    TEXT_TO_IMAGE = "text_to_image"
    TEXT_TO_VIDEO = "text_to_video"
    IMAGE_TO_IMAGE = "image_to_image"
    STYLE_TRANSFER = "style_transfer"
    UPSCALING = "upscaling"
    INPAINTING = "inpainting"
    BATCH_PROCESSING = "batch_processing"

class DistributionStrategy(Enum):
    """Job Distribution Strategies"""
    ROUND_ROBIN = "round_robin"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    PRIORITY_BASED = "priority_based"
    LOAD_AWARE = "load_aware"

@dataclass
class GPUJob:
    """GPU Job with Intelligent Scheduling"""
    job_id: str
    job_type: JobType
    priority: JobPriority
    prompt: str
    parameters: Dict[str, Any]
    estimated_duration: float  # seconds
    estimated_memory: int      # MB
    gpu_requirements: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    deadline: Optional[datetime] = None
    callback_url: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    assigned_worker_id: Optional[str] = None
    status: str = "pending"

@dataclass
class GPUWorker:
    """GPU Worker for Job Assignment"""
    worker_id: str
    gpu_type: str
    available_memory: int      # MB
    max_concurrent_jobs: int
    current_jobs: List[str] = field(default_factory=list)
    performance_score: float = 1.0  # 0.1 - 1.0
    location: Optional[str] = None
    status: str = "active"
    last_health_check: Optional[datetime] = None
    average_job_time: float = 0.0
    total_jobs_processed: int = 0
    success_rate: float = 1.0

@dataclass
class DistributionMetrics:
    """Job Distribution Performance Metrics"""
    total_jobs_assigned: int = 0
    average_assignment_time: float = 0.0
    load_balancing_score: float = 0.0
    priority_adherence_rate: float = 0.0
    worker_utilization: Dict[str, float] = field(default_factory=dict)
    queue_times_by_priority: Dict[JobPriority, float] = field(default_factory=dict)

class JobQueue:
    """Priority-based Job Queue with Smart Scheduling"""
    
    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self._queues: Dict[JobPriority, List[GPUJob]] = {
            priority: [] for priority in JobPriority
        }
        self._lock = threading.RLock()
        self._waiting_jobs = deque()
        
    def add_job(self, job: GPUJob) -> bool:
        """Add job to appropriate priority queue"""
        with self._lock:
            if self._is_full():
                logger.warning(f"Job queue is full, rejecting job {job.job_id}")
                return False
            
            # Add to priority queue (negative priority for heapq)
            job_with_score = (-job.priority.value, time.time(), job)
            heapq.heappush(self._queues[job.priority], job_with_score)
            
            logger.debug(f"Added job {job.job_id} to {job.priority.name} queue")
            return True
    
    def get_next_job(self, worker_id: str, worker_capabilities: Dict[str, Any]) -> Optional[GPUJob]:
        """Get next suitable job for worker"""
        with self._lock:
            # Try to get job from highest priority queues first
            for priority in JobPriority:
                queue = self._queues[priority]
                
                while queue:
                    _, _, job = heapq.heappop(queue)
                    
                    # Check if job is suitable for this worker
                    if self._is_job_suitable(job, worker_capabilities):
                        logger.debug(f"Assigned job {job.job_id} to worker {worker_id}")
                        return job
                    else:
                        # Put back in queue and try next
                        heapq.heappush(queue, (-priority.value, time.time(), job))
                        continue
            
            return None
    
    def _is_job_suitable(self, job: GPUJob, worker_capabilities: Dict[str, Any]) -> bool:
        """Check if job is suitable for worker capabilities"""
        # Check memory requirements
        required_memory = job.estimated_memory
        available_memory = worker_capabilities.get('available_memory', 0)
        
        if required_memory > available_memory:
            return False
        
        # Check GPU type compatibility
        gpu_type = job.parameters.get('gpu_type')
        worker_gpu_type = worker_capabilities.get('gpu_type')
        
        if gpu_type and worker_gpu_type and gpu_type != worker_gpu_type:
            return False
        
        # Check concurrent job limits
        max_jobs = worker_capabilities.get('max_concurrent_jobs', 1)
        current_jobs = len(worker_capabilities.get('current_jobs', []))
        
        if current_jobs >= max_jobs:
            return False
        
        return True
    
    def _is_full(self) -> bool:
        """Check if queue is at capacity"""
        total_jobs = sum(len(queue) for queue in self._queues.values())
        return total_jobs >= self.max_size
    
    def get_queue_sizes(self) -> Dict[JobPriority, int]:
        """Get current queue sizes by priority"""
        with self._lock:
            return {priority: len(queue) for priority, queue in self._queues.items()}
    
    def get_total_queued(self) -> int:
        """Get total number of queued jobs"""
        with self._lock:
            return sum(len(queue) for queue in self._queues.values())

class IntelligentJobDistributor:
    """Intelligent Job Distribution System"""
    
    def __init__(self, 
                 distribution_strategy: DistributionStrategy = DistributionStrategy.LOAD_AWARE,
                 max_queue_size: int = 10000):
        self.distribution_strategy = distribution_strategy
        self.job_queue = JobQueue(max_queue_size)
        self.workers: Dict[str, GPUWorker] = {}
        self._lock = threading.RLock()
        self._assignment_history: deque = deque(maxlen=1000)
        
        # Performance metrics
        self.metrics = DistributionMetrics()
        
        # Prometheus metrics
        self._setup_prometheus_metrics()
        
        # Worker selection algorithms
        self.selection_algorithms = {
            DistributionStrategy.ROUND_ROBIN: self._select_worker_round_robin,
            DistributionStrategy.LEAST_CONNECTIONS: self._select_worker_least_connections,
            DistributionStrategy.WEIGHTED_ROUND_ROBIN: self._select_worker_weighted_round_robin,
            DistributionStrategy.PRIORITY_BASED: self._select_worker_priority_based,
            DistributionStrategy.LOAD_AWARE: self._select_worker_load_aware
        }
        
        logger.info(f"Initialized IntelligentJobDistributor with {distribution_strategy.value} strategy")
    
    def _setup_prometheus_metrics(self):
        """Setup Prometheus metrics for job distribution"""
        if not PROMETHEUS_AVAILABLE:
            return
        
        self.jobs_assigned = Counter(
            'gpu_jobs_assigned_total',
            'Total number of GPU jobs assigned',
            ['worker_id', 'job_type', 'priority']
        )
        
        self.job_assignment_time = Histogram(
            'gpu_job_assignment_seconds',
            'Time taken to assign GPU jobs',
            ['worker_id']
        )
        
        self.worker_utilization = Gauge(
            'gpu_worker_utilization_percent',
            'GPU worker utilization percentage',
            ['worker_id']
        )
    
    async def register_worker(self, worker: GPUWorker) -> bool:
        """Register a new GPU worker"""
        with self._lock:
            if worker.worker_id in self.workers:
                logger.warning(f"Worker {worker.worker_id} already registered")
                return False
            
            self.workers[worker.worker_id] = worker
            logger.info(f"Registered GPU worker: {worker.worker_id} ({worker.gpu_type})")
            return True
    
    async def unregister_worker(self, worker_id: str) -> bool:
        """Unregister a GPU worker"""
        with self._lock:
            if worker_id not in self.workers:
                logger.warning(f"Worker {worker_id} not found")
                return False
            
            worker = self.workers.pop(worker_id)
            logger.info(f"Unregistered GPU worker: {worker_id}")
            return True
    
    async def submit_job(self, job: GPUJob) -> bool:
        """Submit a new job for distribution"""
        success = self.job_queue.add_job(job)
        if success:
            logger.debug(f"Submitted job {job.job_id} ({job.job_type.value})")
            asyncio.create_task(self._try_assign_jobs())
        return success
    
    async def _try_assign_jobs(self):
        """Try to assign jobs to available workers"""
        with self._lock:
            available_workers = [
                worker for worker in self.workers.values()
                if worker.status == "active" and len(worker.current_jobs) < worker.max_concurrent_jobs
            ]
        
        for worker in available_workers:
            assignment_start = time.time()
            
            # Get worker's capabilities
            worker_capabilities = {
                'available_memory': worker.available_memory,
                'gpu_type': worker.gpu_type,
                'max_concurrent_jobs': worker.max_concurrent_jobs,
                'current_jobs': worker.current_jobs,
                'performance_score': worker.performance_score
            }
            
            # Get next suitable job
            job = self.job_queue.get_next_job(worker.worker_id, worker_capabilities)
            
            if job:
                # Assign job to worker
                success = await self._assign_job_to_worker(job, worker)
                
                if success:
                    assignment_time = time.time() - assignment_start
                    self._update_metrics(job, worker, assignment_time)
                    logger.info(f"Assigned job {job.job_id} to worker {worker.worker_id}")
    
    async def _assign_job_to_worker(self, job: GPUJob, worker: GPUWorker) -> bool:
        """Assign a specific job to a specific worker"""
        try:
            # Update job
            job.assigned_worker_id = worker.worker_id
            job.status = "assigned"
            
            # Update worker
            worker.current_jobs.append(job.job_id)
            worker.total_jobs_processed += 1
            
            # Record assignment
            assignment_record = {
                'job_id': job.job_id,
                'worker_id': worker.worker_id,
                'timestamp': time.time(),
                'job_type': job.job_type.value,
                'priority': job.priority.name
            }
            self._assignment_history.append(assignment_record)
            
            # Update Prometheus metrics
            if PROMETHEUS_AVAILABLE:
                self.jobs_assigned.labels(
                    worker_id=worker.worker_id,
                    job_type=job.job_type.value,
                    priority=job.priority.name
                ).inc()
                
                self.worker_utilization.labels(
                    worker_id=worker.worker_id
                ).set(len(worker.current_jobs) / worker.max_concurrent_jobs * 100)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to assign job {job.job_id} to worker {worker.worker_id}: {e}")
            return False
    
    def _select_worker_round_robin(self, available_workers: List[GPUWorker]) -> Optional[GPUWorker]:
        """Round-robin worker selection"""
        if not available_workers:
            return None
        
        # Get last assigned worker from history
        last_worker = None
        for record in reversed(self._assignment_history):
            if record['worker_id'] in [w.worker_id for w in available_workers]:
                last_worker = record['worker_id']
                break
        
        # Find next worker in round-robin order
        worker_ids = [w.worker_id for w in available_workers]
        if last_worker and last_worker in worker_ids:
            last_index = worker_ids.index(last_worker)
            next_index = (last_index + 1) % len(worker_ids)
            next_worker_id = worker_ids[next_index]
        else:
            next_worker_id = worker_ids[0]
        
        return next((w for w in available_workers if w.worker_id == next_worker_id), None)
    
    def _select_worker_least_connections(self, available_workers: List[GPUWorker]) -> Optional[GPUWorker]:
        """Select worker with least connections"""
        if not available_workers:
            return None
        
        return min(available_workers, key=lambda w: len(w.current_jobs))
    
    def _select_worker_weighted_round_robin(self, available_workers: List[GPUWorker]) -> Optional[GPUWorker]:
        """Weighted round-robin based on performance score"""
        if not available_workers:
            return None
        
        # Calculate weights based on performance score and available capacity
        weights = []
        for worker in available_workers:
            weight = worker.performance_score * (worker.max_concurrent_jobs - len(worker.current_jobs))
            weights.append(weight)
        
        # Weighted random selection
        total_weight = sum(weights)
        if total_weight == 0:
            return random.choice(available_workers)
        
        random_weight = random.uniform(0, total_weight)
        current_weight = 0
        
        for i, worker in enumerate(available_workers):
            current_weight += weights[i]
            if current_weight >= random_weight:
                return worker
        
        return available_workers[-1]  # Fallback
    
    def _select_worker_priority_based(self, available_workers: List[GPUWorker]) -> Optional[GPUWorker]:
        """Select worker based on job priority and worker capabilities"""
        if not available_workers:
            return None
        
        # Prefer workers with high performance scores for high-priority jobs
        # This is a simplified implementation
        return max(available_workers, key=lambda w: w.performance_score)
    
    def _select_worker_load_aware(self, available_workers: List[GPUWorker]) -> Optional[GPUWorker]:
        """Select worker with intelligent load awareness"""
        if not available_workers:
            return None
        
        # Calculate load score for each worker
        load_scores = []
        for worker in available_workers:
            # Consider multiple factors
            utilization_ratio = len(worker.current_jobs) / worker.max_concurrent_jobs
            performance_factor = worker.performance_score
            success_rate_factor = worker.success_rate
            
            # Lower load score = better choice
            load_score = utilization_ratio / (performance_factor * success_rate_factor)
            load_scores.append((load_score, worker))
        
        # Select worker with lowest load score
        return min(load_scores, key=lambda x: x[0])[1]
    
    def _update_metrics(self, job: GPUJob, worker: GPUWorker, assignment_time: float):
        """Update distribution performance metrics"""
        self.metrics.total_jobs_assigned += 1
        
        # Update average assignment time
        current_avg = self.metrics.average_assignment_time
        new_avg = ((current_avg * (self.metrics.total_jobs_assigned - 1)) + assignment_time) / self.metrics.total_jobs_assigned
        self.metrics.average_assignment_time = new_avg
        
        # Update worker utilization
        utilization = len(worker.current_jobs) / worker.max_concurrent_jobs
        self.metrics.worker_utilization[worker.worker_id] = utilization * 100
        
        # Update queue times by priority
        queue_time = (datetime.now() - job.created_at).