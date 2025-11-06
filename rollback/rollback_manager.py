# GLOOZ Marketing Platform - Automatisierte Rollback-Mechanismen
# ================================================================

import logging
import json
import time
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import boto3
import subprocess
import requests
from kubernetes import client, config

logger = logging.getLogger(__name__)

class RollbackReason(Enum):
    """Rollback-Gründe"""
    PERFORMANCE_DEGRADATION = "performance_degradation"
    ERROR_RATE_THRESHOLD = "error_rate_threshold"
    BUSINESS_METRIC_DROP = "business_metric_drop"
    USER_COMPLAINTS = "user_complaints"
    SECURITY_INCIDENT = "security_incident"
    MANUAL_TRIGGER = "manual_trigger"
    AUTOMATED_HEALTH_CHECK = "automated_health_check"

class RollbackStatus(Enum):
    """Rollback-Status"""
    INITIATED = "initiated"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"

@dataclass
class RollbackPlan:
    """Rollback-Plan-Struktur"""
    deployment_id: str
    target_version: str
    current_version: str
    rollback_reason: RollbackReason
    trigger_timestamp: datetime
    estimated_duration_seconds: int
    affected_services: List[str]
    data_backup_available: bool
    canary_analysis_passed: bool
    rollback_steps: List[Dict[str, Any]]
    success_criteria: Dict[str, Any]

@dataclass
class RollbackResult:
    """Rollback-Ergebnis"""
    rollback_id: str
    status: RollbackStatus
    start_time: datetime
    end_time: Optional[datetime]
    duration_seconds: Optional[int]
    services_rolled_back: List[str]
    services_failed: List[str]
    metrics_before: Dict[str, float]
    metrics_after: Dict[str, float]
    user_impact_minutes: int
    business_impact: str
    lessons_learned: List[str]

class AutomatedRollbackManager:
    """Zentraler Manager für automatisierte Rollbacks"""
    
    def __init__(self):
        self.rollback_threshold_config = {
            "error_rate_critical": 5.0,  # 5% Fehlerrate
            "response_time_critical": 5000,  # 5 Sekunden
            "health_score_critical": 70,  # 70% Health Score
            "cpu_usage_critical": 90,  # 90% CPU
            "memory_usage_critical": 95,  # 95% Memory
            "business_metric_drop": 20,  # 20% Drop in Key Metrics
            "user_complaint_threshold": 50  # 50+ Beschwerden
        }
        
        self.rollback_history: List[RollbackResult] = []
        self.active_rollbacks: Dict[str, RollbackPlan] = {}
        
        # Kubernetes Client
        try:
            config.load_incluster_config()
        except:
            config.load_kube_config()
        self.k8s_client = client.ApiClient()
        
        # AWS S3 für Backups
        self.s3_client = boto3.client('s3')
        
        # Monitoring Configuration
        self.monitoring_endpoints = {
            "grafana": "https://grafana.glooz.io",
            "prometheus": "https://prometheus.glooz.io",
            "alertmanager": "https://alertmanager.glooz.io"
        }
    
    async def monitor_and_auto_rollback(self, deployment_id: str, 
                                      current_version: str,
                                      monitoring_data: Dict[str, Any]):
        """Überwacht System-Metriken und initiiert automatische Rollbacks"""
        try:
            logger.info(f"Starting monitoring for deployment {deployment_id}")
            
            # Kontinuierliche Überwachung für 30 Minuten nach Deployment
            monitoring_duration = 1800  # 30 Minuten
            check_interval = 30  # Alle 30 Sekunden
            
            end_time = time.time() + monitoring_duration
            violation_count = 0
            max_violations = 3
            
            while time.time() < end_time:
                # System-Metriken abrufen
                current_metrics = await self._get_current_metrics()
                
                # Violations prüfen
                if await self._check_rollback_thresholds(monitoring_data, current_metrics):
                    violation_count += 1
                    logger.warning(f"Rollback threshold violation #{violation_count} for {deployment_id}")
                    
                    if violation_count >= max_violations:
                        # Automatischer Rollback
                        rollback_plan = await self._create_rollback_plan(
                            deployment_id=deployment_id,
                            current_version=current_version,
                            target_version=monitoring_data.get("previous_version"),
                            reason=RollbackReason.AUTOMATED_HEALTH_CHECK,
                            metrics_data=current_metrics
                        )
                        
                        result = await self._execute_rollback(rollback_plan)
                        
                        if result.status == RollbackStatus.SUCCESS:
                            logger.info(f"Auto-rollback successful for {deployment_id}")
                            await self._notify_rollback(result)
                        else:
                            logger.error(f"Auto-rollback failed for {deployment_id}")
                            await self._notify_rollback_failure(result)
                        
                        return result
                else:
                    violation_count = 0  # Reset bei normalen Werten
                
                await asyncio.sleep(check_interval)
            
            logger.info(f"Monitoring completed for {deployment_id} - no rollback needed")
            return None
            
        except Exception as e:
            logger.error(f"Monitoring failed for {deployment_id}: {str(e)}")
            raise Exception(f"Monitoring error: {str(e)}")
    
    async def manual_rollback(self, deployment_id: str, 
                            target_version: str,
                            reason: RollbackReason,
                            force: bool = False) -> RollbackResult:
        """Manueller Rollback durch Admin"""
        try:
            # Aktuelle Version ermitteln
            current_version = await self._get_current_deployed_version(deployment_id)
            
            # Rollback-Plan erstellen
            rollback_plan = await self._create_rollback_plan(
                deployment_id=deployment_id,
                current_version=current_version,
                target_version=target_version,
                reason=reason
            )
            
            # Pre-Rollback-Checks
            if not force:
                checks_passed = await self._perform_pre_rollback_checks(rollback_plan)
                if not checks_passed:
                    raise Exception("Pre-rollback checks failed")
            
            # Rollback ausführen
            result = await self._execute_rollback(rollback_plan)
            
            # Benachrichtigungen senden
            await self._notify_rollback(result)
            
            return result
            
        except Exception as e:
            logger.error(f"Manual rollback failed for {deployment_id}: {str(e)}")
            raise Exception(f"Rollback error: {str(e)}")
    
    async def _create_rollback_plan(self, 
                                  deployment_id: str,
                                  current_version: str,
                                  target_version: str,
                                  reason: RollbackReason,
                                  metrics_data: Optional[Dict[str, Any]] = None) -> RollbackPlan:
        """Erstellt detaillierten Rollback-Plan"""
        try:
            # Vorherige Version und Backups verfügbar?
            previous_version, backup_available = await self._get_previous_version_info(
                deployment_id, target_version
            )
            
            # Betroffene Services ermitteln
            affected_services = await self._get_affected_services(deployment_id)
            
            # Rollback-Schritte definieren
            rollback_steps = await self._generate_rollback_steps(
                deployment_id, current_version, target_version, affected_services
            )
            
            # Erfolgs-Kriterien definieren
            success_criteria = {
                "error_rate_below": 1.0,  # < 1% Fehlerrate
                "response_time_below": 1000,  # < 1s Response Time
                "health_score_above": 85,  # > 85% Health Score
                "business_metrics_stable": True
            }
            
            # Geschätzte Dauer
            estimated_duration = len(affected_services) * 120  # 2 Minuten pro Service
            
            rollback_plan = RollbackPlan(
                deployment_id=deployment_id,
                target_version=target_version,
                current_version=current_version,
                rollback_reason=reason,
                trigger_timestamp=datetime.utcnow(),
                estimated_duration_seconds=estimated_duration,
                affected_services=affected_services,
                data_backup_available=backup_available,
                canary_analysis_passed=True,  # Mock
                rollback_steps=rollback_steps,
                success_criteria=success_criteria
            )
            
            # Rollback-Plan speichern
            self.active_rollbacks[deployment_id] = rollback_plan
            
            logger.info(f"Rollback plan created for {deployment_id}: {current_version} -> {target_version}")
            return rollback_plan
            
        except Exception as e:
            logger.error(f"Failed to create rollback plan: {str(e)}")
            raise Exception(f"Rollback plan creation failed: {str(e)}")
    
    async def _execute_rollback(self, rollback_plan: RollbackPlan) -> RollbackResult:
        """Führt den Rollback aus"""
        start_time = datetime.utcnow()
        rollback_id = f"rb_{int(time.time())}"
        
        try:
            logger.info(f"Starting rollback {rollback_id} for {rollback_plan.deployment_id}")
            
            # Pre-Rollback Snapshot
            metrics_before = await self._get_system_metrics_snapshot()
            
            # Services nacheinander zurücksetzen
            rolled_back_services = []
            failed_services = []
            
            for service in rollback_plan.affected_services:
                try:
                    logger.info(f"Rolling back service {service}")
                    
                    # Service-spezifischer Rollback
                    success = await self._rollback_service(service, rollback_plan)
                    
                    if success:
                        rolled_back_services.append(service)
                        # Validation für jeden Service
                        validation_passed = await self._validate_service_rollback(service, rollback_plan)
                        if not validation_passed:
                            failed_services.append(service)
                    else:
                        failed_services.append(service)
                
                except Exception as e:
                    logger.error(f"Failed to rollback service {service}: {str(e)}")
                    failed_services.append(service)
            
            # Post-Rollback Snapshot
            metrics_after = await self._get_system_metrics_snapshot()
            
            # Dauer berechnen
            end_time = datetime.utcnow()
            duration = int((end_time - start_time).total_seconds())
            
            # Status bestimmen
            if len(failed_services) == 0:
                status = RollbackStatus.SUCCESS
                user_impact = 0
                business_impact = "Minimal - All services rolled back successfully"
            elif len(failed_services) < len(rollback_plan.affected_services):
                status = RollbackStatus.PARTIAL
                user_impact = 5
                business_impact = "Moderate - Some services failed to rollback"
            else:
                status = RollbackStatus.FAILED
                user_impact = 15
                business_impact = "High - Rollback failed completely"
            
            # Lessons Learned
            lessons = await self._generate_lessons_learned(rollback_plan, rolled_back_services, failed_services)
            
            result = RollbackResult(
                rollback_id=rollback_id,
                status=status,
                start_time=start_time,
                end_time=end_time,
                duration_seconds=duration,
                services_rolled_back=rolled_back_services,
                services_failed=failed_services,
                metrics_before=metrics_before,
                metrics_after=metrics_after,
                user_impact_minutes=user_impact,
                business_impact=business_impact,
                lessons_learned=lessons
            )
            
            # In Historie speichern
            self.rollback_history.append(result)
            
            # Aktives Rollback entfernen
            if rollback_plan.deployment_id in self.active_rollbacks:
                del self.active_rollbacks[rollback_plan.deployment_id]
            
            logger.info(f"Rollback {rollback_id} completed with status {status}")
            return result
            
        except Exception as e:
            logger.error(f"Rollback execution failed: {str(e)}")
            
            # Failed Result erstellen
            result = RollbackResult(
                rollback_id=rollback_id,
                status=RollbackStatus.FAILED,
                start_time=start_time,
                end_time=datetime.utcnow(),
                duration_seconds=int((datetime.utcnow() - start_time).total_seconds()),
                services_rolled_back=[],
                services_failed=rollback_plan.affected_services,
                metrics_before={},
                metrics_after={},
                user_impact_minutes=30,
                business_impact="Critical - Rollback execution failed",
                lessons_learned=[f"Rollback execution error: {str(e)}"]
            )
            
            return result
    
    async def _rollback_service(self, service: str, rollback_plan: RollbackPlan) -> bool:
        """Service-spezifischer Rollback"""
        try:
            # Kubernetes Rollback
            if service.startswith('glooz-'):
                deployment_name = f"{service}-{rollback_plan.deployment_id}"
                
                # Deployment auf vorherige Version setzen
                apps_v1 = client.AppsV1Api(self.k8s_client)
                
                # Aktuelle Deployment abrufen
                deployment = apps_v1.read_namespaced_deployment(
                    name=deployment_name,
                    namespace="glooz-production"
                )
                
                # Image Tag auf vorherige Version setzen
                deployment.spec.template.spec.containers[0].image = \
                    f"glooz/{service}:{rollback_plan.target_version}"
                
                # Deployment patchen
                apps_v1.patch_namespaced_deployment(
                    name=deployment_name,
                    namespace="glooz-production",
                    body=deployment
                )
                
                # Rollout Status abwarten
                await self._wait_for_rollout(deployment_name, "glooz-production", timeout=300)
                
                return True
            
            return True
            
        except Exception as e:
            logger.error(f"Service rollback failed for {service}: {str(e)}")
            return False
    
    async def _wait_for_rollout(self, deployment_name: str, namespace: str, timeout: int = 300):
        """Wartet auf Kubernetes Rollout Abschluss"""
        try:
            cmd = [
                'kubectl', 'rollout', 'status', 
                f'deployment/{deployment_name}',
                f'-n={namespace}',
                f'--timeout={timeout}s'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise Exception(f"Rollout failed: {result.stderr}")
            
            logger.info(f"Rollout completed for {deployment_name}")
            
        except Exception as e:
            logger.error(f"Rollout status check failed: {str(e)}")
            raise
    
    async def _validate_service_rollback(self, service: str, rollback_plan: RollbackPlan) -> bool:
        """Validiert erfolgreichen Service-Rollback"""
        try:
            # Health Check
            service_url = f"https://api.glooz.io/health/{service}"
            
            for attempt in range(10):  # 10 Versuche über 30 Sekunden
                try:
                    response = requests.get(service_url, timeout=10)
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        # Erfolgs-Kriterien prüfen
                        if (data.get('status') == 'healthy' and
                            data.get('error_rate', 0) < rollback_plan.success_criteria["error_rate_below"] and
                            data.get('response_time', 0) < rollback_plan.success_criteria["response_time_below"]):
                            logger.info(f"Service validation passed for {service}")
                            return True
                    
                except requests.RequestException:
                    pass
                
                await asyncio.sleep(3)  # 3 Sekunden warten
            
            logger.warning(f"Service validation failed for {service}")
            return False
            
        except Exception as e:
            logger.error(f"Service validation error for {service}: {str(e)}")
            return False
    
    async def _check_rollback_thresholds(self, 
                                       monitoring_data: Dict[str, Any],
                                       current_metrics: Dict[str, Any]) -> bool:
        """Prüft ob Rollback-Thresholds überschritten wurden"""
        try:
            # Fehlerrate prüfen
            if current_metrics.get('error_rate', 0) > self.rollback_threshold_config["error_rate_critical"]:
                return True
            
            # Response Time prüfen
            if current_metrics.get('response_time', 0) > self.rollback_threshold_config["response_time_critical"]:
                return True
            
            # Health Score prüfen
            if current_metrics.get('health_score', 100) < self.rollback_threshold_config["health_score_critical"]:
                return True
            
            # CPU/Memory prüfen
            if current_metrics.get('cpu_usage', 0) > self.rollback_threshold_config["cpu_usage_critical"]:
                return True
            
            if current_metrics.get('memory_usage', 0) > self.rollback_threshold_config["memory_usage_critical"]:
                return True
            
            # Business Metrics Drop (vereinfacht)
            business_metric_drop = monitoring_data.get('business_metric_drop', 0)
            if business_metric_drop > self.rollback_threshold_config["business_metric_drop"]:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Threshold check failed: {str(e)}")
            return False
    
    async def _get_current_metrics(self) -> Dict[str, Any]:
        """Holt aktuelle System-Metriken"""
        try:
            # Mock-Daten für Demo
            return {
                "error_rate": 0.5,
                "response_time": 125.0,
                "health_score": 94.5,
                "cpu_usage": 23.7,
                "memory_usage": 45.2,
                "active_users": 156,
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Failed to get current metrics: {str(e)}")
            return {}
    
    async def _get_current_deployed_version(self, deployment_id: str) -> str:
        """Ermittelt aktuell deployed Version"""
        try:
            # Mock Implementation
            return "v2.1.3"
        except Exception as e:
            logger.error(f"Failed to get current version: {str(e)}")
            return "unknown"
    
    async def _get_previous_version_info(self, deployment_id: str, target_version: str) -> tuple:
        """Ermittelt vorherige Version und Backup-Verfügbarkeit"""
        try:
            # Mock Implementation
            previous_version = "v2.1.2"
            backup_available = True
            return previous_version, backup_available
        except Exception as e:
            logger.error(f"Failed to get previous version info: {str(e)}")
            return "unknown", False
    
    async def _get_affected_services(self, deployment_id: str) -> List[str]:
        """Ermittelt betroffene Services"""
        try:
            # Mock Implementation
            return ["glooz-backend", "glooz-frontend"]
        except Exception as e:
            logger.error(f"Failed to get affected services: {str(e)}")
            return []
    
    async def _generate_rollback_steps(self, deployment_id: str, current: str, target: str, 
                                     services: List[str]) -> List[Dict[str, Any]]:
        """Generiert Rollback-Schritte"""
        steps = []
        
        for i, service in enumerate(services):
            steps.append({
                "step": i + 1,
                "service": service,
                "action": f"rollback_{service}",
                "description": f"Rollback {service} from {current} to {target}",
                "timeout_seconds": 300,
                "validation_required": True
            })
        
        return steps
    
    async def _get_system_metrics_snapshot(self) -> Dict[str, float]:
        """Erstellt System-Metriken Snapshot"""
        return await self._get_current_metrics()
    
    async def _perform_pre_rollback_checks(self, rollback_plan: RollbackPlan) -> bool:
        """Führt Pre-Rollback-Checks durch"""
        try:
            # Datenbank-Backup prüfen
            if rollback_plan.rollback_reason in [
                RollbackReason.SECURITY_INCIDENT,
                RollbackReason.ERROR_RATE_THRESHOLD
            ] and not rollback_plan.data_backup_available:
                logger.error("No backup available for security/error rollback")
                return False
            
            # Service-Status prüfen
            for service in rollback_plan.affected_services:
                service_status = await self._get_service_status(service)
                if service_status not in ['ready', 'healthy']:
                    logger.warning(f"Service {service} not in ready state: {service_status}")
            
            return True
            
        except Exception as e:
            logger.error(f"Pre-rollback checks failed: {str(e)}")
            return False
    
    async def _get_service_status(self, service: str) -> str:
        """Ermittelt Service-Status"""
        try:
            # Mock Implementation
            return "ready"
        except Exception as e:
            logger.error(f"Failed to get service status: {str(e)}")
            return "unknown"
    
    async def _generate_lessons_learned(self, plan: RollbackPlan, 
                                      rolled_back: List[str], 
                                      failed: List[str]) -> List[str]:
        """Generiert Lessons Learned"""
        lessons = []
        
        if len(failed) > 0:
            lessons.append(f"Services failed to rollback: {', '.join(failed)}")
            lessons.append("Consider improving rollback automation for affected services")
        
        if len(rolled_back) == len(plan.affected_services):
            lessons.append("All services rolled back successfully")
            lessons.append("Rollback automation is working as expected")
        
        if plan.rollback_reason == RollbackReason.AUTOMATED_HEALTH_CHECK:
            lessons.append("Automated health check triggered rollback")
            lessons.append("Review monitoring thresholds to prevent false positives")
        
        return lessons
    
    async def _notify_rollback(self, result: RollbackResult):
        """Sendet Rollback-Benachrichtigungen"""
        try:
            # Slack Notification
            await self._send_slack_notification(result)
            
            # Email Notification
            await self._send_email_notification(result)
            
            # Grafana Dashboard Update
            await self._update_grafana_dashboard(result)
            
            logger.info(f"Rollback notifications sent for {result.rollback_id}")
            
        except Exception as e:
            logger.error(f"Failed to send rollback notifications: {str(e)}")
    
    async def _send_slack_notification(self, result: RollbackResult):
        """Sendet Slack-Benachrichtigung"""
        # Mock Implementation
        logger.info(f"SLACK: Rollback {result.rollback_id} - {result.status.value}")
    
    async def _send_email_notification(self, result: RollbackResult):
        """Sendet Email-Benachrichtigung"""
        # Mock Implementation
        logger.info(f"EMAIL: Rollback {result.rollback_id} - {result.status.value}")
    
    async def _update_grafana_dashboard(self, result: RollbackResult):
        """Aktualisiert Grafana Dashboard"""
        # Mock Implementation
        logger.info(f"GRAFANA: Updated dashboard with rollback {result.rollback_id}")
    
    async def _notify_rollback_failure(self, result: RollbackResult):
        """Sendet Rollback-Fehler-Benachrichtigung"""
        try:
            # High-priority notifications for failed rollbacks
            logger.critical(f"ROLLBACK FAILED: {result.rollback_id} - Manual intervention required")
            
        except Exception as e:
            logger.error(f"Failed to send rollback failure notification: {str(e)}")
    
    def get_rollback_history(self, limit: int = 10) -> List[RollbackResult]:
        """Gibt Rollback-Historie zurück"""
        return self.rollback_history[-limit:] if limit > 0 else self.rollback_history
    
    def get_active_rollbacks(self) -> Dict[str, RollbackPlan]:
        """Gibt aktive Rollbacks zurück"""
        return self.active_rollbacks.copy()

# Singleton Instance
rollback_manager = AutomatedRollbackManager()

# Utility Functions für CLI/API
async def trigger_manual_rollback(deployment_id: str, 
                                target_version: str,
                                reason: str = "manual") -> Dict[str, Any]:
    """Utility-Funktion für manuellen Rollback"""
    try:
        reason_enum = RollbackReason(reason)
        
        result = await rollback_manager.manual_rollback(
            deployment_id=deployment_id,
            target_version=target_version,
            reason=reason_enum
        )
        
        return {
            "success": True,
            "rollback_id": result.rollback_id,
            "status": result.status.value,
            "duration_seconds": result.duration_seconds,
            "services_rolled_back": result.services_rolled_back,
            "services_failed": result.services_failed
        }
        
    except Exception as e:
        logger.error(f"Manual rollback failed: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

async def get_rollback_status(deployment_id: str) -> Dict[str, Any]:
    """Utility-Funktion für Rollback-Status"""
    try:
        if deployment_id in rollback_manager.active_rollbacks:
            plan = rollback_manager.active_rollbacks[deployment_id]
            return {
                "deployment_id": deployment_id,
                "status": "in_progress",
                "plan": asdict(plan)
            }
        else:
            # Suche in Historie
            history = rollback_manager.get_rollback_history()
            for result in reversed(history):
                if result.services_rolled_back and deployment_id in str(result.services_rolled_back):
                    return {
                        "deployment_id": deployment_id,
                        "status": result.status.value,
                        "result": asdict(result)
                    }
            
            return {
                "deployment_id": deployment_id,
                "status": "no_rollback_found"
            }
        
    except Exception as e:
        logger.error(f"Failed to get rollback status: {str(e)}")
        return {
            "deployment_id": deployment_id,
            "status": "error",
            "error": str(e)
        }