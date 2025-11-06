# Enhanced Security Hardening System
# Marketing Platform Optimized - Advanced Security Implementation
# Created: 2025-11-05

import hashlib
import hmac
import json
import secrets
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import jwt
from flask import request, jsonify, g
import redis
import sqlite3
import logging
from dataclasses import dataclass
from enum import Enum
import rate_limit

class SecurityLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class SecurityEvent:
    event_id: str
    timestamp: datetime
    event_type: str
    severity: SecurityLevel
    source_ip: str
    user_id: Optional[str]
    details: Dict[str, Any]
    mitigated: bool = False

class EnhancedSecurityManager:
    """
    Enterprise-grade security implementation addressing identified vulnerabilities:
    - API Security Gaps
    - Authentication Weaknesses
    - Data Protection Risks
    - Infrastructure Security
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.redis_client = redis.Redis(host='localhost', port=6379, db=0)
        self.db_connection = sqlite3.connect('security.db')
        self.encryption_key = self._generate_encryption_key()
        self.jwt_secret = config.get('JWT_SECRET', secrets.token_hex(32))
        self.rate_limiter = rate_limit.RateLimiter()
        
        # Security event tracking
        self.security_events: List[SecurityEvent] = []
        
        # Initialize security database
        self._init_security_db()
        
        # Setup logging
        self.logger = logging.getLogger('security_manager')
        self.logger.setLevel(logging.INFO)
        
    def _generate_encryption_key(self) -> bytes:
        """Generate secure encryption key for data protection"""
        password = self.config.get('ENCRYPTION_PASSWORD', secrets.token_hex(32))
        salt = self.config.get('ENCRYPTION_SALT', secrets.token_bytes(16))
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key
    
    def _init_security_db(self):
        """Initialize security database for tracking and compliance"""
        cursor = self.db_connection.cursor()
        
        # Security events table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS security_events (
                event_id TEXT PRIMARY KEY,
                timestamp DATETIME,
                event_type TEXT,
                severity TEXT,
                source_ip TEXT,
                user_id TEXT,
                details TEXT,
                mitigated BOOLEAN
            )
        ''')
        
        # Failed login attempts
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS failed_logins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_ip TEXT,
                username TEXT,
                timestamp DATETIME,
                user_agent TEXT
            )
        ''')
        
        # API rate limit violations
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rate_limit_violations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_ip TEXT,
                endpoint TEXT,
                timestamp DATETIME,
                request_count INTEGER
            )
        ''')
        
        # Security metrics
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS security_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_type TEXT,
                value REAL,
                timestamp DATETIME
            )
        ''')
        
        self.db_connection.commit()
        
    def encrypt_sensitive_data(self, data: str) -> str:
        """Encrypt sensitive data for storage"""
        fernet = Fernet(self.encryption_key)
        encrypted_data = fernet.encrypt(data.encode())
        return base64.urlsafe_b64encode(encrypted_data).decode()
    
    def decrypt_sensitive_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data from storage"""
        fernet = Fernet(self.encryption_key)
        decoded_data = base64.urlsafe_b64decode(encrypted_data.encode())
        decrypted_data = fernet.decrypt(decoded_data)
        return decrypted_data.decode()
    
    def validate_input(self, data: Any, validation_rules: Dict[str, Any]) -> bool:
        """Comprehensive input validation to prevent injection attacks"""
        if isinstance(data, dict):
            for field, value in data.items():
                if field in validation_rules:
                    rules = validation_rules[field]
                    
                    # Type validation
                    if 'type' in rules:
                        if not isinstance(value, rules['type']):
                            return False
                    
                    # Length validation
                    if 'max_length' in rules and len(str(value)) > rules['max_length']:
                        return False
                    
                    # Pattern validation (regex)
                    if 'pattern' in rules:
                        import re
                        if not re.match(rules['pattern'], str(value)):
                            return False
                    
                    # SQL injection prevention - check for suspicious patterns
                    if self._contains_sql_injection(str(value)):
                        self._log_security_event(
                            "SQL_INJECTION_ATTEMPT",
                            SecurityLevel.CRITICAL,
                            {"suspicious_input": str(value)}
                        )
                        return False
                    
                    # XSS prevention
                    if self._contains_xss(str(value)):
                        self._log_security_event(
                            "XSS_ATTEMPT",
                            SecurityLevel.HIGH,
                            {"suspicious_input": str(value)}
                        )
                        return False
        
        return True
    
    def _contains_sql_injection(self, input_str: str) -> bool:
        """Detect potential SQL injection patterns"""
        sql_patterns = [
            r"(\bunion\b|\bselect\b|\binsert\b|\bupdate\b|\bdelete\b|\bdrop\b)",
            r"('|(\\x27)|(\\')|(;)|(\\x3B))",
            r"((\\x20)*(\\x09)*(\\x0A)*(\\x0D)*(\\x0D)*(\\x2F)*(\\x2A)|(\\*))",
            r"(\\|--|;|/\\*|\\*/)"
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, input_str, re.IGNORECASE):
                return True
        return False
    
    def _contains_xss(self, input_str: str) -> bool:
        """Detect potential XSS patterns"""
        xss_patterns = [
            r"<script[^>]*>.*?</script>",
            r"javascript:",
            r"on\\w+\\s*=",
            r"<iframe[^>]*>",
            r"<object[^>]*>",
            r"<embed[^>]*>",
            r"<link[^>]*>",
            r"<style[^>]*>.*?</style>"
        ]
        
        for pattern in xss_patterns:
            if re.search(pattern, input_str, re.IGNORECASE):
                return True
        return False
    
    def enforce_rate_limiting(self, endpoint: str, user_id: Optional[str] = None) -> bool:
        """Enhanced rate limiting with user and IP-based limits"""
        client_ip = request.remote_addr if request else "unknown"
        
        # IP-based rate limiting
        ip_key = f"rate_limit:ip:{client_ip}:{endpoint}"
        ip_limit = self.config.get('RATE_LIMIT_PER_IP', 100)
        ip_window = self.config.get('RATE_LIMIT_WINDOW', 3600)  # 1 hour
        
        # User-based rate limiting
        user_key = None
        user_limit = None
        if user_id:
            user_key = f"rate_limit:user:{user_id}:{endpoint}"
            user_limit = self.config.get('RATE_LIMIT_PER_USER', 1000)
        
        # Check IP rate limit
        ip_count = self.redis_client.get(ip_key)
        if ip_count and int(ip_count) >= ip_limit:
            self._log_security_event(
                "RATE_LIMIT_EXCEEDED",
                SecurityLevel.HIGH,
                {"endpoint": endpoint, "ip": client_ip, "count": int(ip_count)}
            )
            return False
        
        # Check user rate limit
        if user_key:
            user_count = self.redis_client.get(user_key)
            if user_count and int(user_count) >= user_limit:
                self._log_security_event(
                    "USER_RATE_LIMIT_EXCEEDED",
                    SecurityLevel.HIGH,
                    {"endpoint": endpoint, "user": user_id, "count": int(user_count)}
                )
                return False
        
        # Increment counters
        pipe = self.redis_client.pipeline()
        pipe.incr(ip_key)
        pipe.expire(ip_key, ip_window)
        
        if user_key:
            pipe.incr(user_key)
            pipe.expire(user_key, ip_window)
        
        pipe.execute()
        
        return True
    
    def validate_jwt_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Enhanced JWT validation with security checks"""
        try:
            # Decode token with additional security validations
            payload = jwt.decode(
                token,
                self.jwt_secret,
                algorithms=['HS256'],
                options={
                    'verify_signature': True,
                    'verify_exp': True,
                    'verify_iat': True,
                    'require': ['exp', 'iat']
                }
            )
            
            # Check for suspicious token patterns
            if self._is_suspicious_token(payload):
                self._log_security_event(
                    "SUSPICIOUS_JWT_TOKEN",
                    SecurityLevel.HIGH,
                    {"payload": payload}
                )
                return None
            
            return payload
            
        except jwt.ExpiredSignatureError:
            self._log_security_event("EXPIRED_JWT_TOKEN", SecurityLevel.MEDIUM, {})
            return None
        except jwt.InvalidTokenError:
            self._log_security_event("INVALID_JWT_TOKEN", SecurityLevel.HIGH, {})
            return None
    
    def _is_suspicious_token(self, payload: Dict[str, Any]) -> bool:
        """Detect suspicious JWT token patterns"""
        # Check for unusually long tokens
        token_size = len(json.dumps(payload))
        if token_size > 10000:  # Suspiciously large token
            return True
        
        # Check for unusual claim patterns
        unusual_claims = ['admin', 'root', 'bypass', 'debug']
        for claim in unusual_claims:
            if any(claim.lower() in str(v).lower() for v in payload.values()):
                return True
        
        return False
    
    def implement_account_lockout(self, username: str, source_ip: str) -> bool:
        """Implement account lockout after failed login attempts"""
        # Check for existing lockout
        lockout_key = f"account_lockout:{username}:{source_ip}"
        lockout_duration = self.config.get('ACCOUNT_LOCKOUT_DURATION', 1800)  # 30 minutes
        max_attempts = self.config.get('MAX_LOGIN_ATTEMPTS', 5)
        
        if self.redis_client.get(lockout_key):
            return False  # Account is locked
        
        # Check recent failed attempts
        failed_attempts_key = f"failed_attempts:{username}:{source_ip}"
        failed_count = self.redis_client.get(failed_attempts_key) or 0
        
        if int(failed_count) >= max_attempts:
            # Lock account
            self.redis_client.setex(lockout_key, lockout_duration, "locked")
            
            self._log_security_event(
                "ACCOUNT_LOCKED",
                SecurityLevel.MEDIUM,
                {
                    "username": username,
                    "source_ip": source_ip,
                    "attempts": failed_count
                }
            )
            
            return False
        
        return True
    
    def record_failed_login(self, username: str, source_ip: str, user_agent: str):
        """Record failed login attempts for monitoring and security"""
        timestamp = datetime.now()
        
        # Record in database
        cursor = self.db_connection.cursor()
        cursor.execute(
            "INSERT INTO failed_logins (source_ip, username, timestamp, user_agent) VALUES (?, ?, ?, ?)",
            (source_ip, username, timestamp, user_agent)
        )
        self.db_connection.commit()
        
        # Update Redis counter
        failed_attempts_key = f"failed_attempts:{username}:{source_ip}"
        self.redis_client.incr(failed_attempts_key)
        self.redis_client.expire(failed_attempts_key, 3600)  # 1 hour window
        
        # Check for brute force pattern
        self._analyze_brute_force_pattern(source_ip, username)
    
    def _analyze_brute_force_pattern(self, source_ip: str, username: str):
        """Analyze and detect brute force attack patterns"""
        # Get recent failed attempts
        recent_attempts = []
        for key in self.redis_client.scan_iter(f"failed_attempts:*:{source_ip}"):
            count = self.redis_client.get(key)
            if count and int(count) > 10:  # More than 10 attempts
                recent_attempts.append((key, count))
        
        if len(recent_attempts) > 5:
            self._log_security_event(
                "BRUTE_FORCE_DETECTED",
                SecurityLevel.CRITICAL,
                {
                    "source_ip": source_ip,
                    "failed_attempts": len(recent_attempts),
                    "accounts_targeted": [key.split(':')[2] for key, _ in recent_attempts]
                }
            )
            
            # Temporarily block the IP
            self.redis_client.setex(f"ip_block:{source_ip}", 3600, "blocked")
    
    def _log_security_event(self, event_type: str, severity: SecurityLevel, details: Dict[str, Any]):
        """Log security events for monitoring and compliance"""
        event = SecurityEvent(
            event_id=secrets.token_hex(16),
            timestamp=datetime.now(),
            event_type=event_type,
            severity=severity,
            source_ip=request.remote_addr if request else "unknown",
            user_id=details.get('user_id'),
            details=details
        )
        
        self.security_events.append(event)
        
        # Store in database
        cursor = self.db_connection.cursor()
        cursor.execute(
            "INSERT INTO security_events (event_id, timestamp, event_type, severity, source_ip, user_id, details, mitigated) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                event.event_id,
                event.timestamp,
                event.event_type,
                event.severity.value,
                event.source_ip,
                event.user_id,
                json.dumps(event.details),
                event.mitigated
            )
        )
        self.db_connection.commit()
        
        # Alert on critical events
        if severity == SecurityLevel.CRITICAL:
            self._trigger_security_alert(event)
        
        # Log to application logger
        self.logger.warning(f"Security Event: {event_type} - {details}")
    
    def _trigger_security_alert(self, event: SecurityEvent):
        """Trigger immediate security alerts for critical events"""
        alert_data = {
            "event_id": event.event_id,
            "timestamp": event.timestamp.isoformat(),
            "event_type": event.event_type,
            "severity": event.severity.value,
            "source_ip": event.source_ip,
            "details": event.details
        }
        
        # In production, this would send alerts via email, Slack, etc.
        print(f"🚨 CRITICAL SECURITY ALERT: {json.dumps(alert_data, indent=2)}")
        
        # Store alert for compliance
        self.redis_client.setex(
            f"security_alert:{event.event_id}",
            86400,  # 24 hours
            json.dumps(alert_data)
        )
    
    def generate_security_report(self) -> Dict[str, Any]:
        """Generate comprehensive security report for compliance and monitoring"""
        now = datetime.now()
        last_24h = now - timedelta(hours=24)
        last_7d = now - timedelta(days=7)
        
        cursor = self.db_connection.cursor()
        
        # Get security metrics
        cursor.execute(
            "SELECT COUNT(*) FROM security_events WHERE timestamp > ?",
            (last_24h,)
        )
        events_24h = cursor.fetchone()[0]
        
        cursor.execute(
            "SELECT COUNT(*) FROM failed_logins WHERE timestamp > ?",
            (last_24h,)
        )
        failed_logins_24h = cursor.fetchone()[0]
        
        cursor.execute(
            "SELECT COUNT(*) FROM rate_limit_violations WHERE timestamp > ?",
            (last_24h,)
        )
        rate_limit_violations_24h = cursor.fetchone()[0]
        
        # Get security events by severity
        cursor.execute(
            "SELECT severity, COUNT(*) FROM security_events WHERE timestamp > ? GROUP BY severity",
            (last_7d,)
        )
        events_by_severity = dict(cursor.fetchall())
        
        # Get top attack sources
        cursor.execute(
            "SELECT source_ip, COUNT(*) FROM security_events WHERE timestamp > ? GROUP BY source_ip ORDER BY COUNT(*) DESC LIMIT 10",
            (last_24h,)
        )
        top_attack_sources = cursor.fetchall()
        
        return {
            "report_timestamp": now.isoformat(),
            "period": "24_hours",
            "metrics": {
                "total_security_events": events_24h,
                "failed_login_attempts": failed_logins_24h,
                "rate_limit_violations": rate_limit_violations_24h,
                "events_by_severity": events_by_severity,
                "top_attack_sources": top_attack_sources
            },
            "security_posture": {
                "overall_status": "SECURE" if events_24h < 10 else "AT_RISK",
                "critical_events": events_by_severity.get('critical', 0),
                "recommendations": self._generate_security_recommendations(events_24h, events_by_severity)
            }
        }
    
    def _generate_security_recommendations(self, events_24h: int, events_by_severity: Dict[str, int]) -> List[str]:
        """Generate security recommendations based on recent events"""
        recommendations = []
        
        if events_24h > 50:
            recommendations.append("Consider implementing additional rate limiting and IP blocking")
        
        if events_by_severity.get('critical', 0) > 0:
            recommendations.append("Immediate investigation required for critical security events")
        
        if events_by_severity.get('high', 0) > 10:
            recommendations.append("Review security policies and implement additional monitoring")
        
        recommendations.extend([
            "Regular security audits and penetration testing",
            "Keep all dependencies updated and patched",
            "Implement security headers (CSP, HSTS, etc.)",
            "Enable comprehensive audit logging",
            "Regular backup and disaster recovery testing"
        ])
        
        return recommendations
    
    def validate_cors_config(self, origin: str, method: str, headers: str) -> bool:
        """Validate CORS configuration to prevent misconfiguration"""
        allowed_origins = self.config.get('CORS_ALLOWED_ORIGINS', [])
        allowed_methods = self.config.get('CORS_ALLOWED_METHODS', ['GET', 'POST', 'PUT', 'DELETE'])
        allowed_headers = self.config.get('CORS_ALLOWED_HEADERS', ['Content-Type', 'Authorization'])
        
        # Check origin (exact match or wildcard)
        if allowed_origins and origin not in allowed_origins and '*' not in allowed_origins:
            return False
        
        # Check method
        if method not in allowed_methods:
            return False
        
        # Check headers (basic validation)
        if headers:
            requested_headers = [h.strip() for h in headers.split(',')]
            for header in requested_headers:
                if header not in allowed_headers:
                    return False
        
        return True
    
    def implement_security_headers(self) -> Dict[str, str]:
        """Implement comprehensive security headers"""
        headers = {
            'Content-Security-Policy': "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'",
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Referrer-Policy': 'strict-origin-when-cross-origin',
            'Permissions-Policy': 'geolocation=(), microphone=(), camera=()'
        }
        
        return headers

# Security middleware for Flask integration
class SecurityMiddleware:
    """Flask middleware for security enforcement"""
    
    def __init__(self, app, security_manager: EnhancedSecurityManager):
        self.app = app
        self.security_manager = security_manager
        self.setup_middleware()
    
    def setup_middleware(self):
        """Setup security middleware"""
        
        @self.app.before_request
        def before_request():
            # Rate limiting
            endpoint = request.endpoint or 'unknown'
            user_id = self._get_user_id_from_token()
            
            if not self.security_manager.enforce_rate_limiting(endpoint, user_id):
                return jsonify({"error": "Rate limit exceeded"}), 429
            
            # Input validation
            if request.is_json:
                validation_rules = {
                    'username': {'type': str, 'max_length': 50, 'pattern': r'^[a-zA-Z0-9_-]+$'},
                    'email': {'type': str, 'max_length': 100, 'pattern': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'},
                    'password': {'type': str, 'max_length': 128}
                }
                
                if not self.security_manager.validate_input(request.get_json(), validation_rules):
                    return jsonify({"error": "Invalid input data"}), 400
            
            # CORS validation
            if request.method == 'OPTIONS':
                origin = request.headers.get('Origin')
                if origin and not self.security_manager.validate_cors_config(
                    origin, request.method, request.headers.get('Access-Control-Request-Headers', '')
                ):
                    return jsonify({"error": "CORS policy violation"}), 403
        
        @self.app.after_request
        def after_request(response):
            # Add security headers
            security_headers = self.security_manager.implement_security_headers()
            for header, value in security_headers.items():
                response.headers[header] = value
            
            return response
    
    def _get_user_id_from_token(self) -> Optional[str]:
        """Extract user ID from JWT token"""
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header[7:]
            payload = self.security_manager.validate_jwt_token(token)
            return payload.get('user_id') if payload else None
        return None

# Example usage and configuration
if __name__ == "__main__":
    # Security configuration
    security_config = {
        'JWT_SECRET': secrets.token_hex(32),
        'ENCRYPTION_PASSWORD': secrets.token_hex(32),
        'ENCRYPTION_SALT': secrets.token_bytes(16),
        'RATE_LIMIT_PER_IP': 100,
        'RATE_LIMIT_PER_USER': 1000,
        'RATE_LIMIT_WINDOW': 3600,
        'ACCOUNT_LOCKOUT_DURATION': 1800,
        'MAX_LOGIN_ATTEMPTS': 5,
        'CORS_ALLOWED_ORIGINS': ['https://app.example.com'],
        'CORS_ALLOWED_METHODS': ['GET', 'POST', 'PUT', 'DELETE'],
        'CORS_ALLOWED_HEADERS': ['Content-Type', 'Authorization']
    }
    
    # Initialize security manager
    security_manager = EnhancedSecurityManager(security_config)
    
    # Generate security report
    report = security_manager.generate_security_report()
    print("Security Report:", json.dumps(report, indent=2))