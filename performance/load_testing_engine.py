"""
Advanced Load Testing & Performance Engineering Framework
Enterprise-grade performance testing, monitoring, and optimization
"""

import asyncio
import aiohttp
import time
import logging
import json
import statistics
import psutil
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from concurrent.futures import ThreadPoolExecutor, as_completed
import subprocess
import sys
import os

logger = logging.getLogger(__name__)

class LoadTestType(Enum):
    """Types of load tests"""
    LOAD_TEST = "load_test"          # Normal expected load
    STRESS_TEST = "stress_test"      # Beyond normal capacity
    SPIKE_TEST = "spike_test"        # Sudden traffic spikes
    ENDURANCE_TEST = "endurance_test" # Extended duration testing
    VOLUME_TEST = "volume_test"      # Large data volumes
    SOAK_TEST = "soak_test"          # Long-term stability

class MetricType(Enum):
    """Performance metric types"""
    RESPONSE_TIME = "response_time"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    CPU_USAGE = "cpu_usage"
    MEMORY_USAGE = "memory_usage"
    DISK_IO = "disk_io"
    NETWORK_IO = "network_io"

@dataclass
class LoadTestConfig:
    """Load test configuration"""
    test_name: str
    test_type: LoadTestType
    target_url: str
    concurrent_users: int
    test_duration: int  # seconds
    ramp_up_time: int   # seconds
    ramp_down_time: int # seconds
    request_delay: float  # seconds between requests
    request_payload: Dict[str, Any]
    headers: Dict[str, str]
    authentication: Optional[Dict[str, str]]
    thresholds: Dict[str, float]  # performance thresholds

@dataclass
class PerformanceMetric:
    """Individual performance metric"""
    timestamp: datetime
    metric_type: MetricType
    value: float
    unit: str
    endpoint: str
    user_id: Optional[str] = None

@dataclass
class TestResult:
    """Load test result"""
    test_config: LoadTestConfig
    start_time: datetime
    end_time: datetime
    total_requests: int
    successful_requests: int
    failed_requests: int
    metrics: List[PerformanceMetric]
    summary: Dict[str, Any]
    passed: bool
    recommendations: List[str]

class SystemMonitor:
    """Real-time system performance monitoring"""
    
    def __init__(self):
        self.monitoring = False
        self.metrics_history: List[PerformanceMetric] = []
        self.cpu_threshold = 80.0
        self.memory_threshold = 80.0
        self.disk_threshold = 85.0
        
    def start_monitoring(self):
        """Start system monitoring"""
        self.monitoring = True
        
        def monitor_loop():
            while self.monitoring:
                try:
                    # CPU Usage
                    cpu_percent = psutil.cpu_percent(interval=1)
                    self._record_metric(MetricType.CPU_USAGE, cpu_percent, "%", "system")
                    
                    # Memory Usage
                    memory = psutil.virtual_memory()
                    memory_percent = memory.percent
                    self._record_metric(MetricType.MEMORY_USAGE, memory_percent, "%", "system")
                    
                    # Disk I/O
                    disk_io = psutil.disk_io_counters()
                    if disk_io:
                        disk_read_mb = disk_io.read_bytes / (1024 * 1024)
                        disk_write_mb = disk_io.write_bytes / (1024 * 1024)
                        self._record_metric(MetricType.DISK_IO, disk_read_mb + disk_write_mb, "MB/s", "system")
                    
                    # Network I/O
                    network_io = psutil.net_io_counters()
                    if network_io:
                        network_mb = (network_io.bytes_sent + network_io.bytes_recv) / (1024 * 1024)
                        self._record_metric(MetricType.NETWORK_IO, network_mb, "MB/s", "system")
                    
                    time.sleep(5)  # Collect metrics every 5 seconds
                    
                except Exception as e:
                    logger.error(f"Monitoring error: {e}")
                    break
        
        # Start monitoring in separate thread
        monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitor_thread.start()
        
        logger.info("System monitoring started")
    
    def stop_monitoring(self):
        """Stop system monitoring"""
        self.monitoring = False
        logger.info("System monitoring stopped")
    
    def _record_metric(self, metric_type: MetricType, value: float, unit: str, endpoint: str):
        """Record performance metric"""
        metric = PerformanceMetric(
            timestamp=datetime.utcnow(),
            metric_type=metric_type,
            value=value,
            unit=unit,
            endpoint=endpoint
        )
        self.metrics_history.append(metric)
    
    def get_current_metrics(self) -> Dict[str, float]:
        """Get current system metrics"""
        if not self.metrics_history:
            return {}
        
        recent_metrics = [
            m for m in self.metrics_history
            if (datetime.utcnow() - m.timestamp).total_seconds() < 30
        ]
        
        if not recent_metrics:
            return {}
        
        latest_by_type = {}
        for metric in reversed(recent_metrics):
            if metric.metric_type not in latest_by_type:
                latest_by_type[metric.metric_type] = metric
        
        return {
            metric_type.value: metric.value
            for metric_type, metric in latest_by_type.items()
        }

class LoadTestEngine:
    """Advanced load testing engine"""
    
    def __init__(self):
        self.system_monitor = SystemMonitor()
        self.active_tests: Dict[str, TestResult] = {}
        self.test_templates = self._initialize_test_templates()
        
    def _initialize_test_templates(self) -> Dict[str, LoadTestConfig]:
        """Initialize predefined load test templates"""
        return {
            "api_health_check": LoadTestConfig(
                test_name="API Health Check",
                test_type=LoadTestType.LOAD_TEST,
                target_url="http://localhost:8000/health",
                concurrent_users=10,
                test_duration=60,
                ramp_up_time=10,
                ramp_down_time=10,
                request_delay=0.1,
                request_payload={},
                headers={"Content-Type": "application/json"},
                authentication=None,
                thresholds={
                    "response_time": 1.0,  # seconds
                    "error_rate": 0.01,    # 1%
                    "cpu_usage": 70.0,     # %
                    "memory_usage": 80.0   # %
                }
            ),
            "authentication_stress": LoadTestConfig(
                test_name="Authentication Stress Test",
                test_type=LoadTestType.STRESS_TEST,
                target_url="http://localhost:8000/auth/login",
                concurrent_users=50,
                test_duration=300,
                ramp_up_time=30,
                ramp_down_time=30,
                request_delay=0.2,
                request_payload={"username": "test_user", "password": "test_password"},
                headers={"Content-Type": "application/json"},
                authentication=None,
                thresholds={
                    "response_time": 2.0,
                    "error_rate": 0.05,
                    "cpu_usage": 80.0,
                    "memory_usage": 85.0
                }
            ),
            "api_spike_test": LoadTestConfig(
                test_name="API Spike Test",
                test_type=LoadTestType.SPIKE_TEST,
                target_url="http://localhost:8000/api/campaigns",
                concurrent_users=100,
                test_duration=180,
                ramp_up_time=5,
                ramp_down_time=60,
                request_delay=0.1,
                request_payload={"action": "get_campaigns"},
                headers={"Content-Type": "application/json"},
                authentication={"Authorization": "Bearer test_token"},
                thresholds={
                    "response_time": 1.5,
                    "error_rate": 0.02,
                    "cpu_usage": 75.0,
                    "memory_usage": 80.0
                }
            ),
            "endurance_test": LoadTestConfig(
                test_name="24-Hour Endurance Test",
                test_type=LoadTestType.ENDURANCE_TEST,
                target_url="http://localhost:8000/api/analytics",
                concurrent_users=20,
                test_duration=86400,  # 24 hours
                ramp_up_time=60,
                ramp_down_time=60,
                request_delay=2.0,
                request_payload={"timeframe": "24h", "metrics": ["performance", "usage"]},
                headers={"Content-Type": "application/json"},
                authentication={"Authorization": "Bearer test_token"},
                thresholds={
                    "response_time": 3.0,
                    "error_rate": 0.005,
                    "cpu_usage": 60.0,
                    "memory_usage": 75.0
                }
            )
        }
    
    async def run_load_test(self, test_config: LoadTestConfig) -> TestResult:
        """Execute load test"""
        test_id = f"{test_config.test_name}_{int(time.time())}"
        logger.info(f"Starting load test: {test_id}")
        
        # Start system monitoring
        self.system_monitor.start_monitoring()
        
        # Initialize test result
        test_result = TestResult(
            test_config=test_config,
            start_time=datetime.utcnow(),
            end_time=datetime.utcnow(),
            total_requests=0,
            successful_requests=0,
            failed_requests=0,
            metrics=[],
            summary={},
            passed=False,
            recommendations=[]
        )
        
        self.active_tests[test_id] = test_result
        
        try:
            # Execute the load test
            if test_config.test_type == LoadTestType.LOAD_TEST:
                await self._run_load_test(test_config, test_result)
            elif test_config.test_type == LoadTestType.STRESS_TEST:
                await self._run_stress_test(test_config, test_result)
            elif test_config.test_type == LoadTestType.SPIKE_TEST:
                await self._run_spike_test(test_config, test_result)
            elif test_config.test_type == LoadTestType.ENDURANCE_TEST:
                await self._run_endurance_test(test_config, test_result)
            
            # Generate summary and recommendations
            test_result.summary = self._generate_test_summary(test_result)
            test_result.recommendations = self._generate_recommendations(test_result)
            test_result.passed = self._evaluate_test_passed(test_result)
            
        except Exception as e:
            logger.error(f"Load test failed: {e}")
            test_result.failed_requests += 1
        
        finally:
            test_result.end_time = datetime.utcnow()
            # Stop system monitoring
            self.system_monitor.stop_monitoring()
            
            logger.info(f"Load test completed: {test_id}")
            logger.info(f"Results: {test_result.successful_requests}/{test_result.total_requests} successful")
        
        return test_result
    
    async def _run_load_test(self, config: LoadTestConfig, result: TestResult):
        """Execute standard load test"""
        async with aiohttp.ClientSession() as session:
            # Ramp up users
            await self._ramp_up_users(session, config, result)
            
            # Maintain load
            await self._maintain_load(session, config, result)
            
            # Ramp down users
            await self._ramp_down_users(session, config, result)
    
    async def _run_stress_test(self, config: LoadTestConfig, result: TestResult):
        """Execute stress test (higher load than normal capacity)"""
        # Increase concurrent users for stress testing
        stress_config = LoadTestConfig(
            test_name=config.test_name,
            test_type=config.test_type,
            target_url=config.target_url,
            concurrent_users=config.concurrent_users * 2,  # Double the load
            test_duration=config.test_duration,
            ramp_up_time=config.ramp_up_time // 2,  # Faster ramp up
            ramp_down_time=config.ramp_down_time,
            request_delay=config.request_delay,
            request_payload=config.request_payload,
            headers=config.headers,
            authentication=config.authentication,
            thresholds=config.thresholds
        )
        
        await self._run_load_test(stress_config, result)
    
    async def _run_spike_test(self, config: LoadTestConfig, result: TestResult):
        """Execute spike test (sudden traffic spike)"""
        async with aiohttp.ClientSession() as session:
            # Start with low load
            low_load_config = LoadTestConfig(
                test_name=config.test_name,
                test_type=config.test_type,
                target_url=config.target_url,
                concurrent_users=max(1, config.concurrent_users // 4),
                test_duration=60,  # 1 minute low load
                ramp_up_time=10,
                ramp_down_time=10,
                request_delay=config.request_delay,
                request_payload=config.request_payload,
                headers=config.headers,
                authentication=config.authentication,
                thresholds=config.thresholds
            )
            
            # Low load phase
            await self._run_load_test(low_load_config, result)
            
            # Sudden spike to full load
            await self._maintain_load(session, config, result, duration=60)  # 1 minute spike
            
            # Ramp down
            await self._ramp_down_users(session, config, result)
    
    async def _run_endurance_test(self, config: LoadTestConfig, result: TestResult):
        """Execute endurance test (extended duration)"""
        # Reduce load for endurance testing to simulate realistic usage
        endurance_config = LoadTestConfig(
            test_name=config.test_name,
            test_type=config.test_type,
            target_url=config.target_url,
            concurrent_users=max(5, config.concurrent_users // 4),
            test_duration=config.test_duration,
            ramp_up_time=config.ramp_up_time,
            ramp_down_time=config.ramp_down_time,
            request_delay=max(1.0, config.request_delay * 2),  # Slower requests
            request_payload=config.request_payload,
            headers=config.headers,
            authentication=config.authentication,
            thresholds=config.thresholds
        )
        
        await self._run_load_test(endurance_config, result)
    
    async def _ramp_up_users(self, session: aiohttp.ClientSession, config: LoadTestConfig, result: TestResult):
        """Gradually increase user load"""
        ramp_up_duration = config.ramp_up_time
        user_increment = config.concurrent_users / 10  # Ramp up over 10 steps
        
        for step in range(10):
            current_users = int((step + 1) * user_increment)
            step_duration = ramp_up_duration / 10
            
            await self._simulate_users(session, config, current_users, step_duration, result)
    
    async def _maintain_load(self, session: aiohttp.ClientSession, config: LoadTestConfig, result: TestResult, duration: Optional[int] = None):
        """Maintain constant load"""
        test_duration = duration or config.test_duration
        end_time = time.time() + test_duration
        
        while time.time() < end_time:
            tasks = []
            for _ in range(config.concurrent_users):
                task = self._execute_request(session, config, result)
                tasks.append(task)
            
            # Execute requests concurrently
            await asyncio.gather(*tasks, return_exceptions=True)
            
            # Add delay between request batches
            await asyncio.sleep(config.request_delay)
    
    async def _ramp_down_users(self, session: aiohttp.ClientSession, config: LoadTestConfig, result: TestResult):
        """Gradually decrease user load"""
        ramp_down_duration = config.ramp_down_time
        user_decrement = config.concurrent_users / 10
        
        for step in range(10):
            current_users = int(config.concurrent_users - (step + 1) * user_decrement)
            current_users = max(1, current_users)  # Always at least 1 user
            step_duration = ramp_down_duration / 10
            
            await self._simulate_users(session, config, current_users, step_duration, result)
    
    async def _simulate_users(self, session: aiohttp.ClientSession, config: LoadTestConfig, users: int, duration: float, result: TestResult):
        """Simulate concurrent users for specified duration"""
        end_time = time.time() + duration
        tasks = []
        
        while time.time() < end_time:
            # Create tasks for current users
            tasks = []
            for _ in range(users):
                task = self._execute_request(session, config, result)
                tasks.append(task)
            
            # Execute requests concurrently
            await asyncio.gather(*tasks, return_exceptions=True)
            
            # Small delay between batches
            await asyncio.sleep(0.1)
    
    async def _execute_request(self, session: aiohttp.ClientSession, config: LoadTestConfig, result: TestResult):
        """Execute single HTTP request"""
        start_time = time.time()
        
        try:
            # Prepare request
            headers = config.headers.copy()
            if config.authentication:
                headers.update(config.authentication)
            
            # Make request
            async with session.post(
                config.target_url,
                json=config.request_payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                response_time = time.time() - start_time
                
                result.total_requests += 1
                
                if response.status == 200:
                    result.successful_requests += 1
                    await self._record_response_time_metric(result, response_time, config.target_url)
                else:
                    result.failed_requests += 1
                    logger.warning(f"Request failed with status {response.status}")
                
        except Exception as e:
            response_time = time.time() - start_time
            result.total_requests += 1
            result.failed_requests += 1
            logger.error(f"Request error: {e}")
    
    async def _record_response_time_metric(self, result: TestResult, response_time: float, endpoint: str):
        """Record response time metric"""
        metric = PerformanceMetric(
            timestamp=datetime.utcnow(),
            metric_type=MetricType.RESPONSE_TIME,
            value=response_time,
            unit="seconds",
            endpoint=endpoint
        )
        result.metrics.append(metric)
    
    def _generate_test_summary(self, result: TestResult) -> Dict[str, Any]:
        """Generate test summary statistics"""
        if not result.metrics:
            return {}
        
        # Calculate response time statistics
        response_times = [m.value for m in result.metrics if m.metric_type == MetricType.RESPONSE_TIME]
        
        if response_times:
            response_time_stats = {
                "min": min(response_times),
                "max": max(response_times),
                "mean": statistics.mean(response_times),
                "median": statistics.median(response_times),
                "p95": statistics.quantiles(response_times, n=20)[18] if len(response_times) > 20 else max(response_times),
                "p99": statistics.quantiles(response_times, n=100)[98] if len(response_times) > 100 else max(response_times)
            }
        else:
            response_time_stats = {}
        
        # Calculate other metrics
        test_duration = (result.end_time - result.start_time).total_seconds()
        
        summary = {
            "test_duration_seconds": test_duration,
            "total_requests": result.total_requests,
            "successful_requests": result.successful_requests,
            "failed_requests": result.failed_requests,
            "success_rate": result.successful_requests / result.total_requests if result.total_requests > 0 else 0,
            "error_rate": result.failed_requests / result.total_requests if result.total_requests > 0 else 0,
            "requests_per_second": result.total_requests / test_duration if test_duration > 0 else 0,
            "successful_requests_per_second": result.successful_requests / test_duration if test_duration > 0 else 0,
            "response_time_stats": response_time_stats,
            "system_metrics": self._get_system_metrics_summary(result)
        }
        
        return summary
    
    def _get_system_metrics_summary(self, result: TestResult) -> Dict[str, Any]:
        """Get system metrics summary"""
        # Get system metrics from monitor
        system_metrics = self.system_monitor.metrics_history
        
        if not system_metrics:
            return {}
        
        # Group by metric type
        metrics_by_type = {}
        for metric in system_metrics:
            if metric.metric_type not in metrics_by_type:
                metrics_by_type[metric.metric_type] = []
            metrics_by_type[metric.metric_type].append(metric.value)
        
        # Calculate summary for each metric type
        summary = {}
        for metric_type, values in metrics_by_type.items():
            if values:
                summary[metric_type.value] = {
                    "min": min(values),
                    "max": max(values),
                    "mean": statistics.mean(values),
                    "peak": max(values)
                }
        
        return summary
    
    def _generate_recommendations(self, result: TestResult) -> List[str]:
        """Generate performance recommendations"""
        recommendations = []
        
        if result.failed_requests > 0:
            error_rate = result.failed_requests / result.total_requests
            if error_rate > 0.05:  # 5% error rate
                recommendations.append(f"High error rate detected ({error_rate:.1%}). Investigate server errors and implement better error handling.")
            elif error_rate > 0.01:  # 1% error rate
                recommendations.append("Moderate error rate detected. Monitor error patterns and optimize error handling.")
        
        # Response time recommendations
        response_times = [m.value for m in result.metrics if m.metric_type == MetricType.RESPONSE_TIME]
        if response_times:
            avg_response_time = statistics.mean(response_times)
            if avg_response_time > 2.0:
                recommendations.append("High average response time detected. Consider optimizing database queries and implementing caching.")
            elif avg_response_time > 1.0:
                recommendations.append("Above-average response time. Monitor performance bottlenecks and consider optimization.")
        
        # System resource recommendations
        system_metrics = self._get_system_metrics_summary(result)
        if system_metrics:
            if system_metrics.get("cpu_usage", {}).get("max", 0) > 80:
                recommendations.append("High CPU usage detected. Consider scaling up CPU resources or optimizing CPU-intensive operations.")
            
            if system_metrics.get("memory_usage", {}).get("max", 0) > 85:
                recommendations.append("High memory usage detected. Investigate memory leaks and consider scaling memory resources.")
        
        # Throughput recommendations
        test_duration = (result.end_time - result.start_time).total_seconds()
        throughput = result.total_requests / test_duration if test_duration > 0 else 0
        if throughput < 10:  # Less than 10 requests per second
            recommendations.append("Low throughput detected. Consider optimizing application performance and database queries.")
        
        return recommendations
    
    def _evaluate_test_passed(self, result: TestResult) -> bool:
        """Evaluate if test passed all thresholds"""
        thresholds = result.test_config.thresholds
        
        # Check error rate
        error_rate = result.failed_requests / result.total_requests if result.total_requests > 0 else 1
        if error_rate > thresholds.get("error_rate", 0.01):
            return False
        
        # Check response time
        response_times = [m.value for m in result.metrics if m.metric_type == MetricType.RESPONSE_TIME]
        if response_times:
            avg_response_time = statistics.mean(response_times)
            if avg_response_time > thresholds.get("response_time", 1.0):
                return False
        
        # Check system metrics
        system_metrics = self._get_system_metrics_summary(result)
        if system_metrics:
            cpu_max = system_metrics.get("cpu_usage", {}).get("max", 0)
            if cpu_max > thresholds.get("cpu_usage", 80.0):
                return False
            
            memory_max = system_metrics.get("memory_usage", {}).get("max", 0)
            if memory_max > thresholds.get("memory_usage", 80.0):
                return False
        
        return True
    
    def get_available_templates(self) -> List[str]:
        """Get list of available test templates"""
        return list(self.test_templates.keys())
    
    def get_template(self, template_name: str) -> Optional[LoadTestConfig]:
        """Get specific test template"""
        return self.test_templates.get(template_name)
    
    async def run_template_test(self, template_name: str, **overrides) -> TestResult:
        """Run test from template with optional overrides"""
        template = self.get_template(template_name)
        if not template:
            raise ValueError(f"Template '{template_name}' not found")
        
        # Apply overrides to template
        config_dict = asdict(template)
        config_dict.update(overrides)
        
        config = LoadTestConfig(**config_dict)
        return await self.run_load_test(config)

# Export main classes
__all__ = [
    'LoadTestEngine',
    'LoadTestConfig',
    'PerformanceMetric',
    'TestResult',
    'LoadTestType',
    'MetricType',
    'SystemMonitor'
]