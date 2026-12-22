"""Browser views for in-place editing of rows and featured items.

The offcanvas editor renders the same z3c.form widgets used by the standard
Plone edit form (TinyMCE for rich text, LinkFieldWidget for links,
ContentBrowserWidget for related images, etc.), restricted to the
inline-editable fields allowed for the current row/featured item.
"""

from Acquisition import aq_inner
from cs_dynamicpages.inline_edit import get_allowed_inline_fields
from cs_dynamicpages.inline_edit import INLINE_EDITABLE_FIELDS
from plone.app.z3cform.interfaces import IPloneFormLayer
from plone.dexterity.browser.edit import DefaultEditForm
from plone.z3cform import z2
from Products.Five.browser import BrowserView
from z3c.form import field
from zope.component import getMultiAdapter


class InlineEditForm(DefaultEditForm):
    """Standard Dexterity edit form restricted to inline-editable fields."""

    def update(self):
        self.portal_type = self.context.portal_type
        # Skip DefaultEditForm.update(): it notifies EditBegunEvent, which
        # locks the item. Opening the inline editor must not lock it; the
        # actual PATCH still respects existing locks.
        super(DefaultEditForm, self).update()

    def updateFields(self):
        super().updateFields()
        allowed = set(get_allowed_inline_fields(self.context))

        collected = {}
        for name, form_field in self.fields.items():
            collected[name] = form_field
        for group in self.groups:
            for name, form_field in group.fields.items():
                collected.setdefault(name, form_field)

        ordered = []
        for field_name in INLINE_EDITABLE_FIELDS:
            if field_name not in allowed:
                continue
            for form_field in collected.values():
                if getattr(form_field.field, "__name__", None) == field_name:
                    ordered.append(form_field)
                    break

        self.fields = field.Fields(*ordered)
        self.groups = ()


class InlineEditFormView(BrowserView):
    """Render the inline edit panel with standard Plone form widgets."""

    def _get_form(self):
        if getattr(self, "_form", None) is None:
            z2.switch_on(self, request_layer=IPloneFormLayer)
            form = InlineEditForm(aq_inner(self.context), self.request)
            form.portal_type = self.context.portal_type
            form.update()
            self._form = form
        return self._form

    @property
    def rendered_widgets(self):
        widgets = []
        for name, widget in self._get_form().widgets.items():
            field_name = getattr(widget.field, "__name__", name.rsplit(".", 1)[-1])
            renderer = getMultiAdapter(
                (widget, self.request), name="ploneform-render-widget"
            )
            widgets.append({
                "name": name,
                "field": field_name,
                "html": renderer(),
            })
        return widgets
