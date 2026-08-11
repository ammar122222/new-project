from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ColdCall AI Platform"

    database_url: str = "sqlite:///./coldcall.db"

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    admin_email: str = "admin@example.com"
    admin_password: str = "admin123"

    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_api_key: str = ""
    nvidia_model: str = "nvidia/personaflex-7b"
    max_tokens: int = 350
    temperature: float = 0.7

    vicidial_base_url: str = ""
    vicidial_user: str = ""
    vicidial_pass: str = ""

    web_public_url: str = "http://localhost:8000"
    require_consent: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
