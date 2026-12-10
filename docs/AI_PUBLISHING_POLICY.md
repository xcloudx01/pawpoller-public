# AI publication policy

Snapshot reviewed 2026-12-10. Source of truth: [posting/ai_policy.py](../posting/ai_policy.py).
This concerns uploading generated artwork, not permission to train on it.
No AI = prohibited, or conservatively treated as prohibited based on secondary evidence (SoFurry, Itaku, e621).
AI Allowed = no blanket ban identified; all ordinary content rules still apply.
AI Allowed* = conditional or unresolved; **not** a positive permission if evidence is unverified.

## Minimal patch
Library detail exposes the registry and detected signals. An always-visible "AI site rules"
button in the Tags header (Library and new-post form) opens the grouped list in a popup and
highlights with the found tags. No AI site rows grey out live while the post has AI tags.
Before Publish now or Schedule, saved and unsaved override tags are checked.
The backend render preparation checks original piece tags, platform overrides,
variants and package tags before metadata stripping, and refuses risky targets.
Batch planning and single scheduling use the same policy. Queue execution returns
through the existing manager, so changes after scheduling are checked again.
No database migration, global preference, network lookup on publish, or changes to
rating/account gates. Refused sites must be unticked in the Library; direct API
multi-site execution may continue with safe targets.

## Boundaries
Tag detection is a heuristic, not content analysis or provenance verification.
No permanent provenance field or automatic native disclosure is added.
Piece-wide matching deliberately errs on the side of caution for mixed renders.
No override button: conditional and unverified sites require manual review and
manual posting until the required platform-specific integration is implemented.
The policy panel does not reorder the persona picker. Poll-only destinations
are recorded but not added to publish controls. Rule34 manual preparation,
Discord announcements, story and standalone social-post paths, metadata-only
edits, external tools and direct platform uploads are not enforcement surfaces
in this artwork-focused patch. Recheck policy sources regularly; unavailable
primary sources are marked as secondary or unverified rather than guaranteed.
