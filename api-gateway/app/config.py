from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    HTTP_PORT: int = 8000
    SERVICE_NAME: str = "api-gateway"
    DEBUG: bool = True
    AUTH_GRPC_HOST: str = "localhost:50051"
    CHAT_GRPC_HOST: str = "localhost:50052"
    GRPC_TIMEOUT: int = 30 
    GRPC_MAX_RETRIES: int = 3
    
    JWT_SECRET: str = "super-secret-key"
    JWT_ALGORITHM: str = "HS256"
    
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://localhost:5173",
        "*"
    ]
    
    LOG_LEVEL: str = "INFO"  # DEBUG, INFO, WARNING, ERROR
    
    
settings = Settings()
