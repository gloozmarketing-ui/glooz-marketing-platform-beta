"""
GLOOZ Admin System - Umfassende API-Routes
==========================================

Erweiterte FastAPI-Endpunkte für vollständige Admin-Funktionalität
mit Multi-Tenant-Support, Revenue-Analytics, System-Monitoring
und automatisierter Deployment-Management.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import asyncio
import logging

from .models import (
    AdminUser, Tenant, RevenueTracking, SystemMetrics, 
    DeploymentHistory, AdminAuditLog, AdminAction,
    AdminRoleEnum, TenantStatus, DeploymentStatus
)
from .services import AdminService
from .security import AdminSecurity
from .monitoring import AdminMonitoring

# Router und Security
admin_router = APIRouter(prefix="/admin", tags=["admin"])
security = HTTPBearer()

logger = logging.getLogger(__name__)

# =============================================================================
# AUTHENTICATION & AUTHORIZATION ENDPOINTS
# =============================================================================

@admin_router.post("/auth/login")
async def admin_login(
    credentials: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(lambda: None)  # Wird durch Dependency ersetzt
):
    """Admin-Login mit erweiterten Security-Features"""
    try:
        admin_service = AdminService()
        result = await admin_service.admin_login(
            email=credentials.get("email"),
            password=credentials.get("password"),
            ip_address="127.0.0.1",  # Wird aus Request extrahiert
            user_agent="Admin-Dashboard"
        )
        
        # Background-Task für Audit-Logging
        background_tasks.add_task(
            admin_service.log_admin_action,
            admin_user_id=result.get("user_id"),
            action_type="login",
            resource_type="admin_session",
            details={"login_method": "email_password"}
        )
        
        return {
            "success": True,
            "data": {
                "access_token": result.get("access_token"),
                "refresh_token": result.get("refresh_token"),
                "expires_in": 3600,
                "user": result.get("user_info"),
                "permissions": result.get("permissions"),
                "tenant_info": result.get("tenant_info")
            }
        }
    except Exception as e:
        logger.error(f"Admin login failed: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid credentials")

@admin_router.post("/auth/verify")
async def verify_admin_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(lambda: None)
):
    """Token-Verifikation für Admin-Sessions"""
    try:
        admin_security = AdminSecurity()
        payload = admin_security.verify_token(credentials.credentials)
        
        if not payload or payload.get("role") not in [role.value for role in AdminRoleEnum]:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        return {
            "success": True,
            "data": {
                "user_id": payload.get("user_id"),
                "email": payload.get("email"),
                "role": payload.get("role"),
                "tenant_id": payload.get("tenant_id"),
                "permissions": payload.get("permissions", [])
            }
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail="Token verification failed")

# =============================================================================
# TENANT MANAGEMENT ENDPOINTS
# =============================================================================

@admin_router.get("/tenants")
async def get_tenants(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: Optional[TenantStatus] = Query(None),
    segment: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(lambda: None)
):
    """Paginierte Tenant-Liste mit erweiterten Filtern"""
    try:
        admin_service = AdminService()
        result = await admin_service.get_tenants(
            page=page,
            size=size,
            status=status,
            segment=segment,
            search=search
        )
        
        return {
            "success": True,
            "data": result,
            "pagination": {
                "page": page,
                "size": size,
                "total": result.get("total", 0),
                "pages": (result.get("total", 0) + size - 1) // size
            }
        }
    except Exception as e:
        logger.error(f"Failed to fetch tenants: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch tenants")

@admin_router.get("/tenants/{tenant_id}")
async def get_tenant_details(
    tenant_id: str,
    db: Session = Depends(lambda: None)
):
    """Detaillierte Tenant-Informationen"""
    try:
        admin_service = AdminService()
        result = await admin_service.get_tenant_details(tenant_id)
        
        if not result:
            raise HTTPException(status_code=404, detail="Tenant not found")
        
        return {
            "success": True,
            "data": result
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch tenant details: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch tenant details")

@admin_router.post("/tenants")
async def create_tenant(
    tenant_data: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(lambda: None)
):
    """Tenant-Erstellung mit vollständiger Initialisierung"""
    try:
        admin_service = AdminService()
        result = await admin_service.create_tenant(tenant_data)
        
        # Background-Tasks für Initialisierung
        background_tasks.add_task(
            admin_service.initialize_tenant_resources,
            tenant_id=result.get("tenant_id")
        )
        
        background_tasks.add_task(
            admin_service.log_admin_action,
            admin_user_id="system",
            action_type="create",
            resource_type="tenant",
            resource_id=result.get("tenant_id"),
            details={"company_name": tenant_data.get("company_name")}
        )
        
        return {
            "success": True,
            "data": result,
            "message": "Tenant created successfully"
        }
    except Exception as e:
        logger.error(f"Failed to create tenant: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create tenant")

@admin_router.put("/tenants/{tenant_id}")
async def update_tenant(
    tenant_id: str,
    tenant_data: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(lambda: None)
):
    """Tenant-Update mit Audit-Logging"""
    try:
        admin_service = AdminService()
        result = await admin_service.update_tenant(tenant_id, tenant_data)
        
        background_tasks.add_task(
            admin_service.log_admin_action,
            admin_user_id="admin",  # Wird aus Token extrahiert
            action_type="update",
            resource_type="tenant",
            resource_id=tenant_id,
            details=tenant_data
        )
        
        return {
            "success": True,
            "data": result,
            "message": "Tenant updated successfully"
        }
    except Exception as e:
        logger.error(f"Failed to update tenant: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update tenant")

@admin_router.delete("/tenants/{tenant_id}")
async def delete_tenant(
    tenant_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(lambda: None)
):
    """Tenant-Löschung mit Soft-Delete und Rollback-Option"""
    try:
        admin_service = AdminService()
        result = await admin_service.delete_tenant(tenant_id)
        
        # Rollback-Mechanismus (30 Tage)
        rollback_deadline = datetime.now() + timedelta(days=30)
        
        background_tasks.add_task(
            admin_service.schedule_tenant_purge,
            tenant_id=tenant_id,
            purge_date=rollback_deadline
        )
        
        background_tasks.add_task(
            admin_service.log_admin_action,
            admin_user_id="admin",
            action_type="delete",
            resource_type="tenant",
            resource_id=tenant_id,
            details={"rollback_deadline": rollback_deadline.isoformat()}
        )
        
        return {
            "success": True,
            "data": {
                "tenant_id": tenant_id,
                "status": "scheduled_for_deletion",
                "rollback_deadline": rollback_deadline.isoformat(),
                "message": f"Tenant will be permanently deleted on {rollback_deadline.date()}"
            }
        }
    except Exception as e:
        logger.error(f"Failed to delete tenant: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete tenant")

@admin_router.post("/tenants/{tenant_id}/suspend")
async def suspend_tenant(
    tenant_id: str,
    suspension_data: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(lambda: None)
):
    """Tenant-Suspension mit automatischer Benachrichtigung"""
    try:
        admin_service = AdminService()
        result = await admin_service.suspend_tenant(
            tenant_id=tenant_id,
            reason=suspension_data.get("reason"),
            duration_days=suspension_data.get("duration_days")
        )
        
        # Benachrichtigungen versenden
        background_tasks.add_task(
            admin_service.send_suspension_notification,
            tenant_id=tenant_id,
            reason=suspension_data.get("reason")
        )
        
        return {
            "success": True,
            "data": result,
            "message": "Tenant suspended successfully"
        }
    except Exception as e:
        logger.error(f"Failed to suspend tenant: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to suspend tenant")

# =============================================================================
# REVENUE & ANALYTICS ENDPOINTS
# =============================================================================

@admin_router.get("/revenue/dashboard")
async def get_revenue_dashboard(
    period: str = Query("monthly", regex="^(daily|weekly|monthly|quarterly|yearly)$"),
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(lambda: None)
):
    """Revenue-Dashboard mit erweiterten Analytics"""
    try:
        admin_service = AdminService()
        result = await admin_service.get_revenue_dashboard(
            period=period,
            tenant_id=tenant_id
        )
        
        return {
            "success": True,
            "data": result,
            "period": period,
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to fetch revenue dashboard: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch revenue dashboard")

@admin_router.get("/revenue/forecast")
async def get_revenue_forecast(
    months: int = Query(12, ge=1, le=24),
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(lambda: None)
):
    """Revenue-Forecasting mit Machine Learning"""
    try:
        admin_service = AdminService()
        result = await admin_service.generate_revenue_forecast(
            months=months,
            tenant_id=tenant_id
        )
        
        return {
            "success": True,
            "data": result,
            "forecast_period": f"{months} months",
            "confidence_level": result.get("confidence_level", 0.85),
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to generate revenue forecast: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate revenue forecast")

@admin_router.get("/revenue/segments")
async def get_revenue_by_segments(
    db: Session = Depends(lambda: None)
):
    """Revenue-Analyse nach Kundensegmenten"""
    try:
        admin_service = AdminService()
        result = await admin_service.get_revenue_by_segments()
        
        return {
            "success": True,
            "data": result,
            "segments": [
                {
                    "segment": "Enterprise",
                    "revenue": result.get("enterprise_revenue", 0),
                    "customers": result.get("enterprise_customers", 0),
                    "avg_ltv": result.get("enterprise_ltv", 0),
                    "growth_rate": result.get("enterprise_growth", 0)
                },
                {
                    "segment": "Tech Startups",
                    "revenue": result.get("startup_revenue", 0),
                    "customers": result.get("startup_customers", 0),
                    "avg_ltv": result.get("startup_ltv", 0),
                    "growth_rate": result.get("startup_growth", 0)
                },
                {
                    "segment": "Small Businesses",
                    "revenue": result.get("smb_revenue", 0),
                    "customers": result.get("smb_customers", 0),
                    "avg_ltv": result.get("smb_ltv", 0),
                    "growth_rate": result.get("smb_growth", 0)
                },
                {
                    "segment": "Agencies",
                    "revenue": result.get("agency_revenue", 0),
                    "customers": result.get("agency_customers", 0),
                    "avg_ltv": result.get("agency_ltv", 0),
                    "growth_rate": result.get("agency_growth", 0)
                }
            ]
        }
    except Exception as e:
        logger.error(f"Failed to fetch revenue segments: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch revenue segments")

@admin_router.get("/analytics/churn-analysis")
async def get_churn_analysis(
    period_days: int = Query(30, ge=7, le=365),
    db: Session = Depends(lambda: None)
):
    """Churn-Analyse mit Predictive Analytics"""
    try:
        admin_service = AdminService()
        result = await admin_service.get_churn_analysis(period_days=period_days)
        
        return {
            "success": True,
            "data": result,
            "analysis_period": f"{period_days} days",
            "risk_tenants": result.get("high_risk_tenants", []),
            "retention_strategies": result.get("recommended_strategies", [])
        }
    except Exception as e:
        logger.error(f"Failed to perform churn analysis: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to perform churn analysis")

# =============================================================================
# SYSTEM MONITORING ENDPOINTS
# =============================================================================

@admin_router.get("/monitoring/system-health")
async def get_system_health(
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(lambda: None)
):
    """Umfassendes System-Health-Monitoring"""
    try:
        monitoring = AdminMonitoring()
        result = await monitoring.get_system_health(tenant_id=tenant_id)
        
        return {
            "success": True,
            "data": result,
            "timestamp": datetime.now().isoformat(),
            "status": "healthy" if result.get("overall_status") == "healthy" else "degraded"
        }
    except Exception as e:
        logger.error(f"Failed to fetch system health: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch system health")

@admin_router.get("/monitoring/performance")
async def get_performance_metrics(
    period: str = Query("hourly", regex="^(realtime|hourly|daily|weekly)$"),
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(lambda: None)
):
    """Performance-Metriken mit GPU-Optimierung"""
    try:
        monitoring = AdminMonitoring()
        result = await monitoring.get_performance_metrics(
            period=period,
            tenant_id=tenant_id
        )
        
        return {
            "success": True,
            "data": result,
            "period": period,
            "metrics_included": [
                "cpu_usage", "memory_usage", "gpu_utilization",
                "api_response_times", "cache_performance", "throughput"
            ]
        }
    except Exception as e:
        logger.error(f"Failed to fetch performance metrics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch performance metrics")

@admin_router.get("/monitoring/alerts")
async def get_system_alerts(
    severity: Optional[str] = Query(None, regex="^(critical|high|medium|low)$"),
    resolved: bool = Query(False),
    db: Session = Depends(lambda: None)
):
    """System-Alerts und Notifications"""
    try:
        monitoring = AdminMonitoring()
        result = await monitoring.get_system_alerts(
            severity=severity,
            resolved=resolved
        )
        
        return {
            "success": True,
            "data": result,
            "alert_summary": {
                "total": len(result),
                "critical": len([a for a in result if a.get("severity") == "critical"]),
                "high": len([a for a in result if a.get("severity") == "high"]),
                "medium": len([a for a in result if a.get("severity") == "medium"]),
                "low": len([a for a in result if a.get("severity") == "low"])
            }
        }
    except Exception as e:
        logger.error(f"Failed to fetch system alerts: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch system alerts")

@admin_router.post("/monitoring/alerts/{alert_id}/resolve")
async def resolve_alert(
    alert_id: str,
    resolution_data: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(lambda: None)
):
    """Alert-Auflösung mit Follow-up-Aktionen"""
    try:
        monitoring = AdminMonitoring()
        result = await monitoring.resolve_alert(
            alert_id=alert_id,
            resolution_notes=resolution_data.get("notes"),
            resolved_by="admin"  # Wird aus Token extrahiert
        )
        
        # Follow-up-Aktionen
        if result.get("requires_followup"):
            background_tasks.add_task(
                monitoring.schedule_followup_actions,
                alert_id=alert_id,
                followup_actions=resolution_data.get("followup_actions", [])
            )
        
        return {
            "success": True,
            "data": result,
            "message": "Alert resolved successfully"
        }
    except Exception as e:
        logger.error(f"Failed to resolve alert: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to resolve alert")

# =============================================================================
# DEPLOYMENT MANAGEMENT ENDPOINTS
# =============================================================================

@admin_router.get("/deployments")
async def get_deployments(
    status: Optional[DeploymentStatus] = Query(None),
    environment: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(lambda: None)
):
    """Deployment-Historie mit erweiterten Filtern"""
    try:
        admin_service = AdminService()
        result = await admin_service.get_deployment_history(
            status=status,
            environment=environment,
            limit=limit
        )
        
        return {
            "success": True,
            "data": result,
            "summary": {
                "total": len(result),
                "successful": len([d for d in result if d.get("status") == "success"]),
                "failed": len([d for d in result if d.get("status") == "failed"]),
                "in_progress": len([d for d in result if d.get("status") == "in_progress"])
            }
        }
    except Exception as e:
        logger.error(f"Failed to fetch deployments: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch deployments")

@admin_router.post("/deployments")
async def create_deployment(
    deployment_data: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(lambda: None)
):
    """Deployment-Erstellung mit automatisierter Validierung"""
    try:
        admin_service = AdminService()
        
        # Pre-Deployment-Validierung
        validation_result = await admin_service.validate_deployment(deployment_data)
        if not validation_result.get("valid"):
            raise HTTPException(
                status_code=400, 
                detail=f"Deployment validation failed: {validation_result.get('errors')}"
            )
        
        result = await admin_service.create_deployment(deployment_data)
        
        # Automatisierter Deployment-Prozess
        background_tasks.add_task(
            admin_service.execute_deployment,
            deployment_id=result.get("deployment_id"),
            deployment_data=deployment_data
        )
        
        return {
            "success": True,
            "data": result,
            "validation": validation_result,
            "message": "Deployment created and queued for execution"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create deployment: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create deployment")

@admin_router.post("/deployments/{deployment_id}/rollback")
async def rollback_deployment(
    deployment_id: str,
    rollback_data: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(lambda: None)
):
    """Automatisiertes Rollback-System"""
    try:
        admin_service = AdminService()
        result = await admin_service.initiate_rollback(
            deployment_id=deployment_id,
            reason=rollback_data.get("reason"),
            target_version=rollback_data.get("target_version")
        )
        
        # Automatisierter Rollback-Prozess
        background_tasks.add_task(
            admin_service.execute_rollback,
            rollback_id=result.get("rollback_id"),
            deployment_id=deployment_id
        )
        
        # Benachrichtigungen
        background_tasks.add_task(
            admin_service.send_rollback_notification,
            deployment_id=deployment_id,
            reason=rollback_data.get("reason")
        )
        
        return {
            "success": True,
            "data": result,
            "message": "Rollback initiated successfully"
        }
    except Exception as e:
        logger.error(f"Failed to initiate rollback: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to initiate rollback")

@admin_router.get("/deployments/health-check")
async def deployment_health_check(
    db: Session = Depends(lambda: None)
):
    """Deployment-Health-Check für aktive Deployments"""
    try:
        admin_service = AdminService()
        result = await admin_service.deployment_health_check()
        
        return {
            "success": True,
            "data": result,
            "overall_status": "healthy" if result.get("healthy_deployments", 0) > 0 else "degraded",
            "recommendations": result.get("recommendations", [])
        }
    except Exception as e:
        logger.error(f"Failed to perform deployment health check: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to perform deployment health check")

# =============================================================================
# AUDIT & COMPLIANCE ENDPOINTS
# =============================================================================

@admin_router.get("/audit/logs")
async def get_audit_logs(
    admin_user_id: Optional[int] = Query(None),
    action_type: Optional[str] = Query(None),
    resource_type: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    db: Session = Depends(lambda: None)
):
    """Audit-Logs mit erweiterten Filtern für Compliance"""
    try:
        admin_service = AdminService()
        result = await admin_service.get_audit_logs(
            admin_user_id=admin_user_id,
            action_type=action_type,
            resource_type=resource_type,
            start_date=start_date,
            end_date=end_date,
            page=page,
            size=size
        )
        
        return {
            "success": True,
            "data": result.get("logs", []),
            "pagination": {
                "page": page,
                "size": size,
                "total": result.get("total", 0),
                "pages": (result.get("total", 0) + size - 1) // size
            },
            "filters_applied": {
                "admin_user_id": admin_user_id,
                "action_type": action_type,
                "resource_type": resource_type,
                "start_date": start_date.isoformat() if start_date else None,
                "end_date": end_date.isoformat() if end_date else None
            }
        }
    except Exception as e:
        logger.error(f"Failed to fetch audit logs: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch audit logs")

@admin_router.get("/audit/compliance-report")
async def get_compliance_report(
    period_days: int = Query(30, ge=1, le=365),
    compliance_framework: Optional[str] = Query(None, regex="^(GDPR|SOC2|ISO27001|CUSTOM)$"),
    db: Session = Depends(lambda: None)
):
    """Compliance-Report für verschiedene Frameworks"""
    try:
        admin_service = AdminService()
        result = await admin_service.generate_compliance_report(
            period_days=period_days,
            framework=compliance_framework
        )
        
        return {
            "success": True,
            "data": result,
            "report_metadata": {
                "period_days": period_days,
                "framework": compliance_framework or "CUSTOM",
                "generated_at": datetime.now().isoformat(),
                "compliance_score": result.get("overall_score", 0)
            }
        }
    except Exception as e:
        logger.error(f"Failed to generate compliance report: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate compliance report")

@admin_router.post("/audit/export")
async def export_audit_data(
    export_request: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(lambda: None)
):
    """Audit-Daten-Export mit verschiedenen Formaten"""
    try:
        admin_service = AdminService()
        result = await admin_service.prepare_audit_export(export_request)
        
        # Background-Task für Export-Generierung
        background_tasks.add_task(
            admin_service.generate_audit_export,
            export_id=result.get("export_id"),
            export_config=export_request
        )
        
        return {
            "success": True,
            "data": result,
            "message": "Audit export queued for generation"
        }
    except Exception as e:
        logger.error(f"Failed to initiate audit export: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to initiate audit export")

# =============================================================================
# BULK OPERATIONS ENDPOINTS
# =============================================================================

@admin_router.post("/bulk/tenants/{action}")
async def bulk_tenant_operations(
    action: str,
    tenant_ids: List[str],
    operation_data: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(lambda: None)
):
    """Bulk-Operationen für Tenant-Management"""
    valid_actions = ["suspend", "activate", "upgrade_plan", "export_data", "archive"]
    
    if action not in valid_actions:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid action. Valid actions: {valid_actions}"
        )
    
    try:
        admin_service = AdminService()
        result = await admin_service.execute_bulk_tenant_operation(
            action=action,
            tenant_ids=tenant_ids,
            operation_data=operation_data
        )
        
        # Background-Task für Bulk-Operation
        background_tasks.add_task(
            admin_service.process_bulk_operation,
            operation_id=result.get("operation_id"),
            action=action,
            tenant_ids=tenant_ids,
            operation_data=operation_data
        )
        
        return {
            "success": True,
            "data": result,
            "message": f"Bulk {action} operation initiated for {len(tenant_ids)} tenants"
        }
    except Exception as e:
        logger.error(f"Failed to execute bulk operation: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to execute bulk operation")

@admin_router.get("/bulk/operations/{operation_id}")
async def get_bulk_operation_status(
    operation_id: str,
    db: Session = Depends(lambda: None)
):
    """Status-Abfrage für Bulk-Operationen"""
    try:
        admin_service = AdminService()
        result = await admin_service.get_bulk_operation_status(operation_id)
        
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        logger.error(f"Failed to fetch bulk operation status: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch bulk operation status")

# =============================================================================
# SYSTEM CONFIGURATION ENDPOINTS
# =============================================================================

@admin_router.get("/config")
async def get_system_config(
    db: Session = Depends(lambda: None)
):
    """System-Konfiguration für Admin-Interface"""
    try:
        admin_service = AdminService()
        result = await admin_service.get_system_config()
        
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        logger.error(f"Failed to fetch system config: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch system config")

@admin_router.put("/config")
async def update_system_config(
    config_data: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(lambda: None)
):
    """System-Konfiguration-Update mit Validierung"""
    try:
        admin_service = AdminService()
        
        # Validierung der Konfigurationsänderungen
        validation_result = await admin_service.validate_config_update(config_data)
        if not validation_result.get("valid"):
            raise HTTPException(
                status_code=400,
                detail=f"Configuration validation failed: {validation_result.get('errors')}"
            )
        
        result = await admin_service.update_system_config(config_data)
        
        # Background-Task für Config-Propagation
        background_tasks.add_task(
            admin_service.propagate_config_changes,
            config_data=config_data
        )
        
        return {
            "success": True,
            "data": result,
            "validation": validation_result,
            "message": "System configuration updated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update system config: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update system config")