"""Browser views for in-place editing of rows and featured items.

The offcanvas editor renders the same z3c.form widgets used by the standard
Plone edit form (TinyMCE for rich text, LinkFieldWidget for links,
ContentBrowserWidget for related images, etc.), restricted to the
inline-editable fields allowed for the current row/featured item and grouped
in the same tabs/fieldsets as the standard edit form.
"""

from Acquisition import aq_inner
from cs_dynamicpages.inline_edit import get_allowed_inline_fields
from plone.app.z3cform.interfaces import IPloneFormLayer
from plone.dexterity.browser.edit import DefaultEditForm
from plone.z3cform import z2
from Products.Five.browser import BrowserView
from z3c.form import field
from zope.component import getMultiAdapter
from zope.i18n import translate
from zope.schema.interfaces import IBool
from zope.schema.interfaces import ICollection
from zope.schema.interfaces import IDatetime
from zope.schema.interfaces import IInt


class InlineEditForm(DefaultEditForm):
    """Standard Dexterity edit form restricted to inline-editable fields."""

    def update(self):
        self.portal_type = self.context.portal_type
        # Skip DefaultEditForm.update(): it notifies EditBegunEvent, which
        # locks the item. Opening the inline editor must not lock it; the
        # actual PATCH still respects existing locks.
        super(DefaultEditForm, self).update()

    def _filter_fields(self, fields, allowed):
        kept = []
        for key, form_field in fields.items():
            field_name = getattr(form_field.field, "__name__", key.rsplit(".", 1)[-1])
            if field_name in allowed:
                kept.append(form_field)
        return field.Fields(*kept)

    def updateFields(self):
        super().updateFields()
        allowed = set(get_allowed_inline_fields(self.context))

        self.fields = self._filter_fields(self.fields, allowed)

        groups = []
        for group in self.groups:
            filtered_fields = self._filter_fields(group.fields, allowed)
            if list(filtered_fields.keys()):
                group.fields = filtered_fields
                groups.append(group)
        self.groups = groups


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

    def _translate_label(self, label, fallback=""):
        if not label:
            return fallback
        return translate(label, context=self.request) or fallback

    def _value_type(self, field_name, widget):
        """Return a coarse value type used by the inline editor JS."""
        if field_name == "text":
            return "richtext"
        if field_name == "link_url":
            return "link"
        if field_name == "related_image":
            return "relation"
        if field_name == "query":
            return "querystring"
        if field_name == "customViewFields":
            return "orderedselect"
        schema_field = widget.field
        if IBool.providedBy(schema_field):
            return "bool"
        if IInt.providedBy(schema_field):
            return "int"
        if IDatetime.providedBy(schema_field):
            return "datetime"
        if ICollection.providedBy(schema_field):
            return "list"
        return "text"

    def _render_widgets(self, widgets):
        rendered = []
        for name, widget in widgets.items():
            field_name = getattr(widget.field, "__name__", name.rsplit(".", 1)[-1])
            renderer = getMultiAdapter(
                (widget, self.request), name="ploneform-render-widget"
            )
            rendered.append({
                "name": name,
                "field": field_name,
                "value_type": self._value_type(field_name, widget),
                "html": renderer(),
            })
        return rendered

    @property
    def rendered_groups(self):
        form = self._get_form()
        groups = []

        default_widgets = self._render_widgets(form.widgets)
        if default_widgets:
            groups.append({
                "name": "default",
                "label": self._translate_label(form.default_fieldset_label, "Default"),
                "description": "",
                "widgets": default_widgets,
            })

        for group in form.groups:
            widgets = self._render_widgets(group.widgets)
            if not widgets:
                continue
            groups.append({
                "name": getattr(group, "__name__", "") or "group",
                "label": self._translate_label(
                    group.label, getattr(group, "__name__", "")
                ),
                "description": self._translate_label(
                    getattr(group, "description", ""), ""
                ),
                "widgets": widgets,
            })
        return groups

    @property
    def rendered_widgets(self):
        widgets = []
        for group in self.rendered_groups:
            widgets.extend(group["widgets"])
        return widgets
