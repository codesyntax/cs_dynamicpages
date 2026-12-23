from cs_dynamicpages.testing import FUNCTIONAL_TESTING
from cs_dynamicpages.testing import INTEGRATION_TESTING
from cs_dynamicpages.views.row_type_control_panel_view import IRowTypeControlPanelView
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from zope.component import getMultiAdapter
from zope.interface.interfaces import ComponentLookupError

import unittest


class ViewsIntegrationTest(unittest.TestCase):
    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        api.content.create(self.portal, "Folder", "other-folder")
        api.content.create(self.portal, "Document", "front-page")

    def test_row_type_control_panel_view_is_registered(self):
        view = getMultiAdapter(
            (self.portal, self.portal.REQUEST),
            name="dynamic_pages-row-type-control-panel-view",
        )
        self.assertTrue(IRowTypeControlPanelView.providedBy(view))

    def test_row_type_control_panel_view_not_matching_interface_document(self):
        view_found = True
        try:
            view = getMultiAdapter(
                (self.portal["front-page"], self.portal.REQUEST),
                name="dynamic_pages-row-type-control-panel-view",
            )
        except ComponentLookupError:
            view_found = False
        else:
            view_found = IRowTypeControlPanelView.providedBy(view)
        self.assertFalse(view_found)

    def test_row_type_control_panel_view_not_matching_interface(self):
        view_found = True
        try:
            view = getMultiAdapter(
                (self.portal["other-folder"], self.portal.REQUEST),
                name="dynamic_pages-row-type-control-panel-view",
            )
        except ComponentLookupError:
            view_found = False
        else:
            view_found = IRowTypeControlPanelView.providedBy(view)
        self.assertFalse(view_found)

    def test_row_types_reports_usage_breadcrumbs_and_sorts_terms(self):
        page = api.content.create(
            self.portal, "Folder", "row-type-used-page", title="Used page"
        )
        dpf = api.content.create(page, "DynamicPageFolder", "rows", title="Rows")
        row = api.content.create(
            dpf, "DynamicPageRow", "used-text-row", title="Used row"
        )
        row.row_type = "cs_dynamicpages-text-view"
        self.portal.portal_catalog.reindexObject(row)

        view = getMultiAdapter(
            (self.portal, self.portal.REQUEST),
            name="dynamic_pages-row-type-control-panel-view",
        )
        row_types = view.row_types()
        titles = [item["title"] for item in row_types]
        self.assertEqual(titles, sorted(titles, key=str.lower))

        text_type = next(
            item for item in row_types if item["value"] == "cs_dynamicpages-text-view"
        )
        self.assertEqual(text_type["title"], "text-view")
        self.assertEqual(text_type["token"], "cs_dynamicpages-text-view")
        self.assertEqual(text_type["count"], 1)
        used = text_type["used_in"][0]
        self.assertEqual(used["absolute_url"], row.absolute_url())
        self.assertEqual(used["title"], "Used page")
        self.assertEqual(used["item"].absolute_url(), page.absolute_url())
        self.assertTrue(used["breadcrumbs"])
        self.assertEqual(used["breadcrumbs"][0]["absolute_url"], page.absolute_url())

        spacer_type = next(
            item for item in row_types if item["value"] == "cs_dynamicpages-spacer-view"
        )
        self.assertEqual(spacer_type["count"], 0)
        self.assertEqual(spacer_type["used_in"], [])

    def test_navroot_returns_navigation_root(self):
        view = getMultiAdapter(
            (self.portal, self.portal.REQUEST),
            name="dynamic_pages-row-type-control-panel-view",
        )
        navroot = view.navroot(self.portal["other-folder"])
        self.assertEqual(navroot.absolute_url(), self.portal.absolute_url())


class ViewsFunctionalTest(unittest.TestCase):
    layer = FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
