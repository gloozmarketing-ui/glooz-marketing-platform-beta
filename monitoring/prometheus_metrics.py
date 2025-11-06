"""
Real-time Monitoring System - Prometheus Metrics und Alerting
Basierend auf Technical_Deep_Dive_Critical_Optimizations.md und GPU_Worker_Isolation_Technical_Specification.md
Implementiert umfassendes Monitoring für GPU, API Performance und System Health
"""

from prometheus_client import (
    Counter, Histogram, Gauge, Info, 
    CollectorRegistry, generate_latest, 
    CONTENT_TYPE_LATEST, start_http_server
)
import time
import psutil
import logging
import asyncio
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import json

# GPU Monitoring (if available) - FIXED: Proper error handling
try:
    import py3nvml.py3nvml as nvml
    GPU_AVAILABLE = True
except ImportError:
    GPU_AVAILABLE = False
    nvml = None
    logging.warning("py3nvml not available, GPU metrics disabled")
except Exception as e:
    GPU_AVAILABLE = False
    nvml = None
    logging.error(f"GPU monitoring initialization failed: {e}")

# Logging Configuration
logger = logging.getLogger(__name__)

# === GPU METRICS ===
class GPUMetrics:
    """GPU-specific Prometheus metrics"""
    
    def __init__(self):
        self.gpu_memory_total = Gauge(
            'gpu_memory_total_mb', 
            'Total GPU memory', 
            ['gpu_id']
        )
        self.gpu_memory_used = Gauge(
            'gpu_memory_used_mb', 
            'Used GPU memory', 
            ['gpu_id']
        )
        self.gpu_memory_free = Gauge(
            'gpu_memory_free_mb', 
            'Free GPU memory', 
            ['gpu_id']
        )
        self.gpu_utilization = Gauge(
            'gpu_utilization_percent', 
            'GPU utilization', 
            ['gpu_id']
        )
        self.gpu_temperature = Gauge(
            'gpu_temperature_celsius', 
            'GPU temperature', 
            ['gpu_id']
        )
        self.gpu_power_usage = Gauge(
            'gpu_power_usage_watts', 
            'GPU power usage', 
            ['gpu_id']
        )
        
        # GPU Job metrics
        self.gpu_job_queue_depth = Gauge(
            'gpu_job_queue_depth', 
            'GPU job queue depth', 
            ['gpu_id', 'priority']
        )
        self.gpu_job_duration = Histogram(
            'gpu_job_duration_seconds', 
            'GPU job duration', 
            ['gpu_id', 'job_type']
        )
        self.gpu_memory_allocations = Counter(
            'gpu_memory_allocations_total', 
            'Total memory allocations', 
            ['gpu_id']
        )
        self.gpu_job_failures = Counter(
            'gpu_job_failures_total', 
            'Total GPU job failures', 
            ['gpu_id', 'failure_reason']
        )
    
    def update_gpu_stats(self, gpu_id: str, stats: Dict[str, Any]):
        """Update GPU statistics"""
        self.gpu_memory_total.labels(gpu_id=gpu_id).set(stats['memory_total'])
        self.gpu_memory_used.labels(gpu_id=gpu_id).set(stats['memory_used'])
        self.gpu_memory_free.labels(gpu_id=gpu_id).set(stats['memory_free'])
        self.gpu_utilization.labels(gpu_id=gpu_id).set(stats['gpu_utilization'])
        self.gpu_temperature.labels(gpu_id=gpu_id).set(stats['temperature'])
        self.gpu_power_usage.labels(gpu_id=gpu_id).set(stats['power_usage'])
    
    def record_job_duration(self, gpu_id: str, job_type: str, duration: float):
        """Record GPU job duration"""
        self.gpu_job_duration.labels(gpu_id=gpu_id, job_type=job_type).observe(duration)
    
    def record_job_failure(self, gpu_id: str, failure_reason: str):
        """Record GPU job failure"""
        self.gpu_job_failures.labels(gpu_id=gpu_id, failure_reason=failure_reason).inc()
    
    def update_queue_depth(self, gpu_id: str, priority: str, depth: int):
        """Update GPU job queue depth"""
        self.gpu_job_queue_depth.labels(gpu_id=gpu_id, priority=priority).set(depth)

# === API PERFORMANCE METRICS ===
class APIPerformanceMetrics:
    """API Performance Prometheus metrics"""
    
    def __init__(self):
        # Request metrics
        self.api_requests_total = Counter(
            'api_requests_total',
            'Total API requests',
            ['method', 'endpoint', 'status_code']
        )
        self.api_request_duration = Histogram(
            'api_request_duration_seconds',
            'API request duration',
            ['method', 'endpoint']
        )
        self.api_request_size_bytes = Histogram(
            'api_request_size_bytes',
            'API request size in bytes',
            ['method', 'endpoint']
        )
        self.api_response_size_bytes = Histogram(
            'api_response_size_bytes',
            'API response size in bytes',
            ['method', 'endpoint']
        )
        
        # Cache metrics
        self.cache_hits_total = Counter(
            'cache_hits_total',
            'Total cache hits',
            ['cache_type']  # l1, l2, redis
        )
        self.cache_misses_total = Counter(
            'cache_misses_total',
            'Total cache misses',
            ['cache_type']
        )
        
        # Database metrics
        self.db_query_duration = Histogram(
            'db_query_duration_seconds',
            'Database query duration',
            ['query_type', 'table']
        )
        self.db_connections_active = Gauge(
            'db_connections_active',
            'Active database connections'
        )
        self.db_connections_idle = Gauge(
            'db_connections_idle',
            'Idle database connections'
        )
        
        # System metrics
        self.cpu_utilization = Gauge(
            'cpu_utilization_percent',
            'CPU utilization percentage'
        )
        self.memory_utilization = Gauge(
            'memory_utilization_percent',
            'Memory utilization percentage'
        )
        self.disk_utilization = Gauge(
            'disk_utilization_percent',
            'Disk utilization percentage'
        )
    
    def record_request(self, method: str, endpoint: str, status_code: int, duration: float, 
                      request_size: int = 0, response_size: int = 0):
        """Record API request metrics"""
        self.api_requests_total.labels(
            method=method, 
            endpoint=endpoint, 
            status_code=status_code
        ).inc()
        self.api_request_duration.labels(
            method=method, 
            endpoint=endpoint
        ).observe(duration)
        
        if request_size > 0:
            self.api_request_size_bytes.labels(
                method=method, 
                endpoint=endpoint
            ).observe(request_size)
        
        if response_size > 0:
            self.api_response_size_bytes.labels(
                method=method, 
                endpoint=endpoint
            ).observe(response_size)
    
    def record_cache_hit(self, cache_type: str):
        """Record cache hit"""
        self.cache_hits_total.labels(cache_type=cache_type).inc()
    
    def record_cache_miss(self, cache_type: str):
        """Record cache miss"""
        self.cache_misses_total.labels(cache_type=cache_type).inc()
    
    def record_db_query(self, query_type: str, table: str, duration: float):
        """Record database query"""
        self.db_query_duration.labels(
            query_type=query_type, 
            table=table
        ).observe(duration)
    
    def update_connection_stats(self, active: int, idle: int):
        """Update database connection statistics"""
        self.db_connections_active.set(active)
        self.db_connections_idle.set(idle)
    
    def update_system_stats(self):
        """Update system resource statistics"""
        self.cpu_utilization.set(psutil.cpu_percent())
        self.memory_utilization.set(psutil.virtual_memory().percent)
        self.disk_utilization.set(psutil.disk_usage('/').percent)

# === QUEUE MONITORING METRICS ===
class QueueMetrics:
    """Celery Queue Prometheus metrics"""
    
    def __init__(self):
        self.queue_depth = Gauge(
            'celery_queue_depth',
            'Queue depth',
            ['queue_name', 'queue_type']
        )
        self.active_tasks = Gauge(
            'celery_active_tasks',
            'Active tasks',
            ['queue_name', 'worker_name']
        )
        self.task_duration = Histogram(
            'celery_task_duration_seconds',
            'Task duration',
            ['task_name', 'queue_name']
        )
        self.task_failures = Counter(
            'celery_task_failures_total',
            'Total task failures',
            ['task_name', 'queue_name', 'failure_reason']
        )
        self.task_retries = Counter(
            'celery_task_retries_total',
            'Total task retries',
            ['task_name', 'queue_name']
        )
        
        # Queue-specific metrics
        self.gpu_queue_depth = Gauge(
            'gpu_queue_depth',
            'GPU task queue depth',
            ['priority']
        )
        self.cpu_queue_depth = Gauge(
            'cpu_queue_depth',
            'CPU task queue depth',
            ['priority']
        )
        self.priority_queue_depth = Gauge(
            'priority_queue_depth',
            'Priority queue depth',
            ['priority_level']
        )
    
    def update_queue_depth(self, queue_name: str, queue_type: str, depth: int):
        """Update queue depth"""
        self.queue_depth.labels(
            queue_name=queue_name, 
            queue_type=queue_type
        ).set(depth)
    
    def update_active_tasks(self, queue_name: str, worker_name: str, count: int):
        """Update active tasks"""
        self.active_tasks.labels(
            queue_name=queue_name, 
            worker_name=worker_name
        ).set(count)
    
    def record_task_duration(self, task_name: str, queue_name: str, duration: float):
        """Record task duration"""
        self.task_duration.labels(
            task_name=task_name, 
            queue_name=queue_name
        ).observe(duration)
    
    def record_task_failure(self, task_name: str, queue_name: str, failure_reason: str):
        """Record task failure"""
        self.task_failures.labels(
            task_name=task_name, 
            queue_name=queue_name, 
            failure_reason=failure_reason
        ).inc()
    
    def record_task_retry(self, task_name: str, queue_name: str):
        """Record task retry"""
        self.task_retries.labels(
            task_name=task_name, 
            queue_name=queue_name
        ).inc()
    
    def update_gpu_queue_depth(self, priority: str, depth: int):
        """Update GPU queue depth"""
        self.gpu_queue_depth.labels(priority=priority).set(depth)
    
    def update_cpu_queue_depth(self, priority: str, depth: int):
        """Update CPU queue depth"""
        self.cpu_queue_depth.labels(priority=priority).set(depth)
    
    def update_priority_queue_depth(self, priority_level: str, depth: int):
        """Update priority queue depth"""
        self.priority_queue_depth.labels(priority_level=priority_level).set(depth)

# === BUSINESS METRICS ===
class BusinessMetrics:
    """Business KPIs Prometheus metrics"""
    
    def __init__(self):
        # Campaign metrics
        self.campaigns_created_total = Counter(
            'campaigns_created_total',
            'Total campaigns created',
            ['industry', 'goal', 'user_tier']
        )
        self.campaign_completion_time = Histogram(
            'campaign_completion_time_seconds',
            'Campaign completion time',
            ['complexity_level']
        )
        self.campaign_success_rate = Gauge(
            'campaign_success_rate_percent',
            'Campaign success rate',
            ['industry']
        )
        
        # AI Asset generation metrics
        self.assets_generated_total = Counter(
            'assets_generated_total',
            'Total assets generated',
            ['asset_type', 'resolution', 'model_used']
        )
        self.asset_generation_time = Histogram(
            'asset_generation_time_seconds',
            'Asset generation time',
            ['asset_type', 'resolution']
        )
        self.ai_generation_failures = Counter(
            'ai_generation_failures_total',
            'Total AI generation failures',
            ['asset_type', 'failure_reason']
        )
        
        # User experience metrics
        self.user_session_duration = Histogram(
            'user_session_duration_seconds',
            'User session duration',
            ['user_type']
        )
        self.user_conversion_rate = Gauge(
            'user_conversion_rate_percent',
            'User conversion rate',
            ['funnel_step']
        )
        self.daily_active_users = Gauge(
            'daily_active_users',
            'Daily active users'
        )
        
        # Cost and ROI metrics
        self.gpu_cost_per_hour = Gauge(
            'gpu_cost_per_hour_usd',
            'GPU cost per hour in USD'
        )
        self.api_cost_per_request = Gauge(
            'api_cost_per_request_usd',
            'API cost per request in USD'
        )
        self.estimated_roi = Gauge(
            'estimated_roi_percent',
            'Estimated ROI percentage'
        )
    
    def record_campaign_created(self, industry: str, goal: str, user_tier: str):
        """Record campaign creation"""
        self.campaigns_created_total.labels(
            industry=industry, 
            goal=goal, 
            user_tier=user_tier
        ).inc()
    
    def record_campaign_completion(self, complexity_level: str, duration: float):
        """Record campaign completion"""
        self.campaign_completion_time.labels(
            complexity_level=complexity_level
        ).observe(duration)
    
    def update_campaign_success_rate(self, industry: str, rate: float):
        """Update campaign success rate"""
        self.campaign_success_rate.labels(industry=industry).set(rate)
    
    def record_asset_generated(self, asset_type: str, resolution: str, model_used: str):
        """Record asset generation"""
        self.assets_generated_total.labels(
            asset_type=asset_type, 
            resolution=resolution, 
            model_used=model_used
        ).inc()
    
    def record_asset_generation_time(self, asset_type: str, resolution: str, duration: float):
        """Record asset generation time"""
        self.asset_generation_time.labels(
            asset_type=asset_type, 
            resolution=resolution
        ).observe(duration)
    
    def record_ai_generation_failure(self, asset_type: str, failure_reason: str):
        """Record AI generation failure"""
        self.ai_generation_failures.labels(
            asset_type=asset_type, 
            failure_reason=failure_reason
        ).inc()
    
    def record_user_session(self, user_type: str, duration: float):
        """Record user session"""
        self.user_session_duration.labels(user_type=user_type).observe(duration)
    
    def update_user_conversion_rate(self, funnel_step: str, rate: float):
        """Update user conversion rate"""
        self.user_conversion_rate.labels(funnel_step=funnel_step).set(rate)
    
    def update_daily_active_users(self, count: int):
        """Update daily active users"""
        self.daily_active_users.set(count)
    
    def update_gpu_cost_per_hour(self, cost: float):
        """Update GPU cost per hour"""
        self.gpu_cost_per_hour.set(cost)
    
    def update_api_cost_per_request(self, cost: float):
        """Update API cost per request"""
        self.api_cost_per_request.set(cost)
    
    def update_estimated_roi(self, roi: float):
        """Update estimated ROI"""
        self.estimated_roi.set(roi)

# === ALERTING SYSTEM ===
@dataclass
class AlertRule:
    """Alert rule configuration"""
    name: str
    query: str
    duration: int
    severity: str  # critical, warning, info
    description: str
    actions: List[str]
    notification_channels: List[str]

class AlertingSystem:
    """Prometheus Alerting System"""
    
    def __init__(self):
        self.alert_rules = self._load_default_alert_rules()
        self.active_alerts = {}
        self.notification_channels = self._setup_notification_channels()
        
    def _load_default_alert_rules(self) -> List[AlertRule]:
        """Load default alert rules"""
        return [
            AlertRule(
                name="HighGPUUtilization",
                query="gpu_utilization_percent > 90",
                duration=300,  # 5 minutes
                severity="critical",
                description="GPU utilization above 90% for more than 5 minutes",
                actions=["scale_up_gpu", "stop_low_priority_jobs"],
                notification_channels=["email", "slack"]
            ),
            AlertRule(
                name="HighGPUMemoryUsage",
                query="gpu_memory_used_mb / gpu_memory_total_mb > 0.85",
                duration=180,  # 3 minutes
                severity="warning",
                description="GPU memory usage above 85%",
                actions=["cleanup_gpu_cache", "alert_ops_team"],
                notification_channels=["slack"]
            ),
            AlertRule(
                name="HighAPILatency",
                query="api_request_duration_seconds > 2",
                duration=120,  # 2 minutes
                severity="warning",
                description="API response time above 2 seconds",
                actions=["check_database_performance", "clear_api_cache"],
                notification_channels=["slack"]
            ),
            AlertRule(
                name="HighErrorRate",
                query="rate(api_requests_total{status_code=~'5..'}[5m]) > 0.1",
                duration=60,  # 1 minute
                severity="critical",
                description="Error rate above 10%",
                actions=["enable_circuit_breaker", "alert_oncall_team"],
                notification_channels=["email", "slack", "pagerduty"]
            ),
            AlertRule(
                name="HighQueueDepth",
                query="gpu_queue_depth > 100",
                duration=240,  # 4 minutes
                severity="warning",
                description="GPU queue depth above 100",
                actions=["scale_up_gpu_workers", "prioritize_urgent_jobs"],
                notification_channels=["slack"]
            ),
            AlertRule(
                name="DatabaseConnectionExhaustion",
                query="db_connections_active > 45",
                duration=60,  # 1 minute
                severity="critical",
                description="Database connections near exhaustion",
                actions=["scale_up_database", "close_idle_connections"],
                notification_channels=["email", "pagerduty"]
            )
        ]
    
    def _setup_notification_channels(self) -> Dict[str, Any]:
        """Setup notification channels"""
        return {
            'email': {
                'smtp_server': 'smtp.company.com',
                'recipients': ['ops@company.com', 'devops@company.com']
            },
            'slack': {
                'webhook_url': 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK',
                'channel': '#alerts'
            },
            'pagerduty': {
                'service_key': 'YOUR_PAGERDUTY_SERVICE_KEY',
                'description': 'Marketing Platform Alert'
            }
        }
    
    async def evaluate_alerts(self, metrics_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Evaluate alert rules against current metrics"""
        triggered_alerts = []
        
        for rule in self.alert_rules:
            try:
                # Simplified alert evaluation - in real implementation would use PromQL
                is_triggered = await self._evaluate_rule(rule, metrics_data)
                
                if is_triggered:
                    alert = {
                        'rule_name': rule.name,
                        'severity': rule.severity,
                        'description': rule.description,
                        'timestamp': datetime.now(),
                        'actions': rule.actions,
                        'notification_channels': rule.notification_channels
                    }
                    
                    triggered_alerts.append(alert)
                    
                    # Send notifications
                    await self._send_notifications(alert)
                    
                    # Execute actions
                    await self._execute_actions(rule.actions, alert)
                    
            except Exception as e:
                logger.error(f"Error evaluating alert rule {rule.name}: {e}")
        
        return triggered_alerts
    
    async def _evaluate_rule(self, rule: AlertRule, metrics_data: Dict[str, Any]) -> bool:
        """Evaluate individual alert rule"""
        
        # Simplified rule evaluation - in real implementation would use PromQL queries
        if rule.name == "HighGPUUtilization":
            gpu_utils = metrics_data.get('gpu_utilization', [])
            if gpu_utils and max(gpu_utils) > 90:
                return True
                
        elif rule.name == "HighGPUMemoryUsage":
            gpu_memory = metrics_data.get('gpu_memory_utilization', [])
            if gpu_memory and max(gpu_memory) > 85:
                return True
                
        elif rule.name == "HighAPILatency":
            api_latency = metrics_data.get('api_request_duration', [])
            if api_latency and max(api_latency) > 2:
                return True
        
        # Add more rule evaluations...
        
        return False
    
    async def _send_notifications(self, alert: Dict[str, Any]):
        """Send alert notifications"""
        
        for channel in alert['notification_channels']:
            try:
                if channel == 'email':
                    await self._send_email_alert(alert)
                elif channel == 'slack':
                    await self._send_slack_alert(alert)
                elif channel == 'pagerduty':
                    await self._send_pagerduty_alert(alert)
                    
            except Exception as e:
                logger.error(f"Failed to send {channel} notification: {e}")
    
    async def _send_email_alert(self, alert: Dict[str, Any]):
        """Send email alert"""
        logger.info(f"Sending email alert: {alert['rule_name']}")
        # In real implementation, would use SMTP
        pass
    
    async def _send_slack_alert(self, alert: Dict[str, Any]):
        """Send Slack alert"""
        logger.info(f"Sending Slack alert: {alert['rule_name']}")
        # In real implementation, would use Slack webhook
        pass
    
    async def _send_pagerduty_alert(self, alert: Dict[str, Any]):
        """Send PagerDuty alert"""
        logger.info(f"Sending PagerDuty alert: {alert['rule_name']}")
        # In real implementation, would use PagerDuty API
        pass
    
    async def _execute_actions(self, actions: List[str], alert: Dict[str, Any]):
        """Execute alert actions"""
        
        for action in actions:
            try:
                if action == "scale_up_gpu":
                    await self._scale_up_gpu()
                elif action == "stop_low_priority_jobs":
                    await self._stop_low_priority_jobs()
                elif action == "cleanup_gpu_cache":
                    await self._cleanup_gpu_cache()
                elif action == "enable_circuit_breaker":
                    await self._enable_circuit_breaker()
                elif action == "scale_up_gpu_workers":
                    await self._scale_up_gpu_workers()
                    
            except Exception as e:
                logger.error(f"Failed to execute action {action}: {e}")
    
    async def _scale_up_gpu(self):
        """Scale up GPU resources"""
        logger.info("Scaling up GPU resources")
        # In real implementation, would call RunPod API
        pass
    
    async def _stop_low_priority_jobs(self):
        """Stop low priority jobs"""
        logger.info("Stopping low priority jobs")
        # In real implementation, would cancel low priority Celery tasks
        pass
    
    async def _cleanup_gpu_cache(self):
        """Cleanup GPU cache"""
        logger.info("Cleaning up GPU cache")
        # In real implementation, would clear GPU memory cache
        pass
    
    async def _enable_circuit_breaker(self):
        """Enable circuit breaker"""
        logger.info("Enabling circuit breaker")
        # In real implementation, would enable API circuit breaker
        pass
    
    async def _scale_up_gpu_workers(self):
        """Scale up GPU workers"""
        logger.info("Scaling up GPU workers")
        # In real implementation, would create additional GPU workers
        pass

# === MONITORING COORDINATOR ===
class MonitoringCoordinator:
    """Main monitoring coordinator"""
    
    def __init__(self):
        self.gpu_metrics = GPUMetrics()
        self.api_metrics = APIPerformanceMetrics()
        self.queue_metrics = QueueMetrics()
        self.business_metrics = BusinessMetrics()
        self.alerting_system = AlertingSystem()
        self.registry = CollectorRegistry()
        
        # Start Prometheus metrics server
        self._start_metrics_server()
        
        # Monitoring intervals
        self.gpu_monitor_interval = 30  # seconds
        self.system_monitor_interval = 10  # seconds
        self.alert_evaluation_interval = 60  # seconds
    
    def _start_metrics_server(self, port: int = 8000):
        """Start Prometheus metrics server"""
        try:
            start_http_server(port, registry=self.registry)
            logger.info(f"Prometheus metrics server started on port {port}")
        except Exception as e:
            logger.error(f"Failed to start metrics server: {e}")
    
    async def start_monitoring(self):
        """Start all monitoring tasks"""
        
        # GPU monitoring task
        gpu_task = asyncio.create_task(self._gpu_monitoring_loop())
        
        # System monitoring task
        system_task = asyncio.create_task(self._system_monitoring_loop())
        
        # Alert evaluation task
        alert_task = asyncio.create_task(self._alert_evaluation_loop())
        
        logger.info("All monitoring tasks started")
        
        # Wait for all tasks
        await asyncio.gather(gpu_task, system_task, alert_task)
    
    async def _gpu_monitoring_loop(self):
        """GPU monitoring loop"""
        while True:
            try:
                if GPU_AVAILABLE:
                    await self._update_gpu_metrics()
                await asyncio.sleep(self.gpu_monitor_interval)
            except Exception as e:
                logger.error(f"GPU monitoring error: {e}")
                await asyncio.sleep(self.gpu_monitor_interval * 2)
    
    async def _system_monitoring_loop(self):
        """System resource monitoring loop"""
        while True:
            try:
                self.api_metrics.update_system_stats()
                await asyncio.sleep(self.system_monitor_interval)
            except Exception as e:
                logger.error(f"System monitoring error: {e}")
                await asyncio.sleep(self.system_monitor_interval * 2)
    
    async def _alert_evaluation_loop(self):
        """Alert evaluation loop"""
        while True:
            try:
                # Get current metrics data
                metrics_data = await self._collect_metrics_data()
                
                # Evaluate alerts
                triggered_alerts = await self.alerting_system.evaluate_alerts(metrics_data)
                
                if triggered_alerts:
                    logger.warning(f"Triggered {len(triggered_alerts)} alerts")
                
                await asyncio.sleep(self.alert_evaluation_interval)
            except Exception as e:
                logger.error(f"Alert evaluation error: {e}")
                await asyncio.sleep(self.alert_evaluation_interval * 2)
    
    async def _update_gpu_metrics(self):
        """Update GPU metrics"""
        try:
            nvml.nvmlInit()
            device_count = nvml.nvmlDeviceGetCount()
            
            for i in range(device_count):
                handle = nvml.nvmlDeviceGetHandleByIndex(i)
                
                # Get GPU stats
                memory_info = nvml.nvmlDeviceGetMemoryInfo(handle)
                utilization = nvml.nvmlDeviceGetUtilizationRates(handle)
                
                # Temperature and power with error handling
                try:
                    temperature = nvml.nvmlDeviceGetTemperature(handle, nvml.NVML_TEMPERATURE_GPU)
                except:
                    temperature = 0
                
                try:
                    power_usage = nvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # Convert to watts
                except:
                    power_usage = 0
                
                gpu_stats = {
                    'memory_total': memory_info.total // (1024*1024),  # MB
                    'memory_used': memory_info.used // (1024*1024),    # MB
                    'memory_free': memory_info.free // (1024*1024),    # MB
                    'gpu_utilization': utilization.gpu,
                    'memory_utilization': utilization.memory,
                    'temperature': temperature,
                    'power_usage': power_usage
                }
                
                self.gpu_metrics.update_gpu_stats(f'gpu_{i}', gpu_stats)
                
        except Exception as e:
            logger.error(f"Error updating GPU metrics: {e}")
    
    async def _collect_metrics_data(self) -> Dict[str, Any]:
        """Collect current metrics data for alert evaluation"""
        
        # Mock metrics data collection
        return {
            'gpu_utilization': [75.5, 82.3],  # Mock GPU utilizations
            'gpu_memory_utilization': [68.2, 71.5],
            'api_request_duration': [0.5, 1.2, 0.8],
            'queue_depths': {
                'gpu_high_priority': 15,
                'gpu_medium_priority': 8,
                'cpu_intensive': 25
            }
        }

# === DASHBOARD DATA PROVIDER ===
class DashboardDataProvider:
    """Provides real-time data for monitoring dashboards"""
    
    def __init__(self, monitoring_coordinator: MonitoringCoordinator):
        self.monitoring_coordinator = monitoring_coordinator
    
    async def get_gpu_overview(self) -> Dict[str, Any]:
        """Get GPU overview for dashboard"""
        
        if not GPU_AVAILABLE:
            return {
                'total_gpus': 0,
                'active_gpus': 0,
                'failed_gpus': 0,
                'average_utilization': 0,
                'average_memory_utilization': 0,
                'message': 'GPU monitoring not available'
            }
        
        try:
            # Mock GPU overview data
            return {
                'total_gpus': 2,
                'active_gpus': 2,
                'failed_gpus': 0,
                'average_utilization': 78.9,
                'average_memory_utilization': 69.8,
                'gpus': [
                    {
                        'gpu_id': 0,
                        'utilization': 82.3,
                        'memory_utilization': 75.2,
                        'temperature': 78,
                        'active_jobs': 3
                    },
                    {
                        'gpu_id': 1,
                        'utilization': 75.5,
                        'memory_utilization': 64.4,
                        'temperature': 72,
                        'active_jobs': 2
                    }
                ]
            }
        except Exception as e:
            logger.error(f"Error getting GPU overview: {e}")
            return {'error': str(e)}
    
    async def get_queue_status(self) -> Dict[str, Any]:
        """Get job queue status for dashboard"""
        
        # Mock queue status data
        return {
            'gpu_queue_depth': 23,
            'cpu_queue_depth': 42,
            'estimated_processing_time': 145,  # seconds
            'priority_distribution': [
                {'priority': 'critical', 'count': 3},
                {'priority': 'high', 'count': 12},
                {'priority': 'medium', 'count': 28},
                {'priority': 'low', 'count': 22}
            ]
        }
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for dashboard"""
        
        # Mock performance metrics
        return {
            'avg_response_time': 0.245,  # seconds
            'p95_response_time': 0.567,
            'p99_response_time': 1.234,
            'success_rate': 99.2,
            'throughput': 1250,  # requests per minute
            'cache_hit_rate': 87.5,
            'error_rate': 0.8
        }

# === EXPORT MAIN CLASSES ===
__all__ = [
    'GPUMetrics',
    'APIPerformanceMetrics', 
    'QueueMetrics',
    'BusinessMetrics',
    'AlertingSystem',
    'MonitoringCoordinator',
    'DashboardDataProvider'
]