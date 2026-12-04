from cs_dynamicpages.indexers.content_index_extender import extract_indexable_text
from cs_dynamicpages.indexers.content_index_extender import extract_text_value_to_index
from cs_dynamicpages.indexers.content_index_extender import FIELDS_TO_INDEX
from cs_dynamicpages.indexers.content_index_extender import FolderishItemTextExtender
from cs_dynamicpages.indexers.content_index_extender import (
    get_available_text_from_dynamic_pages,
)
from cs_dynamicpages.indexers.content_index_extender import get_enabled_fields
from cs_dynamicpages.testing import CS_DYNAMICPAGES_INTEGRATION_TESTING
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.textfield.value import RichTextValue

import unittest


class TestFieldsToIndex(unittest.TestCase):
    """Tests for FIELDS_TO_INDEX constant."""

    def test_contains_title_field(self):
        self.assertIn("IBasic.title", FIELDS_TO_INDEX)

    def test_contains_description_field(self):
        self.assertIn("IBasic.description", FIELDS_TO_INDEX)

    def test_contains_text_field(self):
        self.assertIn("IRichTextBehavior-text", FIELDS_TO_INDEX)

    def test_title_field_is_callable(self):
        self.assertTrue(callable(FIELDS_TO_INDEX["IBasic.title"]))

    def test_description_field_is_callable(self):
        self.assertTrue(callable(FIELDS_TO_INDEX["IBasic.description"]))

    def test_text_field_is_callable(self):
        self.assertTrue(callable(FIELDS_TO_INDEX["IRichTextBehavior-text"]))

    def test_extract_text_value_without_text_attribute(self):
        class ContentWithoutRichText:
            pass

        self.assertEqual(extract_text_value_to_index(ContentWithoutRichText()), "")

    def test_extract_indexable_text_without_text_attribute(self):
        class ContentWithoutRichText:
            def Title(self):
                return "Content title"

            def Description(self):
                return "Content description"

        result = extract_indexable_text(
            ContentWithoutRichText(),
            FIELDS_TO_INDEX.keys(),
        )

        self.assertIn("Content title", result)
        self.assertIn("Content description", result)


class ExtractTextValueToIndexIntegrationTest(unittest.TestCase):
    """Integration tests for extract_text_value_to_index function."""

    layer = CS_DYNAMICPAGES_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])

    def test_extracts_plain_text_from_html(self):
        doc = api.content.create(
            container=self.portal,
            type="Document",
            id="test-doc-html",
            title="Test Document",
        )
        doc.text = RichTextValue(
            "<p>Hello <strong>World</strong></p>",
            "text/html",
            "text/x-html-safe",
        )

        result = extract_text_value_to_index(doc)
        self.assertIn("Hello", result)
        self.assertIn("World", result)
        self.assertNotIn("<p>", result)
        self.assertNotIn("<strong>", result)

        api.content.delete(obj=doc)

    def test_returns_empty_for_none_text(self):
        doc = api.content.create(
            container=self.portal,
            type="Document",
            id="test-doc-none",
            title="Test Document",
        )
        doc.text = None

        result = extract_text_value_to_index(doc)
        self.assertEqual(result, "")

        api.content.delete(obj=doc)


class GetEnabledFieldsIntegrationTest(unittest.TestCase):
    """Integration tests for get_enabled_fields function."""

    layer = CS_DYNAMICPAGES_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        # Store original registry value for restoration
        self.record_name = "cs_dynamicpages.dynamic_pages_control_panel.row_type_fields"
        self.original_values = list(api.portal.get_registry_record(self.record_name))

    def tearDown(self):
        # Restore original registry values to prevent test pollution
        from plone.registry.interfaces import IRegistry
        from zope.component import getUtility

        registry = getUtility(IRegistry)
        record = registry.records[self.record_name]
        record.value = self.original_values

    def test_returns_list(self):
        result = get_enabled_fields("cs_dynamicpages-horizontal-rule-view")
        self.assertIsInstance(result, list)

    def test_returns_empty_list_for_unknown_row_type(self):
        result = get_enabled_fields("nonexistent-row-type")
        self.assertEqual(result, [])

    def test_returns_fields_for_known_row_type(self):
        # Test with an existing registered view
        result = get_enabled_fields("cs_dynamicpages-slider-view")
        # slider-view should have fields defined
        self.assertIsInstance(result, list)


class FolderishItemTextExtenderIntegrationTest(unittest.TestCase):
    """Integration tests for FolderishItemTextExtender class."""

    layer = CS_DYNAMICPAGES_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])

    def test_returns_empty_string_for_non_dynamic_layout(self):
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-non-dynamic",
            title="Test Folder",
        )

        extender = FolderishItemTextExtender(folder)
        result = extender()
        self.assertEqual(result, "")

        api.content.delete(obj=folder)

    def test_calls_get_available_text_for_dynamic_layout(self):
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-dynamic",
            title="Test Folder",
        )
        folder.setLayout("dynamic-view")

        extender = FolderishItemTextExtender(folder)
        result = extender()
        # Should return a string (may be empty if no dynamic page rows)
        self.assertIsInstance(result, str)

        api.content.delete(obj=folder)


class GetAvailableTextFromDynamicPagesIntegrationTest(unittest.TestCase):
    """Integration tests for get_available_text_from_dynamic_pages function."""

    layer = CS_DYNAMICPAGES_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        # Store original registry value for restoration
        self.record_name = "cs_dynamicpages.dynamic_pages_control_panel.row_type_fields"
        self.original_values = list(api.portal.get_registry_record(self.record_name))

    def tearDown(self):
        # Restore original registry values to prevent test pollution
        from plone.registry.interfaces import IRegistry
        from zope.component import getUtility

        registry = getUtility(IRegistry)
        record = registry.records[self.record_name]
        record.value = self.original_values

    def test_returns_string(self):
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-text",
            title="Test Folder",
        )

        result = get_available_text_from_dynamic_pages(folder)
        self.assertIsInstance(result, str)

        api.content.delete(obj=folder)

    def test_returns_empty_for_folder_without_rows(self):
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-empty",
            title="Test Folder",
        )

        result = get_available_text_from_dynamic_pages(folder)
        self.assertEqual(result, "")

        api.content.delete(obj=folder)

    def test_extracts_text_from_published_rows(self):
        # Create folder
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-with-rows",
            title="Test Folder",
        )
        api.content.transition(obj=folder, transition="publish")

        # Create DynamicPageFolder
        dpf = api.content.create(
            container=folder,
            type="DynamicPageFolder",
            id="rows",
            title="Rows",
        )
        api.content.transition(obj=dpf, transition="publish")

        # Use slider-view which has IBasic.title enabled
        view_name = "cs_dynamicpages-slider-view"

        # Create DynamicPageRow
        row = api.content.create(
            container=dpf,
            type="DynamicPageRow",
            id="test-row",
            title="Indexable Row Title",
        )
        row.row_type = view_name
        api.content.transition(obj=row, transition="publish")

        result = get_available_text_from_dynamic_pages(folder)
        self.assertIn("Indexable Row Title", result)

        api.content.delete(obj=folder)

    def test_ignores_unpublished_rows(self):
        # Create folder
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-unpublished",
            title="Test Folder",
        )

        # Create DynamicPageFolder
        dpf = api.content.create(
            container=folder,
            type="DynamicPageFolder",
            id="rows",
            title="Rows",
        )

        # Use slider-view which has IBasic.title enabled
        view_name = "cs_dynamicpages-slider-view"

        # Create unpublished DynamicPageRow
        row = api.content.create(
            container=dpf,
            type="DynamicPageRow",
            id="test-row-unpublished",
            title="Should Not Be Indexed",
        )
        row.row_type = view_name
        # Don't publish the row

        result = get_available_text_from_dynamic_pages(folder)
        self.assertNotIn("Should Not Be Indexed", result)

        api.content.delete(obj=folder)

    def test_extracts_text_from_published_featured_items(self):
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-featured",
            title="Test Folder",
        )
        api.content.transition(obj=folder, transition="publish")

        dpf = api.content.create(
            container=folder,
            type="DynamicPageFolder",
            id="rows",
            title="Rows",
        )
        api.content.transition(obj=dpf, transition="publish")

        # The accordion row type does not enable the rich text field on the
        # row itself; the text belongs to the featured item.
        row = api.content.create(
            container=dpf,
            type="DynamicPageRow",
            id="test-accordion-row",
            title="Accordion Row",
        )
        row.row_type = "cs_dynamicpages-accordion-view"
        api.content.transition(obj=row, transition="publish")

        featured = api.content.create(
            container=row,
            type="DynamicPageRowFeatured",
            id="test-accordion-item",
            title="Accordion Item Title",
            description="Accordion Item Description",
        )
        featured.text = RichTextValue(
            "<p>Accordion item body text</p>",
            "text/html",
            "text/x-html-safe",
        )
        api.content.transition(obj=featured, transition="publish")

        result = get_available_text_from_dynamic_pages(folder)
        self.assertIn("Accordion Item Title", result)
        self.assertIn("Accordion Item Description", result)
        self.assertIn("Accordion item body text", result)

        api.content.delete(obj=folder)

    def test_featured_text_reaches_parent_searchable_text(self):
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-searchable-featured",
            title="Test Folder",
        )
        folder.setLayout("dynamic-view")
        api.content.transition(obj=folder, transition="publish")

        dpf = api.content.create(
            container=folder,
            type="DynamicPageFolder",
            id="rows",
            title="Rows",
        )
        api.content.transition(obj=dpf, transition="publish")

        row = api.content.create(
            container=dpf,
            type="DynamicPageRow",
            id="test-searchable-accordion-row",
            title="Accordion Row",
        )
        row.row_type = "cs_dynamicpages-accordion-view"
        api.content.transition(obj=row, transition="publish")

        featured = api.content.create(
            container=row,
            type="DynamicPageRowFeatured",
            id="test-searchable-accordion-item",
            title="Accordion Item Title",
        )
        featured.text = RichTextValue(
            "<p>Searchable accordion body</p>",
            "text/html",
            "text/x-html-safe",
        )
        api.content.transition(obj=featured, transition="publish")

        self.assertIn(
            "Searchable accordion body",
            get_available_text_from_dynamic_pages(folder),
        )

        brains = api.content.find(
            UID=folder.UID(),
            SearchableText="Searchable accordion body",
        )
        self.assertEqual(len(brains), 1)

        api.content.delete(obj=folder)

    def test_ignores_unpublished_featured_items(self):
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-unpublished-featured",
            title="Test Folder",
        )
        api.content.transition(obj=folder, transition="publish")

        dpf = api.content.create(
            container=folder,
            type="DynamicPageFolder",
            id="rows",
            title="Rows",
        )
        api.content.transition(obj=dpf, transition="publish")

        row = api.content.create(
            container=dpf,
            type="DynamicPageRow",
            id="test-row-with-unpublished-featured",
            title="Accordion Row",
        )
        row.row_type = "cs_dynamicpages-accordion-view"
        api.content.transition(obj=row, transition="publish")

        featured = api.content.create(
            container=row,
            type="DynamicPageRowFeatured",
            id="test-unpublished-accordion-item",
            title="Should Not Be Indexed Featured",
        )
        featured.text = RichTextValue(
            "<p>Unpublished featured body</p>",
            "text/html",
            "text/x-html-safe",
        )
        # Don't publish the featured item

        result = get_available_text_from_dynamic_pages(folder)
        self.assertNotIn("Should Not Be Indexed Featured", result)
        self.assertNotIn("Unpublished featured body", result)

        api.content.delete(obj=folder)

    def test_ignores_featured_items_of_unpublished_rows(self):
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-featured-unpublished-row",
            title="Test Folder",
        )
        api.content.transition(obj=folder, transition="publish")

        dpf = api.content.create(
            container=folder,
            type="DynamicPageFolder",
            id="rows",
            title="Rows",
        )
        api.content.transition(obj=dpf, transition="publish")

        row = api.content.create(
            container=dpf,
            type="DynamicPageRow",
            id="test-unpublished-accordion-row",
            title="Unpublished Accordion Row",
        )
        row.row_type = "cs_dynamicpages-accordion-view"
        # Don't publish the row

        featured = api.content.create(
            container=row,
            type="DynamicPageRowFeatured",
            id="test-featured-of-unpublished-row",
            title="Should Not Be Indexed Either",
        )
        featured.text = RichTextValue(
            "<p>Featured of unpublished row</p>",
            "text/html",
            "text/x-html-safe",
        )
        api.content.transition(obj=featured, transition="publish")

        result = get_available_text_from_dynamic_pages(folder)
        self.assertNotIn("Should Not Be Indexed Either", result)
        self.assertNotIn("Featured of unpublished row", result)

        api.content.delete(obj=folder)
