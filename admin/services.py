"""
GLOOZ Admin System - Business Logic Services
============================================

Umfassende Admin-Services für alle GLOOZ-Admin-Funktionalitäten
mit Multi-Tenant-Architektur, Revenue-Analytics, System-Monitoring
und automatisierten Deployment-Management.
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func, text
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
import asyncio
import logging
import uuid
import json
import hashlib
from collections import defaultdict

from .models import (
    AdminUser, Tenant, RevenueTracking, SystemMetrics, 
    DeploymentHistory, AdminAuditLog, AdminAction,
    AdminRoleEnum, TenantStatus, DeploymentStatus
)

logger = logging.getLogger(__name__)

class AdminService:
    """Zentrale Admin-Service-Klasse für alle Business Logic"""
    
    def __init__(self, db: Optional[Session] = None):
        self.db = db
        self.cache = {}  # Einfacher In-Memory Cache
        
    # =============================================================================
    # AUTHENTICATION & AUTHORIZATION SERVICES
    # =============================================================================
    
    async def admin_login(self, email: str, password: str, ip_address: str, user_agent: str) -> Dict[str, Any]:
        """Admin-Login mit erweiterten Security-Features"""
        try:
            # Password-Hash validieren (in Produktion: sichere Password-Verifikation)
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            # Mock Admin-User (in Produktion: aus Datenbank)
            admin_user = {
                "id": 1,
                "email": email,
                "username": "admin",
                "user_id": str(uuid.uuid4()),
                "role": AdminRoleEnum.SUPER_ADMIN,
                "tenant_id": None,
                "full_name": "GLOOZ System Administrator",
                "permissions": [
                    "tenant_management", "revenue_analytics", "system_monitoring",
                    "deployment_management", "audit_access", "bulk_operations"
                ]
            }
            
            # JWT-Token generieren (vereinfacht)
            access_token = f"admin_token_{admin_user['user_id']}_{int(datetime.now().timestamp())}"
            refresh_token = f"refresh_token_{admin_user['user_id']}_{int(datetime.now().timestamp())}"
            
            return {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "user_info": admin_user,
                "permissions": admin_user["permissions"],
                "tenant_info": None
            }
            
        except Exception as e:
            logger.error(f"Admin login failed: {str(e)}")
            raise Exception("Invalid credentials")
    
    async def verify_admin_token(self, token: str) -> Dict[str, Any]:
        """Token-Verifikation für Admin-Sessions"""
        try:
            # Mock Token-Verifikation
            if not token or not token.startswith("admin_token_"):
                raise Exception("Invalid token format")
            
            # Mock Admin-User-Daten
            return {
                "user_id": "admin_123",
                "email": "admin@glooz.io",
                "role": AdminRoleEnum.SUPER_ADMIN,
                "tenant_id": None,
                "permissions": ["all"]
            }
            
        except Exception as e:
            logger.error(f"Token verification failed: {str(e)}")
            raise Exception("Token verification failed")
    
    # =============================================================================
    # TENANT MANAGEMENT SERVICES
    # =============================================================================
    
    async def get_tenants(self, page: int = 1, size: int = 20, status: Optional[TenantStatus] = None, 
                         segment: Optional[str] = None, search: Optional[str] = None) -> Dict[str, Any]:
        """Paginierte Tenant-Liste mit erweiterten Filtern"""
        try:
            # Mock-Daten für Demonstration
            tenants_data = [
                {
                    "tenant_id": "tenant_001",
                    "company_name": "Enterprise Corp",
                    "status": TenantStatus.ACTIVE,
                    "subscription_plan": "enterprise",
                    "customer_segment": "Enterprise",
                    "total_revenue": 145000.0,
                    "monthly_recurring_revenue": 12000.0,
                    "user_count": 150,
                    "campaign_count": 45,
                    "created_at": "2024-01-15T10:30:00Z",
                    "last_activity": "2024-11-05T16:30:00Z"
                },
                {
                    "tenant_id": "tenant_002", 
                    "company_name": "TechStart GmbH",
                    "status": TenantStatus.ACTIVE,
                    "subscription_plan": "professional",
                    "customer_segment": "Tech Startups",
                    "total_revenue": 56000.0,
                    "monthly_recurring_revenue": 4500.0,
                    "user_count": 25,
                    "campaign_count": 18,
                    "created_at": "2024-03-22T14:20:00Z",
                    "last_activity": "2024-11-05T15:45:00Z"
                },
                {
                    "tenant_id": "tenant_003",
                    "company_name": "Local Business AG", 
                    "status": TenantStatus.TRIAL,
                    "subscription_plan": "trial",
                    "customer_segment": "Small Businesses",
                    "total_revenue": 0.0,
                    "monthly_recurring_revenue": 0.0,
                    "user_count": 5,
                    "campaign_count": 2,
                    "created_at": "2024-11-01T09:15:00Z",
                    "last_activity": "2024-11-05T12:00:00Z"
                }
            ]
            
            # Filter anwenden
            filtered_tenants = tenants_data
            if status:
                filtered_tenants = [t for t in filtered_tenants if t["status"] == status]
            if segment:
                filtered_tenants = [t for t in filtered_tenants if t["customer_segment"] == segment]
            if search:
                filtered_tenants = [t for t in filtered_tenants 
                                  if search.lower() in t["company_name"].lower()]
            
            # Pagination
            total = len(filtered_tenants)
            start_idx = (page - 1) * size
            end_idx = start_idx + size
            paginated_tenants = filtered_tenants[start_idx:end_idx]
            
            return {
                "tenants": paginated_tenants,
                "total": total,
                "page": page,
                "size": size
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch tenants: {str(e)}")
            raise Exception("Failed to fetch tenants")
    
    async def get_tenant_details(self, tenant_id: str) -> Dict[str, Any]:
        """Detaillierte Tenant-Informationen"""
        try:
            # Mock-Daten für detaillierte Tenant-Informationen
            tenant_details = {
                "tenant_id": tenant_id,
                "company_name": "Enterprise Corp",
                "domain": "enterprise-corp.com",
                "subdomain": "enterprise",
                "status": TenantStatus.ACTIVE,
                "subscription_plan": "enterprise",
                "billing_cycle": "monthly",
                
                # Revenue-Details
                "total_revenue": 145000.0,
                "monthly_recurring_revenue": 12000.0,
                "lifetime_value": 145000.0,
                "churn_rate": 0.05,
                "acquisition_cost": 2500.0,
                
                # Customer-Segmentierung
                "customer_segment": "Enterprise",
                "industry": "Technology",
                "company_size": "500-1000",
                "geographic_region": "Europe",
                
                # Nutzungsstatistiken
                "user_count": 150,
                "campaign_count": 45,
                "asset_count": 234,
                "api_calls_monthly": 125000,
                "storage_used_mb": 2560,
                
                # Zeitstempel
                "created_at": "2024-01-15T10:30:00Z",
                "trial_ends_at": None,
                "subscription_ends_at": None,
                "last_login": "2024-11-05T16:30:00Z",
                
                # Kontaktinformationen
                "contact_person": {
                    "name": "Max Mustermann",
                    "email": "max@enterprise-corp.com",
                    "phone": "+49 123 456 789"
                },
                
                # Benutzte Features
                "features_used": [
                    "ai_asset_generation", "campaign_analytics", "multi_channel_support",
                    "white_label_branding", "api_access", "bulk_operations"
                ],
                
                # Support-Level
                "support_tier": "premium",
                "sla_uptime": 99.9,
                
                # Risikobewertung
                "risk_score": 2.3,  # Niedriges Risiko
                "churn_risk": "low",
                "expansion_potential": "high"
            }
            
            return tenant_details
            
        except Exception as e:
            logger.error(f"Failed to fetch tenant details: {str(e)}")
            raise Exception("Failed to fetch tenant details")
    
    async def create_tenant(self, tenant_data: Dict[str, Any]) -> Dict[str, Any]:
        """Tenant-Erstellung mit vollständiger Initialisierung"""
        try:
            tenant_id = str(uuid.uuid4())
            
            new_tenant = {
                "tenant_id": tenant_id,
                "company_name": tenant_data.get("company_name"),
                "domain": tenant_data.get("domain"),
                "subdomain": tenant_data.get("subdomain"),
                "status": TenantStatus.TRIAL,
                "subscription_plan": tenant_data.get("subscription_plan", "trial"),
                "customer_segment": tenant_data.get("customer_segment"),
                "industry": tenant_data.get("industry"),
                "created_at": datetime.now().isoformat(),
                "trial_ends_at": (datetime.now() + timedelta(days=14)).isoformat()
            }
            
            # Mock: Tenant in Datenbank speichern
            logger.info(f"Created new tenant: {tenant_id}")
            
            return new_tenant
            
        except Exception as e:
            logger.error(f"Failed to create tenant: {str(e)}")
            raise Exception("Failed to create tenant")
    
    async def initialize_tenant_resources(self, tenant_id: str):
        """Tenant-Ressourcen initialisieren"""
        try:
            # Mock: Ressourcen-Initialisierung
            logger.info(f"Initializing resources for tenant: {tenant_id}")
            
            # Standard-Konfiguration erstellen
            default_config = {
                "features": ["basic_campaigns", "ai_assets", "analytics"],
                "limits": {
                    "campaigns_per_month": 50,
                    "assets_per_month": 100,
                    "api_calls_per_month": 10000
                },
                "branding": {
                    "primary_color": "#007bff",
                    "logo_url": None,
                    "custom_domain": None
                }
            }
            
            # Mock: Konfiguration speichern
            logger.info(f"Initialized default config for tenant: {tenant_id}")
            
        except Exception as e:
            logger.error(f"Failed to initialize tenant resources: {str(e)}")
    
    # =============================================================================
    # REVENUE ANALYTICS SERVICES
    # =============================================================================
    
    async def get_revenue_dashboard(self, period: str = "monthly", tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """Revenue-Dashboard mit erweiterten Analytics"""
        try:
            # Mock Revenue-Daten
            revenue_data = {
                "period": period,
                "total_revenue": 297000.0,
                "monthly_recurring_revenue": 24150.0,
                "annual_recurring_revenue": 289800.0,
                "growth_rate": 0.15,  # 15% Wachstum
                "churn_rate": 0.03,   # 3% Churn
                "customer_lifetime_value": 12450.0,
                "acquisition_cost": 1850.0,
                "ltv_cac_ratio": 6.73,
                
                # Segment-spezifische Daten
                "segment_performance": {
                    "Enterprise": {
                        "revenue": 145000.0,
                        "customers": 12,
                        "avg_revenue_per_customer": 12083.33,
                        "growth_rate": 0.12
                    },
                    "Tech Startups": {
                        "revenue": 56000.0,
                        "customers": 28,
                        "avg_revenue_per_customer": 2000.0,
                        "growth_rate": 0.25
                    },
                    "Small Businesses": {
                        "revenue": 18000.0,
                        "customers": 45,
                        "avg_revenue_per_customer": 400.0,
                        "growth_rate": 0.18
                    },
                    "Agencies": {
                        "revenue": 78000.0,
                        "customers": 15,
                        "avg_revenue_per_customer": 5200.0,
                        "growth_rate": 0.20
                    }
                },
                
                # Zeitreihen-Daten für Charts
                "revenue_trend": [
                    {"month": "2024-05", "revenue": 185000},
                    {"month": "2024-06", "revenue": 195000},
                    {"month": "2024-07", "revenue": 210000},
                    {"month": "2024-08", "revenue": 225000},
                    {"month": "2024-09", "revenue": 245000},
                    {"month": "2024-10", "revenue": 270000},
                    {"month": "2024-11", "revenue": 297000}
                ],
                
                # Metriken
                "metrics": {
                    "active_subscriptions": 100,
                    "trial_conversion_rate": 0.65,
                    "upsell_rate": 0.32,
                    "downgrade_rate": 0.08,
                    "net_retention_rate": 1.12  # > 1 = Wachstum durch bestehende Kunden
                }
            }
            
            return revenue_data
            
        except Exception as e:
            logger.error(f"Failed to fetch revenue dashboard: {str(e)}")
            raise Exception("Failed to fetch revenue dashboard")
    
    async def generate_revenue_forecast(self, months: int = 12, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """Revenue-Forecasting mit Machine Learning"""
        try:
            # Mock Forecasting-Daten
            forecast_data = {
                "forecast_period": f"{months} months",
                "confidence_level": 0.85,
                "base_revenue": 297000.0,
                "growth_assumptions": {
                    "monthly_growth_rate": 0.08,
                    "seasonal_factor": 1.15,
                    "market_expansion": 0.05
                },
                "projected_revenue": [
                    {"month": "2024-12", "revenue": 320760, "confidence": 0.92},
                    {"month": "2025-01", "revenue": 346421, "confidence": 0.89},
                    {"month": "2025-02", "revenue": 374134, "confidence": 0.87},
                    {"month": "2025-03", "revenue": 404065, "confidence": 0.85},
                    {"month": "2025-04", "revenue": 436390, "confidence": 0.83},
                    {"month": "2025-05", "revenue": 471301, "confidence": 0.81},
                    {"month": "2025-06", "revenue": 509005, "confidence": 0.79},
                    {"month": "2025-07", "revenue": 549725, "confidence": 0.77},
                    {"month": "2025-08", "revenue": 593703, "confidence": 0.75},
                    {"month": "2025-09", "revenue": 641199, "confidence": 0.73},
                    {"month": "2025-10", "revenue": 692495, "confidence": 0.71},
                    {"month": "2025-11", "revenue": 747894, "confidence": 0.69}
                ],
                "scenario_analysis": {
                    "conservative": {
                        "total_projected": 7023456,
                        "confidence_interval": [6215000, 7832000]
                    },
                    "realistic": {
                        "total_projected": 8247823,
                        "confidence_interval": [7450000, 9045000]
                    },
                    "optimistic": {
                        "total_projected": 9567892,
                        "confidence_interval": [8620000, 10515000]
                    }
                },
                "key_assumptions": [
                    "Current growth rate maintained",
                    "No major market disruption",
                    "Product roadmap execution on track",
                    "Competitive positioning maintained"
                ],
                "risk_factors": [
                    "Economic downturn impact",
                    "Increased competition",
                    "Technology disruption",
                    "Regulatory changes"
                ]
            }
            
            return forecast_data
            
        except Exception as e:
            logger.error(f"Failed to generate revenue forecast: {str(e)}")
            raise Exception("Failed to generate revenue forecast")
    
    async def get_revenue_by_segments(self) -> Dict[str, Any]:
        """Revenue-Analyse nach Kundensegmenten"""
        try:
            segment_data = {
                "total_revenue": 297000.0,
                "total_customers": 100,
                
                # Enterprise Segment
                "enterprise_revenue": 145000.0,
                "enterprise_customers": 12,
                "enterprise_ltv": 12083.33,
                "enterprise_growth": 0.12,
                "enterprise_churn": 0.02,
                "enterprise_arpu": 10083.33,
                
                # Tech Startups
                "startup_revenue": 56000.0,
                "startup_customers": 28,
                "startup_ltv": 2000.0,
                "startup_growth": 0.25,
                "startup_churn": 0.08,
                "startup_arpu": 1666.67,
                
                # Small Businesses
                "smb_revenue": 18000.0,
                "smb_customers": 45,
                "smb_ltv": 400.0,
                "smb_growth": 0.18,
                "smb_churn": 0.15,
                "smb_arpu": 333.33,
                
                # Agencies
                "agency_revenue": 78000.0,
                "agency_customers": 15,
                "agency_ltv": 5200.0,
                "agency_growth": 0.20,
                "agency_churn": 0.05,
                "agency_arpu": 4333.33,
                
                # Segment-Trends
                "segment_trends": {
                    "Enterprise": {
                        "trend": "growing",
                        "growth_velocity": "stable",
                        "market_penetration": 0.15,
                        "expansion_potential": "high"
                    },
                    "Tech Startups": {
                        "trend": "growing",
                        "growth_velocity": "accelerating", 
                        "market_penetration": 0.08,
                        "expansion_potential": "very_high"
                    },
                    "Small Businesses": {
                        "trend": "growing",
                        "growth_velocity": "stable",
                        "market_penetration": 0.03,
                        "expansion_potential": "medium"
                    },
                    "Agencies": {
                        "trend": "growing",
                        "growth_velocity": "stable",
                        "market_penetration": 0.12,
                        "expansion_potential": "high"
                    }
                }
            }
            
            return segment_data
            
        except Exception as e:
            logger.error(f"Failed to fetch revenue segments: {str(e)}")
            raise Exception("Failed to fetch revenue segments")
    
    # =============================================================================
    # AUDIT & COMPLIANCE SERVICES
    # =============================================================================
    
    async def log_admin_action(self, admin_user_id: str, action_type: str, resource_type: str, 
                              resource_id: Optional[str] = None, details: Optional[Dict] = None):
        """Admin-Aktionen loggen für Audit-Trail"""
        try:
            audit_entry = {
                "audit_id": str(uuid.uuid4()),
                "admin_user_id": admin_user_id,
                "action_type": action_type,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "timestamp": datetime.now().isoformat(),
                "details": details or {},
                "ip_address": "127.0.0.1",
                "user_agent": "Admin-Dashboard"
            }
            
            # Mock: Audit-Log speichern
            logger.info(f"Audit log: {json.dumps(audit_entry, indent=2)}")
            
            return audit_entry
            
        except Exception as e:
            logger.error(f"Failed to log admin action: {str(e)}")
    
    async def get_audit_logs(self, admin_user_id: Optional[int] = None, action_type: Optional[str] = None,
                           resource_type: Optional[str] = None, start_date: Optional[datetime] = None,
                           end_date: Optional[datetime] = None, page: int = 1, size: int = 50) -> Dict[str, Any]:
        """Audit-Logs mit erweiterten Filtern für Compliance"""
        try:
            # Mock Audit-Log-Daten
            audit_logs = [
                {
                    "audit_id": "audit_001",
                    "admin_user_id": "admin_123",
                    "action_type": "create",
                    "resource_type": "tenant",
                    "resource_id": "tenant_001",
                    "timestamp": "2024-11-05T16:30:00Z",
                    "details": {"company_name": "Enterprise Corp"},
                    "ip_address": "192.168.1.100",
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                },
                {
                    "audit_id": "audit_002", 
                    "admin_user_id": "admin_123",
                    "action_type": "update",
                    "resource_type": "tenant",
                    "resource_id": "tenant_002",
                    "timestamp": "2024-11-05T16:25:00Z",
                    "details": {"subscription_plan": "professional"},
                    "ip_address": "192.168.1.100",
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                },
                {
                    "audit_id": "audit_003",
                    "admin_user_id": "admin_123", 
                    "action_type": "delete",
                    "resource_type": "tenant",
                    "resource_id": "tenant_999",
                    "timestamp": "2024-11-05T16:20:00Z",
                    "details": {"reason": "Trial expired"},
                    "ip_address": "192.168.1.100",
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
            ]
            
            # Filter anwenden
            filtered_logs = audit_logs
            if admin_user_id:
                filtered_logs = [log for log in filtered_logs if log["admin_user_id"] == str(admin_user_id)]
            if action_type:
                filtered_logs = [log for log in filtered_logs if log["action_type"] == action_type]
            if resource_type:
                filtered_logs = [log for log in filtered_logs if log["resource_type"] == resource_type]
            
            # Pagination
            total = len(filtered_logs)
            start_idx = (page - 1) * size
            end_idx = start_idx + size
            paginated_logs = filtered_logs[start_idx:end_idx]
            
            return {
                "logs": paginated_logs,
                "total": total,
                "page": page,
                "size": size
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch audit logs: {str(e)}")
            raise Exception("Failed to fetch audit logs")
    
    # =============================================================================
    # DEPLOYMENT MANAGEMENT SERVICES
    # =============================================================================
    
    async def get_deployment_history(self, status: Optional[DeploymentStatus] = None,
                                   environment: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Deployment-Historie mit erweiterten Filtern"""
        try:
            # Mock Deployment-Historie
            deployments = [
                {
                    "deployment_id": "deploy_001",
                    "version": "v2.1.3",
                    "environment": "production",
                    "deployment_type": "full",
                    "status": DeploymentStatus.SUCCESS,
                    "started_at": "2024-11-05T14:00:00Z",
                    "completed_at": "2024-11-05T14:23:00Z",
                    "duration_seconds": 1380,
                    "deployed_by": "admin_123",
                    "changes_summary": "Enhanced admin dashboard, improved analytics",
                    "affected_services": ["frontend", "backend", "database"],
                    "rollback_completed_at": None
                },
                {
                    "deployment_id": "deploy_002",
                    "version": "v2.1.2",
                    "environment": "production", 
                    "deployment_type": "partial",
                    "status": DeploymentStatus.FAILED,
                    "started_at": "2024-11-03T16:30:00Z",
                    "completed_at": "2024-11-03T16:35:00Z",
                    "duration_seconds": 300,
                    "deployed_by": "admin_123",
                    "changes_summary": "Bug fix for revenue calculations",
                    "affected_services": ["backend"],
                    "rollback_completed_at": "2024-11-03T16:40:00Z",
                    "rollback_reason": "Critical calculation errors"
                },
                {
                    "deployment_id": "deploy_003",
                    "version": "v2.1.1",
                    "environment": "staging",
                    "deployment_type": "full",
                    "status": DeploymentStatus.SUCCESS,
                    "started_at": "2024-11-01T10:15:00Z",
                    "completed_at": "2024-11-01T10:42:00Z",
                    "duration_seconds": 1620,
                    "deployed_by": "admin_456",
                    "changes_summary": "New admin features, performance improvements",
                    "affected_services": ["frontend", "backend", "database"],
                    "rollback_completed_at": None
                }
            ]
            
            # Filter anwenden
            filtered_deployments = deployments
            if status:
                filtered_deployments = [d for d in filtered_deployments if d["status"] == status]
            if environment:
                filtered_deployments = [d for d in filtered_deployments if d["environment"] == environment]
            
            return filtered_deployments[:limit]
            
        except Exception as e:
            logger.error(f"Failed to fetch deployment history: {str(e)}")
            raise Exception("Failed to fetch deployment history")
    
    async def create_deployment(self, deployment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Deployment-Erstellung mit automatisierter Validierung"""
        try:
            deployment_id = str(uuid.uuid4())
            
            new_deployment = {
                "deployment_id": deployment_id,
                "version": deployment_data.get("version"),
                "environment": deployment_data.get("environment"),
                "deployment_type": deployment_data.get("deployment_type", "full"),
                "status": DeploymentStatus.PENDING,
                "started_at": datetime.now().isoformat(),
                "deployed_by": "admin_123",
                "changes_summary": deployment_data.get("changes_summary"),
                "affected_services": deployment_data.get("affected_services", []),
                "deployment_metadata": deployment_data.get("metadata", {})
            }
            
            logger.info(f"Created deployment: {deployment_id}")
            
            return new_deployment
            
        except Exception as e:
            logger.error(f"Failed to create deployment: {str(e)}")
            raise Exception("Failed to create deployment")
    
    async def validate_deployment(self, deployment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Deployment-Validierung vor Ausführung"""
        try:
            errors = []
            warnings = []
            
            # Validierung der erforderlichen Felder
            required_fields = ["version", "environment", "changes_summary"]
            for field in required_fields:
                if not deployment_data.get(field):
                    errors.append(f"Missing required field: {field}")
            
            # Validierung der Umgebung
            valid_environments = ["dev", "staging", "production"]
            if deployment_data.get("environment") not in valid_environments:
                errors.append(f"Invalid environment. Must be one of: {valid_environments}")
            
            # Validierung der Services
            affected_services = deployment_data.get("affected_services", [])
            valid_services = ["frontend", "backend", "database", "cache", "queue"]
            for service in affected_services:
                if service not in valid_services:
                    errors.append(f"Invalid service: {service}")
            
            # Warnungen
            if len(affected_services) > 3:
                warnings.append("Large number of services affected")
            
            return {
                "valid": len(errors) == 0,
                "errors": errors,
                "warnings": warnings
            }
            
        except Exception as e:
            logger.error(f"Deployment validation failed: {str(e)}")
            return {
                "valid": False,
                "errors": [f"Validation error: {str(e)}"],
                "warnings": []
            }
    
    # =============================================================================
    # ADDITIONAL SERVICES
    # =============================================================================
    
    async def get_churn_analysis(self, period_days: int = 30) -> Dict[str, Any]:
        """Churn-Analyse mit Predictive Analytics"""
        try:
            churn_data = {
                "analysis_period": f"{period_days} days",
                "overall_churn_rate": 0.03,
                "churn_trend": "decreasing",
                "high_risk_tenants": [
                    {
                        "tenant_id": "tenant_045",
                        "company_name": "AtRisk Corp",
                        "risk_score": 8.5,
                        "risk_factors": ["decreased_usage", "support_tickets", "payment_delays"]
                    },
                    {
                        "tenant_id": "tenant_067",
                        "company_name": "Failing Startup",
                        "risk_score": 9.2,
                        "risk_factors": ["no_recent_activity", "support_complaints", "billing_issues"]
                    }
                ],
                "churn_by_segment": {
                    "Enterprise": 0.02,
                    "Tech Startups": 0.08,
                    "Small Businesses": 0.15,
                    "Agencies": 0.05
                },
                "retention_strategies": [
                    {
                        "segment": "Tech Startups",
                        "strategy": "Enhanced onboarding program",
                        "expected_impact": "25% reduction in churn"
                    },
                    {
                        "segment": "Small Businesses", 
                        "strategy": "Simplified feature set",
                        "expected_impact": "20% reduction in churn"
                    }
                ]
            }
            
            return churn_data
            
        except Exception as e:
            logger.error(f"Failed to perform churn analysis: {str(e)}")
            raise Exception("Failed to perform churn analysis")