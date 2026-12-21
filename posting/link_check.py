"""Is a posted link still live? A sanity check for posts deleted on the site itself.

PawPoller can't see a deletion made on the website, so a post removed there kept showing as
"posted" (and blocked re-posting) until Forget was used. This asks the site, conservatively:

* ``gone``    — clear evidence the post no longer exists: HTTP 404/410, the site's own
                "not found" page, or Bluesky's API saying the post doesn't exist.
* ``ok``      — the page answered normally. Not proof of life (some sites answer 200 for
                anything), only "no sign it's gone".
* ``unknown`` — anything else: bot checks, login walls, rate limits, timeouts. Never acted on.

Nothing here forgets a post: the Library flags ``gone`` and the user decides.
Results are cached per URL for a few hours so opening a piece doesn't hammer the sites.
"""
from __future__ import annotations

import asyncio
import re
import time

import httpx

TTL_SECONDS = 6 * 3600
MAX_URLS = 20
USER_AGENT = "PawPoller (posted-link check)"

_cache: dict[str, dict] = {}

# A site that answers 200 with a "not found" page: (host suffix, phrases that only appear there).
_NOT_FOUND_PAGES = (
    ("furaffinity.net", ("The submission you are trying to find is not in our database",)),
)

_BSKY_POST = re.compile(r"^https?://(?:www\.)?bsky\.app/profile/([^/?#]+)/post/([^/?#]+)")


def _result(state: str, reason: str = "") -> dict:
    return {"state": state, "reason": reason, "checked_at": time.time()}


async def _check_one(client: httpx.AsyncClient, url: str) -> dict:
    try:
        m = _BSKY_POST.match(url)
        if m:
            # bsky.app is a single-page app that answers 200 for anything; ask the public API.
            r = await client.get(
                "https://public.api.bsky.app/xrpc/app.bsky.feed.getPostThread",
                params={"uri": f"at://{m[1]}/app.bsky.feed.post/{m[2]}", "depth": 0, "parentHeight": 0})
            if r.status_code == 200:
                return _result("ok")
            if r.status_code == 400 and "NotFound" in r.text:
                return _result("gone", "Bluesky says this post doesn't exist")
            return _result("unknown", f"Bluesky answered {r.status_code}")
        r = await client.get(url)
    except httpx.HTTPError as e:
        return _result("unknown", type(e).__name__)
    if r.status_code in (404, 410):
        return _result("gone", f"the site answered {r.status_code} (not found)")
    if r.status_code == 200:
        host = (r.url.host or "").lower()
        for suffix, phrases in _NOT_FOUND_PAGES:
            if host.endswith(suffix) and any(p in r.text for p in phrases):
                return _result("gone", "the site shows its \"not found\" page")
        return _result("ok")
    return _result("unknown", f"the site answered {r.status_code}")


async def check(urls: list[str], *, force: bool = False) -> dict[str, dict]:
    """``{url: {state, reason, checked_at}}`` for each http(s) URL, cached for TTL_SECONDS."""
    wanted = [u for u in dict.fromkeys(urls or []) if isinstance(u, str) and u.startswith(("http://", "https://"))]
    wanted = wanted[:MAX_URLS]
    now = time.time()
    out: dict[str, dict] = {}
    todo = []
    for u in wanted:
        hit = _cache.get(u)
        if hit and not force and now - hit["checked_at"] < TTL_SECONDS:
            out[u] = hit
        else:
            todo.append(u)
    if todo:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True,
                                     headers={"User-Agent": USER_AGENT}) as client:
            results = await asyncio.gather(*(_check_one(client, u) for u in todo))
        for u, res in zip(todo, results):
            _cache[u] = res
            out[u] = res
    return out
