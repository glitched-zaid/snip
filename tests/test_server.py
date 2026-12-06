import http.client
import json
import threading

import pytest

from snip.server import create_server, validate_url


@pytest.fixture()
def api():
    server = create_server("127.0.0.1", 0, ":memory:")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_port

    def call(method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", port)
        payload = json.dumps(body) if body is not None else None
        conn.request(method, path, body=payload,
                     headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        data = json.loads(resp.read() or b"null")
        headers = dict(resp.getheaders())
        conn.close()
        return resp.status, data, headers

    yield call
    server.shutdown()
    server.server_close()


def test_create_and_redirect(api):
    status, data, _ = api("POST", "/api/links", {"url": "https://example.com/page"})
    assert status == 201
    status, _, headers = api("GET", f"/{data['code']}")
    assert status == 302
    assert headers["Location"] == "https://example.com/page"
    _, stats, _ = api("GET", f"/api/links/{data['code']}")
    assert stats["clicks"] == 1


@pytest.mark.parametrize("bad", ["ftp://x.com", "not a url", "", "javascript:alert(1)"])
def test_rejects_bad_urls(api, bad):
    status, data, _ = api("POST", "/api/links", {"url": bad})
    assert status == 400
    assert "error" in data


def test_unknown_code_404(api):
    assert api("GET", "/zzzzzz")[0] == 404
    assert api("GET", "/api/links/zzzzzz")[0] == 404


def test_validate_url_strips_whitespace():
    assert validate_url("  https://example.com  ") == "https://example.com"
