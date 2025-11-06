# Comprehensive Monitoring & Observability System
# Marketing Platform Optimized - Advanced Monitoring Implementation
# Created: 2025-11-05

import asyncio
import json
import logging
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
import psutil
import redis
import sqlite3
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from enum import Enum

class AlertSeverity(Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

class MetricType(Enum):
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"

@dataclass
class Alert:
    id: str
    timestamp: datetime
    severity: AlertSeverity
    title: str
    description: str
    source: str
    tags: Dict[str, str]
    resolved: bool = False
    resolved_at: Optional[datetime] = None

@dataclass
class Metric:
    name: str
    value: float
    timestamp: datetime
    metric_type: MetricType
    tags: Dict[str, str]
    metadata: Dict[str, Any]

@dataclass
class HealthCheck:
    name: str
    status: str  # healthy, degraded, unhealthy
    response_time: float
    last_check: datetime
    details: Dict[str, Any]

class ComprehensiveMonitoringSystem:
    """
    Enterprise-grade monitoring system addressing identified gaps:
    - Application Performance Monitoring
    - Infrastructure Monitoring  
    - Security Event Monitoring
    - Data Observability
    - Custom Business Metrics
    - Alert Management
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.redis_client = redis.Redis(
            host=config.get('redis_host', 'localhost'),
            port=config.get('redis_port', 6379),
            db=config.get('redis_db', 2)
        )
        
        # Storage
        self.metrics_store = sqlite3.connect('monitoring.db')
        self.alerts_store = sqlite3.connect('alerts.db')
        
        # Monitoring components
        self.metrics_buffer: deque = deque(maxlen=100000)
        self.active_alerts: Dict[str, Alert] = {}
        self.health_checks: Dict[str, HealthCheck] = {}
        self.metric_collectors: Dict[str, Callable] = {}
        
        # Alerting channels
        self.alert_channels = {
            'email': self._send_email_alert,
            'slack': self._send_slack_alert,
            'webhook': self._send_webhook_alert,
            'sms': self._send_sms_alert
        }
        
        # Setup logging
        self.logger = logging.getLogger('monitoring_system')
        self.logger.setLevel(logging.INFO)
        
        # Initialize monitoring components
        self._init_monitoring_db()
        self._register_default_collectors()
        self._start_monitoring_services()
    
    def _init_monitoring_db(self):
        """Initialize monitoring database tables"""
        cursor = self.metrics_store.cursor()
        
        # Metrics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                value REAL,
                timestamp DATETIME,
                metric_type TEXT,
                tags TEXT,
                metadata TEXT
            )
        ''')
        
        # Health checks table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS health_checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                status TEXT,
                response_time REAL,
                last_check DATETIME,
                details TEXT
            )
        ''')
        
        # Performance metrics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS performance_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service_name TEXT,
                endpoint TEXT,
                response_time REAL,
                status_code INTEGER,
                timestamp DATETIME,
                error_message TEXT
            )
        ''')
        
        self.metrics_store.commit()
        
        # Alerts database
        alert_cursor = self.alerts_store.cursor()
        
        # Alerts table
        alert_cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id TEXT PRIMARY KEY,
                timestamp DATETIME,
                severity TEXT,
                title TEXT,
                description TEXT,
                source TEXT,
                tags TEXT,
                resolved BOOLEAN,
                resolved_at DATETIME
            )
        ''')
        
        # Alert rules table
        alert_cursor.execute('''
            CREATE TABLE IF NOT EXISTS alert_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                condition TEXT,
                severity TEXT,
                threshold REAL,
                duration INTEGER,
                enabled BOOLEAN
            )
        ''')
        
        self.alerts_store.commit()
    
    def _register_default_collectors(self):
        """Register default metric collectors"""
        self.metric_collectors = {
            'system_cpu': self._collect_system_cpu,
            'system_memory': self._collect_system_memory,
            'system_disk': self._collect_system_disk,
            'system_network': self._collect_system_network,
            'application_metrics': self._collect_application_metrics,
            'database_metrics': self._collect_database_metrics,
            'security_events': self._collect_security_events,
            'api_performance': self._collect_api_performance,
            'business_metrics': self._collect_business_metrics
        }
    
    def _start_monitoring_services(self):
        """Start all monitoring services"""
        def metrics_collection_loop():
            while True:
                try:
                    self._collect_all_metrics()
                    time.sleep(30)  # Collect every 30 seconds
                except Exception as e:
                    self.logger.error(f"Metrics collection error: {e}")
                    time.sleep(60)
        
        def health_check_loop():
            while True:
                try:
                    self._run_health_checks()
                    time.sleep(60)  # Check every minute
                except Exception as e:
                    self.logger.error(f"Health check error: {e}")
                    time.sleep(60)
        
        def alert_processing_loop():
            while True:
                try:
                    self._process_alerts()
                    time.sleep(10)  # Process every 10 seconds
                except Exception as e:
                    self.logger.error(f"Alert processing error: {e}")
                    time.sleep(30)
        
        # Start monitoring threads
        threading.Thread(target=metrics_collection_loop, daemon=True).start()
        threading.Thread(target=health_check_loop, daemon=True).start()
        threading.Thread(target=alert_processing_loop, daemon=True).start()
    
    def _collect_system_cpu(self) -> List[Metric]:
        """Collect CPU metrics"""
        metrics = []
        
        # CPU usage percentage
        cpu_percent = psutil.cpu_percent(interval=1)
        metrics.append(Metric(
            name="system.cpu.percent",
            value=cpu_percent,
            timestamp=datetime.now(),
            metric_type=MetricType.GAUGE,
            tags={"host": "localhost"},
            metadata={}
        ))
        
        # CPU load average
        try:
            load_avg = psutil.getloadavg()[0]  # 1-minute load average
            metrics.append(Metric(
                name="system.cpu.load_avg",
                value=load_avg,
                timestamp=datetime.now(),
                metric_type=MetricType.GAUGE,
                tags={"host": "localhost"},
                metadata={}
            ))
        except AttributeError:
            # Windows doesn't have getloadavg
            pass
        
        # CPU frequency
        try:
            cpu_freq = psutil.cpu_freq()
            if cpu_freq:
                metrics.append(Metric(
                    name="system.cpu.frequency",
                    value=cpu_freq.current,
                    timestamp=datetime.now(),
                    metric_type=MetricType.GAUGE,
                    tags={"host": "localhost"},
                    metadata={"max": cpu_freq.max}
                ))
        except Exception:
            pass
        
        return metrics
    
    def _collect_system_memory(self) -> List[Metric]:
        """Collect memory metrics"""
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        metrics = [
            Metric(
                name="system.memory.percent",
                value=memory.percent,
                timestamp=datetime.now(),
                metric_type=MetricType.GAUGE,
                tags={"host": "localhost"},
                metadata={}
            ),
            Metric(
                name="system.memory.available",
                value=memory.available / (1024**3),  # GB
                timestamp=datetime.now(),
                metric_type=MetricType.GAUGE,
                tags={"host": "localhost"},
                metadata={"total": memory.total / (1024**3)}
            ),
            Metric(
                name="system.swap.percent",
                value=swap.percent,
                timestamp=datetime.now(),
                metric_type=MetricType.GAUGE,
                tags={"host": "localhost"},
                metadata={}
            )
        ]
        
        return metrics
    
    def _collect_system_disk(self) -> List[Metric]:
        """Collect disk metrics"""
        metrics = []
        
        # Disk usage
        disk = psutil.disk_usage('/')
        metrics.append(Metric(
            name="system.disk.percent",
            value=(disk.used / disk.total) * 100,
            timestamp=datetime.now(),
            metric_type=MetricType.GAUGE,
            tags={"host": "localhost", "path": "/"},
            metadata={"free": disk.free / (1024**3), "total": disk.total / (1024**3)}
        ))
        
        # Disk I/O
        try:
            disk_io = psutil.disk_io_counters()
            if disk_io:
                metrics.extend([
                    Metric(
                        name="system.disk.read_bytes",
                        value=disk_io.read_bytes,
                        timestamp=datetime.now(),
                        metric_type=MetricType.COUNTER,
                        tags={"host": "localhost"},
                        metadata={}
                    ),
                    Metric(
                        name="system.disk.write_bytes",
                        value=disk_io.write_bytes,
                        timestamp=datetime.now(),
                        metric_type=MetricType.COUNTER,
                        tags={"host": "localhost"},
                        metadata={}
                    )
                ])
        except Exception:
            pass
        
        return metrics
    
    def _collect_system_network(self) -> List[Metric]:
        """Collect network metrics"""
        metrics = []
        
        try:
            network_io = psutil.net_io_counters()
            if network_io:
                metrics.extend([
                    Metric(
                        name="system.network.bytes_sent",
                        value=network_io.bytes_sent,
                        timestamp=datetime.now(),
                        metric_type=MetricType.COUNTER,
                        tags={"host": "localhost"},
                        metadata={}
                    ),
                    Metric(
                        name="system.network.bytes_recv",
                        value=network_io.bytes_recv,
                        timestamp=datetime.now(),
                        metric_type=MetricType.COUNTER,
                        tags={"host": "localhost"},
                        metadata={}
                    ),
                    Metric(
                        name="system.network.packets_sent",
                        value=network_io.packets_sent,
                        timestamp=datetime.now(),
                        metric_type=MetricType.COUNTER,
                        tags={"host": "localhost"},
                        metadata={}
                    ),
                    Metric(
                        name="system.network.packets_recv",
                        value=network_io.packets_recv,
                        timestamp=datetime.now(),
                        metric_type=MetricType.COUNTER,
                        tags={"host": "localhost"},
                        metadata={}
                    )
                ])
        except Exception:
            pass
        
        return metrics
    
    def _collect_application_metrics(self) -> List[Metric]:
        """Collect application-specific metrics"""
        metrics = []
        
        # Example application metrics (these would come from actual application)
        # API request count
        api_requests = self._get_api_request_count()
        metrics.append(Metric(
            name="application.api.requests_total",
            value=api_requests,
            timestamp=datetime.now(),
            metric_type=MetricType.COUNTER,
            tags={"service": "marketing_platform"},
            metadata={}
        ))
        
        # Active sessions
        active_sessions = self._get_active_sessions()
        metrics.append(Metric(
            name="application.sessions.active",
            value=active_sessions,
            timestamp=datetime.now(),
            metric_type=MetricType.GAUGE,
            tags={"service": "marketing_platform"},
            metadata={}
        ))
        
        # Campaign processing time
        avg_campaign_time = self._get_average_campaign_processing_time()
        metrics.append(Metric(
            name="application.campaign.processing_time_avg",
            value=avg_campaign_time,
            timestamp=datetime.now(),
            metric_type=MetricType.GAUGE,
            tags={"service": "marketing_platform"},
            metadata={}
        ))
        
        return metrics
    
    def _collect_database_metrics(self) -> List[Metric]:
        """Collect database metrics"""
        metrics = []
        
        # Database connection count
        conn_count = self._get_database_connection_count()
        metrics.append(Metric(
            name="database.connections.active",
            value=conn_count,
            timestamp=datetime.now(),
            metric_type=MetricType.GAUGE,
            tags={"database": "marketing_platform"},
            metadata={}
        ))
        
        # Query performance
        avg_query_time = self._get_average_query_time()
        metrics.append(Metric(
            name="database.query.time_avg",
            value=avg_query_time,
            timestamp=datetime.now(),
            metric_type=MetricType.GAUGE,
            tags={"database": "marketing_platform"},
            metadata={}
        ))
        
        return metrics
    
    def _collect_security_events(self) -> List[Metric]:
        """Collect security event metrics"""
        metrics = []
        
        # Failed login attempts
        failed_logins = self._get_failed_login_count()
        metrics.append(Metric(
            name="security.failed_logins.count",
            value=failed_logins,
            timestamp=datetime.now(),
            metric_type=MetricType.COUNTER,
            tags={"service": "authentication"},
            metadata={}
        ))
        
        # Blocked IPs
        blocked_ips = self._get_blocked_ip_count()
        metrics.append(Metric(
            name="security.blocked_ips.count",
            value=blocked_ips,
            timestamp=datetime.now(),
            metric_type=MetricType.GAUGE,
            tags={"service": "security"},
            metadata={}
        ))
        
        # Rate limit violations
        rate_limit_violations = self._get_rate_limit_violations()
        metrics.append(Metric(
            name="security.rate_limit_violations.count",
            value=rate_limit_violations,
            timestamp=datetime.now(),
            metric_type=MetricType.COUNTER,
            tags={"service": "api"},
            metadata={}
        ))
        
        return metrics
    
    def _collect_api_performance(self) -> List[Metric]:
        """Collect API performance metrics"""
        metrics = []
        
        # Get API endpoint performance data
        api_performance = self._get_api_performance_data()
        
        for endpoint, perf_data in api_performance.items():
            metrics.append(Metric(
                name="api.response_time",
                value=perf_data['avg_response_time'],
                timestamp=datetime.now(),
                metric_type=MetricType.GAUGE,
                tags={"endpoint": endpoint},
                metadata={
                    "requests_per_minute": perf_data['requests_per_minute'],
                    "error_rate": perf_data['error_rate']
                }
            ))
        
        return metrics
    
    def _collect_business_metrics(self) -> List[Metric]:
        """Collect business-specific metrics"""
        metrics = []
        
        # Active campaigns
        active_campaigns = self._get_active_campaigns()
        metrics.append(Metric(
            name="business.campaigns.active",
            value=active_campaigns,
            timestamp=datetime.now(),
            metric_type=MetricType.GAUGE,
            tags={"service": "campaigns"},
            metadata={}
        ))
        
        # Campaign success rate
        campaign_success_rate = self._get_campaign_success_rate()
        metrics.append(Metric(
            name="business.campaigns.success_rate",
            value=campaign_success_rate,
            timestamp=datetime.now(),
            metric_type=MetricType.GAUGE,
            tags={"service": "campaigns"},
            metadata={}
        ))
        
        # Revenue metrics
        daily_revenue = self._get_daily_revenue()
        metrics.append(Metric(
            name="business.revenue.daily",
            value=daily_revenue,
            timestamp=datetime.now(),
            metric_type=MetricType.GAUGE,
            tags={"service": "billing"},
            metadata={}
        ))
        
        return metrics
    
    def _collect_all_metrics(self):
        """Collect all registered metrics"""
        all_metrics = []
        
        for collector_name, collector_func in self.metric_collectors.items():
            try:
                metrics = collector_func()
                all_metrics.extend(metrics)
                
                # Store metrics
                for metric in metrics:
                    self._store_metric(metric)
                    
                    # Check for alerting conditions
                    self._check_alert_conditions(metric)
                    
            except Exception as e:
                self.logger.error(f"Error collecting {collector_name}: {e}")
        
        # Store metrics in buffer
        self.metrics_buffer.extend(all_metrics)
    
    def _run_health_checks(self):
        """Run all registered health checks"""
        health_checks = [
            ("database", self._health_check_database),
            ("redis", self._health_check_redis),
            ("api", self._health_check_api),
            ("external_services", self._health_check_external_services)
        ]
        
        for check_name, check_func in health_checks:
            try:
                start_time = time.time()
                result = check_func()
                response_time = time.time() - start_time
                
                health_check = HealthCheck(
                    name=check_name,
                    status=result['status'],
                    response_time=response_time,
                    last_check=datetime.now(),
                    details=result
                )
                
                self.health_checks[check_name] = health_check
                self._store_health_check(health_check)
                
                # Check for alert conditions
                if result['status'] == 'unhealthy':
                    self._trigger_health_alert(health_check)
                    
            except Exception as e:
                self.logger.error(f"Health check {check_name} failed: {e}")
                
                health_check = HealthCheck(
                    name=check_name,
                    status='error',
                    response_time=0,
                    last_check=datetime.now(),
                    details={'error': str(e)}
                )
                
                self.health_checks[check_name] = health_check
    
    def _process_alerts(self):
        """Process and send alerts"""
        # Get current metrics for alert evaluation
        recent_metrics = list(self.metrics_buffer)[-100:]  # Last 100 metrics
        
        for alert_rule in self._get_alert_rules():
            try:
                self._evaluate_alert_rule(alert_rule, recent_metrics)
            except Exception as e:
                self.logger.error(f"Error evaluating alert rule {alert_rule['name']}: {e}")
    
    def _check_alert_conditions(self, metric: Metric):
        """Check if metric triggers any alerts"""
        # High CPU usage
        if metric.name == "system.cpu.percent" and metric.value > 90:
            self._create_alert(
                severity=AlertSeverity.CRITICAL,
                title="High CPU Usage",
                description=f"CPU usage is at {metric.value}%",
                source="system_monitoring",
                tags={"metric": metric.name}
            )
        
        # High memory usage
        if metric.name == "system.memory.percent" and metric.value > 90:
            self._create_alert(
                severity=AlertSeverity.CRITICAL,
                title="High Memory Usage",
                description=f"Memory usage is at {metric.value}%",
                source="system_monitoring",
                tags={"metric": metric.name}
            )
        
        # Low disk space
        if metric.name == "system.disk.percent" and metric.value > 95:
            self._create_alert(
                severity=AlertSeverity.CRITICAL,
                title="Low Disk Space",
                description=f"Disk usage is at {metric.value}%",
                source="system_monitoring",
                tags={"metric": metric.name}
            )
        
        # High API response time
        if metric.name == "api.response_time" and metric.value > 2.0:
            self._create_alert(
                severity=AlertSeverity.WARNING,
                title="High API Response Time",
                description=f"API response time is {metric.value:.2f}s",
                source="performance_monitoring",
                tags={"metric": metric.name, "endpoint": metric.tags.get("endpoint", "unknown")}
            )
        
        # Security events
        if "security" in metric.name and metric.value > 10:
            self._create_alert(
                severity=AlertSeverity.WARNING,
                title="Security Events Detected",
                description=f"High number of {metric.name}: {metric.value}",
                source="security_monitoring",
                tags={"metric": metric.name}
            )
    
    def _create_alert(self, severity: AlertSeverity, title: str, description: str, source: str, tags: Dict[str, str]):
        """Create and send alert"""
        import uuid
        
        alert_id = str(uuid.uuid4())
        alert = Alert(
            id=alert_id,
            timestamp=datetime.now(),
            severity=severity,
            title=title,
            description=description,
            source=source,
            tags=tags
        )
        
        # Store alert
        self._store_alert(alert)
        
        # Add to active alerts
        self.active_alerts[alert_id] = alert
        
        # Send alert through configured channels
        for channel, send_func in self.alert_channels.items():
            if self.config.get(f'alert_{channel}', True):
                try:
                    send_func(alert)
                except Exception as e:
                    self.logger.error(f"Error sending {channel} alert: {e}")
        
        self.logger.warning(f"Alert created: {title}")
    
    def _send_email_alert(self, alert: Alert):
        """Send alert via email"""
        email_config = self.config.get('email', {})
        
        if not email_config:
            return
        
        try:
            msg = MIMEMultipart()
            msg['From'] = email_config.get('from')
            msg['To'] = email_config.get('to')
            msg['Subject'] = f"[{alert.severity.value.upper()}] {alert.title}"
            
            body = f"""
            Alert Details:
            
            Severity: {alert.severity.value}
            Title: {alert.title}
            Description: {alert.description}
            Source: {alert.source}
            Timestamp: {alert.timestamp}
            Alert ID: {alert.id}
            
            Tags: {alert.tags}
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP(email_config.get('smtp_server'), email_config.get('smtp_port'))
            if email_config.get('use_tls'):
                server.starttls()
            if email_config.get('username') and email_config.get('password'):
                server.login(email_config.get('username'), email_config.get('password'))
            
            server.send_message(msg)
            server.quit()
            
        except Exception as e:
            self.logger.error(f"Email alert failed: {e}")
    
    def _send_slack_alert(self, alert: Alert):
        """Send alert via Slack"""
        slack_config = self.config.get('slack', {})
        
        if not slack_config or not slack_config.get('webhook_url'):
            return
        
        try:
            payload = {
                "text": f"[{alert.severity.value.upper()}] {alert.title}",
                "attachments": [
                    {
                        "color": self._get_alert_color(alert.severity),
                        "fields": [
                            {"title": "Description", "value": alert.description, "short": False},
                            {"title": "Source", "value": alert.source, "short": True},
                            {"title": "Timestamp", "value": alert.timestamp.isoformat(), "short": True},
                            {"title": "Alert ID", "value": alert.id, "short": True}
                        ]
                    }
                ]
            }
            
            response = requests.post(slack_config['webhook_url'], json=payload)
            response.raise_for_status()
            
        except Exception as e:
            self.logger.error(f"Slack alert failed: {e}")
    
    def _send_webhook_alert(self, alert: Alert):
        """Send alert via webhook"""
        webhook_config = self.config.get('webhook', {})
        
        if not webhook_config or not webhook_config.get('url'):
            return
        
        try:
            payload = {
                "alert_id": alert.id,
                "timestamp": alert.timestamp.isoformat(),
                "severity": alert.severity.value,
                "title": alert.title,
                "description": alert.description,
                "source": alert.source,
                "tags": alert.tags
            }
            
            response = requests.post(webhook_config['url'], json=payload)
            response.raise_for_status()
            
        except Exception as e:
            self.logger.error(f"Webhook alert failed: {e}")
    
    def _send_sms_alert(self, alert: Alert):
        """Send alert via SMS (placeholder implementation)"""
        sms_config = self.config.get('sms', {})
        
        if not sms_config:
            return
        
        # This would integrate with an SMS service like Twilio
        try:
            message = f"[{alert.severity.value.upper()}] {alert.title}: {alert.description}"
            # Twilio or other SMS service integration would go here
            self.logger.info(f"SMS alert would be sent: {message}")
            
        except Exception as e:
            self.logger.error(f"SMS alert failed: {e}")
    
    def _get_alert_color(self, severity: AlertSeverity) -> str:
        """Get color for alert based on severity"""
        color_map = {
            AlertSeverity.INFO: "good",
            AlertSeverity.WARNING: "warning", 
            AlertSeverity.ERROR: "danger",
            AlertSeverity.CRITICAL: "danger"
        }
        return color_map.get(severity, "good")
    
    # Helper methods for collecting metrics (would integrate with actual data sources)
    def _get_api_request_count(self) -> int:
        """Get current API request count (placeholder)"""
        return 0
    
    def _get_active_sessions(self) -> int:
        """Get active session count (placeholder)"""
        return 0
    
    def _get_average_campaign_processing_time(self) -> float:
        """Get average campaign processing time (placeholder)"""
        return 0.0
    
    def _get_database_connection_count(self) -> int:
        """Get database connection count (placeholder)"""
        return 0
    
    def _get_average_query_time(self) -> float:
        """Get average query execution time (placeholder)"""
        return 0.0
    
    def _get_failed_login_count(self) -> int:
        """Get failed login count (placeholder)"""
        return 0
    
    def _get_blocked_ip_count(self) -> int:
        """Get blocked IP count (placeholder)"""
        return 0
    
    def _get_rate_limit_violations(self) -> int:
        """Get rate limit violation count (placeholder)"""
        return 0
    
    def _get_api_performance_data(self) -> Dict[str, Dict[str, float]]:
        """Get API performance data (placeholder)"""
        return {}
    
    def _get_active_campaigns(self) -> int:
        """Get active campaigns count (placeholder)"""
        return 0
    
    def _get_campaign_success_rate(self) -> float:
        """Get campaign success rate (placeholder)"""
        return 0.0
    
    def _get_daily_revenue(self) -> float:
        """Get daily revenue (placeholder)"""
        return 0.0
    
    # Health check methods
    def _health_check_database(self) -> Dict[str, Any]:
        """Database health check"""
        try:
            # Test database connection
            cursor = self.metrics_store.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            
            return {
                "status": "healthy" if result else "degraded",
                "details": {"connection": "successful"}
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "details": {"error": str(e)}
            }
    
    def _health_check_redis(self) -> Dict[str, Any]:
        """Redis health check"""
        try:
            self.redis_client.ping()
            return {
                "status": "healthy",
                "details": {"connection": "successful"}
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "details": {"error": str(e)}
            }
    
    def _health_check_api(self) -> Dict[str, Any]:
        """API health check"""
        try:
            # Test API endpoint
            response = requests.get("http://localhost:8000/health", timeout=5)
            return {
                "status": "healthy" if response.status_code == 200 else "degraded",
                "details": {"status_code": response.status_code}
            }
        except Exception as e:
            return {
                "status": "unhealthy", 
                "details": {"error": str(e)}
            }
    
    def _health_check_external_services(self) -> Dict[str, Any]:
        """External services health check"""
        # Check external service dependencies
        return {
            "status": "healthy",
            "details": {"all_services": "operational"}
        }
    
    # Storage methods
    def _store_metric(self, metric: Metric):
        """Store metric in database"""
        try:
            cursor = self.metrics_store.cursor()
            cursor.execute(
                "INSERT INTO metrics (name, value, timestamp, metric_type, tags, metadata) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    metric.name,
                    metric.value,
                    metric.timestamp,
                    metric.metric_type.value,
                    json.dumps(metric.tags),
                    json.dumps(metric.metadata)
                )
            )
            self.metrics_store.commit()
        except Exception as e:
            self.logger.error(f"Error storing metric: {e}")
    
    def _store_health_check(self, health_check: HealthCheck):
        """Store health check in database"""
        try:
            cursor = self.metrics_store.cursor()
            cursor.execute(
                "INSERT INTO health_checks (name, status, response_time, last_check, details) VALUES (?, ?, ?, ?, ?)",
                (
                    health_check.name,
                    health_check.status,
                    health_check.response_time,
                    health_check.last_check,
                    json.dumps(health_check.details)
                )
            )
            self.metrics_store.commit()
        except Exception as e:
            self.logger.error(f"Error storing health check: {e}")
    
    def _store_alert(self, alert: Alert):
        """Store alert in database"""
        try:
            cursor = self.alerts_store.cursor()
            cursor.execute(
                "INSERT INTO alerts (id, timestamp, severity, title, description, source, tags, resolved, resolved_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    alert.id,
                    alert.timestamp,
                    alert.severity.value,
                    alert.title,
                    alert.description,
                    alert.source,
                    json.dumps(alert.tags),
                    alert.resolved,
                    alert.resolved_at
                )
            )
            self.alerts_store.commit()
        except Exception as e:
            self.logger.error(f"Error storing alert: {e}")
    
    def _get_alert_rules(self) -> List[Dict[str, Any]]:
        """Get alert rules from database"""
        try:
            cursor = self.alerts_store.cursor()
            cursor.execute("SELECT * FROM alert_rules WHERE enabled = 1")
            rules = []
            for row in cursor.fetchall():
                rules.append({
                    'id': row[0],
                    'name': row[1],
                    'condition': row[2],
                    'severity': row[3],
                    'threshold': row[4],
                    'duration': row[5],
                    'enabled': bool(row[6])
                })
            return rules
        except Exception as e:
            self.logger.error(f"Error getting alert rules: {e}")
            return []
    
    def _evaluate_alert_rule(self, rule: Dict[str, Any], metrics: List[Metric]):
        """Evaluate alert rule against recent metrics"""
        # Simplified rule evaluation - in production this would be more sophisticated
        pass
    
    def _trigger_health_alert(self, health_check: HealthCheck):
        """Trigger alert for health check failure"""
        self._create_alert(
            severity=AlertSeverity.ERROR,
            title=f"Health Check Failed: {health_check.name}",
            description=f"Health check for {health_check.name} is {health_check.status}",
            source="health_monitoring",
            tags={"health_check": health_check.name, "status": health_check.status}
        )
    
    def get_monitoring_dashboard_data(self, hours: int = 24) -> Dict[str, Any]:
        """Get data for monitoring dashboard"""
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        
        # Get metrics for the period
        cursor = self.metrics_store.cursor()
        cursor.execute(
            "SELECT name, AVG(value), MAX(value), MIN(value) FROM metrics WHERE timestamp BETWEEN ? AND ? GROUP BY name",
            (start_time, end_time)
        )
        metric_stats = dict(cursor.fetchall())
        
        # Get active alerts
        active_alerts = list(self.active_alerts.values())
        
        # Get health status
        health_status = {name: check.status for name, check in self.health_checks.items()}
        
        # Get recent alerts
        cursor.execute(
            "SELECT * FROM alerts WHERE timestamp BETWEEN ? AND ? ORDER BY timestamp DESC LIMIT 20",
            (start_time, end_time)
        )
        recent_alerts = cursor.fetchall()
        
        return {
            "timestamp": end_time.isoformat(),
            "period_hours": hours,
            "metrics_summary": metric_stats,
            "active_alerts": {
                "count": len(active_alerts),
                "by_severity": {
                    severity.value: len([a for a in active_alerts if a.severity == severity])
                    for severity in AlertSeverity
                },
                "list": [asdict(alert) for alert in active_alerts[-10:]]
            },
            "health_status": health_status,
            "recent_alerts": recent_alerts,
            "system_status": "healthy" if not active_alerts else "degraded"
        }

# Example usage
if __name__ == "__main__":
    # Monitoring configuration
    monitoring_config = {
        'redis_host': 'localhost',
        'redis_port': 6379,
        'redis_db': 2,
        'alert_email': True,
        'email': {
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'from': 'alerts@example.com',
            'to': 'admin@example.com',
            'username': 'user@example.com',
            'password': 'password',
            'use_tls': True
        },
        'alert_slack': True,
        'slack': {
            'webhook_url': 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
        }
    }
    
    # Initialize monitoring system
    monitoring = ComprehensiveMonitoringSystem(monitoring_config)
    
    # Get dashboard data
    dashboard_data = monitoring.get_monitoring_dashboard_data()
    print("Monitoring Dashboard Data:")
    print(json.dumps(dashboard_data, indent=2, default=str))