import httpx
from typing import Dict, Optional
from urllib.parse import urlencode
from ..config import get_settings
from ..logging_config import get_logger

settings = get_settings()
logger = get_logger()


class GoogleOAuthService:
    """Service for Google OAuth 2.0 authentication"""
    
    GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
    GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
    GOOGLE_USER_INFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
    
    SCOPES = [
        "openid",
        "https://www.googleapis.com/auth/userinfo.email",
        "https://www.googleapis.com/auth/userinfo.profile",
    ]
    
    @classmethod
    def get_authorization_url(cls, state: str) -> str:
        """Generate Google OAuth authorization URL"""
        params = {
            "client_id": settings.google_client_id,
            "redirect_uri": settings.google_redirect_uri,
            "scope": " ".join(cls.SCOPES),
            "response_type": "code",
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        }
        
        query_string = urlencode(params)
        return f"{cls.GOOGLE_AUTH_URL}?{query_string}"
    
    @classmethod
    async def exchange_code_for_tokens(cls, code: str) -> Dict[str, str]:
        """Exchange authorization code for access and refresh tokens"""
        logger.debug("Exchanging authorization code for tokens")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    cls.GOOGLE_TOKEN_URL,
                    data={
                        "code": code,
                        "client_id": settings.google_client_id,
                        "client_secret": settings.google_client_secret,
                        "redirect_uri": settings.google_redirect_uri,
                        "grant_type": "authorization_code",
                    }
                )
                response.raise_for_status()
                logger.info("Successfully exchanged code for tokens")
                return response.json()
        except Exception as e:
            logger.error(f"Failed to exchange code for tokens: {str(e)}", exc_info=True)
            raise
    
    @classmethod
    async def get_user_info(cls, access_token: str) -> Dict[str, any]:
        """Get user information from Google"""
        logger.debug("Fetching user info from Google")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    cls.GOOGLE_USER_INFO_URL,
                    headers={"Authorization": f"Bearer {access_token}"}
                )
                response.raise_for_status()
                user_info = response.json()
                logger.info(f"Successfully fetched user info for: {user_info.get('email')}")
                return user_info
        except Exception as e:
            logger.error(f"Failed to fetch user info: {str(e)}", exc_info=True)
            raise
    
    @classmethod
    async def refresh_access_token(cls, refresh_token: str) -> Dict[str, str]:
        """Refresh access token using refresh token"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                cls.GOOGLE_TOKEN_URL,
                data={
                    "refresh_token": refresh_token,
                    "client_id": settings.google_client_id,
                    "client_secret": settings.google_client_secret,
                    "grant_type": "refresh_token",
                }
            )
            response.raise_for_status()
            return response.json()

