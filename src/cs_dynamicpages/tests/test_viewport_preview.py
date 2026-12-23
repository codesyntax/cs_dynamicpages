from cs_dynamicpages.testing import CS_DYNAMICPAGES_FUNCTIONAL_TESTING
from cs_dynamicpages.testing import CS_DYNAMICPAGES_INTEGRATION_TESTING
from pathlib import Path
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.textfield.value import RichTextValue
from zope.component import getMultiAdapter

import unittest


class ViewportPreviewBackendIntegrationTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.folder = api.content.create(
            self.portal,
            "Folder",
            "viewport-preview-folder",
            title="Viewport preview folder",
        )
        self.dpf = api.content.create(
            self.folder,
            "DynamicPageFolder",
            "rows",
            title="Rows",
        )
        self.row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "preview-row",
            title="Preview row",
        )
        self.row.row_type = "cs_dynamicpages-text-view"

    def tearDown(self):
        self.request.form.pop("cs_preview", None)

    def test_is_clean_preview_and_editing_enabled(self):
        view = getMultiAdapter((self.folder, self.request), name="dynamic-view")
        self.assertFalse(view.is_clean_preview())
        self.assertTrue(view.editing_enabled())

        self.request.form["cs_preview"] = "1"
        self.assertTrue(view.is_clean_preview())
        self.assertFalse(view.editing_enabled())
        # Permission-based can_edit stays true; only the template gate changes.
        self.assertTrue(view.can_edit())

    def test_clean_preview_does_not_create_dynamic_page_folder(self):
        folder = api.content.create(
            self.portal,
            "Folder",
            "empty-preview-folder",
            title="Empty preview folder",
        )
        self.request.form["cs_preview"] = "1"
        view = getMultiAdapter((folder, self.request), name="dynamic-view")
        self.assertIsNone(view.dynamic_page_folder_element())
        self.assertEqual(
            folder.objectIds(),
            [],
        )


class ViewportPreviewMarkupFunctionalTest(unittest.TestCase):
    layer = CS_DYNAMICPAGES_FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.folder = api.content.create(
            self.portal,
            "Folder",
            "viewport-preview-markup-folder",
            title="Viewport preview markup folder",
        )
        self.dpf = api.content.create(
            self.folder,
            "DynamicPageFolder",
            "rows",
            title="Rows",
        )
        self.row = api.content.create(
            self.dpf,
            "DynamicPageRow",
            "markup-row",
            title="Markup row",
        )
        self.row.row_type = "cs_dynamicpages-text-view"
        self.row.text = RichTextValue(
            "<p>Markup row content</p>",
            "text/html",
            "text/x-html-safe",
        )

    def tearDown(self):
        self.request.form.pop("cs_preview", None)

    def _render_dynamic_view(self):
        view = getMultiAdapter((self.folder, self.request), name="dynamic-view")
        return view()

    def test_admin_bar_preview_controls_and_modal_markup(self):
        html = self._render_dynamic_view()
        self.assertIn('id="viewportPreviewModal"', html)
        self.assertIn("modal-fullscreen", html)
        self.assertNotIn('data-viewport-preview-open="desktop"', html)
        self.assertIn('data-viewport-preview-open="mobile"', html)
        self.assertIn('data-bs-toggle="tooltip"', html)
        self.assertIn('aria-pressed="true"', html)
        self.assertIn('data-viewport-preview-preset="desktop"', html)
        self.assertIn('data-viewport-preview-preset="mobile"', html)
        self.assertIn("data-viewport-preview-stage", html)
        self.assertIn("data-viewport-preview-frame", html)
        self.assertIn("data-viewport-preview-iframe", html)
        self.assertIn("data-viewport-preview-loading", html)
        self.assertIn("data-viewport-preview-error", html)
        self.assertIn("data-viewport-preview-retry", html)
        self.assertIn("data-viewport-preview-dirty-notice", html)
        self.assertIn('src="about:blank"', html)
        self.assertIn("Viewport preview", html)
        self.assertIn("Desktop preview", html)
        self.assertIn("Mobile preview", html)
        self.assertIn("admin-bar-control", html)
        self.assertIn("admin-bar-mobile-preview", html)
        self.assertNotIn("admin-bar-viewport", html)
        self.assertIn('id="adminBarSettingsToggle"', html)
        self.assertIn('data-bs-auto-close="outside"', html)
        self.assertIn("admin-bar-settings-menu", html)
        settings_pos = html.find('id="adminBarSettingsToggle"')
        self.assertGreater(settings_pos, -1)
        for marker in (
            'id="inlineEditToggle"',
            'id="purge-content"',
            'data-bs-target="#templateModal"',
        ):
            self.assertGreater(html.find(marker), settings_pos)

    def test_clean_preview_css_keeps_plone_navigation_offcanvas(self):
        css_path = (
            Path(__file__).parent.parent / "browser" / "static" / "viewport-preview.css"
        )
        css = css_path.read_text()
        self.assertNotIn("body.iframe-preview .offcanvas,", css)
        self.assertIn("body.iframe-preview #inlineEditOffcanvas,", css)
        self.assertIn("body.iframe-preview #addrow-offcanvasRight,", css)

    def test_clean_preview_hides_editor_chrome_server_side(self):
        self.request.form["cs_preview"] = "1"
        html = self._render_dynamic_view()
        self.assertIn("Markup row content", html)
        self.assertIn('class="dynamic-row', html)
        self.assertIn('data-elementid="markup-row"', html)
        self.assertNotIn('id="adminBarToggle"', html)
        self.assertNotIn('id="inlineEditToggle"', html)
        self.assertNotIn('id="viewportPreviewModal"', html)
        self.assertNotIn('id="inlineEditOffcanvas"', html)
        self.assertNotIn('id="inlineEditUnsavedModal"', html)
        self.assertNotIn('id="deleteElementModal"', html)
        self.assertNotIn('id="templateModal"', html)
        self.assertNotIn('id="addrow-offcanvasRight"', html)
        self.assertNotIn('data-inline-edit-trigger="row"', html)
        self.assertNotIn('id="sortable-js"', html)
        self.assertNotIn("add-row-plus-container", html)
        self.assertNotIn('class="toast-container', html)
        self.assertNotIn('id="liveToast"', html)
