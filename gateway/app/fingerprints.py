import json


class FingerprintsError(Exception):
    """Ошибка чтения отпечатков страниц."""


def load_fingerprints(path: str) -> dict[str, str]:
    """Читает отпечатки страниц из JSON-файла.

    Файла нет — пустой словарь. Битый JSON — FingerprintsError.
    """
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError as exc:
        raise FingerprintsError(f"отпечатки не разбираются: {exc}") from exc


def save_fingerprints(path: str, data: dict[str, str]) -> None:
    """Сохраняет отпечатки страниц в JSON-файл."""
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
