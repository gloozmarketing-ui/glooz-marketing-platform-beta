"""
Pipeline Models - Data Pipeline Data Models
Enterprise-grade data models for data pipeline orchestration system
"""

import asyncio
import uuid
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from enum import Enum
import logging

# Logging Configuration
logger = logging.getLogger(__name__)

class PipelineStatus(Enum):
    """Pipeline execution status enumeration"""
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"
    CANCELLED = "cancelled"

class StepType(Enum):
    """Pipeline step type enumeration"""
    EXTRACT = "extract"
    TRANSFORM = "transform"
    LOAD = "load"
    VALIDATE = "validate"
    ROUTE = "route"
    SINK = "sink"

class ExecutionMode(Enum):
    """Pipeline execution mode enumeration"""
    SYNC = "sync"
    ASYNC = "async"
    SCHEDULED = "scheduled"
    EVENT_DRIVEN = "event_driven"

@dataclass
class Pipeline:
    """Pipeline definition"""
    pipeline_id: str
    name: str
    description: Optional[str] = None
    version: str = "1.0.0"
    status: PipelineStatus = PipelineStatus.CREATED
    steps: List['PipelineStep'] = field(default_factory=list)
    triggers: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Pipeline':
        """Create from dictionary"""
        return cls(**data)

@dataclass
class PipelineStep:
    """Individual pipeline step"""
    step_id: str
    name: str
    step_type: StepType
    config: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    timeout: Optional[int] = None
    retry_count: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class PipelineExecution:
    """Pipeline execution record"""
    execution_id: str
    pipeline_id: str
    execution_mode: ExecutionMode
    status: PipelineStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    input_context: Dict[str, Any] = field(default_factory=dict)
    output_context: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None
    step_executions: List['StepExecution'] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class StepExecution:
    """Individual step execution"""
    step_execution_id: str
    step_id: str
    status: PipelineStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    input_data: Any = None
    output_data: Any = None
    error_message: Optional[str] = None
    retry_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class DataSource:
    """Data source configuration"""
    source_id: str
    source_type: str
    connection_config: Dict[str, Any]
    schema: Optional[Dict[str, Any]] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class DataSink:
    """Data sink configuration"""
    sink_id: str
    sink_type: str
    connection_config: Dict[str, Any]
    schema: Optional[Dict[str, Any]] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class WorkflowDefinition:
    """Workflow definition"""
    workflow_id: str
    name: str
    description: Optional[str] = None
    definition: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class ETLJob:
    """ETL job definition"""
    job_id: str
    pipeline_id: str
    job_type: str
    configuration: Dict[str, Any] = field(default_factory=dict)
    schedule: Optional[str] = None
    status: PipelineStatus = PipelineStatus.CREATED
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class DataFlow:
    """Data flow definition"""
    flow_id: str
    source: DataSource
    sink: DataSink
    transformations: List[Dict[str, Any]] = field(default_factory=list)
    validation_rules: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class ExecutionContext:
    """Pipeline execution context"""
    execution_id: str
    pipeline_id: str
    variables: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    started_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

# Exception classes
class DataPipelineError(Exception):
    """Base data pipeline exception"""
    pass

class PipelineExecutionError(DataPipelineError):
    """Raised when pipeline execution fails"""
    pass

class DataValidationError(DataPipelineError):
    """Raised when data validation fails"""
    pass

class PipelineNotFoundError(DataPipelineError):
    """Raised when pipeline is not found"""
    pass

class StepExecutionError(DataPipelineError):
    """Raised when step execution fails"""
    pass