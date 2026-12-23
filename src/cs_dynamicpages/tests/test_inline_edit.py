from cs_dynamicpages.inline_edit import get_allowed_inline_fields
from cs_dynamicpages.inline_edit import get_inline_values
from cs_dynamicpages.inline_edit import get_related_image_uids
from cs_dynamicpages.inline_edit import get_row_type_fields
from cs_dynamicpages.inline_edit import get_schema_field_names
from cs_dynamicpages.inline_edit import normalize_registry_field_name
from cs_dynamicpages.testing import CS_DYNAMICPAGES_FUNCTIONAL_TESTING
from cs_dynamicpages.testing import CS_DYNAMICPAGES_INTEGRATION_TESTING
from plone import api
from plone.app.dexterity.behaviors.metadata import IBasic
from plone.app.testing import logout
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.textfield.value import RichTextValue
from plone.namedfile.file import NamedBlobImage
from plone.restapi.services.locking import is_locked
from plone.uuid.interfaces import IUUID
from types import SimpleNamespace
from unittest.mock import patch
from z3c.relationfield import RelationValue
from zope.component import getMultiAdapter
from zope.component import getUtility
from zope.intid.interfaces import IIntIds

import base64
import re
import unittest


PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQ"
    "DwAFgwJ/lK3P4QAAAABJRU5ErkJggg=="
)


class InlineEditHelpersIntegrationTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.folder = api.content.create(self.portal, "Folder", "inline-folder")
        self.dpf = api.content.create(
            self.folder, "DynamicPageFolder", "rows", title="Rows"
        )

    def _create_row(self, row_id, row_type):
        row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            row_id,
            title="Row title",
        )
        row.row_type = row_type
        return row

    def test_normalize_registry_field_name(self):
        self.assertEqual(normalize_registry_field_name("IBasic.title"), "title")
        self.assertEqual(
            normalize_registry_field_name("IRichTextBehavior-text"), "text"
        )
        self.assertEqual(
            normalize_registry_field_name("ILinkInfo.link_url"), "link_url"
        )
        self.assertEqual(normalize_registry_field_name("title"), "title")
        self.assertEqual(normalize_registry_field_name(""), "")
        self.assertEqual(normalize_registry_field_name(None), "")

    def test_get_row_type_fields_handles_empty_and_unknown_types(self):
        self.assertEqual(get_row_type_fields(None), [])
        self.assertEqual(get_row_type_fields(""), [])
        self.assertEqual(get_row_type_fields("cs_dynamicpages-unknown"), [])
        configured = get_row_type_fields("cs_dynamicpages-text-view")
        self.assertIn("IBasic.title", configured)
        self.assertIn("IRichTextBehavior-text", configured)

    def test_get_schema_field_names_skips_duplicate_schema_fields(self):
        with patch(
            "cs_dynamicpages.inline_edit.iterSchemata",
            return_value=[IBasic, IBasic],
        ):
            names = get_schema_field_names(object())
        self.assertEqual(names.count("title"), 1)
        self.assertEqual(names.count("description"), 1)

    METADATA_FIELDS = (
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

    def test_allowed_fields_for_text_row(self):
        row = self._create_row("text-row", "cs_dynamicpages-text-view")
        self.assertEqual(
            get_allowed_inline_fields(row),
            [
                "title",
                *self.METADATA_FIELDS,
                "width",
                "extra_class",
                "padding_top",
                "padding_bottom",
                "margin_top",
                "margin_bottom",
                "text",
            ],
        )

    def test_allowed_fields_for_featured_row(self):
        row = self._create_row("featured-row", "cs_dynamicpages-featured-view")
        self.assertEqual(
            get_allowed_inline_fields(row),
            [
                "title",
                "description",
                *self.METADATA_FIELDS,
                "link_text",
                "link_url",
                "related_image",
                "image_position",
                "width",
                "extra_class",
                "padding_top",
                "padding_bottom",
                "margin_top",
                "margin_bottom",
                "fetchpriority_image",
            ],
        )

    def test_allowed_fields_for_query_columns_row(self):
        row = self._create_row(
            "query-columns-row", "cs_dynamicpages-query-columns-view"
        )
        allowed = get_allowed_inline_fields(row)
        self.assertEqual(
            allowed,
            [
                "title",
                *self.METADATA_FIELDS,
                "columns",
                "width",
                "extra_class",
                "padding_top",
                "padding_bottom",
                "margin_top",
                "margin_bottom",
                "fetchpriority_image",
                "query",
                "sort_on",
                "limit",
            ],
        )
        self.assertNotIn("row_type", allowed)

    def test_allowed_fields_for_featured_item(self):
        row = self._create_row("features-row", "cs_dynamicpages-features-view")
        featured = api.content.create(
            row,
            "DynamicPageRowFeatured",
            "featured-item",
            title="Featured",
        )
        self.assertEqual(
            get_allowed_inline_fields(featured),
            [
                "title",
                "description",
                "exclude_from_nav",
                "id",
                "creators",
                "contributors",
                "rights",
                "effective",
                "expires",
                "subjects",
                "language",
                "link_text",
                "link_url",
                "related_image",
                "image_position",
                "text",
            ],
        )

    def test_allowed_fields_for_unknown_row_type(self):
        row = self._create_row("unknown-row", "cs_dynamicpages-not-configured")
        self.assertEqual(get_allowed_inline_fields(row), list(self.METADATA_FIELDS))

    def test_allowed_fields_for_non_row_content_is_empty(self):
        doc = api.content.create(self.portal, "Document", "plain-inline-doc")
        self.assertEqual(get_allowed_inline_fields(doc), [])

    def test_allowed_fields_respect_row_type_fields_registry(self):
        import copy

        record_name = "cs_dynamicpages.dynamic_pages_control_panel.row_type_fields"
        original = copy.deepcopy(api.portal.get_registry_record(record_name))
        updated = copy.deepcopy(original)
        for item in updated:
            if item["row_type"] == "cs_dynamicpages-text-view":
                item["each_row_type_fields"] = ["IBasic.title"]
        api.portal.set_registry_record(record_name, updated)
        self.addCleanup(api.portal.set_registry_record, record_name, original)

        row = self._create_row("config-row", "cs_dynamicpages-text-view")
        self.assertEqual(
            get_allowed_inline_fields(row), ["title", *self.METADATA_FIELDS]
        )
        view = api.content.get_view("inline-edit-form", row, self.portal.REQUEST)
        html = view()
        self.assertIn('data-inline-edit-field="title"', html)
        self.assertNotIn('data-inline-edit-field="text"', html)
        self.assertNotIn('data-inline-edit-field="extra_class"', html)
        self.assertIn("inline-edit-tabs", html)
        self.assertIn('data-inline-edit-group="settings"', html)
        self.assertNotIn('data-inline-edit-group="spacing"', html)

    def test_inline_values_use_raw_rich_text_and_related_image_uid(self):
        row = self._create_row("values-row", "cs_dynamicpages-featured-view")
        row.title = "My title"
        row.description = "My description"
        row.link_text = "Link text"
        row.link_url = "/target"
        row.image_position = "right"
        raw_html = "<p>Raw <strong>HTML</strong> &amp; more</p>"
        row.text = RichTextValue(
            raw=raw_html,
            mimeType="text/html",
            outputMimeType="text/x-html-safe",
        )
        image = api.content.create(
            self.portal, "Image", "inline-test-image", title="Inline image"
        )
        intids = getUtility(IIntIds)
        row.related_image = [RelationValue(intids.getId(image))]

        values = get_inline_values(row)
        self.assertEqual(values["title"], "My title")
        self.assertEqual(values["description"], "My description")
        self.assertEqual(values["link_text"], "Link text")
        self.assertEqual(values["link_url"], "/target")
        self.assertEqual(values["image_position"], "right")
        self.assertEqual(values["text"], raw_html)
        self.assertEqual(values["related_image"], IUUID(image))
        self.assertEqual(get_related_image_uids(row), [IUUID(image)])

    def test_related_image_uids_resolves_target_id_fallback(self):
        image = api.content.create(
            self.portal, "Image", "fallback-image", title="Fallback image"
        )
        intids = getUtility(IIntIds)
        obj = SimpleNamespace(
            related_image=[
                SimpleNamespace(target_id=intids.getId(image)),
                SimpleNamespace(target_id=None),
                SimpleNamespace(),
            ]
        )
        self.assertEqual(get_related_image_uids(obj), [IUUID(image)])

    def test_related_image_uids_handles_intid_errors_and_missing_uuid(self):
        class BrokenIntIds:
            def queryObject(self, target_id):
                raise RuntimeError("broken intids")

        obj = SimpleNamespace(
            related_image=[
                SimpleNamespace(target_id=42),
                SimpleNamespace(to_object=object()),
            ]
        )
        with patch(
            "cs_dynamicpages.inline_edit.getUtility",
            return_value=BrokenIntIds(),
        ):
            self.assertEqual(get_related_image_uids(obj), [])

    def test_inline_values_handles_missing_or_plain_text(self):
        self.assertEqual(get_inline_values(SimpleNamespace())["text"], "")
        plain = get_inline_values(SimpleNamespace(text="Plain text"))
        self.assertEqual(plain["text"], "Plain text")
        self.assertEqual(plain["image_position"], "left")
        self.assertEqual(plain["related_image"], "")

    def test_inline_edit_form_view_uses_standard_widgets_for_text_row(self):
        row = self._create_row("form-row", "cs_dynamicpages-text-view")
        row.text = RichTextValue(
            raw="<p>Initial raw</p>",
            mimeType="text/html",
            outputMimeType="text/x-html-safe",
        )
        view = api.content.get_view("inline-edit-form", row, self.portal.REQUEST)
        html = view()
        self.assertIn('data-inline-edit-panel="true"', html)
        self.assertIn('data-inline-edit-field="title"', html)
        self.assertIn('data-inline-edit-field="text"', html)
        self.assertIn('data-inline-edit-field="extra_class"', html)
        self.assertIn('data-inline-edit-field="width"', html)
        self.assertIn('data-inline-edit-field="padding_top"', html)
        self.assertNotIn('data-inline-edit-field="row_type"', html)
        self.assertNotIn('data-inline-edit-field="description"', html)
        self.assertNotIn('data-inline-edit-field="related_image"', html)
        self.assertIn("inline-edit-tabs", html)
        self.assertIn('data-inline-edit-group="default"', html)
        self.assertIn('data-inline-edit-group="settings"', html)
        self.assertIn('data-inline-edit-group="ownership"', html)
        self.assertIn('data-inline-edit-group="dates"', html)
        self.assertIn('data-inline-edit-group="categorization"', html)
        self.assertIn('data-inline-edit-group="spacing"', html)
        self.assertIn(">Spacing</button>", html)
        # Standard Dexterity edit-form widget markup (RichTextWidget)
        self.assertIn('name="form.widgets.IRichTextBehavior.text"', html)
        self.assertIn("pat-textareamimetypeselector", html)
        self.assertIn("&quot;pattern&quot;: &quot;tinymce&quot;", html)
        self.assertIn("&lt;p&gt;Initial raw&lt;/p&gt;", html)
        self.assertIn(row.absolute_url(), html)
        # Rendering the editor must not lock the item (no EditBegunEvent).
        self.assertFalse(is_locked(row, self.portal.REQUEST))

    def test_inline_edit_form_view_for_query_columns_row(self):
        row = self._create_row("form-query-row", "cs_dynamicpages-query-columns-view")
        view = api.content.get_view("inline-edit-form", row, self.portal.REQUEST)
        html = view()
        for field in (
            "title",
            "exclude_from_nav",
            "subjects",
            "columns",
            "extra_class",
            "query",
            "sort_on",
            "limit",
            "fetchpriority_image",
            "width",
            "padding_top",
        ):
            self.assertIn('data-inline-edit-field="' + field + '"', html)
        self.assertNotIn('data-inline-edit-field="row_type"', html)
        self.assertIn('data-inline-edit-value-type="querystring"', html)
        self.assertIn('data-inline-edit-value-type="int"', html)
        self.assertIn('data-inline-edit-value-type="bool"', html)
        self.assertIn("pat-querystring", html)
        self.assertIn('data-inline-edit-group="related_image"', html)
        self.assertIn('data-inline-edit-group="spacing"', html)

    def test_inline_edit_form_view_caches_form_and_flattens_widgets(self):
        row = self._create_row("cached-form-row", "cs_dynamicpages-text-view")
        view = api.content.get_view("inline-edit-form", row, self.portal.REQUEST)

        self.assertIs(view._get_form(), view._get_form())
        self.assertEqual(view._value_type("customViewFields", None), "orderedselect")

        widgets = view.rendered_widgets
        fields = [widget["field"] for widget in widgets]
        self.assertIn("title", fields)
        self.assertIn("text", fields)
        self.assertEqual(len(fields), len(set(fields)))

    def test_rendered_groups_skips_empty_default_and_empty_groups(self):
        row = self._create_row("empty-groups-row", "cs_dynamicpages-text-view")
        view = api.content.get_view("inline-edit-form", row, self.portal.REQUEST)

        class EmptyGroup:
            __name__ = "empty"
            label = "Empty"
            description = ""

            def __init__(self):
                self.widgets = {}

        class EmptyForm:
            default_fieldset_label = "Default"

            def __init__(self):
                self.widgets = {}
                self.groups = [EmptyGroup()]

        with patch.object(view, "_get_form", return_value=EmptyForm()):
            self.assertEqual(view.rendered_groups, [])
            self.assertEqual(view.rendered_widgets, [])

    def test_inline_edit_form_view_for_featured_uses_standard_widgets(self):
        row = self._create_row("form-features-row", "cs_dynamicpages-features-view")
        featured = api.content.create(
            row, "DynamicPageRowFeatured", "form-featured", title="Featured"
        )
        featured.link_url = "/some-link"
        featured.link_text = "Some link"
        view = api.content.get_view("inline-edit-form", featured, self.portal.REQUEST)
        html = view()
        for field in (
            "title",
            "description",
            "exclude_from_nav",
            "id",
            "creators",
            "contributors",
            "rights",
            "effective",
            "expires",
            "subjects",
            "language",
            "text",
            "link_text",
            "link_url",
            "related_image",
            "image_position",
        ):
            self.assertIn('data-inline-edit-field="' + field + '"', html)
        self.assertNotIn('data-inline-edit-field="row_type"', html)
        for group in (
            "default",
            "settings",
            "ownership",
            "dates",
            "categorization",
            "related_image",
        ):
            self.assertIn('data-inline-edit-group="' + group + '"', html)
        self.assertIn('data-inline-edit-value-type="list"', html)
        self.assertIn('data-inline-edit-value-type="datetime"', html)
        self.assertIn('data-inline-edit-value-type="bool"', html)
        # LinkWidget, ContentBrowserWidget and RichTextWidget markup
        self.assertIn('class="linkModal"', html)
        self.assertIn('name="form.widgets.ILinkInfo.link_url.external"', html)
        self.assertTrue("pat-contentbrowser" in html or "pat-relateditems" in html)
        self.assertIn("&quot;maximumSelectionSize&quot;: 1", html)
        self.assertIn("uploadAcceptedMimetypes", html)
        self.assertIn("pat-textareamimetypeselector", html)


class InlineEditViewFunctionalTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.folder = api.content.create(self.portal, "Folder", "inline-view-folder")
        self.dpf = api.content.create(
            self.folder, "DynamicPageFolder", "rows", title="Rows"
        )
        self.row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "view-row",
            title="View row",
        )
        self.row.row_type = "cs_dynamicpages-features-view"
        self.featured = api.content.create(
            self.row,
            "DynamicPageRowFeatured",
            "view-featured",
            title="View featured",
        )
        self.featured.link_url = ""
        self.featured.link_text = ""
        self.featured.image_position = "left"

    def test_dynamic_view_renders_inline_edit_hooks(self):
        view = getMultiAdapter((self.folder, self.request), name="dynamic-view")
        html = view()
        self.assertIn('data-inline-edit-trigger="row"', html)
        self.assertIn('data-inline-edit-trigger="featured"', html)
        self.assertIn('id="inlineEditOffcanvas"', html)
        self.assertIn('id="inlineEditUnsavedModal"', html)
        self.assertIn("data-inline-edit-resize-handle", html)
        self.assertIn('data-inline-edit-id="view-row"', html)
        self.assertIn('data-inline-edit-id="view-featured"', html)
        self.assertIn('data-inline-edit-url="', html)
        self.assertIn('data-inline-featured-id="view-featured"', html)
        self.assertIn('data-inline-preview-item="view-featured"', html)
        self.assertIn('data-inline-preview-field="title"', html)
        self.assertIn("data-csrf-token", html)
        self.assertIn('id="inlineEditToggle"', html)
        self.assertIn(">Inline edit</label>", html)

    def test_dynamic_view_renders_single_edit_button_per_item(self):
        view = getMultiAdapter((self.folder, self.request), name="dynamic-view")
        html = view()
        anchors = re.findall(r"<a\b[^>]*>", html)

        row_triggers = [
            tag for tag in anchors if 'data-inline-edit-id="view-row"' in tag
        ]
        self.assertEqual(len(row_triggers), 1)
        self.assertIn(f'href="{self.row.absolute_url()}/edit"', row_triggers[0])
        self.assertIn('data-inline-edit-trigger="row"', row_triggers[0])

        featured_triggers = [
            tag for tag in anchors if 'data-inline-edit-id="view-featured"' in tag
        ]
        self.assertEqual(len(featured_triggers), 1)
        self.assertIn(
            f'href="{self.featured.absolute_url()}/edit"',
            featured_triggers[0],
        )
        self.assertIn('data-inline-edit-trigger="featured"', featured_triggers[0])
        self.assertNotIn("Edit in place</a>", html)

    def test_dynamic_view_hides_inline_edit_hooks_for_anonymous_user(self):
        logout()
        view = getMultiAdapter((self.folder, self.request), name="dynamic-view")
        html = view()
        self.assertNotIn('data-inline-edit-trigger="row"', html)
        self.assertNotIn('id="inlineEditOffcanvas"', html)
        self.assertNotIn('id="inlineEditToggle"', html)

    def test_featured_overlay_with_image_is_visible(self):
        image = api.content.create(
            self.portal, "Image", "overlay-image", title="Overlay image"
        )
        image.image = NamedBlobImage(
            data=PNG_1X1, filename="pixel.png", contentType="image/png"
        )
        intids = getUtility(IIntIds)
        row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "overlay-row",
            title="Overlay row",
        )
        row.row_type = "cs_dynamicpages-featured-overlay-view"
        row.link_url = ""
        row.link_text = ""
        row.image_position = "left"
        row.related_image = [RelationValue(intids.getId(image))]

        view = getMultiAdapter((self.folder, self.request), name="dynamic-view")
        html = view()
        self.assertNotIn("ratio ratio-21x9 bg-dark d-none", html)
        self.assertIn('class="ratio ratio-21x9 bg-dark"', html)

    def test_dynamic_view_renders_featured_hooks_in_slider_and_accordion(self):
        for row_type, row_id, featured_id in [
            ("cs_dynamicpages-slider-view", "slider-row", "slider-featured"),
            (
                "cs_dynamicpages-accordion-view",
                "accordion-row",
                "accordion-featured",
            ),
        ]:
            row = api.content.create(
                self.dpf,
                "DynamicPageRow",
                row_id,
                title=row_id,
            )
            row.row_type = row_type
            featured = api.content.create(
                row,
                "DynamicPageRowFeatured",
                featured_id,
                title=featured_id,
            )
            featured.link_url = ""
            featured.link_text = ""
            featured.image_position = "left"
        view = getMultiAdapter((self.folder, self.request), name="dynamic-view")
        html = view()
        self.assertIn('data-inline-featured-id="slider-featured"', html)
        self.assertIn('data-inline-featured-id="accordion-featured"', html)
        self.assertIn('data-inline-preview-item="slider-featured"', html)
        self.assertIn('data-inline-preview-item="accordion-featured"', html)
