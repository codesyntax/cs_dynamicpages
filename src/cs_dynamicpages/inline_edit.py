"""Helpers for in-place editing of DynamicPageRow / DynamicPageRowFeatured."""

from plone import api
from plone.base.utils import safe_hasattr
from plone.uuid.interfaces import IUUID
from zope.component import getUtility
from zope.intid.interfaces import IIntIds


# Content fields that may be edited in place in phase 1. Layout/structural
# fields stay in the standard Plone edit form.
INLINE_EDITABLE_FIELDS = (
    "title",
    "description",
    "text",
    "link_text",
    "link_url",
    "related_image",
    "image_position",
)


def normalize_registry_field_name(field_name):
    """Normalize registry entries like ``IBasic.title`` or
    ``IRichTextBehavior-text`` to the bare JSON/Dexterity field name.
    """
    if not field_name:
        return ""
    return field_name.replace("-", ".").rsplit(".", 1)[-1]


def get_row_type_fields(row_type):
    """Return the configured ``each_row_type_fields`` for a row type."""
    if not row_type:
        return []
    row_type_fields = api.portal.get_registry_record(
        "cs_dynamicpages.dynamic_pages_control_panel.row_type_fields",
        default=[],
    )
    for item in row_type_fields:
        if item.get("row_type") == row_type:
            return item.get("each_row_type_fields", [])
    return []


def _field_available(obj, field_name):
    if field_name in ("title", "description"):
        return True
    return safe_hasattr(obj, field_name)


def get_allowed_inline_fields(obj):
    """Return the inline-editable content fields allowed on ``obj``.

    Rows are restricted by their row type's configured fields (intersected
    with the in-place content field allowlist). Featured items have no
    ``row_type`` of their own, so their available content fields are used.
    """
    from cs_dynamicpages.content.dynamic_page_row import IDynamicPageRow
    from cs_dynamicpages.content.dynamic_page_row_featured import (
        IDynamicPageRowFeatured,
    )

    if IDynamicPageRowFeatured.providedBy(obj):
        candidates = INLINE_EDITABLE_FIELDS
    elif IDynamicPageRow.providedBy(obj):
        configured = {
            normalize_registry_field_name(name)
            for name in get_row_type_fields(getattr(obj, "row_type", None))
        }
        candidates = tuple(
            name for name in INLINE_EDITABLE_FIELDS if name in configured
        )
    else:
        return []

    return [name for name in candidates if _field_available(obj, name)]


def get_related_image_uids(obj):
    """Return the UIDs of the related_image relation list (max one)."""
    related_image = getattr(obj, "related_image", None) or []
    uids = []
    for relation in related_image:
        target = getattr(relation, "to_object", None)
        if target is None:
            # RelationValue.target_id may be resolved through intids if
            # to_object is not available yet.
            target_id = getattr(relation, "target_id", None)
            if target_id is not None:
                try:
                    target = getUtility(IIntIds).queryObject(target_id)
                except Exception:
                    target = None
        if target is None:
            continue
        uid = IUUID(target, None)
        if uid:
            uids.append(uid)
    return uids


def get_inline_values(obj):
    """Return the raw values used to prefill the in-place edit form.

    For rich text, ``raw`` is used (never the rendered ``output``) so that
    saving does not normalize/lose stored markup through output filters.
    """
    text = getattr(obj, "text", None)
    if text is None:
        raw_text = ""
    else:
        raw_text = getattr(text, "raw", None)
        if raw_text is None:
            raw_text = str(text)

    return {
        "title": getattr(obj, "title", "") or "",
        "description": getattr(obj, "description", "") or "",
        "text": raw_text or "",
        "link_text": getattr(obj, "link_text", "") or "",
        "link_url": getattr(obj, "link_url", "") or "",
        "related_image": ";".join(get_related_image_uids(obj)),
        "image_position": getattr(obj, "image_position", "left") or "left",
    }
