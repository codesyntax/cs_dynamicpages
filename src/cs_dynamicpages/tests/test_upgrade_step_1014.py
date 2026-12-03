from cs_dynamicpages.testing import INTEGRATION_TESTING
from cs_dynamicpages.upgrades.v1014 import upgrade
from plone import api
from plone.app.dexterity.textindexer.behavior import IDexterityTextIndexer
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.textfield.value import RichTextValue
from plone.app.upgrade.utils import loadMigrationProfile

import unittest


class UpgradeStepIntegrationTest(unittest.TestCase):
    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.types_tool = api.portal.get_tool("portal_types")
        self.folder_fti = self.types_tool["Folder"]
        self.original_behaviors = tuple(self.folder_fti.behaviors)

    def tearDown(self):
        self.folder_fti.behaviors = self.original_behaviors

    def _create_dynamic_page(self):
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-upgrade-1014",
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
            id="accordion-row",
            title="Accordion Row",
        )
        row.row_type = "cs_dynamicpages-accordion-view"
        api.content.transition(obj=row, transition="publish")

        featured = api.content.create(
            container=row,
            type="DynamicPageRowFeatured",
            id="accordion-item",
            title="Accordion Item Title",
        )
        featured.text = RichTextValue(
            "<p>Accordion body to be reindexed</p>",
            "text/html",
            "text/x-html-safe",
        )
        api.content.transition(obj=featured, transition="publish")

        return folder

    def test_upgrade_reindexes_dynamic_pages(self):
        # Simulate a site created before the plone.textindexer behavior was
        # enabled on Folder.
        self.folder_fti.behaviors = tuple(
            behavior
            for behavior in self.original_behaviors
            if behavior != "plone.textindexer"
        )

        folder = self._create_dynamic_page()
        self.assertFalse(IDexterityTextIndexer.providedBy(folder))
        self.assertEqual(
            len(
                api.content.find(
                    UID=folder.UID(),
                    SearchableText="Accordion body to be reindexed",
                )
            ),
            0,
        )

        # The upgrade profile enables the behavior on the container types.
        loadMigrationProfile(
            self.portal,
            "profile-cs_dynamicpages.upgrades:1014",
        )
        self.assertTrue(IDexterityTextIndexer.providedBy(folder))

        # The upgrade step reindexes the existing dynamic pages.
        upgrade()

        self.assertEqual(
            len(
                api.content.find(
                    UID=folder.UID(),
                    SearchableText="Accordion body to be reindexed",
                )
            ),
            1,
        )

        api.content.delete(obj=folder)

    def test_upgrade_does_not_fail_without_dynamic_pages(self):
        upgrade()
