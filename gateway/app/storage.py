import json
from pathlib import Path


def read_bot_id(path: Path) -> int | None:
    """Читает сохранённый botId из JSON-файла. Файла нет — None."""
    if not path.exists():
        return None
    return json.loads(path.read_text()).get("bot_id")


def write_bot_id(path: Path, bot_id: int) -> None:
    """Сохраняет botId в JSON-файл."""
    path.write_text(json.dumps({"bot_id": bot_id}))
