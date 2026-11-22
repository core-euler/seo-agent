from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):

    app_name: str = "SEO Agent"
    app_env: str = "dev"
    llm_base_url: str = ""
    llm_api_key: str = ""
    bitrix_webhook_url: str = ""
    yandex_oauth_token: str = ""
    target_site: str = "neolombard.ru"

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env", 
        env_file_encoding="utf-8"
        )

settings = Settings()