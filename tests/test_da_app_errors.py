"""DeviantArt app-credential failures read as a cause and a fix, settled by the authorize page."""
import asyncio

import httpx

from clients.da.client import explain_client_failure
from posting.manager import is_permanent_error


def _http(location):
    def h(r):
        assert "oauth2/authorize" in str(r.url)
        return httpx.Response(302, headers={"location": location})
    return httpx.AsyncClient(transport=httpx.MockTransport(h))


UNKNOWN = "https://www.deviantart.com/settings/applications/redirect_error?error=unauthorized_client&error_description=Invalid+client_id.&client_id=86332"
KNOWN = "https://www.deviantart.com/users/login?ref=x"


def run(location, status, body):
    async def go():
        async with _http(location) as h:
            return await explain_client_failure(h, "86332", status, body)
    return asyncio.run(go())


def test_unknown_app_from_a_500():
    msg = run(UNKNOWN, 500, '{"error":"server_error"}')
    assert "doesn't recognise this app (client ID 86332)" in msg and "Settings → Platforms → DeviantArt" in msg and "Disconnect" in msg


def test_unknown_app_from_invalid_client():
    assert "doesn't recognise this app" in run(UNKNOWN, 401, '{"error":"invalid_client"}')


def test_known_app_invalid_client_is_the_secret():
    assert "rejected this app's client secret" in run(KNOWN, 401, '{"error":"invalid_client"}')


def test_known_app_500_is_an_outage_not_explained():
    assert run(KNOWN, 500, '{"error":"server_error"}') is None


def test_other_errors_are_left_alone():
    assert run(UNKNOWN, 400, '{"error":"invalid_grant"}') is None


def test_these_are_never_retried():
    assert is_permanent_error("DA: DeviantArt doesn't recognise this app (client ID 1): x")
    assert is_permanent_error("DA: DeviantArt rejected this app's client secret (client ID 1): x")
