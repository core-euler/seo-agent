import httpx2

from app.config import settings

class BitrixError(Exception):
    def __init__(self, code: str, description: str = ""):
        self.code = code
        self.description = description
        super().__init__(f"{code}: {description}")


def call(method: str, params: dict, transport=None) -> dict:
    url = f"{settings.bitrix_webhook_url}{method}"
    client = httpx2.Client(transport=transport) if transport else httpx2.Client()
    response = client.post(url, json=params)
    data = response.json()

    if "error" in data:
        raise BitrixError(data["error"], data.get("error_description", ""))
    return data["result"]
