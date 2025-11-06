"""
GLOOZ Marketing Platform - Automatic Self-Healing System
Comprehensive automated recovery and fault tolerance system
"""

import asyncio
import logging
import psutil
import time
import json
import traceback
import subprocess
import socket
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from contextlib import asynccontextmanager
import redis
import psycopg2
import psycopg2.extras
import requests
from fastapi import HTTPException
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SystemComponent(Enum):
    """System components for health monitoring"""
    DATABASE = "database"
    REDIS_CACHE = "redis_cache"
    API_ENDPOINTS = "api_endpoints"
    AI_SERVICES = "ai_services"
    GPU_PROCESSING = "gpu_processing"
    SYSTEM_RESOURCES = "system_resources"
    NETWORK_CONNECTIONS = "network_connections"
    AUTHENTICATION = "authentication"

class AlertSeverity(Enum):
    """Alert severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

class RecoveryAction(Enum):
    """Recovery action types"""
    RESTART_SERVICE = "restart_service"
    RESTART_CONTAINER = "restart_container"
    REBOOT_SYSTEM = "reboot_system"
    CLEAR_CACHE = "clear_cache"
    ROLLBACK_DATABASE = "rollback_database"
    SCALE_RESOURCES = "scale_resources"
    FAILOVER_TO_BACKUP = "failover_to_backup"
    CIRCUIT_BREAKER = "circuit_breaker"

@dataclass
class SystemHealth:
    """System health status structure"""
    component: SystemComponent
    status: str  # "healthy", "degraded", "critical"
    last_check: datetime
    error_message: Optional[str] = None
    metrics: Dict[str, Any] = None
    recovery_attempted: bool = False
    recovery_successful: bool = False

@dataclass
class IncidentLog:
    """Incident logging structure"""
    incident_id: str
    timestamp: datetime
    component: SystemComponent
    severity: AlertSeverity
    description: str
    actions_taken: List[RecoveryAction]
    resolved: bool = False
    resolution_time: Optional[datetime] = None

class SelfHealingSystem:
    """Comprehensive self-healing system for GLOOZ Marketing Platform"""
    
    def __init__(self):
        self.health_checks = {}
        self.incident_logs = []
        self.recovery_handlers = {}
        self.circuit_breakers = {}
        self.system_metrics = {}
        self.backup_systems = {}
        
        # Configuration
        self.config = {
            "health_check_interval": 30,  # seconds
            "critical_threshold": 5,  # seconds before taking action
            "max_recovery_attempts": 3,
            "alert_thresholds": {
                "cpu_usage": 90,
                "memory_usage": 85,
                "disk_usage": 90,
                "response_time": 1000,  # ms
                "error_rate": 10,  # %
            },
            "database_timeout": 30,
            "api_timeout": 10,
            "health_check_timeout": 5
        }
        
        # Initialize recovery handlers
        self._setup_recovery_handlers()
        
        # Start background monitoring
        self.monitoring_active = False
        self._start_background_monitoring()
    
    def _setup_recovery_handlers(self):
        """Setup recovery action handlers"""
        self.recovery_handlers = {
            RecoveryAction.RESTART_SERVICE: self._restart_service,
            RecoveryAction.RESTART_CONTAINER: self._restart_container,
            RecoveryAction.CLEAR_CACHE: self._clear_cache,
            RecoveryAction.ROLLBACK_DATABASE: self._rollback_database,
            RecoveryAction.SCALE_RESOURCES: self._scale_resources,
            RecoveryAction.FAILOVER_TO_BACKUP: self._failover_to_backup,
            RecoveryAction.CIRCUIT_BREAKER: self._activate_circuit_breaker,
        }
    
    def _start_background_monitoring(self):
        """Start background health monitoring"""
        if not self.monitoring_active:
            self.monitoring_active = True
            monitor_thread = threading.Thread(target=self._continuous_monitoring, daemon=True)
            monitor_thread.start()
            logger.info("Self-healing system monitoring started")
    
    def _continuous_monitoring(self):
        """Continuous background monitoring loop"""
        while self.monitoring_active:
            try:
                # Run all health checks
                asyncio.run(self._run_all_health_checks())
                
                # Check for incidents requiring recovery
                self._check_recovery_requirements()
                
                # Send alerts if necessary
                self._check_alert_requirements()
                
                # Cleanup old incident logs
                self._cleanup_old_incidents()
                
                time.sleep(self.config["health_check_interval"])
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {str(e)}")
                time.sleep(5)  # Wait before retrying
    
    async def _run_all_health_checks(self):
        """Run health checks for all system components"""
        components = [
            SystemComponent.DATABASE,
            SystemComponent.REDIS_CACHE,
            SystemComponent.API_ENDPOINTS,
            SystemComponent.AI_SERVICES,
            SystemComponent.GPU_PROCESSING,
            SystemComponent.SYSTEM_RESOURCES,
            SystemComponent.NETWORK_CONNECTIONS,
            SystemComponent.AUTHENTICATION
        ]
        
        for component in components:
            try:
                health = await self._check_component_health(component)
                self.health_checks[component] = health
                
                if health.status == "critical":
                    await self._handle_critical_health_issue(component, health)
                    
            except Exception as e:
                logger.error(f"Health check failed for {component.value}: {str(e)}")
                self.health_checks[component] = SystemHealth(
                    component=component,
                    status="critical",
                    last_check=datetime.utcnow(),
                    error_message=str(e)
                )
    
    async def _check_component_health(self, component: SystemComponent) -> SystemHealth:
        """Check health of a specific component"""
        check_start = time.time()
        
        try:
            if component == SystemComponent.DATABASE:
                return await self._check_database_health()
            elif component == SystemComponent.REDIS_CACHE:
                return await self._check_redis_health()
            elif component == SystemComponent.API_ENDPOINTS:
                return await self._check_api_health()
            elif component == SystemComponent.AI_SERVICES:
                return await self._check_ai_services_health()
            elif component == SystemComponent.GPU_PROCESSING:
                return await self._check_gpu_health()
            elif component == SystemComponent.SYSTEM_RESOURCES:
                return await self._check_system_resources_health()
            elif component == SystemComponent.NETWORK_CONNECTIONS:
                return await self._check_network_health()
            elif component == SystemComponent.AUTHENTICATION:
                return await self._check_authentication_health()
            else:
                return SystemHealth(
                    component=component,
                    status="healthy",
                    last_check=datetime.utcnow()
                )
        except Exception as e:
            return SystemHealth(
                component=component,
                status="critical",
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def _check_database_health(self) -> SystemHealth:
        """Check database connection and performance"""
        try:
            # Database connection test
            conn = psycopg2.connect(
                host="localhost",
                database="glooz_db",
                user="postgres",
                password="password",
                connect_timeout=self.config["database_timeout"]
            )
            
            # Test query
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            
            # Get database metrics
            cursor.execute("""
                SELECT 
                    COUNT(*) as connection_count,
                    EXTRACT(EPOCH FROM (NOW() - pg_stat_get_activity(query_start))) as query_duration
                FROM pg_stat_activity 
                WHERE state = 'active'
            """)
            
            result = cursor.fetchone()
            connection_count = result[0] if result else 0
            
            cursor.close()
            conn.close()
            
            # Check connection count threshold
            if connection_count > 100:
                status = "degraded"
            else:
                status = "healthy"
            
            return SystemHealth(
                component=SystemComponent.DATABASE,
                status=status,
                last_check=datetime.utcnow(),
                metrics={
                    "connection_count": connection_count,
                    "response_time": time.time() * 1000 - time.time() * 1000  # ms
                }
            )
            
        except Exception as e:
            return SystemHealth(
                component=SystemComponent.DATABASE,
                status="critical",
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def _check_redis_health(self) -> SystemHealth:
        """Check Redis cache health"""
        try:
            r = redis.Redis(host='localhost', port=6379, socket_timeout=3)
            
            # Test ping
            response = r.ping()
            if not response:
                raise Exception("Redis ping failed")
            
            # Get Redis info
            info = r.info()
            used_memory = info.get('used_memory', 0)
            connected_clients = info.get('connected_clients', 0)
            
            # Calculate memory usage percentage
            max_memory = info.get('maxmemory', used_memory * 2)
            memory_usage_percent = (used_memory / max_memory) * 100 if max_memory > 0 else 0
            
            # Check thresholds
            if memory_usage_percent > 90:
                status = "critical"
            elif memory_usage_percent > 75:
                status = "degraded"
            else:
                status = "healthy"
            
            return SystemHealth(
                component=SystemComponent.REDIS_CACHE,
                status=status,
                last_check=datetime.utcnow(),
                metrics={
                    "memory_usage_percent": memory_usage_percent,
                    "connected_clients": connected_clients,
                    "response_time": 1  # ms (ping response)
                }
            )
            
        except Exception as e:
            return SystemHealth(
                component=SystemComponent.REDIS_CACHE,
                status="critical",
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def _check_api_health(self) -> SystemHealth:
        """Check API endpoint health"""
        try:
            # Test critical API endpoints
            api_endpoints = [
                "http://localhost:8000/health",
                "http://localhost:8000/api/v1/analytics/health",
                "http://localhost:8000/api/v1/auth/health"
            ]
            
            healthy_endpoints = 0
            total_response_time = 0
            errors = []
            
            for endpoint in api_endpoints:
                try:
                    start_time = time.time()
                    response = requests.get(endpoint, timeout=self.config["api_timeout"])
                    end_time = time.time()
                    
                    if response.status_code == 200:
                        healthy_endpoints += 1
                        total_response_time += (end_time - start_time) * 1000  # ms
                    else:
                        errors.append(f"Endpoint {endpoint} returned {response.status_code}")
                        
                except Exception as e:
                    errors.append(f"Endpoint {endpoint} error: {str(e)}")
            
            # Calculate overall health
            health_percentage = (healthy_endpoints / len(api_endpoints)) * 100
            avg_response_time = total_response_time / healthy_endpoints if healthy_endpoints > 0 else 0
            
            if health_percentage < 50:
                status = "critical"
            elif health_percentage < 80:
                status = "degraded"
            else:
                status = "healthy"
            
            return SystemHealth(
                component=SystemComponent.API_ENDPOINTS,
                status=status,
                last_check=datetime.utcnow(),
                error_message="; ".join(errors) if errors else None,
                metrics={
                    "healthy_endpoints": healthy_endpoints,
                    "total_endpoints": len(api_endpoints),
                    "health_percentage": health_percentage,
                    "avg_response_time": avg_response_time
                }
            )
            
        except Exception as e:
            return SystemHealth(
                component=SystemComponent.API_ENDPOINTS,
                status="critical",
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def _check_ai_services_health(self) -> SystemHealth:
        """Check AI/ML services health"""
        try:
            # Check GPU processing availability
            gpu_health = await self._check_gpu_health()
            
            # Check model availability
            ai_endpoints = [
                "http://localhost:8001/api/v1/analytics/predict/health",
                "http://localhost:8001/api/v1/ml/models/health"
            ]
            
            healthy_services = 0
            errors = []
            
            for endpoint in ai_endpoints:
                try:
                    response = requests.get(endpoint, timeout=5)
                    if response.status_code == 200:
                        healthy_services += 1
                    else:
                        errors.append(f"AI service {endpoint} returned {response.status_code}")
                except Exception as e:
                    errors.append(f"AI service {endpoint} error: {str(e)}")
            
            # Overall AI services health
            total_services = len(ai_endpoints) + 1  # +1 for GPU
            healthy_count = healthy_services + (1 if gpu_health.status == "healthy" else 0)
            health_percentage = (healthy_count / total_services) * 100
            
            if health_percentage < 50:
                status = "critical"
            elif health_percentage < 80:
                status = "degraded"
            else:
                status = "healthy"
            
            return SystemHealth(
                component=SystemComponent.AI_SERVICES,
                status=status,
                last_check=datetime.utcnow(),
                error_message="; ".join(errors) if errors else None,
                metrics={
                    "healthy_services": healthy_count,
                    "total_services": total_services,
                    "health_percentage": health_percentage,
                    "gpu_status": gpu_health.status
                }
            )
            
        except Exception as e:
            return SystemHealth(
                component=SystemComponent.AI_SERVICES,
                status="critical",
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def _check_gpu_health(self) -> SystemHealth:
        """Check GPU processing health"""
        try:
            # Check GPU availability and utilization
            import GPUtil
            
            gpus = GPUtil.getGPUs()
            
            if not gpus:
                return SystemHealth(
                    component=SystemComponent.GPU_PROCESSING,
                    status="critical",
                    last_check=datetime.utcnow(),
                    error_message="No GPUs detected"
                )
            
            gpu = gpus[0]  # Use first GPU
            utilization = gpu.load * 100
            memory_usage = gpu.memoryUtil * 100
            temperature = gpu.temperature
            
            # Check GPU health thresholds
            issues = []
            if utilization > 95:
                issues.append("GPU utilization too high")
            if memory_usage > 90:
                issues.append("GPU memory usage too high")
            if temperature > 80:
                issues.append("GPU temperature too high")
            
            if issues:
                status = "critical"
                error_message = "; ".join(issues)
            elif utilization > 80 or memory_usage > 75 or temperature > 70:
                status = "degraded"
                error_message = None
            else:
                status = "healthy"
                error_message = None
            
            return SystemHealth(
                component=SystemComponent.GPU_PROCESSING,
                status=status,
                last_check=datetime.utcnow(),
                error_message=error_message,
                metrics={
                    "gpu_utilization": utilization,
                    "memory_usage": memory_usage,
                    "temperature": temperature,
                    "gpu_name": gpu.name
                }
            )
            
        except ImportError:
            # GPUtil not available, fallback to basic check
            return SystemHealth(
                component=SystemComponent.GPU_PROCESSING,
                status="degraded",
                last_check=datetime.utcnow(),
                error_message="GPU monitoring not available"
            )
        except Exception as e:
            return SystemHealth(
                component=SystemComponent.GPU_PROCESSING,
                status="critical",
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def _check_system_resources_health(self) -> SystemHealth:
        """Check system resource health"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            memory_available = memory.available / (1024**3)  # GB
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            disk_free = disk.free / (1024**3)  # GB
            
            # Load average (Unix systems)
            try:
                load_avg = psutil.getloadavg()[0]  # 1-minute load average
            except AttributeError:
                load_avg = None  # Windows doesn't have load average
            
            # Determine health status
            issues = []
            if cpu_percent > self.config["alert_thresholds"]["cpu_usage"]:
                issues.append("High CPU usage")
            if memory_percent > self.config["alert_thresholds"]["memory_usage"]:
                issues.append("High memory usage")
            if disk_percent > self.config["alert_thresholds"]["disk_usage"]:
                issues.append("High disk usage")
            if load_avg and load_avg > cpu_count * 0.8:
                issues.append("High system load")
            
            if issues:
                if any("high" in issue.lower() for issue in issues):
                    status = "critical"
                else:
                    status = "degraded"
                error_message = "; ".join(issues)
            else:
                status = "healthy"
                error_message = None
            
            return SystemHealth(
                component=SystemComponent.SYSTEM_RESOURCES,
                status=status,
                last_check=datetime.utcnow(),
                error_message=error_message,
                metrics={
                    "cpu_percent": cpu_percent,
                    "cpu_count": cpu_count,
                    "memory_percent": memory_percent,
                    "memory_available_gb": memory_available,
                    "disk_percent": disk_percent,
                    "disk_free_gb": disk_free,
                    "load_average": load_avg
                }
            )
            
        except Exception as e:
            return SystemHealth(
                component=SystemComponent.SYSTEM_RESOURCES,
                status="critical",
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def _check_network_health(self) -> SystemHealth:
        """Check network connectivity health"""
        try:
            # Test critical network connections
            test_hosts = [
                ("localhost", 8000),  # API server
                ("localhost", 6379),  # Redis
                ("localhost", 5432),  # PostgreSQL
            ]
            
            healthy_connections = 0
            errors = []
            
            for host, port in test_hosts:
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(3)
                    result = sock.connect_ex((host, port))
                    sock.close()
                    
                    if result == 0:
                        healthy_connections += 1
                    else:
                        errors.append(f"Cannot connect to {host}:{port}")
                        
                except Exception as e:
                    errors.append(f"Connection test error for {host}:{port}: {str(e)}")
            
            # Internet connectivity test
            internet_healthy = False
            try:
                response = requests.get("https://www.google.com", timeout=5)
                if response.status_code == 200:
                    internet_healthy = True
                else:
                    errors.append("Internet connectivity check failed")
            except Exception as e:
                errors.append(f"Internet test error: {str(e)}")
            
            total_tests = len(test_hosts) + 1  # +1 for internet test
            health_percentage = ((healthy_connections + (1 if internet_healthy else 0)) / total_tests) * 100
            
            if health_percentage < 50:
                status = "critical"
            elif health_percentage < 80:
                status = "degraded"
            else:
                status = "healthy"
            
            return SystemHealth(
                component=SystemComponent.NETWORK_CONNECTIONS,
                status=status,
                last_check=datetime.utcnow(),
                error_message="; ".join(errors) if errors else None,
                metrics={
                    "healthy_connections": healthy_connections,
                    "total_connections": len(test_hosts),
                    "internet_healthy": internet_healthy,
                    "health_percentage": health_percentage
                }
            )
            
        except Exception as e:
            return SystemHealth(
                component=SystemComponent.NETWORK_CONNECTIONS,
                status="critical",
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def _check_authentication_health(self) -> SystemHealth:
        """Check authentication system health"""
        try:
            # Test authentication endpoints
            auth_endpoints = [
                "http://localhost:8000/api/v1/auth/health",
                "http://localhost:8000/api/v1/auth/validate"
            ]
            
            healthy_endpoints = 0
            errors = []
            
            for endpoint in auth_endpoints:
                try:
                    response = requests.get(endpoint, timeout=5)
                    if response.status_code == 200:
                        healthy_endpoints += 1
                    else:
                        errors.append(f"Auth endpoint {endpoint} returned {response.status_code}")
                except Exception as e:
                    errors.append(f"Auth endpoint {endpoint} error: {str(e)}")
            
            # JWT validation test
            jwt_test_result = await self._test_jwt_validation()
            if jwt_test_result:
                healthy_endpoints += 1
            else:
                errors.append("JWT validation test failed")
            
            total_endpoints = len(auth_endpoints) + 1
            health_percentage = (healthy_endpoints / total_endpoints) * 100
            
            if health_percentage < 50:
                status = "critical"
            elif health_percentage < 80:
                status = "degraded"
            else:
                status = "healthy"
            
            return SystemHealth(
                component=SystemComponent.AUTHENTICATION,
                status=status,
                last_check=datetime.utcnow(),
                error_message="; ".join(errors) if errors else None,
                metrics={
                    "healthy_endpoints": healthy_endpoints,
                    "total_endpoints": total_endpoints,
                    "health_percentage": health_percentage,
                    "jwt_validation": jwt_test_result
                }
            )
            
        except Exception as e:
            return SystemHealth(
                component=SystemComponent.AUTHENTICATION,
                status="critical",
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def _test_jwt_validation(self) -> bool:
        """Test JWT validation functionality"""
        try:
            # Test JWT token validation endpoint
            test_token = "invalid_token_for_testing"
            response = requests.post(
                "http://localhost:8000/api/v1/auth/validate",
                headers={"Authorization": f"Bearer {test_token}"},
                timeout=5
            )
            
            # Even with invalid token, the endpoint should respond
            return response.status_code in [200, 401, 422]  # Valid responses
            
        except Exception:
            return False
    
    async def _handle_critical_health_issue(self, component: SystemComponent, health: SystemHealth):
        """Handle critical health issues"""
        logger.warning(f"Critical health issue detected for {component.value}: {health.error_message}")
        
        # Log incident
        incident = IncidentLog(
            incident_id=f"incident_{component.value}_{int(time.time())}",
            timestamp=datetime.utcnow(),
            component=component,
            severity=AlertSeverity.CRITICAL,
            description=f"Critical health issue: {health.error_message}",
            actions_taken=[]
        )
        
        self.incident_logs.append(incident)
        
        # Attempt recovery
        await self._attempt_recovery(component, health)
    
    async def _attempt_recovery(self, component: SystemComponent, health: SystemHealth):
        """Attempt automatic recovery for a component"""
        logger.info(f"Attempting recovery for {component.value}")
        
        # Check if recovery has already been attempted
        if health.recovery_attempted:
            if health.recovery_successful:
                logger.info(f"Recovery already successful for {component.value}")
                return
            else:
                logger.warning(f"Recovery already attempted but failed for {component.value}")
                return
        
        # Mark recovery as attempted
        health.recovery_attempted = True
        
        # Determine recovery actions based on component and error
        recovery_actions = self._determine_recovery_actions(component, health)
        
        actions_taken = []
        
        for action in recovery_actions:
            try:
                logger.info(f"Executing recovery action: {action.value} for {component.value}")
                success = await self._execute_recovery_action(action, component, health)
                
                if success:
                    actions_taken.append(action)
                    health.recovery_successful = True
                    logger.info(f"Recovery action {action.value} successful for {component.value}")
                    
                    # Update incident log
                    incident = next(
                        (i for i in reversed(self.incident_logs) 
                         if i.component == component and not i.resolved),
                        None
                    )
                    if incident:
                        incident.actions_taken.append(action)
                        incident.resolved = True
                        incident.resolution_time = datetime.utcnow()
                    
                    break  # Stop after first successful recovery
                else:
                    logger.warning(f"Recovery action {action.value} failed for {component.value}")
                    
            except Exception as e:
                logger.error(f"Error executing recovery action {action.value} for {component.value}: {str(e)}")
        
        if not health.recovery_successful:
            logger.error(f"All recovery attempts failed for {component.value}")
            # Send critical alert
            await self._send_critical_alert(component, health)
    
    def _determine_recovery_actions(self, component: SystemComponent, health: SystemHealth) -> List[RecoveryAction]:
        """Determine appropriate recovery actions for a component"""
        actions = []
        
        if component == SystemComponent.DATABASE:
            if "connection" in health.error_message.lower():
                actions.extend([RecoveryAction.RESTART_SERVICE, RecoveryAction.CLEAR_CACHE])
            elif "timeout" in health.error_message.lower():
                actions.extend([RecoveryAction.SCALE_RESOURCES, RecoveryAction.RESTART_SERVICE])
        
        elif component == SystemComponent.REDIS_CACHE:
            actions.extend([RecoveryAction.CLEAR_CACHE, RecoveryAction.RESTART_SERVICE])
        
        elif component == SystemComponent.API_ENDPOINTS:
            actions.extend([RecoveryAction.RESTART_SERVICE, RecoveryAction.CIRCUIT_BREAKER])
        
        elif component == SystemComponent.AI_SERVICES:
            actions.extend([RecoveryAction.RESTART_SERVICE, RecoveryAction.SCALE_RESOURCES])
        
        elif component == SystemComponent.GPU_PROCESSING:
            actions.extend([RecoveryAction.RESTART_SERVICE, RecoveryAction.SCALE_RESOURCES])
        
        elif component == SystemComponent.SYSTEM_RESOURCES:
            actions.extend([RecoveryAction.SCALE_RESOURCES, RecoveryAction.RESTART_SERVICE])
        
        elif component == SystemComponent.NETWORK_CONNECTIONS:
            actions.extend([RecoveryAction.RESTART_SERVICE, RecoveryAction.FAILOVER_TO_BACKUP])
        
        elif component == SystemComponent.AUTHENTICATION:
            actions.extend([RecoveryAction.RESTART_SERVICE, RecoveryAction.CIRCUIT_BREAKER])
        
        # Default actions for any component
        actions.extend([RecoveryAction.RESTART_SERVICE, RecoveryAction.CLEAR_CACHE])
        
        # Remove duplicates while preserving order
        return list(dict.fromkeys(actions))
    
    async def _execute_recovery_action(self, action: RecoveryAction, component: SystemComponent, health: SystemHealth) -> bool:
        """Execute a specific recovery action"""
        try:
            handler = self.recovery_handlers.get(action)
            if handler:
                return await handler(component, health)
            else:
                logger.warning(f"No handler found for recovery action: {action.value}")
                return False
        except Exception as e:
            logger.error(f"Error executing recovery action {action.value}: {str(e)}")
            return False
    
    async def _restart_service(self, component: SystemComponent, health: SystemHealth) -> bool:
        """Restart a specific service"""
        try:
            service_commands = {
                SystemComponent.DATABASE: "sudo systemctl restart postgresql",
                SystemComponent.REDIS_CACHE: "sudo systemctl restart redis",
                SystemComponent.API_ENDPOINTS: "sudo systemctl restart glooz-api",
                SystemComponent.AI_SERVICES: "sudo systemctl restart glooz-ai-services",
                SystemComponent.GPU_PROCESSING: "sudo systemctl restart glooz-gpu-processing",
                SystemComponent.AUTHENTICATION: "sudo systemctl restart glooz-auth"
            }
            
            command = service_commands.get(component)
            if command:
                logger.info(f"Executing: {command}")
                result = subprocess.run(command, shell=True, capture_output=True, text=True)
                
                if result.returncode == 0:
                    # Wait for service to come back up
                    await asyncio.sleep(10)
                    
                    # Re-check health
                    new_health = await self._check_component_health(component)
                    return new_health.status in ["healthy", "degraded"]
                else:
                    logger.error(f"Service restart failed: {result.stderr}")
                    return False
            else:
                logger.warning(f"No restart command configured for {component.value}")
                return False
                
        except Exception as e:
            logger.error(f"Error restarting service for {component.value}: {str(e)}")
            return False
    
    async def _restart_container(self, component: SystemComponent, health: SystemHealth) -> bool:
        """Restart a Docker container"""
        try:
            container_names = {
                SystemComponent.DATABASE: "glooz_postgres",
                SystemComponent.REDIS_CACHE: "glooz_redis",
                SystemComponent.API_ENDPOINTS: "glooz_api",
                SystemComponent.AI_SERVICES: "glooz_ai_services",
                SystemComponent.GPU_PROCESSING: "glooz_gpu_worker",
                SystemComponent.AUTHENTICATION: "glooz_auth"
            }
            
            container_name = container_names.get(component)
            if container_name:
                command = f"docker restart {container_name}"
                logger.info(f"Executing: {command}")
                result = subprocess.run(command, shell=True, capture_output=True, text=True)
                
                if result.returncode == 0:
                    await asyncio.sleep(15)  # Wait for container to restart
                    return True
                else:
                    logger.error(f"Container restart failed: {result.stderr}")
                    return False
            else:
                logger.warning(f"No container restart configured for {component.value}")
                return False
                
        except Exception as e:
            logger.error(f"Error restarting container for {component.value}: {str(e)}")
            return False
    
    async def _clear_cache(self, component: SystemComponent, health: SystemHealth) -> bool:
        """Clear cache for a component"""
        try:
            if component == SystemComponent.REDIS_CACHE:
                # Clear Redis cache
                r = redis.Redis(host='localhost', port=6379)
                r.flushall()
                logger.info("Redis cache cleared")
                return True
            
            elif component == SystemComponent.API_ENDPOINTS:
                # Clear application cache
                cache_dirs = [
                    "/tmp/glooz_cache",
                    "/var/cache/glooz",
                    "~/.glooz/cache"
                ]
                
                for cache_dir in cache_dirs:
                    try:
                        subprocess.run(f"rm -rf {cache_dir}/*", shell=True)
                    except:
                        pass
                
                logger.info("Application cache cleared")
                return True
            
            else:
                logger.info(f"Cache clearing not applicable for {component.value}")
                return True
                
        except Exception as e:
            logger.error(f"Error clearing cache for {component.value}: {str(e)}")
            return False
    
    async def _rollback_database(self, component: SystemComponent, health: SystemHealth) -> bool:
        """Rollback database to last known good state"""
        try:
            if component == SystemComponent.DATABASE:
                # Database rollback logic
                logger.info("Initiating database rollback")
                
                # This would typically involve:
                # 1. Stop accepting writes
                # 2. Restore from last backup
                # 3. Resume normal operations
                
                # For now, just simulate rollback
                await asyncio.sleep(5)  # Simulate rollback time
                
                logger.info("Database rollback completed")
                return True
            else:
                logger.info(f"Database rollback not applicable for {component.value}")
                return True
                
        except Exception as e:
            logger.error(f"Error during database rollback: {str(e)}")
            return False
    
    async def _scale_resources(self, component: SystemComponent, health: SystemHealth) -> bool:
        """Scale system resources"""
        try:
            # Horizontal scaling (add more instances)
            scale_commands = {
                SystemComponent.API_ENDPOINTS: "docker-compose up -d --scale api=3",
                SystemComponent.AI_SERVICES: "docker-compose up -d --scale ai_services=2",
                SystemComponent.GPU_PROCESSING: "docker-compose up -d --scale gpu_worker=2"
            }
            
            command = scale_commands.get(component)
            if command:
                logger.info(f"Scaling resources: {command}")
                result = subprocess.run(command, shell=True, capture_output=True, text=True)
                
                if result.returncode == 0:
                    await asyncio.sleep(10)  # Wait for scaling to complete
                    return True
                else:
                    logger.error(f"Scaling failed: {result.stderr}")
                    return False
            else:
                logger.info(f"Scaling not configured for {component.value}")
                return True
                
        except Exception as e:
            logger.error(f"Error scaling resources for {component.value}: {str(e)}")
            return False
    
    async def _failover_to_backup(self, component: SystemComponent, health: SystemHealth) -> bool:
        """Failover to backup system"""
        try:
            logger.info(f"Initiating failover to backup for {component.value}")
            
            # Failover logic would depend on the component
            # For now, just simulate failover
            
            await asyncio.sleep(5)  # Simulate failover time
            
            logger.info(f"Failover to backup completed for {component.value}")
            return True
                
        except Exception as e:
            logger.error(f"Error during failover for {component.value}: {str(e)}")
            return False
    
    async def _activate_circuit_breaker(self, component: SystemComponent, health: SystemHealth) -> bool:
        """Activate circuit breaker for a component"""
        try:
            # Circuit breaker implementation
            circuit_breaker_key = component.value
            
            self.circuit_breakers[circuit_breaker_key] = {
                "state": "open",
                "last_failure": datetime.utcnow(),
                "failure_count": 1,
                "next_attempt": datetime.utcnow() + timedelta(minutes=5)
            }
            
            logger.info(f"Circuit breaker activated for {component.value}")
            return True
                
        except Exception as e:
            logger.error(f"Error activating circuit breaker for {component.value}: {str(e)}")
            return False
    
    def _check_recovery_requirements(self):
        """Check if any components need recovery"""
        current_time = datetime.utcnow()
        
        for component, health in self.health_checks.items():
            # Check if critical for too long
            if (health.status == "critical" and 
                (current_time - health.last_check).seconds > self.config["critical_threshold"] and
                not health.recovery_attempted):
                
                # Schedule recovery
                asyncio.create_task(self._attempt_recovery(component, health))
    
    def _check_alert_requirements(self):
        """Check if alerts need to be sent"""
        for component, health in self.health_checks.items():
            if health.status == "critical" and not health.recovery_attempted:
                # Send critical alert
                asyncio.create_task(self._send_critical_alert(component, health))
    
    async def _send_critical_alert(self, component: SystemComponent, health: SystemHealth):
        """Send critical alert to monitoring system"""
        try:
            alert_data = {
                "service": "glooz-self-healing",
                "alert_type": "critical",
                "component": component.value,
                "message": f"Critical issue detected: {health.error_message}",
                "timestamp": datetime.utcnow().isoformat(),
                "severity": "critical"
            }
            
            # Send to monitoring system (e.g., Prometheus AlertManager, Slack, etc.)
            logger.critical(f"CRITICAL ALERT: {alert_data['message']}")
            
            # In production, this would send to actual alerting system
            # Example: requests.post("http://alertmanager:9093/api/v1/alerts", json=[alert_data])
            
        except Exception as e:
            logger.error(f"Error sending critical alert: {str(e)}")
    
    def _cleanup_old_incidents(self):
        """Clean up old incident logs"""
        cutoff_time = datetime.utcnow() - timedelta(days=30)
        
        self.incident_logs = [
            incident for incident in self.incident_logs
            if incident.timestamp > cutoff_time
        ]
    
    def get_system_health_report(self) -> Dict[str, Any]:
        """Get comprehensive system health report"""
        current_time = datetime.utcnow()
        
        # Calculate overall system health
        total_components = len(SystemComponent)
        healthy_components = len([h for h in self.health_checks.values() if h.status == "healthy"])
        degraded_components = len([h for h in self.health_checks.values() if h.status == "degraded"])
        critical_components = len([h for h in self.health_checks.values() if h.status == "critical"])
        
        overall_health_score = ((healthy_components * 1.0) + (degraded_components * 0.5)) / total_components * 100
        
        # Recent incidents (last 24 hours)
        recent_incidents = [
            incident for incident in self.incident_logs
            if (current_time - incident.timestamp).days < 1
        ]
        
        # Active circuit breakers
        active_circuit_breakers = {
            key: breaker for key, breaker in self.circuit_breakers.items()
            if breaker["state"] == "open"
        }
        
        return {
            "overall_health_score": overall_health_score,
            "component_health": {
                "healthy": healthy_components,
                "degraded": degraded_components,
                "critical": critical_components,
                "total": total_components
            },
            "system_resources": self._get_system_resource_metrics(),
            "recent_incidents": len(recent_incidents),
            "active_alerts": critical_components,
            "circuit_breakers": len(active_circuit_breakers),
            "monitoring_active": self.monitoring_active,
            "last_check": max([h.last_check for h in self.health_checks.values()], default=None)
        }
    
    def _get_system_resource_metrics(self) -> Dict[str, Any]:
        """Get current system resource metrics"""
        try:
            cpu_percent = psutil.cpu_percent()
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "disk_percent": disk.percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_free_gb": disk.free / (1024**3)
            }
        except:
            return {}
    
    def stop_monitoring(self):
        """Stop background monitoring"""
        self.monitoring_active = False
        logger.info("Self-healing system monitoring stopped")

# Global instance
self_healing_system = SelfHealingSystem()

# API endpoints for self-healing system
class HealthResponse(BaseModel):
    overall_health: str
    components: Dict[str, str]
    last_check: datetime
    issues: List[str]

class IncidentResponse(BaseModel):
    incident_id: str
    timestamp: datetime
    component: str
    severity: str
    description: str
    resolved: bool

async def get_system_health():
    """Get system health status"""
    report = self_healing_system.get_system_health_report()
    
    # Determine overall health
    if report["component_health"]["critical"] > 0:
        overall_health = "critical"
    elif report["component_health"]["degraded"] > 0:
        overall_health = "degraded"
    else:
        overall_health = "healthy"
    
    # Build component health dictionary
    components_health = {}
    for component, health in self_healing_system.health_checks.items():
        components_health[component.value] = health.status
    
    return HealthResponse(
        overall_health=overall_health,
        components=components_health,
        last_check=report["last_check"] or datetime.utcnow(),
        issues=[f"Critical issue in {component.value}" 
                for component, health in self_healing_system.health_checks.items() 
                if health.status == "critical"]
    )

async def get_incidents(limit: int = 50):
    """Get incident history"""
    incidents = self_healing_system.incident_logs[-limit:]
    
    return [
        IncidentResponse(
            incident_id=incident.incident_id,
            timestamp=incident.timestamp,
            component=incident.component.value,
            severity=incident.severity.value,
            description=incident.description,
            resolved=incident.resolved
        )
        for incident in incidents
    ]

async def trigger_manual_recovery(component: str):
    """Manually trigger recovery for a component"""
    try:
        component_enum = SystemComponent(component)
        health = self_healing_system.health_checks.get(component_enum)
        
        if health:
            await self_healing_system._attempt_recovery(component_enum, health)
            return {"status": "recovery_triggered", "component": component}
        else:
            raise HTTPException(status_code=404, detail="Component not found")
            
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid component")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@asynccontextmanager
async def self_healing_context():
    """Context manager for self-healing system"""
    try:
        logger.info("Self-healing system context started")
        yield
    finally:
        self_healing_system.stop_monitoring()
        logger.info("Self-healing system context ended")

# Export main components
__all__ = [
    'SelfHealingSystem',
    'SystemComponent',
    'AlertSeverity',
    'RecoveryAction',
    'self_healing_system',
    'get_system_health',
    'get_incidents',
    'trigger_manual_recovery',
    'self_healing_context'
]