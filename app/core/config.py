from functools import lru_cache
from pydantic import SecretStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: str = 'sqlite:///./aftertrace.db'
    jwt_secret: SecretStr | None = None
    jwt_issuer: str = 'aftertrace-v2'
    token_minutes: int = Field(30, ge=5, le=120)
    upload_max_bytes: int = Field(50_000_000, gt=0)
    storage_dir: str = './storage'
    cors_origins: list[str] = ['http://localhost:5173']
    def signing_key(self) -> str:
        if self.jwt_secret is None or len(self.jwt_secret.get_secret_value()) < 32:
            raise RuntimeError('Configure JWT_SECRET with at least 32 random characters')
        return self.jwt_secret.get_secret_value()

@lru_cache
def get_settings() -> Settings:
    return Settings()
