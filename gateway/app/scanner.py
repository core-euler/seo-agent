import re

import httpx2

TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
META = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
NAME = re.compile(r"\bname\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", re.IGNORECASE)
CONTENT = re.compile(
    r"\bcontent\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", re.IGNORECASE | re.DOTALL
)


class ScanError(Exception):
    """Ошибка обхода страницы."""


def _first_group(match: re.Match) -> str:
    for group in match.groups():
        if group is not None:
            return group
    return ""


def _title(html: str) -> str:
    match = TITLE.search(html)
    return match.group(1).strip() if match else ""


def _description(html: str) -> str:
    for tag in META.findall(html):
        name = NAME.search(tag)
        if not name or _first_group(name).lower() != "description":
            continue
        content = CONTENT.search(tag)
        return _first_group(content) if content else ""
    return ""


def check_page(url: str, transport=None) -> dict:
    """Проверяет одну страницу: код ответа, редиректы, title и description.

    Редиректы проходятся до конца. Ошибочный код ответа не бросается, а
    попадает в status. Сетевой сбой — ScanError.
    """
    client = httpx2.Client(transport=transport) if transport else httpx2.Client()
    try:
        response = client.get(url, follow_redirects=True)
    except httpx2.HTTPError as exc:
        raise ScanError(f"страница недоступна: {exc}") from exc
    html = response.text
    return {
        "status": response.status_code,
        "final_url": str(response.url),
        "redirect_count": len(response.history),
        "title": _title(html),
        "description": _description(html),
    }
