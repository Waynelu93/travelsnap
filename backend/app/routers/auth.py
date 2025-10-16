from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from typing import Dict
import secrets

from ..database import get_db
from ..models import User
from ..services.google_oauth import GoogleOAuthService
from ..utils.auth import create_access_token, get_current_user
from ..config import get_settings
from ..logging_config import get_logger

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
settings = get_settings()
logger = get_logger()

# Store state tokens temporarily (in production, use Redis or similar)
_state_tokens = {}


@router.get("/google/login")
async def google_login():
    """Initiate Google OAuth login"""
    logger.info("Initiating Google OAuth login")
    state = secrets.token_urlsafe(32)
    _state_tokens[state] = True
    
    auth_url = GoogleOAuthService.get_authorization_url(state)
    logger.info(f"Generated OAuth URL with state token")
    return {"auth_url": auth_url}


@router.get("/google/callback")
async def google_callback(code: str, state: str, db: Session = Depends(get_db)):
    """Handle Google OAuth callback"""
    logger.info(f"Received OAuth callback with state: {state[:10]}...")
    
    # Verify state token
    if state not in _state_tokens:
        logger.warning(f"Invalid state token received: {state[:10]}...")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid state token"
        )
    del _state_tokens[state]
    
    try:
        # Exchange code for tokens
        logger.info("Exchanging authorization code for tokens")
        tokens = await GoogleOAuthService.exchange_code_for_tokens(code)
        access_token = tokens.get("access_token")
        refresh_token = tokens.get("refresh_token")
        
        # Get user info
        logger.info("Fetching user info from Google")
        user_info = await GoogleOAuthService.get_user_info(access_token)
        logger.info(f"Retrieved user info for: {user_info.get('email')}")
        
        # Find or create user
        user = db.query(User).filter(User.google_id == user_info["id"]).first()
        
        if not user:
            logger.info(f"Creating new user: {user_info.get('email')}")
            user = User(
                google_id=user_info["id"],
                email=user_info["email"],
                name=user_info.get("name"),
                picture=user_info.get("picture"),
                access_token=access_token,
                refresh_token=refresh_token
            )
            db.add(user)
        else:
            logger.info(f"Updating existing user: {user_info.get('email')}")
            user.access_token = access_token
            if refresh_token:
                user.refresh_token = refresh_token
            user.name = user_info.get("name")
            user.picture = user_info.get("picture")
        
        db.commit()
        db.refresh(user)
        
        # Create JWT token for our app (sub must be a string)
        jwt_token = create_access_token(data={"sub": str(user.id)})
        logger.info(f"Successfully authenticated user ID: {user.id}")
        
        # Redirect to frontend with token
        redirect_url = f"{settings.frontend_url}/auth/callback?token={jwt_token}"
        return RedirectResponse(url=redirect_url)
        
    except Exception as e:
        logger.error(f"OAuth error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Authentication failed: {str(e)}"
        )


@router.get("/profile")
async def get_profile(current_user: User = Depends(get_current_user)) -> Dict:
    """Get current user profile"""
    logger.debug(f"Profile accessed by user ID: {current_user.id}")
    return {
        "id": current_user.id,
        "email": current_user.email,
        "name": current_user.name,
        "picture": current_user.picture,
    }

