"""
Authentication endpoints
"""
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel
from typing import Optional

from services.auth_service import AuthService, get_current_user

router = APIRouter()


class TokenRequest(BaseModel):
    """Request model for token generation"""
    username: str
    password: Optional[str] = None
    api_key: Optional[str] = None


class TokenResponse(BaseModel):
    """Response model for token"""
    access_token: str
    token_type: str = "bearer"


@router.post("/login", response_model=TokenResponse)
async def login(request: TokenRequest):
    """
    Login endpoint - generates JWT token
    For development: accepts any username with API key or when AUTH_ENABLED=false
    """
    from services.auth_service import AUTH_ENABLED, DEFAULT_API_KEY
    
    if not AUTH_ENABLED:
        # Authentication disabled - generate token for any user
        access_token = AuthService.create_access_token(data={"sub": request.username})
        return TokenResponse(access_token=access_token)
    
    # Check API key if provided
    if request.api_key:
        if AuthService.verify_api_key(request.api_key):
            access_token = AuthService.create_access_token(data={"sub": request.username})
            return TokenResponse(access_token=access_token)
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API key"
            )
    
    # In production, implement proper password verification here
    # For now, accept any username (development mode)
    if not request.username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is required"
        )
    
    # Generate token (in production, verify password first)
    access_token = AuthService.create_access_token(data={"sub": request.username})
    return TokenResponse(access_token=access_token)


@router.get("/me")
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current user information"""
    return current_user
