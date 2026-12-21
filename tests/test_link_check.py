"""Dead-link sanity check: only clear evidence counts as gone; anything else is unknown or ok."""
import asyncio

import httpx
import pytest

from posting import link_check


def run(urls, handler, force=True):
    transport = httpx.MockTransport(handler)
    real = httpx.AsyncClient

    def client(*a, **kw):
        kw["transport"] = transport
        return real(*a, **kw)

    link_check.httpx.AsyncClient, saved = client, link_check.httpx.AsyncClient
    try:
        return asyncio.run(link_check.check(urls, force=force))
    finally:
        link_check.httpx.AsyncClient = saved


@pytest.fixture(autouse=True)
def _clear():
    link_check._cache.clear()


def test_status_codes():
    codes = {"/a": 200, "/b": 404, "/c": 410, "/d": 403, "/e": 503}
    res = run([f"https://example.org{p}" for p in codes],
              lambda r: httpx.Response(codes[r.url.path], text="x"))
    assert {u[-2:]: v["state"] for u, v in res.items()} == {
        "/a": "ok", "/b": "gone", "/c": "gone", "/d": "unknown", "/e": "unknown"}


def test_fa_not_found_page_is_gone_but_a_normal_page_is_ok():
    def h(r):
        if r.url.path.endswith("/1/"):
            return httpx.Response(200, text="System Message: The submission you are trying to find is not in our database.")
        return httpx.Response(200, text="<title>A fox</title>")
    res = run(["https://www.furaffinity.net/view/1/", "https://www.furaffinity.net/view/2/"], h)
    assert res["https://www.furaffinity.net/view/1/"]["state"] == "gone"
    assert res["https://www.furaffinity.net/view/2/"]["state"] == "ok"


def test_bluesky_uses_the_api():
    seen = []

    def h(r):
        seen.append(str(r.url))
        if "rkeygone" in str(r.url):
            return httpx.Response(400, json={"error": "NotFound", "message": "Post not found"})
        return httpx.Response(200, json={"thread": {}})
    res = run(["https://bsky.app/profile/a.bsky.social/post/rkeygone",
               "https://bsky.app/profile/a.bsky.social/post/rkeyok"], h)
    assert all("public.api.bsky.app" in u for u in seen)
    assert res["https://bsky.app/profile/a.bsky.social/post/rkeygone"]["state"] == "gone"
    assert res["https://bsky.app/profile/a.bsky.social/post/rkeyok"]["state"] == "ok"


def test_network_errors_are_unknown_and_results_are_cached():
    calls = []

    def boom(r):
        calls.append(1)
        raise httpx.ConnectError("down")
    assert run(["https://example.org/x"], boom)["https://example.org/x"]["state"] == "unknown"
    run(["https://example.org/x"], boom, force=False)
    assert len(calls) == 1


def test_only_http_urls_are_fetched():
    res = run(["file:///etc/passwd", "javascript:alert(1)", "https://example.org/ok"],
              lambda r: httpx.Response(200))
    assert list(res) == ["https://example.org/ok"]
