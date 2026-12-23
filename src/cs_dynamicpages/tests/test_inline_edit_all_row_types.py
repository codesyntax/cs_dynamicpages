from cs_dynamicpages.content.dynamic_page_row import IDynamicPageRow
from cs_dynamicpages.inline_edit import get_allowed_inline_fields
from cs_dynamicpages.testing import CS_DYNAMICPAGES_FUNCTIONAL_TESTING
from cs_dynamicpages.testing import CS_DYNAMICPAGES_INTEGRATION_TESTING
from plone import api
from plone.app.dexterity.behaviors.exclfromnav import IExcludeFromNavigation
from plone.app.dexterity.behaviors.metadata import ICategorization
from plone.app.testing import setRoles
from plone.app.testing import SITE_OWNER_NAME
from plone.app.testing import SITE_OWNER_PASSWORD
from plone.app.testing import TEST_USER_ID
from plone.app.textfield.value import RichTextValue
from plone.autoform.interfaces import IFormFieldProvider
from plone.behavior.interfaces import IBehavior
from plone.behavior.registration import BehaviorRegistration
from plone.dexterity.schema import SCHEMA_CACHE
from plone.dexterity.utils import iterSchemata
from plone.restapi.services.locking import is_locked
from plone.restapi.testing import RelativeSession
from plone.supermodel import model
from Products.Five.browser import BrowserView
from zope import schema
from zope.component import getGlobalSiteManager
from zope.component import getMultiAdapter
from zope.interface import Interface
from zope.interface import provider
from zope.publisher.interfaces.browser import IBrowserRequest
from zope.schema import getFields

import copy
import re
import transaction
import unittest


REGISTRY_RECORD = "cs_dynamicpages.dynamic_pages_control_panel.row_type_fields"

EXPECTED_DEFAULT_ROW_TYPES = {
    "cs_dynamicpages-accordion-view",
    "cs_dynamicpages-featured-overlay-view",
    "cs_dynamicpages-featured-view",
    "cs_dynamicpages-features-view",
    "cs_dynamicpages-horizontal-rule-view",
    "cs_dynamicpages-query-columns-view",
    "cs_dynamicpages-slider-view",
    "cs_dynamicpages-spacer-view",
    "cs_dynamicpages-text-view",
    "cs_dynamicpages-title-description-view",
}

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

FIELD_WIDGET_NAMES = {
    "title": "form.widgets.IBasic.title",
    "description": "form.widgets.IBasic.description",
    "exclude_from_nav": "form.widgets.IExcludeFromNavigation.exclude_from_nav:list",
    "id": "form.widgets.IShortName.id",
    "creators": "form.widgets.IOwnership.creators",
    "contributors": "form.widgets.IOwnership.contributors",
    "rights": "form.widgets.IOwnership.rights",
    "effective": "form.widgets.IPublication.effective",
    "expires": "form.widgets.IPublication.expires",
    "subjects": "form.widgets.ICategorization.subjects",
    "language": "form.widgets.ICategorization.language",
    "link_text": "form.widgets.ILinkInfo.link_text",
    "link_url": "form.widgets.ILinkInfo.link_url.external",
    "related_image": "form.widgets.IRelatedImage.related_image",
    "image_position": "form.widgets.IRelatedImage.image_position:list",
    "columns": "form.widgets.IRowColumns.columns:list",
    "width": "form.widgets.IRowWidth.width:list",
    "extra_class": "form.widgets.IExtraClass.extra_class",
    "padding_top": "form.widgets.IRowVerticalSpacing.padding_top:list",
    "padding_bottom": "form.widgets.IRowVerticalSpacing.padding_bottom:list",
    "margin_top": "form.widgets.IRowVerticalSpacing.margin_top:list",
    "margin_bottom": "form.widgets.IRowVerticalSpacing.margin_bottom:list",
    "fetchpriority_image": "form.widgets.IFetchPriorityImage.fetchpriority_image:list",
    "query": "form.widgets.ICollection.query",
    "sort_on": "form.widgets.ICollection.sort_on",
    "sort_reversed": "form.widgets.ICollection.sort_reversed:list",
    "limit": "form.widgets.ICollection.limit",
    "item_count": "form.widgets.ICollection.item_count",
    "customViewFields": "form.widgets.ICollection.customViewFields.to",
    "text": "form.widgets.IRichTextBehavior.text",
}

FIELD_VALUE_TYPES = {
    "title": "text",
    "description": "text",
    "exclude_from_nav": "bool",
    "id": "text",
    "creators": "list",
    "contributors": "list",
    "rights": "text",
    "effective": "datetime",
    "expires": "datetime",
    "subjects": "list",
    "language": "text",
    "link_text": "text",
    "link_url": "link",
    "related_image": "relation",
    "image_position": "text",
    "columns": "text",
    "width": "text",
    "extra_class": "text",
    "padding_top": "text",
    "padding_bottom": "text",
    "margin_top": "text",
    "margin_bottom": "text",
    "fetchpriority_image": "bool",
    "query": "querystring",
    "sort_on": "text",
    "sort_reversed": "bool",
    "limit": "int",
    "item_count": "int",
    "customViewFields": "orderedselect",
    "text": "richtext",
}

FIELD_GROUP = {
    "exclude_from_nav": "settings",
    "id": "settings",
    "creators": "ownership",
    "contributors": "ownership",
    "rights": "ownership",
    "effective": "dates",
    "expires": "dates",
    "subjects": "categorization",
    "language": "categorization",
    "related_image": "related_image",
    "image_position": "related_image",
    "fetchpriority_image": "related_image",
    "columns": "spacing",
    "width": "spacing",
    "padding_top": "spacing",
    "padding_bottom": "spacing",
    "margin_top": "spacing",
    "margin_bottom": "spacing",
}

GROUP_LABELS = {
    "default": "Default",
    "settings": "Settings",
    "ownership": "Ownership",
    "dates": "Dates",
    "categorization": "Categorization",
    "related_image": "Related Image",
    "spacing": "Spacing",
}

EXPECTED_ROW_PREVIEW = {
    "cs_dynamicpages-title-description-view": [
        "title",
        "description",
    ],
    "cs_dynamicpages-featured-view": [
        "image",
        "image_position",
        "title",
        "description",
        "text",
        "link",
    ],
    "cs_dynamicpages-featured-overlay-view": [
        "image",
        "title",
        "description",
        "link",
    ],
    "cs_dynamicpages-horizontal-rule-view": [],
    "cs_dynamicpages-spacer-view": [],
    "cs_dynamicpages-query-columns-view": [
        "title",
        "link",
    ],
    "cs_dynamicpages-text-view": [
        "text",
    ],
}

FEATURED_ROW_TYPES = {
    "cs_dynamicpages-accordion-view",
    "cs_dynamicpages-features-view",
    "cs_dynamicpages-slider-view",
}

EXPECTED_FEATURED_PREVIEW = {
    "cs_dynamicpages-accordion-view": [
        "title",
        "text",
    ],
    "cs_dynamicpages-features-view": [
        "image",
        "title",
        "description",
        "text",
    ],
    "cs_dynamicpages-slider-view": [
        "image",
        "title",
        "description",
        "link",
    ],
}


@provider(IFormFieldProvider)
class ICustomPromoBehavior(model.Schema):
    promo_text = schema.TextLine(
        title="Promo text",
        required=False,
    )

    model.fieldset(
        "promo",
        label="Promo",
        fields=[
            "promo_text",
        ],
    )


class CustomPromoRowView(BrowserView):
    """Custom row view used to test new row types and behaviors."""

    def __call__(self):
        promo_text = getattr(self.context, "promo_text", "") or ""
        return (
            '<div class="custom-promo-view">'
            '<h2 data-inline-preview-field="title" '
            f'data-inline-preview-item="{self.context.getId()}">{self.context.Title()}</h2>'
            '<p data-inline-preview-field="promo_text" '
            f'data-inline-preview-item="{self.context.getId()}">{promo_text}</p>'
            "</div>"
        )


def _schema_field_names(obj):
    names = []
    for schema_iface in iterSchemata(obj):
        for name in getFields(schema_iface):
            if name not in names:
                names.append(name)
    return names


def _normalize_field_name(field_name):
    return field_name.replace("-", ".").rsplit(".", 1)[-1]


def _configured_field_names(config):
    configured = {
        _normalize_field_name(name) for name in config["each_row_type_fields"]
    }
    return configured


def _expected_allowed_fields(row, config):
    configured = _configured_field_names(config)
    expected = []
    for name in _schema_field_names(row):
        if name == "row_type":
            continue
        if name in configured or name in METADATA_FIELDS:
            expected.append(name)
    return expected


def _preview_hook_present(html, field, item_id):
    pattern = re.compile(
        rf'<[^>]*data-inline-preview-field="{re.escape(field)}"[^>]*'
        rf'data-inline-preview-item="{re.escape(item_id)}"'
        rf'|<[^>]*data-inline-preview-item="{re.escape(item_id)}"[^>]*'
        rf'data-inline-preview-field="{re.escape(field)}"'
    )
    return bool(pattern.search(html))


def _preview_hook_tag(html, field, item_id):
    field_attr = f'data-inline-preview-field="{field}"'
    item_attr = f'data-inline-preview-item="{item_id}"'
    for tag in re.findall(r"<[^>]+>", html):
        if field_attr in tag and item_attr in tag:
            return tag
    return None


class AllDefaultRowTypesFormIntegrationTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.folder = api.content.create(
            self.portal,
            "Folder",
            "all-row-types-folder",
            title="All row types",
        )
        self.dpf = api.content.create(
            self.folder,
            "DynamicPageFolder",
            "rows",
            title="Rows",
        )
        self.configs = copy.deepcopy(api.portal.get_registry_record(REGISTRY_RECORD))
        self.configs_by_type = {item["row_type"]: item for item in self.configs}

    def _create_row(self, row_type):
        row_id = "row-" + row_type.replace("cs_dynamicpages-", "")
        row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            row_id,
            title="Title " + row_id,
        )
        row.row_type = row_type
        return row

    def test_registry_covers_all_default_row_types(self):
        self.assertEqual(set(self.configs_by_type), EXPECTED_DEFAULT_ROW_TYPES)

    def _assert_rendered_fields(self, html, allowed, schema_names):
        for field_name in allowed:
            self.assertEqual(
                html.count('data-inline-edit-field="' + field_name + '"'),
                1,
                msg=f"{field_name} should be rendered exactly once",
            )
            self.assertIn(
                'name="' + FIELD_WIDGET_NAMES[field_name] + '"',
                html,
                msg=f"missing standard widget for {field_name}",
            )
            value_type_pattern = re.compile(
                r'data-inline-edit-field="'
                + re.escape(field_name)
                + r'"[^>]*data-inline-edit-value-type="([^"]+)"',
                re.S,
            )
            match = value_type_pattern.search(html)
            self.assertIsNotNone(match, msg=f"missing value type for {field_name}")
            self.assertEqual(
                match.group(1),
                FIELD_VALUE_TYPES[field_name],
                msg=f"unexpected value type for {field_name}",
            )

        for field_name in schema_names:
            if field_name in allowed:
                continue
            self.assertNotIn(
                'data-inline-edit-field="' + field_name + '"',
                html,
                msg=f"{field_name} should not be rendered",
            )

    def _assert_rendered_groups(self, html, allowed):
        expected_groups = {
            "default",
            "settings",
            "ownership",
            "dates",
            "categorization",
        }
        for field_name in allowed:
            group_name = FIELD_GROUP.get(field_name)
            if group_name:
                expected_groups.add(group_name)
        for group_name in expected_groups:
            self.assertEqual(
                html.count('data-inline-edit-group="' + group_name + '"'),
                2,
                msg=f"expected tab/panel for group {group_name}",
            )
            self.assertIn(">" + GROUP_LABELS[group_name] + "</button>", html)
        for group_name in set(GROUP_LABELS) - expected_groups:
            self.assertNotIn('data-inline-edit-group="' + group_name + '"', html)

    def _assert_special_widgets(self, html, allowed):
        if "text" in allowed:
            self.assertIn("pat-textareamimetypeselector", html)
            self.assertIn("&quot;pattern&quot;: &quot;tinymce&quot;", html)
        if "link_url" in allowed:
            self.assertIn('class="linkModal"', html)
        if "related_image" in allowed:
            # Plone 6.1+ renders ContentBrowser; Plone 6.0 renders the
            # equivalent RelatedItems pattern.
            self.assertTrue("pat-contentbrowser" in html or "pat-relateditems" in html)
        if "query" in allowed:
            self.assertIn("pat-querystring", html)

    def test_all_default_row_types_render_all_allowed_fields_in_tabs(self):
        for config in self.configs:
            row_type = config["row_type"]
            with self.subTest(row_type=row_type):
                row = self._create_row(row_type)
                allowed = get_allowed_inline_fields(row)

                self.assertEqual(allowed, _expected_allowed_fields(row, config))
                self.assertNotIn("row_type", allowed)
                for metadata_field in METADATA_FIELDS:
                    self.assertIn(metadata_field, allowed)

                view = api.content.get_view(
                    "inline-edit-form", row, self.portal.REQUEST
                )
                html = view()

                self.assertIn('data-inline-edit-panel="true"', html)
                self.assertIn("inline-edit-tabs", html)
                self.assertEqual(
                    html.count('data-inline-edit-field="'),
                    len(allowed),
                )
                self.assertEqual(
                    html.count('data-inline-edit-value-type="'),
                    len(allowed),
                )
                self._assert_rendered_fields(html, allowed, _schema_field_names(row))
                self._assert_rendered_groups(html, allowed)
                self._assert_special_widgets(html, allowed)
                self.assertFalse(is_locked(row, self.portal.REQUEST))


class AllDefaultRowTypesViewFunctionalTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.folder = api.content.create(
            self.portal,
            "Folder",
            "all-row-types-view-folder",
            title="All row types view",
        )
        self.dpf = api.content.create(
            self.folder,
            "DynamicPageFolder",
            "rows",
            title="Rows",
        )
        self.rows = {}
        self.featured = {}
        configs = copy.deepcopy(api.portal.get_registry_record(REGISTRY_RECORD))
        self.configs_by_type = {item["row_type"]: item for item in configs}
        api.content.create(
            self.folder,
            "Document",
            "query-result-doc",
            title="Query result document",
        )
        for row_type in sorted(EXPECTED_DEFAULT_ROW_TYPES):
            row_id = "view-" + row_type.replace("cs_dynamicpages-", "")
            row = api.content.create(
                self.dpf,
                "DynamicPageRow",
                row_id,
                title="Title " + row_id,
            )
            row.row_type = row_type
            row.extra_class = "custom-row-class"
            row.padding_top = "pt-2"
            row.padding_bottom = "pb-2"
            row.margin_top = "mt-2"
            row.margin_bottom = "mb-2"
            row.link_text = "Read more"
            row.link_url = "/target-link"
            row.description = "Description " + row_id
            row.text = RichTextValue(
                "<p>Rich text " + row_id + "</p>",
                "text/html",
                "text/x-html-safe",
            )
            allowed = set(get_allowed_inline_fields(row))
            if "width" in allowed:
                row.width = "col-md-8 offset-md-2"
            if "columns" in allowed:
                row.columns = "col-md-6"
            if "query" in allowed:
                row.query = [
                    {
                        "i": "portal_type",
                        "o": "plone.app.querystring.operation.selection.any",
                        "v": ["Document"],
                    }
                ]
            self.rows[row_type] = row
            if row_type in FEATURED_ROW_TYPES:
                featured = api.content.create(
                    row,
                    "DynamicPageRowFeatured",
                    "featured-" + row_type.replace("cs_dynamicpages-", ""),
                    title="Featured " + row_type,
                )
                featured.description = "Featured description"
                featured.link_text = "Featured link"
                featured.link_url = "/featured-link"
                featured.image_position = "left"
                featured.text = RichTextValue(
                    "<p>Featured rich text</p>",
                    "text/html",
                    "text/x-html-safe",
                )
                self.featured[row_type] = featured

    def test_dynamic_view_renders_inline_edit_hooks_and_layout_for_all_types(self):
        view = getMultiAdapter((self.folder, self.request), name="dynamic-view")
        html = view()
        self.assertNotIn("ERROR RENDERING THE SELECTED ROW TYPE", html)

        for row_type, row in self.rows.items():
            with self.subTest(row_type=row_type):
                row_id = row.getId()
                self.assertIn('data-inline-edit-trigger="row"', html)
                self.assertIn('data-inline-edit-id="' + row_id + '"', html)
                self.assertIn('data-inline-edit-url="' + row.absolute_url() + '"', html)
                self.assertIn('data-elementid="' + row_id + '"', html)

                section_match = re.search(
                    r'<section class="([^"]*)"[^>]*id="' + re.escape(row_id) + r'"',
                    html,
                )
                self.assertIsNotNone(section_match)
                section_classes = section_match.group(1).split()
                self.assertIn("dynamic-row", section_classes)
                self.assertIn("custom-row-class", section_classes)
                for spacing_class in ("pt-2", "pb-2", "mt-2", "mb-2"):
                    self.assertIn(spacing_class, section_classes)

                config = self.configs_by_type[row_type]
                allowed = set(_expected_allowed_fields(row, config))
                if "width" in allowed:
                    section_start = section_match.start()
                    section_end = html.find("</section>", section_start)
                    section_html = html[section_start:section_end]
                    width_match = re.search(
                        r'<div class="content row g-0">\s*'
                        r'<div class="([^"]+)"',
                        section_html,
                    )
                    self.assertIsNotNone(width_match)
                    self.assertEqual(
                        width_match.group(1),
                        "col-md-8 offset-md-2",
                    )

                if row_type in FEATURED_ROW_TYPES:
                    featured_id = self.featured[row_type].getId()
                    self.assertIn(
                        'data-inline-featured-id="' + featured_id + '"',
                        html,
                    )
                    preview_fields = EXPECTED_FEATURED_PREVIEW[row_type]
                    preview_item = featured_id
                else:
                    preview_fields = EXPECTED_ROW_PREVIEW[row_type]
                    preview_item = row_id
                for field_name in preview_fields:
                    self.assertTrue(
                        _preview_hook_present(html, field_name, preview_item),
                        msg=(
                            f"missing preview hook {field_name} for "
                            f"{row_type} ({preview_item})"
                        ),
                    )

    def test_link_preview_hook_exists_hidden_when_no_link_is_set(self):
        featured_view_row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "nolink-featured-view",
            title="No link featured view",
        )
        featured_view_row.row_type = "cs_dynamicpages-featured-view"

        overlay_row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "nolink-overlay-view",
            title="No link overlay view",
        )
        overlay_row.row_type = "cs_dynamicpages-featured-overlay-view"

        slider_row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "nolink-slider-view",
            title="No link slider view",
        )
        slider_row.row_type = "cs_dynamicpages-slider-view"
        slider_featured = api.content.create(
            slider_row,
            "DynamicPageRowFeatured",
            "nolink-slider-featured",
            title="No link slider featured",
        )

        query_row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "nolink-query-view",
            title="No link query view",
        )
        query_row.row_type = "cs_dynamicpages-query-columns-view"
        query_row.query = []

        view = getMultiAdapter((self.folder, self.request), name="dynamic-view")
        html = view()

        for item_id in (
            featured_view_row.getId(),
            overlay_row.getId(),
            slider_featured.getId(),
            query_row.getId(),
        ):
            with self.subTest(item_id=item_id):
                tag = _preview_hook_tag(html, "link", item_id)
                self.assertIsNotNone(tag)
                self.assertIn("d-none", tag)

        container_pattern = re.compile(
            r'<div[^>]*data-inline-preview-link-container="'
            + re.escape(query_row.getId())
            + r'"[^>]*>'
        )
        container_match = container_pattern.search(html)
        self.assertIsNotNone(container_match)
        self.assertIn("d-none", container_match.group(0))


class AllDefaultRowTypesRestFunctionalTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.folder = api.content.create(
            self.portal,
            "Folder",
            "all-row-types-rest-folder",
            title="All row types REST",
        )
        self.dpf = api.content.create(
            self.folder,
            "DynamicPageFolder",
            "rows",
            title="Rows",
        )
        configs = copy.deepcopy(api.portal.get_registry_record(REGISTRY_RECORD))
        self.rows = {}
        for config in configs:
            row_type = config["row_type"]
            row_id = "rest-" + row_type.replace("cs_dynamicpages-", "")
            row = api.content.create(
                self.dpf,
                "DynamicPageRow",
                row_id,
                title="Initial " + row_id,
            )
            row.row_type = row_type
            row.description = "Original description"
            row.link_text = ""
            row.link_url = ""
            row.image_position = "left"
            row.text = RichTextValue(
                "<p>Original text</p>",
                "text/html",
                "text/x-html-safe",
            )
            self.rows[row_type] = row
        transaction.commit()

        self.api_session = RelativeSession(self.portal.absolute_url(), test=self)
        self.api_session.headers.update({"Accept": "application/json"})
        login_response = self.api_session.post(
            "/@login",
            json={"login": SITE_OWNER_NAME, "password": SITE_OWNER_PASSWORD},
        )
        self.assertEqual(login_response.status_code, 200)
        self.api_session.headers.update({
            "Authorization": "Bearer " + login_response.json()["token"]
        })

    def _fresh_row(self, row_id):
        transaction.begin()
        return self.portal.restrictedTraverse(
            "all-row-types-rest-folder/rows/" + row_id
        )

    def _payload_for_row(self, row, row_type):
        allowed = set(get_allowed_inline_fields(row))
        payload = {
            "title": "Updated " + row_type,
            "exclude_from_nav": True,
            "subjects": ["updated-tag"],
        }
        values = {
            "description": "Updated description",
            "text": "<p>Updated rich text</p>",
            "link_text": "Updated link",
            "link_url": "/updated-link",
            "image_position": "right",
            "columns": "col-md-4",
            "width": "col-md-8 offset-md-2",
            "extra_class": "updated-class",
            "padding_top": "pt-3",
            "padding_bottom": "pb-4",
            "margin_top": "mt-3",
            "margin_bottom": "mb-4",
            "fetchpriority_image": True,
            "query": [
                {
                    "i": "portal_type",
                    "o": "plone.app.querystring.operation.selection.any",
                    "v": ["Document"],
                }
            ],
            "sort_on": "created",
            "limit": 15,
        }
        for field_name, value in values.items():
            if field_name in allowed:
                payload[field_name] = value
        return payload

    def _assert_saved_values(self, fresh, payload):
        getters = {
            "title": lambda obj: obj.title,
            "description": lambda obj: obj.description,
            "text": lambda obj: obj.text.raw,
            "link_text": lambda obj: obj.link_text,
            "link_url": lambda obj: obj.link_url,
            "image_position": lambda obj: obj.image_position,
            "columns": lambda obj: obj.columns,
            "width": lambda obj: obj.width,
            "extra_class": lambda obj: obj.extra_class,
            "padding_top": lambda obj: obj.padding_top,
            "padding_bottom": lambda obj: obj.padding_bottom,
            "margin_top": lambda obj: obj.margin_top,
            "margin_bottom": lambda obj: obj.margin_bottom,
            "fetchpriority_image": lambda obj: obj.fetchpriority_image,
            "query": lambda obj: obj.query,
            "sort_on": lambda obj: obj.sort_on,
            "limit": lambda obj: obj.limit,
            "exclude_from_nav": lambda obj: (
                IExcludeFromNavigation(obj).exclude_from_nav
            ),
            "subjects": lambda obj: list(ICategorization(obj).subjects),
        }
        for field_name, expected in payload.items():
            self.assertEqual(
                getters[field_name](fresh),
                expected,
                msg=f"unexpected saved value for {field_name}",
            )

    def test_all_default_row_types_patch_allowed_fields(self):
        for row_type, row in self.rows.items():
            with self.subTest(row_type=row_type):
                payload = self._payload_for_row(row, row_type)
                response = self.api_session.patch(row.absolute_url(), json=payload)
                self.assertEqual(
                    response.status_code,
                    204,
                    msg=response.text,
                )
                self._assert_saved_values(self._fresh_row(row.getId()), payload)

    def test_row_type_is_rejected_for_all_default_row_types(self):
        for row_type, row in self.rows.items():
            with self.subTest(row_type=row_type):
                response = self.api_session.patch(
                    row.absolute_url(),
                    json={"row_type": "cs_dynamicpages-text-view"},
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("row_type", response.json()["error"]["message"])

    def test_disallowed_schema_fields_are_rejected_for_all_default_row_types(
        self,
    ):
        for row_type, row in self.rows.items():
            with self.subTest(row_type=row_type):
                allowed = set(get_allowed_inline_fields(row))
                forbidden = next(
                    name
                    for name in _schema_field_names(row)
                    if name not in allowed
                    and name not in METADATA_FIELDS
                    and name != "row_type"
                )
                response = self.api_session.patch(
                    row.absolute_url(),
                    json={forbidden: "not allowed"},
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn(forbidden, response.json()["error"]["message"])


class CustomRowTypeAndBehaviorFunctionalTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_FUNCTIONAL_TESTING

    ROW_TYPE = "cs_dynamicpages-custom-promo-view"
    BEHAVIOR_NAME = "cs_dynamicpages.tests.custom_promo_behavior"

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])

        self.behavior_registration = BehaviorRegistration(
            title="Custom promo",
            description="Custom behavior for inline editor tests",
            interface=ICustomPromoBehavior,
            marker=ICustomPromoBehavior,
            factory=None,
            name=self.BEHAVIOR_NAME,
        )
        self.gsm = getGlobalSiteManager()
        self.gsm.registerUtility(
            self.behavior_registration,
            IBehavior,
            name=self.BEHAVIOR_NAME,
        )
        self.addCleanup(
            self.gsm.unregisterUtility,
            self.behavior_registration,
            IBehavior,
            name=self.BEHAVIOR_NAME,
        )

        self.site_manager = self.portal.getSiteManager()
        self.site_manager.registerAdapter(
            CustomPromoRowView,
            (IDynamicPageRow, IBrowserRequest),
            Interface,
            name=self.ROW_TYPE,
        )
        self.addCleanup(
            self.site_manager.unregisterAdapter,
            CustomPromoRowView,
            (IDynamicPageRow, IBrowserRequest),
            Interface,
            name=self.ROW_TYPE,
        )

        self.original_behaviors = {}
        for portal_type in ("DynamicPageRow", "DynamicPageRowFeatured"):
            fti = self.portal.portal_types.getTypeInfo(portal_type)
            original = tuple(fti.behaviors)
            self.original_behaviors[portal_type] = original
            fti.behaviors = (*original, self.BEHAVIOR_NAME)
        self.addCleanup(self._restore_behaviors)
        SCHEMA_CACHE.clear()
        self.addCleanup(SCHEMA_CACHE.clear)

        self.original_registry = copy.deepcopy(
            api.portal.get_registry_record(REGISTRY_RECORD)
        )
        record = copy.deepcopy(self.original_registry)
        for item in record:
            if item["row_type"] == "cs_dynamicpages-text-view":
                fields = list(item["each_row_type_fields"])
                fields.append("ICustomPromoBehavior.promo_text")
                item["each_row_type_fields"] = fields
        record.append({
            "row_type": self.ROW_TYPE,
            "each_row_type_fields": [
                "IBasic.title",
                "ICustomPromoBehavior.promo_text",
                "IRowWidth.width",
                "IExtraClass.extra_class",
                "IRowVerticalSpacing.padding_top",
                "IRowVerticalSpacing.padding_bottom",
                "IRowVerticalSpacing.margin_top",
                "IRowVerticalSpacing.margin_bottom",
            ],
            "row_type_has_featured_add_button": False,
            "row_type_icon": "play-btn",
        })
        api.portal.set_registry_record(REGISTRY_RECORD, record)
        self.addCleanup(
            api.portal.set_registry_record,
            REGISTRY_RECORD,
            self.original_registry,
        )

        self.folder = api.content.create(
            self.portal,
            "Folder",
            "custom-row-folder",
            title="Custom row folder",
        )
        self.dpf = api.content.create(
            self.folder,
            "DynamicPageFolder",
            "rows",
            title="Rows",
        )

    def _restore_behaviors(self):
        for portal_type, behaviors in self.original_behaviors.items():
            fti = self.portal.portal_types.getTypeInfo(portal_type)
            fti.behaviors = behaviors
        SCHEMA_CACHE.clear()

    def test_new_row_type_and_behavior_fields_are_editable_and_previewable(
        self,
    ):
        row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "custom-row",
            title="Custom row",
        )
        row.row_type = self.ROW_TYPE
        row.promo_text = "Initial promo"
        row.extra_class = "promo-class"

        allowed = get_allowed_inline_fields(row)
        self.assertIn("title", allowed)
        self.assertIn("promo_text", allowed)
        self.assertNotIn("row_type", allowed)

        view = api.content.get_view("inline-edit-form", row, self.request)
        html = view()
        self.assertIn('data-inline-edit-field="promo_text"', html)
        self.assertIn('data-inline-edit-field="title"', html)
        self.assertNotIn('data-inline-edit-field="row_type"', html)
        self.assertIn('name="form.widgets.ICustomPromoBehavior.promo_text"', html)
        self.assertIn('data-inline-edit-group="promo"', html)
        self.assertIn(">Promo</button>", html)
        self.assertIn("Initial promo", html)

        dynamic_view = getMultiAdapter((self.folder, self.request), name="dynamic-view")
        rendered = dynamic_view()
        self.assertIn('class="custom-promo-view"', rendered)
        self.assertTrue(_preview_hook_present(rendered, "title", row.getId()))
        self.assertTrue(_preview_hook_present(rendered, "promo_text", row.getId()))

    def test_new_behavior_fields_are_editable_on_existing_and_featured_items(
        self,
    ):
        row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "behavior-row",
            title="Behavior row",
        )
        row.row_type = "cs_dynamicpages-text-view"
        row.promo_text = "Row promo"
        self.assertIn("promo_text", get_allowed_inline_fields(row))
        row_form = api.content.get_view("inline-edit-form", row, self.request)()
        self.assertIn('data-inline-edit-field="promo_text"', row_form)

        featured = api.content.create(
            row,
            "DynamicPageRowFeatured",
            "behavior-featured",
            title="Behavior featured",
        )
        featured.promo_text = "Featured promo"
        self.assertIn("promo_text", get_allowed_inline_fields(featured))
        featured_form = api.content.get_view(
            "inline-edit-form", featured, self.request
        )()
        self.assertIn('data-inline-edit-field="promo_text"', featured_form)
        self.assertIn(
            'name="form.widgets.ICustomPromoBehavior.promo_text"',
            featured_form,
        )

    def test_new_behavior_field_can_be_saved_via_inline_patch(self):
        row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "patch-row",
            title="Patch row",
        )
        row.row_type = self.ROW_TYPE
        row.promo_text = "Before patch"
        transaction.commit()

        api_session = RelativeSession(self.portal.absolute_url(), test=self)
        api_session.headers.update({"Accept": "application/json"})
        login_response = api_session.post(
            "/@login",
            json={"login": SITE_OWNER_NAME, "password": SITE_OWNER_PASSWORD},
        )
        self.assertEqual(login_response.status_code, 200)
        api_session.headers.update({
            "Authorization": "Bearer " + login_response.json()["token"]
        })
        response = api_session.patch(
            row.absolute_url(),
            json={
                "title": "Patched title",
                "promo_text": "After patch",
                "extra_class": "patched-class",
            },
        )
        self.assertEqual(response.status_code, 204, msg=response.text)
        transaction.begin()
        fresh = self.portal.restrictedTraverse("custom-row-folder/rows/patch-row")
        self.assertEqual(fresh.title, "Patched title")
        self.assertEqual(fresh.promo_text, "After patch")
        self.assertEqual(fresh.extra_class, "patched-class")

    def test_new_row_type_inline_form_omits_row_type_and_respects_config(self):
        row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "config-row",
            title="Config row",
        )
        row.row_type = self.ROW_TYPE
        allowed = get_allowed_inline_fields(row)
        self.assertEqual(
            allowed,
            [
                "title",
                *METADATA_FIELDS,
                "width",
                "extra_class",
                "padding_top",
                "padding_bottom",
                "margin_top",
                "margin_bottom",
                "promo_text",
            ],
        )
        html = api.content.get_view("inline-edit-form", row, self.request)()
        self.assertNotIn('data-inline-edit-field="row_type"', html)
        self.assertNotIn('data-inline-edit-field="text"', html)
        self.assertNotIn('data-inline-edit-field="query"', html)


if __name__ == "__main__":
    unittest.main()
