from pydantic_settings import BaseSettings, SettingsConfigDict
import os

class Settings(BaseSettings):
    # App config
    APP_NAME: str = "Delivery Intelligence Engine"
    ENVIRONMENT: str = "development"
    
    # API Keys
    GROQ_API_KEY: str = ""
    OPENROUTESERVICE_API_KEY: str = ""
    
    # Database / Backend Services
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # LangChain Tracing
    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_API_KEY: str = ""
    LANGCHAIN_PROJECT: str = "delivery-mas-mvp"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        # Ignore extra environment variables
        extra="ignore"
    )

# Instantiate the settings so it can be imported across the app
settings = Settings()
