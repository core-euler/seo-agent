import httpx2
import pytest

from app.sitemap import (
    SitemapError,
    fetch_sitemap,
    parse_sitemap,
    parse_sitemap_index,
)

SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://neolombard.ru/</loc></url>
  <url><loc>https://neolombard.ru/contacts/</loc></url>
  <url><loc>https://neolombard.ru/uslugi/</loc></url>
</urlset>
"""

EMPTY_SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>
"""


def test_parse_sitemap_returns_locations():
    assert parse_sitemap(SITEMAP) == [
        "https://neolombard.ru/",
        "https://neolombard.ru/contacts/",
        "https://neolombard.ru/uslugi/",
    ]


def test_parse_sitemap_without_urls():
    assert parse_sitemap(EMPTY_SITEMAP) == []


def test_parse_sitemap_raises_on_invalid_xml():
    with pytest.raises(SitemapError):
        parse_sitemap("<urlset><url><loc>не закрыто")


def test_fetch_sitemap_returns_locations():
    captured = {}

    def handler(request):
        captured["url"] = str(request.url)
        return httpx2.Response(200, text=SITEMAP)

    transport = httpx2.MockTransport(handler)
    assert fetch_sitemap("https://neolombard.ru/sitemap.xml", transport=transport) == [
        "https://neolombard.ru/",
        "https://neolombard.ru/contacts/",
        "https://neolombard.ru/uslugi/",
    ]
    assert captured["url"] == "https://neolombard.ru/sitemap.xml"


def test_fetch_sitemap_raises_on_bad_status():
    def handler(request):
        return httpx2.Response(404, text="не найдено")

    transport = httpx2.MockTransport(handler)
    with pytest.raises(SitemapError):
        fetch_sitemap("https://neolombard.ru/sitemap.xml", transport=transport)


def test_fetch_sitemap_raises_on_network_error():
    def handler(request):
        raise httpx2.ConnectError("connection refused")

    transport = httpx2.MockTransport(handler)
    with pytest.raises(SitemapError):
        fetch_sitemap("https://neolombard.ru/sitemap.xml", transport=transport)


INDEX = """<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap><loc>https://neolombard.ru/sitemap-pages.xml</loc></sitemap>
  <sitemap><loc>https://neolombard.ru/sitemap-blog.xml</loc></sitemap>
</sitemapindex>
"""

PAGES_SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://neolombard.ru/</loc></url>
  <url><loc>https://neolombard.ru/contacts/</loc></url>
</urlset>
"""

BLOG_SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://neolombard.ru/blog/</loc></url>
</urlset>
"""


def test_parse_sitemap_index_returns_sitemaps():
    assert parse_sitemap_index(INDEX) == [
        "https://neolombard.ru/sitemap-pages.xml",
        "https://neolombard.ru/sitemap-blog.xml",
    ]


def test_fetch_sitemap_expands_index():
    requested = []

    def handler(request):
        url = str(request.url)
        requested.append(url)
        if url.endswith("sitemap.xml"):
            return httpx2.Response(200, text=INDEX)
        if url.endswith("sitemap-pages.xml"):
            return httpx2.Response(200, text=PAGES_SITEMAP)
        return httpx2.Response(200, text=BLOG_SITEMAP)

    transport = httpx2.MockTransport(handler)
    assert fetch_sitemap("https://neolombard.ru/sitemap.xml", transport=transport) == [
        "https://neolombard.ru/",
        "https://neolombard.ru/contacts/",
        "https://neolombard.ru/blog/",
    ]
    assert requested == [
        "https://neolombard.ru/sitemap.xml",
        "https://neolombard.ru/sitemap-pages.xml",
        "https://neolombard.ru/sitemap-blog.xml",
    ]
