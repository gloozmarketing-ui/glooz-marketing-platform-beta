"""
GLOOZ Admin System - Multi-Tenant Datenbank-Modelle
===================================================

Erweiterte Datenbank-Schemata für umfassende Admin-Funktionalität
mit Multi-Tenant-Architektur, Revenue-Tracking und System-Monitoring.
"""

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Float, ForeignKey, Enum, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
import uuid

Base = declarative_base()

class AdminRoleEnum(str, enum.Enum):
    """Admin-Rollen für Multi-Tenant-System"""
    SUPER_ADMIN = "super_admin"
    TENANT_ADMIN = "tenant_admin"
    FINANCIAL_ADMIN = "financial_admin"
    TECHNICAL_ADMIN = "technical_admin"
    SUPPORT_ADMIN = "support_admin"
    ANALYTICS_ADMIN = "analytics_admin"

class TenantStatus(str, enum.Enum):
    """Status für Tenant-Management"""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    TERMINATED = "terminated"
    TRIAL = "trial"
    PAUSED = "paused"

class DeploymentStatus(str, enum.Enum):
    """Deployment-Status für Rollback-Mechanismen"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLBACK = "rollback"
    ROLLED_BACK = "rolled_back"

class AdminUser(Base):
    """Erweiterte Admin-User-Modelle mit Multi-Tenant-Support"""
    __tablename__ = "admin_users"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    
    # Multi-Tenant-Felder
    tenant_id = Column(String, ForeignKey("tenants.tenant_id"), nullable=True)
    role = Column(Enum(AdminRoleEnum), nullable=False, default=AdminRoleEnum.TENANT_ADMIN)
    
    # Admin-spezifische Felder
    full_name = Column(String, nullable=False)
    department = Column(String, nullable=True)
    permissions = Column(JSON, default=list)
    last_login = Column(DateTime(timezone=True), nullable=True)
    login_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=True)
    
    # Audit-Felder
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_by = Column(String, nullable=True)
    updated_by = Column(String, nullable=True)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="admin_users")
    audit_logs = relationship("AdminAuditLog", back_populates="admin_user")
    actions = relationship("AdminAction", back_populates="admin_user")

class Tenant(Base):
    """Multi-Tenant-Management für GLOOZ-Plattform"""
    __tablename__ = "tenants"
    
    # Basis-Tenant-Informationen
    tenant_id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    company_name = Column(String, nullable=False)
    domain = Column(String, unique=True, index=True, nullable=True)
    subdomain = Column(String, unique=True, index=True, nullable=True)
    
    # Status und Lifecycle-Management
    status = Column(Enum(TenantStatus), default=TenantStatus.TRIAL)
    subscription_plan = Column(String, default="trial")
    billing_cycle = Column(String, default="monthly")
    
    # Revenue-Tracking (erweitert)
    total_revenue = Column(Float, default=0.0)
    monthly_recurring_revenue = Column(Float, default=0.0)
    lifetime_value = Column(Float, default=0.0)
    churn_rate = Column(Float, default=0.0)
    acquisition_cost = Column(Float, default=0.0)
    
    # Customer-Segmentierung
    customer_segment = Column(String, nullable=True)  # Enterprise, Startup, SMB, Agency
    industry = Column(String, nullable=True)
    company_size = Column(String, nullable=True)
    geographic_region = Column(String, nullable=True)
    
    # Erweiterte Metriken
    user_count = Column(Integer, default=1)
    campaign_count = Column(Integer, default=0)
    asset_count = Column(Integer, default=0)
    api_calls_monthly = Column(Integer, default=0)
    storage_used_mb = Column(Integer, default=0)
    
    # System-Integration
    stripe_customer_id = Column(String, nullable=True)
    config_data = Column(JSON, default=dict)
    custom_branding = Column(JSON, default=dict)
    
    # Audit-Felder
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    trial_ends_at = Column(DateTime(timezone=True), nullable=True)
    subscription_ends_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    admin_users = relationship("AdminUser", back_populates="tenant")
    revenues = relationship("RevenueTracking", back_populates="tenant")
    metrics = relationship("SystemMetrics", back_populates="tenant")
    deployments = relationship("DeploymentHistory", back_populates="tenant")

class RevenueTracking(Base):
    """Erweiterte Revenue-Analytics und Forecasting"""
    __tablename__ = "revenue_tracking"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, ForeignKey("tenants.tenant_id"), nullable=False)
    
    # Revenue-Details
    amount = Column(Float, nullable=False)
    currency = Column(String, default="USD")
    revenue_type = Column(String, nullable=False)  # subscription, one_time, upgrade, downgrade
    
    # Zeitraum und Kontext
    billing_period_start = Column(DateTime(timezone=True), nullable=False)
    billing_period_end = Column(DateTime(timezone=True), nullable=False)
    payment_date = Column(DateTime(timezone=True), nullable=True)
    
    # Erweiterte Metriken
    gross_revenue = Column(Float, nullable=False)
    net_revenue = Column(Float, nullable=False)
    fees = Column(Float, default=0.0)
    tax_amount = Column(Float, default=0.0)
    
    # Customer-Lifecycle
    customer_lifetime_value = Column(Float, default=0.0)
    acquisition_channel = Column(String, nullable=True)
    conversion_source = Column(String, nullable=True)
    
    # Metadaten
    external_transaction_id = Column(String, nullable=True)
    payment_method = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    tenant = relationship("Tenant", back_populates="revenues")

class SystemMetrics(Base):
    """Erweiterte System-Monitoring und Performance-Metriken"""
    __tablename__ = "system_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, ForeignKey("tenants.tenant_id"), nullable=True)  # null für globale Metriken
    
    # Zeitstempel und Aggregation
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    aggregation_period = Column(String, default="hourly")  # hourly, daily, weekly, monthly
    
    # System-Performance
    cpu_usage_percent = Column(Float, default=0.0)
    memory_usage_percent = Column(Float, default=0.0)
    disk_usage_percent = Column(Float, default=0.0)
    network_io_mbps = Column(Float, default=0.0)
    
    # GPU-Optimierung (spezifisch für GLOOZ)
    gpu_utilization_percent = Column(Float, default=0.0)
    gpu_memory_usage_percent = Column(Float, default=0.0)
    active_gpu_jobs = Column(Integer, default=0)
    gpu_queue_depth = Column(Integer, default=0)
    
    # API-Performance
    api_response_time_ms = Column(Float, default=0.0)
    api_requests_per_second = Column(Float, default=0.0)
    api_error_rate_percent = Column(Float, default=0.0)
    cache_hit_rate_percent = Column(Float, default=0.0)
    
    # Business-Metriken
    active_users = Column(Integer, default=0)
    active_campaigns = Column(Integer, default=0)
    assets_generated = Column(Integer, default=0)
    conversion_rate_percent = Column(Float, default=0.0)
    
    # Erweiterte Metriken
    custom_metrics = Column(JSON, default=dict)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    tenant = relationship("Tenant", back_populates="metrics")

class DeploymentHistory(Base):
    """Deployment-Tracking für automatisierte Rollback-Mechanismen"""
    __tablename__ = "deployment_history"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, ForeignKey("tenants.tenant_id"), nullable=True)
    
    # Deployment-Details
    deployment_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    version = Column(String, nullable=False)
    environment = Column(String, nullable=False)  # dev, staging, production
    deployment_type = Column(String, nullable=False)  # full, partial, rollback
    
    # Status und Timing
    status = Column(Enum(DeploymentStatus), default=DeploymentStatus.PENDING)
    started_at = Column(DateTime(timezone=True), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    
    # Rollback-Informationen
    rollback_required = Column(Boolean, default=False)
    rollback_reason = Column(Text, nullable=True)
    previous_version = Column(String, nullable=True)
    rollback_completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Deployment-Details
    changes_summary = Column(Text, nullable=True)
    affected_services = Column(JSON, default=list)
    deployment_notes = Column(Text, nullable=True)
    deployed_by = Column(String, nullable=False)
    
    # Metadaten
    deployment_metadata = Column(JSON, default=dict)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    tenant = relationship("Tenant", back_populates="deployments")

class AdminAuditLog(Base):
    """Umfassendes Audit-Logging für Compliance und Security"""
    __tablename__ = "admin_audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    admin_user_id = Column(Integer, ForeignKey("admin_users.id"), nullable=False)
    
    # Action-Details
    action_type = Column(String, nullable=False)  # create, read, update, delete, login, logout
    resource_type = Column(String, nullable=False)  # user, tenant, campaign, etc.
    resource_id = Column(String, nullable=True)
    
    # Request-Details
    ip_address = Column(String, nullable=True)
    user_agent = Column(Text, nullable=True)
    request_method = Column(String, nullable=True)
    endpoint = Column(String, nullable=True)
    
    # Response-Details
    status_code = Column(Integer, nullable=True)
    response_time_ms = Column(Integer, nullable=True)
    
    # Audit-Details
    old_values = Column(JSON, nullable=True)
    new_values = Column(JSON, nullable=True)
    changes_summary = Column(Text, nullable=True)
    
    # Compliance
    compliance_tags = Column(JSON, default=list)
    data_classification = Column(String, nullable=True)  # public, internal, confidential, restricted
    
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    admin_user = relationship("AdminUser", back_populates="audit_logs")

class AdminAction(Base):
    """Erweiterte Admin-Aktionen für bessere Nachverfolgung"""
    __tablename__ = "admin_actions"
    
    id = Column(Integer, primary_key=True, index=True)
    admin_user_id = Column(Integer, ForeignKey("admin_users.id"), nullable=False)
    
    # Action-Informationen
    action_name = Column(String, nullable=False)
    action_category = Column(String, nullable=False)  # user_management, billing, analytics, etc.
    action_description = Column(Text, nullable=True)
    
    # Priorität und Status
    priority = Column(String, default="medium")  # low, medium, high, critical
    status = Column(String, default="pending")  # pending, in_progress, completed, failed, cancelled
    
    # Zeitplanung
    scheduled_at = Column(DateTime(timezone=True), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Ergebnis und Feedback
    success = Column(Boolean, default=False)
    error_message = Column(Text, nullable=True)
    result_summary = Column(Text, nullable=True)
    feedback_rating = Column(Integer, nullable=True)  # 1-5 stars
    
    # Zusätzliche Daten
    action_data = Column(JSON, default=dict)
    tags = Column(JSON, default=list)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    admin_user = relationship("AdminUser", back_populates="actions")

# Indizes für Performance-Optimierung
Base.metadata.create_all(bind=engine)

# Zusätzliche Indizes für bessere Performance
from sqlalchemy import Index

Index('idx_admin_users_tenant_role', AdminUser.tenant_id, AdminUser.role)
Index('idx_tenant_status_subscription', Tenant.status, Tenant.subscription_plan)
Index('idx_revenue_tracking_tenant_period', RevenueTracking.tenant_id, RevenueTracking.billing_period_start)
Index('idx_system_metrics_timestamp_tenant', SystemMetrics.timestamp, SystemMetrics.tenant_id)
Index('idx_deployment_history_status_env', DeploymentHistory.status, DeploymentHistory.environment)
Index('idx_audit_logs_admin_timestamp', AdminAuditLog.admin_user_id, AdminAuditLog.timestamp)
Index('idx_admin_actions_status_category', AdminAction.status, AdminAction.action_category)