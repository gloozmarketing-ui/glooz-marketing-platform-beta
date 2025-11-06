"""
Chaos Engineering & Resilience Testing Framework
Enterprise-grade chaos engineering for system resilience testing
"""

import asyncio
import random
import time
import logging
import json
import subprocess
import psutil
import signal
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import threading
import requests

logger = logging.getLogger(__name__)

class ChaosAction(Enum):
    """Types of chaos engineering actions"""
    POD_KILL = "pod_kill"                    # Kill random pods/services
    CPU_STRESS = "cpu_stress"               # Stress CPU usage
    MEMORY_STRESS = "memory_stress"         # Stress memory usage
    NETWORK_LATENCY = "network_latency"     # Add network latency
    NETWORK_PACKET_LOSS = "network_packet_loss"  # Drop network packets
    DISK_STRESS = "disk_stress"             # Stress disk I/O
    PROCESS_KILL = "process_kill"           # Kill random processes
    SERVICE_SHUTDOWN = "service_shutdown"   # Shutdown services
    DATABASE_CONNECTION_LOSS = "db_connection_loss"  # Database connection issues
    API_RATE_LIMITING = "api_rate_limiting" # Simulate API rate limiting

class Severity(Enum):
    """Chaos experiment severity levels"""
    LOW = "low"          # Minimal impact
    MEDIUM = "medium"    # Noticeable impact
    HIGH = "high"        # Significant impact
    CRITICAL = "critical" # System critical impact

class ExperimentStatus(Enum):
    """Chaos experiment status"""
    SCHEDULED = "scheduled"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class ChaosExperiment:
    """Chaos engineering experiment definition"""
    id: str
    name: str
    description: str
    action: ChaosAction
    severity: Severity
    target_service: str
    duration: int  # seconds
    frequency: str  # cron-style or "once", "continuous"
    conditions: Dict[str, Any]  # Pre-experiment conditions
    expected_outcomes: List[str]
    rollback_plan: str
    auto_recovery: bool
    monitoring_enabled: bool
    status: ExperimentStatus
    created_at: datetime
    scheduled_at: Optional[datetime]

@dataclass
class ChaosResult:
    """Chaos engineering experiment result"""
    experiment_id: str
    start_time: datetime
    end_time: Optional[datetime]
    status: ExperimentStatus
    impact_observed: Dict[str, Any]
    system_recovery_time: float  # seconds
    error_count: int
    performance_degradation: Dict[str, float]
    recovery_successful: bool
    observations: List[str]
    recommendations: List[str]

class ChaosOrchestrator:
    """Chaos engineering orchestrator and scheduler"""
    
    def __init__(self):
        self.experiments: Dict[str, ChaosExperiment] = {}
        self.active_experiments: Dict[str, ChaosResult] = {}
        self.chaos_actions = {
            ChaosAction.POD_KILL: self._kill_pod,
            ChaosAction.CPU_STRESS: self._stress_cpu,
            ChaosAction.MEMORY_STRESS: self._stress_memory,
            ChaosAction.NETWORK_LATENCY: self._add_network_latency,
            ChaosAction.NETWORK_PACKET_LOSS: self._add_packet_loss,
            ChaosAction.DISK_STRESS: self._stress_disk,
            ChaosAction.PROCESS_KILL: self._kill_process,
            ChaosAction.SERVICE_SHUTDOWN: self._shutdown_service,
            ChaosAction.DATABASE_CONNECTION_LOSS: self._simulate_db_connection_loss,
            ChaosAction.API_RATE_LIMITING: self._simulate_rate_limiting
        }
        
        self.running = False
        self.scheduler_thread: Optional[threading.Thread] = None
        
    def start_orchestrator(self):
        """Start chaos orchestrator"""
        self.running = True
        
        def scheduler_loop():
            while self.running:
                try:
                    # Check for scheduled experiments
                    now = datetime.utcnow()
                    for experiment_id, experiment in self.experiments.items():
                        if (experiment.status == ExperimentStatus.SCHEDULED and
                            experiment.scheduled_at and
                            experiment.scheduled_at <= now):
                            
                            # Start the experiment
                            asyncio.create_task(self.run_experiment(experiment_id))
                    
                    # Check for continuous experiments
                    for experiment_id, experiment in self.experiments.items():
                        if (experiment.frequency == "continuous" and
                            experiment.status == ExperimentStatus.COMPLETED):
                            
                            # Reschedule continuous experiments
                            self._reschedule_experiment(experiment)
                    
                    time.sleep(30)  # Check every 30 seconds
                    
                except Exception as e:
                    logger.error(f"Chaos scheduler error: {e}")
                    time.sleep(60)  # Wait longer on error
        
        self.scheduler_thread = threading.Thread(target=scheduler_loop, daemon=True)
        self.scheduler_thread.start()
        
        logger.info("Chaos engineering orchestrator started")
    
    def stop_orchestrator(self):
        """Stop chaos orchestrator"""
        self.running = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=10)
        logger.info("Chaos engineering orchestrator stopped")
    
    def create_experiment(self, experiment: ChaosExperiment) -> str:
        """Create new chaos experiment"""
        self.experiments[experiment.id] = experiment
        experiment.status = ExperimentStatus.SCHEDULED
        
        if not experiment.scheduled_at:
            experiment.scheduled_at = datetime.utcnow()
        
        logger.info(f"Chaos experiment created: {experiment.name}")
        return experiment.id
    
    async def run_experiment(self, experiment_id: str) -> ChaosResult:
        """Execute chaos engineering experiment"""
        experiment = self.experiments.get(experiment_id)
        if not experiment:
            raise ValueError(f"Experiment {experiment_id} not found")
        
        logger.info(f"Starting chaos experiment: {experiment.name}")
        
        # Initialize result
        result = ChaosResult(
            experiment_id=experiment_id,
            start_time=datetime.utcnow(),
            end_time=None,
            status=ExperimentStatus.RUNNING,
            impact_observed={},
            system_recovery_time=0.0,
            error_count=0,
            performance_degradation={},
            recovery_successful=False,
            observations=[],
            recommendations=[]
        )
        
        self.active_experiments[experiment_id] = result
        self.experiments[experiment_id].status = ExperimentStatus.RUNNING
        
        try:
            # Record baseline metrics
            baseline_metrics = await self._collect_baseline_metrics(experiment.target_service)
            
            # Execute chaos action
            chaos_action = self.chaos_actions.get(experiment.action)
            if chaos_action:
                await chaos_action(experiment, result)
            
            # Monitor impact during chaos
            impact_observation_duration = experiment.duration
            await self._monitor_impact(experiment, result, impact_observation_duration, baseline_metrics)
            
            # Attempt recovery if needed
            if experiment.auto_recovery:
                await self._attempt_recovery(experiment, result)
            
            # Calculate recovery time and success
            result.system_recovery_time = await self._measure_recovery_time(experiment, baseline_metrics)
            result.recovery_successful = result.system_recovery_time < (experiment.duration * 2)
            
            # Generate observations and recommendations
            result.observations = self._generate_observations(experiment, result)
            result.recommendations = self._generate_recommendations(experiment, result)
            
            result.status = ExperimentStatus.COMPLETED
            experiment.status = ExperimentStatus.COMPLETED
            
        except Exception as e:
            logger.error(f"Chaos experiment failed: {e}")
            result.status = ExperimentStatus.FAILED
            experiment.status = ExperimentStatus.FAILED
            result.observations.append(f"Experiment failed with error: {str(e)}")
        
        finally:
            result.end_time = datetime.utcnow()
            experiment.status = result.status
            del self.active_experiments[experiment_id]
            
            logger.info(f"Chaos experiment completed: {experiment.name} - Status: {result.status.value}")
        
        return result
    
    async def _collect_baseline_metrics(self, target_service: str) -> Dict[str, float]:
        """Collect baseline system metrics"""
        metrics = {
            "cpu_usage": psutil.cpu_percent(),
            "memory_usage": psutil.virtual_memory().percent,
            "disk_usage": psutil.disk_usage('/').percent,
            "network_io": sum(psutil.net_io_counters()._asdict().values()),
            "response_time": await self._measure_service_response_time(target_service)
        }
        
        return metrics
    
    async def _measure_service_response_time(self, service_url: str) -> float:
        """Measure service response time"""
        try:
            start_time = time.time()
            response = requests.get(service_url, timeout=5)
            response_time = time.time() - start_time
            return response_time
        except:
            return 999.0  # High response time for failed requests
    
    async def _monitor_impact(self, experiment: ChaosExperiment, result: ChaosResult, duration: int, baseline: Dict[str, float]):
        """Monitor system impact during chaos experiment"""
        end_time = time.time() + duration
        
        while time.time() < end_time:
            try:
                # Collect current metrics
                current_metrics = await self._collect_baseline_metrics(experiment.target_service)
                
                # Calculate degradation
                degradation = {}
                for metric, baseline_value in baseline.items():
                    if metric in current_metrics:
                        current_value = current_metrics[metric]
                        if baseline_value > 0:
                            degradation[metric] = ((current_value - baseline_value) / baseline_value) * 100
                        else:
                            degradation[metric] = 0
                
                result.performance_degradation.update(degradation)
                
                # Check for errors
                if current_metrics.get("response_time", 0) > baseline.get("response_time", 0) * 3:
                    result.error_count += 1
                
                # Record peak degradation
                for metric, degradation_value in degradation.items():
                    current_peak = result.impact_observed.get(f"{metric}_peak", 0)
                    if abs(degradation_value) > abs(current_peak):
                        result.impact_observed[f"{metric}_peak"] = degradation_value
                
                time.sleep(5)  # Monitor every 5 seconds
                
            except Exception as e:
                logger.error(f"Impact monitoring error: {e}")
                break
    
    async def _attempt_recovery(self, experiment: ChaosExperiment, result: ChaosResult):
        """Attempt automatic recovery from chaos action"""
        logger.info(f"Attempting recovery for experiment: {experiment.name}")
        
        # Recovery strategies based on action type
        recovery_strategies = {
            ChaosAction.CPU_STRESS: self._recover_from_cpu_stress,
            ChaosAction.MEMORY_STRESS: self._recover_from_memory_stress,
            ChaosAction.NETWORK_LATENCY: self._recover_from_network_latency,
            ChaosAction.DISK_STRESS: self._recover_from_disk_stress,
            ChaosAction.PROCESS_KILL: self._recover_from_process_kill,
            ChaosAction.SERVICE_SHUTDOWN: self._recover_from_service_shutdown,
        }
        
        recovery_func = recovery_strategies.get(experiment.action)
        if recovery_func:
            await recovery_func(experiment)
        else:
            logger.warning(f"No recovery strategy defined for {experiment.action.value}")
    
    async def _measure_recovery_time(self, experiment: ChaosExperiment, baseline: Dict[str, float]) -> float:
        """Measure time to full system recovery"""
        start_time = time.time()
        recovery_threshold = 0.1  # 10% deviation from baseline
        
        while True:
            current_metrics = await self._collect_baseline_metrics(experiment.target_service)
            
            # Check if system has recovered
            fully_recovered = True
            for metric, baseline_value in baseline.items():
                if metric in current_metrics:
                    current_value = current_metrics[metric]
                    deviation = abs(current_value - baseline_value) / baseline_value if baseline_value > 0 else 0
                    if deviation > recovery_threshold:
                        fully_recovered = False
                        break
            
            if fully_recovered:
                recovery_time = time.time() - start_time
                logger.info(f"System recovered in {recovery_time:.2f} seconds")
                return recovery_time
            
            # Timeout after 1 hour
            if time.time() - start_time > 3600:
                logger.warning("Recovery timeout reached")
                return 3600.0
            
            time.sleep(10)  # Check every 10 seconds
    
    def _generate_observations(self, experiment: ChaosExperiment, result: ChaosResult) -> List[str]:
        """Generate observations from experiment results"""
        observations = []
        
        # Performance degradation observations
        max_degradation = max(result.performance_degradation.values()) if result.performance_degradation else 0
        if max_degradation > 50:
            observations.append(f"Severe performance degradation detected ({max_degradation:.1f}%)")
        elif max_degradation > 20:
            observations.append(f"Significant performance impact observed ({max_degradation:.1f}%)")
        elif max_degradation > 5:
            observations.append(f"Moderate performance impact detected ({max_degradation:.1f}%)")
        else:
            observations.append("Minimal performance impact observed")
        
        # Error observations
        if result.error_count > 10:
            observations.append(f"High error rate during experiment ({result.error_count} errors)")
        elif result.error_count > 0:
            observations.append(f"Some errors detected during experiment ({result.error_count} errors)")
        
        # Recovery observations
        if result.recovery_successful:
            observations.append("System recovered successfully after chaos action")
        else:
            observations.append("System recovery incomplete or failed")
        
        return observations
    
    def _generate_recommendations(self, experiment: ChaosExperiment, result: ChaosResult) -> List[str]:
        """Generate recommendations based on experiment results"""
        recommendations = []
        
        # Performance recommendations
        max_degradation = max(result.performance_degradation.values()) if result.performance_degradation else 0
        if max_degradation > 50:
            recommendations.append("Consider implementing circuit breakers and graceful degradation")
            recommendations.append("Review infrastructure capacity and scalability plans")
        elif max_degradation > 20:
            recommendations.append("Implement better performance monitoring and alerting")
            recommendations.append("Consider caching strategies for critical operations")
        
        # Error handling recommendations
        if result.error_count > 5:
            recommendations.append("Improve error handling and retry mechanisms")
            recommendations.append("Implement fallback strategies for critical dependencies")
        
        # Recovery recommendations
        if not result.recovery_successful:
            recommendations.append("Develop automated recovery procedures")
            recommendations.append("Implement health checks and monitoring for quick detection")
        
        # Specific recommendations based on action type
        action_recommendations = {
            ChaosAction.CPU_STRESS: [
                "Consider implementing CPU usage monitoring and alerting",
                "Optimize CPU-intensive operations and consider parallel processing"
            ],
            ChaosAction.MEMORY_STRESS: [
                "Implement memory leak detection and monitoring",
                "Consider memory pooling and garbage collection optimization"
            ],
            ChaosAction.NETWORK_LATENCY: [
                "Implement client-side timeout handling",
                "Consider CDN and edge caching strategies"
            ],
            ChaosAction.DATABASE_CONNECTION_LOSS: [
                "Implement connection pooling and retry logic",
                "Consider database replication and failover strategies"
            ]
        }
        
        recommendations.extend(action_recommendations.get(experiment.action, []))
        
        return recommendations
    
    def _reschedule_experiment(self, experiment: ChaosExperiment):
        """Reschedule continuous experiments"""
        experiment.scheduled_at = datetime.utcnow() + timedelta(hours=24)  # Daily
        experiment.status = ExperimentStatus.SCHEDULED
        logger.info(f"Rescheduled continuous experiment: {experiment.name}")
    
    # Chaos Action Implementations
    
    async def _kill_pod(self, experiment: ChaosExperiment, result: ChaosResult):
        """Simulate pod killing (for containerized environments)"""
        logger.info(f"Simulating pod kill for: {experiment.target_service}")
        # In production, would use Kubernetes API to kill pods
        await asyncio.sleep(30)  # Simulate chaos duration
    
    async def _stress_cpu(self, experiment: ChaosExperiment, result: ChaosResult):
        """Stress CPU usage"""
        def cpu_stress_worker():
            end_time = time.time() + experiment.duration
            while time.time() < end_time:
                # CPU intensive operation
                sum(range(1000000))
        
        threads = []
        for _ in range(4):  # Use 4 threads for CPU stress
            thread = threading.Thread(target=cpu_stress_worker)
            thread.start()
            threads.append(thread)
        
        await asyncio.sleep(experiment.duration)
        
        # Join threads
        for thread in threads:
            thread.join()
    
    async def _stress_memory(self, experiment: ChaosExperiment, result: ChaosResult):
        """Stress memory usage"""
        memory_hog = []
        chunk_size = 1024 * 1024  # 1MB chunks
        
        end_time = time.time() + experiment.duration
        while time.time() < end_time:
            try:
                # Allocate memory chunks
                memory_hog.append(bytearray(chunk_size))
                time.sleep(0.1)
            except MemoryError:
                logger.warning("Memory allocation failed - system memory pressure")
                break
    
    async def _add_network_latency(self, experiment: ChaosExperiment, result: ChaosResult):
        """Add network latency"""
        logger.info(f"Adding network latency to: {experiment.target_service}")
        # In production, would use tc (traffic control) or similar tools
        await asyncio.sleep(experiment.duration)
    
    async def _add_packet_loss(self, experiment: ChaosExperiment, result: ChaosResult):
        """Simulate packet loss"""
        logger.info(f"Simulating packet loss for: {experiment.target_service}")
        # In production, would configure network rules
        await asyncio.sleep(experiment.duration)
    
    async def _stress_disk(self, experiment: ChaosExperiment, result: ChaosResult):
        """Stress disk I/O"""
        def disk_stress_worker():
            end_time = time.time() + experiment.duration
            temp_file = "/tmp/chaos_stress_file"
            
            while time.time() < end_time:
                try:
                    with open(temp_file, "w") as f:
                        # Write data rapidly
                        f.write("x" * 1024 * 1024)  # 1MB write
                    with open(temp_file, "r") as f:
                        f.read()  # Read it back
                    os.remove(temp_file)
                except:
                    break
        
        # Run disk stress
        disk_stress_worker()
    
    async def _kill_process(self, experiment: ChaosExperiment, result: ChaosResult):
        """Kill random processes"""
        try:
            # Get list of processes (excluding system processes)
            processes = [p for p in psutil.process_iter(['pid', 'name']) 
                        if p.info['name'] not in ['systemd', 'init', 'kernel']]
            
            if processes:
                # Kill a random non-critical process
                victim = random.choice(processes)
                victim.terminate()
                logger.info(f"Killed process: {victim.info['name']} (PID: {victim.info['pid']})")
                
                await asyncio.sleep(min(experiment.duration, 30))  # Keep killed for up to 30 seconds
                
                # Attempt recovery
                try:
                    victim.start_new_process()  # This is hypothetical
                except:
                    pass  # Recovery not always possible
        except Exception as e:
            logger.error(f"Process kill failed: {e}")
    
    async def _shutdown_service(self, experiment: ChaosExperiment, result: ChaosResult):
        """Shutdown a service"""
        logger.info(f"Shutting down service: {experiment.target_service}")
        # In production, would use service management commands
        await asyncio.sleep(min(experiment.duration, 60))  # Keep down for up to 1 minute
        # Service would be automatically restarted by service manager
    
    async def _simulate_db_connection_loss(self, experiment: ChaosExperiment, result: ChaosResult):
        """Simulate database connection loss"""
        logger.info("Simulating database connection loss")
        # In production, would close database connections or simulate network issues
        await asyncio.sleep(experiment.duration)
    
    async def _simulate_rate_limiting(self, experiment: ChaosExperiment, result: ChaosResult):
        """Simulate API rate limiting"""
        logger.info("Simulating API rate limiting")
        # Would implement rate limiting logic
        await asyncio.sleep(experiment.duration)
    
    # Recovery Implementations
    
    async def _recover_from_cpu_stress(self, experiment: ChaosExperiment):
        """Recover from CPU stress"""
        logger.info("Recovering from CPU stress")
        # CPU stress is naturally limited by duration
    
    async def _recover_from_memory_stress(self, experiment: ChaosExperiment):
        """Recover from memory stress"""
        logger.info("Recovering from memory stress")
        # Force garbage collection
        import gc
        gc.collect()
    
    async def _recover_from_network_latency(self, experiment: ChaosExperiment):
        """Recover from network latency"""
        logger.info("Recovering from network latency")
        # Network latency is naturally limited by duration
    
    async def _recover_from_disk_stress(self, experiment: ChaosExperiment):
        """Recover from disk stress"""
        logger.info("Recovering from disk stress")
        # Disk stress is naturally limited by duration
    
    async def _recover_from_process_kill(self, experiment: ChaosExperiment):
        """Recover from process kill"""
        logger.info("Recovering from process kill")
        # Process recovery depends on process type
    
    async def _recover_from_service_shutdown(self, experiment: ChaosExperiment):
        """Recover from service shutdown"""
        logger.info("Recovering from service shutdown")
        # Service manager should automatically restart
    
    def get_experiment_results(self, experiment_id: str) -> Optional[ChaosResult]:
        """Get experiment results"""
        return self.active_experiments.get(experiment_id)
    
    def list_experiments(self) -> List[Dict[str, Any]]:
        """List all experiments"""
        return [
            {
                "id": exp.id,
                "name": exp.name,
                "action": exp.action.value,
                "severity": exp.severity.value,
                "status": exp.status.value,
                "target_service": exp.target_service,
                "duration": exp.duration
            }
            for exp in self.experiments.values()
        ]

# Export main classes
__all__ = [
    'ChaosOrchestrator',
    'ChaosExperiment',
    'ChaosResult',
    'ChaosAction',
    'Severity',
    'ExperimentStatus'
]