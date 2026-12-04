from cs_dynamicpages.testing import INTEGRATION_TESTING
from cs_dynamicpages.testing import MULTILINGUAL_INTEGRATION_TESTING
from cs_dynamicpages.upgrades.v1014 import upgrade
from plone import api
from plone.app.dexterity.textindexer.behavior import IDexterityTextIndexer
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.textfield.value import RichTextValue
from plone.app.upgrade.utils import loadMigrationProfile

import unittest


TEXTINDEXER = "plone.textindexer"
CONTAINER_TYPES = ("Folder", "LRF", "Plone Site")


class DynamicPageTestMixin:
    """Helpers shared by the upgrade tests using dynamic pages."""

    def _delete(self, obj):
        if api.content.get(UID=obj.UID()) is not None:
            api.content.delete(obj=obj)

    def _create_dynamic_page(self, container, prefix, marker):
        dpf = api.content.create(
            container=container,
            type="DynamicPageFolder",
            id=f"{prefix}-rows",
            title="Rows",
        )
        api.content.transition(obj=dpf, transition="publish")

        row = api.content.create(
            container=dpf,
            type="DynamicPageRow",
            id=f"{prefix}-row",
            title="Accordion Row",
        )
        row.row_type = "cs_dynamicpages-accordion-view"
        api.content.transition(obj=row, transition="publish")

        featured = api.content.create(
            container=row,
            type="DynamicPageRowFeatured",
            id=f"{prefix}-item",
            title="Accordion Item Title",
        )
        featured.text = RichTextValue(marker, "text/html", "text/x-html-safe")
        api.content.transition(obj=featured, transition="publish")

        return dpf

    def _found(self, content, marker):
        return api.content.find(UID=content.UID(), SearchableText=marker)


class UpgradeStepIntegrationTest(DynamicPageTestMixin, unittest.TestCase):
    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.types_tool = api.portal.get_tool("portal_types")
        self.original_behaviors = {
            type_name: tuple(self.types_tool[type_name].behaviors)
            for type_name in CONTAINER_TYPES
        }
        self.original_portal_layout = self.portal.getLayout()

    def tearDown(self):
        for type_name, behaviors in self.original_behaviors.items():
            self.types_tool[type_name].behaviors = behaviors
        self.portal.setLayout(self.original_portal_layout)
        self.portal.reindexObject()

    def _strip_textindexer(self, *type_names):
        for type_name in type_names:
            fti = self.types_tool[type_name]
            fti.behaviors = tuple(
                behavior for behavior in fti.behaviors if behavior != TEXTINDEXER
            )

    def _has_textindexer(self, type_name):
        return TEXTINDEXER in self.types_tool[type_name].behaviors

    def test_upgrade_enables_textindexer_on_all_container_types(self):
        self._strip_textindexer(*CONTAINER_TYPES)
        for type_name in CONTAINER_TYPES:
            self.assertFalse(self._has_textindexer(type_name), type_name)

        # The upgrade profile enables the behavior on the container types.
        loadMigrationProfile(
            self.portal,
            "profile-cs_dynamicpages.upgrades:1014",
        )
        for type_name in CONTAINER_TYPES:
            self.assertTrue(self._has_textindexer(type_name), type_name)

        # The behavior is also applied to content created after the upgrade,
        # not only to the FTI declaration.
        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="behavior-folder",
            title="Behavior Folder",
        )
        self.addCleanup(self._delete, folder)
        self.assertTrue(IDexterityTextIndexer.providedBy(folder))

        lrf = api.content.create(
            container=self.portal,
            type="LRF",
            id="behavior-lrf",
            title="Behavior LRF",
        )
        self.addCleanup(self._delete, lrf)
        self.assertTrue(IDexterityTextIndexer.providedBy(lrf))

    def test_upgrade_reindexes_dynamic_pages(self):
        marker = "zzfolderfeaturedtext"
        # Simulate a site created before the plone.textindexer behavior was
        # enabled on Folder.
        self._strip_textindexer("Folder")

        folder = api.content.create(
            container=self.portal,
            type="Folder",
            id="test-folder-upgrade-1014",
            title="Test Folder",
        )
        self.addCleanup(self._delete, folder)
        folder.setLayout("dynamic-view")
        api.content.transition(obj=folder, transition="publish")

        self._create_dynamic_page(folder, "folder-page", marker)

        self.assertFalse(IDexterityTextIndexer.providedBy(folder))
        self.assertEqual(len(self._found(folder, marker)), 0)

        # The upgrade profile enables the behavior on the container types.
        loadMigrationProfile(
            self.portal,
            "profile-cs_dynamicpages.upgrades:1014",
        )
        self.assertTrue(IDexterityTextIndexer.providedBy(folder))

        # The upgrade step reindexes the existing dynamic pages.
        upgrade()

        self.assertEqual(len(self._found(folder, marker)), 1)

    def test_upgrade_reindexes_dynamic_page_at_site_root(self):
        marker = "zzsitefeaturedtext"
        # Create the dynamic page while the site root still has its default
        # layout, so the featured text is not indexed yet and the index is
        # stale. Then switch to dynamic-view without reindexing.
        rows = self._create_dynamic_page(self.portal, "root-page", marker)
        self.addCleanup(self._delete, rows)
        self.addCleanup(self.portal.setLayout, self.original_portal_layout)
        self.addCleanup(self.portal.reindexObject)

        self.portal.setLayout("dynamic-view")
        self.assertEqual(len(self._found(self.portal, marker)), 0)

        # The upgrade step reindexes the existing dynamic page at the root.
        upgrade()

        self.assertEqual(len(self._found(self.portal, marker)), 1)

    def test_upgrade_does_not_fail_without_dynamic_pages(self):
        upgrade()


class LRFUpgradeStepIntegrationTest(DynamicPageTestMixin, unittest.TestCase):
    """Test the upgrade with a real language root folder.

    This uses the multilingual fixture, where LRF is a Dexterity container.
    In the plain content-types fixture the bundled LRF FTI resolves to an
    Item, so it cannot host dynamic page rows.
    """

    layer = MULTILINGUAL_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.lrf = self.portal["en"]
        self.original_layout = self.lrf.getLayout()

    def tearDown(self):
        self.lrf.setLayout(self.original_layout)
        self.lrf.reindexObject()

    def test_upgrade_reindexes_dynamic_page_in_lrf(self):
        marker = "zzlrffeaturedtext"
        # Start from a non-dynamic layout so the featured text is not
        # indexed yet and the index is stale.
        self.lrf.setLayout("folder_listing")
        self.lrf.reindexObject()

        rows = self._create_dynamic_page(self.lrf, "lrf-page", marker)
        self.addCleanup(self._delete, rows)

        self.lrf.setLayout("dynamic-view")
        self.assertEqual(len(self._found(self.lrf, marker)), 0)

        # The upgrade step reindexes the existing dynamic page in the LRF.
        upgrade()

        self.assertEqual(len(self._found(self.lrf, marker)), 1)
