import json
from urllib.parse import parse_qs

from fastapi import APIRouter, Request

from app.config import settings
from app.report import build_report
from app.storage import read_bot_id
from app.webhook import process_webhook

router = APIRouter()


def _assign(target: dict, key: str, value: str) -> None:
    """Раскладывает ключ скобочной нотации по вложенным словарям.

    Пример: data[PARAMS][MESSAGE] превращается в три уровня вложенности.
    """
    base, _, rest = key.partition("[")
    names = [base] + [part.split("]")[0] for part in rest.split("[") if part]
    node = target
    for name in names[:-1]:
        nested = node.get(name)
        if not isinstance(nested, dict):
            nested = {}
            node[name] = nested
        node = nested
    node[names[-1]] = value


def _nested_payload(fields: dict[str, list[str]]) -> dict:
    payload = {}
    for key, values in fields.items():
        value = values[-1] if values else ""
        _assign(payload, key, value)
    return payload


async def _read_payload(request: Request) -> dict:
    """Достаёт событие из тела запроса в JSON или form-urlencoded."""
    content_type = request.headers.get("content-type", "")
    body = await request.body()
    print("bot/events content-type:", content_type)
    print("bot/events body:", body[:300].decode("utf-8", "replace"))
    if "application/json" in content_type.lower():
        return json.loads(body.decode("utf-8") or "{}")
    return _nested_payload(
        parse_qs(body.decode("utf-8", "replace"), keep_blank_values=True)
    )


@router.get("/health")
def health_check():
    return {"status": "ok"}


@router.get("/report")
def get_report():
    return {"report": build_report()}


@router.post("/bot/events")
async def bot_events(request: Request):
    payload = await _read_payload(request)
    bot_id = read_bot_id()
    if bot_id is None:
        return {"status": "bot not registered"}
    process_webhook(payload, bot_id, settings.bitrix_client_id)
    return {"status": "ok"}
