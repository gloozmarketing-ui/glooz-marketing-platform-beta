"""
GLOOZ Admin System - Erweiterte Security-Module
===============================================

Umfassende Sicherheits-Features für Admin-System
mit Multi-Factor-Authentication, Role-Based-Access-Control,
Audit-Trail und Compliance-Features.
"""

import jwt
import hashlib
import secrets
import time
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from functools import wraps
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import logging

from .models import AdminRoleEnum

logger = logging.getLogger(__name__)

class AdminSecurity:
    """Erweiterte Security-Klasse für Admin-Funktionen"""
    
    def __init__(self):
        self.secret_key = "glooz_admin_secret_key_2024"  # In Produktion: aus Environment
        self.algorithm = "HS256"
        self.token_expiry_hours = 24
        self.refresh_token_expiry_days = 30
        
        # Rate Limiting
        self.rate_limits = {
            "login": {"requests": 5, "window": 300},  # 5 requests per 5 minutes
            "api": {"requests": 1000, "window": 3600}  # 1000 requests per hour
        }
        
        # Security Events
        self.failed_login_attempts = {}
        self.blocked_ips = set()
        
    def hash_password(self, password: str, salt: Optional[str] = None) -> Dict[str, str]:
        """Sicheres Password-Hashing mit Salt"""
        if salt is None:
            salt = secrets.token_hex(32)
        
        # PBKDF2 mit 100,000 Iterationen
        password_hash = hashlib.pbkdf2_hmac(
            'sha256', 
            password.encode('utf-8'), 
            salt.encode('utf-8'), 
            100000
        )
        
        return {
            "salt": salt,
            "hash": password_hash.hex()
        }
    
    def verify_password(self, password: str, salt: str, password_hash: str) -> bool:
        """Password-Verifikation"""
        computed_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000
        )
        return computed_hash.hex() == password_hash
    
    def generate_token(self, user_data: Dict[str, Any]) -> Dict[str, str]:
        """JWT-Token-Generierung für Admin-Users"""
        try:
            now = datetime.utcnow()
            expiry = now + timedelta(hours=self.token_expiry_hours)
            
            payload = {
                "user_id": user_data.get("user_id"),
                "email": user_data.get("email"),
                "role": user_data.get("role"),
                "tenant_id": user_data.get("tenant_id"),
                "permissions": user_data.get("permissions", []),
                "iat": now,
                "exp": expiry,
                "iss": "glooz_admin",
                "aud": "glooz_admin_dashboard"
            }
            
            # Access Token
            access_token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
            
            # Refresh Token
            refresh_payload = {
                "user_id": user_data.get("user_id"),
                "type": "refresh",
                "iat": now,
                "exp": now + timedelta(days=self.refresh_token_expiry_days)
            }
            refresh_token = jwt.encode(refresh_payload, self.secret_key, algorithm=self.algorithm)
            
            return {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "expires_in": self.token_expiry_hours * 3600
            }
            
        except Exception as e:
            logger.error(f"Token generation failed: {str(e)}")
            raise Exception("Token generation failed")
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Token-Verifikation mit erweiterten Checks"""
        try:
            if token in self.blocked_ips:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token blocked"
                )
            
            payload = jwt.decode(
                token, 
                self.secret_key, 
                algorithms=[self.algorithm],
                audience="glooz_admin_dashboard",
                issuer="glooz_admin"
            )
            
            # Token Expiry Check
            if payload.get("exp") < datetime.utcnow().timestamp():
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token expired"
                )
            
            return payload
            
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token expired"
            )
        except jwt.InvalidTokenError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        except Exception as e:
            logger.error(f"Token verification error: {str(e)}")
            return None
    
    def generate_mfa_secret(self) -> str:
        """Multi-Factor-Authentication Secret generieren"""
        return secrets.token_base32(32)
    
    def verify_mfa_token(self, secret: str, token: str) -> bool:
        """MFA-Token verifizieren (Mock-Implementation)"""
        # In Produktion: Integration mit TOTP (Time-based One-Time Password)
        # Bibliotheken wie pyotp oder similar
        return len(token) == 6 and token.isdigit()
    
    def check_rate_limit(self, identifier: str, action: str) -> bool:
        """Rate-Limiting für verschiedene Aktionen"""
        try:
            now = time.time()
            window = self.rate_limits[action]["window"]
            max_requests = self.rate_limits[action]["requests"]
            
            if identifier not in self.failed_login_attempts:
                self.failed_login_attempts[identifier] = []
            
            # Alte Requests entfernen
            self.failed_login_attempts[identifier] = [
                req_time for req_time in self.failed_login_attempts[identifier]
                if now - req_time < window
            ]
            
            # Rate Limit Check
            if len(self.failed_login_attempts[identifier]) >= max_requests:
                self.blocked_ips.add(identifier)
                logger.warning(f"Rate limit exceeded for {identifier}")
                return False
            
            # Request registrieren
            self.failed_login_attempts[identifier].append(now)
            return True
            
        except Exception as e:
            logger.error(f"Rate limit check failed: {str(e)}")
            return False
    
    def log_security_event(self, event_type: str, details: Dict[str, Any]):
        """Security-Events für Audit-Trail loggen"""
        try:
            security_event = {
                "event_id": secrets.token_hex(16),
                "event_type": event_type,
                "timestamp": datetime.utcnow().isoformat(),
                "details": details,
                "severity": self._get_event_severity(event_type)
            }
            
            logger.warning(f"Security Event: {security_event}")
            
            # In Produktion: In Security-Event-Store speichern
            
        except Exception as e:
            logger.error(f"Failed to log security event: {str(e)}")
    
    def _get_event_severity(self, event_type: str) -> str:
        """Event-Severity basierend auf Event-Type"""
        severity_map = {
            "login_success": "low",
            "login_failure": "medium",
            "login_rate_limit": "high",
            "token_expired": "low",
            "token_invalid": "medium",
            "permission_denied": "medium",
            "admin_action": "low",
            "suspicious_activity": "high",
            "security_breach": "critical"
        }
        return severity_map.get(event_type, "medium")

class AdminPermissionChecker:
    """Role-Based Access Control für Admin-Funktionen"""
    
    ROLE_PERMISSIONS = {
        AdminRoleEnum.SUPER_ADMIN: [
            "tenant_management", "revenue_analytics", "system_monitoring",
            "deployment_management", "audit_access", "bulk_operations",
            "system_config", "user_management", "compliance_reports"
        ],
        AdminRoleEnum.TENANT_ADMIN: [
            "tenant_management", "revenue_analytics", "user_management"
        ],
        AdminRoleEnum.FINANCIAL_ADMIN: [
            "revenue_analytics", "billing_management", "financial_reports",
            "compliance_reports"
        ],
        AdminRoleEnum.TECHNICAL_ADMIN: [
            "system_monitoring", "deployment_management", "technical_reports",
            "system_config"
        ],
        AdminRoleEnum.SUPPORT_ADMIN: [
            "user_management", "support_tickets", "audit_access"
        ],
        AdminRoleEnum.ANALYTICS_ADMIN: [
            "revenue_analytics", "analytics_reports", "data_export"
        ]
    }
    
    @staticmethod
    def check_permission(required_permission: str, user_permissions: List[str]) -> bool:
        """Permission-Check für Admin-User"""
        return required_permission in user_permissions or "all" in user_permissions
    
    @staticmethod
    def get_user_permissions(role: AdminRoleEnum) -> List[str]:
        """Berechtigungen basierend auf Rolle abrufen"""
        return AdminPermissionChecker.ROLE_PERMISSIONS.get(role, [])

def require_admin_permission(permission: str):
    """Decorator für Admin-Permission-Required Endpoints"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Token aus Request extrahieren
            credentials = kwargs.get('credentials')
            if not credentials:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required"
                )
            
            # Token verifizieren
            admin_security = AdminSecurity()
            payload = admin_security.verify_token(credentials.credentials)
            
            if not payload:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token"
                )
            
            # Permission-Check
            user_permissions = payload.get("permissions", [])
            if not AdminPermissionChecker.check_permission(permission, user_permissions):
                admin_security.log_security_event(
                    "permission_denied",
                    {
                        "user_id": payload.get("user_id"),
                        "required_permission": permission,
                        "user_permissions": user_permissions
                    }
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission required: {permission}"
                )
            
            # User-Context zu kwargs hinzufügen
            kwargs["admin_user"] = payload
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator

def require_admin_role(required_roles: List[AdminRoleEnum]):
    """Decorator für Admin-Role-Required Endpoints"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Token aus Request extrahieren
            credentials = kwargs.get('credentials')
            if not credentials:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required"
                )
            
            # Token verifizieren
            admin_security = AdminSecurity()
            payload = admin_security.verify_token(credentials.credentials)
            
            if not payload:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token"
                )
            
            # Role-Check
            user_role = payload.get("role")
            if user_role not in [role.value for role in required_roles]:
                admin_security.log_security_event(
                    "role_denied",
                    {
                        "user_id": payload.get("user_id"),
                        "user_role": user_role,
                        "required_roles": [role.value for role in required_roles]
                    }
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Role required: {[role.value for role in required_roles]}"
                )
            
            # User-Context zu kwargs hinzufügen
            kwargs["admin_user"] = payload
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator

class ComplianceManager:
    """Compliance-Management für verschiedene Frameworks"""
    
    COMPLIANCE_FRAMEWORKS = {
        "GDPR": {
            "data_retention_days": 2555,  # 7 Jahre
            "required_audit_fields": ["user_id", "action", "timestamp", "ip_address"],
            "consent_required": True,
            "right_to_be_forgotten": True
        },
        "SOC2": {
            "access_logging": True,
            "change_management": True,
            "security_monitoring": True,
            "incident_response": True
        },
        "ISO27001": {
            "risk_assessment": True,
            "security_controls": True,
            "continuous_monitoring": True,
            "management_review": True
        }
    }
    
    @staticmethod
    def validate_compliance_action(action: str, framework: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Compliance-Aktionen validieren"""
        try:
            if framework not in ComplianceManager.COMPLIANCE_FRAMEWORKS:
                return {
                    "compliant": False,
                    "errors": [f"Unknown compliance framework: {framework}"]
                }
            
            compliance_config = ComplianceManager.COMPLIANCE_FRAMEWORKS[framework]
            errors = []
            warnings = []
            
            # GDPR-spezifische Validierung
            if framework == "GDPR":
                if compliance_config["required_audit_fields"]:
                    for field in compliance_config["required_audit_fields"]:
                        if field not in data:
                            errors.append(f"Missing required audit field: {field}")
                
                # Data Retention Check
                if "timestamp" in data:
                    retention_days = compliance_config["data_retention_days"]
                    data_age = (datetime.utcnow() - datetime.fromisoformat(data["timestamp"])).days
                    if data_age > retention_days:
                        errors.append(f"Data retention period exceeded: {data_age} > {retention_days} days")
            
            # SOC2-spezifische Validierung
            elif framework == "SOC2":
                if compliance_config["access_logging"] and "user_id" not in data:
                    errors.append("Access logging required for SOC2 compliance")
                
                if compliance_config["change_management"] and action == "update":
                    if "change_reason" not in data:
                        errors.append("Change reason required for SOC2 change management")
            
            return {
                "compliant": len(errors) == 0,
                "errors": errors,
                "warnings": warnings
            }
            
        except Exception as e:
            logger.error(f"Compliance validation failed: {str(e)}")
            return {
                "compliant": False,
                "errors": [f"Validation error: {str(e)}"],
                "warnings": []
            }
    
    @staticmethod
    def generate_compliance_report(framework: str, period_days: int = 30) -> Dict[str, Any]:
        """Compliance-Report generieren"""
        try:
            compliance_config = ComplianceManager.COMPLIANCE_FRAMEWORKS.get(framework, {})
            
            report = {
                "framework": framework,
                "period_days": period_days,
                "compliance_score": 0.85,  # Mock Score
                "generated_at": datetime.utcnow().isoformat(),
                "controls_assessed": [],
                "violations": [],
                "recommendations": []
            }
            
            # Mock Compliance-Daten basierend auf Framework
            if framework == "GDPR":
                report.update({
                    "compliance_score": 0.92,
                    "controls_assessed": [
                        {"control": "Data Processing Lawfulness", "status": "compliant"},
                        {"control": "Consent Management", "status": "compliant"},
                        {"control": "Right to Erasure", "status": "partial"},
                        {"control": "Data Portability", "status": "compliant"}
                    ],
                    "violations": [
                        {"type": "data_retention", "count": 2, "severity": "low"}
                    ],
                    "recommendations": [
                        "Implement automated data deletion for expired trials",
                        "Enhance consent withdrawal mechanism"
                    ]
                })
            
            elif framework == "SOC2":
                report.update({
                    "compliance_score": 0.88,
                    "controls_assessed": [
                        {"control": "Access Controls", "status": "compliant"},
                        {"control": "Change Management", "status": "compliant"},
                        {"control": "Security Monitoring", "status": "partial"},
                        {"control": "Incident Response", "status": "compliant"}
                    ],
                    "violations": [
                        {"type": "monitoring_gap", "count": 1, "severity": "medium"}
                    ],
                    "recommendations": [
                        "Enhance automated security monitoring",
                        "Implement real-time alerting for critical events"
                    ]
                })
            
            return report
            
        except Exception as e:
            logger.error(f"Compliance report generation failed: {str(e)}")
            raise Exception("Failed to generate compliance report")