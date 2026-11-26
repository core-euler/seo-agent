import hashlib
import re
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx2

from app.fingerprints import load_fingerprints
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


def _client(transport=None, client=None) -> httpx2.Client:
    """Возвращает переданный клиент или создаёт новый с указанным транспортом."""
    if client is not None:
        return client
    return httpx2.Client(transport=transport) if transport else httpx2.Client()


def _fetch_page(url: str, transport=None, client=None) -> tuple[str, dict]:
    """Загружает страницу и разбирает её: текст ответа и сведения о странице."""
    try:
        response = _client(transport, client).get(url, follow_redirects=True)
    except httpx2.HTTPError as exc:
        raise ScanError(f"страница недоступна: {exc}") from exc
    html = response.text
    return html, {
        "status": response.status_code,
        "final_url": str(response.url),
        "redirect_count": len(response.history),
        "title": _title(html),
        "description": _description(html),
    }


def check_page(url: str, transport=None, client=None) -> dict:
    """Проверяет одну страницу: код ответа, редиректы, title и description.

    Редиректы проходятся до конца. Ошибочный код ответа не бросается, а
    попадает в status. Сетевой сбой — ScanError. Готовый клиент передаётся
    параметром client, тогда новый не создаётся.
    """
    return _fetch_page(url, transport, client)[1]


def fetch_robots(url: str, transport=None, client=None) -> str | None:
    """Возвращает текст robots.txt.

    Отсутствие файла (404) — None, это не ошибка. Другой не-200 статус и
    сетевой сбой — ScanError. Готовый клиент передаётся параметром client.
    """
    try:
        response = _client(transport, client).get(url)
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


def scan_site(sitemap_url: str, transport=None, limit: int = 5000) -> list[str]:
    """Обходит страницы из sitemap и возвращает найденные ошибки.

    Проверяются первые limit адресов. Ошибка страницы — код ответа от 400,
    пустой title или пустое description; у страницы с ошибочным кодом meta не
    проверяется. Дополнительно проверяется наличие robots.txt. Все запросы
    идут через один клиент с переиспользованием соединений. Порядок ошибок —
    порядок обхода.
    """
    urls = fetch_sitemap(sitemap_url, transport=transport)[:limit]
    parts = urlsplit(sitemap_url)
    base_url = f"{parts.scheme}://{parts.netloc}"

    errors = []
    with _client(transport) as client:
        for url in urls:
            _, page = _fetch_page(url, client=client)
            if page["status"] >= 400:
                errors.append(f"страница {url}: код {page['status']}")
                continue
            if not page["title"]:
                errors.append(f"страница {url}: нет title")
            if not page["description"]:
                errors.append(f"страница {url}: нет description")

        robots_url = f"{base_url}/robots.txt"
        try:
            robots = fetch_robots(robots_url, client=client)
        except ScanError as exc:
            errors.append(f"robots.txt {robots_url}: {exc}")
        else:
            if robots is None:
                errors.append(f"robots.txt {robots_url}: не найден")

    return errors


def compute_fingerprint(page: dict) -> str:
    """Считает отпечаток страницы по коду ответа, title и description."""
    source = "{}|{}|{}".format(
        page["status"], page["title"], page["description"]
    )
    return hashlib.md5(source.encode("utf-8")).hexdigest()


def scan_site_incremental(
    sitemap_url: str,
    fingerprints_path: str,
    transport=None,
    limit: int = 5000,
) -> tuple[list[str], dict[str, str]]:
    """Обходит страницы из sitemap, пропуская неизменённые.

    Отпечатки прошлого обхода читаются из файла: совпавший отпечаток
    означает, что страницу не проверяем. Для изменённых страниц ошибки
    считаются как в полном обходе, отпечаток обновляется. robots.txt
    проверяется всегда. Возвращает ошибки и обновлённые отпечатки; сохранение
    остаётся за вызывающим.
    """
    urls = fetch_sitemap(sitemap_url, transport=transport)[:limit]
    loaded = load_fingerprints(fingerprints_path)
    parts = urlsplit(sitemap_url)
    base_url = f"{parts.scheme}://{parts.netloc}"

    errors = []
    updated = dict(loaded)
    with _client(transport) as client:
        for url in urls:
            _, page = _fetch_page(url, client=client)
            fingerprint = compute_fingerprint(page)
            if loaded.get(url) == fingerprint:
                continue
            updated[url] = fingerprint
            if page["status"] >= 400:
                errors.append(f"страница {url}: код {page['status']}")
                continue
            if not page["title"]:
                errors.append(f"страница {url}: нет title")
            if not page["description"]:
                errors.append(f"страница {url}: нет description")

        robots_url = f"{base_url}/robots.txt"
        try:
            robots = fetch_robots(robots_url, client=client)
        except ScanError as exc:
            errors.append(f"robots.txt {robots_url}: {exc}")
        else:
            if robots is None:
                errors.append(f"robots.txt {robots_url}: не найден")

    return errors, updated
