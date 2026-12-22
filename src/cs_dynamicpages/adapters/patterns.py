"""
See for some context: https://community.plone.org/t/customizing-contentbrowser-pattern-options/22812

this adapter provides dynamic pattern_options to allow selecting any Image-ish
content-type that previously is enabled in the TinyMCE control-panel as an
"image object"

"""

from ..behaviors.related_image import IImageRelationList
from plone import api


try:
    # This is for Plone 6.1
    from plone.app.z3cform.interfaces import IContentBrowserWidget
except ImportError:
    # This is for previous versions of Plone
    from plone.app.z3cform.interfaces import (
        IRelatedItemsWidget as IContentBrowserWidget,
    )

from z3c.form.interfaces import IValue
from zope.component import adapter
from zope.interface import implementer
from zope.interface import Interface


def get_related_image_pattern_options(field):
    """Return ContentBrowser pattern options for the related_image field.

    ContentBrowserWidget only sets maximumSelectionSize for IChoice fields,
    not for RelationList, so max_length=1 must be mirrored here.
    """
    options = {
        "recentlyUsed": True,
        "selectableTypes": api.portal.get_registry_record("plone.image_objects"),
        "upload": True,
        "uploadAcceptedMimetypes": "image/*",
    }
    max_length = getattr(field, "max_length", None)
    if max_length:
        options["maximumSelectionSize"] = max_length
    return options


@implementer(IValue)
@adapter(
    Interface,  # IContentListingMarker in the original
    Interface,  # IRequest in the original
    Interface,  # IForm in the original
    IImageRelationList,
    IContentBrowserWidget,
)
class RelatedImageContentbrowserPatternOptions:
    """Adapter class for custon pattern options"""

    def __init__(self, context, request, form, field, widget):
        self.context = context
        self.request = request
        self.form = form
        self.field = field
        self.widget = widget

    def get(self):
        return get_related_image_pattern_options(self.field)
