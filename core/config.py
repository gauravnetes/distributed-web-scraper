import os 
from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings): 
    
    # App Settings
    PROJECT_NAME: str = "Distributed Web Scraper"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Redis Config
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    
    # Postgres Config 
    POSTGRES_USER: str  
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: str = "5432"
    
    # MongoDB Config
    MONGO_USER: str
    MONGO_PASSWORD: str
    MONGO_HOST: str = "localhost"
    MONGO_PORT: str = "27017"
    MONGO_DB: str = "ecommerce_data"
    
    # Scraping Config
    PROXY_URL: str = ""
    
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"), 
        env_file_encoding="utf-8", 
        extra="ignore"
    )
    
    @computed_field
    @property
    def DATABASE_URL(self) -> str: 
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
    
    @computed_field
    @property
    def MONGO_URI(self) -> str: 
        return f"mongodb://{self.MONGO_USER}:{self.MONGO_PASSWORD}@{self.MONGO_HOST}:{self.MONGO_PORT}/{self.MONGO_DB}"
    
settings = Settings() 