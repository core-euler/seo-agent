from pydantic import SecretStr

from app.config import Settings, settings


def test_settings_repr_hides_secrets():
    configured = Settings(
        llm_api_key="sk-secret-value",
        yandex_oauth_token="oauth-secret-value",
        bitrix_webhook_url="https://secret.example/rest/",
    )

    text = f"{configured!r}\n{configured}"

    assert "sk-secret-value" not in text
    assert "oauth-secret-value" not in text
    assert "secret.example" not in text


def test_settings_secret_values_available():
    configured = Settings(
        llm_api_key="sk-secret-value",
        yandex_oauth_token="oauth-secret-value",
        bitrix_webhook_url="https://secret.example/rest/",
    )

    assert configured.llm_api_key.get_secret_value() == "sk-secret-value"
    assert configured.yandex_oauth_token.get_secret_value() == "oauth-secret-value"
    assert (
        configured.bitrix_webhook_url.get_secret_value()
        == "https://secret.example/rest/"
    )


def test_settings_fields_are_secret():
    assert isinstance(settings.llm_api_key, SecretStr)
    assert isinstance(settings.yandex_oauth_token, SecretStr)
    assert isinstance(settings.bitrix_webhook_url, SecretStr)
