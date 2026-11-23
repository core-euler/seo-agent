import asyncio

from app.poller import poll_once


async def poll_loop(bot_id: int, bot_token: str, interval: int, offset: int = 0) -> None:
    """Бесконечный цикл опроса очереди бота.

    Каждые interval секунд забирает события и обновляет offset. Ошибки
    сети не прерывают цикл — итерация пропускается, следующая повторит.
    """
    while True:
        try:
            offset = await asyncio.to_thread(
                poll_once, bot_id, bot_token, offset=offset
            )
        except Exception:
            pass
        await asyncio.sleep(interval)
