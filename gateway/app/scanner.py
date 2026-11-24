import re
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx2

from app.sitemap import fetch_sitemap

TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
META = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
NAME = re.compile(r"\bname\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", re.IGNORECASE)
CONTENT = re.compile(
    r"\bcontent\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", re.IGNORECASE | re.DOTALL
)
LINK = re.compile(r"<a\b[^>]*>", re.IGNORECASE)
HREF = re.compile(r"\bhref\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", re.IGNORECASE)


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


def fetch_robots(url: str, transport=None) -> str | None:
    """Возвращает текст robots.txt.

    Отсутствие файла (404) — None, это не ошибка. Другой не-200 статус и
    сетевой сбой — ScanError.
    """
    client = httpx2.Client(transport=transport) if transport else httpx2.Client()
    try:
        response = client.get(url)
    except httpx2.HTTPError as exc:
        raise ScanError(f"robots.txt недоступен: {exc}") from exc
    if response.status_code == 404:
        return None
    if response.status_code != 200:
        raise ScanError(f"robots.txt вернул статус {response.status_code}")
    return response.text


def extract_internal_links(html: str, base_url: str) -> list[str]:
    """Возвращает уникальные ссылки на тот же домен, что base_url.

    Относительные адреса склеиваются с base_url, фрагмент отбрасывается.
    Якоря, почта, телефон и скриптовые ссылки пропускаются. Порядок первого
    появления сохраняется.
    """
    base = urlsplit(base_url)
    host = base.netloc.lower()
    links = []
    for tag in LINK.findall(html):
        href = HREF.search(tag)
        if not href:
            continue
        address = _first_group(href).strip()
        if not address or address.lower().startswith(
            ("#", "mailto:", "tel:", "javascript:")
        ):
            continue
        parts = urlsplit(urljoin(base_url, address))
        if parts.scheme not in ("http", "https") or parts.netloc.lower() != host:
            continue
        link = urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ""))
        if link not in links:
            links.append(link)
    return links


def check_broken_links(urls: list[str], transport=None) -> list[dict]:
    """Проверяет адреса и возвращает только битые в порядке исходного списка.

    Битый — финальный код ответа от 400 или сетевой сбой. У битого по коду
    есть status, у недоступного — error с причиной.
    """
    broken = []
    for url in urls:
        try:
            page = check_page(url, transport=transport)
        except ScanError as exc:
            broken.append({"url": url, "error": str(exc)})
            continue
        if page["status"] >= 400:
            broken.append({"url": url, "status": page["status"]})
    return broken


def scan_site(sitemap_url: str, transport=None, limit: int = 50) -> list[str]:
    """Обходит страницы из sitemap и возвращает найденные ошибки.

    Проверяются первые limit адресов. Ошибка — код ответа от 400, пустой
    title или пустое description. У страницы с ошибочным кодом meta не
    проверяется. Порядок ошибок — порядок обхода.
    """
    urls = fetch_sitemap(sitemap_url, transport=transport)[:limit]
    errors = []
    for url in urls:
        page = check_page(url, transport=transport)
        if page["status"] >= 400:
            errors.append(f"страница {url}: код {page['status']}")
            continue
        if not page["title"]:
            errors.append(f"страница {url}: нет title")
        if not page["description"]:
            errors.append(f"страница {url}: нет description")
    return errors
