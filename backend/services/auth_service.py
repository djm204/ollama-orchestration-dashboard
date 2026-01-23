"""
Authentication and Authorization Service
Handles JWT token generation and validation
"""
import os
import jwt
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import logging

logger = logging.getLogger(__name__)

# Security scheme
security = HTTPBearer(auto_error=False)

# Configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY", secrets.token_urlsafe(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))  # 24 hours
AUTH_ENABLED = os.getenv("AUTH_ENABLED", "true").lower() == "true"

# Default API key for development (should be changed in production)
DEFAULT_API_KEY = os.getenv("API_KEY", None)


class AuthService:
    """Service for authentication and authorization"""
    
    @staticmethod
    def create_access_token(data: Dict, expires_delta: Optional[timedelta] = None) -> str:
        """Create a JWT access token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire, "iat": datetime.utcnow()})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt
    
    @staticmethod
    def verify_token(token: str) -> Dict:
        """Verify and decode a JWT token"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except jwt.JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    @staticmethod
    def verify_api_key(api_key: str) -> bool:
        """Verify API key"""
        if DEFAULT_API_KEY and api_key == DEFAULT_API_KEY:
            return True
        return False


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Dict:
    """
    Dependency to get current authenticated user
    Returns user info if authenticated, raises 401 if not
    """
    if not AUTH_ENABLED:
        # Authentication disabled - return default user
        return {"username": "anonymous", "authenticated": False}
    
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    payload = AuthService.verify_token(token)
    
    username = payload.get("sub") or payload.get("username")
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return {"username": username, "authenticated": True}


async def optional_auth(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Dict:
    """
    Optional authentication dependency
    Returns user info if authenticated, anonymous if not
    """
    if not AUTH_ENABLED:
        return {"username": "anonymous", "authenticated": False}
    
    if not credentials:
        return {"username": "anonymous", "authenticated": False}
    
    try:
        token = credentials.credentials
        payload = AuthService.verify_token(token)
        username = payload.get("sub") or payload.get("username")
        return {"username": username or "anonymous", "authenticated": True}
    except HTTPException:
        return {"username": "anonymous", "authenticated": False}
