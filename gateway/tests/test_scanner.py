import httpx2
import pytest

from app import scanner as scanner_module

from app.scanner import (
    ScanError,
    check_broken_links,
    check_page,
    compute_fingerprint,
    extract_internal_links,
    fetch_robots,
    scan_site,
    scan_site_incremental,
)
from app.fingerprints import save_fingerprints

PAGE = """<html><head>
<title>Ломбард в Москве</title>
<meta name="description" content="Займы под залог.">
</head><body>текст</body></html>
"""


def test_check_page_reads_status_and_meta():
    def handler(request):
        return httpx2.Response(200, text=PAGE)

    transport = httpx2.MockTransport(handler)
    page = check_page("https://neolombard.ru/", transport=transport)

    assert page == {
        "status": 200,
        "final_url": "https://neolombard.ru/",
        "redirect_count": 0,
        "title": "Ломбард в Москве",
        "description": "Займы под залог.",
    }


def test_check_page_follows_redirects():
    def handler(request):
        if str(request.url) == "https://neolombard.ru/old":
            return httpx2.Response(301, headers={"location": "https://neolombard.ru/new"})
        return httpx2.Response(200, text=PAGE)

    transport = httpx2.MockTransport(handler)
    page = check_page("https://neolombard.ru/old", transport=transport)

    assert page["status"] == 200
    assert page["final_url"] == "https://neolombard.ru/new"
    assert page["redirect_count"] == 1


def test_check_page_without_meta():
    def handler(request):
        return httpx2.Response(200, text="<html><body>пусто</body></html>")

    transport = httpx2.MockTransport(handler)
    page = check_page("https://neolombard.ru/empty", transport=transport)

    assert page["title"] == ""
    assert page["description"] == ""


def test_check_page_keeps_error_status():
    def handler(request):
        return httpx2.Response(404, text=PAGE)

    transport = httpx2.MockTransport(handler)
    page = check_page("https://neolombard.ru/none", transport=transport)

    assert page["status"] == 404


def test_check_page_raises_on_network_error():
    def handler(request):
        raise httpx2.ConnectError("connection refused")

    transport = httpx2.MockTransport(handler)
    with pytest.raises(ScanError):
        check_page("https://neolombard.ru/", transport=transport)


def test_fetch_robots_returns_text():
    captured = {}

    def handler(request):
        captured["url"] = str(request.url)
        return httpx2.Response(200, text="User-agent: *\nDisallow: /admin/")

    transport = httpx2.MockTransport(handler)
    robots = fetch_robots("https://neolombard.ru/robots.txt", transport=transport)

    assert captured["url"] == "https://neolombard.ru/robots.txt"
    assert robots == "User-agent: *\nDisallow: /admin/"


def test_fetch_robots_returns_none_when_missing():
    def handler(request):
        return httpx2.Response(404, text="не найдено")

    transport = httpx2.MockTransport(handler)
    assert fetch_robots("https://neolombard.ru/robots.txt", transport=transport) is None


def test_fetch_robots_raises_on_server_error():
    def handler(request):
        return httpx2.Response(500, text="сбой")

    transport = httpx2.MockTransport(handler)
    with pytest.raises(ScanError):
        fetch_robots("https://neolombard.ru/robots.txt", transport=transport)


def test_extract_internal_links_filters_domains():
    html = """
    <a href="https://neolombard.ru/about/">О нас</a>
    <a href="https://example.com/">Чужой сайт</a>
    <a href="contacts/">Контакты</a>
    <a href="/uslugi/">Услуги</a>
    <a href="#top">Наверх</a>
    <a href="mailto:info@neolombard.ru">Почта</a>
    <a href="https://neolombard.ru/about/">О нас снова</a>
    """

    assert extract_internal_links(html, "https://neolombard.ru/blog/page.html") == [
        "https://neolombard.ru/about/",
        "https://neolombard.ru/blog/contacts/",
        "https://neolombard.ru/uslugi/",
    ]


def test_check_broken_links_keeps_only_broken():
    def handler(request):
        if str(request.url).endswith("/missing"):
            return httpx2.Response(404, text="нет страницы")
        return httpx2.Response(200, text="<html></html>")

    transport = httpx2.MockTransport(handler)
    broken = check_broken_links(
        ["https://neolombard.ru/", "https://neolombard.ru/missing"],
        transport=transport,
    )

    assert broken == [{"url": "https://neolombard.ru/missing", "status": 404}]


def test_check_broken_links_reports_network_error():
    def handler(request):
        if str(request.url).endswith("/down"):
            raise httpx2.ConnectError("connection refused")
        return httpx2.Response(200, text="<html></html>")

    transport = httpx2.MockTransport(handler)
    broken = check_broken_links(
        ["https://neolombard.ru/down", "https://neolombard.ru/"],
        transport=transport,
    )

    assert len(broken) == 1
    assert broken[0]["url"] == "https://neolombard.ru/down"
    assert "status" not in broken[0]
    assert broken[0]["error"]


def test_check_broken_links_empty_list():
    def handler(request):
        raise AssertionError("запросов быть не должно")

    transport = httpx2.MockTransport(handler)
    assert check_broken_links([], transport=transport) == []


SCAN_SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://neolombard.ru/missing</loc></url>
  <url><loc>https://neolombard.ru/notitle</loc></url>
  <url><loc>https://neolombard.ru/ok</loc></url>
</urlset>
"""

GOOD_PAGE = """<html><head><title>Ломбард</title>
<meta name="description" content="Займы под залог."></head></html>"""

NO_TITLE_PAGE = """<html><head>
<meta name="description" content="Займы под залог."></head></html>"""


def test_scan_site_collects_errors():
    def handler(request):
        url = str(request.url)
        if url.endswith("sitemap.xml"):
            return httpx2.Response(200, text=SCAN_SITEMAP)
        if url.endswith("/missing"):
            return httpx2.Response(404, text="нет страницы")
        if url.endswith("/notitle"):
            return httpx2.Response(200, text=NO_TITLE_PAGE)
        return httpx2.Response(200, text=GOOD_PAGE)

    transport = httpx2.MockTransport(handler)
    errors = scan_site("https://neolombard.ru/sitemap.xml", transport=transport)

    assert errors == [
        "страница https://neolombard.ru/missing: код 404",
        "страница https://neolombard.ru/notitle: нет title",
    ]


def test_scan_site_healthy_pages_have_no_errors():
    def handler(request):
        url = str(request.url)
        if url.endswith("sitemap.xml"):
            return httpx2.Response(
                200,
                text=(
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    "<url><loc>https://neolombard.ru/ok</loc></url>"
                    "</urlset>"
                ),
            )
        return httpx2.Response(200, text=GOOD_PAGE)

    transport = httpx2.MockTransport(handler)
    assert scan_site("https://neolombard.ru/sitemap.xml", transport=transport) == []


def test_scan_site_limit_cuts_pages():
    requested = []

    def handler(request):
        url = str(request.url)
        if url.endswith("sitemap.xml"):
            return httpx2.Response(200, text=SCAN_SITEMAP)
        if url.endswith("/robots.txt"):
            return httpx2.Response(200, text="User-agent: *")
        requested.append(url)
        return httpx2.Response(404, text="нет страницы")

    transport = httpx2.MockTransport(handler)
    errors = scan_site("https://neolombard.ru/sitemap.xml", transport=transport, limit=1)

    assert requested == ["https://neolombard.ru/missing"]
    assert errors == ["страница https://neolombard.ru/missing: код 404"]


ONE_PAGE_SITEMAP = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    "<url><loc>https://neolombard.ru/ok</loc></url>"
    "</urlset>"
)

LINKED_PAGE = """<html><head><title>Ломбард</title>
<meta name="description" content="Займы под залог."></head>
<body><a href="/gone">Гарантии</a><a href="https://example.com/">Чужой</a></body></html>"""


def test_scan_site_skips_link_checks():
    requested = []

    def handler(request):
        url = str(request.url)
        if url.endswith("sitemap.xml"):
            return httpx2.Response(200, text=ONE_PAGE_SITEMAP)
        if url.endswith("/robots.txt"):
            return httpx2.Response(200, text="User-agent: *")
        requested.append(url)
        if url.endswith("/gone"):
            return httpx2.Response(404, text="нет страницы")
        return httpx2.Response(200, text=LINKED_PAGE)

    transport = httpx2.MockTransport(handler)
    errors = scan_site("https://neolombard.ru/sitemap.xml", transport=transport)

    assert errors == []
    assert requested == ["https://neolombard.ru/ok"]


def test_scan_site_reports_missing_robots():
    def handler(request):
        url = str(request.url)
        if url.endswith("sitemap.xml"):
            return httpx2.Response(200, text=ONE_PAGE_SITEMAP)
        if url.endswith("/robots.txt"):
            return httpx2.Response(404, text="не найдено")
        return httpx2.Response(200, text=GOOD_PAGE)

    transport = httpx2.MockTransport(handler)
    errors = scan_site("https://neolombard.ru/sitemap.xml", transport=transport)

    assert errors == ["robots.txt https://neolombard.ru/robots.txt: не найден"]


def test_scan_site_uses_single_client(monkeypatch):
    created = []
    real_client = httpx2.Client

    def factory(*args, **kwargs):
        created.append(1)
        return real_client(*args, **kwargs)

    monkeypatch.setattr(scanner_module.httpx2, "Client", factory)

    def handler(request):
        url = str(request.url)
        if url.endswith("sitemap.xml"):
            return httpx2.Response(200, text=SCAN_SITEMAP)
        if url.endswith("/robots.txt"):
            return httpx2.Response(200, text="User-agent: *")
        return httpx2.Response(200, text=GOOD_PAGE)

    transport = httpx2.MockTransport(handler)
    scan_site("https://neolombard.ru/sitemap.xml", transport=transport)

    assert len(created) == 2


def test_check_page_with_client():
    def handler(request):
        return httpx2.Response(200, text=PAGE)

    client = httpx2.Client(transport=httpx2.MockTransport(handler))
    page = check_page("https://neolombard.ru/", client=client)

    assert page["status"] == 200
    assert page["title"] == "Ломбард в Москве"
    assert page["description"] == "Займы под залог."


def test_scan_site_healthy_page_with_links():
    def handler(request):
        url = str(request.url)
        if url.endswith("sitemap.xml"):
            return httpx2.Response(200, text=ONE_PAGE_SITEMAP)
        if url.endswith("/robots.txt"):
            return httpx2.Response(200, text="User-agent: *")
        return httpx2.Response(200, text=LINKED_PAGE)

    transport = httpx2.MockTransport(handler)
    assert scan_site("https://neolombard.ru/sitemap.xml", transport=transport) == []


def test_compute_fingerprint_same_page():
    page = {"status": 200, "title": "Ломбард", "description": "Займы под залог."}

    assert compute_fingerprint(page) == compute_fingerprint(dict(page))


def test_compute_fingerprint_different_title():
    first = {"status": 200, "title": "Ломбард", "description": "Займы под залог."}
    second = {"status": 200, "title": "Ломбард в Москве", "description": "Займы под залог."}

    assert compute_fingerprint(first) != compute_fingerprint(second)


NO_TITLE_URL = "https://neolombard.ru/notitle"
NO_TITLE_PAGE_INFO = {"status": 200, "title": "", "description": "Займы под залог."}


def _incremental_handler(request):
    url = str(request.url)
    if url.endswith("sitemap.xml"):
        return httpx2.Response(200, text=ONE_PAGE_SITEMAP.replace("/ok", "/notitle"))
    if url.endswith("/robots.txt"):
        return httpx2.Response(200, text="User-agent: *")
    return httpx2.Response(200, text=NO_TITLE_PAGE)


def test_scan_site_incremental_skips_unchanged(tmp_path):
    fingerprints_path = str(tmp_path / "fingerprints.json")
    save_fingerprints(
        fingerprints_path, {NO_TITLE_URL: compute_fingerprint(NO_TITLE_PAGE_INFO)}
    )

    transport = httpx2.MockTransport(_incremental_handler)
    errors, updated = scan_site_incremental(
        "https://neolombard.ru/sitemap.xml",
        fingerprints_path,
        transport=transport,
    )

    assert errors == []
    assert updated == {NO_TITLE_URL: compute_fingerprint(NO_TITLE_PAGE_INFO)}


def test_scan_site_incremental_reports_changed(tmp_path):
    fingerprints_path = str(tmp_path / "fingerprints.json")
    save_fingerprints(fingerprints_path, {NO_TITLE_URL: "старый отпечаток"})

    transport = httpx2.MockTransport(_incremental_handler)
    errors, updated = scan_site_incremental(
        "https://neolombard.ru/sitemap.xml",
        fingerprints_path,
        transport=transport,
    )

    assert errors == [f"страница {NO_TITLE_URL}: нет title"]
    assert updated[NO_TITLE_URL] == compute_fingerprint(NO_TITLE_PAGE_INFO)
