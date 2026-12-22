"""Browser view that renders the in-place edit form for a row or featured item."""

from cs_dynamicpages.adapters.patterns import get_related_image_pattern_options
from cs_dynamicpages.behaviors.related_image import IRelatedImage
from cs_dynamicpages.inline_edit import get_allowed_inline_fields
from cs_dynamicpages.inline_edit import get_inline_values
from plone.app.contenttypes.behaviors.richtext import IRichTextBehavior
from plone.app.z3cform.widgets.contentbrowser import get_contentbrowser_options
from plone.app.z3cform.widgets.richtext import get_tinymce_options
from Products.Five.browser import BrowserView
from zope.globalrequest import getRequest
from zope.globalrequest import setRequest

import json


class InlineEditFormView(BrowserView):
    """Render the inline edit panel for the current row/featured item."""

    def _with_global_request(self, callback):
        """Some Plone pattern-option helpers read the global request."""
        previous = getRequest()
        if previous is None:
            setRequest(self.request)
        try:
            return callback()
        finally:
            if previous is None:
                setRequest(None)

    @property
    def allowed_fields(self):
        return get_allowed_inline_fields(self.context)

    @property
    def values(self):
        return get_inline_values(self.context)

    @property
    def tinymce_options(self):
        field = IRichTextBehavior["text"]

        def build_options():
            options = get_tinymce_options(self.context, field, self.request)
            # Inline mode only for this editor; keep the site-wide
            # plone.inline setting untouched.
            options["inline"] = True
            return options

        return json.dumps(self._with_global_request(build_options))

    @property
    def contentbrowser_options(self):
        field = IRelatedImage["related_image"]

        def build_options():
            options = get_contentbrowser_options(
                context=self.context,
                value=self.values["related_image"],
                separator=";",
                vocabulary_name="cs_dynamicpages.RelatedImageSource",
                vocabulary_view="@@getVocabulary",
                field_name="related_image",
            )
            options.update(get_related_image_pattern_options(field))
            return options

        return json.dumps(self._with_global_request(build_options))
