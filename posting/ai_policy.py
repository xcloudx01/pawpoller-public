"""Artwork AI policy snapshot; rules describe publication, not model training.

A tag is a signal, not proof of provenance. For conditional or unverified sites
we intentionally refuse automatic upload until the integration can demonstrate
the required disclosure/conditions. Never silently strip an AI marker.
"""
from __future__ import annotations

import re

REVIEWED = "2026-12-10"
NO = "No AI"
YES = "AI Allowed"
CONDITIONAL = "AI Allowed*"

# code: (group, explanation, source, evidence)
_ROWS = {
    "fa": (NO, "AI-generated content and derivatives are prohibited.", "https://www.furaffinity.net/aup/", "official"),
    "ng": (NO, "AI-generated art is prohibited in the Art Portal; other portals have their own rules.", "https://www.newgrounds.com/wiki/help-information/terms-of-use/art-guidelines", "official"),
    "th": (NO, "AI-generated content is prohibited.", "https://toyhou.se/~rules", "official"),
    "sqw": (NO, "AI-generated works are not welcomed in the archive.", "https://blog.squidge.org/squidge-org-policies/the-terms-of-service-for-squidge-org", "official"),
    "sf": (NO, "The Acceptable Use Policy prohibits AI-generated works.", "https://sofurry.com/legal/aup#ai-generated-works", "official"),
    "ik": (NO, "Rule 8 reportedly prohibits AI-generated content; official page could not be read.", "https://itaku.ee/help/rules", "secondary"),
    "e621": (NO, "The uploading guidelines prohibit AI-generated artwork; any narrow exceptions there are not permission for generated art.", "https://e621.net/help/uploading_guidelines", "official"),
    "ib": (CONDITIONAL, "Freely reusable tools and models; required AI/tool/model tags and prompts, seeds, LoRAs and model details; restrictions on artist imitation, monetization and repeated prompts; assisted work may require original inputs.", "https://wiki.inkbunny.net/wiki/ACP", "official"),
    "ws": (CONDITIONAL, "Submissions must not consist mainly of generated content (so fully generated art is effectively barred); any generated material used must be clearly disclosed in the same post.", "https://www.weasyl.com/policy/community", "official"),
    "da": (CONDITIONAL, "Apply the native Created using AI tools label when required, including materially AI-generated works offered for sale.", "https://www.deviantartsupport.com/kb/en/article/what-are-the-different-label-options-when-submitting-a-deviation", "official"),
    "pix": (CONDITIONAL, "Set the native AI-generated option for work created wholly or mostly by AI.", "https://www.pixiv.help/hc/en-us/articles/11866194231577-What-is-the-AI-generated-option-in-my-work-settings", "official"),
    "ig": (CONDITIONAL, "Meta labels AI content; realistic synthetic video/audio requires disclosure. Check native disclosure and ordinary media rules.", "https://about.fb.com/news/2024/04/metas-approach-to-labeling-ai-generated-content-and-manipulated-media/", "official"),
    "fb": (CONDITIONAL, "Meta AI labeling and realistic synthetic media disclosure requirements apply.", "https://about.fb.com/news/2024/04/metas-approach-to-labeling-ai-generated-content-and-manipulated-media/", "official"),
    "thr": (CONDITIONAL, "Meta AI labeling and realistic synthetic media disclosure requirements apply.", "https://about.fb.com/news/2024/02/labeling-ai-generated-images-on-facebook-instagram-and-threads/", "official"),
    "pat": (CONDITIONAL, "Rules depend on page category; illustrated adult work and hyperrealistic depictions have different requirements, including documented consent for real people.", "https://support.patreon.com/hc/en-us/articles/34055590411789-Understanding-Patreon-s-AI-policies-for-Adult-18-creators", "official"),
    "yt": (CONDITIONAL, "Disclose realistic or meaningfully altered synthetic content using YouTube's native AI setting.", "https://support.google.com/youtube/answer/14328491", "official"),
    "sc": (CONDITIONAL, "EU AI Act transparency may apply; unauthorized or misleading impersonation is prohibited.", "https://help.soundcloud.com/hc/en-us/articles/53642308890651-Creators-and-the-EU-AI-Act", "official"),
    "mast": (CONDITIONAL, "Instance rules vary; check the actual destination server.", "https://help.joinmastodon.org/article/12-community-standards", "instance-specific"),
    "r34": (CONDITIONAL, "Manual-only integration; AI submissions have specific tagging and quality restrictions. Check current extended rules before uploading.", "https://rule34.xxx/index.php?id=29107&page=forum&s=view", "official forum"),
    "ao3": (CONDITIONAL, "AI-generated fanworks are permitted only if they otherwise qualify as fanworks and meet archive rules.", "https://secure.ao3.org/admin_posts?hide_banner=true&tag=46", "official"),
    "bsky": (YES, "No blanket AI-art ban identified in the guidelines; normal consent, authenticity, content and labeling rules apply.", "https://bsky.social/about/support/community-guidelines", "official"),
    "tw": (YES, "No blanket AI-art ban identified; harmful misleading synthetic media and non-consensual intimate imagery are prohibited.", "https://help.x.com/en/rules-and-policies/authenticity", "official"),
    "tg": (YES, "No blanket generated-art ban identified in general terms; channel rules and ordinary content restrictions still apply.", "https://telegram.org/tos", "official general terms"),
    "pod": (YES, "Local feed; no third-party upload policy here. Any distribution directory has its own rules.", "", "local"),
    "fn": (CONDITIONAL, "Published upload policy does not resolve AI permission; verify with the site before posting.", "https://about.furrynetwork.com/acceptable-upload-policy/", "unverified"),
    "fbr": (CONDITIONAL, "No AI-only pieces: AI may only be the inspiration or basis for a manually finished artwork. Anything that used AI must be tagged \"machine learning assisted\" and carry an editor: tag with a valid source.", "https://furbooru.org/pages/rules", "official"),
    "tum": (CONDITIONAL, "AI-specific permission not verified; ordinary content restrictions and labels still apply.", "https://help.tumblr.com/article-categories/policy/", "unverified"),
    "wp": (CONDITIONAL, "AI-specific permission not verified; check current Wattpad content rules.", "", "unverified"),
    "pic": (CONDITIONAL, "Streaming terms found; AI-specific rules not verified.", "https://picarto.tv/site/terms", "unverified"),
    "ttv": (CONDITIONAL, "Streaming terms found; AI-specific rules not verified.", "https://www.twitch.tv/p/en/terms-of-service/", "unverified"),
    "discord": (CONDITIONAL, "Announcement webhook, not a gallery destination; channel/server rules vary.", "", "instance-specific"),
}

# Exact normalized aliases, not substring matching (tail, portrait, chair).
ALIASES = frozenset({
    "ai", "aiart", "aifurry", "aigenerated", "aiassisted", "aigeneratedart",
    "aiassistedart", "artificialintelligence", "generatedbyai", "madebyai",
    "madeusingai", "madewithai", "generativeai", "aiimage", "aiimages",
    "aiillustration", "aianimation", "aivideo", "aislop", "stablediffusion",
    "midjourney", "dalle", "comfyui", "texttoimage", "img2img",
    "aiartwork", "aiassistedartwork", "aigeneratedimage", "novelai", "nijijourney",
    "sdxl", "automatic1111", "ponydiffusion", "txt2img",
})

def normalize(tag: str) -> str:
    return re.sub(r"[\s_#-]+", "", str(tag).strip().casefold())

def _tags(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from _tags(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _tags(v)
    elif isinstance(value, str):
        yield value

def markers(artwork, extra_tags=None) -> list[str]:
    # Conservative piece-wide signal, including variants and every platform's
    # saved override, BEFORE fitting/truncating tags or stripping metadata.
    tags = list(_tags(getattr(artwork, "tags_by_platform", {}) or {}))
    for variant in getattr(artwork, "variants", []) or []:
        if isinstance(variant, dict):
            tags.extend(_tags(variant.get("tags")))
    tags.extend(_tags(extra_tags))
    return sorted({t for t in tags if normalize(t) in ALIASES}, key=str.casefold)

def policy(platform: str) -> dict:
    group, note, source, evidence = _ROWS.get(platform, (
        CONDITIONAL, "No verified AI publication policy. Review manually.", "", "unverified"))
    return {"group": group, "note": note, "source": source, "evidence": evidence,
            "automatic": group == YES, "reviewed": REVIEWED}

def refusal(artwork, platform: str, extra_tags=None) -> str | None:
    found = markers(artwork, extra_tags)
    p = policy(platform)
    if not found or p["automatic"]:
        return None
    return (f"AI policy: {platform} — {p['group']}. AI-related tags: {', '.join(found)}. "
            f"{p['note']} Automatic publishing is blocked; review the original work and site rules.")

_CANONICAL_KEYS = frozenset({"core", "default", "auxiliary"})


def _hits(tags) -> list[str]:
    return sorted({t for t in _tags(tags) if normalize(t) in ALIASES}, key=str.casefold)


def marker_sources(artwork) -> dict:
    """Where each saved marker lives, so the Library can tell which ones the tag editor can remove:
    ``canonical`` (the editor's list), ``platforms`` (saved per-site overrides), ``variants``."""
    by_key = getattr(artwork, "tags_by_platform", {}) or {}
    variants = [v.get("tags") for v in (getattr(artwork, "variants", []) or []) if isinstance(v, dict)]
    return {"canonical": _hits([by_key.get(k) for k in _CANONICAL_KEYS]),
            "platforms": {k: h for k, v in by_key.items()
                          if k not in _CANONICAL_KEYS and (h := _hits(v))},
            "variants": _hits(variants)}


def overview(artwork) -> dict:
    return {"platforms": {code: policy(code) for code in _ROWS},
            "markers": markers(artwork), "sources": marker_sources(artwork),
            "aliases": sorted(ALIASES), "reviewed": REVIEWED}
