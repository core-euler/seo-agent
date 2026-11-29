import json
from pathlib import Path

BOT_STATE_PATH = Path(__file__).resolve().parent.parent / "bot_state.json"


def read_bot_id(path: Path = BOT_STATE_PATH) -> int | None:
    """Читает сохранённый botId из JSON-файла. Файла нет — None."""
    if not path.exists():
        return None
    return json.loads(path.read_text()).get("bot_id")


def write_bot_id(bot_id: int, path: Path = BOT_STATE_PATH) -> None:
    """Сохраняет botId в JSON-файл."""
    path.write_text(json.dumps({"bot_id": bot_id}))
