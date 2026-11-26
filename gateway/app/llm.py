import httpx2

from app.config import settings


class LLMError(Exception):
    """Ошибка обращения к LLM-провайдеру."""


def complete(model: str, system: str, user: str, transport=None) -> str:
    """Просит провайдера OpenAI-совместимого API дополнить диалог.

    Запрос: POST на адрес {llm_base_url}/chat/completions с заголовком
    Authorization: Bearer {llm_api_key}. Тело — JSON с именем модели и двумя
    сообщениями: system и user. Возвращает текст первого варианта ответа.

    Ответ без вариантов, пустой текст, не-200 статус и сетевой сбой — LLMError.
    """
    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key.get_secret_value()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    client = httpx2.Client(transport=transport) if transport else httpx2.Client()
    try:
        response = client.post(url, headers=headers, json=payload)
    except httpx2.HTTPError as exc:
        raise LLMError(f"провайдер недоступен: {exc}") from exc
    if response.status_code != 200:
        raise LLMError(f"провайдер вернул статус {response.status_code}")
    data = response.json()
    choices = data.get("choices")
    if not choices:
        raise LLMError("в ответе провайдера нет вариантов")
    content = (choices[0].get("message") or {}).get("content")
    if not content:
        raise LLMError("провайдер вернул пустой текст")
    return content
