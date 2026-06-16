from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Настройки приложения"""
    
    # Приложение
    APP_NAME: str = "Art Auction API"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    
    # База данных
    DATABASE_URL: str = "sqlite+aiosqlite:///./art_auction.db"
    
    # JWT токены
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    class Config:
        env_file = ".env"


# Создаем экземпляр настроек
settings = Settings()
