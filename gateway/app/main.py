from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.bitrix import register_bot
from app.config import settings
from app.router import router
from app.storage import read_bot_id, write_bot_id


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.bitrix_webhook_url and settings.public_base_url:
        try:
            bot_id = read_bot_id()
            if bot_id is None:
                event_handler = settings.public_base_url.rstrip("/") + "/bot/events"
                bot_id = register_bot(
                    settings.bitrix_bot_code,
                    settings.bitrix_bot_name,
                    settings.bitrix_client_id,
                    event_handler,
                )
                write_bot_id(bot_id=bot_id)
        except Exception:
            pass
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(router)
