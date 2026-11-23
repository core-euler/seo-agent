import httpx2
import pytest

from app.scanner import ScanError, check_page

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
