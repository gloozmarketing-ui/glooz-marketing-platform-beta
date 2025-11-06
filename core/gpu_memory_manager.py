"""
GPU Memory Manager - ITERATION 2: Core Implementation
Implements GPU Memory Pool Management, Allocation/Deallocation Logic,
Prometheus Metrics, Integration Tests, und Performance Benchmarking
"""

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set, Callable, Any
from enum import Enum
import threading
from collections import defaultdict
import weakref
import psutil

# Prometheus metrics with graceful fallback
try:
    from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, generate_latest
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    # Create mock metrics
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

class MemoryPoolType(Enum):
    """GPU Memory Pool Types"""
    REAL_TIME = "real_time"        # < 100ms allocation
    STANDARD = "standard"          # < 1s allocation  
    BATCH = "batch"               # > 1s allocation, high throughput
    RESERVED = "reserved"         # Pre-allocated for critical tasks

class MemoryFragmentationStrategy(Enum):
    """Memory Fragmentation Management"""
    COMPACT_ON_DEALLOC = "compact_on_dealloc"  # Defragment after free
    LAZY_COMPACTION = "lazy_compaction"        # Defragment when needed
    BEST_FIT = "best_fit"                      # Best fit allocation
    FIRST_FIT = "first_fit"                    # First fit allocation

@dataclass
class GPUMemoryBlock:
    """GPU Memory Block for allocation tracking"""
    block_id: str
    start_address: int
    size_mb: int
    pool_type: MemoryPoolType
    allocated_at: float
    allocated_by: Optional[str] = None
    metadata: Dict = field(default_factory=dict)
    is_free: bool = False
    fragmentation_score: float = 0.0

@dataclass
class MemoryAllocationRequest:
    """GPU Memory Allocation Request"""
    request_id: str
    size_mb: int
    pool_type: MemoryPoolType
    priority: int = 1
    timeout_seconds: Optional[float] = None
    callback: Optional[Callable] = None
    metadata: Dict = field(default_factory=dict)

@dataclass
class MemoryPoolStats:
    """Memory Pool Statistics"""
    pool_type: MemoryPoolType
    total_size_mb: int
    used_size_mb: int
    free_size_mb: int
    allocation_count: int
    deallocation_count: int
    fragmentation_percentage: float
    avg_allocation_time_ms: float
    peak_usage_mb: int
    allocation_requests: int = 0
    failed_allocations: int = 0

class GPUMemoryPool:
    """Advanced GPU Memory Pool Management with Fragmentation Prevention"""
    
    def __init__(self, 
                 pool_type: MemoryPoolType,
                 total_size_mb: int,
                 fragmentation_strategy: MemoryFragmentationStrategy = MemoryFragmentationStrategy.BEST_FIT,
                 gpu_id: int = 0):
        self.pool_type = pool_type
        self.total_size_mb = total_size_mb
        self.fragmentation_strategy = fragmentation_strategy
        self.gpu_id = gpu_id
        
        # Memory blocks tracking
        self.memory_blocks: Dict[str, GPUMemoryBlock] = {}
        self.free_blocks: Set[str] = set()
        self.allocated_blocks: Dict[str, str] = {}  # request_id -> block_id
        
        # Statistics
        self.stats = MemoryPoolStats(
            pool_type=pool_type,
            total_size_mb=total_size_mb,
            used_size_mb=0,
            free_size_mb=total_size_mb,
            allocation_count=0,
            deallocation_count=0,
            fragmentation_percentage=0.0,
            avg_allocation_time_ms=0.0,
            peak_usage_mb=0
        )
        
        # Performance tracking
        self._allocation_times = []
        self._lock = threading.RLock()
        
        # Initialize with single large block
        self._initialize_pool()
        
        logger.info(f"Initialized {pool_type.value} memory pool: {total_size_mb}MB on GPU {gpu_id}")
    
    def _initialize_pool(self):
        """Initialize memory pool with single large block"""
        initial_block = GPUMemoryBlock(
            block_id=f"{self.pool_type.value}_init_block",
            start_address=0,
            size_mb=self.total_size_mb,
            pool_type=self.pool_type,
            allocated_at=time.time(),
            is_free=True
        )
        
        self.memory_blocks[initial_block.block_id] = initial_block
        self.free_blocks.add(initial_block.block_id)
        
        logger.debug(f"Initialized pool {self.pool_type.value} with single {self.total_size_mb}MB block")
    
    async def allocate_memory(self, request: MemoryAllocationRequest) -> Optional[str]:
        """Allocate memory from pool with intelligent fragmentation management"""
        start_time = time.time()
        
        with self._lock:
            # Find best fitting free block
            suitable_block = self._find_suitable_block(request.size_mb)
            
            if not suitable_block:
                # Try fragmentation if needed
                if self.fragmentation_strategy == MemoryFragmentationStrategy.LAZY_COMPACTION:
                    compact_success = await self._compact_memory()
                    if compact_success:
                        suitable_block = self._find_suitable_block(request.size_mb)
                
                if not suitable_block:
                    self.stats.failed_allocations += 1
                    logger.warning(f"Failed allocation for {request.size_mb}MB in {self.pool_type.value} pool")
                    return None
            
            # Split block if necessary
            allocated_block = self._split_block(suitable_block, request.size_mb)
            if not allocated_block:
                self.stats.failed_allocations += 1
                return None
            
            # Mark as allocated
            allocated_block.is_free = False
            allocated_block.allocated_by = request.request_id
            allocated_block.metadata = request.metadata
            allocated_block.allocated_at = time.time()
            
            # Update tracking
            self.free_blocks.remove(allocated_block.block_id)
            self.allocated_blocks[request.request_id] = allocated_block.block_id
            
            # Update statistics
            allocation_time = (time.time() - start_time) * 1000  # ms
            self._update_stats_after_allocation(allocated_block, allocation_time)
            
            # Trigger callback if provided
            if request.callback:
                asyncio.create_task(self._safe_callback(request.callback, allocated_block))
            
            logger.debug(f"Allocated {request.size_mb}MB in {self.pool_type.value} pool (block: {allocated_block.block_id})")
            return allocated_block.block_id
    
    async def deallocate_memory(self, request_id: str) -> bool:
        """Deallocate memory and optionally compact"""
        with self._lock:
            if request_id not in self.allocated_blocks:
                logger.warning(f"Attempted to deallocate non-existent request: {request_id}")
                return False
            
            block_id = self.allocated_blocks[request_id]
            if block_id not in self.memory_blocks:
                logger.error(f"Block {block_id} not found for request {request_id}")
                return False
            
            block = self.memory_blocks[block_id]
            
            # Mark as free
            block.is_free = True
            block.allocated_by = None
            block.metadata = {}
            
            # Update tracking
            del self.allocated_blocks[request_id]
            self.free_blocks.add(block_id)
            
            # Update statistics
            self._update_stats_after_deallocation(block)
            
            # Optional compaction
            if self.fragmentation_strategy == MemoryFragmentationStrategy.COMPACT_ON_DEALLOC:
                await self._compact_memory()
            
            logger.debug(f"Deallocated memory (block: {block_id}) from {self.pool_type.value} pool")
            return True
    
    def _find_suitable_block(self, required_size_mb: int) -> Optional[GPUMemoryBlock]:
        """Find suitable free block based on allocation strategy"""
        suitable_blocks = []
        
        for block_id in self.free_blocks:
            block = self.memory_blocks[block_id]
            if block.size_mb >= required_size_mb:
                suitable_blocks.append(block)
        
        if not suitable_blocks:
            return None
        
        # Apply allocation strategy
        if self.fragmentation_strategy == MemoryFragmentationStrategy.BEST_FIT:
            # Find smallest block that fits (minimize waste)
            return min(suitable_blocks, key=lambda b: b.size_mb)
        elif self.fragmentation_strategy == MemoryFragmentationStrategy.FIRST_FIT:
            # Return first suitable block
            return suitable_blocks[0]
        else:
            # Default: use largest block (reduce fragmentation risk)
            return max(suitable_blocks, key=lambda b: b.size_mb)
    
    def _split_block(self, block: GPUMemoryBlock, required_size_mb: int) -> Optional[GPUMemoryBlock]:
        """Split memory block if larger than needed"""
        if block.size_mb == required_size_mb:
            return block
        
        # Create new allocated block
        allocated_block = GPUMemoryBlock(
            block_id=f"{block.block_id}_alloc_{time.time_ns()}",
            start_address=block.start_address,
            size_mb=required_size_mb,
            pool_type=self.pool_type,
            allocated_at=time.time(),
            is_free=False
        )
        
        # Update remaining free block
        block.start_address += required_size_mb
        block.size_mb -= required_size_mb
        block.fragmentation_score += 0.1  # Increase fragmentation
        
        # Add new allocated block
        self.memory_blocks[allocated_block.block_id] = allocated_block
        
        return allocated_block
    
    async def _compact_memory(self) -> bool:
        """Compact memory to reduce fragmentation"""
        with self._lock:
            free_blocks = [self.memory_blocks[bid] for bid in self.free_blocks if bid in self.memory_blocks]
            
            if len(free_blocks) <= 1:
                return True  # Already compact
            
            # Sort free blocks by address
            free_blocks.sort(key=lambda b: b.start_address)
            
            # Compact adjacent blocks
            compacted_blocks = []
            current_block = free_blocks[0]
            
            for next_block in free_blocks[1:]:
                if current_block.start_address + current_block.size_mb == next_block.start_address:
                    # Merge blocks
                    current_block.size_mb += next_block.size_mb
                    current_block.fragmentation_score = max(0, current_block.fragmentation_score - 0.2)
                    logger.debug(f"Merged adjacent memory blocks: {current_block.block_id} + {next_block.block_id}")
                else:
                    compacted_blocks.append(current_block)
                    current_block = next_block
            
            compacted_blocks.append(current_block)
            
            # Update free blocks set
            old_blocks = self.free_blocks.copy()
            self.free_blocks.clear()
            self.free_blocks.update(cb.block_id for cb in compacted_blocks)
            
            # Remove merged blocks
            for old_block in old_blocks:
                if old_block not in self.free_blocks:
                    if old_block in self.memory_blocks:
                        del self.memory_blocks[old_block]
            
            logger.info(f"Memory compaction completed: {len(old_blocks)} → {len(compacted_blocks)} blocks")
            return True
    
    def _update_stats_after_allocation(self, block: GPUMemoryBlock, allocation_time_ms: float):
        """Update pool statistics after allocation"""
        self.stats.used_size_mb += block.size_mb
        self.stats.free_size_mb = self.total_size_mb - self.stats.used_size_mb
        self.stats.allocation_count += 1
        self.stats.allocation_requests += 1
        self.stats.peak_usage_mb = max(self.stats.peak_usage_mb, self.stats.used_size_mb)
        
        # Update average allocation time
        self._allocation_times.append(allocation_time_ms)
        if len(self._allocation_times) > 100:  # Keep last 100 measurements
            self._allocation_times = self._allocation_times[-100:]
        
        self.stats.avg_allocation_time_ms = sum(self._allocation_times) / len(self._allocation_times)
        
        # Update fragmentation percentage
        total_blocks = len(self.memory_blocks)
        free_block_count = len(self.free_blocks)
        if total_blocks > 0:
            fragmentation_blocks = total_blocks - free_block_count
            self.stats.fragmentation_percentage = (fragmentation_blocks / total_blocks) * 100
    
    def _update_stats_after_deallocation(self, block: GPUMemoryBlock):
        """Update pool statistics after deallocation"""
        self.stats.used_size_mb -= block.size_mb
        self.stats.free_size_mb = self.total_size_mb - self.stats.used_size_mb
        self.stats.deallocation_count += 1
        
        # Update fragmentation percentage
        total_blocks = len(self.memory_blocks)
        free_block_count = len(self.free_blocks)
        if total_blocks > 0:
            fragmentation_blocks = total_blocks - free_block_count
            self.stats.fragmentation_percentage = (fragmentation_blocks / total_blocks) * 100
    
    async def _safe_callback(self, callback: Callable, block: GPUMemoryBlock):
        """Safely execute callback with error handling"""
        try:
            await callback(block)
        except Exception as e:
            logger.error(f"Error in memory allocation callback: {e}")
    
    def get_statistics(self) -> MemoryPoolStats:
        """Get current pool statistics"""
        with self._lock:
            return self.stats
    
    def get_memory_pressure(self) -> float:
        """Get memory pressure (0.0 = no pressure, 1.0 = critical)"""
        if self.total_size_mb == 0:
            return 0.0
        
        pressure = self.stats.used_size_mb / self.total_size_mb
        
        # Consider fragmentation in pressure calculation
        fragmentation_factor = self.stats.fragmentation_percentage / 100
        adjusted_pressure = pressure + (fragmentation_factor * 0.2)
        
        return min(adjusted_pressure, 1.0)
    
    def force_compaction(self) -> bool:
        """Force memory compaction"""
        return asyncio.run(self._compact_memory())
    
    def __str__(self) -> str:
        """String representation of memory pool"""
        return (f"GPUMemoryPool({self.pool_type.value}, "
                f"{self.stats.used_size_mb}/{self.total_size_mb}MB used, "
                f"{self.stats.fragmentation_percentage:.1f}%)")


class GPUMemoryManager:
    """GPU Memory Manager - Prometheus Metrics + Integration Testing"""
    
    def __init__(self, gpu_id: int = 0):
        self.gpu_id = gpu_id
        self.pools: Dict[MemoryPoolType, GPUMemoryPool] = {}
        self._initialize_pools()
        self._setup_prometheus_metrics()
        self._lock = threading.RLock()
        
        logger.info(f"Initialized GPU Memory Manager for GPU {gpu_id}")
    
    def _initialize_pools(self):
        """Initialize memory pools for different use cases"""
        # Different pool sizes for different use cases
        pool_configs = {
            MemoryPoolType.REAL_TIME: 2048,   # 2GB for real-time tasks
            MemoryPoolType.STANDARD: 8192,    # 8GB for standard tasks
            MemoryPoolType.BATCH: 16384,      # 16GB for batch processing
            MemoryPoolType.RESERVED: 4096     # 4GB for critical tasks
        }
        
        for pool_type, size_mb in pool_configs.items():
            pool = GPUMemoryPool(
                pool_type=pool_type,
                total_size_mb=size_mb,
                gpu_id=self.gpu_id
            )
            self.pools[pool_type] = pool
    
    def _setup_prometheus_metrics(self):
        """Setup Prometheus metrics for memory monitoring"""
        # GPU Memory Metrics
        self.gpu_memory_allocated = Gauge(
            'gpu_memory_allocated_mb',
            'Total allocated GPU memory in MB',
            ['gpu_id', 'pool_type']
        )
        
        self.gpu_memory_fragmentation = Gauge(
            'gpu_memory_fragmentation_percent',
            'Memory fragmentation percentage',
            ['gpu_id', 'pool_type']
        )
        
        self.gpu_memory_allocations = Counter(
            'gpu_memory_allocations_total',
            'Total number of memory allocations',
            ['gpu_id', 'pool_type', 'status']
        )
        
        self.gpu_memory_allocation_time = Histogram(
            'gpu_memory_allocation_seconds',
            'Time taken for memory allocation',
            ['gpu_id', 'pool_type']
        )
    
    async def allocate_memory(self, 
                            size_mb: int,
                            pool_type: MemoryPoolType = MemoryPoolType.STANDARD,
                            request_id: Optional[str] = None,
                            callback: Optional[Callable] = None) -> Optional[str]:
        """Allocate GPU memory with Prometheus metrics"""
        if request_id is None:
            request_id = str(uuid.uuid4())
        
        if pool_type not in self.pools:
            logger.error(f"Unknown pool type: {pool_type}")
            self.gpu_memory_allocations.labels(
                gpu_id=self.gpu_id, 
                pool_type=pool_type.value, 
                status='error'
            ).inc()
            return None
        
        start_time = time.time()
        pool = self.pools[pool_type]
        
        # Create allocation request
        request = MemoryAllocationRequest(
            request_id=request_id,
            size_mb=size_mb,
            pool_type=pool_type,
            callback=callback
        )
        
        # Attempt allocation
        block_id = await pool.allocate_memory(request)
        
        # Record metrics
        allocation_time = time.time() - start_time
        
        if block_id:
            self.gpu_memory_allocations.labels(
                gpu_id=self.gpu_id,
                pool_type=pool_type.value,
                status='success'
            ).inc()
            
            self.gpu_memory_allocation_time.labels(
                gpu_id=self.gpu_id,
                pool_type=pool_type.value
            ).observe(allocation_time)
        else:
            self.gpu_memory_allocations.labels(
                gpu_id=self.gpu_id,
                pool_type=pool_type.value,
                status='failed'
            ).inc()
        
        return block_id
    
    async def deallocate_memory(self, request_id: str) -> bool:
        """Deallocate GPU memory with metrics update"""
        success = False
        
        with self._lock:
            for pool_type, pool in self.pools.items():
                if request_id in pool.allocated_blocks:
                    success = await pool.deallocate_memory(request_id)
                    if success:
                        logger.debug(f"Deallocated memory {request_id} from {pool_type.value} pool")
                        break
        
        return success
    
    def get_all_statistics(self) -> Dict[str, MemoryPoolStats]:
        """Get statistics for all pools"""
        return {pool_type.value: pool.get_statistics() 
                for pool_type, pool in self.pools.items()}
    
    def update_prometheus_metrics(self):
        """Update Prometheus metrics for all pools"""
        for pool_type, pool in self.pools.items():
            stats = pool.get_statistics()
            
            # Update memory metrics
            self.gpu_memory_allocated.labels(
                gpu_id=self.gpu_id,
                pool_type=pool_type.value
            ).set(stats.used_size_mb)
            
            self.gpu_memory_fragmentation.labels(
                gpu_id=self.gpu_id,
                pool_type=pool_type.value
            ).set(stats.fragmentation_percentage)
    
    def get_memory_pressure(self) -> Dict[str, float]:
        """Get memory pressure for all pools"""
        return {pool_type.value: pool.get_memory_pressure() 
                for pool_type, pool in self.pools.items()}
    
    async def force_compaction_all(self) -> Dict[str, bool]:
        """Force compaction on all pools"""
        results = {}
        for pool_type, pool in self.pools.items():
            results[pool_type.value] = pool.force_compaction()
        return results
    
    def get_prometheus_metrics(self) -> bytes:
        """Get Prometheus metrics in text format"""
        if PROMETHEUS_AVAILABLE:
            self.update_prometheus_metrics()
            return generate_latest()
        else:
            # Return mock metrics when Prometheus is not available
            return b"# GPU Memory Manager metrics (Prometheus not available)"
    
    def __str__(self) -> str:
        """String representation of memory manager"""
        return f"GPUMemoryManager(GPU {self.gpu_id}, {len(self.pools)} pools)"


# Integration Tests and Performance Benchmarking
class MemoryManagerBenchmark:
    """Performance benchmarking for GPU Memory Manager"""
    
    def __init__(self, memory_manager: GPUMemoryManager):
        self.manager = memory_manager
        self.benchmark_results = {}
    
    async def benchmark_allocation_performance(self, 
                                             pool_type: MemoryPoolType,
                                             allocation_sizes: List[int],
                                             iterations: int = 100) -> Dict[str, float]:
        """Benchmark memory allocation performance"""
        results = {
            'avg_allocation_time_ms': 0.0,
            'min_allocation_time_ms': float('inf'),
            'max_allocation_time_ms': 0.0,
            'success_rate': 0.0,
            'throughput_allocations_per_sec': 0.0
        }
        
        successful_allocations = 0
        total_allocations = len(allocation_sizes) * iterations
        allocation_times = []
        
        for _ in range(iterations):
            for size_mb in allocation_sizes:
                start_time = time.time()
                
                block_id = await self.manager.allocate_memory(
                    size_mb=size_mb,
                    pool_type=pool_type
                )
                
                allocation_time = (time.time() - start_time) * 1000  # ms
                allocation_times.append(allocation_time)
                
                if block_id:
                    successful_allocations += 1
                    
                    # Clean up
                    await self.manager.deallocate_memory(block_id)
        
        if allocation_times:
            results['avg_allocation_time_ms'] = sum(allocation_times) / len(allocation_times)
            results['min_allocation_time_ms'] = min(allocation_times)
            results['max_allocation_time_ms'] = max(allocation_times)
        
        results['success_rate'] = (successful_allocations / total_allocations) * 100
        results['throughput_allocations_per_sec'] = successful_allocations / max(sum(allocation_times) / 1000, 1)
        
        return results
    
    async def benchmark_memory_pressure(self, pool_type: MemoryPoolType, max_pressure: float = 0.9) -> Dict[str, Any]:
        """Benchmark memory under pressure"""
        results = {
            'max_achievable_pressure': 0.0,
            'allocations_before_pressure_limit': 0,
            'fragmentation_at_max_pressure': 0.0,
            'compaction_effectiveness': 0.0
        }
        
        pool = self.manager.pools[pool_type]
        allocations = []
        
        # Gradually allocate memory until pressure threshold
        while pool.get_memory_pressure() < max_pressure:
            block_id = await self.manager.allocate_memory(
                size_mb=512,  # 512MB chunks
                pool_type=pool_type
            )
            
            if not block_id:
                break
            
            allocations.append(block_id)
            results['max_achievable_pressure'] = pool.get_memory_pressure()
            results['allocations_before_pressure_limit'] = len(allocations)
        
        # Measure fragmentation
        stats = pool.get_statistics()
        results['fragmentation_at_max_pressure'] = stats.fragmentation_percentage
        
        # Test compaction effectiveness
        pre_compaction_pressure = pool.get_memory_pressure()
        pool.force_compaction()
        post_compaction_pressure = pool.get_memory_pressure()
        
        results['compaction_effectiveness'] = pre_compaction_pressure - post_compaction_pressure
        
        # Clean up
        for allocation_id in allocations:
            await self.manager.deallocate_memory(allocation_id)
        
        return results
    
    async def run_comprehensive_benchmark(self) -> Dict[str, Any]:
        """Run comprehensive benchmark suite"""
        logger.info("Starting comprehensive GPU Memory Manager benchmark")
        
        benchmark_results = {}
        
        for pool_type in MemoryPoolType:
            logger.info(f"Benchmarking {pool_type.value} pool")
            
            # Allocation performance
            allocation_sizes = [128, 256, 512, 1024, 2048]  # MB
            perf_results = await self.benchmark_allocation_performance(
                pool_type, allocation_sizes, iterations=50
            )
            
            # Memory pressure test
            pressure_results = await self.benchmark_memory_pressure(pool_type)
            
            benchmark_results[pool_type.value] = {
                'allocation_performance': perf_results,
                'memory_pressure': pressure_results,
                'statistics': self.manager.pools[pool_type].get_statistics().__dict__
            }
        
        logger.info("Comprehensive benchmark completed")
        return benchmark_results


if __name__ == "__main__":
    # Quick test
    async def test_memory_manager():
        manager = GPUMemoryManager(gpu_id=0)
        
        # Test basic allocation/deallocation
        block_id = await manager.allocate_memory(
            size_mb=1024,
            pool_type=MemoryPoolType.STANDARD
        )
        
        print(f"Allocated block: {block_id}")
        
        if block_id:
            success = await manager.deallocate_memory(block_id)
            print(f"Deallocation successful: {success}")
        
        # Show statistics
        stats = manager.get_all_statistics()
        for pool_type, pool_stats in stats.items():
            print(f"{pool_type}: {pool_stats}")
        
        # Run benchmark
        benchmark = MemoryManagerBenchmark(manager)
        results = await benchmark.run_comprehensive_benchmark()
        
        print("Benchmark results:")
        for pool_type, pool_results in results.items():
            print(f"{pool_type}: {pool_results['allocation_performance']['avg_allocation_time_ms']:.2f}ms avg")
    
    # Run test
    asyncio.run(test_memory_manager())
