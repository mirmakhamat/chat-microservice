from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://auth:auth@localhost:5432/auth"
    
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    
    JWT_SECRET: str = "super-secret-key"
    JWT_ALGORITHM: str = "HS256"
    
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    
    KAFKA_TOPIC_USER_REGISTERED: str = "user.registered"
    KAFKA_TOPIC_USER_LOGIN: str = "user.login"
    KAFKA_TOPIC_USER_LOGOUT: str = "user.logout"
    KAFKA_TOPIC_USER_UPDATED: str = "user.updated"
    
    GRPC_PORT: int = 50051
    SERVICE_NAME: str = "auth-service"
    
    LOG_LEVEL: str = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    
    PASSWORD_MIN_LENGTH: int = 8
    PASSWORD_MAX_LENGTH: int = 100
    
    USERNAME_MIN_LENGTH: int = 3
    USERNAME_MAX_LENGTH: int = 50
    
    MAX_LOGIN_ATTEMPTS: int = 5
    LOGIN_ATTEMPT_WINDOW: int = 300


settings = Settings()
