from cs_dynamicpages.templates import Manager
from cs_dynamicpages.testing import FUNCTIONAL_TESTING
from cs_dynamicpages.testing import INTEGRATION_TESTING
from cs_dynamicpages.views.dynamic_pages_template_management import (
    IDynamicPagesTemplateManagement,
)
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from zope.component import getMultiAdapter

import copy
import unittest


class ViewsIntegrationTest(unittest.TestCase):
    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        api.content.create(self.portal, "Folder", "other-folder")
        api.content.create(self.portal, "Document", "front-page")

    def test_dynamic_pages_template_management_is_registered(self):
        view = getMultiAdapter(
            (self.portal["other-folder"], self.portal.REQUEST),
            name="dynamic-pages-template-management",
        )
        self.assertTrue(IDynamicPagesTemplateManagement.providedBy(view))

        view = getMultiAdapter(
            (self.portal["front-page"], self.portal.REQUEST),
            name="dynamic-pages-template-management",
        )
        self.assertTrue(IDynamicPagesTemplateManagement.providedBy(view))

        view = getMultiAdapter(
            (self.portal, self.portal.REQUEST),
            name="dynamic-pages-template-management",
        )
        self.assertTrue(IDynamicPagesTemplateManagement.providedBy(view))

    def test_available_templates_enriches_entries_and_skips_missing(self):
        manager = Manager(self.portal)
        original = copy.deepcopy(manager.get_templates())
        self.addCleanup(manager.save_templates, original)

        source = api.content.create(
            self.portal,
            "DynamicPageFolder",
            "template-management-source",
            title="Template source",
        )
        source.description = "Template description"
        api.content.transition(source, "publish")
        missing_uid = "missing-template-uid"
        manager.save_templates([
            {"uid": source.UID(), "name": "Source template"},
            {"uid": missing_uid, "name": "Missing template"},
        ])

        view = getMultiAdapter(
            (self.portal["other-folder"], self.portal.REQUEST),
            name="dynamic-pages-template-management",
        )
        templates = view.available_templates()
        by_uid = {template["uid"]: template for template in templates}
        self.assertNotIn(missing_uid, by_uid)

        entry = by_uid[source.UID()]
        self.assertEqual(entry["Title"], self.portal.Title())
        self.assertEqual(entry["Description"], self.portal.Description())
        self.assertEqual(entry["absolute_url"], self.portal.absolute_url())
        self.assertEqual(entry["portal_type"], self.portal.portal_type)
        self.assertTrue(entry["translated_portal_type"])
        self.assertEqual(entry["name"], "Source template")


class ViewsFunctionalTest(unittest.TestCase):
    layer = FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
