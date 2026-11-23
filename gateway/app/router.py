from fastapi import APIRouter

from app.config import settings
from app.report import build_report
from app.storage import read_bot_id
from app.webhook import process_webhook

router = APIRouter()


@router.get("/health")
def health_check():
    return {"status": "ok"}


@router.get("/report")
def get_report():
    return {"report": build_report()}


@router.post("/bot/events")
def bot_events(payload: dict):
    bot_id = read_bot_id()
    if bot_id is None:
        return {"status": "bot not registered"}
    process_webhook(payload, bot_id, settings.bitrix_client_id)
    return {"status": "ok"}
