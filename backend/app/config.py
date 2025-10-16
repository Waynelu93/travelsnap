from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""
    
    # Google AI Studio API
    google_ai_api_key: str
    
    # Google OAuth 2.0
    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str
    
    # Google Maps API
    google_maps_api_key: str
    
    # Google Custom Search API (Optional - for more place photos)
    google_search_api_key: Optional[str] = None
    google_search_cx: Optional[str] = None
    
    # JWT
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days
    
    # Database
    database_url: str = "sqlite:///./app.db"
    
    # Application URLs
    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"
    
    # Upload settings
    upload_dir: str = "uploads"
    max_upload_size: int = 10485760  # 10MB
    allowed_extensions: set = {".jpg", ".jpeg", ".png"}
    
    # Logging
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()

