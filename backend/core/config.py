
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "NovelNexus"
    app_env: str = "development"
    debug: bool = True

    # MySQL configuration
    db_host: str = "localhost"
    db_port: int = 3306
    db_name: str = "novelnexus_db"
    db_user: str = "novelnexus_app"
    db_password: str

    # JWT configuration
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

