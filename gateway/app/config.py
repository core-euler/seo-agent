from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SEO Agent"
    app_env: str = "dev"
    llm_base_url: str = ""
    llm_api_key: SecretStr = SecretStr("")
    llm_model: str = "deepseek-v4-flash"
    bitrix_webhook_url: SecretStr = SecretStr("")
    bitrix_bot_code: str = "seo_agent"
    bitrix_bot_name: str = "SEO Agent"
    bitrix_client_id: str = "seo_agent_client"
    public_base_url: str = ""
    yandex_oauth_token: SecretStr = SecretStr("")
    target_site: str = "neolombard.ru"
    metrika_counter_id: int = 86162049
    events_path: str = ""
    sitemap_url: str = "https://neolombard.ru/sitemap.xml"
    scan_limit: int = 200
    webmaster_host_id: str = "https:neolombard.ru:443"
    corridor_sigma: float = 2.0
    min_volume: int = 30
    comparison_window_days: int = 7

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
