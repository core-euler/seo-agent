import xml.etree.ElementTree as ElementTree

import httpx2


class SitemapError(Exception):
    """Ошибка получения или разбора sitemap."""


def _parse(xml_text: str) -> ElementTree.Element:
    try:
        return ElementTree.fromstring(xml_text)
    except ElementTree.ParseError as exc:
        raise SitemapError(f"sitemap не разбирается: {exc}") from exc


def _locations(root: ElementTree.Element, container: str) -> list[str]:
    addresses = []
    for element in root.findall(f".//{{*}}{container}"):
        for loc in element.findall("{*}loc"):
            address = (loc.text or "").strip()
            if address:
                addresses.append(address)
    return addresses


def parse_sitemap(xml_text: str) -> list[str]:
    """Возвращает адреса страниц из sitemap в порядке следования.

    Читаются элементы loc внутри url; пространство имён не учитывается.
    Невалидный XML — SitemapError.
    """
    return _locations(_parse(xml_text), "url")


def parse_sitemap_index(xml_text: str) -> list[str]:
    """Возвращает адреса вложенных sitemap из sitemap index.

    Читаются элементы loc внутри sitemap. Невалидный XML — SitemapError.
    """
    return _locations(_parse(xml_text), "sitemap")


def fetch_sitemap(url: str, transport=None) -> list[str]:
    """Загружает sitemap по адресу и возвращает список страниц.

    Sitemap index раскрывается: вложенные sitemap загружаются с тем же
    транспортом, их списки страниц объединяются по порядку. Не-200 статус и
    сетевой сбой — SitemapError.
    """
    client = httpx2.Client(transport=transport) if transport else httpx2.Client()
    try:
        response = client.get(url)
    except httpx2.HTTPError as exc:
        raise SitemapError(f"sitemap недоступен: {exc}") from exc
    if response.status_code != 200:
        raise SitemapError(f"sitemap вернул статус {response.status_code}")
    root = _parse(response.text)
    if root.tag.endswith("sitemapindex"):
        pages = []
        for nested_url in _locations(root, "sitemap"):
            pages.extend(fetch_sitemap(nested_url, transport=transport))
        return pages
    return _locations(root, "url")
