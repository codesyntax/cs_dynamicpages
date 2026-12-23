"""Helpers for in-place editing of DynamicPageRow / DynamicPageRowFeatured."""

from plone import api
from plone.dexterity.utils import iterSchemata
from plone.uuid.interfaces import IUUID
from zope.component import getUtility
from zope.intid.interfaces import IIntIds
from zope.schema import getFields


# Structural fields that must never be exposed by the inline editor. Changing
# row_type changes the row rendering/template and therefore belongs in the
# standard edit form.
INLINE_EXCLUDED_FIELDS = ("row_type",)

# Standard Plone metadata fields that the row type field configuration panel
# always keeps visible in the edit form (see edit_dynamicpagerow.js). They are
# included for rows even though they are not listed in each_row_type_fields.
INLINE_ALWAYS_AVAILABLE_FIELDS = (
    "exclude_from_nav",
    "id",
    "creators",
    "contributors",
    "rights",
    "effective",
    "expires",
    "subjects",
    "language",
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


def get_schema_field_names(obj):
    """Return the field names provided by ``obj``'s schema and behaviors."""
    names = []
    for schema in iterSchemata(obj):
        for name in getFields(schema):
            if name not in names:
                names.append(name)
    return names


def get_allowed_inline_fields(obj):
    """Return the inline-editable fields allowed on ``obj``.

    Rows are restricted by their row type's configured ``row_type_fields``
    panel (intersected with the fields that actually exist in their schema
    and enabled behaviors). Featured items have no ``row_type`` of their own,
    so all their schema fields are allowed. ``row_type`` is always excluded.
    """
    from cs_dynamicpages.content.dynamic_page_row import IDynamicPageRow
    from cs_dynamicpages.content.dynamic_page_row_featured import (
        IDynamicPageRowFeatured,
    )

    is_featured = IDynamicPageRowFeatured.providedBy(obj)
    is_row = IDynamicPageRow.providedBy(obj)
    if not is_featured and not is_row:
        return []

    candidates = [
        name
        for name in get_schema_field_names(obj)
        if name not in INLINE_EXCLUDED_FIELDS
    ]
    if is_row and not is_featured:
        configured = {
            normalize_registry_field_name(name)
            for name in get_row_type_fields(getattr(obj, "row_type", None))
        }
        always_available = set(INLINE_ALWAYS_AVAILABLE_FIELDS)
        candidates = [
            name
            for name in candidates
            if name in configured or name in always_available
        ]

    return candidates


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
