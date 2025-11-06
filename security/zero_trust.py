"""
Zero Trust Security Architecture Implementation
Enterprise-grade security framework with continuous verification
"""

import asyncio
import hashlib
import hmac
import json
import logging
import secrets
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, asdict
from enum import Enum
import jwt
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

logger = logging.getLogger(__name__)

class TrustLevel(Enum):
    UNKNOWN = "unknown"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class RiskCategory(Enum):
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    DATA_ACCESS = "data_access"
    NETWORK = "network"
    DEVICE = "device"
    BEHAVIOR = "behavior"
    LOCATION = "location"

@dataclass
class TrustScore:
    """Trust score calculation for Zero Trust evaluation"""
    user_id: str
    device_id: str
    ip_address: str
    trust_level: TrustLevel
    confidence_score: float  # 0.0 - 1.0
    risk_factors: List[RiskCategory]
    last_verification: datetime
    access_context: Dict[str, Any]

class DeviceFingerprint:
    """Device fingerprinting for identity verification"""
    
    def __init__(self):
        self.trusted_devices: Dict[str, Dict[str, Any]] = {}
        
    def generate_fingerprint(self, request_data: Dict[str, Any]) -> str:
        """Generate device fingerprint from request data"""
        fingerprint_data = {
            'user_agent': request_data.get('user_agent', ''),
            'accept_language': request_data.get('accept_language', ''),
            'accept_encoding': request_data.get('accept_encoding', ''),
            'screen_resolution': request_data.get('screen_resolution', ''),
            'timezone': request_data.get('timezone', ''),
            'plugins': request_data.get('plugins', [])
        }
        
        # Create hash of fingerprint data
        fingerprint_string = json.dumps(fingerprint_data, sort_keys=True)
        fingerprint_hash = hashlib.sha256(fingerprint_string.encode()).hexdigest()
        
        return fingerprint_hash
    
    def is_trusted_device(self, user_id: str, fingerprint: str) -> bool:
        """Check if device is trusted"""
        user_devices = self.trusted_devices.get(user_id, {})
        return fingerprint in user_devices
    
    def register_device(self, user_id: str, fingerprint: str, device_info: Dict[str, Any]):
        """Register new device as trusted"""
        if user_id not in self.trusted_devices:
            self.trusted_devices[user_id] = {}
            
        self.trusted_devices[user_id][fingerprint] = {
            'first_seen': datetime.utcnow(),
            'last_seen': datetime.utcnow(),
            'device_info': device_info,
            'verification_count': 0
        }

class BehavioralAnalysis:
    """Behavioral analysis for anomaly detection"""
    
    def __init__(self):
        self.user_behaviors: Dict[str, Dict[str, Any]] = {}
        
    def analyze_behavior(self, user_id: str, action: str, context: Dict[str, Any]) -> Dict[str, float]:
        """Analyze user behavior patterns"""
        user_history = self.user_behaviors.get(user_id, {
            'actions': [],
            'times': [],
            'locations': [],
            'devices': [],
            'anomaly_count': 0
        })
        
        # Calculate behavioral metrics
        current_time = datetime.utcnow()
        
        # Time-based analysis
        hour = current_time.hour
        typical_hours = user_history.get('times', [])
        
        # Location-based analysis
        location = context.get('ip_address', '')
        typical_locations = user_history.get('locations', [])
        
        # Device-based analysis
        device_id = context.get('device_id', '')
        typical_devices = user_history.get('devices', [])
        
        # Calculate anomaly scores
        time_anomaly = self._calculate_time_anomaly(hour, typical_hours)
        location_anomaly = self._calculate_location_anomaly(location, typical_locations)
        device_anomaly = self._calculate_device_anomaly(device_id, typical_devices)
        
        # Update user history
        user_history['actions'].append(action)
        user_history['times'].append(hour)
        user_history['locations'].append(location)
        user_history['devices'].append(device_id)
        
        # Keep only recent history (last 100 entries)
        for key in ['actions', 'times', 'locations', 'devices']:
            if len(user_history[key]) > 100:
                user_history[key] = user_history[key][-100:]
        
        self.user_behaviors[user_id] = user_history
        
        return {
            'time_anomaly': time_anomaly,
            'location_anomaly': location_anomaly,
            'device_anomaly': device_anomaly,
            'overall_anomaly': (time_anomaly + location_anomaly + device_anomaly) / 3
        }
    
    def _calculate_time_anomaly(self, current_hour: int, typical_hours: List[int]) -> float:
        """Calculate time-based anomaly score"""
        if not typical_hours:
            return 0.5  # Unknown behavior
            
        # Check if current hour is within typical patterns
        hour_count = typical_hours.count(current_hour)
        total_samples = len(typical_hours)
        frequency = hour_count / total_samples if total_samples > 0 else 0
        
        # Lower frequency = higher anomaly
        return max(0, 1 - frequency * 2)
    
    def _calculate_location_anomaly(self, current_location: str, typical_locations: List[str]) -> float:
        """Calculate location-based anomaly score"""
        if not typical_locations:
            return 0.5
            
        location_count = typical_locations.count(current_location)
        total_samples = len(typical_locations)
        frequency = location_count / total_samples if total_samples > 0 else 0
        
        return max(0, 1 - frequency * 2)
    
    def _calculate_device_anomaly(self, current_device: str, typical_devices: List[str]) -> float:
        """Calculate device-based anomaly score"""
        if not typical_devices:
            return 0.5
            
        device_count = typical_devices.count(current_device)
        total_samples = len(typical_devices)
        frequency = device_count / total_samples if total_samples > 0 else 0
        
        return max(0, 1 - frequency * 2)

class ZeroTrustEngine:
    """Core Zero Trust Security Engine"""
    
    def __init__(self):
        self.device_fingerprint = DeviceFingerprint()
        self.behavioral_analysis = BehavioralAnalysis()
        self.trust_scores: Dict[str, TrustScore] = {}
        self.security_policies: Dict[str, Any] = {}
        
        # Initialize security policies
        self._initialize_security_policies()
    
    def _initialize_security_policies(self):
        """Initialize Zero Trust security policies"""
        self.security_policies = {
            'min_trust_level': TrustLevel.MEDIUM,
            'require_mfa_devices': [TrustLevel.LOW, TrustLevel.UNKNOWN],
            'max_anomaly_threshold': 0.7,
            'device_verification_required': True,
            'continuous_verification': True,
            'risk_based_access': True
        }
    
    async def evaluate_access_request(self, 
                                    user_id: str, 
                                    request_data: Dict[str, Any],
                                    resource: str,
                                    action: str) -> Dict[str, Any]:
        """Evaluate access request using Zero Trust principles"""
        
        # Generate device fingerprint
        device_fingerprint = self.device_fingerprint.generate_fingerprint(request_data)
        
        # Perform behavioral analysis
        behavior_scores = self.behavioral_analysis.analyze_behavior(
            user_id, action, request_data
        )
        
        # Calculate trust score
        trust_score = await self._calculate_trust_score(
            user_id, device_fingerprint, request_data, behavior_scores
        )
        
        # Evaluate security policies
        policy_compliance = self._evaluate_policies(trust_score, resource, action)
        
        # Determine access decision
        access_decision = self._make_access_decision(trust_score, policy_compliance, behavior_scores)
        
        # Log security event
        await self._log_security_event(user_id, device_fingerprint, access_decision, behavior_scores)
        
        return {
            'decision': access_decision['decision'],
            'trust_score': trust_score.confidence_score,
            'trust_level': trust_score.trust_level.value,
            'risk_factors': [rf.value for rf in trust_score.risk_factors],
            'anomaly_scores': behavior_scores,
            'policy_compliance': policy_compliance,
            'required_actions': access_decision.get('required_actions', []),
            'session_duration': access_decision.get('session_duration', 3600)  # Default 1 hour
        }
    
    async def _calculate_trust_score(self, 
                                   user_id: str,
                                   device_fingerprint: str,
                                   request_data: Dict[str, Any],
                                   behavior_scores: Dict[str, float]) -> TrustScore:
        """Calculate comprehensive trust score"""
        
        risk_factors: List[RiskCategory] = []
        confidence_score = 1.0
        
        # Check device trust
        is_trusted_device = self.device_fingerprint.is_trusted_device(user_id, device_fingerprint)
        if not is_trusted_device:
            risk_factors.append(RiskCategory.DEVICE)
            confidence_score *= 0.7
        
        # Check location
        ip_address = request_data.get('ip_address', '')
        if ip_address:
            # Simplified location check - in production, use geo-IP services
            confidence_score *= 0.9
        
        # Apply behavioral analysis
        overall_anomaly = behavior_scores.get('overall_anomaly', 0)
        confidence_score *= (1 - overall_anomaly * 0.3)
        
        if overall_anomaly > 0.6:
            risk_factors.append(RiskCategory.BEHAVIOR)
        
        # Determine trust level
        if confidence_score >= 0.9:
            trust_level = TrustLevel.HIGH
        elif confidence_score >= 0.7:
            trust_level = TrustLevel.MEDIUM
        elif confidence_score >= 0.5:
            trust_level = TrustLevel.LOW
        else:
            trust_level = TrustLevel.CRITICAL
            risk_factors.append(RiskCategory.AUTHENTICATION)
        
        return TrustScore(
            user_id=user_id,
            device_id=device_fingerprint,
            ip_address=ip_address,
            trust_level=trust_level,
            confidence_score=confidence_score,
            risk_factors=risk_factors,
            last_verification=datetime.utcnow(),
            access_context=request_data
        )
    
    def _evaluate_policies(self, trust_score: TrustScore, resource: str, action: str) -> Dict[str, Any]:
        """Evaluate security policies against trust score"""
        policy_compliance = {
            'min_trust_level_met': trust_score.trust_level.value in [
                level.value for level in [TrustLevel.MEDIUM, TrustLevel.HIGH]
            ],
            'mfa_required': trust_score.trust_level in [TrustLevel.LOW, TrustLevel.UNKNOWN],
            'device_verification_required': True,
            'continuous_verification_enabled': True,
            'risk_based_session': trust_score.confidence_score < 0.9
        }
        
        return policy_compliance
    
    def _make_access_decision(self, 
                            trust_score: TrustScore, 
                            policy_compliance: Dict[str, Any],
                            behavior_scores: Dict[str, float]) -> Dict[str, Any]:
        """Make final access decision"""
        
        # Check if minimum requirements are met
        if not policy_compliance['min_trust_level_met']:
            return {
                'decision': 'DENY',
                'reason': 'Insufficient trust level',
                'required_actions': ['upgrade_security', 'additional_verification']
            }
        
        # Check for critical risk factors
        if trust_score.trust_level == TrustLevel.CRITICAL:
            return {
                'decision': 'DENY',
                'reason': 'Critical security risk detected',
                'required_actions': ['security_review', 'manual_approval']
            }
        
        # Apply behavioral analysis
        if behavior_scores.get('overall_anomaly', 0) > 0.8:
            return {
                'decision': 'DENY',
                'reason': 'Behavioral anomaly detected',
                'required_actions': ['behavioral_verification']
            }
        
        # Grant access with conditions
        required_actions = []
        session_duration = 3600  # Default 1 hour
        
        if policy_compliance['mfa_required']:
            required_actions.append('multi_factor_authentication')
            session_duration = min(session_duration, 1800)  # 30 minutes
        
        if policy_compliance['risk_based_session']:
            session_duration = int(session_duration * trust_score.confidence_score)
        
        return {
            'decision': 'GRANT',
            'trust_level': trust_score.trust_level.value,
            'required_actions': required_actions,
            'session_duration': session_duration,
            'continuous_verification': policy_compliance['continuous_verification_enabled']
        }
    
    async def _log_security_event(self, 
                                user_id: str,
                                device_fingerprint: str,
                                access_decision: Dict[str, Any],
                                behavior_scores: Dict[str, float]):
        """Log security event for audit trail"""
        event_data = {
            'event_type': 'zero_trust_evaluation',
            'user_id': user_id,
            'device_fingerprint': device_fingerprint,
            'access_decision': access_decision['decision'],
            'behavior_anomaly_score': behavior_scores.get('overall_anomaly', 0),
            'timestamp': datetime.utcnow().isoformat(),
            'required_actions': access_decision.get('required_actions', [])
        }
        
        logger.info(f"Zero Trust Security Event: {json.dumps(event_data)}")

class ContinuousVerification:
    """Continuous verification for active sessions"""
    
    def __init__(self, zero_trust_engine: ZeroTrustEngine):
        self.zero_trust_engine = zero_trust_engine
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
        
    async def start_session(self, 
                          user_id: str, 
                          session_token: str,
                          request_data: Dict[str, Any]) -> str:
        """Start continuous verification session"""
        
        # Evaluate initial access
        evaluation_result = await self.zero_trust_engine.evaluate_access_request(
            user_id, request_data, 'session', 'start'
        )
        
        if evaluation_result['decision'] != 'GRANT':
            raise Exception("Access denied")
        
        # Create session with verification schedule
        session_data = {
            'user_id': user_id,
            'created_at': datetime.utcnow(),
            'last_verification': datetime.utcnow(),
            'verification_interval': self._calculate_verification_interval(evaluation_result),
            'trust_level': evaluation_result['trust_level'],
            'risk_factors': evaluation_result['risk_factors'],
            'required_actions': evaluation_result['required_actions'],
            'status': 'ACTIVE'
        }
        
        self.active_sessions[session_token] = session_data
        
        # Schedule next verification
        await self._schedule_verification(session_token)
        
        return session_token
    
    def _calculate_verification_interval(self, evaluation_result: Dict[str, Any]) -> int:
        """Calculate verification interval based on trust level"""
        trust_level = evaluation_result['trust_level']
        
        intervals = {
            'high': 3600,      # 1 hour
            'medium': 1800,    # 30 minutes
            'low': 600,        # 10 minutes
            'unknown': 300     # 5 minutes
        }
        
        return intervals.get(trust_level, 1800)
    
    async def _schedule_verification(self, session_token: str):
        """Schedule verification task"""
        session_data = self.active_sessions.get(session_token)
        if not session_data:
            return
        
        # In production, use proper task queue (Celery, RQ, etc.)
        verification_delay = session_data['verification_interval']
        
        # Log scheduled verification
        logger.info(f"Scheduled verification for session {session_token} in {verification_delay} seconds")
    
    async def verify_session(self, session_token: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Verify active session"""
        session_data = self.active_sessions.get(session_token)
        if not session_data:
            return {'decision': 'TERMINATE', 'reason': 'Invalid session'}
        
        # Perform re-evaluation
        user_id = session_data['user_id']
        evaluation_result = await self.zero_trust_engine.evaluate_access_request(
            user_id, request_data, 'session', 'verify'
        )
        
        # Update session data
        session_data['last_verification'] = datetime.utcnow()
        session_data['trust_level'] = evaluation_result['trust_level']
        
        if evaluation_result['decision'] != 'GRANT':
            session_data['status'] = 'TERMINATED'
            return {'decision': 'TERMINATE', 'reason': evaluation_result.get('reason', 'Policy violation')}
        
        return {'decision': 'CONTINUE', 'trust_level': evaluation_result['trust_level']}
    
    def terminate_session(self, session_token: str):
        """Terminate active session"""
        if session_token in self.active_sessions:
            self.active_sessions[session_token]['status'] = 'TERMINATED'
            del self.active_sessions[session_token]

# Export main classes
__all__ = [
    'ZeroTrustEngine',
    'ContinuousVerification',
    'TrustLevel',
    'RiskCategory',
    'TrustScore'
]