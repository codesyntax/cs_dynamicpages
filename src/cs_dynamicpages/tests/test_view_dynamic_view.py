from cs_dynamicpages.content.dynamic_page_row import DynamicPageRow
from cs_dynamicpages.templates import Manager
from cs_dynamicpages.testing import CS_DYNAMICPAGES_FUNCTIONAL_TESTING
from cs_dynamicpages.testing import CS_DYNAMICPAGES_INTEGRATION_TESTING
from cs_dynamicpages.views.dynamic_view import IDynamicView
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from unittest.mock import patch
from zope.component import getMultiAdapter
from zope.interface.interfaces import ComponentLookupError

import copy
import unittest


class ViewsIntegrationTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        api.content.create(self.portal, "Folder", "other-folder")
        api.content.create(self.portal, "Document", "front-page")

    def test_dynamic_view_is_registered(self):
        view = getMultiAdapter(
            (self.portal["other-folder"], self.portal.REQUEST), name="dynamic-view"
        )
        self.assertTrue(IDynamicView.providedBy(view))

    def test_dynamic_view_on_dynamic_page_folder(self):
        api.content.create(self.portal, "DynamicPageFolder", "a-dpf")
        view = getMultiAdapter(
            (self.portal["a-dpf"], self.portal.REQUEST), name="dynamic-view"
        )
        self.assertTrue(IDynamicView.providedBy(view))

    def test_dynamic_view_not_matching_interface(self):
        view_found = True
        try:
            view = getMultiAdapter(
                (self.portal["front-page"], self.portal.REQUEST), name="dynamic-view"
            )
        except ComponentLookupError:
            view_found = False
        else:
            view_found = IDynamicView.providedBy(view)
        self.assertFalse(view_found)

    def test_rows_and_folder_url_are_empty_without_dynamic_page_folder(self):
        folder = self.portal["other-folder"]
        request = self.portal.REQUEST
        request.form["cs_preview"] = "1"
        self.addCleanup(request.form.pop, "cs_preview", None)
        view = getMultiAdapter((folder, request), name="dynamic-view")

        self.assertEqual(view.rows(), [])
        self.assertEqual(view.dynamic_page_folder_element_url(), "")

    def test_can_inline_edit_checks_permission_and_allowed_fields(self):
        folder = api.content.create(self.portal, "Folder", "inline-perm-folder")
        dpf = api.content.create(folder, "DynamicPageFolder", "rows", title="Rows")
        row = api.content.create(
            dpf, "DynamicPageRow", "perm-row", title="Permission row"
        )
        row.row_type = "cs_dynamicpages-text-view"
        view = getMultiAdapter((folder, self.portal.REQUEST), name="dynamic-view")

        self.assertTrue(view.can_inline_edit(row))
        self.assertFalse(view.can_inline_edit(self.portal["front-page"]))
        with patch(
            "cs_dynamicpages.views.dynamic_view.api.user.has_permission",
            return_value=False,
        ):
            self.assertFalse(view.can_inline_edit(row))

    def test_normalize_title_cleans_row_type_names(self):
        view = getMultiAdapter(
            (self.portal["other-folder"], self.portal.REQUEST), name="dynamic-view"
        )
        self.assertEqual(
            view.normalize_title("cs_dynamicpages-featured_overlay-view"),
            " featured overlay ",
        )

    def test_available_templates_and_self_in_templates(self):
        manager = Manager(self.portal)
        original = copy.deepcopy(manager.get_templates())
        self.addCleanup(manager.save_templates, original)

        source = api.content.create(
            self.portal,
            "DynamicPageFolder",
            "view-template-source",
            title="Template source",
        )
        source.description = "Template description"
        api.content.transition(source, "publish")
        folder = api.content.create(
            self.portal, "Folder", "view-template-folder", title="Template folder"
        )
        dpf = api.content.create(folder, "DynamicPageFolder", "rows", title="Rows")
        manager.save_templates([
            {"uid": source.UID(), "name": "Source template"},
            {"uid": dpf.UID(), "name": "Rows template"},
            {"uid": "missing-template-uid", "name": "Missing template"},
        ])

        view = getMultiAdapter((folder, self.portal.REQUEST), name="dynamic-view")
        templates = view.available_templates()
        by_uid = {template["uid"]: template for template in templates}
        self.assertNotIn("missing-template-uid", by_uid)

        source_entry = by_uid[source.UID()]
        self.assertEqual(source_entry["Title"], self.portal.Title())
        self.assertEqual(source_entry["Description"], self.portal.Description())
        self.assertEqual(source_entry["absolute_url"], self.portal.absolute_url())
        self.assertEqual(source_entry["portal_type"], self.portal.portal_type)
        self.assertTrue(source_entry["translated_portal_type"])
        self.assertEqual(source_entry["name"], "Source template")

        rows_entry = by_uid[dpf.UID()]
        self.assertEqual(rows_entry["Title"], folder.Title())
        self.assertEqual(rows_entry["absolute_url"], folder.absolute_url())
        self.assertTrue(view.self_in_templates())

        manager.save_templates([{"uid": source.UID(), "name": "Source template"}])
        self.assertFalse(view.self_in_templates())
        empty_folder = api.content.create(
            self.portal, "Folder", "view-no-rows-folder", title="No rows"
        )
        empty_view = getMultiAdapter(
            (empty_folder, self.portal.REQUEST), name="dynamic-view"
        )
        self.assertFalse(empty_view.self_in_templates())


class ViewsFunctionalTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])

    def test_dynamic_view_renders_without_error(self):
        """Test that dynamic view renders without raising an error."""
        folder = api.content.create(self.portal, "Folder", "test-folder-dynamic")
        view = getMultiAdapter(
            (folder, self.request),
            name="dynamic-view",
        )
        html = view()
        self.assertIsInstance(html, str)

    def test_dynamic_view_renders_with_rows(self):
        """Test that dynamic view renders rows correctly."""
        folder = api.content.create(self.portal, "Folder", "test-folder-with-rows")
        # Create DynamicPageFolder with a row
        dpf = api.content.create(folder, "DynamicPageFolder", "rows", title="Rows")
        api.content.transition(obj=dpf, transition="publish")

        row = api.content.create(
            dpf,
            "DynamicPageRow",
            "test-row",
            title="Test Row",
        )
        row.row_type = "cs_dynamicpages-horizontal-rule-view"
        api.content.transition(obj=row, transition="publish")

        view = getMultiAdapter(
            (folder, self.request),
            name="dynamic-view",
        )
        html = view()
        # Should contain main content area
        self.assertIn("content", html)

    def test_dynamic_view_rows_method_returns_rows(self):
        """Test that dynamic view rows() method returns created rows."""
        folder = api.content.create(self.portal, "Folder", "test-folder-rows-method")
        dpf = api.content.create(folder, "DynamicPageFolder", "rows", title="Rows")
        row = api.content.create(
            dpf,
            "DynamicPageRow",
            "test-row",
            title="Test Row",
        )
        row.row_type = "cs_dynamicpages-horizontal-rule-view"

        view = getMultiAdapter(
            (folder, self.request),
            name="dynamic-view",
        )
        rows = view.rows()
        self.assertEqual(len(rows), 1)

    def _create_featured_row(self, folder_id):
        folder = api.content.create(self.portal, "Folder", folder_id)
        dpf = api.content.create(folder, "DynamicPageFolder", "rows", title="Rows")
        row = api.content.create(
            dpf,
            "DynamicPageRow",
            "test-row",
            title="Test Row",
        )
        row.row_type = "cs_dynamicpages-featured-view"
        return folder, row

    def test_featured_add_button_is_available_without_featured_items(self):
        """Editors must be able to add the first featured item of a row."""
        folder, row = self._create_featured_row("test-folder-no-featured")
        self.assertEqual(len(row.objectValues()), 0)

        with patch.object(
            DynamicPageRow, "show_featured_add_button", return_value=True
        ):
            view = getMultiAdapter((folder, self.request), name="dynamic-view")
            html = view()

        self.assertIn("++add++DynamicPageRowFeatured", html)

    def test_featured_add_button_is_hidden_when_disabled(self):
        """The add button is not rendered when the row type disables it."""
        folder, _row = self._create_featured_row("test-folder-no-add-button")

        with patch.object(
            DynamicPageRow, "show_featured_add_button", return_value=False
        ):
            view = getMultiAdapter((folder, self.request), name="dynamic-view")
            html = view()

        self.assertNotIn("++add++DynamicPageRowFeatured", html)
