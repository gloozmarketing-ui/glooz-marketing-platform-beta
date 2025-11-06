"""
STRIDE Threat Modeling Framework Implementation
Comprehensive threat assessment and mitigation system
"""

import asyncio
import json
import logging
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass, asdict
from enum import Enum
import numpy as np
from collections import defaultdict

logger = logging.getLogger(__name__)

class StrideCategory(Enum):
    """STRIDE threat categories"""
    SPOOFING = "spoofing"
    TAMPERING = "tampering"
    REPUDIATION = "repudiation"
    INFORMATION_DISCLOSURE = "information_disclosure"
    DENIAL_OF_SERVICE = "denial_of_service"
    ELEVATION_OF_PRIVILEGE = "elevation_of_privilege"

class ThreatSeverity(Enum):
    """Threat severity levels"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

class AttackVector(Enum):
    """Common attack vectors"""
    NETWORK = "network"
    APPLICATION = "application"
    SOCIAL_ENGINEERING = "social_engineering"
    SUPPLY_CHAIN = "supply_chain"
    PHYSICAL = "physical"
    API = "api"
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"

@dataclass
class Threat:
    """Individual threat definition"""
    id: str
    category: StrideCategory
    name: str
    description: str
    severity: ThreatSeverity
    attack_vectors: List[AttackVector]
    assets_affected: List[str]
    likelihood: float  # 0.0 - 1.0
    impact: float  # 0.0 - 1.0
    risk_score: float  # Calculated: likelihood * impact
    mitigation_strategies: List[str]
    detection_methods: List[str]
    residual_risk: float  # Risk after mitigation
    owner: str
    due_date: Optional[datetime]
    status: str  # "open", "mitigated", "accepted", "transferred"

@dataclass
class SecurityControl:
    """Security control definition"""
    id: str
    name: str
    description: str
    category: StrideCategory
    control_type: str  # "preventive", "detective", "corrective", "deterrent"
    effectiveness: float  # 0.0 - 1.0
    implementation_cost: float  # Cost in EUR
    annual_cost: float  # Annual maintenance cost
    threats_mitigated: List[str]
    compliance_requirements: List[str]
    status: str  # "planned", "implemented", "maintained"
    last_test_date: Optional[datetime]

@dataclass
class Asset:
    """System asset definition"""
    id: str
    name: str
    type: str  # "data", "service", "infrastructure", "application"
    owner: str
    classification: str  # "public", "internal", "confidential", "restricted"
    criticality: ThreatSeverity
    dependencies: List[str]
    location: str
    threat_surface: List[str]

class ThreatIntelligence:
    """Threat intelligence and attack pattern database"""
    
    def __init__(self):
        self.threat_patterns: Dict[str, Dict[str, Any]] = {}
        self.attack_vectors: Dict[AttackVector, Dict[str, Any]] = {}
        self.industry_threats: Dict[str, List[str]] = {}
        
        # Initialize threat patterns
        self._initialize_threat_patterns()
    
    def _initialize_threat_patterns(self):
        """Initialize known threat patterns"""
        self.threat_patterns = {
            # Spoofing threats
            "credential_stuffing": {
                "category": StrideCategory.SPOOFING,
                "name": "Credential Stuffing Attack",
                "description": "Automated testing of stolen username/password pairs",
                "attack_vectors": [AttackVector.AUTHENTICATION, AttackVector.APPLICATION],
                "typical_targets": ["user_accounts", "api_endpoints"],
                "indicators": ["multiple_failed_logins", "unusual_login_patterns"],
                "mitigation_strategies": [
                    "rate_limiting", "multi_factor_authentication", "password_policies",
                    "account_lockout", "behavioral_analysis"
                ]
            },
            "session_hijacking": {
                "category": StrideCategory.SPOOFING,
                "name": "Session Hijacking",
                "description": "Stealing valid session tokens to impersonate users",
                "attack_vectors": [AttackVector.NETWORK, AttackVector.APPLICATION],
                "typical_targets": ["user_sessions", "session_tokens"],
                "indicators": ["unusual_session_activity", "geographical_anomalies"],
                "mitigation_strategies": [
                    "secure_cookie_flags", "session_timeout", "https_only",
                    "session_regeneration", "ip_validation"
                ]
            },
            
            # Tampering threats
            "sql_injection": {
                "category": StrideCategory.TAMPERING,
                "name": "SQL Injection Attack",
                "description": "Injecting malicious SQL to manipulate database queries",
                "attack_vectors": [AttackVector.APPLICATION, AttackVector.API],
                "typical_targets": ["database", "user_data"],
                "indicators": ["sql_error_leaks", "unusual_database_activity"],
                "mitigation_strategies": [
                    "parameterized_queries", "input_validation", "least_privilege",
                    "web_application_firewall", "database_activity_monitoring"
                ]
            },
            "cross_site_scripting": {
                "category": StrideCategory.TAMPERING,
                "name": "Cross-Site Scripting (XSS)",
                "description": "Injecting malicious scripts into web pages",
                "attack_vectors": [AttackVector.APPLICATION],
                "typical_targets": ["user_interface", "user_data"],
                "indicators": ["unusual_script_tags", "content_security_policy_violations"],
                "mitigation_strategies": [
                    "content_security_policy", "input_sanitization", "output_encoding",
                    "http_only_cookies", "security_headers"
                ]
            },
            
            # Repudiation threats
            "transaction_repudiation": {
                "category": StrideCategory.REPUDIATION,
                "name": "Transaction Repudiation",
                "description": "Denying the occurrence of a transaction",
                "attack_vectors": [AttackVector.APPLICATION],
                "typical_targets": ["financial_transactions", "user_actions"],
                "indicators": ["missing_audit_logs", "incomplete_transaction_records"],
                "mitigation_strategies": [
                    "comprehensive_audit_logging", "digital_signatures",
                    "non_repudiation_protocols", "transaction_confirmation"
                ]
            },
            
            # Information Disclosure threats
            "data_breach": {
                "category": StrideCategory.INFORMATION_DISCLOSURE,
                "name": "Data Breach",
                "description": "Unauthorized access to sensitive information",
                "attack_vectors": [AttackVector.NETWORK, AttackVector.APPLICATION, AttackVector.PHYSICAL],
                "typical_targets": ["customer_data", "financial_records", "intellectual_property"],
                "indicators": ["unusual_data_access", "large_data_exports"],
                "mitigation_strategies": [
                    "data_encryption", "access_controls", "data_loss_prevention",
                    "regular_security_assessments", "employee_training"
                ]
            },
            
            # Denial of Service threats
            "ddos_attack": {
                "category": StrideCategory.DENIAL_OF_SERVICE,
                "name": "Distributed Denial of Service",
                "description": "Overwhelming services with traffic to make them unavailable",
                "attack_vectors": [AttackVector.NETWORK],
                "typical_targets": ["web_services", "api_endpoints", "infrastructure"],
                "indicators": ["traffic_spikes", "service_unavailability"],
                "mitigation_strategies": [
                    "traffic_rate_limiting", "load_balancing", "cdn_protection",
                    "traffic_anomaly_detection", "auto_scaling"
                ]
            },
            
            # Elevation of Privilege threats
            "privilege_escalation": {
                "category": StrideCategory.ELEVATION_OF_PRIVILEGE,
                "name": "Privilege Escalation",
                "description": "Gaining higher access rights than authorized",
                "attack_vectors": [AttackVector.APPLICATION, AttackVector.NETWORK],
                "typical_targets": ["user_accounts", "system_administration", "database_access"],
                "indicators": ["unusual_privilege_usage", "admin_action_anomalies"],
                "mitigation_strategies": [
                    "principle_of_least_privilege", "role_based_access_control",
                    "privilege_escalation_monitoring", "separation_of_duties"
                ]
            }
        }

class RiskCalculator:
    """Risk calculation and assessment engine"""
    
    @staticmethod
    def calculate_risk_score(likelihood: float, impact: float) -> float:
        """Calculate overall risk score"""
        return likelihood * impact
    
    @staticmethod
    def calculate_mitigated_risk(residual_likelihood: float, residual_impact: float) -> float:
        """Calculate risk after mitigation"""
        return residual_likelihood * residual_impact
    
    @staticmethod
    def assess_threat_severity(risk_score: float) -> ThreatSeverity:
        """Assess threat severity based on risk score"""
        if risk_score >= 0.8:
            return ThreatSeverity.CRITICAL
        elif risk_score >= 0.6:
            return ThreatSeverity.HIGH
        elif risk_score >= 0.3:
            return ThreatSeverity.MEDIUM
        else:
            return ThreatSeverity.LOW

class StrideThreatModel:
    """Main STRIDE Threat Modeling Engine"""
    
    def __init__(self):
        self.threat_intelligence = ThreatIntelligence()
        self.risk_calculator = RiskCalculator()
        self.threats: Dict[str, Threat] = {}
        self.security_controls: Dict[str, SecurityControl] = {}
        self.assets: Dict[str, Asset] = {}
        self.risk_register: List[Dict[str, Any]] = []
        
        # Initialize threat database
        self._initialize_threat_database()
        self._initialize_security_controls()
    
    def _initialize_threat_database(self):
        """Initialize comprehensive threat database"""
        threats_data = [
            # Spoofing threats
            {
                "id": "T001",
                "category": StrideCategory.SPOOFING,
                "name": "Unauthorized API Access",
                "description": "Attackers gaining unauthorized access to API endpoints",
                "severity": ThreatSeverity.HIGH,
                "attack_vectors": [AttackVector.API, AttackVector.AUTHENTICATION],
                "assets_affected": ["api_service", "user_data"],
                "likelihood": 0.7,
                "impact": 0.8,
                "mitigation_strategies": [
                    "api_authentication", "rate_limiting", "request_signing",
                    "ip_whitelisting", "api_key_rotation"
                ],
                "detection_methods": [
                    "api_access_logging", "anomaly_detection", "failed_auth_tracking"
                ],
                "owner": "security_team",
                "status": "open"
            },
            {
                "id": "T002",
                "category": StrideCategory.SPOOFING,
                "name": "User Impersonation",
                "description": "Attackers impersonating legitimate users through stolen credentials",
                "severity": ThreatSeverity.CRITICAL,
                "attack_vectors": [AttackVector.AUTHENTICATION, AttackVector.SOCIAL_ENGINEERING],
                "assets_affected": ["user_accounts", "customer_data", "campaign_data"],
                "likelihood": 0.6,
                "impact": 0.9,
                "mitigation_strategies": [
                    "multi_factor_authentication", "biometric_verification",
                    "device_fingerprinting", "behavioral_analysis",
                    "secure_password_policies"
                ],
                "detection_methods": [
                    "login_anomaly_detection", "device_verification",
                    "behavioral_monitoring", "session_analysis"
                ],
                "owner": "identity_team",
                "status": "open"
            },
            
            # Tampering threats
            {
                "id": "T003",
                "category": StrideCategory.TAMPERING,
                "name": "Campaign Data Manipulation",
                "description": "Unauthorized modification of marketing campaign data",
                "severity": ThreatSeverity.HIGH,
                "attack_vectors": [AttackVector.APPLICATION, AttackVector.NETWORK],
                "assets_affected": ["campaign_data", "analytics_data", "reporting"],
                "likelihood": 0.5,
                "impact": 0.8,
                "mitigation_strategies": [
                    "data_validation", "digital_signatures", "audit_logging",
                    "version_control", "change_approval_workflows"
                ],
                "detection_methods": [
                    "data_integrity_checks", "change_monitoring",
                    "audit_trail_analysis", "version_comparison"
                ],
                "owner": "data_team",
                "status": "open"
            },
            {
                "id": "T004",
                "category": StrideCategory.TAMPERING,
                "name": "AI Model Poisoning",
                "description": "Injecting malicious data to poison AI/ML training models",
                "severity": ThreatSeverity.CRITICAL,
                "attack_vectors": [AttackVector.SUPPLY_CHAIN, AttackVector.APPLICATION],
                "assets_affected": ["ai_models", "training_data", "prediction_services"],
                "likelihood": 0.4,
                "impact": 0.9,
                "mitigation_strategies": [
                    "data_validation", "model_versioning", "input_sanitization",
                    "adversarial_training", "model_monitoring"
                ],
                "detection_methods": [
                    "model_performance_monitoring", "input_anomaly_detection",
                    "output_validation", "training_data_integrity_checks"
                ],
                "owner": "ai_team",
                "status": "open"
            },
            
            # Repudiation threats
            {
                "id": "T005",
                "category": StrideCategory.REPUDIATION,
                "name": "Transaction Repudiation",
                "description": "Users denying the occurrence of financial transactions",
                "severity": ThreatSeverity.MEDIUM,
                "attack_vectors": [AttackVector.APPLICATION],
                "assets_affected": ["payment_data", "transaction_records"],
                "likelihood": 0.3,
                "impact": 0.7,
                "mitigation_strategies": [
                    "comprehensive_audit_logging", "digital_signatures",
                    "non_repudiation_protocols", "transaction_confirmation_emails"
                ],
                "detection_methods": [
                    "audit_log_monitoring", "transaction_verification",
                    "customer_confirmation_tracking", "legal_compliance_checking"
                ],
                "owner": "finance_team",
                "status": "open"
            },
            
            # Information Disclosure threats
            {
                "id": "T006",
                "category": StrideCategory.INFORMATION_DISCLOSURE,
                "name": "Customer Data Exposure",
                "description": "Unauthorized exposure of customer personal information",
                "severity": ThreatSeverity.CRITICAL,
                "attack_vectors": [AttackVector.NETWORK, AttackVector.APPLICATION, AttackVector.PHYSICAL],
                "assets_affected": ["customer_data", "personal_information", "payment_data"],
                "likelihood": 0.4,
                "impact": 0.9,
                "mitigation_strategies": [
                    "data_encryption", "access_controls", "data_classification",
                    "data_loss_prevention", "employee_training"
                ],
                "detection_methods": [
                    "data_access_monitoring", "unusual_data_access_alerts",
                    "file_integrity_monitoring", "network_traffic_analysis"
                ],
                "owner": "privacy_team",
                "status": "open"
            },
            
            # Denial of Service threats
            {
                "id": "T007",
                "category": StrideCategory.DENIAL_OF_SERVICE,
                "name": "Platform DDoS Attack",
                "description": "Overwhelming platform infrastructure to cause service disruption",
                "severity": ThreatSeverity.HIGH,
                "attack_vectors": [AttackVector.NETWORK],
                "assets_affected": ["web_services", "api_endpoints", "infrastructure"],
                "likelihood": 0.6,
                "impact": 0.8,
                "mitigation_strategies": [
                    "traffic_rate_limiting", "load_balancing", "cdn_protection",
                    "auto_scaling", "traffic_anomaly_detection"
                ],
                "detection_methods": [
                    "traffic_monitoring", "service_availability_monitoring",
                    "performance_degradation_detection", "threat_intelligence_feeds"
                ],
                "owner": "infrastructure_team",
                "status": "open"
            },
            
            # Elevation of Privilege threats
            {
                "id": "T008",
                "category": StrideCategory.ELEVATION_OF_PRIVILEGE,
                "name": "Admin Account Compromise",
                "description": "Gaining unauthorized administrative privileges",
                "severity": ThreatSeverity.CRITICAL,
                "attack_vectors": [AttackVector.AUTHENTICATION, AttackVector.APPLICATION],
                "assets_affected": ["admin_accounts", "system_configuration", "user_data"],
                "likelihood": 0.3,
                "impact": 0.9,
                "mitigation_strategies": [
                    "privilege_separation", "admin_account_monitoring",
                    "two_person_admin_rules", "secure_admin_channels",
                    "regular_admin_audits"
                ],
                "detection_methods": [
                    "admin_action_monitoring", "privilege_escalation_detection",
                    "admin_session_analysis", "configuration_change_tracking"
                ],
                "owner": "security_team",
                "status": "open"
            }
        ]
        
        # Create Threat objects
        for threat_data in threats_data:
            risk_score = self.risk_calculator.calculate_risk_score(
                threat_data["likelihood"], threat_data["impact"]
            )
            
            threat = Threat(
                id=threat_data["id"],
                category=threat_data["category"],
                name=threat_data["name"],
                description=threat_data["description"],
                severity=threat_data["severity"],
                attack_vectors=threat_data["attack_vectors"],
                assets_affected=threat_data["assets_affected"],
                likelihood=threat_data["likelihood"],
                impact=threat_data["impact"],
                risk_score=risk_score,
                mitigation_strategies=threat_data["mitigation_strategies"],
                detection_methods=threat_data["detection_methods"],
                residual_risk=risk_score,  # Initial residual risk
                owner=threat_data["owner"],
                due_date=None,
                status=threat_data["status"]
            )
            
            self.threats[threat.id] = threat
    
    def _initialize_security_controls(self):
        """Initialize security controls database"""
        controls_data = [
            {
                "id": "SC001",
                "name": "Multi-Factor Authentication",
                "description": "Two-factor authentication for all user accounts",
                "category": StrideCategory.SPOOFING,
                "control_type": "preventive",
                "effectiveness": 0.8,
                "implementation_cost": 50000,
                "annual_cost": 10000,
                "threats_mitigated": ["T001", "T002", "T008"],
                "compliance_requirements": ["SOX", "GDPR", "ISO_27001"],
                "status": "implemented"
            },
            {
                "id": "SC002",
                "name": "API Rate Limiting",
                "description": "Rate limiting to prevent API abuse and DDoS",
                "category": StrideCategory.DENIAL_OF_SERVICE,
                "control_type": "preventive",
                "effectiveness": 0.7,
                "implementation_cost": 20000,
                "annual_cost": 5000,
                "threats_mitigated": ["T001", "T007"],
                "compliance_requirements": ["GDPR", "ISO_27001"],
                "status": "implemented"
            },
            {
                "id": "SC003",
                "name": "Data Encryption at Rest",
                "description": "Encrypt all sensitive data stored in databases",
                "category": StrideCategory.INFORMATION_DISCLOSURE,
                "control_type": "preventive",
                "effectiveness": 0.9,
                "implementation_cost": 75000,
                "annual_cost": 15000,
                "threats_mitigated": ["T006"],
                "compliance_requirements": ["GDPR", "CCPA", "PCI_DSS"],
                "status": "implemented"
            },
            {
                "id": "SC004",
                "name": "Comprehensive Audit Logging",
                "description": "Log all user actions and system changes",
                "category": StrideCategory.REPUDIATION,
                "control_type": "detective",
                "effectiveness": 0.8,
                "implementation_cost": 30000,
                "annual_cost": 8000,
                "threats_mitigated": ["T005", "T006", "T008"],
                "compliance_requirements": ["SOX", "GDPR", "ISO_27001"],
                "status": "implemented"
            },
            {
                "id": "SC005",
                "name": "AI Model Validation",
                "description": "Validate and monitor AI model integrity",
                "category": StrideCategory.TAMPERING,
                "control_type": "detective",
                "effectiveness": 0.6,
                "implementation_cost": 40000,
                "annual_cost": 12000,
                "threats_mitigated": ["T004"],
                "compliance_requirements": ["ISO_27001"],
                "status": "planned"
            },
            {
                "id": "SC006",
                "name": "Privilege Monitoring",
                "description": "Monitor and alert on privilege escalation attempts",
                "category": StrideCategory.ELEVATION_OF_PRIVILEGE,
                "control_type": "detective",
                "effectiveness": 0.8,
                "implementation_cost": 25000,
                "annual_cost": 7000,
                "threats_mitigated": ["T008"],
                "compliance_requirements": ["SOX", "ISO_27001"],
                "status": "implemented"
            }
        ]
        
        # Create SecurityControl objects
        for control_data in controls_data:
            control = SecurityControl(
                id=control_data["id"],
                name=control_data["name"],
                description=control_data["description"],
                category=control_data["category"],
                control_type=control_data["control_type"],
                effectiveness=control_data["effectiveness"],
                implementation_cost=control_data["implementation_cost"],
                annual_cost=control_data["annual_cost"],
                threats_mitigated=control_data["threats_mitigated"],
                compliance_requirements=control_data["compliance_requirements"],
                status=control_data["status"],
                last_test_date=None
            )
            
            self.security_controls[control.id] = control
    
    async def assess_risk(self, asset_id: str) -> Dict[str, Any]:
        """Assess risk for a specific asset"""
        asset = self.assets.get(asset_id)
        if not asset:
            raise ValueError(f"Asset {asset_id} not found")
        
        # Find threats affecting this asset
        relevant_threats = [
            threat for threat in self.threats.values()
            if any(asset_id in threat.assets_affected for asset_id in threat.assets_affected)
        ]
        
        # Calculate total risk
        total_risk = sum(threat.risk_score for threat in relevant_threats)
        
        # Calculate risk by category
        risk_by_category = defaultdict(float)
        for threat in relevant_threats:
            risk_by_category[threat.category.value] += threat.risk_score
        
        # Calculate residual risk after controls
        residual_risk = total_risk
        active_controls = [
            control for control in self.security_controls.values()
            if control.status == "implemented"
        ]
        
        for control in active_controls:
            if any(threat.id in control.threats_mitigated for threat in relevant_threats):
                residual_risk *= (1 - control.effectiveness)
        
        return {
            "asset_id": asset_id,
            "total_risk": total_risk,
            "residual_risk": residual_risk,
            "risk_reduction": total_risk - residual_risk,
            "risk_by_category": dict(risk_by_category),
            "affected_threats": len(relevant_threats),
            "risk_trend": "stable"  # Would calculate from historical data
        }
    
    async def generate_threat_report(self) -> Dict[str, Any]:
        """Generate comprehensive threat assessment report"""
        # Calculate overall risk metrics
        total_threats = len(self.threats)
        critical_threats = len([t for t in self.threats.values() if t.severity == ThreatSeverity.CRITICAL])
        high_threats = len([t for t in self.threats.values() if t.severity == ThreatSeverity.HIGH])
        
        # Calculate risk by category
        risk_by_category = defaultdict(float)
        threat_count_by_category = defaultdict(int)
        
        for threat in self.threats.values():
            risk_by_category[threat.category.value] += threat.risk_score
            threat_count_by_category[threat.category.value] += 1
        
        # Calculate security control coverage
        control_coverage = {}
        for category in StrideCategory:
            category_threats = [t for t in self.threats.values() if t.category == category]
            mitigated_threats = 0
            
            for control in self.security_controls.values():
                if control.status == "implemented":
                    for threat_id in control.threats_mitigated:
                        if threat_id in [t.id for t in category_threats]:
                            mitigated_threats += 1
                            break
            
            coverage = (mitigated_threats / len(category_threats)) * 100 if category_threats else 0
            control_coverage[category.value] = {
                "coverage_percentage": coverage,
                "threats_total": len(category_threats),
                "threats_mitigated": mitigated_threats
            }
        
        # Calculate compliance status
        compliance_status = {}
        all_compliance_requirements = set()
        for control in self.security_controls.values():
            all_compliance_requirements.update(control.compliance_requirements)
        
        for requirement in all_compliance_requirements:
            applicable_controls = [
                c for c in self.security_controls.values()
                if requirement in c.compliance_requirements
            ]
            implemented_controls = [
                c for c in applicable_controls
                if c.status == "implemented"
            ]
            
            coverage = (len(implemented_controls) / len(applicable_controls)) * 100 if applicable_controls else 0
            compliance_status[requirement] = {
                "coverage_percentage": coverage,
                "controls_total": len(applicable_controls),
                "controls_implemented": len(implemented_controls)
            }
        
        return {
            "report_date": datetime.utcnow().isoformat(),
            "executive_summary": {
                "total_threats": total_threats,
                "critical_threats": critical_threats,
                "high_threats": high_threats,
                "overall_risk_score": sum(t.risk_score for t in self.threats.values()) / total_threats,
                "control_effectiveness": np.mean([c.effectiveness for c in self.security_controls.values() if c.status == "implemented"])
            },
            "risk_by_category": dict(risk_by_category),
            "threat_count_by_category": dict(threat_count_by_category),
            "control_coverage": control_coverage,
            "compliance_status": compliance_status,
            "top_risks": sorted([
                {
                    "threat_id": threat.id,
                    "threat_name": threat.name,
                    "category": threat.category.value,
                    "risk_score": threat.risk_score,
                    "severity": threat.severity.value
                }
                for threat in self.threats.values()
            ], key=lambda x: x["risk_score"], reverse=True)[:10],
            "recommended_actions": self._generate_recommendations()
        }
    
    def _generate_recommendations(self) -> List[Dict[str, Any]]:
        """Generate actionable recommendations based on risk assessment"""
        recommendations = []
        
        # Find high-risk uncovered threats
        for threat in self.threats.values():
            if threat.risk_score > 0.6:  # High risk
                applicable_controls = [
                    c for c in self.security_controls.values()
                    if threat.category == c.category and c.status != "implemented"
                ]
                
                if applicable_controls:
                    best_control = max(applicable_controls, key=lambda x: x.effectiveness)
                    recommendations.append({
                        "priority": "HIGH",
                        "threat_id": threat.id,
                        "threat_name": threat.name,
                        "recommendation": f"Implement {best_control.name}",
                        "expected_risk_reduction": best_control.effectiveness,
                        "cost": best_control.implementation_cost
                    })
        
        # Find compliance gaps
        for requirement, status in self._get_compliance_status().items():
            if status["coverage_percentage"] < 80:
                recommendations.append({
                    "priority": "MEDIUM",
                    "category": "compliance",
                    "requirement": requirement,
                    "recommendation": f"Improve {requirement} compliance to 80%+",
                    "current_coverage": status["coverage_percentage"]
                })
        
        return sorted(recommendations, key=lambda x: x.get("priority", "LOW"))
    
    def _get_compliance_status(self) -> Dict[str, Dict[str, Any]]:
        """Get current compliance status"""
        compliance_status = {}
        all_requirements = set()
        
        for control in self.security_controls.values():
            all_requirements.update(control.compliance_requirements)
        
        for requirement in all_requirements:
            applicable_controls = [
                c for c in self.security_controls.values()
                if requirement in c.compliance_requirements
            ]
            implemented_controls = [
                c for c in applicable_controls
                if c.status == "implemented"
            ]
            
            coverage = (len(implemented_controls) / len(applicable_controls)) * 100 if applicable_controls else 0
            compliance_status[requirement] = {
                "coverage_percentage": coverage,
                "controls_total": len(applicable_controls),
                "controls_implemented": len(implemented_controls)
            }
        
        return compliance_status

# Export main classes
__all__ = [
    'StrideThreatModel',
    'StridedCategory',
    'ThreatSeverity',
    'AttackVector',
    'Threat',
    'SecurityControl'
]