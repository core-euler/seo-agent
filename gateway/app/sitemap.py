import xml.etree.ElementTree as ElementTree

import httpx2


class SitemapError(Exception):
    """Ошибка получения или разбора sitemap."""


def parse_sitemap(xml_text: str) -> list[str]:
    """Возвращает адреса страниц из sitemap в порядке следования.

    Читаются элементы loc внутри url; пространство имён не учитывается.
    Невалидный XML — SitemapError.
    """
    try:
        root = ElementTree.fromstring(xml_text)
    except ElementTree.ParseError as exc:
        raise SitemapError(f"sitemap не разбирается: {exc}") from exc
    addresses = []
    for url_element in root.findall(".//{*}url"):
        for loc in url_element.findall("{*}loc"):
            address = (loc.text or "").strip()
            if address:
                addresses.append(address)
    return addresses


def fetch_sitemap(url: str, transport=None) -> list[str]:
    """Загружает sitemap по адресу и возвращает список страниц.

    Не-200 статус и сетевой сбой — SitemapError.
    """
    client = httpx2.Client(transport=transport) if transport else httpx2.Client()
    try:
        response = client.get(url)
    except httpx2.HTTPError as exc:
        raise SitemapError(f"sitemap недоступен: {exc}") from exc
    if response.status_code != 200:
        raise SitemapError(f"sitemap вернул статус {response.status_code}")
    return parse_sitemap(response.text)
