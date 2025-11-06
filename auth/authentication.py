"""
User Authentication System - Enterprise Authentication Implementation (FIXED JWT)
JWT, RBAC, Rate Limiting, Session Management, Audit Logging
FIXED: CRITICAL JWT Error Classes, Rate Limiter Improvements
"""

import jwt
import bcrypt
import time
import asyncio
import logging
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
from collections import deque
import uuid

# Import models
from .models import User, Role, Permission, Session, AuditLog, AuditEventType

# Logging Configuration
logger = logging.getLogger(__name__)

# === EXCEPTION CLASSES ===

class AuthenticationError(Exception):
    """Authentication error"""
    pass

class AuthorizationError(Exception):
    """Authorization error"""
    pass

class RateLimitExceededError(Exception):
    """Rate limit exceeded error"""
    pass

class UserNotFoundError(AuthenticationError):
    """User not found error"""
    pass

class InvalidCredentialsError(AuthenticationError):
    """Invalid credentials error"""
    pass

class TokenExpiredError(AuthenticationError):
    """Token expired error"""
    pass

# === JWT MANAGER ===

class JWTManager:
    """JWT token management"""
    
    def __init__(self, secret_key: str = "secret-key-for-testing", algorithm: str = "HS256"):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire_minutes = 30
        self.refresh_token_expire_days = 7
        
    async def generate_access_token(self, user_data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Generate access token"""
        to_encode = user_data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        
        to_encode.update({"exp": expire, "type": "access"})
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    async def generate_refresh_token(self, user_id: str) -> str:
        """Generate refresh token"""
        to_encode = {
            "user_id": user_id,
            "type": "refresh",
            "jti": str(uuid.uuid4())
        }
        
        expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire_days)
        to_encode.update({"exp": expire})
        
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    async def validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Validate token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.PyJWTError:  # Fixed: Use PyJWTError instead of JWTError
            return None
    
    async def refresh_access_token(self, refresh_token: str) -> str:
        """Refresh access token using refresh token"""
        payload = await self.validate_token(refresh_token)
        
        if not payload or payload.get("type") != "refresh":
            raise AuthenticationError("Invalid refresh token")
        
        user_id = payload.get("user_id")
        if not user_id:
            raise AuthenticationError("Invalid refresh token payload")
        
        user_data = {"user_id": user_id}
        return await self.generate_access_token(user_data)
    
    def decode_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Decode token without validation"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except:
            return None

# === RBAC MANAGER ===

class RBACManager:
    """Role-Based Access Control manager"""
    
    def __init__(self):
        self.user_roles: Dict[str, List[str]] = {}
        self.role_permissions: Dict[str, List[str]] = {}
        self._initialize_default_roles()
    
    def _initialize_default_roles(self):
        """Initialize default roles and permissions"""
        # Default roles with permissions
        role_definitions = {
            'admin': ['admin:*', 'user:*', 'campaign:*', 'report:*'],
            'editor': ['campaign:read', 'campaign:write', 'campaign:delete', 'user:read'],
            'user': ['campaign:read', 'user:read'],
            'viewer': ['campaign:read', 'user:read']
        }
        
        for role, permissions in role_definitions.items():
            self.role_permissions[role] = permissions
    
    async def assign_roles(self, user_id: str, roles: List[str]) -> None:
        """Assign roles to user"""
        # Validate roles exist
        for role in roles:
            if role not in self.role_permissions:
                raise ValueError(f"Role '{role}' does not exist")
        
        self.user_roles[user_id] = roles.copy()
        logger.info(f"Assigned roles {roles} to user {user_id}")
    
    async def remove_role(self, user_id: str, role: str) -> None:
        """Remove role from user"""
        if user_id in self.user_roles:
            if role in self.user_roles[user_id]:
                self.user_roles[user_id].remove(role)
                logger.info(f"Removed role '{role}' from user {user_id}")
    
    async def get_user_roles(self, user_id: str) -> List[str]:
        """Get user roles"""
        return self.user_roles.get(user_id, [])
    
    async def get_user_permissions(self, user_id: str) -> List[str]:
        """Get user permissions based on roles"""
        roles = await self.get_user_roles(user_id)
        permissions = set()
        
        for role in roles:
            if role in self.role_permissions:
                permissions.update(self.role_permissions[role])
        
        return list(permissions)
    
    async def check_permission(self, user_id: str, required_permission: str) -> bool:
        """Check if user has specific permission"""
        permissions = await self.get_user_permissions(user_id)
        
        # Check exact permission
        if required_permission in permissions:
            return True
        
        # Check wildcard permissions
        resource, action = required_permission.split(':', 1) if ':' in required_permission else (required_permission, '')
        
        for permission in permissions:
            if ':' in permission:
                perm_resource, perm_action = permission.split(':', 1)
                
                # Check admin wildcard
                if perm_resource == 'admin' and perm_action == '*':
                    return True
                
                # Check resource wildcard
                if perm_resource == resource and perm_action == '*':
                    return True
                
                # Check full wildcard
                if permission == '*':
                    return True
        
        return False

# === SESSION MANAGER ===

class SessionManager:
    """Session management"""
    
    def __init__(self):
        self.sessions: Dict[str, Session] = {}
    
    async def create_session(self, session_data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> Session:
        """Create new session"""
        session_id = str(uuid.uuid4())
        
        if expires_delta:
            expires_at = datetime.utcnow() + expires_delta
        else:
            expires_at = datetime.utcnow() + timedelta(hours=24)
        
        session = Session(
            id=session_id,
            user_id=session_data['user_id'],
            ip_address=session_data.get('ip_address', ''),
            user_agent=session_data.get('user_agent', ''),
            expires_at=expires_at
        )
        
        self.sessions[session_id] = session
        logger.info(f"Created session {session_id} for user {session_data['user_id']}")
        
        return session
    
    async def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID"""
        session = self.sessions.get(session_id)
        
        if session and session.is_expired:
            # Remove expired session
            await self.revoke_session(session_id)
            return None
        
        return session
    
    async def revoke_session(self, session_id: str) -> bool:
        """Revoke session"""
        if session_id in self.sessions:
            session = self.sessions[session_id]
            session.status = session.status.__class__.REVOKED
            del self.sessions[session_id]
            logger.info(f"Revoked session {session_id}")
            return True
        return False
    
    async def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions"""
        expired_count = 0
        current_time = datetime.utcnow()
        
        session_ids_to_remove = []
        for session_id, session in self.sessions.items():
            if session.is_expired:
                session_ids_to_remove.append(session_id)
        
        for session_id in session_ids_to_remove:
            await self.revoke_session(session_id)
            expired_count += 1
        
        if expired_count > 0:
            logger.info(f"Cleaned up {expired_count} expired sessions")
        
        return expired_count

# === RATE LIMITER ===

@dataclass
class RateLimitEntry:
    """Rate limit tracking entry"""
    count: int
    window_start: float
    requests: deque

class RateLimiter:
    """
    Production-ready rate limiting system
    Features:
    - Sliding window rate limiting
    - Multiple rate limit strategies
    - Per-IP, per-user, and global limits
    - Burst allowance
    - Adaptive rate limiting
    """
    
    def __init__(self):
        self.request_counts: Dict[str, List[RateLimitEntry]] = {}
        self.default_limits = {
            'login_attempts': {'limit': 5, 'window': 300},  # 5 attempts per 5 minutes
            'api_requests': {'limit': 100, 'window': 60},   # 100 requests per minute
            'password_reset': {'limit': 3, 'window': 3600}  # 3 resets per hour
        }
        self.burst_allowance = 10  # Allow burst over limit
        self.adaptive_enabled = True
        
    async def allow_request(
        self,
        key: str,
        limit: int = 60,
        window: int = 60,
        burst_allow: bool = True
    ) -> bool:
        """
        Enhanced rate limiting with sliding window and burst allowance
        """
        current_time = time.time()
        
        # Initialize key if not exists
        if key not in self.request_counts:
            self.request_counts[key] = []
        
        # Clean old entries outside current window
        self.request_counts[key] = [
            entry for entry in self.request_counts[key]
            if current_time - entry.window_start < window
        ]
        
        # Calculate current window start
        window_start = current_time - window
        
        # Get or create current window entry
        if (self.request_counts[key] and
            current_time - self.request_counts[key][-1].window_start < window):
            current_entry = self.request_counts[key][-1]
        else:
            current_entry = RateLimitEntry(
                count=0,
                window_start=window_start,
                requests=deque()
            )
            self.request_counts[key].append(current_entry)
        
        # Add current request timestamp
        current_entry.requests.append(current_time)
        current_entry.count = len(current_entry.requests)
        
        # Calculate effective limit with burst allowance
        effective_limit = limit + (self.burst_allowance if burst_allow else 0)
        
        # Check rate limit
        if current_entry.count <= effective_limit:
            return True
        
        # If adaptive rate limiting is enabled, check if we can extend limit
        if self.adaptive_enabled:
            return await self._check_adaptive_rate_limiting(key, limit, window, current_time)
        
        return False
    
    async def _check_adaptive_rate_limiting(
        self,
        key: str,
        base_limit: int,
        window: int,
        current_time: float
    ) -> bool:
        """
        Adaptive rate limiting - extend limits for trusted clients
        """
        # Check if this is a trusted IP/user (simplified logic)
        if self._is_trusted_client(key):
            # Allow 50% more requests for trusted clients
            trusted_limit = int(base_limit * 1.5)
            if self._get_current_request_count(key) <= trusted_limit:
                return True
        
        # Check if it's a burst request (check recent request pattern)
        recent_requests = self._get_recent_requests(key, window, current_time)
        if len(recent_requests) < base_limit * 2:  # Less than 2x base limit
            return True
        
        return False
    
    def _is_trusted_client(self, key: str) -> bool:
        """Determine if client is trusted"""
        # Simple heuristic - in production, this would be more sophisticated
        if ':' in key:
            parts = key.split(':')
            if parts[0] == 'user':
                # Trusted users could be determined by user tier, etc.
                return True
            elif parts[0] == 'ip':
                # Trusted IPs could be from whitelist
                return True
        return False
    
    def _get_current_request_count(self, key: str) -> int:
        """Get current request count for key"""
        if key not in self.request_counts:
            return 0
        
        current_time = time.time()
        window_start = current_time - 60  # 1 minute window
        
        return sum(
            len(entry.requests)
            for entry in self.request_counts[key]
            if entry.window_start >= window_start
        )
    
    def _get_recent_requests(self, key: str, window: int, current_time: float) -> List[float]:
        """Get recent request timestamps"""
        if key not in self.request_counts:
            return []
        
        window_start = current_time - window
        recent_requests = []
        
        for entry in self.request_counts[key]:
            for req_time in entry.requests:
                if req_time >= window_start:
                    recent_requests.append(req_time)
        
        return recent_requests
    
    async def reset_limit(self, key: str) -> None:
        """Reset rate limit for key"""
        if key in self.request_counts:
            del self.request_counts[key]
    
    async def get_rate_limit_status(self, key: str, limit: int = 60, window: int = 60) -> Dict[str, Any]:
        """Get current rate limit status"""
        current_time = time.time()
        
        if key not in self.request_counts:
            return {
                'allowed': True,
                'remaining': limit,
                'reset_time': current_time + window,
                'limit': limit,
                'window': window
            }
        
        # Count requests in current window
        window_start = current_time - window
        current_requests = 0
        
        for entry in self.request_counts[key]:
            for req_time in entry.requests:
                if req_time >= window_start:
                    current_requests += 1
        
        remaining = max(0, limit - current_requests)
        allowed = current_requests < limit
        
        # Calculate when limit resets
        reset_times = []
        for entry in self.request_counts[key]:
            if entry.window_start >= window_start:
                reset_times.append(entry.window_start + window)
        
        reset_time = min(reset_times) if reset_times else current_time + window
        
        return {
            'allowed': allowed,
            'remaining': remaining,
            'reset_time': reset_time,
            'limit': limit,
            'window': window,
            'current_requests': current_requests
        }

# === AUDIT LOGGER ===

class AuditLogger:
    """Audit logging system"""
    
    def __init__(self):
        self.audit_logs: List[AuditLog] = []
        self.max_logs = 10000  # Keep last 10k logs
    
    async def log_event(self, event_data: Dict[str, Any]) -> None:
        """Log audit event"""
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            event_type=AuditEventType(event_data['event_type']),
            user_id=event_data.get('user_id'),
            resource=event_data.get('resource'),
            resource_id=event_data.get('resource_id'),
            action=event_data.get('action'),
            details=event_data.get('details', {}),
            ip_address=event_data.get('ip_address'),
            user_agent=event_data.get('user_agent'),
            session_id=event_data.get('session_id')
        )
        
        self.audit_logs.append(audit_log)
        
        # Keep only recent logs
        if len(self.audit_logs) > self.max_logs:
            self.audit_logs = self.audit_logs[-self.max_logs:]
        
        logger.info(f"Audit log: {event_data['event_type']} for user {event_data.get('user_id')}")
    
    async def get_recent_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent audit logs"""
        return [log.to_dict() for log in self.audit_logs[-limit:]]
    
    async def get_user_logs(self, user_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get logs for specific user"""
        user_logs = [
            log for log in self.audit_logs 
            if log.user_id == user_id
        ]
        return [log.to_dict() for log in user_logs[-limit:]]

# === USER MANAGER ===

class UserManager:
    """User management"""
    
    def __init__(self):
        self.users: Dict[str, User] = {}
        self.jwt_manager = JWTManager()
        self.rbac_manager = RBACManager()
        self.audit_logger = AuditLogger()
    
    async def create_user(self, user_data: Dict[str, Any]) -> User:
        """Create new user"""
        user_id = str(uuid.uuid4())
        
        # Hash password
        password_hash = bcrypt.hashpw(
            user_data['password'].encode('utf-8'), 
            bcrypt.gensalt(rounds=12)
        ).decode('utf-8')
        
        user = User(
            id=user_id,
            email=user_data['email'],
            username=user_data['username'],
            first_name=user_data['first_name'],
            last_name=user_data['last_name'],
            password_hash=password_hash
        )
        
        self.users[user_id] = user
        
        # Assign default role
        await self.rbac_manager.assign_roles(user_id, ['user'])
        
        # Log user creation
        await self.audit_logger.log_event({
            'event_type': 'user_created',
            'user_id': user_id,
            'details': {'email': user_data['email'], 'username': user_data['username']}
        })
        
        return user
    
    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate user"""
        # Find user by email
        user = None
        for u in self.users.values():
            if u.email == email:
                user = u
                break
        
        if not user:
            await self.audit_logger.log_event({
                'event_type': 'user_login',
                'details': {'email': email, 'success': False, 'reason': 'user_not_found'}
            })
            return None
        
        # Check password
        if not bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
            await self.audit_logger.log_event({
                'event_type': 'user_login',
                'user_id': user.id,
                'details': {'email': email, 'success': False, 'reason': 'invalid_password'}
            })
            return None
        
        # Update last login
        user.last_login = datetime.utcnow()
        
        # Log successful login
        await self.audit_logger.log_event({
            'event_type': 'user_login',
            'user_id': user.id,
            'details': {'email': email, 'success': True}
        })
        
        return user
    
    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        return self.users.get(user_id)
    
    async def get_user_permissions(self, user_id: str) -> List[str]:
        """Get user permissions"""
        return await self.rbac_manager.get_user_permissions(user_id)

# === AUTHENTICATION MANAGER ===

class AuthenticationManager:
    """Main authentication manager"""
    
    def __init__(self):
        self.user_manager = UserManager()
        self.jwt_manager = JWTManager()
        self.rbac_manager = RBACManager()
        self.session_manager = SessionManager()
        self.rate_limiter = RateLimiter()
        self.audit_logger = AuditLogger()
    
    async def login(self, email: str, password: str, ip_address: str = "", user_agent: str = "") -> Dict[str, Any]:
        """User login"""
        # Check rate limiting
        rate_limit_key = f"login:{email}"
        if not await self.rate_limiter.allow_request(rate_limit_key, limit=5, window=300):
            raise RateLimitExceededError("Too many login attempts")
        
        # Authenticate user
        user = await self.user_manager.authenticate_user(email, password)
        
        if not user:
            raise InvalidCredentialsError("Invalid email or password")
        
        # Create session
        session_data = {
            'user_id': user.id,
            'ip_address': ip_address,
            'user_agent': user_agent
        }
        session = await self.session_manager.create_session(session_data)
        
        # Generate tokens
        user_data = {
            'user_id': user.id,
            'email': user.email,
            'username': user.username,
            'roles': user.roles,
            'permissions': await self.user_manager.get_user_permissions(user.id)
        }
        
        access_token = await self.jwt_manager.generate_access_token(user_data)
        refresh_token = await self.jwt_manager.generate_refresh_token(user.id)
        
        return {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict(),
            'session_id': session.id,
            'expires_at': session.expires_at.isoformat()
        }
    
    async def refresh_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token"""
        try:
            new_access_token = await self.jwt_manager.refresh_access_token(refresh_token)
            return {
                'access_token': new_access_token,
                'token_type': 'bearer'
            }
        except AuthenticationError as e:
            raise AuthenticationError(f"Invalid refresh token: {str(e)}")
    
    async def logout(self, session_id: str) -> bool:
        """User logout"""
        return await self.session_manager.revoke_session(session_id)
    
    async def validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Validate access token"""
        return await self.jwt_manager.validate_token(token)
    
    async def check_permission(self, token: str, required_permission: str) -> bool:
        """Check user permission using token"""
        payload = await self.jwt_manager.validate_token(token)
        
        if not payload:
            return False
        
        user_id = payload.get('user_id')
        if not user_id:
            return False
        
        return await self.rbac_manager.check_permission(user_id, required_permission)
    
    async def get_user_from_token(self, token: str) -> Optional[User]:
        """Get user from token"""
        payload = await self.jwt_manager.validate_token(token)
        
        if not payload:
            return None
        
        user_id = payload.get('user_id')
        if not user_id:
            return None
        
        return await self.user_manager.get_user_by_id(user_id)

# === EXPORT MAIN CLASSES ===
__all__ = [
    'AuthenticationManager',
    'UserManager',
    'JWTManager', 
    'RBACManager',
    'SessionManager',
    'AuditLogger',
    'RateLimiter',
    'AuthenticationError',
    'AuthorizationError',
    'RateLimitExceededError',
    'UserNotFoundError',
    'InvalidCredentialsError',
    'TokenExpiredError'
]