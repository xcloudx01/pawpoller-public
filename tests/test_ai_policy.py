from types import SimpleNamespace

import pytest

from posting import ai_policy


def art(tags=None, variants=None):
    return SimpleNamespace(tags_by_platform=tags or {}, variants=variants or [])


@pytest.mark.parametrize("tag", ["ai", "AIART", "#AI-Furry", "ai_generated", "AI assisted"])
def test_normalized_markers(tag):
    a = art({"core": [tag]})
    assert ai_policy.refusal(a, "fa")
    assert ai_policy.refusal(a, "ib")
    assert ai_policy.refusal(a, "unknown")
    assert not ai_policy.refusal(a, "bsky")


def test_no_substring_match():
    assert not ai_policy.markers(art({"core": ["tail", "chair", "portrait", "no_ai"]}))


def test_cross_platform_and_variant_evidence_survives_tag_fitting():
    a = art({"bsky": ["aiart"], "fa": ["furry"]}, [{"tags": {"default": ["ai_generated"]}}])
    assert ai_policy.refusal(a, "fa", ["furry"])
    assert ai_policy.refusal(art(), "fa", ["aifurry"])


def test_no_marker_does_not_change_ordinary_posting():
    assert not ai_policy.refusal(art({"core": ["furry"]}), "fa")


def test_all_work_posters_classified():
    from posting.manager import WORK_POSTERS
    assert WORK_POSTERS <= ai_policy.overview(art())["platforms"].keys()


def test_policy_status_is_not_permission():
    assert not ai_policy.policy("fn")["automatic"]
    assert ai_policy.policy("fn")["evidence"] == "unverified"


def test_furbooru_is_conditional_with_its_own_rules():
    p = ai_policy.policy("fbr")
    assert p["group"] == ai_policy.CONDITIONAL and not p["automatic"]
    assert p["source"] == "https://furbooru.org/pages/rules" and p["evidence"] == "official"
    assert "machine learning assisted" in p["note"]


def test_corrected_classifications():
    # e621 bans generated gallery uploads; Weasyl bars mainly-generated submissions.
    assert ai_policy.policy("e621")["group"] == ai_policy.NO
    assert ai_policy.policy("ws")["group"] == ai_policy.CONDITIONAL
    assert "mainly" in ai_policy.policy("ws")["note"]


@pytest.mark.parametrize("tag", ["NovelAI", "niji_journey", "SDXL", "txt2img", "ai-artwork"])
def test_tool_name_markers(tag):
    assert ai_policy.markers(art({"core": [tag]})) == [tag]


def test_registry_without_a_piece_for_the_new_post_form():
    from routes.artwork_api import artwork_ai_policy
    info = artwork_ai_policy()
    assert info["markers"] == []
    assert info["platforms"]["fa"]["group"] == ai_policy.NO
    assert "aiart" in info["aliases"]


def test_marker_sources_separate_what_the_editor_can_remove():
    a = art({"core": ["aiart", "wolf"], "auxiliary": ["comfyui"], "fa": ["AI"], "bsky": ["wolf"]},
            [{"tags": {"default": ["ai_generated"]}}])
    src = ai_policy.marker_sources(a)
    assert src == {"canonical": ["aiart", "comfyui"], "platforms": {"fa": ["AI"]}, "variants": ["ai_generated"]}
    assert ai_policy.overview(a)["sources"] == src


def test_sofurry_and_e621_link_their_own_rules():
    assert ai_policy.policy("sf")["source"] == "https://sofurry.com/legal/aup#ai-generated-works"
    assert ai_policy.policy("e621")["source"] == "https://e621.net/help/uploading_guidelines"
    assert ai_policy.policy("sf")["evidence"] == ai_policy.policy("e621")["evidence"] == "official"
