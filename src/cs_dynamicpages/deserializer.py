"""REST API deserializer restrictions for in-place editing.

The standard plone.restapi deserializer silently ignores unknown or forbidden
fields. For DynamicPageRow / DynamicPageRowFeatured we enforce the configured
inline-editable content fields server-side as well, so a forged PATCH cannot
edit a content field that the row type does not expose (or a field that is
not part of the inline-editing contract at all).
"""

from cs_dynamicpages.content.dynamic_page_row import IDynamicPageRow
from cs_dynamicpages.content.dynamic_page_row_featured import IDynamicPageRowFeatured
from cs_dynamicpages.inline_edit import get_allowed_inline_fields
from cs_dynamicpages.inline_edit import get_schema_field_names
from plone import api
from plone.restapi.deserializer import json_body
from plone.restapi.deserializer.dxcontent import DeserializeFromJson
from plone.restapi.exceptions import DeserializationError
from plone.restapi.interfaces import IDeserializeFromJson
from zope.component import adapter
from zope.component import queryUtility
from zope.interface import implementer
from zope.interface import Interface
from zope.intid.interfaces import IIntIds


def _resolve_related_target(value):
    portal = api.portal.get()
    portal_url = portal.absolute_url()
    if isinstance(value, dict):
        value = value.get("@id")
    if isinstance(value, int):
        intids = queryUtility(IIntIds)
        return intids.queryObject(value) if intids else None
    if isinstance(value, str):
        if value.startswith(portal_url):
            return portal.restrictedTraverse(value[len(portal_url) + 1 :], None)
        if value.startswith("/"):
            return portal.restrictedTraverse(value.lstrip("/"), None)
        catalog = api.portal.get_tool("portal_catalog")
        brain = catalog(UID=value)
        if brain:
            return brain[0].getObject()
    return None


def _validate_related_image_targets(data):
    if "related_image" not in data:
        return
    values = data["related_image"]
    if values is None:
        return
    if not isinstance(values, (list, tuple)):
        values = [values]
    allowed_types = api.portal.get_registry_record("plone.image_objects") or ["Image"]
    for value in values:
        target = _resolve_related_target(value)
        if target is None:
            # Let the standard deserializer report unresolved relations.
            continue
        if getattr(target, "portal_type", None) not in allowed_types:
            raise DeserializationError(
                "related_image must reference one of the configured image "
                "content types: {}".format(", ".join(allowed_types))
            )


class InlineEditWhitelistMixin:
    def __call__(
        self,
        validate_all=False,
        data=None,
        create=False,
        mask_validation_errors=True,
    ):
        if data is None:
            data = json_body(self.request)
        if not create and isinstance(data, dict):
            allowed = set(get_allowed_inline_fields(self.context))
            schema_fields = set(get_schema_field_names(self.context))
            disallowed = sorted(
                key for key in data if key in schema_fields and key not in allowed
            )
            if disallowed:
                raise DeserializationError(
                    "Fields not allowed for inline editing: {}".format(
                        ", ".join(disallowed)
                    )
                )
            _validate_related_image_targets(data)
        return super().__call__(
            validate_all=validate_all,
            data=data,
            create=create,
            mask_validation_errors=mask_validation_errors,
        )


@implementer(IDeserializeFromJson)
@adapter(IDynamicPageRow, Interface)
class RowInlineEditDeserializeFromJson(InlineEditWhitelistMixin, DeserializeFromJson):
    pass


@implementer(IDeserializeFromJson)
@adapter(IDynamicPageRowFeatured, Interface)
class FeaturedInlineEditDeserializeFromJson(
    InlineEditWhitelistMixin, DeserializeFromJson
):
    pass
