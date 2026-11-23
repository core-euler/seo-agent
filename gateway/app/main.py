import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from app.bitrix import register_bot
from app.config import settings
from app.router import router
from app.storage import read_bot_id, write_bot_id
from app.worker import poll_loop

BOT_STATE_PATH = Path(__file__).resolve().parent.parent / "bot_state.json"


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = None
    if settings.bitrix_webhook_url and settings.bitrix_bot_token:
        try:
            bot_id = read_bot_id(BOT_STATE_PATH)
            if bot_id is None:
                bot_id = register_bot(
                    settings.bitrix_bot_code,
                    settings.bitrix_bot_token,
                    settings.bitrix_bot_name,
                )
                write_bot_id(BOT_STATE_PATH, bot_id)
            task = asyncio.create_task(
                poll_loop(bot_id, settings.bitrix_bot_token, settings.poll_interval_seconds)
            )
        except Exception:
            pass
    yield
    if task is not None:
        task.cancel()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(router)
