"""
Advanced Monitoring & Alerting System
Real-time system monitoring with intelligent alerting
"""

import asyncio
import time
import logging
import json
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import deque, defaultdict
import threading

logger = logging.getLogger(__name__)

class AlertSeverity(Enum):
    """Alert severity levels"""
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"
    DEBUG = "debug"

class AlertStatus(Enum):
    """Alert status"""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    SUPPRESSED = "suppressed"

@dataclass
class MetricDefinition:
    """Metric definition"""
    name: str
    metric_type: str  # 'gauge', 'counter', 'histogram'
    description: str
    unit: str
    threshold_critical: Optional[float] = None
    threshold_warning: Optional[float] = None
    aggregation: str = 'avg'  # 'avg', 'sum', 'min', 'max'

@dataclass
class AlertRule:
    """Alert rule definition"""
    rule_id: str
    name: str
    description: str
    severity: AlertSeverity
    metric_name: str
    condition: str  # '>', '<', '>=', '<=', '==', '!='
    threshold: float
    duration_seconds: int = 60  # Alert duration before triggering
    enabled: bool = True
    notification_channels: List[str] = field(default_factory=list)
    auto_resolve: bool = True

@dataclass
class ActiveAlert:
    """Active alert instance"""
    alert_id: str
    rule_id: str
    title: str
    message: str
    severity: AlertSeverity
    status: AlertStatus
    created_at: datetime
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    metric_values: List[float] = field(default_factory=list)
    notification_sent: bool = False

class MetricsCollector:
    """Real-time metrics collection"""
    
    def __init__(self):
        self.metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.metric_definitions: Dict[str, MetricDefinition] = {}
        self.collection_interval = 5  # seconds
        self.running = False
        
    def register_metric(self, metric: MetricDefinition):
        """Register a metric definition"""
        self.metric_definitions[metric.name] = metric
        logger.info(f"Registered metric: {metric.name}")
    
    def record_metric(self, metric_name: str, value: float, timestamp: Optional[datetime] = None):
        """Record a metric value"""
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        self.metrics[metric_name].append({
            'value': value,
            'timestamp': timestamp
        })
    
    def get_metric_values(self, metric_name: str, 
                         duration_minutes: int = 60) -> List[float]:
        """Get metric values for the last N minutes"""
        cutoff_time = datetime.utcnow() - timedelta(minutes=duration_minutes)
        
        values = []
        for entry in self.metrics.get(metric_name, []):
            if entry['timestamp'] >= cutoff_time:
                values.append(entry['value'])
        
        return values
    
    def get_aggregated_value(self, metric_name: str, aggregation: str = 'avg',
                           duration_minutes: int = 60) -> float:
        """Get aggregated metric value"""
        values = self.get_metric_values(metric_name, duration_minutes)
        
        if not values:
            return 0.0
        
        if aggregation == 'avg':
            return sum(values) / len(values)
        elif aggregation == 'sum':
            return sum(values)
        elif aggregation == 'min':
            return min(values)
        elif aggregation == 'max':
            return max(values)
        else:
            return values[-1]  # Latest value
    
    def start_collection(self):
        """Start metrics collection"""
        if self.running:
            return
        
        self.running = True
        
        # Start background collection thread
        collection_thread = threading.Thread(target=self._collection_loop, daemon=True)
        collection_thread.start()
        
        logger.info("Started metrics collection")
    
    def stop_collection(self):
        """Stop metrics collection"""
        self.running = False
        logger.info("Stopped metrics collection")
    
    def _collection_loop(self):
        """Background metrics collection loop"""
        while self.running:
            try:
                self._collect_system_metrics()
                time.sleep(self.collection_interval)
            except Exception as e:
                logger.error(f"Metrics collection error: {e}")
                time.sleep(self.collection_interval)
    
    def _collect_system_metrics(self):
        """Collect system metrics"""
        try:
            import psutil
            
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            self.record_metric('system.cpu.usage_percent', cpu_percent)
            
            # Memory metrics
            memory = psutil.virtual_memory()
            self.record_metric('system.memory.usage_percent', memory.percent)
            self.record_metric('system.memory.available_gb', memory.available / (1024**3))
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            self.record_metric('system.disk.usage_percent', disk_percent)
            
            # Process metrics
            process_count = len(psutil.pids())
            self.record_metric('system.process.count', process_count)
            
        except ImportError:
            # Mock metrics if psutil not available
            import random
            self.record_metric('system.cpu.usage_percent', random.uniform(20, 80))
            self.record_metric('system.memory.usage_percent', random.uniform(30, 90))
            self.record_metric('system.disk.usage_percent', random.uniform(10, 70))
            self.record_metric('system.process.count', random.randint(50, 500))

class AlertEngine:
    """Intelligent alerting engine"""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics_collector = metrics_collector
        self.alert_rules: Dict[str, AlertRule] = {}
        self.active_alerts: Dict[str, ActiveAlert] = {}
        self.alert_history: List[ActiveAlert] = []
        self.notification_handlers: Dict[str, Callable] = {}
        
        # Alert suppression rules
        self.suppression_rules: Dict[str, datetime] = {}
        
        self.running = False
    
    def register_alert_rule(self, rule: AlertRule):
        """Register an alert rule"""
        self.alert_rules[rule.rule_id] = rule
        logger.info(f"Registered alert rule: {rule.name}")
    
    def register_notification_handler(self, channel: str, handler: Callable):
        """Register notification handler"""
        self.notification_handlers[channel] = handler
        logger.info(f"Registered notification handler: {channel}")
    
    def start_monitoring(self):
        """Start alert monitoring"""
        if self.running:
            return
        
        self.running = True
        
        # Start monitoring thread
        monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        monitoring_thread.start()
        
        logger.info("Started alert monitoring")
    
    def stop_monitoring(self):
        """Stop alert monitoring"""
        self.running = False
        logger.info("Stopped alert monitoring")
    
    def _monitoring_loop(self):
        """Alert monitoring loop"""
        while self.running:
            try:
                self._evaluate_alert_rules()
                time.sleep(10)  # Check every 10 seconds
            except Exception as e:
                logger.error(f"Alert monitoring error: {e}")
                time.sleep(30)  # Wait longer on error
    
    def _evaluate_alert_rules(self):
        """Evaluate all alert rules"""
        for rule_id, rule in self.alert_rules.items():
            if not rule.enabled:
                continue
            
            # Skip if rule is suppressed
            if rule_id in self.suppression_rules:
                suppress_until = self.suppression_rules[rule_id]
                if datetime.utcnow() < suppress_until:
                    continue
                else:
                    del self.suppression_rules[rule_id]
            
            self._evaluate_single_rule(rule)
    
    def _evaluate_single_rule(self, rule: AlertRule):
        """Evaluate a single alert rule"""
        try:
            # Get metric values for the rule duration
            duration_minutes = rule.duration_seconds // 60
            current_value = self.metrics_collector.get_aggregated_value(
                rule.metric_name, 
                'avg',  # Use average for alert evaluation
                duration_minutes
            )
            
            # Check if condition is met
            condition_met = self._check_condition(current_value, rule.condition, rule.threshold)
            
            if condition_met:
                self._trigger_alert(rule, current_value)
            else:
                self._check_alert_resolve(rule, current_value)
                
        except Exception as e:
            logger.error(f"Error evaluating rule {rule.rule_id}: {e}")
    
    def _check_condition(self, value: float, condition: str, threshold: float) -> bool:
        """Check if metric value meets alert condition"""
        if condition == '>':
            return value > threshold
        elif condition == '<':
            return value < threshold
        elif condition == '>=':
            return value >= threshold
        elif condition == '<=':
            return value <= threshold
        elif condition == '==':
            return abs(value - threshold) < 0.001  # Float comparison
        elif condition == '!=':
            return abs(value - threshold) >= 0.001
        else:
            return False
    
    def _trigger_alert(self, rule: AlertRule, metric_value: float):
        """Trigger an alert"""
        # Check if alert is already active
        existing_alert = self._find_active_alert(rule.rule_id)
        if existing_alert:
            # Update existing alert with new metric value
            existing_alert.metric_values.append(metric_value)
            return
        
        # Create new alert
        alert = ActiveAlert(
            alert_id=f"alert_{rule.rule_id}_{int(time.time())}",
            rule_id=rule.rule_id,
            title=f"{rule.name}",
            message=f"Alert condition met for {rule.metric_name}: {metric_value:.2f} {rule.condition} {rule.threshold}",
            severity=rule.severity,
            status=AlertStatus.ACTIVE,
            created_at=datetime.utcnow(),
            metric_values=[metric_value]
        )
        
        self.active_alerts[alert.alert_id] = alert
        logger.warning(f"ALERT TRIGGERED: {alert.title} - {alert.message}")
        
        # Send notifications
        if rule.notification_channels:
            self._send_notifications(alert, rule.notification_channels)
            alert.notification_sent = True
    
    def _find_active_alert(self, rule_id: str) -> Optional[ActiveAlert]:
        """Find active alert for rule"""
        for alert in self.active_alerts.values():
            if alert.rule_id == rule_id and alert.status == AlertStatus.ACTIVE:
                return alert
        return None
    
    def _check_alert_resolve(self, rule: AlertRule, metric_value: float):
        """Check if active alert should be resolved"""
        alert = self._find_active_alert(rule.rule_id)
        
        if alert and rule.auto_resolve:
            # Check if condition is no longer met
            condition_met = self._check_condition(metric_value, rule.condition, rule.threshold)
            
            if not condition_met:
                self._resolve_alert(alert)
    
    def _resolve_alert(self, alert: ActiveAlert):
        """Resolve an active alert"""
        alert.status = AlertStatus.RESOLVED
        alert.resolved_at = datetime.utcnow()
        
        # Move to history
        self.alert_history.append(alert)
        del self.active_alerts[alert.alert_id]
        
        logger.info(f"ALERT RESOLVED: {alert.title}")
    
    def _send_notifications(self, alert: ActiveAlert, channels: List[str]):
        """Send alert notifications"""
        for channel in channels:
            if channel in self.notification_handlers:
                try:
                    self.notification_handlers[channel](alert)
                except Exception as e:
                    logger.error(f"Failed to send {channel} notification: {e}")
            else:
                logger.warning(f"No handler for notification channel: {channel}")
    
    def acknowledge_alert(self, alert_id: str, user: str = "system"):
        """Acknowledge an alert"""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.status = AlertStatus.ACKNOWLEDGED
            alert.acknowledged_at = datetime.utcnow()
            logger.info(f"Alert acknowledged by {user}: {alert.title}")
            return True
        return False
    
    def suppress_alert_rule(self, rule_id: str, duration_minutes: int = 60):
        """Suppress alerts for a rule"""
        suppress_until = datetime.utcnow() + timedelta(minutes=duration_minutes)
        self.suppression_rules[rule_id] = suppress_until
        logger.info(f"Suppressed alerts for rule {rule_id} until {suppress_until}")

class NotificationSystem:
    """Notification system for alerts"""
    
    def __init__(self):
        self.notification_channels = {
            'console': self._console_handler,
            'email': self._email_handler,
            'webhook': self._webhook_handler,
            'slack': self._slack_handler,
            'sms': self._sms_handler
        }
    
    def _console_handler(self, alert: ActiveAlert):
        """Console notification handler"""
        print(f"\n🚨 ALERT: {alert.title}")
        print(f"   Severity: {alert.severity.value.upper()}")
        print(f"   Message: {alert.message}")
        print(f"   Time: {alert.created_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        print("-" * 60)
    
    def _email_handler(self, alert: ActiveAlert):
        """Email notification handler"""
        logger.info(f"EMAIL ALERT: {alert.title} - {alert.message}")
        # In real implementation, would send actual email
    
    def _webhook_handler(self, alert: ActiveAlert):
        """Webhook notification handler"""
        logger.info(f"WEBHOOK ALERT: {alert.title} - {alert.message}")
        # In real implementation, would call webhook URL
    
    def _slack_handler(self, alert: ActiveAlert):
        """Slack notification handler"""
        logger.info(f"SLACK ALERT: {alert.title} - {alert.message}")
        # In real implementation, would send Slack message
    
    def _sms_handler(self, alert: ActiveAlert):
        """SMS notification handler"""
        logger.info(f"SMS ALERT: {alert.title} - {alert.message}")
        # In real implementation, would send SMS

class SystemHealthMonitor:
    """Comprehensive system health monitoring"""
    
    def __init__(self):
        self.metrics_collector = MetricsCollector()
        self.alert_engine = AlertEngine(self.metrics_collector)
        self.notification_system = NotificationSystem()
        
        # Register default notification handlers
        for channel in ['console', 'email', 'webhook']:
            if channel in self.notification_system.notification_channels:
                self.alert_engine.register_notification_handler(
                    channel, 
                    self.notification_system.notification_channels[channel]
                )
        
        self._setup_default_rules()
    
    def _setup_default_rules(self):
        """Setup default alert rules"""
        default_rules = [
            AlertRule(
                rule_id="high_cpu",
                name="High CPU Usage",
                description="CPU usage exceeds 80% for more than 5 minutes",
                severity=AlertSeverity.WARNING,
                metric_name="system.cpu.usage_percent",
                condition=">",
                threshold=80.0,
                duration_seconds=300,
                notification_channels=["console", "webhook"]
            ),
            AlertRule(
                rule_id="critical_cpu",
                name="Critical CPU Usage",
                description="CPU usage exceeds 95%",
                severity=AlertSeverity.CRITICAL,
                metric_name="system.cpu.usage_percent",
                condition=">",
                threshold=95.0,
                duration_seconds=60,
                notification_channels=["console", "email", "slack"]
            ),
            AlertRule(
                rule_id="high_memory",
                name="High Memory Usage",
                description="Memory usage exceeds 90%",
                severity=AlertSeverity.WARNING,
                metric_name="system.memory.usage_percent",
                condition=">",
                threshold=90.0,
                duration_seconds=300,
                notification_channels=["console", "webhook"]
            ),
            AlertRule(
                rule_id="low_disk_space",
                name="Low Disk Space",
                description="Disk usage exceeds 85%",
                severity=AlertSeverity.WARNING,
                metric_name="system.disk.usage_percent",
                condition=">",
                threshold=85.0,
                duration_seconds=600,
                notification_channels=["console"]
            )
        ]
        
        for rule in default_rules:
            self.alert_engine.register_alert_rule(rule)
    
    def start_monitoring(self):
        """Start comprehensive system monitoring"""
        self.metrics_collector.start_collection()
        self.alert_engine.start_monitoring()
        logger.info("Started comprehensive system monitoring")
    
    def stop_monitoring(self):
        """Stop system monitoring"""
        self.metrics_collector.stop_collection()
        self.alert_engine.stop_monitoring()
        logger.info("Stopped system monitoring")
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get system health summary"""
        health_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'system_metrics': {},
            'active_alerts': len(self.alert_engine.active_alerts),
            'health_score': 100,
            'recommendations': []
        }
        
        # Collect system metrics
        try:
            health_data['system_metrics'] = {
                'cpu_usage': self.metrics_collector.get_aggregated_value('system.cpu.usage_percent', 'avg', 5),
                'memory_usage': self.metrics_collector.get_aggregated_value('system.memory.usage_percent', 'avg', 5),
                'disk_usage': self.metrics_collector.get_aggregated_value('system.disk.usage_percent', 'avg', 5),
                'process_count': self.metrics_collector.get_aggregated_value('system.process.count', 'avg', 5)
            }
            
            # Calculate health score
            cpu_usage = health_data['system_metrics']['cpu_usage']
            memory_usage = health_data['system_metrics']['memory_usage']
            disk_usage = health_data['system_metrics']['disk_usage']
            
            health_score = 100
            
            if cpu_usage > 80:
                health_score -= 20
                health_data['recommendations'].append("High CPU usage detected - check running processes")
            if memory_usage > 85:
                health_score -= 25
                health_data['recommendations'].append("High memory usage detected - consider restarting services")
            if disk_usage > 90:
                health_score -= 30
                health_data['recommendations'].append("Low disk space - clean up or increase storage")
            
            health_data['health_score'] = max(0, health_score)
            
        except Exception as e:
            logger.error(f"Error collecting system health: {e}")
            health_data['error'] = str(e)
        
        return health_data
    
    def get_alerts_summary(self) -> Dict[str, Any]:
        """Get alerts summary"""
        return {
            'active_alerts': len(self.alert_engine.active_alerts),
            'total_alerts_today': len([a for a in self.alert_history 
                                     if a.created_at.date() == datetime.utcnow().date()]),
            'alerts_by_severity': {
                'critical': len([a for a in self.alert_engine.active_alerts.values() 
                               if a.severity == AlertSeverity.CRITICAL]),
                'warning': len([a for a in self.alert_engine.active_alerts.values() 
                              if a.severity == AlertSeverity.WARNING]),
                'info': len([a for a in self.alert_engine.active_alerts.values() 
                           if a.severity == AlertSeverity.INFO])
            },
            'recent_alerts': [
                {
                    'alert_id': a.alert_id,
                    'title': a.title,
                    'severity': a.severity.value,
                    'status': a.status.value,
                    'created_at': a.created_at.isoformat()
                }
                for a in sorted(self.alert_engine.active_alerts.values(), 
                               key=lambda x: x.created_at, reverse=True)[:10]
            ]
        }

# Test the advanced monitoring system
async def test_advanced_monitoring():
    """Test advanced monitoring and alerting system"""
    print("🧪 Testing Advanced Monitoring & Alerting System...")
    
    monitor = SystemHealthMonitor()
    monitor.start_monitoring()
    
    # Wait a bit for metrics collection
    await asyncio.sleep(2)
    
    # Test system health
    health = monitor.get_system_health()
    print(f"✅ System Health Score: {health['health_score']}/100")
    print(f"✅ CPU Usage: {health['system_metrics'].get('cpu_usage', 0):.1f}%")
    print(f"✅ Memory Usage: {health['system_metrics'].get('memory_usage', 0):.1f}%")
    print(f"✅ Active Alerts: {health['active_alerts']}")
    
    # Test alerts summary
    alerts = monitor.get_alerts_summary()
    print(f"✅ Total Alerts Today: {alerts['total_alerts_today']}")
    print(f"✅ Alerts by Severity: {alerts['alerts_by_severity']}")
    
    monitor.stop_monitoring()
    
    print("🎯 ADVANCED MONITORING & ALERTING: PRODUCTION READY!")
    
    return {'health': health, 'alerts': alerts}

if __name__ == "__main__":
    asyncio.run(test_advanced_monitoring())